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

from research.integrity import cdx


TIME = '20131229091245'
OTHER_TIME = '20131230091245'
URL = 'http://i.example.invalid/Case.jpg'
DIGEST = 'SYTRWGOSHT3PKVDFNPXRJAK3INJU3J62'


def index_line(time=TIME, url=URL, mime='image/jpeg', status='200', digest=DIGEST, length='26706'):
    return f'{time} {url} {mime} {status} {digest} {length}\n'.encode()


def wrapper(time=TIME, url=URL, modifier='id_'):
    return f'https://web.archive.org/web/{time}{modifier}/{url}'


class CaptureJoinTests(unittest.TestCase):
    def setUp(self):
        self.indexes = {cdx.LANE + '_logs/cdx_example.txt': index_line()}
        self.manifest = dict(items=[dict(path='images/example.jpg', source_url=wrapper(),
                                        effective_url=wrapper(), http_status='200',
                                        retrieved_utc='2026-08-20T01:00:00Z', is_derived=False)])
        self.tsvs = {cdx.LANE + '_logs/batch.tsv': ('images/example.jpg\t' + wrapper() + '\tnote\n').encode()}

    def run_audit(self):
        return cdx.assemble(self.indexes, self.manifest, self.tsvs)

    def test_exact_capture_has_full_primary_witnesses_and_separate_acquisition_dates(self):
        result = self.run_audit()
        self.assertEqual(result['counts']['capture_reference_joins'], dict(exact_saved_capture=3))
        self.assertEqual(result['counts']['unique_requested_captures_with_exact_rows'], 1)
        for ref in result['references']:
            self.assertEqual(ref['exact_rows'], [0])
            self.assertEqual(ref['original_url'], URL)
            self.assertEqual(ref['capture_utc'], '2013-12-29T09:12:45Z')
            self.assertNotIn('publication_date', ref)
        ref = result['references'][0]
        self.assertEqual(ref['manifest_index'], 0)
        self.assertEqual(ref['reported']['retrieved_utc'], '2026-08-20T01:00:00Z')
        self.assertFalse(ref['reported']['is_derived'])
        self.assertEqual(result['references'][2]['line'], 1)
        self.assertEqual(result['index_rows'][0]['line'], 1)

    def test_other_timestamp_does_not_substitute_for_requested_capture(self):
        self.indexes[next(iter(self.indexes))] = index_line(time=OTHER_TIME)
        result = self.run_audit()
        for ref in result['references']:
            self.assertEqual(ref['join_status'], 'other_captures_only')
            self.assertEqual(ref['exact_rows'], [])
            self.assertEqual(ref['other_timestamp_rows'], [0])
            self.assertEqual(ref['timestamp'], TIME)

    def test_url_case_scheme_port_encoding_and_slash_are_not_normalized(self):
        alternatives = [URL.lower(), URL.replace('http:', 'https:'), URL + '/',
                        URL.replace('Case', '%43ase'), URL.replace('.invalid/', '.invalid:80/')]
        for other in alternatives:
            with self.subTest(other=other):
                self.indexes[next(iter(self.indexes))] = index_line(url=other)
                result = self.run_audit()
                self.assertTrue(all(r['join_status'] == 'no_saved_original_url' for r in result['references']))

    def test_duplicate_rows_and_conflicting_claims_are_not_last_wins(self):
        self.indexes[next(iter(self.indexes))] += index_line() + index_line(status='404', length='44')
        result = self.run_audit()
        self.assertEqual(result['counts']['index_nonblank_rows'], 3)
        self.assertEqual(result['references'][0]['exact_rows'], [0, 1, 2])
        self.assertEqual(result['duplicate_capture_keys'][0]['row_indices'], [0, 1, 2])
        self.assertTrue(result['duplicate_capture_keys'][0]['conflicting_claims'])
        self.assertEqual(result['equal_timestamp_groups'][0]['row_indices'], [0, 1, 2])

    def test_identical_duplicate_records_are_kept_without_inventing_a_conflict(self):
        self.indexes[next(iter(self.indexes))] += index_line()
        result = self.run_audit()
        self.assertEqual(result['references'][0]['exact_rows'], [0, 1])
        self.assertFalse(result['duplicate_capture_keys'][0]['conflicting_claims'])

    def test_equal_timestamps_for_different_urls_are_distinct_records(self):
        self.indexes[next(iter(self.indexes))] += index_line(url=URL + '?other=1')
        result = self.run_audit()
        self.assertEqual(result['references'][0]['exact_rows'], [0])
        self.assertEqual(result['duplicate_capture_keys'], [])
        self.assertEqual(result['equal_timestamp_groups'][0]['row_indices'], [0, 1])

    def test_revisits_missing_tokens_redirects_and_http_errors_are_not_success(self):
        data = (index_line(mime='warc/revisit', status='-', length='558') +
                index_line(status='302') + index_line(status='500') +
                index_line(mime='-', status='-', digest='-', length='-'))
        self.indexes[next(iter(self.indexes))] = data
        result = self.run_audit()
        self.assertEqual([r['record_class'] for r in result['index_rows']],
                         ['revisit', 'redirect', 'http_error', 'missing_http_status'])
        self.assertEqual(result['references'][0]['exact_rows'], [0, 1, 2, 3])
        self.assertIsNone(result['index_rows'][3]['reported_cdx_length'])

    def test_replay_failure_and_index_success_are_preserved_as_different_claims(self):
        row = self.manifest['items'][0]
        row.update(http_status='000', bytes=0, sha256=None, failed=True, suspect=True)
        result = self.run_audit()
        ref = result['references'][0]
        self.assertEqual(ref['join_status'], 'exact_saved_capture')
        self.assertEqual(ref['reported']['http_status'], '000')
        self.assertTrue(ref['reported']['failed'])
        self.assertEqual(result['index_rows'][0]['http_status'], '200')
        self.assertNotIn('payload_verified', ref)

    def test_cdx_length_is_not_compared_with_recorded_payload_size(self):
        self.manifest['items'][0]['bytes'] = 26706 + 200
        result = self.run_audit()
        self.assertEqual(result['index_rows'][0]['reported_cdx_length'], '26706')
        self.assertEqual(result['references'][0]['reported']['bytes'], 26906)
        self.assertEqual(result['references'][0]['join_status'], 'exact_saved_capture')
        self.assertNotIn('payload_size_mismatch', result['references'][0])

    def test_malformed_rows_are_retained_but_cannot_support_a_join(self):
        data = b'unknown response format\n' + index_line(time='20130230091245')
        data += index_line(status='999') + index_line(digest='not-a-digest') + index_line(length='-1')
        data += index_line(url='not-a-url') + index_line(mime='???')
        self.indexes[next(iter(self.indexes))] = data
        result = self.run_audit()
        self.assertEqual(result['counts']['malformed_index_rows'], 7)
        self.assertEqual(result['counts']['eligible_index_rows'], 0)
        self.assertEqual(result['references'][0]['join_status'], 'no_saved_original_url')
        self.assertTrue(all(r['issues'] for r in result['index_rows']))

    def test_invalid_utf8_long_lines_and_physical_blank_lines_have_lossless_witnesses(self):
        original = b'diagnostic \xed\xa0\x80' + b'x' * 2000
        self.indexes[next(iter(self.indexes))] = b'\n' + original + b'\n\n' + index_line()
        result = self.run_audit()
        rows = result['index_rows']
        self.assertEqual([r['line'] for r in rows], [2, 4])
        self.assertEqual(bytes.fromhex(rows[0]['raw_bytes_hex']), original)
        self.assertEqual(result['references'][0]['exact_rows'], [1])
        self.assertIn('invalid_utf8', rows[0]['issues'])

    def test_large_decimal_length_is_preserved_without_integer_conversion_or_truncation(self):
        length = '9' * 5000
        row = cdx.parse_indexes({'index': index_line(length=length)})[0]
        self.assertTrue(row['eligible_for_join'])
        self.assertEqual(row['reported_cdx_length'], length)

    def test_unsupported_wrappers_and_missing_urls_are_explicit(self):
        urls = [None, '', 'https://example.invalid/',
                'https://web.archive.org/web/*/' + URL,
                wrapper(time='20130230091245'), 'https://web.archive.org/web/2013/' + URL,
                wrapper(url='not-http'), 'https://web.archive.org/save/' + URL]
        kinds = [cdx.capture_reference(url)['kind'] for url in urls]
        self.assertEqual(kinds[:3], ['missing_url', 'invalid_url', 'non_wayback_url'])
        self.assertTrue(all(k == 'unsupported_wayback_url' for k in kinds[3:]))

    def test_capture_modifiers_are_retained_not_equated_to_raw_payloads(self):
        for modifier in ('', 'id_', 'im_', 'if_'):
            result = cdx.capture_reference(wrapper(modifier=modifier))
            self.assertEqual(result['kind'], 'capture_reference')
            self.assertEqual(result['modifier'], modifier)
            self.assertEqual(result['original_url'], URL)

    def test_duplicate_unsafe_paths_and_json_keys_are_rejected(self):
        for name in ('images/example.jpg', 'IMAGES/EXAMPLE.JPG', '../outside'):
            with self.subTest(name=name):
                manifest = copy.deepcopy(self.manifest)
                manifest['items'].append(dict(manifest['items'][0], path=name))
                with self.assertRaises(ValueError):
                    cdx.assemble(self.indexes, manifest, self.tsvs)
        with self.assertRaisesRegex(ValueError, 'duplicate JSON key'):
            cdx.evidence.load_json(b'{"items":[],"items":[]}')

    def test_missing_tsv_url_and_invalid_encoding_do_not_become_capture_witnesses(self):
        name = next(iter(self.tsvs))
        self.tsvs[name] = b'only-path\n' + ('image\t' + wrapper()).encode() + b'\t\xed\xa0\x80\n'
        result = self.run_audit()
        refs = result['references'][2:]
        self.assertEqual([r['kind'] for r in refs], ['missing_url', 'invalid_encoding'])
        self.assertNotIn('exact_rows', refs[1])
        self.assertEqual(result['counts']['tsv_rows_with_missing_url'], 1)

    def test_lists_are_uncapped_and_input_dictionary_order_does_not_change_output(self):
        data = b''.join(index_line(url=URL + f'?i={i}') for i in range(700))
        self.indexes[cdx.LANE + '_logs/cdx_many.txt'] = data
        result = self.run_audit()
        self.assertEqual(result['counts']['index_nonblank_rows'], 701)
        self.indexes = dict(reversed(list(self.indexes.items())))
        self.assertEqual(cdx.evidence.serialize(self.run_audit()), cdx.evidence.serialize(result))

    def test_original_url_query_and_fragment_are_not_discarded_or_decoded(self):
        original = URL + '?next=a%2Fb&x=1#part'
        parsed = cdx.capture_reference(wrapper(url=original))
        self.assertEqual(parsed['original_url'], original)
        self.assertNotEqual(parsed['original_url'], original.replace('%2F', '/'))

    def test_invalid_timestamp_shapes_and_calendar_values_fail(self):
        for value in ('2013122909124', '201312290912450', '20130229091245',
                      '00001229091245', '20131229241245', '20131229096045'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                cdx.timestamp_utc(value)


class CaptureInputTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        files = {cdx.LANE + 'MANIFEST.json': json.dumps(dict(items=[dict(
            path='missing/file', source_url=wrapper(), effective_url=wrapper())])).encode(),
                 cdx.LANE + '_logs/cdx_example.txt': index_line(),
                 cdx.LANE + '_logs/batch.tsv': ('missing/file\t' + wrapper() + '\n').encode()}
        baseline = b''.join((json.dumps(dict(paths=[name], **cdx.evidence.fingerprint(data))) + '\n').encode()
                            for name, data in sorted(files.items()))
        files[cdx.BASELINE] = baseline
        files[cdx.PREREG] = (cdx.ROOT / cdx.PREREG).read_bytes()
        for name, data in files.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        context = patch.object(cdx, 'BASELINE_SHA256', cdx.evidence.fingerprint(baseline)['sha256'])
        context.start()
        self.addCleanup(context.stop)

    def test_supplied_root_is_self_contained_and_no_payload_or_addition_is_opened(self):
        before = {p: p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        with patch.object(cdx, 'ROOT', self.root / 'nonexistent'):
            result = cdx.collect(self.root)
        self.assertEqual(result['counts']['capture_reference_joins'], dict(exact_saved_capture=3))
        self.assertEqual(before, {p: p.read_bytes() for p in self.root.rglob('*') if p.is_file()})
        (self.root / cdx.LANE / '_logs/unregistered.tsv').write_bytes(b'../bad\turl\n')
        (self.root / cdx.LANE / '_logs/cdx_unregistered.txt').write_bytes(b'not evidence\n')
        self.assertEqual(cdx.collect(self.root), result)

    def test_changed_missing_baseline_registration_and_archive_fail_closed(self):
        for name in (cdx.BASELINE, cdx.PREREG, cdx.LANE + 'MANIFEST.json',
                     cdx.LANE + '_logs/cdx_example.txt', cdx.LANE + '_logs/batch.tsv'):
            with self.subTest(name=name):
                path = self.root / name
                data = path.read_bytes()
                path.write_bytes(data + b'\n')
                with self.assertRaisesRegex(ValueError, 'pinned input differs'):
                    cdx.collect(self.root)
                path.unlink()
                with self.assertRaises(FileNotFoundError):
                    cdx.collect(self.root)
                path.write_bytes(data)

    def test_changed_helper_code_is_not_silently_used(self):
        with patch.object(cdx, 'HELPER_SHA256', '0' * 64), self.assertRaisesRegex(ValueError, 'helper code differs'):
            cdx.collect(self.root)

    def test_duplicate_or_unsafe_baseline_entries_fail_before_any_named_input_open(self):
        path = self.root / cdx.BASELINE
        baseline = path.read_bytes()
        first = json.loads(baseline.splitlines()[0])
        for name in (first['paths'][0], '../outside'):
            with self.subTest(name=name):
                bad = baseline + (json.dumps(dict(first, paths=[name])) + '\n').encode()
                path.write_bytes(bad)
                with (patch.object(cdx, 'BASELINE_SHA256', cdx.evidence.fingerprint(bad)['sha256']),
                      self.assertRaisesRegex(ValueError, 'duplicate|unsafe path')):
                    cdx.collect(self.root)

    def test_links_reparse_points_rejected_before_reading(self):
        directory = SimpleNamespace(st_mode=stat.S_IFDIR, st_file_attributes=0)
        for mode, flags in ((stat.S_IFLNK, 0), (stat.S_IFDIR, stat.FILE_ATTRIBUTE_REPARSE_POINT)):
            link = SimpleNamespace(st_mode=mode, st_file_attributes=flags)
            with (patch.object(Path, 'lstat', side_effect=[directory, link]),
                  patch.object(Path, 'read_bytes') as read,
                  self.assertRaisesRegex(ValueError, 'link or reparse point')):
                cdx.evidence.read_regular(self.root, 'parent/file')
            read.assert_not_called()

    def test_default_comparison_is_read_only_and_stale_report_fails(self):
        path = self.root / cdx.REPORT
        data = cdx.evidence.serialize(cdx.collect(self.root))
        path.write_bytes(data)
        with (patch.object(sys, 'argv', ['cdx', '--root', str(self.root)]),
              contextlib.redirect_stdout(io.StringIO())):
            cdx.main()
        self.assertEqual(path.read_bytes(), data)
        path.write_bytes(data + b'\n')
        with (patch.object(sys, 'argv', ['cdx', '--root', str(self.root)]),
              contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit)):
            cdx.main()
        self.assertEqual(path.read_bytes(), data + b'\n')

    def test_write_requires_new_file_outside_both_input_and_runner_evidence_roots(self):
        destination = self.root / 'fresh.json'
        with (patch.object(sys, 'argv', ['cdx', '--root', str(self.root), '--write', str(destination)]),
              contextlib.redirect_stdout(io.StringIO())):
            cdx.main()
        saved = destination.read_bytes()
        runner = self.root / 'runner'
        for target in (destination, self.root / cdx.LANE / 'new.json', runner / 'corpus/new.json'):
            with (patch.object(cdx, 'ROOT', runner),
                  patch.object(sys, 'argv', ['cdx', '--root', str(self.root), '--write', str(target)]),
                  contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit)):
                cdx.main()
        self.assertEqual(destination.read_bytes(), saved)
        self.assertFalse((runner / 'corpus/new.json').exists())


class RecordedCaptureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = cdx.collect()

    def test_frozen_report_registration_and_recorded_counts_reproduce(self):
        result = self.result
        self.assertEqual(cdx.evidence.read_regular(cdx.ROOT, cdx.REPORT), cdx.evidence.serialize(result))
        self.assertEqual(result['registration_commit'], cdx.REGISTRATION_COMMIT)
        self.assertEqual(result['counts']['index_files'], 15)
        self.assertEqual(result['counts']['index_nonblank_rows'], 1261)
        self.assertEqual(result['counts']['malformed_index_rows'], 0)
        self.assertEqual(result['counts']['index_record_classes'],
                         dict(http_error=185, redirect=227, revisit=43, success=806))
        self.assertEqual(len(result['inputs']), 29)
        self.assertEqual(result['counts']['capture_joins_by_field'], {
            'effective_url:exact_saved_capture': 15, 'source_url:exact_saved_capture': 15,
            'tsv_url:exact_saved_capture': 48, 'tsv_url:no_saved_original_url': 4})
        self.assertEqual(result['counts']['reference_kinds'],
                         dict(capture_reference=82, missing_url=2, non_wayback_url=2294))

    def test_every_index_row_has_an_exact_pinned_physical_line_witness(self):
        cache = {}
        for row in self.result['index_rows']:
            if row['input'] not in cache:
                cache[row['input']] = cdx.evidence.read_regular(cdx.ROOT, row['input']).splitlines()
            original = cache[row['input']][row['line'] - 1]
            self.assertEqual(row['raw'].encode('utf-8'), original)
            self.assertEqual(row['fields'], row['raw'].split())

    def test_every_reference_join_is_exact_complete_and_never_nearest_capture(self):
        rows = self.result['index_rows']
        for ref in self.result['references']:
            if ref['kind'] != 'capture_reference':
                self.assertNotIn('exact_rows', ref)
                continue
            exact = [r['row_index'] for r in rows if r['eligible_for_join'] and
                     (r['timestamp'], r['original_url']) == (ref['timestamp'], ref['original_url'])]
            other = [r['row_index'] for r in rows if r['eligible_for_join'] and
                     r['original_url'] == ref['original_url'] and r['timestamp'] != ref['timestamp']]
            self.assertEqual(ref['exact_rows'], exact)
            self.assertEqual(ref['other_timestamp_rows'], other)
            self.assertNotIn('publication_date', ref)

    def test_every_acquisition_url_and_tsv_reference_matches_its_original_input(self):
        manifest = cdx.evidence.load_json(cdx.evidence.read_regular(cdx.ROOT, cdx.LANE + 'MANIFEST.json'))
        cache = {}
        for ref in self.result['references']:
            if 'manifest_index' in ref:
                original = manifest['items'][ref['manifest_index']]
                self.assertEqual(ref['url'], original.get(ref['field']))
                self.assertEqual(ref['path'], original['path'])
                self.assertEqual(ref['reported'], {k: original[k] for k in cdx.LABELS if k in original})
            else:
                if ref['input'] not in cache:
                    cache[ref['input']] = cdx.evidence.read_regular(cdx.ROOT, ref['input']).splitlines()
                self.assertEqual(ref['raw'].encode('utf-8'), cache[ref['input']][ref['line'] - 1])
                self.assertEqual(ref['url'], ref['fields'][1])

    def test_four_unmatched_requests_are_not_claimed_to_be_historically_absent(self):
        counts = self.result['counts']
        self.assertEqual(counts['unique_requested_captures'], 52)
        self.assertEqual(counts['unique_requested_captures_with_exact_rows'], 48)
        self.assertEqual(counts['capture_reference_joins'],
                         dict(exact_saved_capture=78, no_saved_original_url=4))
        absent = [r for r in self.result['references'] if r.get('join_status') == 'no_saved_original_url']
        self.assertEqual([r['line'] for r in absent], [34, 35, 36, 37])
        self.assertTrue(all(r['original_url'].startswith('http://842659713.xyz/') for r in absent))
        self.assertTrue(all(r['field'] == 'tsv_url' and not r['exact_rows'] for r in absent))

    def test_two_conflicting_duplicate_keys_keep_both_digest_tokens(self):
        rows = self.result['index_rows']
        groups = self.result['duplicate_capture_keys']
        self.assertEqual(len(groups), 2)
        for group in groups:
            self.assertEqual(group['timestamp'], '20240925045528')
            self.assertTrue(group['conflicting_claims'])
            self.assertEqual(len(group['row_indices']), 2)
            self.assertEqual(len({rows[i]['digest_token'] for i in group['row_indices']}), 2)
            self.assertFalse(any(r.get('timestamp') == group['timestamp'] and
                                 r.get('original_url') == group['original_url']
                                 for r in self.result['references']))

    def test_failed_207_fetch_stays_failed_despite_exact_capture_witnesses(self):
        refs = [r for r in self.result['references'] if r.get('manifest_index') == 11]
        self.assertEqual(len(refs), 2)
        for ref in refs:
            self.assertEqual(ref['path'], '2015-1033/1033adacic.cf_207.noext')
            self.assertTrue(ref['reported']['failed'])
            self.assertEqual(ref['reported']['http_status'], '000')
            self.assertIsNone(ref['reported']['sha256'])
            self.assertEqual(ref['join_status'], 'exact_saved_capture')
            self.assertEqual([self.result['index_rows'][i]['http_status'] for i in ref['exact_rows']], ['200'])


if __name__ == '__main__':
    unittest.main()
