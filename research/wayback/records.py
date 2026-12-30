"""M09 evidence readers. Source labels in archive metadata are never opened."""

from collections import Counter, defaultdict
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import re
import stat
from typing import NamedTuple
from urllib.parse import urlsplit


BASELINE = 'research/integrity/SHA256.jsonl'
BASELINE_SHA = 'fcbaa4458a34cda771ad493f2150bab8bd2a6e6e382a75328a3836d6c5d16311'
D = 'corpus/D-archives/'
F5 = 'liber-primus/analysis/round43/F5-stored/'
F5_SCRIPT = 'ca84eff4864a78533ed50714952364670bd205cc93f2f46345f40cc92a199cc9'
F5_EMPTY = '37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570'
F5_INDEXES = {
    'auqg-cab': F5_EMPTY,
    'auqg-link': F5_EMPTY,
    'auqg-to': '72375f81bb28ee4b858f61c639df714f958a51534f26c2fc8084219f1e38dc75',
    'auqg-tor2web': '5ce057d714f230cc781ab3284a3f4547668d5ef09caa1769a6b6e076f15c0248',
    'cu34-to': 'e324e8e0490aa4a07f9c8a08581463ca581ad0dccd552299a5d2c41572b79fbb',
    'ky2k-to': '667e0aef58d0c50d127017c8cc332d6b62f4a074ca6182bd1198a6ad6e874c76',
}
M09 = 'research/wayback/'
CATALOG_SHA = 'b728b26d76c0d5fa96c80c7f4c93f2cdc97fea9bbc725f59d14d72e65c20d40f'


def load(data):
    def unique(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError('duplicate JSON key')
        return result
    return json.loads(data, object_pairs_hook=unique)


def read(root, name, expected=None):
    """Only fixed names, pinned baseline names or validated object hashes."""
    path = Path(root)
    if '' in name.split('/'):
        raise ValueError(f'unsafe path: {name}')
    for part in ['', *name.split('/')]:
        if part in ('.', '..') or ':' in part or '\\' in part:
            raise ValueError(f'unsafe path: {name}')
        path = path / part
        info = path.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError(f'link or reparse point: {path}')
    if not stat.S_ISREG(info.st_mode):
        raise ValueError(f'not a regular file: {name}')
    data = path.read_bytes()
    if expected is not None and sha256(data).hexdigest() != expected:
        raise ValueError(f'SHA-256 mismatch: {name}')
    return data


def batch(directory, urls, pin=None):
    """Read a complete log and bind every receipt to the exact raw object."""
    log = read(directory, 'requests.jsonl', pin)
    if not log or not log.endswith(b'\n'):
        raise ValueError('missing or incomplete request log')
    entries, bodies = [], {}
    for n, line in enumerate(log.splitlines(), 1):
        r = load(line)
        key = r['key']
        # The compact CDX retry omits the optional limit/resume-key flags.
        if key not in urls or r['url'] not in (urls[key], urls[key].removesuffix('&limit=5000&showResumeKey=true')):
            raise ValueError(f'unregistered request at line {n}')
        for field in ('started_utc', 'retrieved_utc'):
            datetime.strptime(r[field], '%Y-%m-%dT%H:%M:%SZ')
        if r['started_utc'] > r['retrieved_utc']:
            raise ValueError('inverted retrieval interval')
        if r['status'] is not None:
            if type(r['status']) is not int or not 100 <= r['status'] <= 599:
                raise ValueError('invalid HTTP status')
            digest = r['sha256']
            if not re.fullmatch('[0-9a-f]{64}', digest):
                raise ValueError('invalid object digest')
            if digest not in bodies:
                bodies[digest] = read(directory, f'objects/{digest}.bin', digest)
            if r['bytes'] != len(bodies[digest]):
                raise ValueError(f'wrong byte count at line {n}')
        elif 'error' not in r or 'sha256' in r or 'bytes' in r:
            raise ValueError('expected a transport failure without a body')
        entries.append(r)
    return log, entries, bodies


class Inputs:
    def __init__(self, root):
        self.root = root
        self.files = {}
        self.baseline = {}
        for line in self.get(BASELINE, BASELINE_SHA).splitlines():
            entry = load(line)
            for path in entry['paths']:
                self.baseline[path] = entry['sha256']

    def get(self, path, pin=None):
        if path.startswith('corpus/'):
            pin = self.baseline[path]
        data = read(self.root, path, pin)
        self.files[path] = dict(bytes=len(data), sha256=sha256(data).hexdigest())
        return data

    def lines(self, name):
        return enumerate(map(load, self.get(D + name).splitlines()), 1)


def container_catalog(inputs, replays):
    """Join the replay source headers to public IA file metadata, never the WARCs."""
    catalog = {}
    folder = M09 + 'catalog/'
    for line in inputs.get(folder + 'catalog.jsonl', CATALOG_SHA).splitlines():
        request = load(line)
        item = request['key']
        if request['url'] != f'https://archive.org/metadata/{item}/files' or request['status'] != 200:
            raise ValueError('unexpected item catalog receipt')
        data = inputs.get(folder + item + '.bin', request['sha256'])
        if len(data) != request['bytes']:
            raise ValueError('catalog size mismatch')
        catalog[item] = load(data)['result']
    for group in replays.values():
        for record in group:
            if not record.get('exact_recovery'):
                continue
            sources = record['request']['headers'].get('x-archive-src', [])
            record['catalog_matches'] = [dict(item=item, index=i, file=f)
                                         for item, files in catalog.items() for i, f in enumerate(files)
                                         if item + '/' + f['name'] in sources]


class Row(NamedTuple):
    urlkey: str
    timestamp: str
    original: str
    mimetype: str
    statuscode: str
    digest: str
    length: str

    @property
    def key(self):
        return self.timestamp, self.original


def cdx(body):
    data = load(body)
    if data == []:
        return []
    if not isinstance(data, list) or data[0] != list(Row._fields):
        raise ValueError('unexpected CDX header')
    rows = []
    for fields in data[1:]:
        if not isinstance(fields, list) or len(fields) != 7 or not all(isinstance(x, str) for x in fields):
            raise ValueError('malformed CDX row or continuation')
        row = Row(*fields)
        parts = urlsplit(row.original)
        if not (re.fullmatch('[0-9]{14}', row.timestamp) and parts.hostname and parts.scheme in ('http', 'https')
                and re.fullmatch('[0-9]{3}|-', row.statuscode)
                and re.fullmatch('[A-Z2-7]{32}|-', row.digest)
                and re.fullmatch('[0-9]+|-', row.length)):
            raise ValueError('invalid CDX field')
        datetime.strptime(row.timestamp, '%Y%m%d%H%M%S')
        rows.append(row)
    return rows


def differing(rows):
    return [field for field in Row._fields if len({getattr(row, field) for row in rows}) > 1]


def round43(inputs):
    # Read the archived query labels as text. Never run the collector.
    script = inputs.get(F5 + 'cdx_fetch.sh', F5_SCRIPT).decode()
    for tag, digest in F5_INDEXES.items():
        target = f'onion-{tag}'
        host = script.split(f'q {target} "')[1].split('&matchType=domain')[0]
        path = F5 + f'cdx/{target}.json'
        yield host, path, cdx(inputs.get(path, digest))


def panel_sources(inputs, hosts):
    """Point from each preregistered label to its first eligible wiki occurrence."""
    labels = {h.split('.')[0] for h in hosts}
    witnesses = {}
    for export, title in [('01780', 'What Happened'), ('00840', 'The second chance (2012)'),
                          ('00000', 'CICADA 3301 2014 PUZZLE FACTS PART 5')]:
        path = f'corpus/C-community/wikis/uncovering-cicada/export_cur_{export}.xml'
        current = ''
        for i, line in enumerate(inputs.get(path).decode().split('\n'), 1):
            if '<title>' in line:
                current = line.split('<title>')[1].split('</title>')[0]
            if not current.startswith(title):
                continue
            for label in re.findall(r'\b([a-z2-7]{16})\.onion\b', line.lower()):
                if label in labels:
                    witnesses.setdefault(label, dict(path=path, line=i, title=current))
    if set(witnesses) != labels:
        raise ValueError('missing panel source')
    return witnesses


def historical_index(inputs, hosts):
    """Reconcile the full saved index as a multiset, retaining the M09 subset."""
    targets = {r[0]: r[1] for r in (line.split('\t') for line in
               inputs.get(D + 'targets.tsv').decode().splitlines())}
    logs = defaultdict(list)
    for n, line in enumerate(inputs.get(D + 'logs/cdx.log').decode().splitlines(), 1):
        stamp, tid, status, count, url = line.split('\t')
        logs[tid].append(dict(line=n, utc=stamp, status=status, count=count, url=url))
    by_key = defaultdict(list)
    saved = {}
    nonempty = defaultdict(list)
    files = set()
    at_limit = []
    log_disagreements = []
    for path in sorted(inputs.baseline):
        if not path.startswith(D + 'cdx/') or not path.endswith('.json'):
            continue
        tid = Path(path).stem
        files.add(tid)
        rows = cdx(inputs.get(path))
        successful = [r['count'] for r in logs[tid] if r['status'] == '200']
        if successful != [str(len(rows))]:
            log_disagreements.append(dict(target=tid, counts=successful, rows=len(rows)))
        if len(rows) == 3000:
            at_limit.append(tid)
        if rows:
            nonempty[inputs.baseline[path]].append(tid)
        if targets[tid] in hosts:
            saved[targets[tid]] = dict(target=tid, rows=rows, log=logs[tid])
        for number, row in enumerate(rows, 1):
            by_key[row.key].append((tid, number, row))

    timeline = load(inputs.get(D + 'TIMELINE.json'))
    seen = Counter((c['ts'], url, c['mime'], c['status'], c['digest'], c['len'])
                   for url, item in timeline.items() for c in item['captures'])
    raw = Counter(r[1:] for group in by_key.values() for _, _, r in group)
    if seen != raw:
        raise ValueError('Lane D timeline differs from raw CDX multiset')
    conflicts = []
    for key, group in sorted(by_key.items()):
        fields = differing([r for _, _, r in group]) if len(group) > 1 else []
        if fields:
            conflicts.append(dict(key=key, fields=fields, witnesses=[
                dict(target=tid, row=n, **r._asdict()) for tid, n, r in group]))
    summary = dict(targets=len(targets), saved_files=len(files), missing_targets=sorted(targets.keys() - files),
                   at_3000_rows=at_limit, log_count_disagreements=log_disagreements,
                   urls=len(timeline), rows=raw.total(), distinct_keys=len(by_key),
                   timeline_multiset_equal=True, duplicate_keys=sum(len(v) > 1 for v in by_key.values()),
                   identical_row_excess=sum(len(v) - len({r for _, _, r in v}) for v in by_key.values()),
                   identical_nonempty_files=[v for v in nonempty.values() if len(v) > 1],
                   conflicting_keys=conflicts)
    return summary, saved, timeline


def historical_fetches(inputs, keys, bodies, timeline):
    """Do not dereference manifest paths, or let one request overwrite another."""
    manifest = load(inputs.get(D + 'MANIFEST.json'))
    catalog = defaultdict(list)
    for index, entry in enumerate(manifest['files']):
        catalog[entry['path']].append(index)
    jobs = defaultdict(list)
    planned = load(inputs.get(D + 'fetchjobs.json'))
    for index, job in enumerate(planned):
        jobs[job['ts'], job['url']].append(index)
        claim = dict(ts=job['ts'], status=job['status'], mime=job['mime'],
                     digest=job['digest'], len=job['cdx_len'])
        if claim not in timeline[job['url']]['captures']:
            raise ValueError(f'no matching saved CDX metadata for job {index}')
    failures = defaultdict(list)
    for n, r in inputs.lines('logs/fetch_fail.jsonl'):
        failures[r['capture_timestamp'], r['original_url']].append(dict(line=n, **r))
    paths = defaultdict(list)
    receipts = defaultdict(list)
    status_differences = []
    matches = defaultdict(list)
    outcomes = defaultdict(list)
    item_lines = []
    normalized = list(inputs.lines('manifest_normalised.jsonl'))
    rows = list(inputs.lines('manifest.jsonl'))
    for (n, r), (_, other) in zip(rows, normalized, strict=True):
        if not r.items() <= other.items():
            raise ValueError(f'normalized manifest mismatch at line {n}')
        path = r['path']
        key = (r['capture_timestamp'], r['original_url'])
        if 'cdx_digest' in r:
            outcomes[key].append(n)
        elif r['group'] == 'archive.org-item':
            item_lines.append(n)
        else:
            raise ValueError(f'unknown manifest source at line {n}')
        paths[path].append(dict(line=n, key=key, sha256=r['sha256'], retrieved_utc=r['retrieved_utc']))
        if r['sha256'] in bodies and len(bodies[r['sha256']]) == r['bytes']:
            matches[r['sha256']].append(dict(line=n, key=key, bytes=r['bytes'],
                                               status=r['http_status'], path=path))
        if key in keys:
            comparisons = []
            for index in catalog.get(path, []):
                entry = manifest['files'][index]
                fields = sorted(k for k in entry.keys() & r.keys() if entry[k] != r[k])
                comparisons.append(dict(index=index, differing_fields=fields))
            receipts[key].append(dict(line=n, catalog=comparisons, in_baseline=D + path in inputs.baseline, **r))
        if 'cdx_statuscode' in r and str(r['http_status']) != r['cdx_statuscode']:
            status_differences.append(dict(line=n, key=key, cdx=r['cdx_statuscode'], replay=r['http_status']))
    collisions = [dict(path=path, requests=group, catalog_indices=catalog.get(path, []))
                  for path, group in paths.items() if len(group) > 1]
    summary = dict(jobs=len(planned), job_keys=len(jobs), jobs_with_cdx_claim=len(planned),
                   manifest_lines=len(rows), wayback_lines=len(rows) - len(item_lines),
                   wayback_manifest_keys=len(outcomes), archive_org_item_lines=item_lines,
                   wayback_http_status=Counter(str(r['http_status']) for _, r in rows if 'cdx_digest' in r),
                   failure_keys=len(failures), both_outcomes=sorted(outcomes.keys() & failures.keys()),
                   missing_outcomes=sorted(jobs.keys() - outcomes.keys() - failures.keys()),
                   unplanned_outcomes=sorted((outcomes.keys() | failures.keys()) - jobs.keys()),
                   catalog_files=len(manifest['files']), paths=len(paths), shared_paths=collisions,
                   baseline_capture_paths=sum(p.startswith(D + 'captures/') for p in inputs.baseline),
                   catalog_capture_paths=sum(p.startswith('captures/') for p in catalog),
                   matching_m09_objects=matches, cdx_vs_replay_status=status_differences)
    return summary, jobs, receipts, failures
