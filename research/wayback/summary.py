"""Human-readable M09 findings, derived only from the offline reconciliation."""

from .acquire import HOST


def describe(data):
    inv, source, history = data['inventory'], data['source'], data['lane_d']
    replays = data['replays']
    verified = {ts: row for ts, group in replays.items() if ts != 'comparison'
                for row in group if row.get('exact_recovery')}
    results = []
    gaps = []
    for ts in ('20140107193916', '20140107140333'):
        if ts in verified:
            row = verified[ts]
            moment = f'{ts[0:4]}-{ts[4:6]}-{ts[6:8]} {ts[8:10]}:{ts[10:12]}:{ts[12:]}'
            results.append(f"{moment} UTC: recovered {row['observed_bytes']} bytes at the exact HTTPS Memento. "
                           f"Size and SHA-256 match #93 (primary receipt {row['request']['line']}).")
        else:
            gaps.append(f'No exact recovery of {ts} in this acquisition.')
    if replays.get('comparison', {}).get('earlier_is_exact_prefix'):
        delta = replays['comparison']['byte_count_difference']
        results.append(f'The earlier body is an exact prefix of the later one, which adds {delta} bytes.')
    redirect = any(r.get('redirect_to_140333') for r in replays['20140107125633'])
    matches = verified.get('20140107140333', {}).get('historical_redirect_receipts', [])
    if redirect and any(m['bytes'] and m['sha256'] and len(m['matching_headers']) == 5 for m in matches):
        results.append('12:56:33 UTC is the HTTP request key. Its empty 302 points to 14:03:33 HTTPS. '
                       'Lane D manifest line 156 matches that later body and five headers, including the WARC source.')
    else:
        gaps.append('The redirect and historical receipt match were not both verified in this acquisition.')
    gaps.append('Lane D did not log the original redirect chain. Origin Date, Last-Modified and request time '
                'are not interchangeable with capture time. The public catalog does not verify private WARC bytes.')
    results.append(f"{inv['completed']}/{inv['queries']} valid primary listings: {inv['observed_rows']:,} rows, "
                   f"{inv['distinct_keys']:,} exact keys, {inv['contributing_labels']} contributing identifiers, "
                   f"{inv['distinct_digests']} non-missing CDX digest tokens.")
    issue = source['issue']
    groups = inv['breakdown']
    core = groups['source:summaries_and_second_chance']
    added = groups['source:part5']
    if inv['completed'] == inv['queries']:
        if not inv['reported_totals_match']:
            results.append('The complete registered panel does not reproduce the three #93 totals together.')
        shared_tokens = core['digests'] + added['digests'] - inv['distinct_digests']
        results.append(f"Source diagnostic: the 21 summary/Second Chance labels yield {core['rows']} rows, "
                       f"{core['labels']} contributing identifiers and {core['digests']} tokens. "
                       f"Of the two Part 5 labels, {added['labels']} contributed {added['rows']} rows "
                       f"and {added['exclusive_digests']} additional tokens; "
                       f"{shared_tokens} tokens occur in both strata.")
        if (core['rows'], core['digests']) == (issue['captures'], issue['distinct_digests']):
            results.append('The summary/Second Chance stratum matches the reported row and token counts, '
                           f"but its {core['labels']} contributors differ from the reported {issue['contributing_labels']}. "
                           'This post-acquisition comparison does not identify the original sample.')
    if inv['distinct_keys'] > issue['captures']:
        results.append(f"Even one record per exact key exceeds the reported {issue['captures']} captures. "
                       'Repeated keys alone cannot account for the difference.')
    part5 = data['queries']['jhiwjjlqpyawmpjx.onion.to']
    if part5.get('digests', 0) > issue['distinct_digests']:
        redirects = part5['status_breakdown'].get('302', {'rows': 0, 'tokens': 0})
        results.append(f"One Part 5 query, jhiwjjlqpyawmpjx.onion.to (receipt {part5['response_line']}), "
                       f"returned {part5['rows']} rows and {part5['digests']} tokens. Its {redirects['rows']} "
                       f"HTTP 302 rows alone carry {redirects['tokens']} tokens. This is index metadata, not "
                       'a count of distinct recovered pages.')
    if inv['incomplete']:
        gaps.append(f"{len(inv['incomplete'])} primary listings are unresolved. Observations are lower bounds "
                    'for this panel; no missing response was counted as empty.')
    gaps.append(f"#93 reports {issue['captures']} captures / {issue['contributing_labels']} identifiers / "
                f"{issue['distinct_digests']} digests. The issue and its reply supply neither the complete "
                'identifier list nor the row table. Equal sampling, index date and counting rules cannot be '
                'established. A row-level replication needs the original list, queries and results.')
    results.append(f"Lane D: {history['rows']:,} rows reproduce the timeline multiset for {history['urls']:,} URLs. "
                   f"{history['distinct_keys']:,} distinct keys; {history['identical_row_excess']:,} excess identical rows; "
                   f"{len(history['conflicting_keys'])} keys with differing metadata.")
    for key, check in data['supplemental']['time_maps'].items():
        if check['state'] not in ('empty', 'rows'):
            gaps.append(f"Supplemental time map for {key}: {check['state']}.")
    for name, cases in (('conflict', history['conflicting_keys']), ('boundary', history['capped'].values())):
        unavailable = sum('rows' not in case['supplemental'] for case in cases)
        if unavailable:
            gaps.append(f'{unavailable} supplemental {name} checks returned no usable response.')
    ties = history['conflicting_keys']
    if all(c['supplemental'].get('same_variant_set') for c in ties):
        results.append(f"Exact-key checks reproduce all {sum(c['variants'] for c in ties)} distinct variants "
                       f"across the {len(ties)} tied Lane D keys. The ties are present in the index itself.")
    caps = list(history['capped'].values())
    if all(c['supplemental'].get('equals_saved_first_two') for c in caps):
        results.append('All four offset checks returned the saved first two rows instead of the intended boundary. '
                       'Only the separate 3,001-row queries test for an additional row.')
    if any('rows' not in c['expanded'] for c in caps):
        gaps.append('At least one extended listing was unavailable; see the cutoff table.')
    if any('rows' not in c['tail'] for c in caps):
        gaps.append('At least one date-limited tail check returned no usable response.')
    if all(c['expanded'].get('extra_row_returned') and not c['expanded']['same_saved_prefix'] for c in caps):
        results.append('All four expanded queries returned 3,001 rows. Their first 3,000 rows differ from '
                       'the saved listings; appending a new last row would mix two index versions.')
    if all(c['tail'].get('pre_cutoff_beyond_last') for c in caps):
        results.append('Each date-limited tail check found a capture dated before the old query, sorting '
                       'beyond its final saved row. This does not show when that record entered the index.')
    gaps.append('No tied variant is preferred. The six absent aggregate listings have no logged outcome. '
                'The number omitted by each historical 3,000-row cutoff is unknown.')
    gaps.append('The panel is a sample of archived community references, not an attribution. CDX tokens are '
                'not verified body counts. No inference about authorship or first publication follows.')
    return dict(findings=results, gaps=gaps, reproduction=[
        'python -B -m research.wayback.audit',
        'python -B -m unittest research.wayback.test_audit -q',
        'python -B -m unittest discover -s research/integrity -q',
        'python -B -m research.integrity.inventory',
    ])


def counts(values):
    return ', '.join(f'{k}: {v}' for k, v in sorted(values.items()))


def markdown(data, digest):
    source, inv = data['source'], data['inventory']
    history, supplement = data['lane_d'], data['supplemental']['source']
    shared, outside = inv['shared_query_comparison'], inv['outside_lane_d_query_set']
    lines = [
        '# M09 — Wayback recovery and provenance', '',
        f"[Issue #93]({source['issue']['url']}) · [Registration](PREREG.md) · [Method](METHOD.md) · "
        '[Lane D witnesses](LANE-D.md) · [JSON](report.json)', '',
        ('Pinned primary snapshot' if source['pinned_primary'] else '**Unpinned primary observation**')
        + f" · {source['started_utc']} to {source['retrieved_utc']}", '',
        '## Confirmed observations', '', *['- ' + s for s in data['findings']], '',
        '### 7 January 2014 · identity replays', '',
        '| UTC | HTTP | Bytes | SHA-256 | Exact check |', '|---|---:|---:|---|---|',
    ]
    for ts, group in sorted(data['replays'].items()):
        if ts == 'comparison':
            continue
        for row in group:
            request = row['request']
            if request['status'] is None:
                continue
            check = 'body' if row.get('exact_recovery') else 'redirect' if row.get('redirect_to_140333') else 'failed'
            time = f'{ts[8:10]}:{ts[10:12]}:{ts[12:]}'
            fingerprint = f"`{request['sha256']}`"
            if source['pinned_primary']:
                fingerprint = f"[{fingerprint}](raw/objects/{request['sha256']}.bin)"
            lines.append(f"| {time} | {request['status']} | {request['bytes']} | {fingerprint} | {check} |")
    lines.extend([
        '', '## The registered panel versus #93', '',
        'The reported **402 captures / 13 identifiers / 17 digests** are a comparison target. '
        'The [issue and reply](issue93.json) do not give the list of 23 or the table of rows. '
        'This independent inventory cannot establish which identifiers the reporter counted.', '',
        '23 fixed identifiers × 9 suffixes, `matchType=host`, all dates, schemes, paths and statuses. '
        'No collapse or wildcard. The table counts successful listings only. A dash means no valid listing.', '',
        '| Identifier or stratum | Valid / planned | Rows | Exact keys | Contributors | Tokens | Exclusive tokens |',
        '|---|---:|---:|---:|---:|---:|---:|',
    ])
    groups = inv['breakdown']
    for name in sorted(groups):
        group = groups[name]
        label = name.removeprefix('label:').replace('source:summaries_and_second_chance', 'source:summaries + second chance')
        cells = [str(group[k]) if group['completed'] else '—'
                 for k in ('rows', 'keys', 'labels', 'digests', 'exclusive_digests')]
        lines.append(f"| `{label}` | {group['completed']} / {group['queries']} | " + ' | '.join(cells) + ' |')
    lines.extend([
        '', 'Exclusive tokens occur only in that group within the observed panel. Groups overlap. '
        'The source split is a diagnostic, not a change of sample. The Part 5 list cautions that entries may be unrelated.', '',
        f"- Primary listing outcomes: {counts(inv['states'])}. CDX status codes: {counts(inv['status_counts']) or 'none'}.",
        f"- {inv['duplicate_keys']} repeated keys, {inv['exact_duplicate_excess']} excess identical rows, "
        f"{inv['conflicting_current_keys']} conflicting keys ({counts(inv['conflicting_current_fields']) or 'none'}), "
        f"{inv['missing_digest_rows']} missing digest rows.",
        f"- Lane D has {shared['lane_d_rows']} rows in {shared['lane_d_queries']} shared queries. "
        f"Of {shared['compared']} compared, {shared['adjacent_collapse_matches']} are reproduced in order "
        'by keeping the first of each consecutive digest run.',
        f"- Within compared queries: {shared['exact_rows']} exact row matches, {shared['new_row_excess']} excess "
        f"current rows, {shared['saved_row_excess']} excess saved rows. Another {outside['rows']} current rows "
        f"come from {outside['completed']}/{outside['queries']} queries outside Lane D's host set.",
    ])
    focus = data['queries'][HOST]
    if 'rows' in focus:
        lines.append(f"- Focal host `{HOST}`: {focus['rows']} rows, {focus['keys']} keys, {focus['digests']} tokens.")
    lines.extend(['', '## Historical anomalies · supplemental metadata checks', '',
                  '| UTC token | Saved variants | Disagreeing fields | Current variants matching saved |',
                  '|---|---:|---|---|'])
    for tie in history['conflicting_keys']:
        check = tie['supplemental']
        result = (f"{check['matching_variants']} matching, {check['new_variants']} other"
                  if 'rows' in check else check['state'])
        lines.append(f"| {tie['key'][0]} | {tie['variants']} | {', '.join(tie['fields'])} | {result} |")
    lines.extend(['', '| At 3,000 | Saved URLs | CDX log line | Returned (limit 3,001) | Same first 3,000 | Exact row overlap | Earlier-dated tail beyond old endpoint |',
                  '|---|---:|---:|---:|---|---:|---|'])
    for name, cap in sorted(history['capped'].items()):
        check = cap['expanded']
        anchor = ('yes' if check['same_saved_prefix'] else 'no') if check.get('rows') else '—'
        tail = cap['tail']
        beyond = ('yes' if tail['pre_cutoff_beyond_last'] else 'no') if tail.get('rows') else tail['state']
        lines.append(f"| `{name}` | {cap['urls']} | {cap['log'][-1]['line']} | {check.get('rows', check['state'])} "
                     f"| {anchor} | {check.get('exact_row_overlap', '—')} | {beyond} |")
    lines.extend([
        '', 'A later index can show records past the limit but cannot reconstruct the historical tail. '
        'All supplemental data is excluded from the panel.', '',
        '## Acquisition and gaps', '',
        f"- Primary: {source['attempts']} attempts including {source['retries']} retries. {counts(source['http_statuses'])}.",
        f"- Transport failures: {counts(source['transport_errors']) or 'none'}.",
        f"- Supplemental: {supplement['attempts']} attempts including {supplement['retries']} retries. "
        f"{counts(supplement['http_statuses'])}.",
        '- Failure witnesses: `source.failures` and `supplemental.source.failures` in JSON. Each entry cites its own '
        '[primary](raw/requests.jsonl) or [supplemental](supplemental/requests.jsonl) receipt log.',
        '- The two [catalog receipts](catalog/catalog.jsonl) refer to Internet Archive file listings.',
        *['- ' + s for s in data['gaps']],
    ])
    if inv['incomplete']:
        lines.extend(['', 'Unresolved primary hosts (one-based receipt lines):', ''])
        for host in inv['incomplete']:
            q = data['queries'][host]
            lines.append(f"- `{host}`: {q['state']}; {', '.join(map(str, q['attempt_lines'])) or 'no attempt'}")
    lines.extend(['', '## Reproduce offline', '', 'From the repository root, Python 3.12+:', '', '```sh',
                  *data['reproduction'], '```', '', f"Primary receipt log SHA-256: `{source['requests_sha256']}`.", '',
                  f'JSON SHA-256: `{digest}`.', ''])
    return '\n'.join(lines).encode('utf-8')
