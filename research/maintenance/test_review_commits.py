import json
import contextlib
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from research.maintenance import review_commits


class RedactedReviewTests(unittest.TestCase):
    def test_recognized_token_is_reported_without_the_value(self):
        secret = b'ghp_' + b'A' * 36
        result = review_commits.scan(b'prefix\n' + secret)
        self.assertEqual(result, [dict(rule='github_token', line=2)])
        self.assertNotIn(secret.decode(), json.dumps(result))

    def test_private_key_and_literal_credentials_are_detected(self):
        data = b'-----BEGIN ' + b'PRIVATE KEY-----\npassword="a planted fixture"'
        self.assertEqual({r['rule'] for r in review_commits.scan(data)},
                         {'private_key', 'credential_literal'})

    def test_public_keys_and_sha256_metadata_are_not_credentials(self):
        self.assertEqual(review_commits.scan(b'-----BEGIN PGP PUBLIC KEY BLOCK-----\n' +
                                            b'"sha256":"' + b'a' * 64 + b'"'), [])

    def test_explicit_commit_count_is_enforced_before_reading_blobs(self):
        with (patch.object(review_commits, 'git', return_value=b'one\ntwo\n'),
              self.assertRaisesRegex(ValueError, 'commit count')):
            review_commits.collect(base='base', head='head', expected_commits=9)

    def test_cli_cannot_write_into_archive_or_git_trees(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ('corpus', '.git'):
                output = root / name / 'new.json'
                with (patch.object(review_commits, 'ROOT', root),
                      patch.object(review_commits, 'collect') as collect,
                      patch.object(sys, 'argv', ['review', '--write', str(output)]),
                      contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit)):
                    review_commits.main()
                collect.assert_not_called()
                self.assertFalse(output.exists())


if __name__ == '__main__':
    unittest.main()
