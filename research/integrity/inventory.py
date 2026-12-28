"""Verify archived bytes offline or create a separate reference for review."""

import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import stat
import sys


ROOT = Path(__file__).resolve().parents[2]
COLLECTIONS = ('archive', 'corpus', 'puzzles', 'sources')
REFERENCE = Path(__file__).with_name('SHA256.jsonl')


def files(path):
    info = path.lstat()
    if (stat.S_ISLNK(info.st_mode) or
            getattr(info, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
        raise ValueError(f'link or reparse point: {path}')
    if stat.S_ISDIR(info.st_mode):
        for child in path.iterdir():
            yield from files(child)
    elif stat.S_ISREG(info.st_mode):
        yield path
    else:
        raise ValueError(f'unsupported file type: {path}')


def fingerprint(path):
    with path.open('rb') as stream:
        return path.stat().st_size, hashlib.file_digest(stream, 'sha256').hexdigest()


def inventory(root):
    return {path.relative_to(root).as_posix(): fingerprint(path)
            for name in COLLECTIONS for path in files(root / name)}


def manifest(entries):
    groups = defaultdict(list)
    for path, (size, digest) in entries.items():
        groups[digest, size].append(path)
    return b''.join((json.dumps(dict(sha256=digest, bytes=size, paths=sorted(paths)))
                     + '\n').encode('ascii')
                    for (digest, size), paths in sorted(groups.items()))


def verify(entries, reference):
    if manifest(entries) == reference:
        return
    # Parse only for diagnostics. Never open a path supplied by the reference.
    try:
        expected = {path: (row['bytes'], row['sha256'])
                    for row in map(json.loads, reference.splitlines()) for path in row['paths']}
        for path in sorted(entries.keys() | expected.keys()):
            if entries.get(path) != expected.get(path):
                kind = ('missing' if path not in entries else
                        'unexpected' if path not in expected else 'changed')
                print(f'{kind}: {path!r}', file=sys.stderr)
    except (ValueError, KeyError, TypeError) as error:
        raise ValueError('invalid reference') from error
    raise ValueError('inventory differs from the canonical reference')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT, help='root of a clean export')
    parser.add_argument('--write', type=Path, metavar='NEW_FILE',
                        help='write a new manifest outside the collection instead of verifying')
    args = parser.parse_args()
    root = args.root.resolve()
    try:
        entries = inventory(root)
        if args.write:
            destination = args.write.resolve()
            if any(destination.is_relative_to(root / name) for name in COLLECTIONS):
                raise ValueError('choose a location outside the archive roots')
            with args.write.open('xb') as stream:
                stream.write(manifest(entries))
        else:
            verify(entries, REFERENCE.read_bytes())
    except (OSError, ValueError) as error:
        parser.exit(1, f'inventory: {error}\n')
    action = 'recorded' if args.write else 'verified'
    print(f'{action} {len(entries)} files, {len(set(entries.values()))} distinct contents, '
          f'{sum(size for size, digest in entries.values())} bytes')


if __name__ == '__main__':
    main()
