import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from research.maintenance import ci_scope


class ArchiveScopeTests(unittest.TestCase):
    def test_archive_code_and_tests_are_maintenance(self):
        self.assertTrue(ci_scope.archive_only(['research/integrity/targets.py',
                                             'research/maintenance/test_audit.py']))

    def test_project_documents_and_workflow_require_validation(self):
        for name in ('README.md', 'AGENTS.md', 'CONTRIBUTING.md', 'docs/HISTORY.md',
                     'liber-primus/PICKUP-HERE.md', ci_scope.WORKFLOW):
            with self.subTest(name=name):
                self.assertFalse(ci_scope.archive_only([name]))

    def test_research_code_or_data_is_not_maintenance(self):
        for path in ('liber-primus/src/lp/solve.py', 'liber-primus/data/input.txt',
                     'liber-primus/volunteer/results/shard.json', 'challenges/new.py'):
            with self.subTest(path=path):
                self.assertFalse(ci_scope.archive_only([path]))

    def test_unknown_paths_and_mixed_changes_fail_closed(self):
        self.assertFalse(ci_scope.archive_only(['new-tool.py']))
        self.assertFalse(ci_scope.archive_only(['research/integrity/test.py', 'unknown.txt']))

    def test_empty_diff_is_not_an_automatic_maintenance_pass(self):
        self.assertFalse(ci_scope.archive_only([]))

    def test_unsafe_or_noncanonical_paths_fail_closed(self):
        for name in ('../research/integrity/a', '/research/integrity/a',
                     'research/integrity/../other', 'research\\integrity\\a',
                     'research//integrity/a'):
            with self.subTest(name=name):
                self.assertFalse(ci_scope.archive_only([name]))

    def test_rename_into_archive_runs_both_jobs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            script = root / 'research/maintenance/ci_scope.py'
            script.parent.mkdir(parents=True)
            script.write_bytes(Path(ci_scope.__file__).read_bytes())

            def git(*args):
                subprocess.run(['git', '-c', 'user.name=Test', '-c', 'user.email=test@example.org',
                                '-c', 'commit.gpgsign=false', *args], cwd=root, check=True,
                               stdout=subprocess.DEVNULL)

            git('init', '-q')
            old = Path('challenges/solver.py')
            new = Path('research/maintenance/solver.py')
            (root / old).parent.mkdir()
            (root / old).write_text('# unchanged\n')
            git('add', '.')
            git('commit', '-qm', 'base')
            git('mv', old, new)
            git('commit', '-qm', 'rename')
            output = root / 'output'
            result = json.loads(subprocess.check_output(
                [sys.executable, script, '--base', 'HEAD^', '--github-output', output], cwd=root))
            self.assertCountEqual(result['paths'], [old.as_posix(), new.as_posix()])
            self.assertEqual(output.read_text().splitlines(),
                             ['archive_only=false', 'archive_changed=true'])


if __name__ == '__main__':
    unittest.main()
