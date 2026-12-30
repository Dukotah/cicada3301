from hashlib import sha1, sha256
import json
from pathlib import Path
import unittest

from research.maintenance import audit


ROOT = Path(__file__).resolve().parents[2]


class ProvenanceMetadataTests(unittest.TestCase):
    def test_public_source_witnesses_match_local_source_bytes_and_links(self):
        report = json.loads((ROOT / 'research/maintenance/public-provenance.json').read_bytes())
        sources = references = present = 0
        for repository in report['repositories']:
            self.assertFalse(repository['tree_truncated'])
            for source in repository['source_matches']:
                sources += 1
                data = (ROOT / source['local_source']).read_bytes()
                self.assertEqual(sha256(data).hexdigest(), source['local_sha256'])
                self.assertEqual(sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest(),
                                 source['source_git_blob'])
                links = {(r['line'], r['target']) for r in audit.links(data.decode('utf-8'))}
                for witness in source['references']:
                    references += 1
                    self.assertIn((witness['line'], witness['target']), links)
                    self.assertFalse(witness['restored'])
                    if witness['upstream_entry'] is not None:
                        present += 1
                        self.assertEqual(witness['upstream_path'], witness['upstream_entry']['path'])
        self.assertEqual((sources, references, present), (11, 660, 542))
        self.assertEqual(report['payload_downloads'], 0)
        self.assertEqual(report['payload_restorations'], 0)

    def test_already_preserved_blob_witnesses_are_exact_not_new_restorations(self):
        report = json.loads((ROOT / 'research/maintenance/public-provenance.json').read_bytes())
        self.assertEqual(len(report['existing_local_blob_witnesses']), 9)
        for witness in report['existing_local_blob_witnesses']:
            self.assertTrue(witness['paths_in_aff76d4'])
            for name in witness['paths_in_aff76d4']:
                data = (ROOT / name).read_bytes()
                self.assertEqual(len(data), witness['bytes'])
                self.assertEqual(sha256(data).hexdigest(), witness['sha256'])
                self.assertEqual(sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest(),
                                 witness['git_blob'])

    def test_recorded_triage_preserves_all_retained_findings(self):
        recorded = json.loads((ROOT / 'research/maintenance/triage.json').read_bytes())
        current = audit.collect()
        self.assertEqual(recorded['findings'], current['findings'])
        self.assertEqual(len(recorded['findings']), 749)
        self.assertEqual(current['counts']['maintained_findings'], 0)
        for finding in recorded['findings']:
            self.assertIn('root_cause', finding)
            self.assertIn('severity', finding)
            self.assertIn('actionability', finding)


if __name__ == '__main__':
    unittest.main()
