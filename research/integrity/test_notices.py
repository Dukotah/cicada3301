from hashlib import sha256
import contextlib
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from research.integrity import inventory


class MaintenanceNoticeTests(unittest.TestCase):
    def test_only_exact_named_and_pinned_notice_is_separate(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in inventory.COLLECTIONS:
                (root / name).mkdir()
            (root / 'corpus/original').write_bytes(b'original')
            baseline = inventory.manifest(inventory.inventory(root))
            notice = root / 'corpus/LICENSES.md'
            raw = b'fixture notice\n'
            notice.write_bytes(raw)
            pin = len(raw), sha256(raw).hexdigest()
            with patch.object(inventory, 'MAINTENANCE_NOTICES', {'corpus/LICENSES.md': pin}):
                inventory.verify(inventory.inventory(root), baseline)
                notice.write_bytes(raw + b'changed')
                with self.assertRaisesRegex(ValueError, 'maintenance notice'):
                    inventory.inventory(root)
                notice.write_bytes(raw)
                (root / 'corpus/OTHER-NOTICE.md').write_bytes(raw)
                with self.assertRaises(ValueError):
                    inventory.verify(inventory.inventory(root), baseline)

    def test_current_notice_exists_and_matches_its_separate_pin(self):
        for name, expected in inventory.MAINTENANCE_NOTICES.items():
            self.assertEqual(inventory.fingerprint(inventory.ROOT / name), expected)

    def test_old_snapshot_without_the_later_notice_is_supported(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in inventory.COLLECTIONS:
                (root / name).mkdir()
            self.assertEqual(inventory.inventory(root), {})

    def test_export_check_cannot_write_into_runner_archive(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            export, runner = root / 'export', root / 'runner'
            for name in inventory.COLLECTIONS:
                (export / name).mkdir(parents=True)
            destination = runner / 'corpus/new.jsonl'
            destination.parent.mkdir(parents=True)
            with (patch.object(inventory, 'ROOT', runner),
                  patch.object(sys, 'argv', ['inventory', '--root', str(export), '--write', str(destination)]),
                  contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error):
                inventory.main()
            self.assertEqual(error.exception.code, 1)
            self.assertFalse(destination.exists())


if __name__ == '__main__':
    unittest.main()
