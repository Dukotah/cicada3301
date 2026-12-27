# Offline verification of archived Cicada signatures

On December 27, 2026, the committed Lane A messages reproduced **56 of 56
distinct valid signature IDs** in the [August inventory](../SIGNATURES.json).
All 56 still verified when we excluded the previously repaired file from the
count. This downstream check used Codex and followed the [registered criteria](PREREG.md)
at `c93218e`. The original [Lane A report](../REPORT-A.md) remains unchanged.

## Reproduce

Run both commands from the repository root with Python 3 and `gpgv` on `PATH`.
The replay used Python 3.14.5 and GnuPG 2.4.9 on Windows. For Git for Windows
installed in the default location, PowerShell can find its bundled verifier with
`$env:Path = 'C:\Program Files\Git\usr\bin;' + $env:Path`.

```sh
python -B -m unittest discover -s corpus/A-primary-artifacts/replay -v
python -B corpus/A-primary-artifacts/replay/check_signatures.py
```

The [checker](check_signatures.py) pins the SHA-256 of the inventory and binary
public keyring. It passes each message to `gpgv` on stdin in a temporary home
with only that keyring. It compares the full signer fingerprint, signature ID
and Unix creation time against the registered key and inventory. The archived
keyring's filename has a misleading fingerprint, as documented in
[conflict C-04](../CONFLICTS-A.md). The expected signer is
`6D854CD7933322A601C3286D181F01E57A35090F`.

Exit zero means every included file matched its expected verdict, all valid
IDs were reproduced, and every excluded mirror digest was represented. A
missing file, unexpected status or byte mismatch fails the run. If a local
verifier rejects a historical signature, record its version and the failure.
The checker makes no changes to local verification policy.

## What the counts mean

| Measure | Result |
| --- | ---: |
| Inventory paths checked directly | 116 / 140 |
| Exact size and SHA-256 in Git | 110 |
| Matched after restoring CRLF in memory | 6 |
| Distinct recorded SHA-256 values reproduced | 80 / 80 |
| Valid files, including one archived repair | 114 |
| Expected bad signature | 1 |
| Expected unsigned file | 1 |
| Distinct verified IDs without repairs | 56 / 56 |
| Distinct verified signature creation times | 55 |

The [Git exclusions](../../../.gitignore) cover 24 inventory paths in
`krisyotam/` and `cijhho123/`. For 18 of those paths an included file matched
the recorded bytes directly. The other six matched only after restoring CRLF.
The checker skips both mirror directories even if they exist locally. It lists
each reconstructed file and accepts the conversion only if both recorded size
and SHA-256 match. No reconstructed bytes are written to the archive.

The bad signature belongs to the [damaged 2013 mirror](../pgp/messages/ky_2013-01-opening-book-code.asc).
[Conflict C-01](../CONFLICTS-A.md) documents the missing blank line. The existing
[repaired copy](../pgp/repaired/ky_2013-01-opening-book-code.repaired.asc) verified.
The [unsigned 2014 file](../pgp/messages/2014-01-fallen-behind-outguess-08.asc)
returned `NODATA`. Both outcomes were expected.

[ssss-03](../ibotpeaches/messages/2013/ssss-03.asc) and
[ssss-10](../ibotpeaches/messages/2013/ssss-10.asc) carry different signature
IDs with the same timestamp, `2013-01-15T20:05:42Z`. Counting timestamps would
lose one signature. Verification establishes consistency with the archived
public key. It cannot establish the signer's identity or the publication date.

## Controls

All five [tests](test_check_signatures.py) passed. The [2017 warning](../pgp/messages/2017-04-final-warning.asc)
verified and a one-letter change returned `BADSIG`. The parser rejected a
simulated fingerprint change preserving the key ID, duplicate signatures,
and conflicting exit or error statuses. Byte checks rejected changes to either
content or expected length.

A separate Git export of the inputs and checker reproduced the counts in
3.3 seconds. In temporary copies, changing the inventory or keyring failed
the replay. Altering the warning and removing `ssss-03.asc` also failed and
reported the missing ID. The replay left the exported files and an isolated
user keyring directory unchanged.
