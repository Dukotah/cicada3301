"""Reconcile M09 offline. By default verify the committed evidence without writing."""

import argparse
import base64
from collections import Counter, defaultdict
from datetime import datetime, timezone
from email.utils import format_datetime, parsedate_to_datetime
from hashlib import sha1, sha256
import json
from pathlib import Path
from urllib.parse import urlsplit

from . import acquire, summary
from .records import (D, F5, M09, Inputs, Row, batch, cdx, container_catalog, differing,
                      historical_fetches, historical_index, load, panel_sources, read, round43)


SNAPSHOT_SHA = '00200a824ee2c9963cb8d93b3cedd5dc784ad9ca7260fc5166bc44ab6aefc21f'
SUPPLEMENTAL_SHA = 'bc7db258d2636653beb26beb1eafb0b5188f2f708ebb2d332083cfa3398b3975'
ISSUE_SHA = '036355b70444377379bc9733175f4abf50a935a82bf3e7011ef2b15a2d18ef1d'
HANDOFF_SHA = '4857b172450ebf31bb04b75a563c7f4248150e112f69342d3a713328c41b0b9f'
REGISTRATION_COMMIT = 'd172f042909a4dc23c37a7479d16962485b93ee4'
EXPECTED = {
    '20140107140333': (368, 'b9722427c162f3b2cc15ea5f9785ead5a5ba0ffb702010bcce85591e83fcf1dc'),
    '20140107193916': (430, '75c2c847998a3ccab1e17c9d9b6f5606b484f6250e2dd48df3ac3145b76ad400'),
}
REPORTED_TOTALS = (402, 13, 17)


def handoff(inputs, primary, supplemental):
    checkpoint = load(inputs.get(M09 + 'handoff.json', HANDOFF_SHA))
    for role, source in (('primary', primary), ('supplemental', supplemental)):
        folder = 'raw' if role == 'primary' else role
        path = M09 + folder + '/requests.jsonl'
        lines = inputs.get(path, source['requests_sha256']).splitlines(keepends=True)
        for item in checkpoint[role + '_log_slices']:
            segment = lines[item['first'] - 1:item['last']]
            if sha256(b''.join(segment)).hexdigest() != item['sha256']:
                raise ValueError(f"lost or changed acquisition batch: {item['name']}")
            if item['name'] == 'pass2':
                requests = list(map(load, segment))
                cdx_hosts = {r['key'] for r in requests if r['key'] not in acquire.REPLAYS}
                valid = {r['key'] for r in requests if r['status'] == 200 and r['key'] in cdx_hosts}
                checkpoint['pass2'] = dict(receipts=len(requests), cdx_attempted=len(cdx_hosts),
                                           cdx_http_200=len(valid), cdx_outstanding=len(cdx_hosts - valid))
    return checkpoint


def snapshot(directory, urls, pin):
    """Bind each response to its recorded request and raw content-addressed bytes."""
    log, entries, bodies = batch(directory, urls, pin)
    attempts, failures = defaultdict(list), []
    for n, r in enumerate(entries, 1):
        attempts[r['key']].append(dict(line=n, **r))
        if r['status'] != (302 if r['key'] == '20140107125633' else 200):
            failures.append(dict(line=n, **{k: r[k] for k in ('key', 'status', 'error', 'code', 'sha256') if k in r}))
    statuses = Counter(str(r['status']) if r['status'] is not None else 'transport_failure'
                       for group in attempts.values() for r in group)
    errors = Counter(f"curl {r['code']}" if r['error'] == 'curl' else r['error']
                     for r in entries if r['status'] is None)
    return attempts, bodies, dict(requests_sha256=sha256(log).hexdigest(), requests_bytes=len(log),
                                  objects=len(bodies), attempts=statuses.total(), http_statuses=statuses,
                                  transport_errors=errors,
                                  started_utc=min(r['started_utc'] for r in entries),
                                  retrieved_utc=max(r['retrieved_utc'] for r in entries),
                                  distinct_requests=len(attempts), retries=len(entries) - len(attempts),
                                  attempts_per_key=Counter(len(v) for v in attempts.values()),
                                  failures=failures, curl_request_headers=acquire.REQUEST_HEADERS)


def response_rows(attempts, bodies):
    info = dict(attempt_lines=[r['line'] for r in attempts], state='failed' if attempts else 'not_requested')
    successes = [r for r in attempts if r['status'] == 200]
    if not successes:
        return info, []
    if len({r['sha256'] for r in successes}) > 1:
        return dict(info, state='conflicting_responses'), []
    receipt = successes[0]
    info['response_line'] = receipt['line']
    try:
        rows = cdx(bodies[receipt['sha256']])
    except ValueError:
        return dict(info, state='invalid_or_paginated'), []
    if len(rows) >= acquire.LIMIT:
        return dict(info, state='possibly_capped'), []
    return dict(info, state='rows' if rows else 'empty', rows=len(rows)), rows


def listing(host, attempts, bodies):
    """Keep failures out of the denominator of valid listings, including empty ones."""
    info, rows = response_rows(attempts, bodies)
    if info['state'] not in ('rows', 'empty'):
        return info, []
    # Wayback host indexing may include www. Preserve raw URLs for every join.
    aliases = sorted({urlsplit(r.original).hostname for r in rows} - {host})
    if set(aliases) - {'www.' + host}:
        info['rejected_rows'] = info.pop('rows')
        return dict(info, state='unexpected_host', aliases=aliases), []
    return dict(info, aliases=aliases,
                keys=len({r.key for r in rows}), digests=len({r.digest for r in rows} - {'-'})), rows


def cutoff(saved, rows):
    """Compare a bounded later prefix, not a reconstruction of the older tail."""
    if len(rows) > len(saved) + 1:
        raise ValueError('unexpected expanded listing length')
    first_difference = next((n for n, (a, b) in enumerate(zip(saved, rows), 1) if a != b), None)
    beyond = [(n, r) for n, r in enumerate(rows, 1) if r[:2] > saved[-1][:2]]
    return dict(first_different_pair=first_difference, ordered_by_urlkey_time=rows == sorted(rows, key=lambda r: r[:2]),
                same_saved_prefix=rows[:len(saved)] == saved, extra_row_returned=len(rows) > len(saved),
                saved_last_row_positions=[n for n, r in enumerate(rows, 1) if r == saved[-1]],
                exact_row_overlap=(Counter(rows) & Counter(saved)).total(), beyond_saved_order=len(beyond),
                first_beyond_saved_order=dict(row=beyond[0][0], **beyond[0][1]._asdict()) if beyond else None,
                last_row=rows[-1]._asdict() if rows else None)


def supplemental(inputs, urls, primary, history):
    """Check current metadata for old anomalies without adding rows to the panel."""
    alternate = acquire.supplemental(urls, history)
    attempts, bodies, source = snapshot(inputs.root / M09 / 'supplemental', alternate, SUPPLEMENTAL_SHA)
    results = {}
    for host in sorted(alternate.keys() & urls.keys()):
        requests = attempts[host]
        info, rows = listing(host, requests, bodies)
        if rows:
            digest = next(r['sha256'] for r in requests if r['line'] == info['response_line'])
            info['identical_primary_lines'] = [r['line'] for r in primary[host] if r['status'] == 200
                                               and r['sha256'] == digest]
        results[host] = info
    for conflict in history['conflicting_keys']:
        stamp, original = conflict['key']
        info, rows = response_rows(attempts['tie:' + stamp], bodies)
        if 'rows' in info:
            saved = {Row(*(x[k] for k in Row._fields)) for x in conflict['witnesses']}
            exact = [r for r in rows if r.key == (stamp, original)]
            info.update(data=[r._asdict() for r in rows], exact_key_rows=len(exact),
                        matching_variants=len(saved & set(exact)), new_variants=len(set(exact) - saved),
                        same_variant_set=saved == set(exact))
        conflict['supplemental'] = info
    for tid, cap in history['capped'].items():
        saved = cdx(inputs.get(D + 'cdx/' + tid + '.json'))
        info, rows = response_rows(attempts['boundary:' + tid], bodies)
        if 'rows' in info:
            if len(rows) > 2:
                raise ValueError('unexpected boundary response length')
            last = Row(**cap['last_row'])
            info.update(data=[r._asdict() for r in rows],
                        equals_saved_first_two=rows == saved[:2],
                        saved_anchor_equal=bool(rows) and rows[0] == last,
                        returned_beyond_saved_order=any(r[:2] > last[:2] for r in rows))
        cap['supplemental'] = info
        expanded, rows = response_rows(attempts['prefix:' + tid], bodies)
        end = datetime.fromisoformat(cap['log'][-1]['utc']).strftime('%Y%m%d%H%M%S')
        if 'rows' in expanded:
            expanded.update(cutoff(saved, rows))
            expanded['after_old_log_time'] = sum(r.timestamp > end for r in rows)
        cap['expanded'] = expanded
        tail, rows = response_rows(attempts['tail:' + tid], bodies)
        if 'rows' in tail:
            tail.update(data=[r._asdict() for r in rows], to=end,
                        pre_cutoff_beyond_last=[n for n, r in enumerate(rows, 1)
                                                if r.timestamp <= end and r[:2] > saved[-1][:2]])
        cap['tail'] = tail
    return dict(source=source, time_maps=results)


def replay(ts, record, body, old_rows, new_rows):
    original = acquire.REPLAYS[ts]
    headers = record['headers']
    moment = datetime.strptime(ts, '%Y%m%d%H%M%S').replace(tzinfo=timezone.utc)
    memento = headers.get('memento-datetime') == [format_datetime(moment, usegmt=True)]
    linked = any(link.partition(',')[0].strip() == f'<{original}>; rel="original"' for link in headers.get('link', []))
    digest = sha256(body).hexdigest()
    # Interoperability with the two saved CDX indexes, not an authentication check.
    token = base64.b32encode(sha1(body, usedforsecurity=False).digest()).decode()
    result = dict(request=record, original=original, memento_exact=memento, original_link_exact=linked,
                  observed_bytes=len(body), observed_sha256=digest, observed_sha1_base32=token,
                  lane_d_token_match=any(r.digest == token for r in old_rows),
                  current_token_match=any(r.digest == token for r in new_rows))
    if ts in EXPECTED:
        size, expected = EXPECTED[ts]
        exact = (record['status'] == 200 and linked and memento and len(body) == size
                 and digest == expected and headers.get('content-encoding', ['identity']) == ['identity'])
        result.update(reported_bytes=size, reported_sha256=expected, exact_recovery=exact)
        for field in ('date', 'last-modified'):
            if value := headers.get('x-archive-orig-' + field):
                result[f'origin_{field}_minus_requested_seconds'] = int(
                    (parsedate_to_datetime(value[0]) - moment).total_seconds())
    else:
        target = acquire.queries([])['20140107140333']
        result['redirect_to_140333'] = (record['status'] == 302 and not body
                                        and headers.get('location') == [target])
    return result


def evidence_of_replay(inputs, attempts, bodies, saved, fresh, receipts):
    result = {}
    verified = {}
    for ts, original in acquire.REPLAYS.items():
        key = ts, original
        responses = []
        for record in attempts[ts]:
            if record['status'] is None:
                responses.append(dict(request=record))
                continue
            body = bodies[record['sha256']]
            entry = replay(ts, record, body, [r for _, r in saved.get(key, [])], [r for _, r in fresh.get(key, [])])
            responses.append(entry)
            if entry.get('exact_recovery'):
                verified[ts] = body
        result[ts] = responses
    container_catalog(inputs, result)
    # Historical fetch.py followed redirects but stored the requested key.
    # Compare independent headers as well as the body, retaining every candidate.
    redirect = '20140107125633'
    for entry in result['20140107140333']:
        if entry.get('exact_recovery'):
            headers = entry['request']['headers']
            matches = []
            for old in receipts.get((redirect, acquire.REPLAYS[redirect]), []):
                values = {'x-archive-src': old['archive_headers'].get('x-archive-src')}
                for field in ('date', 'last-modified', 'etag', 'content-length'):
                    values['x-archive-orig-' + field] = old['orig_headers'].get(field)
                matches.append(dict(line=old['line'], sha256=old['sha256'] == entry['observed_sha256'],
                                    bytes=old['bytes'] == entry['observed_bytes'],
                                    matching_headers=sorted(k for k, v in values.items() if v and headers.get(k) == [v])))
            entry['historical_redirect_receipts'] = matches
    if verified.keys() == EXPECTED.keys():
        early, late = (verified[t] for t in sorted(verified))
        result['comparison'] = dict(earlier_is_exact_prefix=late.startswith(early),
                                    byte_count_difference=len(late) - len(early))
    return result


def compare(old, new):
    """Compare multisets: a second occurrence is not necessarily a new key."""
    a, b = Counter(old), Counter(new)
    old_keys, new_keys = {r.key for r in old}, {r.key for r in new}
    projected = [(i + 1, r) for i, r in enumerate(new) if not i or new[i - 1].digest != r.digest]
    unmatched = a.copy()
    extra = []
    for i, r in projected:
        if unmatched[r]:
            unmatched[r] -= 1
        else:
            extra.append(i)
    return dict(exact_rows=(a & b).total(), new_row_excess=(b - a).total(),
                saved_row_excess=(a - b).total(), new_keys=len(new_keys - old_keys),
                saved_only_keys=len(old_keys - new_keys),
                collapsed_rows=len(projected), collapsed_excess_current_row_numbers=extra,
                saved_excess_after_collapse=unmatched.total(),
                adjacent_digest_collapse_equals_saved=old == [r for _, r in projected])


def status_breakdown(rows):
    result = {}
    for code in sorted({r.statuscode for r in rows}):
        selected = [r for r in rows if r.statuscode == code]
        tokens = {r.digest for r in selected} - {'-'}
        others = {r.digest for r in rows if r.statuscode != code}
        result[code] = dict(rows=len(selected), tokens=len(tokens), exclusive_tokens=len(tokens - others))
    return result


def row_claims(group):
    # Timestamp and original URL are already stored in the enclosing key.
    return [dict(row=n, urlkey=r.urlkey, mimetype=r.mimetype, statuscode=r.statuscode,
                 digest=r.digest, length=r.length) for n, r in group]


def key_comparison(query, saved, current):
    if not saved and not current:
        return 'round43_only'
    if 'lane_d' not in query:
        return 'outside_lane_d_queries'
    if 'comparison' not in query:
        return 'not_compared'
    if not saved:
        return 'current_only'
    if not current:
        return 'lane_d_only'
    if Counter(r for _, r in saved) == Counter(r for _, r in current):
        return 'equal'
    return 'different_rows_or_multiplicity'


def assemble(inputs, hosts, attempts, bodies):
    history, lane, timeline = historical_index(inputs, hosts)
    old, new, f5 = defaultdict(list), defaultdict(list), defaultdict(list)
    listings, query_for = {}, {}
    supplementary = {host: (path, rows) for host, path, rows in round43(inputs)}
    for host in hosts:
        info, rows = listing(host, attempts[host], bodies)
        if rows:
            info['status_breakdown'] = status_breakdown(rows)
            info['first_timestamp'] = min(r.timestamp for r in rows)
            info['last_timestamp'] = max(r.timestamp for r in rows)
        saved = lane.get(host)
        if saved:
            info['lane_d'] = dict(target=saved['target'], log=saved['log'], rows=len(saved['rows']))
            if info['state'] in ('rows', 'empty'):
                info['comparison'] = compare(saved['rows'], rows)
        path, previous = supplementary.get(host, (None, []))
        if path:
            info['round43'] = dict(path=path, rows=len(previous))
            if info['state'] in ('rows', 'empty'):
                collapsed = [r for i, r in enumerate(rows) if not i or rows[i - 1].urlkey != r.urlkey]
                info['round43']['urlkey_collapse_equals_saved'] = collapsed == previous
        for index, values in ((old, saved['rows'] if saved else []), (new, rows), (f5, previous)):
            for n, row in enumerate(values, 1):
                if query_for.setdefault(row.key, host) != host:
                    raise ValueError('overlapping query hosts')
                index[row.key].append((n, row))
        listings[host] = info

    keys = old.keys() | new.keys() | f5.keys()
    fetches, jobs, receipts, failures = historical_fetches(inputs, keys, bodies, timeline, history['conflicting_keys'])
    history['fetches'] = fetches
    records = []
    for key in sorted(keys):
        ts, url = key
        group = old[key] + new[key] + f5[key]
        host = query_for[key]
        record = dict(timestamp=ts, original=url, host=host,
                      comparison=key_comparison(listings[host], old[key], new[key]),
                      current=row_claims(new[key]), lane_d=row_claims(old[key]))
        if f5[key]:
            record['round43'] = row_claims(f5[key])
        if old[key]:
            record['timeline_indices'] = [i for i, x in enumerate(timeline[url]['captures']) if x['ts'] == ts]
        if fields := differing([r for _, r in group]):
            record['differing_fields'] = fields
        if fields := differing([r for _, r in new[key]]):
            record['current_differing_fields'] = fields
        if key in jobs:
            record['job_indices'] = jobs[key]
        if key in receipts:
            record['fetches'] = receipts[key]
        if key in failures:
            record['failures'] = failures[key]
        records.append(record)

    metrics = inventory(hosts, listings, records, new, lane)
    metrics['historical_requests_in_panel'] = dict(
        job_keys=len(keys & jobs.keys()), manifest_lines=sum(map(len, receipts.values())),
        manifest_keys=len(receipts), failed_keys=len(keys & failures.keys()),
        keys_with_both=len(keys & failures.keys() & receipts.keys()))
    return dict(inventory=metrics, replays=evidence_of_replay(inputs, attempts, bodies, old, new, receipts),
                lane_d=history, queries=listings, captures=records)


def inventory(hosts, listings, records, new, lane):
    rows = [r for group in new.values() for _, r in group]
    counts = Counter(r.digest for r in rows if r.digest != '-')
    states = Counter(x['state'] for x in listings.values())
    successful = states['rows'] + states['empty']
    labels = {h.split('.')[0] for h in hosts if listings[h]['state'] == 'rows'}
    differences = Counter(','.join(r['current_differing_fields']) for r in records if 'current_differing_fields' in r)
    metrics = dict(queries=len(hosts), completed=successful, states=states,
                   attempted=sum(bool(q['attempt_lines']) for q in listings.values()),
                   incomplete=[h for h in hosts if listings[h]['state'] not in ('rows', 'empty')],
                   observed_rows=len(rows), contributing_labels=len(labels),
                   distinct_digests=len(counts), missing_digest_rows=len(rows) - counts.total(),
                   distinct_keys=len({r.key for r in rows}), exact_duplicate_excess=len(rows) - len(set(rows)),
                   duplicate_keys=sum(len(v) > 1 for v in new.values()),
                   conflicting_current_keys=differences.total(), conflicting_current_fields=differences,
                   current_key_multiplicities=Counter(len(v) for v in new.values() if v),
                   key_comparisons=Counter(record['comparison'] for record in records),
                   status_counts=Counter(r.statuscode for r in rows), digest_counts=counts,
                   status_breakdown=status_breakdown(rows),
                   revisit_rows=sum(r.mimetype == 'warc/revisit' for r in rows),
                   www_rows=sum(urlsplit(r.original).hostname.startswith('www.') for r in rows),
                   observed_minus_reported=dict(rows=len(rows) - REPORTED_TOTALS[0],
                                                contributing_labels=len(labels) - REPORTED_TOTALS[1],
                                                digest_tokens=len(counts) - REPORTED_TOTALS[2]),
                   reported_totals_match=((len(rows), len(labels), len(counts)) == REPORTED_TOTALS
                                           if successful == len(hosts) else None))
    shared = [x['comparison'] for x in listings.values() if 'comparison' in x]
    metrics['shared_query_comparison'] = dict(
        lane_d_queries=len(lane), lane_d_rows=sum(len(v['rows']) for v in lane.values()),
        compared=len(shared), adjacent_collapse_matches=sum(x['adjacent_digest_collapse_equals_saved'] for x in shared),
        collapse_differences=[h for h, q in listings.items() if 'comparison' in q
                              and not q['comparison']['adjacent_digest_collapse_equals_saved']],
        untested_saved_rows=sum(len(v['rows']) for h, v in lane.items() if 'comparison' not in listings[h]),
        **{k: sum(x[k] for x in shared) for k in ('exact_rows', 'new_row_excess', 'saved_row_excess',
                                                 'new_keys', 'saved_only_keys')})
    metrics['outside_lane_d_query_set'] = dict(
        queries=len(hosts) - len(lane), completed=successful - len(shared),
        rows=sum(x.get('rows', 0) for h, x in listings.items() if h not in lane),
        keys=sum(x.get('keys', 0) for h, x in listings.items() if h not in lane))
    return metrics


def breakdown(queries, captures, witnesses):
    """Descriptive source strata, including the two uncertain Part 5 entries."""
    groups = defaultdict(list)
    for host in queries:
        label, suffix = host.split('.', 1)
        groups['suffix:' + suffix].append(host)
        groups['label:' + label].append(host)
        origin = 'part5' if witnesses[label]['path'].endswith('_00000.xml') else 'summaries_and_second_chance'
        groups['source:' + origin].append(host)
    digest_hosts = defaultdict(set)
    for capture in captures:
        for row in capture['current']:
            if row['digest'] != '-':
                digest_hosts[row['digest']].add(capture['host'])
    output = {}
    for name, hosts in groups.items():
        keys = [r for r in captures if r['host'] in hosts and r['current']]
        rows = [row for key in keys for row in key['current']]
        originals = {key['original'] for key in keys}
        original_hosts = {urlsplit(url).hostname for url in originals}
        output[name] = dict(queries=len(hosts), completed=sum(queries[h]['state'] in ('rows', 'empty') for h in hosts),
                            attempted=sum(bool(queries[h]['attempt_lines']) for h in hosts),
                            rows=len(rows), keys=len(keys), digests=len({x['digest'] for x in rows} - {'-'}),
                            exclusive_digests=sum(group.issubset(hosts) for group in digest_hosts.values()),
                            labels=len({x['host'].split('.')[0] for x in keys}),
                            nonempty_queries=len({x['host'] for x in keys}), original_urls=len(originals),
                            original_hosts=len(original_hosts),
                            statuses=Counter(x['statuscode'] for x in rows))
    return output


def report(root, fresh=None):
    inputs = Inputs(root)
    hosts = acquire.panel(inputs.get(M09 + 'PREREG.md', acquire.REGISTRATION))
    for script in ('acquire.py', 'records.py', 'audit.py', 'summary.py'):
        inputs.get(M09 + script, sha256(read(acquire.HERE, script)).hexdigest())
    for name in ('REPORT-D.md', 'CONFLICTS-D.md', 'GAPS-D.md', 'PROGRESS.md', 'fetch.py', 'cdxwalk2.py',
                 'cdxwalk.py', 'timeline.py', 'mkfetch.py', 'build_targets.py', 'logs/fetch_fail_transient.log',
                 'logs/run_onion3.txt', 'logs/run_rest.txt'):
        inputs.get(D + name)
    inputs.get(F5 + 'cdx_retry.sh', 'efb83aef7c37f3de7c0b797479d5e2e162c89fbe9ece59fa17160a9cf73d9702')
    inputs.get('liber-primus/analysis/anend_hunt/FINDINGS.md',
               'd3966a1cb0571e1dae5bc2e926a1b3acf68a8e5db490d8154be149e75bd85a8e')
    issue, reply = load(inputs.get(M09 + 'issue93.json', ISSUE_SHA))
    urls = acquire.queries(hosts)
    directory = fresh if fresh is not None else root / M09 / 'raw'
    attempts, bodies, source = snapshot(directory, urls, None if fresh is not None else SNAPSHOT_SHA)
    data = assemble(inputs, hosts, attempts, bodies)
    data['supplemental'] = supplemental(inputs, urls, attempts, data['lane_d'])
    if fresh is None:
        source['handoff'] = handoff(inputs, source, data['supplemental']['source'])
    source['panel_sources'] = panel_sources(inputs, hosts)
    data['inventory']['breakdown'] = breakdown(data['queries'], data['captures'], source['panel_sources'])
    source['inputs'] = inputs.files
    source['base'] = 'b5880fba14fa71a8be44b59648ec7aec019492c1'
    source['preregistration'] = REGISTRATION_COMMIT
    source['pinned_primary'] = fresh is None
    source['issue'] = dict(url=issue['html_url'], author=issue['author'], created_utc=issue['created_at'],
                           checked_utc=reply['retrieved_utc'], comments=issue['comments'],
                           maintainer_reply=reply['html_url'], captures=REPORTED_TOTALS[0],
                           contributing_labels=REPORTED_TOTALS[1], distinct_digests=REPORTED_TOTALS[2],
                           same_panel_established=False, identifier_list_supplied=False, row_table_supplied=False)
    data['source'] = source
    data.update(summary.describe(data))
    return (json.dumps(data, sort_keys=True, indent=2) + '\n').encode('ascii')


def reports(root, fresh=None):
    data = report(root, fresh)
    return {'.json': data, '.md': summary.markdown(load(data), sha256(data).hexdigest())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=acquire.ROOT)
    parser.add_argument('--fresh', type=Path, help='separate, unpinned acquisition directory (requires --write)')
    parser.add_argument('--write', type=Path, metavar='NEW.json',
                        help='create new .json and .md reports outside the input trees')
    args = parser.parse_args()
    if args.fresh and not args.write:
        parser.error('use --write for a fresh acquisition')
    if args.write and args.write.suffix != '.json':
        parser.error('--write requires a new .json path')
    try:
        if args.write:
            for path in (args.write, args.write.with_suffix('.md')):
                if path.exists() or path.is_symlink() or any(path.resolve().is_relative_to(tree.resolve())
                        for tree in (args.root, acquire.ROOT, args.fresh) if tree is not None):
                    raise ValueError('choose new paths outside the input trees')
        for ext, data in reports(args.root, args.fresh).items():
            if args.write:
                with args.write.with_suffix(ext).open('xb') as stream:
                    stream.write(data)
            elif data != read(args.root, M09 + 'report' + ext):
                raise ValueError(f'report{ext} differs')
            print('wrote' if args.write else 'verified', ext, len(data), 'bytes, SHA-256', sha256(data).hexdigest())
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f'M09: {error}\n')


if __name__ == '__main__':
    main()
