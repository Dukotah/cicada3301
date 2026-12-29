from pathlib import Path
import stat
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from research.maintenance import audit


class DocumentationAuditTests(unittest.TestCase):
    def test_inline_reference_shortcut_html_and_angle_links(self):
        source = ('[inline](target.md "title") ![image](<image%20name.png>)\n'
                  '[named][id] [short]\n[id]: target.md\n[short]: target.md\n'
                  '<img src="image%20name.png"> <a href="target.md">x</a>\n')
        result = audit.check_documents({'README.md': source, 'target.md': '# Target'},
                                       ['README.md', 'target.md', 'image name.png'])
        self.assertEqual(result['findings'], [])
        self.assertEqual(result['counts']['local_references'], 6)

    def test_fenced_examples_and_comments_do_not_create_links(self):
        source = ('```md\n[x](missing)\n```\n'
                  '> ~~~~md\n> [x](missing)\n> ~~~~\n'
                  '<!-- [x](missing)\n[x](missing) -->\n'
                  '`[x](missing)`\n[real](target.md)\n')
        self.assertEqual(list(audit.links(source)), [dict(line=10, target='target.md', kind='inline')])

    def test_missing_and_case_mismatched_paths_are_not_hidden_on_windows(self):
        result = audit.check_documents({'README.md': '[x](target.md) [y](absent.md)'},
                                       ['README.md', 'Target.md'])
        self.assertEqual([r['issue'] for r in result['findings']], ['case_mismatch', 'missing_path'])
        self.assertEqual(result['findings'][0]['case_candidates'], ['Target.md'])

    def test_directories_relative_paths_and_percent_encoding(self):
        result = audit.check_documents({'docs/read.md': '[x](../data/) [y](../data/a%20b.txt)'},
                                       ['docs/read.md', 'data/a b.txt'])
        self.assertEqual(result['findings'], [])

    def test_external_urls_are_counted_but_never_fetched(self):
        source = '[x](https://example.invalid/) [y](mailto:x@example.invalid) [z](//example.invalid/)'
        result = audit.check_documents({'README.md': source}, ['README.md'])
        self.assertEqual(result['findings'], [])
        self.assertEqual(result['counts']['external_links_not_fetched'], 3)

    def test_parent_traversal_and_absolute_paths_are_reported_not_opened(self):
        result = audit.check_documents({'README.md': '[x](../outside) [y](/outside)'}, ['README.md'])
        self.assertEqual([r['issue'] for r in result['findings']], ['outside_repository'] * 2)

    def test_unicode_duplicate_headings_and_html_ids(self):
        text = '# Café — `one`\n# Café — `one`\n<a id="explicit"></a>\n'
        self.assertEqual(audit.anchors(text), {'café--one', 'café--one-1', 'explicit'})
        result = audit.check_documents({'README.md': '[x](#caf%C3%A9--one-1)\n' + text}, ['README.md'])
        self.assertEqual(result['findings'], [])

    def test_missing_anchor_is_distinct_from_missing_path(self):
        result = audit.check_documents({'README.md': '# Title\n[x](#missing)'}, ['README.md'])
        self.assertEqual(result['findings'][0]['issue'], 'anchor_not_found')

    def test_fenced_example_headings_do_not_supply_real_anchors(self):
        self.assertEqual(audit.anchors('# Real\n```md\n# Not real\n```\n'), {'real'})

    def test_undefined_reference_is_literal_text_not_a_broken_link(self):
        result = audit.check_documents({'README.md': '[x][not-defined]'}, ['README.md'])
        self.assertEqual(result['findings'], [])

    def test_multiline_code_span_does_not_create_html_links(self):
        text = "`<img src='missing.png'\n title='example'>`\n[real](target.md)"
        self.assertEqual(list(audit.links(text)), [dict(line=3, target='target.md', kind='inline')])

    def test_code_spans_do_not_cross_paragraph_boundaries(self):
        text = '`unmatched\n\n[real](target.md)\n\n`'
        self.assertEqual(list(audit.links(text)), [dict(line=3, target='target.md', kind='inline')])

    def test_malformed_archived_url_is_reported_without_crashing_triage(self):
        name = 'archive/branches-2026/old/README.md'
        result = audit.check_documents({name: '[broken](http://[broken)'}, [name])
        self.assertEqual(result['findings'][0]['issue'], 'invalid_target')
        self.assertEqual(result['findings'][0]['root_cause'], 'malformed_preserved_reference')

    def test_code_delimiters_must_match_exact_run_length(self):
        text = '``example ` [hidden](missing)`` [real](target.md)'
        self.assertEqual(list(audit.links(text)), [dict(line=1, target='target.md', kind='inline')])

    def test_unmatched_code_delimiter_does_not_hide_real_links(self):
        self.assertEqual(list(audit.links('`unmatched [real](target.md)')),
                         [dict(line=1, target='target.md', kind='inline')])

    def test_comment_syntax_inside_code_does_not_hide_following_links(self):
        self.assertEqual(list(audit.links('`<!--` [real](target.md)')),
                         [dict(line=1, target='target.md', kind='inline')])

    def test_fence_closer_with_info_string_is_not_a_closer(self):
        text = '```md\n```still-code\n[hidden](missing)\n```\n[real](target.md)'
        self.assertEqual(list(audit.links(text)), [dict(line=5, target='target.md', kind='inline')])

    def test_mathematical_brackets_are_not_reference_links(self):
        self.assertEqual(list(audit.links('    table[row][column]\n[&one][&two]')), [])

    def test_corpus_license_notice_is_maintained_not_archival(self):
        result = audit.check_documents({'corpus/LICENSES.md': '[x](missing)'}, ['corpus/LICENSES.md'])
        self.assertEqual(result['counts']['maintained_findings'], 1)
        self.assertEqual(result['findings'][0]['root_cause'], 'maintained_navigation_defect')

    def test_relocated_snapshot_has_navigation_candidate_not_restoration(self):
        name = 'archive/branches-2026/old/README.md'
        result = audit.check_documents({name: '[x](docs/current.md)'}, [name, 'docs/current.md'])
        finding = result['findings'][0]
        self.assertEqual(finding['root_cause'], 'snapshot_relocation')
        self.assertEqual(finding['navigation_candidate'], 'docs/current.md')
        self.assertEqual(finding['severity'], 'info')

    def test_preserved_and_template_findings_are_not_silently_discarded(self):
        names = ['archive/old.md', 'corpus/source.md', 'liber-primus/analysis/round18/RESULTS.md',
                 'liber-primus/data/source.md', 'docs/example.template.md', 'README.md']
        result = audit.check_documents({name: '[x](missing)' for name in names}, names)
        self.assertEqual(result['counts']['findings'], 6)
        self.assertEqual(result['counts']['maintained_findings'], 1)

    def test_dictionary_traversal_order_does_not_change_results(self):
        source = {'z.md': '[x](missing)', 'a.md': '[y](missing)'}
        first = audit.check_documents(source, source)
        self.assertEqual(first, audit.check_documents(dict(reversed(list(source.items()))), reversed(source)))

    def test_safe_read_rejects_unsafe_names_and_links(self):
        with tempfile.TemporaryDirectory() as name:
            for path in ('../outside', '/outside', 'a\\b', 'C:/outside'):
                with self.subTest(path=path), self.assertRaisesRegex(ValueError, 'unsafe'):
                    audit.read_regular(Path(name), path)
            directory = SimpleNamespace(st_mode=stat.S_IFDIR, st_file_attributes=0)
            link = SimpleNamespace(st_mode=stat.S_IFLNK, st_file_attributes=0)
            with (patch.object(Path, 'lstat', side_effect=[directory, link]),
                  patch.object(Path, 'read_bytes') as read, self.assertRaisesRegex(ValueError, 'link')):
                audit.read_regular(Path(name), 'parent/file')
            read.assert_not_called()


if __name__ == '__main__':
    unittest.main()
