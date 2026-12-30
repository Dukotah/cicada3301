"""Select archive-only verification without executing research programs."""

import argparse
import json
from pathlib import Path, PurePosixPath
import subprocess


ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = '.github/workflows/ci.yml'
DOCUMENTS = {
    '.gitignore', 'research/__init__.py',
    'research/BACKLOG.md', 'research/STATUS.md',
}


def archive_path(name):
    path = PurePosixPath(name)
    return (not path.is_absolute() and '..' not in path.parts and '\\' not in name
            and path.as_posix() == name and
            (name in DOCUMENTS or name.startswith(('archive/', 'corpus/', 'puzzles/', 'sources/',
                                                   'research/integrity/', 'research/maintenance/'))))


def archive_only(paths):
    return bool(paths) and all(map(archive_path, paths))


def git(*args):
    return subprocess.check_output(['git', '--no-replace-objects', *args], cwd=ROOT)


def comparison_base(event, base, head):
    # Dispatches and new branches have no reliable before-tree. Run both jobs.
    if event == 'workflow_dispatch' or not base or set(base) == {'0'}:
        return None
    if event == 'push':
        # A merge base would hide deletions on a rewind. The old tip may also
        # be unreachable after a force-push, even with a full checkout.
        try:
            return git('rev-parse', '--verify', '--quiet', base + '^{commit}').decode().strip()
        except subprocess.CalledProcessError:
            return None
    return git('merge-base', base, head).decode().strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--event', choices=('pull_request', 'push', 'workflow_dispatch'), default='pull_request')
    parser.add_argument('--base', default='refs/remotes/origin/master')
    parser.add_argument('--head', default='HEAD')
    parser.add_argument('--github-output', type=Path)
    args = parser.parse_args()
    comparison = comparison_base(args.event, args.base, args.head)
    names = []
    if comparison:
        raw = git('diff', '--no-renames', '--name-only', '-z', comparison, args.head)
        names = raw.decode('utf-8', errors='surrogateescape').split('\0')[:-1]
    outputs = dict(archive_only=archive_only(names),
                   archive_changed=comparison is None or WORKFLOW in names or any(map(archive_path, names)))
    if args.github_output:
        with args.github_output.open('a', encoding='utf-8', newline='\n') as stream:
            for key, value in outputs.items():
                stream.write(f'{key}={str(value).lower()}\n')
    print(json.dumps(dict(base=comparison, paths=names, **outputs), sort_keys=True))


if __name__ == '__main__':
    main()
