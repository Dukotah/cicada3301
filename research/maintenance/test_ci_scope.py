import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from research.integrity.inventory import COLLECTIONS
from research.maintenance import ci_scope


class ArchiveScopeTests(unittest.TestCase):
    def test_inventory_roots_trigger_archive_on_push_and_pull_request(self):
        workflow = (ci_scope.ROOT / ci_scope.WORKFLOW).read_text(encoding='utf-8')
        push, pull = workflow.split('  pull_request:', 1)
        for root in COLLECTIONS:
            with self.subTest(root=root):
                self.assertTrue(ci_scope.archive_only([f'{root}/nested/file.bin']))
                for event in (push, pull.split('  workflow_dispatch:', 1)[0]):
                    self.assertIn(f'      - "{root}/**"', event.splitlines())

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

    def test_git_changes_and_job_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            script = root / 'research/maintenance/ci_scope.py'
            script.parent.mkdir(parents=True)
            script.write_bytes(Path(ci_scope.__file__).read_bytes())

            def git(*args):
                subprocess.run(['git', '-c', 'user.name=Test', '-c', 'user.email=test@example.org',
                                '-c', 'commit.gpgsign=false', *args], cwd=root, check=True,
                               stdout=subprocess.DEVNULL)

            def check(paths, only, changed, event='pull_request', base='HEAD^', head='HEAD'):
                output = root / 'output'
                output.unlink(missing_ok=True)
                result = json.loads(subprocess.check_output(
                    [sys.executable, script, '--event', event, '--base', base, '--head', head,
                     '--github-output', output], cwd=root))
                self.assertCountEqual(result['paths'], paths)
                self.assertEqual(output.read_text().splitlines(),
                                 [f'archive_only={str(only).lower()}', f'archive_changed={str(changed).lower()}'])

            git('init', '-q')
            old = 'challenges/solver.py'
            new = 'corpus/sample file.py'
            (root / old).parent.mkdir()
            (root / new).parent.mkdir()
            (root / old).write_text('# unchanged\n')
            git('add', '.')
            git('commit', '-qm', 'base')
            git('mv', old, new)
            git('commit', '-qm', 'rename')
            check([old, new], False, True)
            check([old, new], False, True, 'push', 'HEAD', 'HEAD^')
            git('rm', new)
            git('commit', '-qm', 'delete archive file')
            check([new], True, True, 'push')
            check([new], True, True)
            (root / 'README.md').write_text('Project documentation\n')
            git('add', 'README.md')
            git('commit', '-qm', 'documentation')
            check(['README.md'], False, False)
            check([new, 'README.md'], False, True, base='HEAD^^')
            (root / ci_scope.WORKFLOW).parent.mkdir(parents=True)
            (root / ci_scope.WORKFLOW).write_text('name: example\n')
            git('add', ci_scope.WORKFLOW)
            git('commit', '-qm', 'workflow')
            check([ci_scope.WORKFLOW], False, True)
            check([], False, True, 'workflow_dispatch', '')
            check([], False, True, 'push', '0' * 40)
            check([], False, True, 'push', '1' * 40)


if __name__ == '__main__':
    unittest.main()
