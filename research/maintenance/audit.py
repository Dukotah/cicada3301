"""Read-only local documentation/reference audit; no research programs are run."""

import argparse
from collections import Counter
import hashlib
import html
import json
from pathlib import Path, PurePosixPath
import posixpath
import re
import stat
import subprocess
import unicodedata
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[2]
START = '45382feee638a7d4a08c3b2ac4f02edc6b89c851'
DESTINATION = r'(<[^>]+>|(?:\\.|[^()\s]|\([^()]*\))+)'
INLINE = re.compile(r'!?\[[^\]\n]*\]\(\s*' + DESTINATION + r'(?:\s+["\'][^\n]*?["\'])?\s*\)')
DEFINITION = re.compile(r'^\s{0,3}\[([^\]]+)\]:\s*' + DESTINATION)
REFERENCE = re.compile(r'!?\[([^\]\n]+)\]\[([^\]\n]*)\]')
SHORTCUT = re.compile(r'(?<!!)\[([^\]\n]+)\](?![\[(])')
HTML_LINK = re.compile(r'<(?:a|img|source)\b[^>]*?\b(?:href|src)\s*=\s*["\']([^"\']+)["\']', re.I)
FRONT_DOORS = ('AGENTS.md', 'README.md', 'CONTRIBUTING.md', 'PICKUP-HERE.md',
               'docs/ARMADA-ROADMAP.md', 'docs/AI-AUTHORITY-ROADMAP.md',
               'liber-primus/PICKUP-HERE.md', 'liber-primus/analysis/README.md')


def read_regular(root, name):
    path = PurePosixPath(name)
    if (not name or path.is_absolute() or '..' in path.parts or '\\' in name or
            ':' in name or path.as_posix() != name):
        raise ValueError(f'unsafe repository path: {name!r}')
    current = Path(root).absolute()
    for part in ((), *((part,) for part in path.parts)):
        current = current.joinpath(*part)
        info = current.lstat()
        if (stat.S_ISLNK(info.st_mode) or
                getattr(info, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
            raise ValueError(f'link or reparse point: {name}')
    if not stat.S_ISREG(info.st_mode):
        raise ValueError(f'not a regular file: {name}')
    return current.read_bytes()


def fingerprint(data):
    return dict(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())


def visible_lines(text, strip_inline_code=True):
    """Remove fenced examples/comments/inline code without losing line numbers."""
    fence = None
    blocks = []
    for raw in text.splitlines():
        line = re.sub(r'^\s*(?:>\s*)+', '', raw)
        marker = re.match(r'^\s{0,3}(`{3,}|~{3,})', line)
        if fence is not None:
            if re.fullmatch(r'\s{0,3}' + re.escape(fence[0]) +
                            '{' + str(len(fence)) + r',}\s*', line):
                fence = None
            blocks.append('')
            continue
        if marker:
            fence = marker.group(1)
            blocks.append('')
            continue
        blocks.append(line)

    def blank(value):
        return re.sub(r'[^\n]', ' ', value)

    visible = '\n'.join(blocks)
    # GFM code spans may cross physical lines. A closing delimiter must have
    # exactly the opening run length; an unmatched backtick is literal text.
    masked = re.sub(r'(?<!`)(`+)(?!`)((?:(?!\n[ \t]*\n).)*?)(?<!`)\1(?!`)',
                    lambda match: blank(match.group()), visible, flags=re.S)
    output = list(masked if strip_inline_code else visible)
    # Looking for comments in the masked copy keeps <!-- inside code literal.
    for match in re.finditer(r'<!--.*?(?:-->|$)', masked, re.S):
        output[match.start():match.end()] = blank(match.group())
    yield from enumerate(''.join(output).split('\n'), 1)


def label(value):
    return ' '.join(value.split()).casefold()


def links(text):
    visible = list(visible_lines(text))
    definitions = {}
    for _, line in visible:
        if match := DEFINITION.match(line):
            definitions.setdefault(label(match.group(1)), match.group(2).strip('<>'))
    for number, line in visible:
        if DEFINITION.match(line):
            continue
        occupied = []
        for pattern, kind in ((INLINE, 'inline'), (REFERENCE, 'reference'), (HTML_LINK, 'html')):
            for match in pattern.finditer(line):
                if any(start < match.end() and match.start() < end for start, end in occupied):
                    continue
                occupied.append(match.span())
                if kind == 'reference':
                    key = label(match.group(2) or match.group(1))
                    target = definitions.get(key)
                    if target is None:
                        # Without a definition this is ordinary bracket text,
                        # not a rendered reference link (CommonMark/GFM).
                        continue
                else:
                    target = match.group(1).strip('<>')
                yield dict(line=number, target=html.unescape(target), kind=kind)
        for match in SHORTCUT.finditer(line):
            if (label(match.group(1)) in definitions and not any(
                    start < match.end() and match.start() < end for start, end in occupied)):
                yield dict(line=number, target=definitions[label(match.group(1))], kind='shortcut')


def anchors(text):
    """ATX/Setext headings and explicit HTML IDs; not a full Markdown renderer."""
    result, seen = set(), Counter()
    previous = None
    # Inline code belongs in headings, so strip backticks rather than its content.
    for _, line in visible_lines(text, strip_inline_code=False):
        line = line.replace('`', '')
        for value in re.findall(r'\b(?:id|name)\s*=\s*["\']([^"\']+)["\']', line):
            result.add(html.unescape(value))
        match = re.match(r'^\s{0,3}#{1,6}\s+(.+?)\s*#*\s*$', line)
        heading = match.group(1) if match else previous if re.fullmatch(r'\s*(?:=+|-+)\s*', line) else None
        if heading:
            heading = re.sub(r'\[([^\]]+)\]\([^)]*\)', r'\1', heading)
            heading = html.unescape(re.sub('<[^>]+>', '', heading)).lower()
            slug = ''.join(c for c in heading if c in '-_' or c.isspace() or
                           unicodedata.category(c)[0] in 'LN' or unicodedata.category(c) == 'Mn')
            slug = re.sub(r'\s', '-', slug)
            index = seen[slug]
            seen[slug] += 1
            result.add(slug + (f'-{index}' if index else ''))
        previous = line.strip() or None
    return result


def preservation_class(name):
    if name == 'corpus/LICENSES.md':
        return 'maintained_documentation'
    if name.startswith(('archive/', 'corpus/', 'puzzles/', 'sources/')):
        return 'preserved_archive'
    if name.endswith('.template.md'):
        return 'template_placeholder'
    if name.startswith('liber-primus/analysis/') and name != 'liber-primus/analysis/README.md':
        return 'historical_research_reference'
    if name.startswith('liber-primus/data/'):
        return 'preserved_data_reference'
    return 'maintained_documentation'


def disposition(item, known):
    """Triage local navigation only; never infer asset authenticity or rights."""
    category = item['preservation']
    if category == 'maintained_documentation':
        return dict(root_cause='maintained_navigation_defect', severity='error',
                    actionability='fix_documentation')
    if category == 'template_placeholder':
        return dict(root_cause='intentional_template_placeholder', severity='info',
                    actionability='preserve_placeholder')
    if item['issue'] == 'invalid_target':
        return dict(root_cause='malformed_preserved_reference', severity='warning',
                    actionability='review_markup_without_rewriting_evidence')
    if category == 'historical_research_reference':
        return dict(root_cause='unavailable_historical_receipt', severity='warning',
                    actionability='investigate_provenance_without_rewriting')
    source = item['source']
    for prefix, depth in (('archive/branches-2026/', 3),
                          ('corpus/H-branch-recovery/recovered/', 4)):
        if source.startswith(prefix) and '/sources/community/' not in source:
            original_name = '/'.join(source.split('/')[depth:])
            target = unquote(urlsplit(item['target']).path)
            candidate = posixpath.normpath(posixpath.join(posixpath.dirname(original_name), target))
            if candidate in known:
                return dict(root_cause='snapshot_relocation', severity='info',
                            actionability='use_downstream_navigation_not_edit_snapshot',
                            navigation_candidate=candidate)
    return dict(root_cause='upstream_relative_reference_not_preserved', severity='warning',
                actionability='provenance_and_rights_required_before_recovery')


def check_documents(documents, paths, check_anchors=True):
    paths = set(paths)
    directories = {'.'}
    for name in paths:
        directories.update(parent.as_posix() for parent in PurePosixPath(name).parents)
    known = paths | directories
    casefolded = {}
    for name in sorted(known):
        casefolded.setdefault(name.casefold(), []).append(name)
    heading_ids = {name: anchors(text) for name, text in documents.items()}
    issues, totals = [], Counter()
    for name, text in sorted(documents.items()):
        for ref in links(text):
            target = ref['target']
            item = dict(source=name, preservation=preservation_class(name), **ref)
            if target is None:
                item['issue'] = 'undefined_reference'
                issues.append(item)
                continue
            try:
                parts = urlsplit(target)
            except ValueError:
                item['issue'] = 'invalid_target'
                issues.append(item)
                continue
            if parts.scheme or parts.netloc:
                totals['external_links_not_fetched'] += 1
                continue
            totals['local_references'] += 1
            path = posixpath.normpath(posixpath.join(posixpath.dirname(name), unquote(parts.path))) if parts.path else name
            item['resolved_path'] = path
            if path == '..' or path.startswith('../') or path.startswith('/') or '\\' in path:
                item['issue'] = 'outside_repository'
            elif path not in known:
                candidates = casefolded.get(path.casefold(), [])
                item['issue'] = 'case_mismatch' if candidates else 'missing_path'
                if candidates:
                    item['case_candidates'] = candidates
            elif check_anchors and parts.fragment and path in heading_ids:
                fragment = unquote(parts.fragment)
                totals['markdown_fragments_checked'] += 1
                if fragment not in heading_ids[path]:
                    item.update(issue='anchor_not_found', fragment=fragment)
            if 'issue' in item:
                issues.append(item)
    for item in issues:
        item.update(disposition(item, known))
    actionable = [r for r in issues if r['preservation'] == 'maintained_documentation']
    return dict(counts=dict(markdown_files=len(documents), **dict(sorted(totals.items())),
                            findings=len(issues), maintained_findings=len(actionable),
                             findings_by_preservation=dict(sorted(Counter(r['preservation'] for r in issues).items())),
                             findings_by_issue=dict(sorted(Counter(r['issue'] for r in issues).items())),
                             findings_by_root_cause=dict(sorted(Counter(r['root_cause'] for r in issues).items())),
                             findings_by_severity=dict(sorted(Counter(r['severity'] for r in issues).items()))),
                findings=issues)


def collect(root=ROOT, check_anchors=True):
    names = subprocess.check_output(['git', 'ls-files', '-z'], cwd=root).decode('utf-8').split('\0')[:-1]
    documents, inputs = {}, []
    for name in sorted(names):
        if name.endswith('.md'):
            data = read_regular(root, name)
            documents[name] = data.decode('utf-8', errors='strict')
            inputs.append(dict(path=name, **fingerprint(data)))
    index = json.loads(read_regular(root, 'INDEX.json'))
    metadata = []
    for key, entry in index['entry_points'].items():
        path = entry['path'].rstrip('/')
        present = path in names or any(n.startswith(path + '/') for n in names)
        metadata.append(dict(entry_point=key, path=path, present=present))
    rounds = [dict(round=number, tracked_files=sum(n.startswith(f'liber-primus/analysis/round{number}/')
                                                 for n in names)) for number in range(52, 62)]
    return dict(audit='MAINT-01', starting_revision=START,
                generated_by='research/maintenance/audit.py',
                code_sha256=fingerprint(Path(__file__).read_bytes())['sha256'],
                scope='All Git-indexed Markdown files; filesystem bytes, not remote links or research claims',
                limitations='Supported Markdown links/headings only, not a complete GFM renderer; findings require review',
                inputs=inputs, navigation_metadata=metadata, forecast_round_files=rounds,
                **check_documents(documents, names, check_anchors))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--write', type=Path, metavar='NEW_FILE', help='create a new downstream report, never overwrite')
    parser.add_argument('--check', action='store_true', help='fail on maintained-document findings; historical findings remain visible')
    parser.add_argument('--no-anchors', action='store_true', help='only check paths, not the supported heading subset')
    args = parser.parse_args()
    try:
        result = collect(args.root, not args.no_anchors)
        if args.write:
            target = args.write.resolve()
            if any(target.is_relative_to((root / name).resolve()) for root in (args.root, ROOT)
                   for name in ('archive', 'corpus', 'puzzles', 'sources', 'liber-primus')):
                raise ValueError('choose a location outside original evidence/research trees')
            with args.write.open('xb') as stream:
                stream.write((json.dumps(result, ensure_ascii=True, indent=2) + '\n').encode('ascii'))
        print(json.dumps(result['counts'], sort_keys=True))
        if args.check and (result['counts']['maintained_findings'] or
                           any(not entry['present'] for entry in result['navigation_metadata'])):
            parser.exit(1, 'Maintained references need review; no scientific claims were evaluated.\n')
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as error:
        parser.exit(1, f'maintenance: {error}\n')


if __name__ == '__main__':
    main()
