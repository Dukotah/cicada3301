import tempfile
import unittest
from hashlib import sha256
from pathlib import Path

import check_signatures as audit


class ReplayTests(unittest.TestCase):
    def setUp(self):
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.home = Path(home.name)
        (self.home / 'public.gpg').write_bytes(audit.pinned(audit.KEYRING, audit.KEY_SHA256))
        self.warning = (audit.ROOT / 'pgp/messages/2017-04-final-warning.asc').read_bytes()

    def test_warning_and_changed_letter(self):
        result = audit.verify(self.home, self.warning)
        self.assertEqual(audit.verdict(result), ('VALID', 'ryg/RFKhKGIMa0DwTMvpYcDOWco', 1491348208))
        changed = self.warning.replace(b'Beware', b'Bewore', 1)
        self.assertEqual(audit.verdict(audit.verify(self.home, changed)), ('INVALID', None, None))

    def test_wrong_full_fingerprint_with_same_key_id(self):
        result = audit.verify(self.home, self.warning)
        fingerprint = audit.FINGERPRINT.encode()
        result.stdout = result.stdout.replace(fingerprint, b'0000' + fingerprint[4:])
        with self.assertRaisesRegex(ValueError, 'fingerprint'):
            audit.verdict(result)

    def test_reject_ambiguous_or_failed_verification(self):
        result = audit.verify(self.home, self.warning)
        result.returncode = 2
        with self.assertRaises(ValueError):
            audit.verdict(result)
        result.returncode = 0
        result.stdout *= 2
        with self.assertRaises(ValueError):
            audit.verdict(result)

    def test_unsigned_and_verifier_error_are_distinct(self):
        result = audit.verify(self.home, b'unsigned\n')
        self.assertEqual(audit.verdict(result), ('NO_SIGNATURE', None, None))
        result.stdout += b'[GNUPG:] FAILURE gpg-exit 1\n'
        with self.assertRaises(ValueError):
            audit.verdict(result)

    def test_line_endings_require_matching_size_and_digest(self):
        data = b'a\r\nb\r\n'
        row = {'bytes': len(data), 'sha256': sha256(data).hexdigest()}
        self.assertEqual(audit.recorded_bytes(data, row), ('exact', data))
        self.assertEqual(audit.recorded_bytes(b'a\nb\n', row), ('CRLF', data))
        with self.assertRaises(ValueError):
            audit.recorded_bytes(b'a\nc\n', row)
        row['bytes'] += 1
        with self.assertRaises(ValueError):
            audit.recorded_bytes(b'a\nb\n', row)
