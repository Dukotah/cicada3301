"""Select archive-only verification without executing research programs."""

import argparse
import json
from pathlib import Path, PurePosixPath
import subprocess


ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = '.github/workflows/ci.yml'
ROUTING_LINES = ("    needs: scope\n"
                 "    if: needs.scope.outputs.archive_only != 'true'\n")
DOCUMENTS = {
    '.gitignore', 'AGENTS.md', 'CONTRIBUTING.md', 'README.md',
    'corpus/LICENSES.md', 'docs/AI-AUTHORITY-ROADMAP.md',
    'docs/ARMADA-ROADMAP.md', 'docs/HISTORY.md',
    'liber-primus/PICKUP-HERE.md', 'liber-primus/analysis/README.md',
    'research/__init__.py', 'research/BACKLOG.md', 'research/STATUS.md', WORKFLOW,
}


def legacy_job_unchanged(before, after):
    marker = '  validate:\n'
    if before.count(marker) != 1 or after.count(marker) != 1:
        return False
    original = before.split(marker, 1)[1]
    current = after.split(marker, 1)[1]
    if current.startswith(ROUTING_LINES):
        current = current[len(ROUTING_LINES):]
    return current == original


def archive_only(paths, before_workflow=None, after_workflow=None):
    paths = list(paths)
    if not paths:
        return False
    for name in paths:
        path = PurePosixPath(name)
        if (not name or path.is_absolute() or '..' in path.parts or '\\' in name or
                path.as_posix() != name):
            return False
        if name not in DOCUMENTS and not name.startswith(('research/integrity/', 'research/maintenance/')):
            return False
    if WORKFLOW in paths:
        if before_workflow is None or after_workflow is None:
            return False
        if not legacy_job_unchanged(before_workflow, after_workflow):
            return False
    return True


def git(*args):
    return subprocess.check_output(['git', '--no-replace-objects', *args], cwd=ROOT)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', default='')
    parser.add_argument('--head', default='HEAD')
    parser.add_argument('--github-output', type=Path)
    args = parser.parse_args()
    base = args.base
    if not base or set(base) == {'0'}:
        base = 'refs/remotes/origin/master'
    comparison = git('merge-base', base, args.head).decode().strip()
    names = git('diff', '--name-only', '-z', comparison, args.head).decode('utf-8').split('\0')[:-1]
    before = git('show', comparison + ':' + WORKFLOW).decode('utf-8') if WORKFLOW in names else None
    after = git('show', args.head + ':' + WORKFLOW).decode('utf-8') if WORKFLOW in names else None
    selected = archive_only(names, before, after)
    if args.github_output:
        with args.github_output.open('a', encoding='utf-8', newline='\n') as stream:
            stream.write('archive_only=' + str(selected).lower() + '\n')
    print(json.dumps(dict(base=comparison, archive_only=selected, paths=names), sort_keys=True))


if __name__ == '__main__':
    main()
