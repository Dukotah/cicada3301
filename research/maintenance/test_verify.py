import subprocess
import unittest
from unittest.mock import patch

from research.maintenance import verify


class VerificationRunnerTests(unittest.TestCase):
    def test_commands_are_explicit_noncryptanalytic_checks(self):
        labels = {label for label, command in verify.CHECKS}
        self.assertEqual(labels, {'M01', 'M02-A', 'M02-B', 'M03', 'M05', 'M06', 'M07', 'M08', 'documentation'})
        for label, command in verify.CHECKS:
            self.assertFalse(any('liber-primus/' in part or 'challenges/' in part for part in command))

    def test_subprocess_uses_checked_argv_without_a_shell(self):
        with patch.object(subprocess, 'run') as run:
            verify.run(('-m', 'research.integrity.inventory'))
        self.assertTrue(run.call_args.kwargs['check'])
        self.assertNotIn('shell', run.call_args.kwargs)
        self.assertEqual(run.call_args.args[0][1], '-B')

    def test_export_requires_a_clean_checkout(self):
        with (patch.object(subprocess, 'check_output', return_value=b' M file\n'),
              self.assertRaisesRegex(ValueError, 'clean committed')):
            verify.require_clean_checkout()

    def test_read_only_report_reproduction_includes_legacy_m04(self):
        # Writes are forbidden by the runner; this must not alter either
        # historical report, even in a dirty development checkout.
        before = {name: (verify.ROOT / 'research/integrity' / name).read_bytes()
                  for name in ('acquisition.json', 'ACQUISITION.md')}
        verify.legacy_m04()
        for name, raw in before.items():
            self.assertEqual((verify.ROOT / 'research/integrity' / name).read_bytes(), raw)


if __name__ == '__main__':
    unittest.main()
