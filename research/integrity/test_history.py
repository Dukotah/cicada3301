import unittest

import history


class HistoryTests(unittest.TestCase):
    def test_merge_and_deletion_retain_each_version_once(self):
        commits, versions = history.changes(
            b'commit:c\0\n:100644 000000 b 0 D\0a file\0'
            b'commit:b\0\n:100644 100644 a b M\0a file\0'
            b'commit:b\0\n:000000 100644 0 b A\0a file\0'
            b'commit:a\0\n:000000 100644 0 a A\0a file\0')
        self.assertEqual(commits, {'a', 'b', 'c'})
        self.assertEqual(versions, {'a file': {'a': 'a', 'b': 'b'}})

    def test_unsupported_mode_stops_audit(self):
        with self.assertRaisesRegex(ValueError, 'mode'):
            history.changes(b'commit:a\0\n:000000 120000 0 f A\0link\0')

    def test_prefer_recorded_path_then_current_snapshot_then_prior_copy(self):
        versions = {'same': {'old': 'a', 'other': 'b'}, 'present': {'copy': 'a'},
                    'gone': {'deleted': 'a'}, 'unmatched': {'other': 'b'}}
        current = {'same': 'other', 'present': 'copy'}
        matches = {(2, '1'): {'old': 'crlf', 'copy': 'raw'},
                   (2, '2'): {'deleted': 'raw', 'copy': 'raw'},
                   (2, '3'): {'deleted': 'raw'}}
        claims = [dict(source='A', index=i, path=path, bytes=2, sha256=str(i))
                  for i, path in enumerate(['same', 'absent', 'lost', 'unmatched', 'unknown'], 1)]
        result = history.evidence(claims, versions, current, matches)
        self.assertEqual([w['result'] for w in result['witnesses']],
                         ['same_crlf', 'snapshot_raw', 'earlier_raw', 'unmatched'])
        self.assertEqual(result['witnesses'][0]['commit'], 'a')
        self.assertEqual(result['counts']['A']['unmatched'], 2)

    def test_witness_selection_independent_of_traversal_order(self):
        claims = [dict(source='A', index=0, path='lost', bytes=2, sha256='s')]
        for names in ('ab', 'ba'):
            versions = {name: {'blob': 'commit'} for name in names}
            report = history.evidence(claims, versions, {}, {(2, 's'): {'blob': 'raw'}})
            self.assertEqual(report['witnesses'][0]['path'], 'a')


if __name__ == '__main__':
    unittest.main()
