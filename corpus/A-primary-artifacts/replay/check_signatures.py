"""Replay the August 2026 Lane A signature inventory without updating the archive."""

import json
import shutil
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FINGERPRINT = '6D854CD7933322A601C3286D181F01E57A35090F'
KEYRING = 'ibotpeaches/keys/67F363C61BA8FB6FDBA9C47D0670B0E57A35090F.asc.gpg'
KEY_SHA256 = '6197cdec9dcb1d194c028c3714bcdce1211523a93b091ee98eb1dc207ac2ad4f'
INVENTORY_SHA256 = '9fe7d4ffdcadd2634a11b7ab88bcad900c4c6e212deca5b7e971488ba66ba9fc'
IGNORED = ('cijhho123/', 'krisyotam/')


def pinned(name, digest):
    data = (ROOT / name).read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f'{name} differs from the registered snapshot')
    return data


def recorded_bytes(data, row):
    for kind, candidate in [('exact', data), ('CRLF', data.replace(b'\n', b'\r\n'))]:
        if len(candidate) == row['bytes'] and sha256(candidate).hexdigest() == row['sha256']:
            return kind, candidate
    raise ValueError('size or SHA-256 mismatch, including after LF to CRLF conversion')


def verify(home, data):
    return subprocess.run(
        ['gpgv', '--homedir', '.', '--keyring', './public.gpg', '--status-fd', '1', '-'],
        cwd=home, input=data, capture_output=True, timeout=20,
    )


def verdict(result):
    """Accept only unambiguous machine-readable gpgv outcomes for this inventory."""
    fields = defaultdict(list)
    for line in result.stdout.decode('ascii', errors='replace').splitlines():
        if not line.startswith('[GNUPG:] '):
            continue
        _, tag, *args = line.split()
        if tag not in {'KEY_CONSIDERED', 'PLAINTEXT', 'PLAINTEXT_LENGTH'}:
            fields[tag].append(args)

    tags = set(fields)
    if result.returncode == 2 and tags == {'NODATA'}:
        return 'NO_SIGNATURE', None, None
    if any(len(values) != 1 for values in fields.values()):
        raise ValueError('multiple signature records')
    if result.returncode == 1 and tags == {'NEWSIG', 'BADSIG'}:
        return 'INVALID', None, None
    if result.returncode == 0 and tags == {'NEWSIG', 'SIG_ID', 'GOODSIG', 'VALIDSIG'}:
        valid = fields['VALIDSIG'][0]
        sig = fields['SIG_ID'][0]
        if len(valid) < 3 or len(sig) != 3 or valid[2] != sig[2]:
            raise ValueError('missing or inconsistent signature metadata')
        if valid[0] != FINGERPRINT:
            raise ValueError(f'unexpected signer fingerprint {valid[0]}')
        return 'VALID', sig[0], int(valid[2])
    raise ValueError(f'gpgv exit {result.returncode}, unexpected status tags {sorted(tags)}')


def replay():
    if not shutil.which('gpgv'):
        raise ValueError('gpgv is required on PATH')
    rows = json.loads(pinned('SIGNATURES.json', INVENTORY_SHA256))['messages']
    expected = {r['sig_id'] for r in rows if r['signature_status'] == 'VALID'}
    mirrors = [r for r in rows if r['file'].startswith(IGNORED)]
    hashes = {'exact': set(), 'CRLF': set()}
    counts = Counter()
    verified, original, times = set(), set(), set()
    errors = []
    with tempfile.TemporaryDirectory() as home:
        (Path(home) / 'public.gpg').write_bytes(pinned(KEYRING, KEY_SHA256))
        for row in rows:
            name = row['file']
            if name.startswith(IGNORED):
                continue
            try:
                path = (ROOT / name).resolve()
                path.relative_to(ROOT)
                kind, data = recorded_bytes(path.read_bytes(), row)
                counts[kind] += 1
                hashes[kind].add(row['sha256'])
                if kind != 'exact':
                    print(kind, name)
                status, sig_id, timestamp = verdict(verify(home, data))
                if status != row['signature_status']:
                    raise ValueError(f"expected {row['signature_status']}, got {status}")
                if status == 'VALID':
                    if (sig_id, timestamp) != (row['sig_id'], row['signature_timestamp_unix']):
                        raise ValueError(f'unexpected signature ID or time {sig_id} {timestamp}')
                    verified.add(sig_id)
                    times.add(timestamp)
                    if not row['is_derived']:
                        original.add(sig_id)
                    else:
                        counts['derived'] += 1
                        print('DERIVED', name)
                else:
                    print(status, name)
                counts[status] += 1
            except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
                errors.append(f'{name} - {exc}')

    covered = hashes['exact'] | hashes['CRLF']
    exact = sum(r['sha256'] in hashes['exact'] for r in mirrors)
    represented = sum(r['sha256'] in covered for r in mirrors)
    print(f"Included {len(rows) - len(mirrors)}/{len(rows)} paths, {counts['exact']} exact, "
          f"{counts['CRLF']} CRLF, {len(covered)} distinct recorded hashes")
    print(f'Excluded {len(mirrors)} mirror paths, {exact} represented by exact copies, '
          f'{represented - exact} by CRLF reconstruction only')
    print(f"Valid {counts['VALID']} (including {counts['derived']} derived), "
          f"bad {counts['INVALID']}, unsigned {counts['NO_SIGNATURE']}")
    print(f'Verified {len(verified)}/{len(expected)} signature IDs, '
          f'{len(original)} without repairs, {len(times)} creation times')
    for row in mirrors:
        if row['sha256'] not in covered:
            errors.append(f"unrepresented mirror bytes for {row['file']}")
    if verified != expected:
        errors.append(f'missing signature IDs {sorted(expected - verified)}')
    if errors:
        raise ValueError('\n'.join(errors))


if __name__ == '__main__':
    try:
        replay()
    except (OSError, ValueError) as error:
        sys.exit(str(error))
