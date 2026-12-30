"""Read-only, redacted hygiene review of an explicit Git revision range."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess


ROOT = Path(__file__).resolve().parents[2]
BASE = '6bdb369669b29cf57d7f4eec87a9d35ccd8f3989'
RULES = {
    'github_token': re.compile(rb'(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})'),
    'cloud_access_key': re.compile(rb'\b(?:AKIA|ASIA)[A-Z0-9]{16}\b'),
    'provider_secret': re.compile(rb'\bsk-(?:proj-)?[A-Za-z0-9_-]{32,}'),
    'private_key': re.compile(rb'-----BEGIN (?:RSA |EC |DSA |OPENSSH |PGP )?PRIVATE KEY'),
    'credential_in_url': re.compile(rb'https?://[^\s/@:]+:[^\s/@]+@'),
    'credential_literal': re.compile(
        rb'''(?i)["']?(?:api[_-]?key|access[_-]?token|password|client[_-]?secret)["']?\s*[:=]\s*["']([^"'\r\n]{8,})["']'''),
}


def scan(data):
    """Return locations/rules, never matching values or surrounding content."""
    return [dict(rule=rule, line=data.count(b'\n', 0, match.start()) + 1)
            for rule, pattern in RULES.items() for match in pattern.finditer(data)]


def git(*args, root=ROOT):
    return subprocess.check_output(['git', '--no-replace-objects', *args], cwd=root)


def collect(root=ROOT, base=BASE, head='HEAD', expected_commits=None):
    commits = git('rev-list', '--reverse', base + '..' + head, root=root).decode().splitlines()
    if expected_commits is not None and len(commits) != expected_commits:
        raise ValueError('the review range has an unexpected commit count')
    versions, details = {}, []
    for commit in commits:
        changes = []
        raw = git('diff-tree', '--no-commit-id', '--raw', '-z', '--no-renames', '-r', commit, root=root)
        fields = iter(raw.split(b'\0'))
        for header in fields:
            if not header:
                continue
            old_mode, new_mode, old, new, action = header.split()
            name = next(fields).decode('utf-8')
            changes.append(dict(path=name, action=action.decode(), old_mode=old_mode[1:].decode(),
                                new_mode=new_mode.decode(), old_blob=old.decode(), new_blob=new.decode()))
            for oid in (old.decode(), new.decode()):
                if set(oid) != {'0'}:
                    versions.setdefault(oid, set()).add(name)
        details.append(dict(commit=commit,
                            subject=git('show', '-s', '--format=%s', commit, root=root).decode().strip(),
                            changes=changes))
    blobs = []
    for oid, paths in sorted(versions.items()):
        data = git('cat-file', 'blob', oid, root=root)
        blobs.append(dict(blob=oid, paths=sorted(paths), bytes=len(data),
                          sha256=sha256(data).hexdigest(), credential_candidates=scan(data)))
    net = git('diff', '--name-status', '--no-renames', base, head, root=root).decode().splitlines()
    net_paths = [line.split('\t', 1)[1] for line in net]
    accidental = [name for name in net_paths if re.search(
        r'(^|/)(?:\.env(?:\..*)?|__pycache__|node_modules)(/|$)|\.(?:pyc|pyo|pfx|p12|pem|key)$', name)]
    return dict(base=base, end=head, commits=details, blob_versions=blobs,
                net_name_status=net, suspicious_net_paths=accidental,
                counts=dict(commits=len(commits), blob_versions=len(blobs), net_paths=len(net_paths),
                            credential_candidates=sum(len(b['credential_candidates']) for b in blobs)),
                limitations='Static pattern and path review only, not proof that every possible secret is absent; no historical program is executed')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', default=BASE)
    parser.add_argument('--head', default='HEAD')
    parser.add_argument('--expected-commits', type=int)
    parser.add_argument('--write', type=Path, required=True, metavar='NEW_FILE')
    args = parser.parse_args()
    destination = args.write.resolve()
    if any(destination.is_relative_to((ROOT / name).resolve())
           for name in ('archive', 'corpus', 'puzzles', 'sources', 'liber-primus', '.git')):
        parser.error('choose a downstream report outside archive and Git input trees')
    result = collect(base=args.base, head=args.head, expected_commits=args.expected_commits)
    with args.write.open('xb') as stream:
        stream.write((json.dumps(result, sort_keys=True, indent=2) + '\n').encode('ascii'))
    print(json.dumps(result['counts'], sort_keys=True))


if __name__ == '__main__':
    main()
