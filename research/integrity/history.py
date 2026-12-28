"""Find historical file evidence using only local objects reachable from the baseline."""

import argparse
from collections import Counter, defaultdict
import hashlib
import json
import os
from pathlib import Path
import subprocess


BASE = '4821d6b4802f925e20faf60599cbf9d76670588c'
CLAIMS = Path(__file__).with_name('historical.jsonl')
CLAIMS_SHA256 = '4ef17f08c0b6b5b44dd954c26908ce5e763bd121cb24fe1940fabb2c3d4cf1fb'
REPORT = Path(__file__).with_name('history.json')
GIT = ['git', '--no-replace-objects']
ENV = dict(os.environ, GIT_NO_LAZY_FETCH='1', GIT_TERMINAL_PROMPT='0')


def git(*args, data=None):
    return subprocess.check_output([*GIT, *args], env=ENV, input=data)


def changes(raw):
    versions = defaultdict(dict)
    commits = set()
    fields = iter(raw.split(b'\0'))
    for field in fields:
        if not field:
            continue
        if field.startswith(b'commit:'):
            commit = field[7:].decode('ascii')
            commits.add(commit)
            continue
        _, mode, _, blob, action = field.strip().split()
        path = next(fields).decode('utf8')
        if action == b'D':
            continue
        if mode not in (b'100644', b'100755'):
            raise ValueError(f'unexpected Git mode for {path!r}')
        # A merge can report the same version against several parents.
        oid = blob.decode('ascii')
        versions[path][oid] = min(commit, versions[path].get(oid, commit))
    return commits, versions


def read_history():
    if git('rev-parse', '--is-shallow-repository').strip() != b'false':
        raise ValueError('a complete local Git history is required')
    commits, versions = changes(git('log', '--raw', '--root', '-m', '--no-renames',
                                   '--no-abbrev', '--no-show-signature', '--no-color',
                                   '--no-ext-diff', '--no-textconv', '--format=commit:%H', '-z', BASE))
    ids = git('rev-list', '--objects', '--no-object-names', BASE)
    objects = defaultdict(set)
    for row in git('cat-file', '--batch-check', data=ids).decode('ascii').splitlines():
        oid, kind, _ = row.split()
        objects[kind].add(oid)
    blobs = {oid for versions_at_path in versions.values() for oid in versions_at_path}
    if objects['commit'] != commits or objects['blob'] != blobs:
        raise ValueError('path history does not cover the reachable commits and blobs')
    current = {}
    for row in git('ls-tree', '-r', '-z', BASE).split(b'\0')[:-1]:
        header, name = row.split(b'\t', 1)
        current[name.decode('utf8')] = header.split()[2].decode('ascii')
    return commits, versions, blobs, current


def scan(blobs, wanted):
    matches = defaultdict(dict)
    with subprocess.Popen([*GIT, 'cat-file', '--batch'], env=ENV,
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
        for oid in sorted(blobs):
            proc.stdin.write(oid.encode('ascii') + b'\n')
            proc.stdin.flush()
            header = proc.stdout.readline().decode('ascii').split()
            if len(header) != 3 or header[:2] != [oid, 'blob']:
                raise ValueError(f'cannot read local blob {oid}')
            raw = proc.stdout.read(int(header[2]))
            if len(raw) != int(header[2]) or proc.stdout.read(1) != b'\n':
                raise ValueError(f'truncated blob {oid}')
            for kind, data in [('raw', raw), ('crlf', raw.replace(b'\n', b'\r\n'))]:
                pair = (len(data), hashlib.sha256(data).hexdigest())
                if pair in wanted:
                    matches[pair].setdefault(oid, kind)
        proc.stdin.close()
        if proc.wait():
            raise ValueError('git cat-file failed')
    return matches


def evidence(claims, versions, current, matches):
    paths = defaultdict(list)
    for path, history in versions.items():
        for blob in history:
            paths[blob].append(path)
    counts = defaultdict(Counter)
    witnesses = []
    for row in claims:
        target = row['path']
        candidates = []
        for blob, kind in matches.get((row['bytes'], row['sha256']), {}).items():
            for path in paths[blob]:
                location = ('same' if path == target else
                            'snapshot' if current.get(path) == blob else 'earlier')
                candidates.append((('same', 'snapshot', 'earlier').index(location),
                                   kind != 'raw', path, blob, kind, location))
        result = 'unmatched'
        if candidates or target in versions:
            witness = dict(source=row['source'], index=row['index'])
            if target in versions:
                witness['versions'] = versions[target]
            if candidates:
                _, _, path, blob, kind, location = min(candidates)
                result = f'{location}_{kind}'
                witness.update(path=path, blob=blob, commit=versions[path][blob])
            witnesses.append(dict(witness, result=result))
        counts[row['source']][result] += 1
    return dict(counts=counts, witnesses=witnesses)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', type=Path, metavar='NEW_FILE')
    args = parser.parse_args()
    raw = CLAIMS.read_bytes()
    if hashlib.sha256(raw).hexdigest() != CLAIMS_SHA256:
        parser.exit(1, 'historical input has changed\n')
    claims = [r for r in map(json.loads, raw.splitlines()) if r['status'] in ('missing', 'different')]
    commits, versions, blobs, current = read_history()
    matches = scan(blobs, {(r['bytes'], r['sha256']) for r in claims})
    result = evidence(claims, versions, current, matches)
    result.update(base=BASE, claims_sha256=CLAIMS_SHA256,
                  commits=len(commits), paths=len(versions), blobs=len(blobs), records=len(claims))
    data = (json.dumps(result, sort_keys=True, indent=2) + '\n').encode('ascii')
    if args.write:
        with args.write.open('xb') as out:
            out.write(data)
    elif REPORT.read_bytes() != data:
        parser.exit(1, 'history evidence differs from the reference\n')
    print(len(commits), 'commits,', len(blobs), 'blobs,', len(claims), 'source records')
    for source, counts in result['counts'].items():
        print(source, dict(counts))


if __name__ == '__main__':
    main()
