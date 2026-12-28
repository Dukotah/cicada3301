import contextlib
import io
from pathlib import Path
import stat
import sys
import tempfile
import unittest
from unittest.mock import patch

import inventory


class InventoryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for name in inventory.COLLECTIONS:
            (self.root / name).mkdir()
        self.sample = self.root / 'corpus' / 'sample'
        self.copy = self.root / 'archive' / 'copy'
        self.sample.write_bytes(b'abc')
        self.copy.write_bytes(b'abc')
        self.entries = inventory.inventory(self.root)
        self.reference = inventory.manifest(self.entries)

    def test_known_digest_and_order(self):
        self.assertEqual(self.reference,
                         b'{"sha256": "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad", '
                         b'"bytes": 3, "paths": ["archive/copy", "corpus/sample"]}\n')
        inventory.verify(dict(reversed(self.entries.items())), self.reference)

    def test_one_byte_change_loss_and_addition(self):
        self.sample.write_bytes(b'abd')
        self.copy.rename(self.root / 'sources' / 'new')
        with contextlib.redirect_stderr(io.StringIO()) as messages, self.assertRaises(ValueError):
            inventory.verify(inventory.inventory(self.root), self.reference)
        self.assertEqual(messages.getvalue().splitlines(),
                         ["missing: 'archive/copy'", "changed: 'corpus/sample'", "unexpected: 'sources/new'"])

    def test_line_endings_are_significant(self):
        self.sample.write_bytes(b'a\n')
        self.copy.write_bytes(b'a\r\n')
        self.assertEqual(len(set(inventory.inventory(self.root).values())), 2)

    def test_duplicate_or_invalid_reference_fails(self):
        for bad in (self.reference * 2, b'{', b'[]'):
            with self.assertRaises(ValueError):
                inventory.verify(self.entries, bad)

    def test_reject_link_before_following(self):
        # Windows can require privileges to create actual links.
        for mode, flags in ((stat.S_IFLNK, 0), (stat.S_IFDIR, stat.FILE_ATTRIBUTE_REPARSE_POINT)):
            with patch.object(Path, 'lstat') as info, self.assertRaisesRegex(ValueError, 'link'):
                info.return_value.st_mode = mode
                info.return_value.st_file_attributes = flags
                list(inventory.files(self.root))

    def test_write_protects_existing_and_archived_files(self):
        for destination in (self.root / 'baseline', self.sample.parent / 'new'):
            baseline = self.root / 'baseline'
            baseline.write_bytes(b'keep')
            with (patch.object(sys, 'argv', ['inventory', '--root', str(self.root), '--write', str(destination)]),
                  contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error):
                inventory.main()
            self.assertEqual(error.exception.code, 1)
            self.assertEqual(baseline.read_bytes(), b'keep')
            self.assertEqual(inventory.inventory(self.root), self.entries)


if __name__ == '__main__':
    unittest.main()
