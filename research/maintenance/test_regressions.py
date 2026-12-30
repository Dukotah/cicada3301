"""Maintenance regressions: imports, CLI help and documentation only."""

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from research.maintenance import audit


ROOT = Path(__file__).resolve().parents[2]


class ReconcileImportTests(unittest.TestCase):
    def run_python(self, *args, cwd=ROOT):
        result = subprocess.run([sys.executable, '-B', *args], cwd=cwd,
                                capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result

    def test_module_help(self):
        result = self.run_python('-m', 'research.integrity.reconcile', '--help')
        self.assertIn('--root', result.stdout)
        self.assertIn('--write', result.stdout)

    def test_direct_script_help_outside_repository(self):
        with tempfile.TemporaryDirectory() as directory:
            result = self.run_python(str(ROOT / 'research/integrity/reconcile.py'),
                                     '--help', cwd=directory)
        self.assertIn('--root', result.stdout)

    def test_package_import_ignores_unrelated_top_level_inventory(self):
        self.run_python('-c',
                        'import sys, types; '
                        'sys.modules["inventory"] = types.ModuleType("inventory"); '
                        'from research.integrity import inventory, reconcile; '
                        'assert reconcile.inventory is inventory')


class DocumentationRegressionTests(unittest.TestCase):
    def read(self, path):
        return (ROOT / path).read_text(encoding='utf-8')

    def test_vision_navigation_does_not_link_to_absent_directory(self):
        text = self.read('liber-primus/analysis/README.md')
        targets = {ref['target'] for ref in audit.links(text)}
        self.assertIn('vision/', targets)
        self.assertNotIn('vision-rerun/', targets)
        self.assertIn('historical name, not present in this checkout', text)

    def test_contributor_challenge_range_includes_replacement(self):
        text = self.read('CONTRIBUTING.md')
        self.assertNotIn('lists seven problems', text)
        self.assertIn('C0–C37', text)
        self.assertIn('replacement C5b', text)
        self.assertIn('struck and retired', text)

    def test_agent_handoff_separates_current_docs_and_historical_snapshot(self):
        text = self.read('AGENTS.md')
        self.assertIn('Historical Round 36 snapshot — 2026-10-30, not the current task queue', text)
        self.assertIn('liber-primus/analysis/round51/PAPER.md', text)
        self.assertIn('research/STATUS.md', text)
        self.assertIn('research/integrity/TARGETS.md', text)
        self.assertNotIn('**Start from the Round 36 state', text)

    def test_strategy_roadmap_distinguishes_present_and_missing_files(self):
        text = self.read('docs/AI-AUTHORITY-ROADMAP.md')
        self.assertIn('**Present:** `LICENSE`', text)
        self.assertIn('**Present:** `.gitattributes`', text)
        self.assertIn('**Present:** `corpus/LICENSES.md`', text)
        self.assertIn('File presence alone does not establish', text)

    def test_armada_roadmap_does_not_treat_contracts_as_delivered(self):
        text = self.read('docs/ARMADA-ROADMAP.md')
        self.assertIn('required future artifacts, not evidence that those files exist', text)
        self.assertIn('remote issue status has not been refreshed', text)
        self.assertNotIn('Nothing here is running.', text)


if __name__ == '__main__':
    unittest.main()
