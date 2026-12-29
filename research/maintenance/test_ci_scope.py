import unittest

from research.maintenance import ci_scope


class ArchiveScopeTests(unittest.TestCase):
    def test_archive_code_and_tests_are_maintenance(self):
        self.assertTrue(ci_scope.archive_only(['research/integrity/targets.py',
                                             'research/maintenance/test_audit.py']))

    def test_reviewed_navigation_and_license_are_maintenance(self):
        self.assertTrue(ci_scope.archive_only(['README.md', 'AGENTS.md', 'corpus/LICENSES.md']))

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

    def test_workflow_change_requires_an_unchanged_original_job(self):
        before = 'jobs:\n  validate:\n    runs-on: ubuntu-latest\n    steps: []\n'
        after = before.replace('  validate:\n', '  validate:\n' + ci_scope.ROUTING_LINES)
        self.assertTrue(ci_scope.archive_only([ci_scope.WORKFLOW], before, after))
        self.assertFalse(ci_scope.archive_only([ci_scope.WORKFLOW]))

    def test_modified_original_commands_are_not_exempted(self):
        before = 'jobs:\n  validate:\n    steps:\n      - run: original-command\n'
        changed = before.replace('original-command', 'different-command')
        self.assertFalse(ci_scope.archive_only([ci_scope.WORKFLOW], before, changed))

    def test_missing_or_duplicate_job_marker_fails_closed(self):
        before = 'jobs:\n  validate:\n    steps: []\n'
        self.assertFalse(ci_scope.legacy_job_unchanged(before, before + before))
        self.assertFalse(ci_scope.legacy_job_unchanged('jobs: {}', before))


if __name__ == '__main__':
    unittest.main()
