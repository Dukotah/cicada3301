import copy
import json
from pathlib import Path
import unittest

from research.integrity import chronology as audit


class ChronologyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).resolve().parents[2] / audit.A
        cls.inventory = json.loads((root / 'SIGNATURES.json').read_bytes())
        cls.timeline = json.loads((root / 'SIGNATURE-TIMELINE.json').read_bytes())
        report = json.loads(audit.REPORT.read_bytes())
        cls.observed = [dict(file=r['file'], **r['replay']) for r in report['files']]

    def setUp(self):
        self.inv = copy.deepcopy(self.inventory)
        self.time = copy.deepcopy(self.timeline)
        self.obs = copy.deepcopy(self.observed)

    def run_audit(self):
        return audit.compare(self.inv, self.time, self.obs)

    def test_recorded_comparison_and_labels(self):
        result = self.run_audit()
        self.assertEqual(result['mismatches'], [])
        self.assertEqual(result['counts']['distinct_valid_sig_ids'], 56)
        self.assertEqual(result['counts']['distinct_creation_times'], 55)
        self.assertEqual(result['counts']['verified_ids_without_derived'], 56)
        self.assertEqual(result['counts']['derived_files'], 1)
        invalid = [r for r in result['files'] if r['inventory']['signature_status'] == 'INVALID']
        self.assertEqual(len(invalid), 2)
        self.assertTrue(all(r['inventory']['sig_id'] is None for r in invalid))
        self.assertTrue(all(r['inventory']['signature_timestamp_unix'] == 1357187609 for r in invalid))
        direct = next(r for r in invalid if r['replay']['coverage'] == 'direct')
        self.assertIsNone(direct['replay']['signature_timestamp_unix'])
        self.assertEqual(sum(r['timeline'] is None for r in result['files']), 1)

    def test_equal_timestamps_are_not_deduplicated_or_ordered(self):
        events = self.time['distinct_signatures']
        i = next(i for i in range(len(events) - 1)
                 if events[i]['signature_timestamp_unix'] == events[i + 1]['signature_timestamp_unix'])
        events[i], events[i + 1] = events[i + 1], events[i]
        result = self.run_audit()
        self.assertEqual(result['mismatches'], [])
        self.assertEqual(len(result['equal_timestamp_groups'][0]['sig_ids']), 2)
        self.assertEqual(result['counts']['zero_second_gaps'], 1)
        self.assertEqual(result['chronology'][i]['reported'], events[i])

    def test_timeline_date_identifier_and_derivation_changes_stay_visible(self):
        row = self.time['all_rows'][0]
        row.update(signature_timestamp_utc='2012-01-04T19:46:03Z', sig_id='changed', is_derived=True)
        result = self.run_audit()
        fields = {m['field'] for m in result['mismatches']}
        self.assertTrue({'signature_timestamp_utc', 'sig_id', 'is_derived'} <= fields)
        saved = next(r for r in result['files'] if r['timeline_index'] == 0)
        self.assertEqual(saved['timeline']['sig_id'], 'changed')
        self.assertTrue(saved['timeline']['is_derived'])

    def test_replayed_time_and_id_changes_detected(self):
        row = next(r for r in self.obs if r.get('signature_status') == 'VALID')
        row.update(sig_id='wrong', signature_timestamp_unix=0,
                   signature_timestamp_utc='1970-01-01T00:00:00Z')
        result = self.run_audit()
        fields = {m['field'] for m in result['mismatches'] if m['location'] == row['file']}
        self.assertTrue({'sig_id', 'signature_timestamp_unix', 'signature_timestamp_utc'} <= fields)

    def test_summary_distribution_gap_and_raw_machine_date_changes_detected(self):
        self.inv['summary']['distinct_sig_ids'] = 55
        row = next(r for r in self.inv['messages'] if r['sig_id'])
        row['raw_status'] = [line.replace('2012-01-08', '2012-01-07') for line in row['raw_status']]
        self.time['distributions']['by_year_utc']['2012'] -= 1
        self.time['inter_signature_gaps'][0]['delta_seconds'] += 1
        result = self.run_audit()
        fields = {m['field'] for m in result['mismatches']}
        self.assertTrue({'distinct_sig_ids', 'date_utc', 'distributions', 'inter_signature_gaps'} <= fields)

    def test_missing_rows_and_unrepresented_mirrors_detected(self):
        self.time['all_rows'].pop(0)
        mirror = next(r for r in self.obs if r['coverage'] == 'excluded_mirror')
        mirror['represented_by_files'] = []
        result = self.run_audit()
        self.assertTrue(any(m['field'] == 'timeline_membership' for m in result['mismatches']))
        self.assertTrue(any(m['field'] == 'byte_represented' for m in result['mismatches']))

    def test_duplicate_file_paths_rejected(self):
        self.time['all_rows'].append(self.time['all_rows'][0])
        with self.assertRaisesRegex(ValueError, 'duplicate file'):
            self.run_audit()

    def test_creation_time_conversion_is_utc(self):
        self.assertEqual(audit.utc(1325922790), '2012-01-07T07:53:10Z')
        self.assertEqual(audit.utc(1491348208), '2017-04-04T23:23:28Z')


if __name__ == '__main__':
    unittest.main()
