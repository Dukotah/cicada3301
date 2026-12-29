from pathlib import Path
import subprocess
import unittest


ROOT = Path(__file__).resolve().parents[2]
PREFIX = 'liber-primus/analysis/round18/L6-offset-marsaglia/data/'


class ReceiptIgnoreTests(unittest.TestCase):
    def test_authentic_receipt_names_would_not_be_hidden(self):
        for name in ('MANIFEST.json', 'checksums.sha256.txt'):
            with self.subTest(name=name):
                result = subprocess.run(['git', 'check-ignore', '--no-index', '-q', PREFIX + name], cwd=ROOT)
                self.assertEqual(result.returncode, 1)

    def test_large_payloads_and_unregistered_outputs_remain_ignored(self):
        for name in ('MARSAGLIA_CDROM.iso', 'iso/random.bin', 'unregistered-output.json'):
            with self.subTest(name=name):
                result = subprocess.run(['git', 'check-ignore', '--no-index', '-q', PREFIX + name], cwd=ROOT)
                self.assertEqual(result.returncode, 0)


if __name__ == '__main__':
    unittest.main()
