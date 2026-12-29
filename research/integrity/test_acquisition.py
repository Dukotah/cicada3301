import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from research.integrity import acquisition


class ReadOnlyAcquisitionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.recorded = json.loads(acquisition.OUT_JSON.read_bytes())

    def test_collector_reproduces_original_without_any_report_write(self):
        with (patch.object(Path, 'write_text', side_effect=AssertionError('unexpected write')),
              patch.object(Path, 'write_bytes', side_effect=AssertionError('unexpected write'))):
            self.assertEqual(acquisition.collect_audit(), self.recorded)

    def test_default_report_comparison_is_read_only(self):
        with (patch.object(Path, 'write_text', side_effect=AssertionError('unexpected write')),
              patch.object(Path, 'write_bytes', side_effect=AssertionError('unexpected write'))):
            acquisition.verify_reports(acquisition.REPO, self.recorded)

    def test_changed_report_fails_without_rewriting_fixture(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / 'research/integrity'
            target.mkdir(parents=True)
            (target / 'acquisition.json').write_text('{}', encoding='utf-8')
            (target / 'ACQUISITION.md').write_text('fixture', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'M04 JSON differs'):
                acquisition.verify_reports(root, self.recorded)
            self.assertEqual((target / 'acquisition.json').read_bytes(), b'{}')

    def test_retired_orchestration_entry_point_is_not_exported(self):
        self.assertFalse(hasattr(acquisition, 'run_m04'))


if __name__ == '__main__':
    unittest.main()
