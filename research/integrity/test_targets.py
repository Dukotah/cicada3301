import contextlib
import copy
from hashlib import sha256
import io
import json
from pathlib import Path
import stat
import sys
import tempfile
import unittest
from unittest.mock import patch

from research.integrity import acquisition_evidence as evidence
from research.integrity import targets


def row(name='liber-primus/data/a.bin', data=b'one', **extra):
    return dict(path='/old/cicada3301/' + name, size=len(data),
                sha256=sha256(data).hexdigest(), **{'class': 'fixture', **extra})


class TargetJoinTests(unittest.TestCase):
    def test_exact_different_missing_outside_and_unmapped_are_separate(self):
        baseline = {'corpus/a': evidence.fingerprint(b'one')}
        observed = {**baseline, 'liber-primus/a': evidence.fingerprint(b'two')}
        rows = [row('corpus/a'), row('liber-primus/a'), row('liber-primus/missing'),
                dict(row(), path='/unrecognized/host/file')]
        result = targets.assemble(rows, baseline, observed)
        self.assertEqual([t['byte_match'] for t in result['targets']],
                         ['exact', 'different', 'missing', 'unmapped'])
        self.assertEqual([t['scope'] for t in result['targets']],
                         ['baseline', 'outside_baseline', 'outside_baseline', 'unmapped_label'])
        self.assertEqual(result['targets'][2]['equal_byte_paths'],
                         [dict(path='corpus/a', population='baseline')])
        self.assertEqual(result['counts']['missing_with_equal_byte_paths'], 1)

    def test_all_copy_candidates_and_duplicate_rows_are_retained(self):
        baseline = {p: evidence.fingerprint(b'one') for p in ('corpus/b', 'corpus/a')}
        rows = [row('liber-primus/missing')] * 2
        result = targets.assemble(rows, baseline, baseline)
        self.assertEqual(len(result['targets'][0]['equal_byte_paths']), 2)
        self.assertEqual(result['targets'][0]['same_label_rows'], [0, 1])
        self.assertEqual(result['targets'][1]['target_index'], 1)
        self.assertEqual(result['counts']['duplicate_label_rows'], 1)

    def test_original_metadata_is_retained_without_mutation(self):
        rows = [row(notes='original absolute label is metadata', custom=True)]
        saved = copy.deepcopy(rows)
        result = targets.assemble(rows, {}, {})
        self.assertEqual(rows, saved)
        self.assertEqual(result['targets'][0]['reported'], saved[0])

    def test_no_basename_promotion_or_partial_fingerprint_matches(self):
        item = row()
        observed = {'corpus/a.bin': dict(bytes=item['size'] + 1, sha256=item['sha256'])}
        result = targets.assemble([item], {}, observed)['targets'][0]
        self.assertEqual(result['byte_match'], 'missing')
        self.assertEqual(result['equal_byte_paths'], [])

    def test_invalid_or_host_sensitive_paths_are_not_openable(self):
        for suffix in ('../outside', 'liber-primus/../outside', 'liber-primus/a\\b',
                       'liber-primus/C:/file', 'liber-primus//file'):
            with self.subTest(suffix=suffix), self.assertRaises(ValueError):
                targets.normalized_label('/old/cicada3301/' + suffix)
        for name in ('/etc/passwd', '/old/cicada3301/.git/config',
                     '/cicada3301/one/cicada3301/two'):
            self.assertIsNone(targets.normalized_label(name))

    def test_invalid_rows_and_fingerprints_fail(self):
        for change in (dict(size=True), dict(size=-1), dict(sha256='bad'),
                       {'class': ''}, dict(path=None)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                targets.assemble([{**row(), **change}], {}, {})
        with self.assertRaises(ValueError):
            targets.assemble({}, {}, {})

    def test_uncapped_and_deterministic_copy_lists(self):
        baseline = {f'corpus/{i:04}': evidence.fingerprint(b'one') for i in range(150)}
        one = targets.assemble([row()] * 151, baseline, baseline)
        two = targets.assemble([row()] * 151, dict(reversed(list(baseline.items()))),
                               dict(reversed(list(baseline.items()))))
        self.assertEqual(targets.serialize(one), targets.serialize(two))
        self.assertEqual(len(one['targets']), 151)
        self.assertEqual(len(one['targets'][0]['equal_byte_paths']), 150)


class TargetInputTests(unittest.TestCase):
    def setUp(self):
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.root = Path(home.name)
        self.baseline = {'corpus/a': evidence.fingerprint(b'one')}
        baseline = (json.dumps(dict(bytes=3, sha256=sha256(b'one').hexdigest(),
                                    paths=['corpus/a'])) + '\n').encode()
        data = {targets.REGISTER: json.dumps([row('corpus/a'), row('liber-primus/missing')]).encode(),
                targets.BASELINE: baseline, targets.HELPER: Path(evidence.__file__).read_bytes(),
                targets.PREREG: b'fixture registration\n', 'corpus/a': b'one'}
        for name, raw in data.items():
            self.put(name, raw)
        pins = {name: sha256(data[name]).hexdigest() for name in targets.PINS}
        self.addCleanup(patch.stopall)
        patch.object(targets, 'PINS', pins).start()

    def put(self, name, raw):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)

    def test_root_isolation_and_unrelated_additions_are_not_witnesses(self):
        one = targets.collect(self.root)
        self.put('liber-primus/unregistered', b'one')
        self.put('corpus/later-notice', b'later')
        self.assertEqual(targets.serialize(one), targets.serialize(targets.collect(self.root)))
        self.assertEqual(one['targets'][1]['byte_match'], 'missing')

    def test_changed_pins_and_baseline_bytes_fail(self):
        for name in (*targets.PINS, 'corpus/a'):
            original = (self.root / name).read_bytes()
            self.put(name, original + b'x')
            with self.subTest(name=name), self.assertRaises(ValueError):
                targets.collect(self.root)
            self.put(name, original)

    def test_missing_baseline_file_fails_not_a_missing_target(self):
        (self.root / 'corpus/a').unlink()
        with self.assertRaises(FileNotFoundError):
            targets.collect(self.root)

    def test_duplicate_keys_and_unsafe_baseline_paths_fail(self):
        for raw in (b'{"a":1,"a":2}', b'{"bytes":3,"sha256":"' + b'0'*64 +
                    b'","paths":["../outside"]}'):
            name = targets.REGISTER if raw.startswith(b'{"a"') else targets.BASELINE
            original = (self.root / name).read_bytes()
            self.put(name, raw)
            message = 'duplicate JSON key' if name == targets.REGISTER else 'unsafe path'
            with (patch.dict(targets.PINS, {name: sha256(raw).hexdigest()}),
                  self.assertRaisesRegex(ValueError, message)):
                targets.collect(self.root)
            self.put(name, original)

    def test_links_and_reparse_points_rejected_before_read(self):
        for mode, flags in ((stat.S_IFLNK, 0), (stat.S_IFDIR, stat.FILE_ATTRIBUTE_REPARSE_POINT)):
            with (patch.object(Path, 'lstat') as info, patch.object(Path, 'read_bytes') as read,
                  self.assertRaisesRegex(ValueError, 'link')):
                info.return_value.st_mode = mode
                info.return_value.st_file_attributes = flags
                targets.collect(self.root)
            read.assert_not_called()

    def run_main(self, *args):
        with (patch.object(sys, 'argv', ['targets', '--root', str(self.root), *map(str, args)]),
              contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO())):
            targets.main()

    def test_new_output_only_and_input_tree_protection(self):
        destination = self.root / 'new.json'
        self.run_main('--write', destination)
        saved = destination.read_bytes()
        with self.assertRaises(SystemExit):
            self.run_main('--write', destination)
        self.assertEqual(destination.read_bytes(), saved)
        for path in (self.root / 'corpus/new.json', targets.ROOT / 'archive/new.json'):
            with self.subTest(path=path), self.assertRaises(SystemExit):
                self.run_main('--write', path)

    def test_default_comparison_is_read_only_and_changed_report_fails(self):
        self.put(targets.REPORT, targets.serialize(targets.collect(self.root)))
        self.run_main()
        self.put(targets.REPORT, b'{}')
        with self.assertRaises(SystemExit):
            self.run_main()
        self.assertEqual((self.root / targets.REPORT).read_bytes(), b'{}')


class RecordedTargetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = json.loads((targets.ROOT / targets.REPORT).read_bytes())

    def test_recorded_report_reproduces_byte_for_byte(self):
        self.assertEqual(targets.serialize(targets.collect()),
                         (targets.ROOT / targets.REPORT).read_bytes())

    def test_all_original_rows_and_indices_are_retained(self):
        rows = json.loads((targets.ROOT / targets.REGISTER).read_bytes())
        self.assertEqual(len(rows), 486)
        self.assertEqual([r['reported'] for r in self.result['targets']], rows)
        self.assertEqual([r['target_index'] for r in self.result['targets']], list(range(486)))
        self.assertEqual(self.result['counts']['by_byte_match'],
                         dict(exact=4, different=13, missing=469))

    def test_missing_paths_are_not_promoted_by_equal_byte_copies(self):
        rows = [r for r in self.result['targets'] if r['byte_match'] == 'missing']
        self.assertEqual(len(rows), 469)
        self.assertEqual(sum(bool(r['equal_byte_paths']) for r in rows), 138)
        self.assertTrue(all(r['observed'] is None and r['baseline_record'] is None for r in rows))


if __name__ == '__main__':
    unittest.main()
