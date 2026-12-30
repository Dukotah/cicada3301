"""Compare preserved historical file inventories with an offline export."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path, PurePosixPath
import re

if __package__:
    from . import inventory
else:
    import inventory


BASELINE = Path(__file__).with_name('historical.jsonl')
CAPSULE = 'liber-primus/handoff/capsule/MANIFEST.json'
CAPSULE_SHA256 = '219ed9f8fbeaee6bec40b714c78d7f2be0c19a597788452a1ae6c23f1bc144e0'
SOURCES = {
    'A': ('corpus/A-primary-artifacts/MANIFEST.json', 'items'),
    'A-sign': ('corpus/A-primary-artifacts/SIGNATURES.json', 'messages'),
    'B': ('corpus/B-liber-primus/MANIFEST.json', 'fetched'),
    'B-derived': ('corpus/B-liber-primus/MANIFEST.json', 'derived_in_repo'),
    'C': ('corpus/C-community/MANIFEST.json', 'files'),
    'D': ('corpus/D-archives/MANIFEST.json', 'files'),
    'F': ('corpus/F-press-academic/MANIFEST.json', 'files'),
    'G': ('corpus/G-forensics/TARGETS.json', None),
    'H': ('corpus/H-branch-recovery/RECOVERED.json', 'files'),
    'capsule': (CAPSULE, 'items'),
}


def claim(source, index, row):
    result = dict(source=source, index=index)
    if source == 'capsule' and row['path'] is None and row['status'] == 'derived':
        return dict(result, status='non-file')
    path = row[{'A-sign': 'file', 'H': 'recovered_to'}.get(source, 'path')]
    if source == 'G':
        path = path.partition('/cicada3301/')[2]
    if (not path or '\\' in path or ':' in path or '..' in path.split('/') or
            path.startswith('/') or PurePosixPath(path).as_posix() != path):
        raise ValueError(f'invalid path at {source}[{index}]')
    if source in ('A', 'A-sign', 'C', 'D', 'F'):
        path = (PurePosixPath(SOURCES[source][0]).parent / path).as_posix()
    result['path'] = path
    for key in ('http_status', 'suspect', 'is_derived', 'provenance_confidence'):
        if key in row:
            result[key] = row[key]
    if source in ('C', 'D', 'F'):
        result['provenance'] = row['provenance']
    if source == 'capsule':
        result['recorded_status'] = row['status']
    size = row['size' if source == 'G' else 'bytes']
    digest = row['sha256']
    if source == 'A' and row['http_status'] == '000' and size == 0 and not digest:
        return dict(result, status='failed')
    if type(size) is not int or size < 0 or not re.fullmatch('[0-9a-f]{64}', digest or ''):
        raise ValueError(f'invalid fingerprint at {source}[{index}]')
    return dict(result, bytes=size, sha256=digest)


def compare(root, entries, claims):
    copies = {}
    for path, pair in sorted(entries.items()):
        copies.setdefault(pair, path)
    converted = {}
    for item in claims:
        if 'status' in item:
            continue
        path = item['path']
        expected = item['bytes'], item['sha256']
        actual = entries.get(path)
        if actual == expected:
            item['status'] = 'exact'
            continue
        item['status'] = 'missing'
        if actual is not None:
            item['actual_bytes'], item['actual_sha256'] = actual
            if path not in converted:
                data = (root / path).read_bytes().replace(b'\n', b'\r\n')
                converted[path] = len(data), hashlib.sha256(data).hexdigest()
            item['status'] = 'crlf' if converted[path] == expected else 'different'
        if expected in copies:
            item['exact_copy'] = copies[expected]
    # Only test LF expansion at existing mismatched paths, never fabricate missing files.
    expanded = {}
    for path, pair in sorted(converted.items()):
        expanded.setdefault(pair, path)
    for item in claims:
        if item['status'] in ('missing', 'different') and 'exact_copy' not in item:
            match = expanded.get((item['bytes'], item['sha256']))
            if match:
                item['crlf_copy'] = match
    return claims


def reconcile(root):
    entries = inventory.inventory(root)
    inventory.verify(entries, inventory.REFERENCE.read_bytes())
    # Only use externally named paths as lookup keys within an enumerated tree.
    outside = {p.relative_to(root).as_posix(): p for p in inventory.files(root / 'liber-primus')}
    if CAPSULE not in outside or inventory.fingerprint(outside[CAPSULE])[1] != CAPSULE_SHA256:
        raise ValueError('capsule inventory missing or changed')
    claims = []
    for source, (name, field) in SOURCES.items():
        data = json.loads((root / name).read_bytes())
        rows = data[field] if field else data
        claims.extend(claim(source, i, row) for i, row in enumerate(rows))
    for path in {r.get('path') for r in claims} & outside.keys():
        entries[path] = inventory.fingerprint(outside[path])
    return compare(root, entries, claims)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=inventory.ROOT)
    parser.add_argument('--write', type=Path, metavar='NEW_FILE', help='save a new report for review')
    args = parser.parse_args()
    try:
        claims = reconcile(args.root.resolve())
        report = b''.join((json.dumps(row, sort_keys=True) + '\n').encode('ascii') for row in claims)
        if args.write:
            if any(args.write.resolve().is_relative_to(args.root.resolve() / name)
                   for name in (*inventory.COLLECTIONS, 'liber-primus')):
                raise ValueError('choose a location outside the input trees')
            with args.write.open('xb') as stream:
                stream.write(report)
        elif report != BASELINE.read_bytes():
            raise ValueError('historical reconciliation changed, compare a fresh --write report')
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f'reconcile: {error}\n')
    for source in SOURCES:
        counts = Counter(r['status'] for r in claims if r['source'] == source)
        print(source, sum(counts.values()), dict(counts))
    print('Saved new report' if args.write else 'Reproduced recorded outcomes including gaps')


if __name__ == '__main__':
    main()
