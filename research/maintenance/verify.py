"""Reproduce the archive reports without executing cipher/research workflows."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[2]
CHECKS = (
    ('M01', ('corpus/A-primary-artifacts/replay/check_signatures.py',)),
    ('M02-A', ('-m', 'research.integrity.inventory')),
    ('M02-B', ('-m', 'research.integrity.reconcile')),
    ('M03', ('-m', 'research.integrity.history')),
    ('M05', ('-m', 'research.integrity.chronology')),
    ('M06', ('-m', 'research.integrity.acquisition_evidence')),
    ('M07', ('-m', 'research.integrity.cdx')),
    ('M08', ('-m', 'research.integrity.targets')),
    ('documentation', ('-m', 'research.maintenance.audit', '--check')),
)
EXPORTS = (
    ('acquisition_evidence.py', 'acquisition-evidence.json'),
    ('cdx.py', 'cdx.json'),
    ('targets.py', 'targets.json'),
)


def run(args, cwd=ROOT):
    subprocess.run([sys.executable, '-B', *map(str, args)], cwd=cwd, check=True)


def legacy_m04():
    from research.integrity import acquisition
    with (patch.object(Path, 'write_text', side_effect=AssertionError('unexpected report write')),
          patch.object(Path, 'write_bytes', side_effect=AssertionError('unexpected report write'))):
        result = acquisition.collect_audit(ROOT)
        acquisition.verify_reports(ROOT, result)


def require_clean_checkout():
    status = subprocess.check_output(['git', 'status', '--porcelain=v1', '--untracked-files=all'], cwd=ROOT)
    if status:
        raise ValueError('export verification requires a clean committed checkout')


def check_export():
    require_clean_checkout()
    with tempfile.TemporaryDirectory(prefix='archive-verification-') as directory:
        temporary = Path(directory)
        archive, exported = temporary / 'input.tar', temporary / 'checkout'
        exported.mkdir()
        subprocess.run(['git', 'archive', '--format=tar', '-o', str(archive), 'HEAD'], cwd=ROOT, check=True)
        with tarfile.open(archive) as stream:
            stream.extractall(exported, filter='data')
        for script, reference in EXPORTS:
            output = temporary / reference
            run((exported / 'research/integrity' / script, '--root', exported, '--write', output), cwd=exported)
            expected = (ROOT / 'research/integrity' / reference).read_bytes()
            actual = output.read_bytes()
            if actual != expected:
                raise ValueError('clean-export evidence differs: ' + reference)
            print(json.dumps(dict(export=reference, bytes=len(actual), sha256=sha256(actual).hexdigest()), sort_keys=True))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--export-check', action='store_true')
    args = parser.parse_args()
    for label, command in CHECKS:
        print('Verify ' + label, flush=True)
        run(command)
    legacy_m04()
    print('Verify M04: read-only JSON and Markdown comparison passed', flush=True)
    if args.export_check:
        check_export()
    subprocess.run(['git', 'diff', '--check'], cwd=ROOT, check=True)
    print('Archive verification passed; no research workflows were run.')


if __name__ == '__main__':
    main()
