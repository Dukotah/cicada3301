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

    def test_full_digest_count_before_sampling(self):
        targets = json.loads((acquisition.REPO / 'corpus/G-forensics/TARGETS.json').read_bytes())
        digests = {row['sha256'] for row in targets}
        self.assertEqual(len(digests), 288)
        self.assertEqual(len(digests.difference(acquisition._sha256_index())), 273)

    def test_carriers_missing_from_baseline_and_manifest(self):
        lane = acquisition.REPO / 'corpus/A-primary-artifacts'
        timeline = json.loads((lane / 'SIGNATURE-TIMELINE.json').read_bytes())
        manifest = json.loads((lane / 'MANIFEST.json').read_bytes())
        carriers = {path for sig in timeline['distinct_signatures'] for path in sig['carried_by_files']}
        baseline = {path for paths in acquisition._sha256_index().values() for path in paths}
        missing = {path for path in carriers if 'corpus/A-primary-artifacts/' + path not in baseline}
        self.assertEqual(len(missing), 24)
        self.assertEqual(missing.difference(row['path'] for row in manifest['items']),
                         set(self.recorded['signature_timeline']['carried_by_files_missing']))
        self.assertEqual(len(self.recorded['signature_timeline']['carried_by_files_missing']), 22)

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
