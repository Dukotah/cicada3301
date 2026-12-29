# M05 · Signed-message chronology audit

**December 29, 2026.** The UTC creation times and signature identifiers in
[SIGNATURE-TIMELINE.json](../../corpus/A-primary-artifacts/SIGNATURE-TIMELINE.json)
agree with [SIGNATURES.json](../../corpus/A-primary-artifacts/SIGNATURES.json)
and the offline [signature replay](../../corpus/A-primary-artifacts/replay/README.md)
within its recorded coverage. **All 56 distinct valid signature IDs have a
directly verified representative, including when the derived repair is excluded.
No chronology mismatches were found.** The original inventories and artifacts
were not changed or fetched again.

## Coverage and dates

| Measure | Result |
| --- | ---: |
| Inventory paths | 140 |
| Timeline carrier rows with a reported timestamp | 139 |
| Distinct valid signature IDs | 56 |
| Distinct signature creation times | 55 |
| Paths checked directly | 116 |
| Direct verdicts: valid / invalid / unsigned | 114 / 1 / 1 |
| Direct byte matches: exact / CRLF reconstructed in memory | 110 / 6 |
| Excluded mirror paths, represented by recorded digest | 24 |
| Derived repairs, retained as derived | 1 |
| IDs verified without derived repairs | 56 |
| Mismatches | 0 |

The first creation time is **2012-01-05T03:46:03Z** (Unix `1325735163`,
ID `zeEc40PRgzY50sFSYkpdBDk6Nhs`); the last is
**2017-04-04T23:23:28Z** (Unix `1491348208`, ID `ryg/RFKhKGIMa0DwTMvpYcDOWco`).
The integer-day span is 1,916 days. Both source inventories were generated at
`2026-08-20T05:59:05Z`; their generation and retrieval dates are not signature
creation times.

### Equal timestamps are not duplicates

These separate signatures share Unix `1358280342`, **2013-01-15T20:05:42Z**:

| Carrier under `corpus/A-primary-artifacts/` | Signature ID |
| --- | --- |
| `ibotpeaches/messages/2013/ssss-03.asc` | `/Vk0LR1Z7o8NhROLFLFDg+JTA2E` |
| `ibotpeaches/messages/2013/ssss-10.asc` | `WlOGBJqbnlvYz8A1GZOI05fQHdw` |

Both remain separate events, and their inter-signature gap remains **zero**.
The source presentation order is preserved but does not establish which was
signed first. No deduplication by timestamp or invented subsecond order is used.

## Exceptions and derivation labels

* **Bad signature copies.** `pgp/messages/ky_2013-01-opening-book-code.asc`
  replays as `INVALID`. Its excluded mirror,
  `krisyotam/pgp/messages/2013-01-opening-book-code.asc`, is represented by the
  same recorded digest, not checked directly. Both retain a null `sig_id` and
  the reported packet date `2013-01-03T04:33:29Z`, sourced from
  `signature packet (gpg --list-packets)`. The historical timeline folds these
  carriers into the timestamp/key bucket for `B4/S2U0VepM5G4Idm4YLjSo2aNs`.
  That folding rule is preserved; it does **not** authenticate the damaged
  copies. `gpgv` reports no verified creation time or signature ID for `BADSIG`,
  so this audit does not claim to replay those two packet dates independently.
* **Existing derived repair.**
  `pgp/repaired/ky_2013-01-opening-book-code.repaired.asc` verifies with the
  same time and ID. Its `is_derived=true`, `derived (not retrieved)` source
  label and non-retrieval date remain intact. It is not a retrieved original
  and is unnecessary for coverage of any of the 56 IDs.
* **Unsigned file.** `pgp/messages/2014-01-fallen-behind-outguess-08.asc`
  returns `NO_SIGNATURE` and retains null date and identifier fields. It has no
  timeline row. A date in its filename is not substituted for missing evidence.
* **Excluded mirrors and line endings.** The replay excludes all 24 inventory
  paths under `krisyotam/` and `cijhho123/`, even if present locally. Eighteen
  have exact-byte representatives and six have representatives only after LF
  expansion to CRLF in memory. All 80 recorded content digests are represented.
  This byte recovery is separately labelled `CRLF`; it neither changes the
  archive nor changes a file's recorded `is_derived` value. A represented
  mirror path is never counted as directly verified.

These expected bad-signature and unsigned verdicts are retained observations,
not newly discovered disagreements. Likewise, descriptive filenames are not
date assertions to normalize: for example, the archived `2014-05-liber-primus-release.asc`
mirror label carries ID `FPjtqb5zyNAgftimJVfvuUF8wMU` with creation time
`2014-04-02T08:49:51Z`. The name and reported time remain separate.

## Method and machine-readable evidence

[chronology.py](chronology.py) pins the two input inventories by SHA-256 and
uses the existing replay's byte policy, isolated temporary keyring and strict
`gpgv` status parser. The expected full signer fingerprint is
`6D854CD7933322A601C3286D181F01E57A35090F`; a matching short key ID alone is
insufficient. The audit compares:

1. Every carrier's timeline fields with the inventory, joining by exact path
   and retaining source row indices, nulls, copy and derivation labels.
2. Reported UTC strings with Unix creation times; archived `SIG_ID` and
   `VALIDSIG` dates, identifiers and epochs with the inventory; and directly
   replayed valid metadata with both reports through that join.
3. Event IDs and carriers, timestamp/key folding of invalid copies,
   chronological ordering without ordering ties, all 55 gaps, summary counts
   and year/hour/weekday distributions.

[chronology.json](chronology.json) stores `files` with separate `inventory`,
`timeline` and `replay` objects for all 140 paths. Its `chronology` contains all
56 source events with direct witnesses, derived and invalid-folded carrier
lists, and coverage without repairs. `equal_timestamp_groups` and
`inter_signature_gaps` preserve the tie. `inputs` records input sizes and
SHA-256 values. `mismatches` is an empty array, not omitted; any comparison
disagreement is recorded with its location, field, reported value and expected
value rather than overwritten. Input or verifier failures stop the audit.

### Reproduce offline

From the repository root, with Python 3 and `gpgv` on `PATH`:

```sh
python -B -m unittest discover -s research/integrity -v
python -B -m unittest discover -s corpus/A-primary-artifacts/replay -v
python -B corpus/A-primary-artifacts/replay/check_signatures.py
python -B research/integrity/chronology.py
```

On a default Git for Windows installation, first use
`$env:Path = 'C:\Program Files\Git\usr\bin;' + $env:Path` in PowerShell.
The audit was checked with Python 3.14.5 and GnuPG 2.4.9 on Windows. All
23 integrity tests (including eight chronology controls) and five live replay
tests passed. The chronology controls plant altered dates, IDs, derivation
flags, missing rows, bad summaries/gaps and unrepresented mirrors; swapping
the tied events remains acceptable. Live replay tests separately check a
known valid signature, a changed letter and incorrect signer metadata.

A separate clean export of `corpus/A-primary-artifacts/` from
`079aa30aebe18285823b115a970ce4a0ef4c8970`, with the downstream chronology
checker, report and tests copied into the export, also passed all eight
chronology controls and the original signature replay. Fresh chronology
regeneration matched `chronology.json` byte for byte without local mirror
directories. No archived input was changed.

The final command checks the committed JSON against a fresh replay, byte for
byte. Use `--write` only to regenerate this downstream report; it does not
rewrite either original inventory. A written report containing mismatches
still causes a nonzero exit.

## Limits

A verified creation time is **signer-controlled metadata**, not an independent
publication timestamp, trusted clock reading or proof of the signer's identity.
Local-time strings in archived verifier diagnostics reflect the verifier's
timezone, not evidence of the signer's location. Retrieval dates, filename
dates and report-generation dates cannot fill these gaps. This audit establishes
consistency of the archived record within the stated replay coverage; it does
not establish when any message first became public.
