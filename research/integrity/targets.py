"""M08: offline target-register path/fingerprint evidence; no payload interpretation."""

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re

if __package__:
    from . import acquisition_evidence as evidence
else:
    import acquisition_evidence as evidence


ROOT = Path(__file__).resolve().parents[2]
REGISTER = 'corpus/G-forensics/TARGETS.json'
BASELINE = 'research/integrity/SHA256.jsonl'
HELPER = 'research/integrity/acquisition_evidence.py'
PREREG = 'research/integrity/TARGETS-PREREG.md'
CODE = 'research/integrity/targets.py'
REPORT = 'research/integrity/targets.json'
REGISTRATION = '9e1a6138552cc85cf7b7ebcb0d27078cd1ce630a'
PINS = {
    REGISTER: 'ceec7bc72610d9ff4202c0c194299c2a14b1e3db2c12fa149046ae65b6982757',
    BASELINE: 'fcbaa4458a34cda771ad493f2150bab8bd2a6e6e382a75328a3836d6c5d16311',
    HELPER: '30933cf09d0932915b95881ff1675741d6d16055cd987d40d153ce575902e6f5',
    PREREG: '570cf79be8d55b5f68a4fd263112a3281d88820d9068521d7b64a494c87652a2',
}
OBSERVATION_ROOTS = ('archive', 'corpus', 'puzzles', 'sources', 'liber-primus')


def normalized_label(label):
    if not isinstance(label, str) or not label:
        raise ValueError('invalid original path label')
    marker = '/cicada3301/'
    if label.count(marker) != 1:
        return None
    suffix = evidence.safe_path(label.split(marker, 1)[1])
    # A historical label never authorizes reading .git, credentials or arbitrary
    # host files. Unrecognized project areas stay metadata-only.
    return suffix if suffix.split('/')[0] in OBSERVATION_ROOTS else None


def fingerprint_fields(size, digest):
    if (type(size) is not int or size < 0 or not isinstance(digest, str) or
            not re.fullmatch('[0-9a-f]{64}', digest)):
        raise ValueError('invalid target fingerprint')
    return dict(bytes=size, sha256=digest)


def assemble(rows, baseline, observed):
    if not isinstance(rows, list):
        raise ValueError('target register must be an array')
    labels = defaultdict(list)
    normalized = []
    for index, row in enumerate(rows):
        if not isinstance(row, dict) or not isinstance(row.get('class'), str) or not row['class']:
            raise ValueError(f'invalid target row {index}')
        fingerprint_fields(row['size'], row['sha256'])
        name = normalized_label(row['path'])
        normalized.append(name)
        labels[row['path']].append(index)
    copies = defaultdict(list)
    for name, actual in sorted(observed.items()):
        pair = fingerprint_fields(actual['bytes'], actual['sha256'])
        copies[pair['bytes'], pair['sha256']].append(dict(
            path=name, population='baseline' if name in baseline else 'named_target'))
    targets = []
    for index, (row, name) in enumerate(zip(rows, normalized)):
        expected = fingerprint_fields(row['size'], row['sha256'])
        actual = observed.get(name)
        scope = ('unmapped_label' if name is None else
                 'baseline' if name in baseline else 'outside_baseline')
        match = ('unmapped' if name is None else 'missing' if actual is None else
                 'exact' if actual == expected else 'different')
        targets.append(dict(target_index=index, reported=row, normalized_path=name,
                            scope=scope, baseline_record=baseline.get(name), observed=actual,
                            byte_match=match, same_label_rows=labels[row['path']],
                            equal_byte_paths=copies.get((row['size'], row['sha256']), [])))
    counts = dict(target_rows=len(targets), baseline_paths=len(baseline),
                  observed_paths=len(observed),
                  distinct_normalized_paths=len(set(normalized) - {None}),
                  duplicate_label_rows=sum(len(indices) - 1 for indices in labels.values()),
                  by_scope=dict(sorted(Counter(t['scope'] for t in targets).items())),
                  by_byte_match=dict(sorted(Counter(t['byte_match'] for t in targets).items())),
                  by_class=dict(sorted(Counter(t['reported']['class'] for t in targets).items())),
                  missing_with_equal_byte_paths=sum(t['byte_match'] == 'missing' and
                                                   bool(t['equal_byte_paths']) for t in targets))
    return dict(counts=counts, targets=targets)


def collect(root=ROOT):
    root = Path(root).absolute()
    inputs = {}
    for name, expected in PINS.items():
        raw = evidence.read_regular(root, name)
        if sha256(raw).hexdigest() != expected:
            raise ValueError(f'changed pinned input: {name}')
        inputs[name] = raw
    if sha256(Path(evidence.__file__).read_bytes()).hexdigest() != PINS[HELPER]:
        raise ValueError('runner helper does not match the registered helper')
    baseline = evidence.baseline_entries(inputs[BASELINE])
    rows = evidence.load_json(inputs[REGISTER])
    # Validate all target metadata before opening any named payload.
    assemble(rows, baseline, {})
    observed = {}
    for name, expected in sorted(baseline.items()):
        actual = evidence.fingerprint(evidence.read_regular(root, name))
        if actual != expected:
            raise ValueError(f'changed preservation-baseline file: {name}')
        observed[name] = actual
    names = {normalized_label(row['path']) for row in rows} - {None}
    for name in sorted(names - baseline.keys()):
        try:
            raw = evidence.read_regular(root, name)
        except FileNotFoundError:
            continue
        observed[name] = evidence.fingerprint(raw)
    result = assemble(rows, baseline, observed)
    result.update(milestone='M08', registration_commit=REGISTRATION,
                  inputs=[dict(path=name, **evidence.fingerprint(raw))
                          for name, raw in sorted(inputs.items())],
                  code=dict(path=CODE, **evidence.fingerprint(Path(__file__).read_bytes())),
                  scope='Exact pinned baseline paths plus safe named target paths only; hashes, not content interpretation',
                  limitations='Equal bytes do not prove source, authorship, publication date, licensing or a scientific result')
    return result


def serialize(result):
    return (json.dumps(result, sort_keys=True, indent=2, ensure_ascii=True) + '\n').encode('ascii')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--write', type=Path, metavar='NEW_FILE')
    args = parser.parse_args()
    try:
        result = collect(args.root)
        data = serialize(result)
        if args.write:
            destination = args.write.resolve()
            if any(destination.is_relative_to((root / name).resolve())
                   for root in (args.root, ROOT) for name in OBSERVATION_ROOTS):
                raise ValueError('choose a downstream output outside input trees')
            with args.write.open('xb') as stream:
                stream.write(data)
        elif evidence.read_regular(args.root, REPORT) != data:
            raise ValueError('target evidence changed; compare a new --write report')
        print(json.dumps(result['counts'], sort_keys=True))
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f'targets: {error}\n')


if __name__ == '__main__':
    main()
