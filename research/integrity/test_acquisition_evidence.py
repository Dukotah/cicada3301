import contextlib
import copy
import io
import json
from pathlib import Path
import stat
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from research.integrity import acquisition_evidence as audit


class AcquisitionEvidenceTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.lane = self.root / audit.LANE
        self.lane.mkdir(parents=True)
        self.manifest = dict(items=[
            dict(path='data/good', bytes=4, sha256=audit.fingerprint(b'good')['sha256'],
                 http_status='200', source_url='https://example.invalid/good',
                 retrieved_utc='2026-08-19T22:09:58Z', is_derived=False),
            dict(path='data/empty', bytes=0, sha256=audit.fingerprint(b'')['sha256'], http_status='200'),
            dict(path='data/bad', bytes=3, sha256=audit.fingerprint(b'old')['sha256'], http_status='500',
                 notes='error body, not the requested material'),
            dict(path='data/absent', bytes=4, sha256=audit.fingerprint(b'good')['sha256'], http_status='200'),
        ])
        self.sources = {
            'same.asc': dict(source_url='https://example.invalid/same', is_derived=True),
            'good': dict(source_url='https://example.invalid/good', retrieved_utc='2026-08-19T22:09:58Z'),
            'missing.asc': dict(source_url='https://example.invalid/missing'),
        }
        self.logs = {
            '_logs/batch.tsv': b'data/good\tu1\ndata/empty\tu2\ndata/bad\tu3\ndata/absent\tu4\nonly-name\n',
            '_logs/batch.log': (b'ok 200 4 data/good\n!! 500 3 data/bad\n'
                                b'!! 404 0 other/retry\nok 200 4 other/retry\n'
                                + b'long diagnostic ' + b'x' * 2000 + b'\nmanifest: 4 items\n\n'),
        }
        self.legacy = dict(
            manifest_payloads=dict(items_total=4, payloads_committed=3,
                                   fetch_records_without_committed_payload=1,
                                   committed=dict(verified=2, digest_mismatch=[dict(path='data/bad')]),
                                   fetch_only_sample=[]),
            fetch_logs=dict(paths_in_logs_not_in_manifest=2, manifest_paths_never_in_logs=0,
                            tsv_rows=5, log_ok_rows=2, log_error_rows=2, unparsed_log_lines=1,
                            not_in_manifest_sample=[], error_rows=[], unparsed_sample=[]))
        files = {'MANIFEST.json': json.dumps(self.manifest).encode(),
                 '_sources.json': json.dumps(self.sources).encode(),
                 'data/good': b'good', 'data/empty': b'', 'data/bad': b'changed',
                 'first/same.asc': b'one', 'second/same.asc': b'two', **self.logs}
        self.entries = {name: audit.fingerprint(data) for name, data in files.items()}
        for name, data in files.items():
            target = self.lane / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        baseline = b''.join((json.dumps(dict(paths=[audit.LANE + name], **pair)) + '\n').encode()
                            for name, pair in sorted(self.entries.items()))
        legacy = (json.dumps(self.legacy, indent=2) + '\n').encode()
        for name, data in ((audit.BASELINE, baseline), (audit.LEGACY, legacy)):
            target = self.root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        for name, data in (('BASELINE_SHA256', baseline), ('LEGACY_SHA256', legacy)):
            context = patch.object(audit, name, audit.fingerprint(data)['sha256'])
            context.start()
            self.addCleanup(context.stop)

    def assembled(self):
        return audit.assemble(self.entries, self.manifest, self.sources, self.logs, self.legacy)

    def test_known_observations_preserve_labels_and_no_copy_promotion(self):
        result = self.assembled()
        self.assertEqual(result['mismatches'], [])
        rows = result['manifest_payloads']
        self.assertEqual([r['byte_match'] for r in rows], ['exact', 'exact', 'different', 'absent'])
        self.assertEqual(rows[0]['reported']['retrieved_utc'], self.manifest['items'][0]['retrieved_utc'])
        self.assertFalse(rows[0]['reported']['is_derived'])
        self.assertTrue(rows[1]['observed_empty'])
        self.assertEqual(rows[2]['recorded_http_class'], 'error')
        self.assertEqual(rows[2]['observed'], audit.fingerprint(b'changed'))
        self.assertEqual(rows[3]['recorded_http_class'], 'success')
        self.assertIsNone(rows[3]['observed'])  # Same digest at good is not the absent path.
        self.assertIsNone(rows[3]['observed_empty'])

    def test_all_basename_candidates_retained_without_last_wins(self):
        result = self.assembled()
        rows = {r['basename']: r for r in result['source_candidates']}
        self.assertEqual(rows['same.asc']['resolution'], 'ambiguous_basename')
        self.assertTrue(rows['same.asc']['reported']['is_derived'])
        self.assertEqual([r['path'] for r in rows['same.asc']['candidates']],
                         ['first/same.asc', 'second/same.asc'])
        self.assertEqual(rows['good']['resolution'], 'unique_basename')
        self.assertTrue(rows['good']['candidates'][0]['url_matches_manifest'])
        self.assertEqual(rows['missing.asc']['resolution'], 'unresolved')

    def test_absent_urls_are_not_counted_as_agreement(self):
        self.sources['good'].pop('source_url')
        self.manifest['items'][0].pop('source_url')
        result = self.assembled()
        row = next(r for r in result['source_candidates'] if r['basename'] == 'good')
        self.assertIsNone(row['candidates'][0]['url_matches_manifest'])
        self.assertEqual(result['counts']['source_url_comparisons'], 0)

    def test_http_success_is_not_promoted_past_the_recorded_suspect_flag(self):
        self.manifest['items'][0]['suspect'] = True
        result = self.assembled()
        self.assertEqual(result['manifest_payloads'][0]['recorded_http_class'], 'success')
        self.assertTrue(result['manifest_payloads'][0]['reported']['suspect'])
        self.assertEqual(result['counts']['recorded_suspect_payloads'], 1)

    def test_complete_lines_retries_and_malformed_tsv_have_witnesses(self):
        result = self.assembled()
        rows = result['log_rows']
        self.assertEqual(len(rows), 11)
        long_line = next(r for r in rows if r['kind'] == 'unparsed')
        self.assertEqual(long_line['raw'], 'long diagnostic ' + 'x' * 2000)
        self.assertEqual(long_line['line'], 5)
        self.assertEqual(long_line['input'], audit.LANE + '_logs/batch.log')
        malformed = next(r for r in rows if r.get('malformed'))
        self.assertEqual(malformed['fields'], ['only-name'])
        retry = next(r for r in result['log_only_paths'] if r['path'] == 'other/retry')
        self.assertEqual([rows[i]['kind'] for i in retry['log_rows']], ['error', 'ok'])
        self.assertEqual([rows[i]['bytes'] for i in retry['log_rows']], [0, 4])
        self.assertIsNone(retry['observed'])
        self.assertEqual(result['counts']['unparsed_lines_over_160_characters'], 1)

    def test_evidence_lists_are_not_capped(self):
        self.logs['_logs/many.log'] = ''.join(
            f'!! 404 0 missing/{i}\n' for i in range(650)).encode()
        result = self.assembled()
        self.assertEqual(len(result['log_only_paths']), 652)
        self.assertEqual(sum(r['kind'] == 'error' for r in result['log_rows']), 652)
        self.assertTrue(any(r['path'] == 'missing/649' for r in result['log_only_paths']))

    def test_invalid_utf8_has_a_lossless_line_witness_not_silent_replacement(self):
        original = b'diagnostic: \xed\xa0\x80'
        rows = audit.parse_logs({'_logs/invalid.log': b'first\n' + original + b'\nlast\n'})
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[1]['line'], 2)
        self.assertEqual(rows[1]['decoding'], 'invalid_utf8_preserved_as_hex')
        self.assertEqual(bytes.fromhex(rows[1]['raw_bytes_hex']), original)
        self.assertNotIn('raw_bytes_hex', rows[0])

    def test_spaces_in_status_log_paths_are_not_truncated_or_split_into_phantom_paths(self):
        name = 'other/file with spaces.txt'
        self.logs['_logs/spaces.tsv'] = (name + '\tarchived-url\n').encode()
        self.logs['_logs/spaces.log'] = ('ok 200 4 ' + name + '\n').encode()
        result = self.assembled()
        rows = result['log_rows']
        witnesses = next(r for r in result['log_only_paths'] if r['path'] == name)
        self.assertEqual(len(witnesses['log_rows']), 2)
        self.assertFalse(any(r['path'] == 'other/file' for r in result['log_only_paths']))
        changed = next(r for r in rows if r.get('legacy_path') == 'other/file')
        self.assertEqual(changed['path'], name)

    def test_legacy_disagreements_are_returned_not_normalized(self):
        self.legacy['manifest_payloads']['items_total'] = 3
        self.legacy['fetch_logs']['unparsed_log_lines'] = 0
        result = self.assembled()
        self.assertEqual(result['mismatches'], [
            dict(field='manifest_payloads.items_total', reported=3, observed=4),
            dict(field='fetch_logs.unparsed_log_lines', reported=0, observed=1)])
        self.assertEqual(result['legacy_list_coverage'][2]['omitted_rows'], 2)

    def test_duplicate_and_case_colliding_manifest_paths_rejected(self):
        for name in ('data/good', 'DATA/GOOD'):
            with self.subTest(name=name):
                manifest = copy.deepcopy(self.manifest)
                manifest['items'].append(dict(manifest['items'][0], path=name))
                with self.assertRaisesRegex(ValueError, 'duplicate'):
                    audit.assemble(self.entries, manifest, self.sources, self.logs, self.legacy)

    def test_unsafe_paths_and_nonbasename_source_keys_rejected(self):
        for name in ('../outside', '/absolute', 'C:/drive', 'a\\b', 'a/../b',
                     'a//b', 'a/./b', 'a/', '.', 'a\x00b', 'a/NUL', 'a/COM1.txt', 'a/trailing.'):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, 'unsafe path'):
                audit.safe_path(name)
        self.sources['nested/key.asc'] = {}
        with self.assertRaisesRegex(ValueError, 'not a basename'):
            self.assembled()
        self.sources.pop('nested/key.asc')
        self.logs['_logs/unsafe.tsv'] = b'../outside\turl\n'
        with self.assertRaisesRegex(ValueError, 'unsafe path'):
            self.assembled()

    def test_duplicate_json_and_baseline_paths_rejected(self):
        with self.assertRaisesRegex(ValueError, 'duplicate JSON key'):
            audit.load_json(b'{"path":"one","path":"two"}')
        for paths in (['corpus/one', 'corpus/one'], ['corpus/one', 'CORPUS/ONE']):
            row = dict(paths=paths, **audit.fingerprint(b'x'))
            with self.assertRaisesRegex(ValueError, 'duplicate'):
                audit.baseline_entries(json.dumps(row).encode())
        row['paths'] = ['../outside']
        with self.assertRaisesRegex(ValueError, 'unsafe path'):
            audit.baseline_entries(json.dumps(row).encode())

    def test_nonportable_historical_name_is_retained_but_never_opened(self):
        name = 'ibotpeaches/messages/2013/<space>.asc'
        self.manifest['items'][3]['path'] = name
        self.logs['_logs/batch.tsv'] += (name + '\tarchived-url\n').encode()
        result = self.assembled()
        row = result['manifest_payloads'][3]
        self.assertEqual(row['reported']['path'], name)
        self.assertEqual(row['byte_match'], 'absent')
        self.assertEqual(len(row['log_rows']), 1)
        with self.assertRaisesRegex(ValueError, 'unsafe path'):
            audit.read_regular(self.root, name)

    def test_supplied_root_is_self_contained_and_additions_are_out_of_scope(self):
        before = {p: p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        with patch.object(audit, 'ROOT', self.root / 'nonexistent'):
            result = audit.collect(self.root)
        self.assertEqual(result['counts']['manifest_rows'], 4)
        self.assertEqual(before, {p: p.read_bytes() for p in self.root.rglob('*') if p.is_file()})
        self.assertEqual(len(result['inputs']), len(self.entries) + 2)
        extra = self.lane / 'unrecorded' / 'same.asc'
        extra.parent.mkdir()
        extra.write_bytes(b'not in the pinned scope')
        (self.lane / '_logs' / 'unrecorded.log').write_bytes(b'!! 404 0 invented/path\n')
        self.assertEqual(audit.collect(self.root), result)

    def test_changed_or_missing_archive_file_fails_closed(self):
        target = self.lane / 'data/good'
        target.write_bytes(b'evil')
        with self.assertRaisesRegex(ValueError, 'pinned input differs'):
            audit.collect(self.root)
        target.unlink()
        with self.assertRaises(FileNotFoundError):
            audit.collect(self.root)

    def test_changed_baseline_or_legacy_report_fails_closed(self):
        for name in (audit.BASELINE, audit.LEGACY):
            with self.subTest(name=name):
                target = self.root / name
                data = target.read_bytes()
                target.write_bytes(data + b'\n')
                with self.assertRaisesRegex(ValueError, 'pinned input differs'):
                    audit.collect(self.root)
                target.write_bytes(data)

    def test_legacy_git_and_crlf_transports_have_separate_receipts_same_evidence(self):
        target = self.root / audit.LEGACY
        lf = target.read_bytes()
        exact_receipts = []
        exact = audit.collect(self.root, exact_receipts)
        target.write_bytes(lf.replace(b'\n', b'\r\n'))
        crlf_receipts = []
        reconstructed = audit.collect(self.root, crlf_receipts)
        self.assertEqual(audit.serialize(exact), audit.serialize(reconstructed))
        self.assertEqual(exact_receipts[0]['representation'], 'exact_git_bytes')
        self.assertEqual(crlf_receipts[0]['representation'], 'crlf_checkout_of_git_bytes')
        self.assertNotEqual(exact_receipts[0]['observed'], crlf_receipts[0]['observed'])
        target.write_bytes(lf.replace(b'\n', b'\r\n', 1))
        with self.assertRaisesRegex(ValueError, 'neither exact Git nor CRLF'):
            audit.collect(self.root)

    def test_links_and_reparse_points_rejected_before_open(self):
        directory = SimpleNamespace(st_mode=stat.S_IFDIR, st_file_attributes=0)
        for mode, flags in ((stat.S_IFLNK, 0), (stat.S_IFDIR, stat.FILE_ATTRIBUTE_REPARSE_POINT)):
            link = SimpleNamespace(st_mode=mode, st_file_attributes=flags)
            with (patch.object(Path, 'lstat', side_effect=[directory, link]),
                  patch.object(Path, 'read_bytes') as read,
                  self.assertRaisesRegex(ValueError, 'link or reparse point')):
                audit.read_regular(self.root, 'parent/file')
            read.assert_not_called()

    def test_serialization_order_and_default_check_do_not_write(self):
        first = self.assembled()
        self.entries = dict(reversed(list(self.entries.items())))
        self.sources = dict(reversed(list(self.sources.items())))
        self.logs = dict(reversed(list(self.logs.items())))
        self.assertEqual(audit.serialize(self.assembled()), audit.serialize(first))
        expected = audit.serialize(audit.collect(self.root))
        target = self.root / audit.REPORT
        target.write_bytes(expected)
        with (patch.object(sys, 'argv', ['audit', '--root', str(self.root)]),
              contextlib.redirect_stdout(io.StringIO())):
            audit.main()
        self.assertEqual(target.read_bytes(), expected)
        target.write_bytes(expected + b'\n')
        with (patch.object(sys, 'argv', ['audit', '--root', str(self.root)]),
              contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit)):
            audit.main()
        self.assertEqual(target.read_bytes(), expected + b'\n')

    def test_output_requires_new_file_outside_original_evidence(self):
        destination = self.root / 'new-evidence.json'
        args = ['audit', '--root', str(self.root), '--write', str(destination)]
        with patch.object(sys, 'argv', args), contextlib.redirect_stdout(io.StringIO()):
            audit.main()
        saved = destination.read_bytes()
        for target in (destination, self.lane / 'new-report.json'):
            with (patch.object(sys, 'argv', [*args[:-1], str(target)]),
                  contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit)):
                audit.main()
        self.assertEqual(destination.read_bytes(), saved)
        self.assertFalse((self.lane / 'new-report.json').exists())

    def test_export_root_does_not_allow_writing_into_runner_archive(self):
        runner = self.root / 'runner'
        destination = runner / 'corpus/new-report.json'
        destination.parent.mkdir(parents=True)
        with (patch.object(audit, 'ROOT', runner),
              patch.object(sys, 'argv', ['audit', '--root', str(self.root), '--write', str(destination)]),
              contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit)):
            audit.main()
        self.assertFalse(destination.exists())


class RecordedAcquisitionEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = audit.collect()

    def test_legacy_and_full_path_counts_are_separate(self):
        result = self.result
        self.assertEqual(result['mismatches'], [])
        self.assertEqual(result['counts']['payload_byte_matches'], dict(absent=468, different=2, exact=61))
        self.assertEqual(result['counts']['log_only_paths'], 585)
        self.assertEqual(len(result['counts']['log_only_by_prefix']), 8)
        self.assertEqual(len(result['legacy_path_interpretation']['log_only_paths']), 610)
        self.assertEqual(len(result['legacy_only_path_tokens']), 25)
        corrected = {r['path'] for r in result['log_only_paths']}
        self.assertTrue(corrected.isdisjoint(result['legacy_only_path_tokens']))

    def test_committed_evidence_report_matches_fresh_collection(self):
        self.assertEqual(audit.read_regular(audit.ROOT, audit.REPORT), audit.serialize(self.result))

    def test_every_repaired_status_path_has_exact_tsv_witnesses(self):
        result = self.result
        rows = result['log_rows']
        self.assertEqual(len(result['path_parse_changes']), 694)
        self.assertEqual(len({row['path'] for row in result['path_parse_changes']}), 501)
        for change in result['path_parse_changes']:
            self.assertTrue(change['tsv_log_rows'])
            for i in change['tsv_log_rows']:
                self.assertEqual(rows[i]['kind'], 'tsv')
                self.assertEqual(rows[i]['fields'][0], change['path'])
            self.assertEqual(rows[change['log_row']]['path'], change['path'])

    def test_source_no_overlap_is_not_url_agreement(self):
        counts = self.result['counts']
        self.assertEqual(counts['source_resolutions'], dict(unique_basename=58))
        self.assertEqual(counts['source_candidates_in_manifest'], 0)
        self.assertEqual(counts['source_url_comparisons'], 0)
        self.assertEqual(counts['source_url_mismatches'], 0)

    def test_invalid_utf8_line_matches_pinned_original_bytes(self):
        rows = [r for r in self.result['log_rows'] if 'raw_bytes_hex' in r]
        self.assertEqual(len(rows), 1)
        row = rows[0]
        original = audit.read_regular(audit.ROOT, row['input']).splitlines()[row['line'] - 1]
        self.assertEqual(bytes.fromhex(row['raw_bytes_hex']), original)
        self.assertEqual(row['line'], 713)


if __name__ == '__main__':
    unittest.main()
