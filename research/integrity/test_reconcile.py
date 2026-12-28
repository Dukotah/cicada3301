import hashlib
from pathlib import Path
import tempfile
import unittest

import inventory
import reconcile


def record(data, **fields):
    return dict(bytes=len(data), sha256=hashlib.sha256(data).hexdigest(), **fields)


class ReconciliationTests(unittest.TestCase):
    def test_exact_reconstruction_and_copy_are_separate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ('one', 'two', 'wrong'):
                (root / name).write_bytes(b'a\n')
            entries = {p.name: inventory.fingerprint(p) for p in root.iterdir()}
            claims = [record(b'a\n', path='one'), record(b'a\r\n', path='two'),
                      record(b'b\n', path='wrong'), record(b'a\n', path='lost'),
                      record(b'a\r\n', path='moved'), record(b'unknown', path='absent')]
            result = reconcile.compare(root, entries, claims)
            self.assertEqual([r['status'] for r in result],
                             ['exact', 'crlf', 'different', 'missing', 'missing', 'missing'])
            self.assertEqual(result[3]['exact_copy'], 'one')
            self.assertEqual(result[4]['crlf_copy'], 'two')
            self.assertNotIn('exact_copy', result[5])
            self.assertEqual((root / 'two').read_bytes(), b'a\n')

    def test_both_size_and_digest_required(self):
        item = record(b'abc', path='absent')
        reconcile.compare(None, {'wrong': (4, item['sha256'])}, [item])
        self.assertEqual(item['status'], 'missing')
        self.assertNotIn('exact_copy', item)

    def test_failed_fetch_and_derived_non_file(self):
        failed = dict(path='unavailable', bytes=0, http_status='000', sha256=None)
        self.assertEqual(reconcile.claim('A', 0, failed)['status'], 'failed')
        self.assertEqual(reconcile.claim('capsule', 0, dict(path=None, status='derived')),
                         dict(source='capsule', index=0, status='non-file'))
        with self.assertRaises(ValueError):
            reconcile.claim('A', 1, dict(failed, http_status='200'))

    def test_path_conventions_and_provenance(self):
        a = reconcile.claim('A', 1, record(b'error', path='file', http_status='500', suspect=True))
        self.assertEqual(a['path'], 'corpus/A-primary-artifacts/file')
        self.assertTrue(a['suspect'])
        d = reconcile.claim('D', 2, record(b'', path='empty', provenance='UNRECORDED'))
        self.assertEqual(d['provenance'], 'UNRECORDED')
        g = reconcile.claim('G', 3, dict(path='/old/cicada3301/data/file', size=2, sha256='0'*64))
        self.assertEqual((g['path'], g['bytes']), ('data/file', 2))
        h = reconcile.claim('H', 4, record(b'test', recovered_to='corpus/H/copy', original_path='old'))
        self.assertEqual(h['path'], 'corpus/H/copy')

    def test_invalid_metadata_cannot_select_host_files(self):
        for path in ('../x', '/tmp/x', 'D:/x', 'a\\b', 'a/../b', 'a//b'):
            with self.subTest(path=path), self.assertRaises(ValueError):
                reconcile.claim('C', 1, record(b'', path=path, provenance='recorded'))
        with self.assertRaises(ValueError):
            reconcile.claim('G', 2, dict(path='/unknown/file', size=0, sha256='0'*64))


if __name__ == '__main__':
    unittest.main()
