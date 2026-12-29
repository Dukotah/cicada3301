"""M07: audit saved capture-index witnesses without retrieving archived payloads."""

import argparse
from collections import Counter, defaultdict
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import re
from urllib.parse import urlsplit

if __package__:
    from . import acquisition_evidence as evidence
else:
    import acquisition_evidence as evidence


ROOT = Path(__file__).resolve().parents[2]
LANE = evidence.LANE
BASELINE = evidence.BASELINE
BASELINE_SHA256 = evidence.BASELINE_SHA256
HELPER_SHA256 = '30933cf09d0932915b95881ff1675741d6d16055cd987d40d153ce575902e6f5'
PREREG = 'research/integrity/CDX-PREREG.md'
PREREG_SHA256 = 'de3b6a3a0758c67fa2ab381b065599beca9d96025baf76cfc06adcf2d73110a8'
REGISTRATION_COMMIT = 'b20da884a2afc67710c886b0b21ce5c4e73a4fa3'
REPORT = 'research/integrity/cdx.json'
CODE = 'research/integrity/cdx.py'
CAPTURE_URL = re.compile(r'(?i:https?://web\.archive\.org)/web/(\d{14})([a-zA-Z][a-zA-Z0-9]*_)?/(.+)')
LABELS = ('retrieved_utc', 'http_status', 'bytes', 'sha256', 'is_derived', 'suspect', 'failed', 'notes')


def timestamp_utc(value):
    if not re.fullmatch('[0-9]{14}', value):
        raise ValueError('not an explicit 14-digit capture timestamp')
    date = datetime(int(value[:4]), int(value[4:6]), int(value[6:8]),
                    int(value[8:10]), int(value[10:12]), int(value[12:14]))
    return date.isoformat(timespec='seconds') + 'Z'


def http_url(value):
    if not isinstance(value, str) or any(c.isspace() or ord(c) < 32 for c in value):
        return False
    try:
        parts = urlsplit(value)
        return parts.scheme in ('http', 'https') and bool(parts.hostname)
    except ValueError:
        return False


def lines(data):
    """Keep physical line numbers; invalid UTF-8 has a lossless byte witness."""
    for number, original in enumerate(data.splitlines(), 1):
        raw = original.decode('utf-8', errors='replace')
        if not raw.strip():
            continue
        row = dict(line=number, raw=raw)
        try:
            original.decode('utf-8')
        except UnicodeDecodeError:
            row.update(decoding='invalid_utf8_preserved_as_hex', raw_bytes_hex=original.hex())
        yield row


def record_class(mime, status):
    if mime == 'warc/revisit':
        return 'revisit'
    if status == '-':
        return 'missing_http_status'
    return {'1': 'informational', '2': 'success', '3': 'redirect',
            '4': 'http_error', '5': 'http_error'}.get(status[:1], 'unknown')


def parse_indexes(indexes):
    rows = []
    for name, data in sorted(indexes.items()):
        for row in lines(data):
            row.update(input=name, row_index=len(rows), fields=row['raw'].split())
            issues = ['invalid_utf8'] if 'raw_bytes_hex' in row else []
            if len(row['fields']) != 6:
                issues.append('expected_six_fields')
            else:
                timestamp, original, mime, status, digest, length = row['fields']
                row.update(timestamp=timestamp, original_url=original, mime=mime,
                           http_status=status, digest_token=digest, cdx_length_token=length)
                try:
                    row['capture_utc'] = timestamp_utc(timestamp)
                except ValueError:
                    issues.append('invalid_timestamp')
                if not http_url(original):
                    issues.append('invalid_original_url')
                if mime != '-' and not re.fullmatch(r'[A-Za-z0-9!#$&^_.+-]+(?:/[A-Za-z0-9!#$&^_.+-]+)?', mime):
                    issues.append('invalid_mime_token')
                if status != '-' and not re.fullmatch('[1-5][0-9]{2}', status):
                    issues.append('invalid_http_status')
                if digest != '-' and not re.fullmatch('[A-Z2-7]{32}', digest):
                    issues.append('invalid_digest_token')
                if length != '-' and not re.fullmatch('[0-9]+', length):
                    issues.append('invalid_length_token')
                else:
                    # Retain the decimal string; no payload-size interpretation or integer limit.
                    row['reported_cdx_length'] = length if length != '-' else None
                row['record_class'] = record_class(mime, status)
            row.update(issues=issues, eligible_for_join=not issues)
            rows.append(row)
    return rows


def capture_reference(url):
    if url is None:
        return dict(kind='missing_url')
    if not http_url(url):
        return dict(kind='invalid_url')
    if urlsplit(url).hostname != 'web.archive.org':
        return dict(kind='non_wayback_url')
    match = CAPTURE_URL.fullmatch(url)
    if not match:
        return dict(kind='unsupported_wayback_url', reason='not_an_explicit_capture_wrapper')
    timestamp, modifier, original = match.groups()
    try:
        utc = timestamp_utc(timestamp)
    except ValueError:
        return dict(kind='unsupported_wayback_url', reason='invalid_capture_timestamp')
    if not http_url(original):
        return dict(kind='unsupported_wayback_url', reason='invalid_original_url')
    return dict(kind='capture_reference', timestamp=timestamp, capture_utc=utc,
                modifier=modifier or '', original_url=original)


def acquisition_references(manifest, tsvs):
    result, seen = [], set()
    for index, row in enumerate(manifest['items']):
        name = evidence.safe_path(row['path'], portable=False)
        if name.casefold() in seen:
            raise ValueError(f'duplicate or case-colliding manifest path: {name}')
        seen.add(name.casefold())
        for field in ('source_url', 'effective_url'):
            url = row.get(field)
            result.append(dict(input=LANE + 'MANIFEST.json', manifest_index=index, path=name,
                               field=field, url=url, reported={k: row[k] for k in LABELS if k in row},
                               **capture_reference(url)))
    for name, data in sorted(tsvs.items()):
        for row in lines(data):
            fields = row['raw'].split('\t')
            url = fields[1] if len(fields) > 1 else None
            row.update(input=name, path=evidence.safe_path(fields[0], portable=False),
                       field='tsv_url', fields=fields, url=url, malformed=len(fields) < 2)
            row.update(capture_reference(url))
            if 'raw_bytes_hex' in row:
                row.update(kind='invalid_encoding', reason='invalid_utf8_in_tsv')
            result.append(row)
    return result


def assemble(indexes, manifest, tsvs):
    rows = parse_indexes(indexes)
    by_key, by_original, by_time = defaultdict(list), defaultdict(list), defaultdict(list)
    for row in rows:
        if row['eligible_for_join']:
            index = row['row_index']
            by_key[row['timestamp'], row['original_url']].append(index)
            by_original[row['original_url']].append(index)
            by_time[row['timestamp']].append(index)
    references = acquisition_references(manifest, tsvs)
    for index, ref in enumerate(references):
        ref['reference_index'] = index
        if ref['kind'] != 'capture_reference':
            continue
        key = ref['timestamp'], ref['original_url']
        exact = by_key.get(key, [])
        other = [i for i in by_original.get(ref['original_url'], [])
                 if rows[i]['timestamp'] != ref['timestamp']]
        ref.update(exact_rows=exact, other_timestamp_rows=other,
                   join_status=('exact_saved_capture' if exact else
                                'other_captures_only' if other else 'no_saved_original_url'))

    duplicate_keys = []
    for (timestamp, original), indices in sorted(by_key.items()):
        if len(indices) > 1:
            claims = {tuple(rows[i][k] for k in ('mime', 'http_status', 'digest_token', 'cdx_length_token'))
                      for i in indices}
            duplicate_keys.append(dict(timestamp=timestamp, original_url=original,
                                       row_indices=indices, conflicting_claims=len(claims) > 1))
    file_summaries = []
    for name in sorted(indexes):
        own = [r for r in rows if r['input'] == name]
        times = [r['timestamp'] for r in own if r['eligible_for_join']]
        file_summaries.append(dict(input=name, nonblank_rows=len(own),
                                   eligible_rows=len(times), malformed_rows=len(own) - len(times),
                                   first_capture=min(times) if times else None,
                                   last_capture=max(times) if times else None,
                                   record_classes=dict(sorted(Counter(
                                       r.get('record_class', 'unparsed') for r in own).items()))))
    captures = [r for r in references if r['kind'] == 'capture_reference']
    requested = {(r['timestamp'], r['original_url']) for r in captures}
    return dict(
        counts=dict(index_files=len(indexes), index_nonblank_rows=len(rows),
                    eligible_index_rows=sum(r['eligible_for_join'] for r in rows),
                    malformed_index_rows=sum(not r['eligible_for_join'] for r in rows),
                    index_record_classes=dict(sorted(Counter(
                        r.get('record_class', 'unparsed') for r in rows).items())),
                    index_rows_with_missing_digest=sum(r.get('digest_token') == '-' for r in rows),
                    index_rows_with_missing_length=sum(r.get('cdx_length_token') == '-' for r in rows),
                    duplicate_capture_key_groups=len(duplicate_keys),
                    conflicting_capture_key_groups=sum(r['conflicting_claims'] for r in duplicate_keys),
                    tsv_files=len(tsvs), manifest_items=len(manifest['items']), url_references=len(references),
                    reference_kinds=dict(sorted(Counter(r['kind'] for r in references).items())),
                    capture_reference_joins=dict(sorted(Counter(r['join_status'] for r in captures).items())),
                    capture_joins_by_field=dict(sorted(Counter(
                        r['field'] + ':' + r['join_status'] for r in captures).items())),
                    exact_reference_witness_classes=dict(sorted(Counter(
                        rows[i]['record_class'] for r in captures for i in r['exact_rows']).items())),
                    unique_requested_captures=len(requested),
                    unique_requested_captures_with_exact_rows=sum(key in by_key for key in requested),
                    tsv_rows_with_missing_url=sum(r.get('malformed', False) for r in references),
                    lines_with_decoding_errors=sum('raw_bytes_hex' in r for r in (*rows, *references))),
        index_files=file_summaries, index_rows=rows, references=references,
        duplicate_capture_keys=duplicate_keys,
        equal_timestamp_groups=[dict(timestamp=time, row_indices=indices)
                                for time, indices in sorted(by_time.items()) if len(indices) > 1])


def collect(root=ROOT):
    inputs = []

    def read(name, expected):
        data = evidence.read_regular(root, name)
        actual = evidence.fingerprint(data)
        if actual['sha256'] != expected['sha256'] or (
                'bytes' in expected and actual['bytes'] != expected['bytes']):
            raise ValueError(f'pinned input differs: {name}')
        inputs.append(dict(path=name, **actual))
        return data

    helper_digest = sha256(Path(evidence.__file__).read_bytes()).hexdigest()
    if helper_digest != HELPER_SHA256:
        raise ValueError('M06 helper code differs from the registered version')
    read(PREREG, dict(sha256=PREREG_SHA256))
    entries = evidence.baseline_entries(read(BASELINE, dict(sha256=BASELINE_SHA256)))
    manifest_name = LANE + 'MANIFEST.json'
    manifest = evidence.load_json(read(manifest_name, entries[manifest_name]))
    indexes, tsvs = {}, {}
    for name, expected in sorted(entries.items()):
        path = PurePosixPath(name)
        if path.parent.as_posix() != LANE + '_logs':
            continue
        if path.match('cdx_*.txt'):
            indexes[name] = read(name, expected)
        elif path.suffix == '.tsv':
            tsvs[name] = read(name, expected)
    return dict(milestone='M07', generated_by=CODE,
                code_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                helper=dict(path=evidence.CODE, sha256=helper_digest),
                starting_revision='f8a51d2a284dee354817bdf280ef37243e89e3e8',
                registration_commit=REGISTRATION_COMMIT,
                archive_snapshot='4821d6b4802f925e20faf60599cbf9d76670588c',
                policy=dict(scope='Pinned Lane A CDX, manifest and TSV inputs only; no payloads opened',
                            matching='Exact timestamp and original URL text; no normalization or nearest capture',
                            interpretation='Index witnesses only; no payload/authenticity/publication claim',
                            missing='No exact witness means only absence from the saved index subset',
                            length='Reported CDX length retained; never equated with local payload bytes',
                            duplicates='Every line and reference retained; no deduplication by time or digest',
                            errors='Revisits, redirects, HTTP errors, missing fields and malformed lines remain distinct',
                            dates='Index capture metadata and acquisition dates are separate, not publication dates'),
                inputs=sorted(inputs, key=lambda r: r['path']), **assemble(indexes, manifest, tsvs))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT, help='root containing pinned evidence and registration')
    parser.add_argument('--write', type=Path, metavar='NEW_FILE', help='create a new downstream report; never overwrite')
    args = parser.parse_args()
    try:
        report = collect(args.root)
        data = evidence.serialize(report)
        if args.write:
            destination = args.write.resolve()
            if any(destination.is_relative_to((root / name).resolve())
                   for root in (args.root, ROOT)
                   for name in ('archive', 'corpus', 'puzzles', 'sources', 'liber-primus')):
                raise ValueError('choose a location outside the original-evidence roots')
            with args.write.open('xb') as stream:
                stream.write(data)
        elif evidence.read_regular(args.root, REPORT) != data:
            raise ValueError('cdx.json differs; compare a fresh --write report')
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f'cdx: {error}\n')
    print(json.dumps(report['counts'], sort_keys=True))
    print('Saved new capture-index evidence' if args.write else 'Reproduced saved capture-index evidence')


if __name__ == '__main__':
    main()
