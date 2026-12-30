"""Opt-in M09 acquisition from the public Wayback Machine. Never follow redirects."""

import argparse
from collections import Counter
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
import time
from urllib.parse import urlencode

from .records import Inputs, batch, cdx, historical_index


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REGISTRATION = '59f705ca8dbef8142072b4e10b8a062478d592d9a045a24df4b75d4378dc1499'
ARCHIVE = 'https://web.archive.org'
HOST = 'cu343l33nqaekrnw.onion.to'
REPLAYS = {
    '20140107193916': f'https://{HOST}/',
    '20140107140333': f'https://{HOST}/',
    '20140107125633': f'http://{HOST}/',
}
SUFFIXES = ('onion.to', 'tor2web.org', 'tor2web.fi', 'onion.nu', 'onion.link',
            'onion.city', 'onion.cab', 'onion.direct', 'onion')
LIMIT = 5000
MAX_ATTEMPTS = 6
SPACING = 2.5
TRANSIENT = {408, 429, 500, 502, 503, 504, None}
REQUEST_HEADERS = {'User-Agent': 'cicada3301-archive-research/1.0 (Dukotah/cicada3301#93)',
                   'Accept-Encoding': 'identity'}
KEEP = {'date', 'content-type', 'content-length', 'content-encoding', 'location',
        'content-location', 'memento-datetime', 'link', 'x-archive-src', 'retry-after',
        'x-archive-orig-date', 'x-archive-orig-last-modified', 'x-archive-orig-etag',
        'x-archive-orig-content-length', 'x-archive-orig-location', 'x-archive-orig-content-type'}


def panel(registration):
    if sha256(registration).hexdigest() != REGISTRATION:
        raise ValueError('M09 registration changed')
    labels = registration.decode().split('```text')[1].split('```')[0].split()
    if len(labels) != 23 or len(set(labels)) != 23 or not all(re.fullmatch('[a-z2-7]{16}', x) for x in labels):
        raise ValueError('unexpected panel')
    return [f'{label}.{suffix}' for suffix in SUFFIXES for label in labels]


def queries(hosts):
    urls = {ts: f'{ARCHIVE}/web/{ts}id_/{original}' for ts, original in REPLAYS.items()}
    for host in hosts:
        params = urlencode(dict(url=host, matchType='host', output='json',
                                limit=LIMIT, showResumeKey='true'))
        urls[host] = f'{ARCHIVE}/cdx/search/cdx?{params}'
    return urls


def supplemental(urls, history):
    """Post-registration controls, isolated from the 207 primary listings."""
    result = {host: urls[host].replace('/cdx/search/cdx?', '/web/timemap/json?')
              for host in (HOST, 'p7amjopgric7dfdi.onion.to')}
    for item in history['conflicting_keys']:
        stamp, original = item['key']
        params = urlencode({'url': original, 'matchType': 'exact', 'from': stamp, 'to': stamp,
                            'output': 'json', 'limit': LIMIT, 'showResumeKey': 'true'})
        result['tie:' + stamp] = f'{ARCHIVE}/cdx/search/cdx?{params}'
    for tid, info in history['capped'].items():
        target = info['target']
        params = urlencode(dict(output='json', collapse='digest', offset=2999, limit=2,
                                url=target['query'], matchType=target['mode']))
        result['boundary:' + tid] = f'{ARCHIVE}/cdx/search/cdx?{params}'
        params = urlencode(dict(output='json', collapse='digest', limit=3001,
                                url=target['query'], matchType=target['mode']))
        result['prefix:' + tid] = f'{ARCHIVE}/cdx/search/cdx?{params}'
        # Test for a pre-existing capture time beyond the old URL-key cutoff.
        # This is a later index view, not an as-of reproduction of Lane D.
        end = datetime.fromisoformat(info['log'][-1]['utc']).strftime('%Y%m%d%H%M%S')
        params = urlencode(dict(output='json', collapse='digest', limit=-1, to=end,
                                url=target['query'], matchType=target['mode']))
        result['tail:' + tid] = f'{ARCHIVE}/cdx/search/cdx?{params}'
    if len(result) != 19:
        raise ValueError('unexpected supplemental scope')
    return result


def retrieve(url):
    # curl >= 7.83; -q disables user configuration, no -L or decompression.
    if not url.startswith(ARCHIVE + '/'):
        raise ValueError('expected a Wayback URL')
    with TemporaryDirectory() as tmp:
        output = Path(tmp) / 'body'
        cmd = ['curl', '-q', '-sS', '--proto', '=https', '--max-time', '75',
               '--max-filesize', '4000000', '-o', str(output),
               '-w', '%{response_code}\n%{url_effective}\n%{header_json}']
        for name, value in REQUEST_HEADERS.items():
            cmd.extend(['-H', f'{name}: {value}'])
        process = subprocess.run([*cmd, url], capture_output=True)
        if process.returncode:
            return dict(status=None, error='curl', code=process.returncode), None
        code, effective, fields = process.stdout.split(b'\n', 2)
        if effective.strip().decode('ascii') != url:
            raise ValueError('unexpected effective URL')
        body = output.read_bytes()
        if len(body) > 4_000_000:
            raise ValueError('oversize response')
        headers = {k.lower(): v for k, v in json.loads(fields).items() if k.lower() in KEEP}
        return dict(status=int(code), headers=headers, bytes=len(body),
                    sha256=sha256(body).hexdigest()), body


def utc():
    return datetime.now(timezone.utc).isoformat(timespec='seconds').replace('+00:00', 'Z')


def request(key, url):
    start = utc()
    metadata, body = retrieve(url)
    return dict(key=key, url=url, started_utc=start, retrieved_utc=utc(), **metadata), body


def store(objects, digest, body):
    path = objects / (digest + '.bin')
    if not path.exists():
        with path.open('xb') as stream:
            stream.write(body)


def completed_request(receipt, bodies):
    if receipt['key'] == '20140107125633':
        return receipt['status'] == 302
    if receipt['status'] != 200:
        return False
    if receipt['key'] in REPLAYS:
        return True
    try:
        return len(cdx(bodies[receipt['sha256']])) < LIMIT
    except ValueError:
        return False


def retry_after(record):
    """Absolute time, including a server-supplied HTTP date across restarts."""
    end = datetime.fromisoformat(record['retrieved_utc']).timestamp()
    value = record.get('headers', {}).get('retry-after', ['0'])[0]
    if value.isdecimal():
        return end + int(value)
    try:
        return parsedate_to_datetime(value).timestamp()
    except (TypeError, ValueError, OverflowError):
        raise ValueError(f'invalid Retry-After: {value}') from None


def collect(destination, urls, workers=1, previous=(), only=None, max_attempts=None):
    if workers not in (1, 2) or max_attempts is not None and not 1 <= max_attempts <= MAX_ATTEMPTS:
        raise ValueError('invalid collection bounds')
    keys = list(dict.fromkeys(only if only is not None else urls))
    if not set(keys) <= urls.keys():
        raise ValueError('unregistered request')
    destination = destination.resolve()
    if any(destination.is_relative_to(ROOT / d) for d in ('archive', 'corpus', 'puzzles', 'sources')):
        raise ValueError('choose a new directory outside preserved collections')
    destination.mkdir()
    objects = destination / 'objects'
    objects.mkdir()
    counts, completed, last = Counter(), set(), {}
    earliest = 0

    def remember(row, bodies):
        nonlocal earliest
        key = row['key']
        last[key] = row
        counts[key] += 1
        if completed_request(row, bodies):
            completed.add(key)
        earliest = max(earliest, retry_after(row))

    with (destination / 'requests.jsonl').open('xb') as log, ThreadPoolExecutor(workers) as pool:
        copied = set()
        for directory in previous:
            raw, entries, bodies = batch(directory, urls)
            lines = set(raw.splitlines())
            if copied & lines:
                raise ValueError('overlapping previous batches')
            copied.update(lines)
            for digest, body in bodies.items():
                store(objects, digest, body)
            log.write(raw)
            for row in entries:
                remember(row, bodies)
        log.flush()
        bounds = {k: max_attempts or min(counts[k] + 1, MAX_ATTEMPTS) for k in keys}
        pending, running = {}, set()

        def schedule(key):
            if key in completed or counts[key] >= bounds[key]:
                return
            if not counts[key]:
                pending[key] = 0
            elif last[key]['status'] in TRANSIENT:
                end = datetime.fromisoformat(last[key]['retrieved_utc']).timestamp()
                pending[key] = end + min(180, 15 * 2 ** (counts[key] - 1))

        for key in keys:
            schedule(key)
        failures = throttles = 0
        stop = None
        while running or (pending and not stop):
            delay = None
            if pending and not stop and len(running) < workers:
                # Give untried hosts priority; never queue two copies of one request.
                key = min(pending, key=lambda k: (counts[k], pending[k]))
                delay = max(earliest, pending[key]) - time.time()
                if delay > 300:
                    stop = 'long Retry-After'
                    continue
                if delay <= 0 or not running:
                    if delay > 0:
                        time.sleep(delay)
                    del pending[key]
                    running.add(pool.submit(request, key, urls[key]))
                    earliest = time.time() + SPACING
                    continue
            done, running = wait(running, timeout=delay, return_when=FIRST_COMPLETED)
            for future in done:
                record, body = future.result()
                if body is not None:
                    store(objects, record['sha256'], body)
                log.write((json.dumps(record) + '\n').encode('ascii'))
                log.flush()
                remember(record, {record.get('sha256'): body})
                key = record['key']
                schedule(key)
                status = record['status']
                print(counts[key], key, status, record.get('bytes', record.get('code')), flush=True)
                throttles += status == 429
                failures = failures + 1 if status is None or status >= 500 else 0
                if status == 429:
                    earliest = max(earliest, time.time() + 60 * throttles)
                if failures:
                    earliest = max(earliest, time.time() + min(120, 2 ** failures))
                if status in (401, 403) or failures >= 8 or throttles >= 2:
                    stop = 'service unavailable or access limited'
        print('Completed', len(set(keys) & completed), 'of', len(keys), 'requested keys;',
              sum(counts.values()), 'receipts including previous batches.', flush=True)
        if stop:
            raise SystemExit(f'{stop}; partial run retained.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path, help='new directory for receipts and objects')
    parser.add_argument('--workers', type=int, choices=(1, 2), default=1)
    parser.add_argument('--max-attempts', type=int, choices=range(1, MAX_ATTEMPTS + 1),
                        help='per-key total including history (default one more attempt, up to six)')
    parser.add_argument('--supplemental', action='store_true',
                        help='two time maps and seventeen Lane D metadata controls only')
    parser.add_argument('--only', nargs='+', help='registered capture tokens or CDX hosts to retry')
    parser.add_argument('--after', nargs='+', type=Path, default=[],
                        help='carry forward these earlier batches and skip completed requests')
    args = parser.parse_args()
    hosts = panel((HERE / 'PREREG.md').read_bytes())
    urls = queries(hosts)
    if args.supplemental:
        history, _, _ = historical_index(Inputs(ROOT), hosts)
        urls = supplemental(urls, history)
    if args.only and not set(args.only) <= urls.keys():
        parser.error('unknown M09 request')
    collect(args.destination, urls, args.workers, args.after, args.only, args.max_attempts)


if __name__ == '__main__':
    main()
