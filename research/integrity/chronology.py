"""M05: compare the unchanged Lane A chronology with an offline signature replay."""

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import tempfile


ROOT = Path(__file__).resolve().parents[2]
A = Path('corpus/A-primary-artifacts')
REPORT = Path(__file__).with_name('chronology.json')
PINS = {
    'SIGNATURES.json': '9fe7d4ffdcadd2634a11b7ab88bcad900c4c6e212deca5b7e971488ba66ba9fc',
    'SIGNATURE-TIMELINE.json': '0aefff15e195b4d26564dbb1bab8a5b5c638593e2f4ba0e61056feb24e0a2070',
}
FIELDS = (
    'signature_timestamp_utc', 'signature_timestamp_unix', 'sig_id',
    'signing_key_id', 'signature_status', 'sha256', 'duplicate_of', 'is_derived',
    'source_url', 'retrieved_utc',
)


def utc(timestamp):
    return datetime.fromtimestamp(timestamp, timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def indexed(rows, field):
    result = {}
    for index, row in enumerate(rows):
        key = row[field]
        if key in result:
            raise ValueError(f'duplicate {field}: {key}')
        result[key] = (index, row)
    return result


def replay_rows(root, inventory):
    """Use the registered replay's byte policy, key pin and strict verdict parser."""
    path = root / A / 'replay/check_signatures.py'
    spec = importlib.util.spec_from_file_location('lane_a_replay', path)
    replay = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(replay)
    replay.ROOT = root / A
    observed = []
    with tempfile.TemporaryDirectory() as home:
        (Path(home) / 'public.gpg').write_bytes(replay.pinned(replay.KEYRING, replay.KEY_SHA256))
        for row in inventory['messages']:
            name = row['file']
            if name.startswith(replay.IGNORED):
                observed.append(dict(file=name, coverage='excluded_mirror'))
                continue
            target = (root / A / name).resolve()
            target.relative_to((root / A).resolve())
            kind, data = replay.recorded_bytes(target.read_bytes(), row)
            result = replay.verify(home, data)
            status, sig_id, timestamp = replay.verdict(result)
            item = dict(file=name, coverage='direct', byte_match=kind,
                        signature_status=status, sig_id=sig_id,
                        signature_timestamp_unix=timestamp,
                        signature_timestamp_utc=utc(timestamp) if timestamp is not None else None)
            if status == 'VALID':
                tags = {line.split()[1]: line.split()[2:]
                        for line in result.stdout.decode('ascii').splitlines()
                        if line.startswith('[GNUPG:] ')}
                item.update(signing_key_id=tags['GOODSIG'][0],
                            signing_key_fingerprint=tags['VALIDSIG'][0],
                            sig_id_date=tags['SIG_ID'][1], validsig_date=tags['VALIDSIG'][1])
            observed.append(item)
    # Exclusions never become directly verified paths. Keep every byte witness.
    by_digest = defaultdict(list)
    for item, row in zip(observed, inventory['messages']):
        if item['coverage'] == 'direct':
            by_digest[row['sha256']].append(item['file'])
    for item, row in zip(observed, inventory['messages']):
        if item['coverage'] == 'excluded_mirror':
            item['represented_by_files'] = sorted(by_digest[row['sha256']])
    return observed


def compare(inventory, timeline, observed):
    """Keep claims and observations separate; return all mismatches, not just a verdict."""
    messages = inventory['messages']
    inv = indexed(messages, 'file')
    timed = indexed(timeline['all_rows'], 'file')
    replayed = indexed(observed, 'file')
    mismatches = []

    def check(location, field, reported, expected):
        if reported != expected:
            mismatches.append(dict(location=location, field=field,
                                   reported=reported, expected=expected))

    def dates(row, location):
        timestamp = row.get('signature_timestamp_unix')
        check(location, 'signature_timestamp_utc', row.get('signature_timestamp_utc'),
              utc(timestamp) if timestamp is not None else None)

    files = []
    for name in sorted(set(inv) | set(timed) | set(replayed)):
        ii, claim = inv.get(name, (None, {}))
        ti, time_row = timed.get(name, (None, {}))
        ri, actual = replayed.get(name, (None, {}))
        entry = dict(file=name, inventory_index=ii, timeline_index=ti,
                     inventory={k: claim.get(k) for k in (*FIELDS, 'signature_timestamp_source',
                                                        'signing_key_fingerprint')},
                     timeline={k: time_row.get(k) for k in FIELDS} if ti is not None else None,
                     replay={k: v for k, v in actual.items() if k != 'file'})
        files.append(entry)
        check(name, 'inventory_membership', ii is not None, True)
        check(name, 'replay_membership', ri is not None, True)
        check(name, 'timeline_membership', ti is not None,
              claim.get('signature_timestamp_unix') is not None)
        dates(claim, f'SIGNATURES.json/messages/{ii}')
        if ti is not None:
            dates(time_row, f'SIGNATURE-TIMELINE.json/all_rows/{ti}')
            for field in FIELDS:
                check(f'SIGNATURE-TIMELINE.json/all_rows/{ti}', field,
                      time_row.get(field), claim.get(field))
        # Compare raw archived gpg machine dates as well as converted JSON dates.
        for line in claim.get('raw_status', []):
            parts = line.split()
            if len(parts) >= 2 and parts[1] in ('SIG_ID', 'VALIDSIG'):
                tag, identifier, date, epoch = parts[1:5]
                loc = f'SIGNATURES.json/messages/{ii}/raw_status/{tag}'
                check(loc, 'signature_timestamp_unix', int(epoch), claim.get('signature_timestamp_unix'))
                check(loc, 'date_utc', date, utc(int(epoch))[:10])
                field = 'sig_id' if tag == 'SIG_ID' else 'signing_key_fingerprint'
                check(loc, field, identifier, claim.get(field))
        if actual.get('coverage') == 'direct':
            check(name, 'signature_status', claim.get('signature_status'), actual['signature_status'])
            # BADSIG/NODATA emit no authenticated timestamp or SIG_ID.
            if actual['signature_status'] == 'VALID':
                for field in ('sig_id', 'signature_timestamp_unix', 'signature_timestamp_utc',
                              'signing_key_id', 'signing_key_fingerprint'):
                    check(name, field, claim.get(field), actual.get(field))
                for field in ('sig_id_date', 'validsig_date'):
                    check(name, field, actual.get(field), actual['signature_timestamp_utc'][:10])
        elif actual.get('coverage') == 'excluded_mirror':
            check(name, 'byte_represented', bool(actual['represented_by_files']), True)

    good = [r for r in messages if r['signature_status'] == 'VALID']
    timestamps = [r['signature_timestamp_unix'] for r in messages
                  if r['signature_timestamp_unix'] is not None]
    grouped = defaultdict(list)
    for row in good:
        grouped[row['sig_id']].append(row)
    check('SIGNATURE-TIMELINE.json', 'distinct_sig_ids',
          sorted(r['sig_id'] for r in timeline['distinct_signatures']), sorted(grouped))
    event_times = [r['signature_timestamp_unix'] for r in timeline['distinct_signatures']]
    check('SIGNATURE-TIMELINE.json/distinct_signatures', 'chronological_order',
          event_times, sorted(event_times))
    # Retain the source event order, without inferring order within a tie.
    chronology = []
    for index, event in enumerate(timeline['distinct_signatures']):
        loc = f'SIGNATURE-TIMELINE.json/distinct_signatures/{index}'
        dates(event, loc)
        members = grouped.get(event['sig_id'], [])
        for member in members:
            for field in ('signature_timestamp_unix', 'signature_timestamp_utc', 'signing_key_id'):
                check(loc, field, event.get(field), member.get(field))
        expected_files = {r['file'] for r in members}
        # Retain the historical timestamp/key folding policy for INVALID copies.
        folded = [r['file'] for r in messages if r['signature_status'] == 'INVALID'
                  and (r['signature_timestamp_unix'], r['signing_key_id']) ==
                  (event['signature_timestamp_unix'], event['signing_key_id'])]
        expected_files.update(folded)
        check(loc, 'carried_by_files', event['carried_by_files'], sorted(expected_files))
        direct = [r for r in observed if r.get('signature_status') == 'VALID'
                  and r.get('sig_id') == event['sig_id']]
        check(loc, 'replayed_id', bool(direct), True)
        chronology.append(dict(timeline_index=index, reported=event,
                               directly_verified_files=sorted(r['file'] for r in direct),
                               derived_files=sorted(r['file'] for r in members if r['is_derived']),
                               invalid_folded_files=sorted(folded),
                               verified_without_derived=any(not inv[r['file']][1]['is_derived']
                                                            for r in direct)))

    events = timeline['distinct_signatures']
    gaps = [dict(from_utc=a['signature_timestamp_utc'], to_utc=b['signature_timestamp_utc'],
                 delta_seconds=b['signature_timestamp_unix'] - a['signature_timestamp_unix'])
            for a, b in zip(events, events[1:])]
    check('SIGNATURE-TIMELINE.json', 'inter_signature_gaps', timeline['inter_signature_gaps'], gaps)
    check('SIGNATURE-TIMELINE.json/all_rows', 'chronological_order',
          [r['signature_timestamp_unix'] for r in timeline['all_rows']], sorted(timestamps))
    first, last = min(timestamps), max(timestamps)
    span = (last - first) // 86400
    timeline_counts = dict(timestamp_rows=len(timestamps), distinct_signatures=len(grouped),
                           earliest_utc=utc(first), latest_utc=utc(last), span_days=span)
    check('SIGNATURE-TIMELINE.json', 'counts', timeline['counts'], timeline_counts)
    summary = inventory['summary']
    expected_summary = dict(
        files_verified=len(messages), distinct_files_by_sha256=len({r['sha256'] for r in messages}),
        by_status=dict(sorted(Counter(r['signature_status'] for r in messages).items())),
        distinct_signing_key_ids=sorted({r['signing_key_id'] for r in messages if r['signing_key_id']}),
        distinct_signing_key_fingerprints=sorted({r['signing_key_fingerprint'] for r in messages
                                                if r['signing_key_fingerprint']}),
        distinct_sig_ids=len(grouped), distinct_signature_timestamps=len(set(timestamps)),
        timestamp_range_utc=dict(earliest=utc(first), latest=utc(last), span_days=span,
                                 files_with_timestamp=len(timestamps),
                                 files_without_timestamp=len(messages) - len(timestamps)))
    for field, expected in expected_summary.items():
        check('SIGNATURES.json/summary', field, summary[field], expected)
    times = [datetime.fromtimestamp(rows[0]['signature_timestamp_unix'], timezone.utc)
             for rows in grouped.values()]
    distributions = dict(by_year_utc=dict(sorted(Counter(t.strftime('%Y') for t in times).items())),
                         by_utc_hour={f'{h:02}': sum(t.hour == h for t in times) for h in range(24)},
                         by_utc_weekday=dict(Counter(t.strftime('%a') for t in times)))
    check('SIGNATURE-TIMELINE.json', 'distributions', timeline['distributions'], distributions)
    by_time = defaultdict(list)
    for sig_id, rows in grouped.items():
        by_time[rows[0]['signature_timestamp_unix']].append(sig_id)
    ties = [dict(signature_timestamp_utc=utc(t), signature_timestamp_unix=t, sig_ids=sorted(ids))
            for t, ids in sorted(by_time.items()) if len(ids) > 1]
    direct = [r for r in observed if r['coverage'] == 'direct']
    result = dict(
        milestone='M05', generated_by='research/integrity/chronology.py',
        reported_context=dict(
            signatures_generated_utc=inventory['generated_utc'],
            timeline_generated_utc=timeline['generated_utc'],
            timeline_description=timeline['what_this_is'],
            verification_key=inventory['verification_key']),
        policy=dict(order='UTC creation time; equal timestamps have no inferred order',
                    invalid_folding=timeline['dedupe_rule'],
                    invalid_timestamps='Reported packet dates only; gpgv BADSIG does not replay them',
                    mirrors='Excluded paths retain digest witnesses, not direct verification',
                    derived='Archived repair remains derived; CRLF byte recovery is a separate label',
                    publication='Signer-controlled creation times do not independently date publication'),
        counts=dict(inventory_files=len(messages), timeline_rows=len(timeline['all_rows']),
                    distinct_valid_sig_ids=len(grouped), distinct_creation_times=len(by_time),
                    direct_paths=len(direct), direct_by_status=dict(sorted(Counter(
                        r['signature_status'] for r in direct).items())),
                    direct_by_byte_match=dict(sorted(Counter(r['byte_match'] for r in direct).items())),
                    excluded_paths=len(observed) - len(direct),
                    inventory_timestamp_sources=dict(sorted(Counter(
                        r['signature_timestamp_source'] for r in messages).items())),
                    derived_files=sum(r['is_derived'] for r in messages),
                    verified_ids_without_derived=len({r['sig_id'] for r in direct
                        if r['signature_status'] == 'VALID' and not inv[r['file']][1]['is_derived']}),
                    earliest_utc=utc(first), latest_utc=utc(last), zero_second_gaps=sum(
                        g['delta_seconds'] == 0 for g in gaps), mismatches=len(mismatches)),
        equal_timestamp_groups=ties, chronology=chronology, inter_signature_gaps=gaps,
        files=files, mismatches=mismatches)
    return result


def collect(root=ROOT):
    inputs = []
    documents = {}
    for name, pin in PINS.items():
        data = (root / A / name).read_bytes()
        digest = sha256(data).hexdigest()
        if digest != pin:
            raise ValueError(f'{name} differs from the M05 snapshot ({digest})')
        inputs.append(dict(path=(A / name).as_posix(), sha256=digest, bytes=len(data)))
        documents[name] = json.loads(data)
    inventory = documents['SIGNATURES.json']
    result = compare(inventory, documents['SIGNATURE-TIMELINE.json'], replay_rows(root, inventory))
    for name in ('replay/check_signatures.py', 'replay/PREREG.md', 'replay/README.md',
                 'ibotpeaches/keys/67F363C61BA8FB6FDBA9C47D0670B0E57A35090F.asc.gpg'):
        data = (root / A / name).read_bytes()
        inputs.append(dict(path=(A / name).as_posix(), sha256=sha256(data).hexdigest(), bytes=len(data)))
    result['inputs'] = inputs
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='write chronology.json; default checks it')
    args = parser.parse_args()
    report = collect()
    data = (json.dumps(report, ensure_ascii=True, indent=2) + '\n').encode('ascii')
    if args.write:
        REPORT.write_bytes(data)
    elif REPORT.read_bytes() != data:
        raise ValueError('chronology.json does not match the replayed audit')
    print(json.dumps(report['counts'], sort_keys=True))
    if report['mismatches']:
        raise ValueError('chronology mismatches; inspect chronology.json')


if __name__ == '__main__':
    main()
