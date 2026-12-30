"""Offline controls and independent checks against the preserved source rows."""

from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import stat
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from research.wayback import acquire, audit, records


HOST = acquire.HOST
URL = 'https://' + HOST + '/'
TS = '20140107193916'
ROW = records.Row('to,onion,cu343l33nqaekrnw)/', TS, URL, 'text/html', '200', 'A' * 32, '718')


class Controls(unittest.TestCase):
    def test_only_registered_archive_queries(self):
        hosts = acquire.panel((acquire.HERE / 'PREREG.md').read_bytes())
        self.assertEqual(207, len(set(hosts)))
        for key, url in acquire.queries(hosts).items():
            parts = urlsplit(url)
            self.assertEqual(('https', 'web.archive.org'), (parts.scheme, parts.netloc))
            if key not in acquire.REPLAYS:
                params = parse_qs(parts.query)
                self.assertEqual([key], params['url'])
                self.assertEqual(['host'], params['matchType'])
                self.assertNotIn('collapse', params)
                self.assertNotIn('*', url)
        with self.assertRaises(ValueError):
            acquire.retrieve(URL)

    def test_exact_time_and_body_required(self):
        body = b'test\r\n'
        headers = {'memento-datetime': ['Tue, 07 Jan 2014 19:39:16 GMT'],
                   'link': [f'<{URL}>; rel="original"']}
        with patch.dict(audit.EXPECTED, {TS: (len(body), sha256(body).hexdigest())}):
            for accepted, code, data, changes in [
                (True, 200, body, {}), (False, 200, b'best\r\n', {}), (False, 200, b'test\n', {}),
                (False, 302, body, {}), (False, 503, body, {}), (False, 200, body, {'link': []}),
                (False, 200, body, {'link': [f'<{URL}>; rel="original"-other']}),
                (False, 200, body, {'content-encoding': ['gzip']}),
                (False, 200, body, {'memento-datetime': []}),
                (False, 200, body, {'memento-datetime': ['Tue, 07 Jan 2014 19:39:15 GMT']}),
            ]:
                receipt = dict(status=code, headers=headers | changes)
                with self.subTest(receipt=receipt, data=data):
                    self.assertEqual(accepted, audit.replay(TS, receipt, data, [], [])['exact_recovery'])

    def test_same_key_is_not_same_row(self):
        different = ROW._replace(length='717')
        self.assertEqual(['length'], records.differing([ROW, different]))
        other = ROW._replace(digest='B' * 32, statuscode='500')
        self.assertEqual(['statuscode', 'digest'], records.differing([ROW, other]))
        result = audit.compare([ROW, other], [ROW, ROW, different, other])
        self.assertEqual((2, 2, 0), (result['exact_rows'], result['new_row_excess'], result['new_keys']))
        self.assertTrue(result['adjacent_digest_collapse_equals_saved'])
        self.assertFalse(audit.compare([ROW, other], [ROW, other, ROW])['adjacent_digest_collapse_equals_saved'])

    def test_current_limit_does_not_imply_an_identical_historical_prefix(self):
        changed = ROW._replace(digest='B' * 32)
        later = ROW._replace(timestamp='20140107200000')
        result = audit.cutoff([ROW], [changed, later])
        self.assertTrue(result['extra_row_returned'])
        self.assertFalse(result['same_saved_prefix'])
        self.assertEqual((1, 0), (result['first_different_pair'], result['exact_row_overlap']))
        self.assertEqual(2, result['first_beyond_saved_order']['row'])
        self.assertTrue(audit.cutoff([ROW], [ROW, later])['same_saved_prefix'])
        self.assertIsNone(audit.cutoff([ROW], [])['last_row'])

    def test_strict_identity(self):
        for variant in (URL.replace('https:', 'http:'), URL[:-1], URL.upper(),
                        URL[:-1] + ':443/', URL + '?a', URL.replace('://', '://www.')):
            diff = audit.compare([ROW], [ROW._replace(original=variant)])
            self.assertEqual((0, 1, 1), (diff['exact_rows'], diff['new_keys'], diff['saved_only_keys']))
        self.assertEqual(1, audit.compare([ROW], [ROW._replace(timestamp='20140107193915')])['new_keys'])

    def test_empty_failed_capped_or_foreign_is_not_a_capture(self):
        receipt = {'line': 1, 'sha256': 'a', 'status': 200}
        def state(body, code=200):
            return audit.listing(HOST, [dict(receipt, status=code)], {'a': body})[0]['state']
        self.assertEqual('not_requested', audit.listing(HOST, [], {})[0]['state'])
        self.assertEqual('empty', state(b'[]\n'))
        for code in (None, 302, 429, 503):
            self.assertEqual('failed', state(b'[]', code))
        for data in (b'', b'[]\nnext-key', b'<html>', b'{}', b'[["timestamp"]]',
                     json.dumps([ROW._fields, ROW._replace(timestamp='20140230000000')]),
                     json.dumps([ROW._fields, ROW, [], ['opaque-resume-key']])):
            self.assertEqual('invalid_or_paginated', state(data))
        foreign = ROW._replace(original='https://other.invalid/')
        self.assertEqual('unexpected_host', state(json.dumps([ROW._fields, foreign])))
        with patch.object(acquire, 'LIMIT', 1):
            self.assertEqual('possibly_capped', state(json.dumps([ROW._fields, ROW])))
        replies = [receipt, dict(receipt, line=2, sha256='b')]
        self.assertEqual('conflicting_responses', audit.listing(HOST, replies, {})[0]['state'])

    def test_retries_preserve_failures_and_skip_successful_replays(self):
        urls = acquire.queries([HOST])
        objects = [b'503 page', b'unchanged', b'[]\n']
        responses = [(dict(status=code, bytes=len(body), sha256=sha256(body).hexdigest(), headers={}), body)
                     for code, body in zip([503, 200, 200], objects)]
        with tempfile.TemporaryDirectory() as tmp, patch.object(acquire, 'retrieve', side_effect=responses) as get, \
                patch.object(acquire.time, 'sleep'), patch('builtins.print'):
            a, b = Path(tmp) / 'first', Path(tmp) / 'second'
            acquire.collect(a, urls, only=[HOST, TS])
            prior = (a / 'requests.jsonl').read_bytes()
            acquire.collect(b, urls, previous=[a], only=[HOST, TS])
            raw, entries, bodies = records.batch(b, urls)
            self.assertTrue(raw.startswith(prior))
            self.assertEqual(prior, (a / 'requests.jsonl').read_bytes())
            self.assertEqual([503, 200, 200], [x['status'] for x in entries])
            self.assertEqual([urls[HOST], urls[TS], urls[HOST]], [x.args[0] for x in get.call_args_list])
            self.assertCountEqual(objects, bodies.values())
            with self.assertRaises(FileExistsError):
                acquire.collect(b, urls)

    def test_bounded_backoff_includes_prior_attempts_and_retry_after(self):
        urls = acquire.queries([HOST])
        error = dict(status=503, bytes=0, sha256=sha256(b'').hexdigest(), headers={})
        throttled = dict(error, status=429, headers={'retry-after': ['100']})
        with tempfile.TemporaryDirectory() as tmp, patch.object(acquire, 'retrieve', side_effect=[
                (error, b''), (throttled, b''), (error, b'')]) as get, \
                patch.object(acquire.time, 'sleep') as sleep, patch('builtins.print'):
            first, rest = Path(tmp) / 'one', Path(tmp) / 'rest'
            acquire.collect(first, urls, only=[HOST, HOST])
            acquire.collect(rest, urls, previous=[first], only=[HOST], max_attempts=3)
            self.assertEqual(3, get.call_count)
            self.assertEqual([503, 429, 503], [r['status'] for r in records.batch(rest, urls)[1]])
            self.assertGreaterEqual(sleep.call_args_list[0].args[0], 13)
            self.assertGreaterEqual(sleep.call_args_list[1].args[0], 98)
            with self.assertRaisesRegex(ValueError, 'overlapping'):
                acquire.collect(Path(tmp) / 'overlap', urls, previous=[first, rest])

    def test_new_requests_before_retries_and_maximum_backoff(self):
        urls = acquire.queries([HOST])
        error = dict(status=504, bytes=0, sha256=sha256(b'').hexdigest(), headers={})
        success = dict(status=200, bytes=3, sha256=sha256(b'[]\n').hexdigest(), headers={})
        replies = [(error, b''), (success, b'[]\n'), (error, b''), (success, b'[]\n')]
        with tempfile.TemporaryDirectory() as tmp, patch.object(acquire, 'retrieve', side_effect=replies), \
                patch.object(acquire.time, 'sleep') as pause, patch('builtins.print'):
            dest = Path(tmp) / 'bounded'
            acquire.collect(dest, urls, only=[HOST, TS], max_attempts=6)
            _, log, _ = records.batch(dest, urls)
            self.assertEqual([HOST, TS, HOST, HOST], [x['key'] for x in log])
            self.assertGreaterEqual(pause.call_args.args[0], 28)
        record = dict(retrieved_utc='2026-12-30T01:30:00Z',
                      headers={'retry-after': ['Wed, 30 Dec 2026 01:32:00 GMT']})
        self.assertEqual(120, acquire.retry_after(record) - acquire.retry_after(dict(record, headers={})))

    def test_stops_on_denial_and_keeps_receipt(self):
        urls = acquire.queries([HOST])
        error = dict(status=403, bytes=0, sha256=sha256(b'').hexdigest(), headers={})
        with tempfile.TemporaryDirectory() as tmp, patch.object(acquire, 'retrieve', return_value=(error, b'')) as get, \
                patch('builtins.print'):
            directory = Path(tmp) / 'denial'
            with self.assertRaisesRegex(SystemExit, 'access limited'):
                acquire.collect(directory, urls, max_attempts=6)
            self.assertEqual(1, get.call_count)
            self.assertEqual(403, records.batch(directory, urls)[1][0]['status'])

    def test_corruption_and_source_substitution(self):
        urls = acquire.queries([HOST])
        stamp = '2026-12-30T00:00:00Z'
        digest = sha256(b'[]').hexdigest()
        entry = dict(key=HOST, url=urls[HOST], bytes=2, sha256=digest, status=200,
                     started_utc=stamp, retrieved_utc=stamp)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'objects').mkdir()
            obj = root / 'objects' / (digest + '.bin')
            log = root / 'requests.jsonl'
            obj.write_bytes(b'[]')
            for bad in ({'url': URL}, {'bytes': 0}, {'sha256': '../other'}, {'key': 'unregistered'}):
                log.write_text(json.dumps(entry | bad) + '\n')
                with self.assertRaises(ValueError):
                    records.batch(root, urls)
            log.write_text(json.dumps(entry) + '\n')
            with self.assertRaisesRegex(ValueError, 'SHA-256'):
                records.batch(root, urls, '0' * 64)
            extra = root / 'objects' / 'stray.bin'
            extra.write_bytes(b'[]')
            with self.assertRaisesRegex(ValueError, 'unexpected snapshot object'):
                records.batch(root, urls, sha256(log.read_bytes()).hexdigest())
            extra.unlink()
            obj.write_bytes(b'{}')
            with self.assertRaisesRegex(ValueError, 'SHA-256'):
                records.batch(root, urls)
            obj.unlink()
            with self.assertRaises(FileNotFoundError):
                records.batch(root, urls)

    def test_root_isolation_and_links(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(FileNotFoundError):
                audit.report(Path(tmp))
            for path in ('../x', '/x', 'C:/x', 'a\\b'):
                with self.assertRaisesRegex(ValueError, 'unsafe path'):
                    records.read(tmp, path)
            with patch.object(Path, 'lstat') as info:
                info.return_value.st_mode = stat.S_IFDIR
                info.return_value.st_file_attributes = stat.FILE_ATTRIBUTE_REPARSE_POINT
                with self.assertRaisesRegex(ValueError, 'reparse'):
                    records.read(tmp, 'data')
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            records.load('{"key": 1, "key": 2}')

    def test_new_output_only_and_no_writes_into_evidence(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(audit, 'report', return_value=b'new'), \
                patch('sys.stderr'), patch('builtins.print'):
            existing = Path(tmp) / 'report.json'
            existing.write_bytes(b'original')
            for destination in (existing, acquire.HERE / 'raw' / 'synthetic.json'):
                with patch.object(sys, 'argv', ['audit', '--write', str(destination)]), self.assertRaises(SystemExit):
                    audit.main()
            self.assertEqual(b'original', existing.read_bytes())
            other = Path(tmp) / 'other.md'
            other.write_bytes(b'keep')
            with patch.object(sys, 'argv', ['audit', '--write', str(other.with_suffix('.json'))]), \
                    self.assertRaises(SystemExit):
                audit.main()
            self.assertEqual(b'keep', other.read_bytes())
            self.assertFalse(other.with_suffix('.json').exists())
            with self.assertRaises(ValueError):
                acquire.collect(acquire.ROOT / 'corpus' / 'synthetic', {})


class PreservedEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = acquire.HERE / 'raw'
        cls.expected = (acquire.HERE / 'report.json').read_bytes()
        cls.data = json.loads(cls.expected)
        cls.log = list(map(json.loads, (cls.raw / 'requests.jsonl').read_bytes().splitlines()))

    def test_offline_regeneration(self):
        with patch.object(acquire, 'retrieve', side_effect=AssertionError('unexpected network call')):
            pair = audit.reports(acquire.ROOT)
            self.assertEqual(self.expected, pair['.json'])
            self.assertEqual((acquire.HERE / 'report.md').read_bytes(), pair['.md'])
            self.assertIn(sha256(self.expected).hexdigest().encode(), pair['.md'])
            self.assertNotIn(b'\r', pair['.md'])

    def test_completed_requests_are_never_restarted(self):
        done = set()
        for r in self.log:
            self.assertNotIn(r['key'], done)
            if r['status'] in (200, 302):
                done.add(r['key'])
        urls = acquire.queries(acquire.panel((acquire.HERE / 'PREREG.md').read_bytes()))
        self.assertEqual(urls.keys(), {r['key'] for r in self.log})
        failed = [n for n, r in enumerate(self.log, 1) if r['status'] not in (200, 302)]
        self.assertEqual(failed, [r['line'] for r in self.data['source']['failures']])
        self.assertEqual(self.data['inventory']['completed'] + 3, len(done))
        handoff = self.data['source']['handoff']
        self.assertEqual((241, 207, 131, 76), tuple(handoff['pass2'][key] for key in
                         ('receipts', 'cdx_attempted', 'cdx_http_200', 'cdx_outstanding')))
        self.assertEqual(76, len({r['key'] for r in self.log[245:]}))
        self.assertLessEqual(max(Counter(r['key'] for r in self.log).values()), acquire.MAX_ATTEMPTS)

    def test_registration_and_issue_fingerprints(self):
        issue, reply = json.loads((acquire.HERE / 'issue93.json').read_bytes())
        claims = {x['line']: x['text'] for x in issue['excerpts']}
        for n, ts in [(14, '20140107140333'), (15, TS)]:
            count, value = audit.EXPECTED[ts]
            self.assertIn(f"{acquire.queries([])[ts]} : {count} bytes, sha256 `{value}`", claims[n])
        self.assertIn('402 captures across 13 onions, but only 17 distinct digests', claims[25])
        self.assertEqual(reply['html_url'], self.data['source']['issue']['maintainer_reply'])
        self.assertEqual(1, issue['comments'])
        with self.assertRaisesRegex(ValueError, 'registration changed'):
            acquire.panel((acquire.HERE / 'PREREG.md').read_bytes() + b'\n')

    def test_replays_and_redirect_have_separate_witnesses(self):
        seen = self.data['replays']
        for ts, (size, digest) in audit.EXPECTED.items():
            entry, = [r for r in seen[ts] if r['request']['status'] == 200]
            self.assertTrue(entry['exact_recovery'])
            self.assertTrue(entry['lane_d_token_match'] and entry['current_token_match'])
            self.assertEqual((size, digest), (entry['observed_bytes'], entry['observed_sha256']))
            catalog, = entry['catalog_matches']
            self.assertEqual('true', catalog['file']['private'])
            self.assertEqual([catalog['item'] + '/' + catalog['file']['name']],
                             entry['request']['headers']['x-archive-src'])
            self.assertEqual(2, entry['origin_date_minus_requested_seconds'])
        self.assertEqual({'byte_count_difference': 62, 'earlier_is_exact_prefix': True}, seen['comparison'])
        redirect, = [r for r in seen['20140107125633'] if r['request']['status'] == 302]
        self.assertTrue(redirect['redirect_to_140333'])
        self.assertEqual(0, redirect['observed_bytes'])
        early, = [r for r in seen['20140107140333'] if r.get('exact_recovery')]
        match, = early['historical_redirect_receipts']
        self.assertEqual((156, True, True, 5), (match['line'], match['sha256'], match['bytes'],
                                                len(match['matching_headers'])))
        for ts, line in [('20140107140333', 27), (TS, 25)]:
            row, = [r for r in self.data['captures'] if r['timestamp'] == ts and r['original'] == URL]
            self.assertNotIn('fetches', row)
            self.assertEqual([line], [x['line'] for x in row['failures']])
            self.assertEqual('URLError', row['failures'][0]['http_status'])

    def test_reconstruct_every_primary_and_lane_d_row_in_order(self):
        indexes = defaultdict(list)
        for capture in self.data['captures']:
            for source in ('current', 'lane_d', 'round43'):
                for row in capture.get(source, []):
                    indexes[capture['host'], source].append((row['row'], [
                        row['urlkey'], capture['timestamp'], capture['original'], row['mimetype'],
                        row['statuscode'], row['digest'], row['length']]))
        lines = []
        for host, info in self.data['queries'].items():
            sources = {}
            if info['state'] in ('rows', 'empty'):
                receipt = self.log[info['response_line'] - 1]
                self.assertEqual((host, 200), (receipt['key'], receipt['status']))
                sources['current'] = self.raw / 'objects' / (receipt['sha256'] + '.bin')
            if 'lane_d' in info:
                sources['lane_d'] = acquire.ROOT / records.D / 'cdx' / (info['lane_d']['target'] + '.json')
            if 'round43' in info:
                sources['round43'] = acquire.ROOT / info['round43']['path']
            for source, path in sources.items():
                rows = json.loads(path.read_bytes())[1:]
                self.assertEqual(list(enumerate(rows, 1)), sorted(indexes.pop((host, source), [])))
            for n in info['attempt_lines']:
                self.assertEqual(host, self.log[n - 1]['key'])
                lines.append(n)
        self.assertFalse(indexes)
        self.assertCountEqual(lines, [n for n, r in enumerate(self.log, 1) if r['key'] not in acquire.REPLAYS])

    def test_counts_from_raw_bytes_without_join_code(self):
        rows = []
        succeeded = set()
        labels = set()
        for r in self.log:
            if r['key'] in acquire.REPLAYS or r['status'] != 200:
                continue
            self.assertNotIn(r['key'], succeeded)
            succeeded.add(r['key'])
            data = json.loads((self.raw / 'objects' / (r['sha256'] + '.bin')).read_bytes())[1:]
            if data:
                labels.add(r['key'].split('.')[0])
            rows.extend(map(tuple, data))
        metrics = self.data['inventory']
        self.assertEqual(207, len(self.data['queries']))
        self.assertEqual(len(succeeded), metrics['completed'])
        self.assertEqual(len(labels), metrics['contributing_labels'])
        self.assertEqual(len(rows), metrics['observed_rows'])
        self.assertEqual(Counter(r[5] for r in rows if r[5] != '-'), metrics['digest_counts'])
        self.assertEqual(len({r[1:3] for r in rows}), metrics['distinct_keys'])
        self.assertEqual(len(rows) - len(set(rows)), metrics['exact_duplicate_excess'])
        self.assertFalse(self.data['source']['issue']['same_panel_established'])
        self.assertFalse(self.data['source']['issue']['identifier_list_supplied'])
        self.assertEqual((801, 742, 12, 92), (len(rows), metrics['distinct_keys'], len(labels), metrics['distinct_digests']))
        self.assertEqual({'rows': 21, 'empty': 186}, metrics['states'])
        self.assertFalse(metrics['reported_totals_match'])
        self.assertEqual({'length': 27}, metrics['conflicting_current_fields'])
        self.assertEqual(23, len(self.data['source']['panel_sources']))
        for axis, size in [('source:', 2), ('suffix:', 9), ('label:', 23)]:
            groups = [v for k, v in metrics['breakdown'].items() if k.startswith(axis)]
            self.assertEqual(size, len(groups))
            self.assertEqual(207, sum(v['queries'] for v in groups))
            self.assertEqual(len(rows), sum(v['rows'] for v in groups))
            self.assertEqual(len(succeeded), sum(v['completed'] for v in groups))
        self.assertEqual(67, self.data['queries']['jhiwjjlqpyawmpjx.onion.to']['digests'])
        self.assertEqual({'rows': 318, 'tokens': 63, 'exclusive_tokens': 60},
                         self.data['queries']['jhiwjjlqpyawmpjx.onion.to']['status_breakdown']['302'])

    def test_source_diagnostic_is_not_the_primary_sample(self):
        groups = defaultdict(list)
        for r in self.log:
            if r['status'] == 200 and r['key'] not in acquire.REPLAYS:
                blob = (self.raw / 'objects' / (r['sha256'] + '.bin')).read_bytes()
                groups[r['key'].split('.')[0]].extend(json.loads(blob)[1:])
        self.assertEqual(23, len(groups))
        additions = {'jhiwjjlqpyawmpjx', 'e75g73jqcudlwcrn'}
        core = groups.keys() - additions
        self.assertEqual(21, len(core))
        tokens = []
        for labels, name, expected in [(core, 'summaries_and_second_chance', (402, 352, 11, 17)),
                                       (additions, 'part5', (399, 390, 1, 80))]:
            rows = [r for k in labels for r in groups[k]]
            tokens.append({r[5] for r in rows} - {'-'})
            self.assertEqual(expected, (len(rows), len({tuple(r[1:3]) for r in rows}),
                                        sum(bool(groups[k]) for k in labels), len(tokens[-1])))
            observed = self.data['inventory']['breakdown']['source:' + name]
            self.assertEqual(expected, tuple(observed[k] for k in ('rows', 'keys', 'labels', 'digests')))
        self.assertEqual(5, len(tokens[0] & tokens[1]))
        self.assertEqual(92, len(tokens[0] | tokens[1]))
        self.assertEqual(399, len(groups['jhiwjjlqpyawmpjx']))

    def test_focal_collapses_and_historical_duplicates(self):
        focus = self.data['queries'][HOST]
        self.assertEqual((64, 60, 8), (focus['rows'], focus['keys'], focus['digests']))
        self.assertTrue(focus['round43']['urlkey_collapse_equals_saved'])
        self.assertTrue(focus['comparison']['adjacent_digest_collapse_equals_saved'])
        self.assertEqual(29, focus['comparison']['new_keys'])
        other = self.data['queries']['auqgnxjtvdbll3pv.onion.to']['comparison']
        self.assertEqual([46, 47], other['collapsed_excess_current_row_numbers'])
        self.assertEqual(0, other['saved_excess_after_collapse'])
        self.assertEqual([focus['response_line']], self.data['supplemental']['time_maps'][HOST]
                         ['identical_primary_lines'])
        history = self.data['lane_d']
        self.assertEqual((348, 25064, 1140, 5), (history['saved_files'], history['rows'],
                                                history['identical_row_excess'], len(history['conflicting_keys'])))
        self.assertEqual(0, history['fetches']['baseline_capture_paths'])
        self.assertEqual([[69, 201], [147, 149], [150, 152]],
                         [[x['line'] for x in r['requests']] for r in history['fetches']['shared_paths']])

    def test_conflict_witnesses_and_cutoffs(self):
        history = self.data['lane_d']
        self.assertEqual([2, 4, 2, 2, 2], [x['variants'] for x in history['conflicting_keys']])
        other = history['lane_a_overlap']
        self.assertEqual((15, 1261, 493, 493), (other['files'], other['rows'], other['shared_keys'],
                                                other['all_claims_match_at_keys']))
        self.assertEqual(6, len(history['missing_details']))
        self.assertEqual(list(range(349, 355)), sorted(v['target']['line'] for v in history['missing_details'].values()))
        for row in history['missing_details'].values():
            self.assertFalse(row['log'] or row['in_summary'] or row['in_catalog'])
        folder = acquire.ROOT / records.D
        timeline = json.loads((folder / 'TIMELINE.json').read_bytes())
        for item in history['conflicting_keys']:
            ts, url = item['key']
            index = timeline[url]['captures']
            self.assertFalse(item['job_indices'] or item['failure_lines'] or item['manifest_lines'] or item['bytediff_lines'])
            self.assertEqual([], item['lane_a'])
            self.assertEqual([i for i, x in enumerate(index) if x['ts'] == ts], item['timeline_indices'])
            for witness in item['witnesses']:
                path = folder / 'cdx' / (witness['target'] + '.json')
                raw = json.loads(path.read_bytes())
                self.assertEqual([witness[k] for k in raw[0]], raw[witness['row']])
        for name, cap in history['capped'].items():
            raw = json.loads((folder / 'cdx' / (name + '.json')).read_bytes())
            self.assertEqual(3001, len(raw))
            self.assertEqual([cap['last_row'][k] for k in raw[0]], raw[3000])
            self.assertIsNone(cap['omitted_count'])
        self.assertEqual(1042, history['capped']['uncovering-cicada.wikia.com']['round43']['distinct_urlkeys_beyond_last'])

    def test_supplemental_scope_and_independent_response_rows(self):
        folder = acquire.HERE / 'supplemental'
        history = self.data['lane_d']
        log = list(map(json.loads, (folder / 'requests.jsonl').read_bytes().splitlines()))
        controls = {'tie:' + t['key'][0]: t for t in history['conflicting_keys']}
        controls.update({'boundary:' + k: v for k, v in history['capped'].items()})
        controls.update({'prefix:' + k: v for k, v in history['capped'].items()})
        controls.update({'tail:' + k: v for k, v in history['capped'].items()})
        self.assertEqual(set(controls) | set(self.data['supplemental']['time_maps']), {r['key'] for r in log})
        self.assertEqual(19, len({r['key'] for r in log if r['status'] == 200}))
        self.assertEqual(19, sum(r['status'] == 200 for r in log))
        for key, claim in controls.items():
            field = {'prefix': 'expanded', 'tail': 'tail'}.get(key.split(':')[0], 'supplemental')
            info = claim[field]
            for n in info['attempt_lines']:
                receipt = log[n - 1]
                self.assertEqual(receipt['key'], key)
                args = parse_qs(urlsplit(receipt['url']).query)
                if key.startswith('tie:'):
                    ts, original = claim['key']
                    self.assertEqual(([ts], [ts], [original]), (args['from'], args['to'], args['url']))
                    self.assertTrue(info['same_variant_set'])
                elif key.startswith('prefix:'):
                    self.assertEqual((['3001'], ['digest']), (args['limit'], args['collapse']))
                    self.assertNotIn('offset', args)
                elif key.startswith('tail:'):
                    stamp = claim['log'][-1]['utc'].translate(str.maketrans('', '', '-:TZ'))
                    self.assertEqual((['-1'], [stamp]), (args['limit'], args['to']))
                else:
                    self.assertEqual((['2999'], ['2'], ['digest']), (args['offset'], args['limit'], args['collapse']))
                    self.assertTrue(info['equals_saved_first_two'])
                if receipt['status'] == 200:
                    raw = json.loads((folder / 'objects' / (receipt['sha256'] + '.bin')).read_bytes())
                    if key.startswith('prefix:'):
                        name = key.split(':', 1)[1] + '.json'
                        old = json.loads((acquire.ROOT / records.D / 'cdx' / name).read_bytes())
                        self.assertEqual(len(raw) - 1, info['rows'])
                        self.assertEqual(raw[:3001] == old, info['same_saved_prefix'])
                        self.assertEqual(len(raw) == 3002, info['extra_row_returned'])
                        self.assertFalse(info['same_saved_prefix'])
                        self.assertTrue(info['extra_row_returned'])
                    else:
                        self.assertEqual([dict(zip(raw[0], row)) for row in raw[1:]], info['data'])
                        if key.startswith('tail:'):
                            self.assertLessEqual(raw[1][1], args['to'][0])
                            self.assertGreater(raw[1][:2], [claim['last_row'][x] for x in ('urlkey', 'timestamp')])
                        elif key.startswith('tie:'):
                            expected = {tuple(r[k] for k in raw[0]) for r in claim['witnesses']}
                            self.assertEqual(expected, {tuple(row) for row in raw[1:] if row[1:3] == claim['key']})
            if info['state'] == 'failed':
                self.assertNotIn('data', info)

    def test_lane_d_job_partition_and_service_errors(self):
        directory = acquire.ROOT / records.D
        jobs = {(r['ts'], r['url']) for r in json.loads((directory / 'fetchjobs.json').read_bytes())}
        lines = list(map(json.loads, (directory / 'manifest.jsonl').read_bytes().splitlines()))
        failed = {(x['capture_timestamp'], x['original_url']) for x in map(json.loads,
                  (directory / 'logs/fetch_fail.jsonl').read_bytes().splitlines())}
        receipts = {(x['capture_timestamp'], x['original_url']) for x in lines if 'cdx_digest' in x}
        self.assertEqual((2734, 2496, 238), (len(jobs), len(failed), len(receipts)))
        self.assertEqual(jobs, failed | receipts)
        self.assertFalse(failed & receipts)
        history = self.data['lane_d']
        self.assertEqual([], history['log_count_disagreements'])
        self.assertEqual(4, len(history['at_3000_rows']))
        http = history['fetches']['wayback_http_status']
        self.assertEqual((240, 173), (sum(http.values()), http['200']))
        digest = lines[32]['sha256']
        body = (self.raw / 'objects' / (digest + '.bin')).read_bytes()
        self.assertIn(b'<title>Internet Archive: Temporarily Offline</title>', body)
        self.assertEqual([33, 65, 72], [m['line'] for m in history['fetches']['matching_m09_objects'][digest]])
        fetches = history['fetches']
        self.assertEqual([69, 147, 150], [x['line'] for x in fetches['catalog_disagreements']])
        self.assertEqual([156], fetches['origin_date_minus_requested_seconds']['4022'])
        self.assertEqual(240, sum(map(len, fetches['origin_date_minus_requested_seconds'].values())))
        self.assertEqual(237, fetches['archival_bundle']['matching_catalog_claims'])
        claims = fetches['archival_bundle']['matching_m09_lines']
        self.assertEqual([1551], claims[audit.EXPECTED['20140107140333'][1]])
        self.assertNotIn(audit.EXPECTED[TS][1], claims)


if __name__ == '__main__':
    unittest.main()
