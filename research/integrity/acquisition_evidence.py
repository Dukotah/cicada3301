"""M06: complete acquisition witnesses, without rewriting M04 or archived inputs."""

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import re
import stat


ROOT = Path(__file__).resolve().parents[2]
LANE = 'corpus/A-primary-artifacts/'
BASELINE = 'research/integrity/SHA256.jsonl'
BASELINE_SHA256 = 'fcbaa4458a34cda771ad493f2150bab8bd2a6e6e382a75328a3836d6c5d16311'
LEGACY = 'research/integrity/acquisition.json'
LEGACY_SHA256 = '6398d1f565ff8242afe67f8313ecbc6b0645fb3ed41f4ad92f49cbb5b9dabf47'
REPORT = 'research/integrity/acquisition-evidence.json'
CODE = 'research/integrity/acquisition_evidence.py'
STATUS_ROW = re.compile(r'^(ok|!!)\s+(\d+)\s+(\d+)\s+(.+)$')


def safe_path(name, portable=True):
    """Validate paths before I/O; nonportable historical names can be lookup keys."""
    if (not isinstance(name, str) or not name or
            any(ord(c) < 32 or c in '\\:\x7f' for c in name) or
            name.startswith('/') or PurePosixPath(name).as_posix() != name):
        raise ValueError(f'unsafe path: {name!r}')
    devices = {'CON', 'PRN', 'AUX', 'NUL'} | {
        f'{prefix}{i}' for prefix in ('COM', 'LPT') for i in range(1, 10)}
    for part in name.split('/'):
        if (part in ('', '.', '..') or (portable and (
                part != part.rstrip(' .') or part.split('.')[0].upper() in devices or
                any(c in '<>"|?*' for c in part)))):
            raise ValueError(f'unsafe path: {name!r}')
    return name


def read_regular(root, name):
    """Check every component before opening; reject links and Windows junctions."""
    safe_path(name)
    path = Path(root).absolute()
    parts = ((), *[(part,) for part in name.split('/')])
    for index, part in enumerate(parts):
        path = path.joinpath(*part)
        info = path.lstat()
        if (stat.S_ISLNK(info.st_mode) or
                getattr(info, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
            raise ValueError(f'link or reparse point: {name}')
        expected = stat.S_ISREG if index == len(parts) - 1 else stat.S_ISDIR
        if not expected(info.st_mode):
            raise ValueError(f'unsupported file type: {name}')
    return path.read_bytes()


def fingerprint(data):
    return dict(bytes=len(data), sha256=sha256(data).hexdigest())


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f'duplicate JSON key: {key}')
        result[key] = value
    return result


def load_json(data):
    return json.loads(data, object_pairs_hook=unique_keys)


def baseline_entries(data):
    entries, folded = {}, set()
    for line in data.splitlines():
        row = load_json(line)
        if (type(row['bytes']) is not int or row['bytes'] < 0 or
                not re.fullmatch('[0-9a-f]{64}', row['sha256'])):
            raise ValueError('invalid baseline fingerprint')
        for name in row['paths']:
            safe_path(name)
            if name.casefold() in folded:
                raise ValueError(f'duplicate or case-colliding baseline path: {name}')
            folded.add(name.casefold())
            entries[name] = dict(bytes=row['bytes'], sha256=row['sha256'])
    return entries


def parse_logs(logs):
    """Keep every nonblank line, including malformed rows and summary lines."""
    rows = []
    for name, data in sorted(logs.items()):
        for line, decoded in enumerate(data.decode('utf-8', errors='surrogateescape').splitlines(), 1):
            original = decoded.encode('utf-8', errors='surrogateescape')
            raw = original.decode('utf-8', errors='replace')
            if not raw.strip():
                continue
            item = dict(input=LANE + name, line=line, raw=raw)
            if raw != decoded:
                item.update(decoding='invalid_utf8_preserved_as_hex', raw_bytes_hex=original.hex())
            if name.endswith('.tsv'):
                fields = raw.split('\t')
                item.update(kind='tsv', path=safe_path(fields[0], portable=False), fields=fields,
                            malformed=len(fields) < 2)
            elif match := STATUS_ROW.match(raw.strip()):
                status, http, size, name_in_log = match.groups()
                item.update(kind='ok' if status == 'ok' else 'error',
                            path=safe_path(name_in_log, portable=False), http=http, bytes=int(size))
                legacy_path = name_in_log.split()[0]
                if legacy_path != name_in_log:
                    item['legacy_path'] = legacy_path
            else:
                item['kind'] = 'summary' if raw.strip().startswith('manifest:') else 'unparsed'
            rows.append(item)
    return rows


def http_label(http):
    if http is None:
        return 'unreported'
    if str(http) == '000' or re.fullmatch('[45][0-9]{2}', str(http)):
        return 'error'
    if re.fullmatch('2[0-9]{2}', str(http)):
        return 'success'
    return 'other'


def assemble(entries, manifest, sources, logs, legacy):
    """Join by exact path. Basenames produce candidates, never provenance proof."""
    by_manifest, folded = {}, set()
    for index, row in enumerate(manifest['items']):
        name = safe_path(row['path'], portable=False)
        if name.casefold() in folded:
            raise ValueError(f'duplicate or case-colliding manifest path: {name}')
        folded.add(name.casefold())
        by_manifest[name] = index

    log_rows = parse_logs(logs)
    by_log, legacy_by_log = defaultdict(list), defaultdict(list)
    for index, row in enumerate(log_rows):
        if 'path' in row:
            by_log[row['path']].append(index)
            legacy_by_log[row.get('legacy_path', row['path'])].append(index)

    def observation(name):
        actual = entries.get(name)
        return dict(scope_presence='present' if actual is not None else 'absent',
                    observed=actual, observed_empty=actual['bytes'] == 0 if actual else None,
                    log_rows=by_log.get(name, []))

    payloads = []
    for index, row in enumerate(manifest['items']):
        name = row['path']
        actual = entries.get(name)
        if actual is None:
            match = 'absent'
        elif not row.get('sha256'):
            match = 'missing_recorded_digest'
        else:
            match = ('exact' if actual == dict(bytes=row.get('bytes'), sha256=row['sha256'])
                     else 'different')
        # The input hash/index identifies the unchanged full record, including headers.
        reported = {k: v for k, v in row.items() if k != 'response_headers'}
        payloads.append(dict(manifest_index=index, reported=reported, byte_match=match,
                             recorded_http_class=http_label(row.get('http_status')),
                             recorded_empty=row.get('bytes') == 0, **observation(name)))

    by_basename = defaultdict(list)
    for name in sorted(entries):
        by_basename[PurePosixPath(name).name].append(name)
    source_rows = []
    for name, record in sorted(sources.items()):
        if safe_path(name, portable=False) != PurePosixPath(name).name:
            raise ValueError(f'source key is not a basename: {name}')
        candidates = []
        for path in by_basename[name]:
            index = by_manifest.get(path)
            expected_url = (manifest['items'][index].get('source_url')
                            if index is not None else None)
            comparable = bool(record.get('source_url') and expected_url)
            candidates.append(dict(path=path, observed=entries[path], manifest_index=index,
                                   url_matches_manifest=(record['source_url'] == expected_url
                                                         if comparable else None)))
        resolution = ('unresolved' if not candidates else
                      'unique_basename' if len(candidates) == 1 else 'ambiguous_basename')
        source_rows.append(dict(basename=name, reported=record, resolution=resolution,
                                candidates=candidates))

    log_only = [dict(path=name, **observation(name))
                for name in sorted(by_log.keys() - by_manifest.keys())]
    never_logged = sorted(by_manifest.keys() - by_log.keys())
    legacy_log_only = [dict(path=name, log_rows=legacy_by_log[name])
                       for name in sorted(legacy_by_log.keys() - by_manifest.keys())]
    legacy_never_logged = sorted(by_manifest.keys() - legacy_by_log.keys())
    candidates = [c for r in source_rows for c in r['candidates']]
    kind_counts = Counter(r['kind'] for r in log_rows)
    byte_counts = Counter(r['byte_match'] for r in payloads)
    counts = dict(manifest_rows=len(payloads), payloads_present=sum(
        r['scope_presence'] == 'present' for r in payloads),
        payload_byte_matches=dict(sorted(byte_counts.items())),
        recorded_http_classes=dict(sorted(Counter(r['recorded_http_class'] for r in payloads).items())),
        recorded_suspect_payloads=sum(r['reported'].get('suspect') is True for r in payloads),
        recorded_failed_payloads=sum(r['reported'].get('failed') is True for r in payloads),
        recorded_empty_payloads=sum(r['recorded_empty'] for r in payloads),
        observed_empty_payloads=sum(r['observed_empty'] is True for r in payloads),
        source_keys=len(source_rows), source_resolutions=dict(sorted(Counter(
            r['resolution'] for r in source_rows).items())),
        source_candidates_in_manifest=sum(c['manifest_index'] is not None for c in candidates),
        source_url_comparisons=sum(c['url_matches_manifest'] is not None for c in candidates),
        source_url_mismatches=sum(c['url_matches_manifest'] is False for c in candidates),
        log_files=len(logs), log_nonblank_rows=len(log_rows), log_kinds=dict(sorted(kind_counts.items())),
        malformed_tsv_rows=sum(r.get('malformed', False) for r in log_rows),
        distinct_log_paths=len(by_log), log_only_paths=len(log_only),
        log_only_by_prefix=dict(sorted(Counter(r['path'].split('/')[0] for r in log_only).items())),
        manifest_paths_never_logged=len(never_logged),
        status_rows_with_space_in_path=sum('legacy_path' in r for r in log_rows),
        log_lines_with_decoding_errors=sum('raw_bytes_hex' in r for r in log_rows),
        unparsed_lines_over_160_characters=sum(r['kind'] == 'unparsed' and len(r['raw'].strip()) > 160
                                                for r in log_rows))

    # Compare the historical headline only; keep differences as data, not corrections.
    mp, fl = legacy['manifest_payloads'], legacy['fetch_logs']
    comparisons = [
        ('manifest_payloads.items_total', mp['items_total'], len(payloads)),
        ('manifest_payloads.payloads_committed', mp['payloads_committed'], counts['payloads_present']),
        ('manifest_payloads.fetch_records_without_committed_payload',
         mp['fetch_records_without_committed_payload'], byte_counts['absent']),
        ('manifest_payloads.committed.verified', mp['committed']['verified'], byte_counts['exact']),
        ('manifest_payloads.committed.digest_mismatch.paths',
         sorted(r['path'] for r in mp['committed']['digest_mismatch']),
         sorted(r['reported']['path'] for r in payloads if r['byte_match'] == 'different')),
        ('fetch_logs.paths_in_logs_not_in_manifest', fl['paths_in_logs_not_in_manifest'], len(legacy_log_only)),
        ('fetch_logs.manifest_paths_never_in_logs', fl['manifest_paths_never_in_logs'], len(legacy_never_logged)),
        ('fetch_logs.tsv_rows', fl['tsv_rows'], kind_counts['tsv']),
        ('fetch_logs.log_ok_rows', fl['log_ok_rows'], kind_counts['ok']),
        ('fetch_logs.log_error_rows', fl['log_error_rows'], kind_counts['error']),
        ('fetch_logs.unparsed_log_lines', fl['unparsed_log_lines'], kind_counts['unparsed']),
    ]
    mismatches = [dict(field=field, reported=reported, observed=observed)
                  for field, reported, observed in comparisons if reported != observed]
    coverage = [dict(field=field, total=total, stored_rows=len(stored),
                     omitted_rows=total - len(stored)) for field, total, stored in (
        ('manifest_payloads.fetch_only_sample', byte_counts['absent'], mp['fetch_only_sample']),
        ('fetch_logs.not_in_manifest_sample', len(legacy_log_only), fl['not_in_manifest_sample']),
        ('fetch_logs.error_rows', kind_counts['error'], fl['error_rows']),
        ('fetch_logs.unparsed_sample', kind_counts['unparsed'], fl['unparsed_sample']),
    )]
    return dict(counts=counts, manifest_payloads=payloads, source_candidates=source_rows,
                log_rows=log_rows, log_only_paths=log_only, manifest_never_logged=never_logged,
                legacy_path_interpretation=dict(
                    method='M04 first-whitespace-token path; retained for historical reproduction only',
                    distinct_log_paths=len(legacy_by_log), log_only_paths=legacy_log_only,
                    manifest_never_logged=legacy_never_logged),
                path_parse_changes=[dict(log_row=i, legacy_path=r['legacy_path'], path=r['path'],
                                         manifest_index=by_manifest.get(r['path']),
                                         tsv_log_rows=[j for j in by_log[r['path']]
                                                       if log_rows[j]['kind'] == 'tsv'])
                                    for i, r in enumerate(log_rows) if 'legacy_path' in r],
                legacy_only_path_tokens=sorted(legacy_by_log.keys() - by_log.keys()),
                legacy_comparisons=[dict(field=f, reported=a, observed=b) for f, a, b in comparisons],
                legacy_list_coverage=coverage, mismatches=mismatches)


def collect(root=ROOT, receipts=None):
    root = Path(root).absolute()
    inputs = []

    def read(name, expected, allow_crlf=False):
        original = data = read_regular(root, name)
        representation = 'exact_git_bytes'
        if allow_crlf and sha256(data).hexdigest() != expected['sha256']:
            candidate = data.replace(b'\r\n', b'\n')
            if sha256(candidate).hexdigest() != expected['sha256']:
                raise ValueError(f'pinned input differs: {name}')
            if data != candidate.replace(b'\n', b'\r\n'):
                raise ValueError(f'neither exact Git nor CRLF checkout bytes: {name}')
            data, representation = candidate, 'crlf_checkout_of_git_bytes'
        actual = fingerprint(data)
        if actual['sha256'] != expected['sha256'] or (
                'bytes' in expected and actual['bytes'] != expected['bytes']):
            raise ValueError(f'pinned input differs: {name}')
        item = dict(path=name, **actual)
        if allow_crlf:
            item['accepted_representations'] = dict(
                exact_git_bytes=actual, crlf_checkout_of_git_bytes=fingerprint(data.replace(b'\n', b'\r\n')))
            if receipts is not None:
                receipts.append(dict(path=name, representation=representation, observed=fingerprint(original)))
        inputs.append(item)
        return data

    baseline = read(BASELINE, dict(sha256=BASELINE_SHA256))
    entries = baseline_entries(baseline)
    lane_entries, documents, logs = {}, {}, {}
    for name, expected in sorted(entries.items()):
        if not name.startswith(LANE):
            continue
        data = read(name, expected)
        relative = name.removeprefix(LANE)
        lane_entries[relative] = expected
        if relative in ('MANIFEST.json', '_sources.json'):
            documents[relative] = load_json(data)
        elif PurePosixPath(relative).parent.as_posix() == '_logs' and relative.endswith(('.tsv', '.log')):
            logs[relative] = data
    legacy = load_json(read(LEGACY, dict(sha256=LEGACY_SHA256), allow_crlf=True))
    result = assemble(lane_entries, documents['MANIFEST.json'], documents['_sources.json'], logs, legacy)
    return dict(milestone='M06', generated_by=CODE,
                code_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                archive_snapshot='4821d6b4802f925e20faf60599cbf9d76670588c',
                starting_revision='4669a5377da0e56d3ec17bda285705ac2ead77e7',
                policy=dict(scope='Lane A paths in pinned M02-A baseline; additions outside scope ignored',
                            observations='Raw size/SHA-256 checked against baseline before any join',
                            paths='Historical names are opaque lookup keys; only portable baseline paths are opened',
                            sources='All exact-basename candidates retained; not proof of provenance',
                            logs='Every nonblank TSV/log line; invalid UTF-8 labelled with lossless line hex; 1-based str.splitlines witnesses',
                            status_paths='Complete remainder after status/HTTP/size; M04 first-token interpretation retained separately',
                            errors='Absent bytes, empty bytes, recorded HTTP errors and byte mismatches are distinct',
                            flags='Log error means the producer !! flag (failed or suspect); HTTP 2xx is not substantive/authenticity proof',
                            records='Manifest headers remain in the pinned input; other fields copied unchanged',
                            dates='Recorded dates retained; no independent publication date inferred',
                            legacy='M04 inputs/code/reports preserved; comparisons are not silent corrections'),
                legacy_byte_policy='Only downstream M04 JSON permits exact CRLF checkout reversal; both digests retained; actual representation printed as run receipt',
                inputs=sorted(inputs, key=lambda r: r['path']), **result)


def serialize(report):
    return (json.dumps(report, ensure_ascii=True, indent=2) + '\n').encode('ascii')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT, help='input root, including the pinned baseline/M04 report')
    parser.add_argument('--write', type=Path, metavar='NEW_FILE', help='write a new downstream report; never overwrite')
    args = parser.parse_args()
    try:
        receipts = []
        report = collect(args.root, receipts)
        data = serialize(report)
        if args.write:
            destination = args.write.resolve()
            if any(destination.is_relative_to((root / name).resolve())
                   for root in (args.root, ROOT)
                   for name in ('archive', 'corpus', 'puzzles', 'sources', 'liber-primus')):
                raise ValueError('choose a location outside the input trees')
            with args.write.open('xb') as stream:
                stream.write(data)
        elif read_regular(args.root, REPORT) != data:
            raise ValueError('acquisition-evidence.json differs; compare a fresh --write report')
        if report['mismatches']:
            raise ValueError('M04 headline mismatches; inspect the downstream report')
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f'acquisition_evidence: {error}\n')
    print(json.dumps(report['counts'], sort_keys=True))
    print(json.dumps(dict(input_representations=receipts), sort_keys=True))
    print('Saved new downstream report' if args.write else 'Reproduced complete acquisition witnesses')


if __name__ == '__main__':
    main()
