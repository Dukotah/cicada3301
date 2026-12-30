# M06 · Complete acquisition witnesses and path-parser correction

> **Submission compatibility note.** The historical comparison method and
> original M04 JSON/Markdown below are unchanged. The M04 collector and CLI
> now compare reports read-only; their former write side effects and retired
> orchestration callback are removed. Current independent reproduction uses
> [`research/maintenance/verify.py`](../maintenance/verify.py). Historical
> verification notes below are not claims that cipher workflows were rerun
> for this archival submission.

**December 30, 2026 — verified offline.** The new
[checker](acquisition_evidence.py), [evidence](acquisition-evidence.json) and
[26 regression tests](test_acquisition_evidence.py) preserve M04's recorded interpretation.
M04's payload result holds: **63/531 paths present, 61 exact, two different,
468 absent** in the pinned scope. Its log-path count needs a labelled method
correction: **585 complete log-only paths in eight trees**, not 610 truncated
tokens in nine. No original inventory or archived payload was rewritten,
fetched, extracted or executed.

## Question and registration

Can M04's acquisition claims be backed by complete, unambiguous,
root-isolated, reproducible path-level evidence? M06 was added to
[BACKLOG.md](../BACKLOG.md) before implementation or output. The later
whitespace-parser clarification was recorded there before corrected-path
output. This was an in-session backlog edit, not a pre-output Git/hash
commitment. This is an archival milestone, **not an armada round**, an independent
signature replay, a new cipher result or `CONTRACT COMPLETE`.

The committed [roadmap](../../docs/ARMADA-ROADMAP.md) already marks Round 53 /
C29 / G3 claimed. Round 61 / C37 waits for at least six filed Rounds 52–60;
none of those round folders are present at the starting revision. These are
local observations, not refreshed GitHub issue statuses. Neither lane was
claimed here.

## Inputs and code version

Starting revision: `4669a5377da0e56d3ec17bda285705ac2ead77e7`.
Archive scope: the **228 Lane A files** in M02-A's
`4821d6b4802f925e20faf60599cbf9d76670588c` snapshot, plus the pinned
`SHA256.jsonl` baseline and historical M04 `acquisition.json`: **230 inputs**.
The evidence lists every input's path, size and SHA-256, the starting revision,
and `code_sha256` for the exact checker bytes. It includes the archived
producer `_tools/grab.py`, inspected as text, not run.

Checker SHA-256:
`30933cf09d0932915b95881ff1675741d6d16055cd987d40d153ce575902e6f5`.
Evidence SHA-256 (3,104,915 bytes):
`a41d59de98f92623b518304a0961a745a35e425417722a217e817453efd7b911`.

M04's Git JSON is 125,974 LF bytes, SHA-256
`6398d1f565ff8242afe67f8313ecbc6b0645fb3ed41f4ad92f49cbb5b9dabf47`.
The existing Windows checkout instead has 129,709 CRLF bytes, SHA-256
`65fcf419ed2cb5713a38cc84b842ec45f6b578ff7ddf523c601cf5d82e5b5a41`.
Both representations are retained in the new evidence. **Only this downstream
generated JSON** permits exact CRLF checkout reversal: a separate stdout run
receipt labels the actually read representation and its raw fingerprint.
Mixed endings and changed content are rejected. Archived Lane A inputs remain
strict raw-byte matches; none receive this transport allowance.

## Method

1. Read the supplied root's baseline; check its fixed digest. Check all 228
   registered Lane A files against their baseline sizes and digests before
   joining claims. New/untracked paths outside that registered scope are
   ignored, not promoted into evidence. Read no archive from the runner's root
   when a separate `--root` is supplied.
2. Keep all 531 manifest rows in original order, with `manifest_index`,
   reported fields and separate observations. Response headers remain in the
   hash-pinned original at that index. Preserve dates, suspect/failed flags,
   derivation labels, HTTP classes, empty records and mismatches separately.
   An absent path is not filled from an equal-byte copy elsewhere.
3. Retain **all** exact-basename candidates for each `_sources.json` key.
   A unique basename is only a candidate, not independent provenance. Count
   URL comparisons only when both URLs exist at the same manifest path.
4. Retain every nonblank line of the 23 registered TSV/status-log files,
   without list or line-length caps. Each has input path, 1-based
   `str.splitlines()` line number and raw text. Keep retries, conflicting
   statuses, TSV notes, summaries, malformed rows and unparsed diagnostics.
   Invalid UTF-8 is explicitly labelled and its original line bytes stored as
   hex; the pinned original also preserves line terminators and blank lines.
5. Parse the **whole remainder** after status/HTTP/byte count as the status-log
   path. Keep M04's first-whitespace-token interpretation and counts in a
   separate historical object. Every changed row records both paths, the log
   row index, manifest index where applicable and exact TSV witnesses.
6. Reject duplicate JSON keys, duplicate/case-colliding manifest or baseline
   paths, traversal and links/reparse points before reading evidence. Historical
   nonportable names such as `ibotpeaches/messages/2013/<space>.asc` remain
   opaque lookup keys; they are never opened or created on Windows.

## Results

| Measure | Result |
| --- | ---: |
| Manifest rows / present payload paths | 531 / 63 |
| Exact / different / absent payloads | 61 / 2 / 468 |
| Source basename keys / unique candidates | 58 / 58 |
| Source candidates also in manifest / URL comparisons | **0 / 0** |
| TSV / status-ok / status-error lines | 1,316 / 682 / 612 |
| Unparsed / summary lines | 1,896 / 7 |
| All retained nonblank lines | 4,513 |
| Corrected distinct log paths / log-only paths | **1,116 / 585** |
| Historical first-token paths / log-only tokens | 1,141 / 610 |
| Status rows with space-truncated paths | **694** |
| Distinct complete paths in affected rows | **501** |
| Changed rows with exact complete-path TSV witnesses | **694 / 694** |
| Spurious first-token-only paths / corrected log-only trees | **25 / 8** |
| Manifest paths never logged / malformed TSV rows | 0 / 0 |
| Invalid-UTF-8 lines / unparsed lines longer than 160 characters | 1 / 13 |

### The log-path correction

M04's `LOG_ROW_RE` ends the path with `\S+`. For example, line 1 of
`_logs/batch_cijhho.log` records
`cijhho123/2012/MIDI puzzle/Cicada 3301 Puzzles.txt`; M04 kept only
`cijhho123/2012/MIDI`. The TSV already records the complete name. The producer
[`grab.py` lines 93–101](../../corpus/A-primary-artifacts/_tools/grab.py)
prints `{dest}` at the end of the status line, so the remaining text belongs
to the path, not an extra field. The planted regression first failed with
**one witness instead of two**, then passed after the fix.

The complete paths were already represented in TSVs. Truncation added 25
spurious path tokens rather than revealing extra payloads. All 13 supposedly
log-only `cijhho123/` entries disappear as truncated tokens, explaining the
ninth-tree count. The corrected eight-tree counts are:

| Tree | Complete log-only paths |
| --- | ---: |
| `0x676f64_Cicada-3301` | 18 |
| `2017-1711141131131` | 33 |
| `2018-842659713` | 4 |
| `BHQST_3301` | 83 |
| `Hadyn_cicada` | 61 |
| `krisyotam` | 341 |
| `micheloosterhof_cicada-2016` | 3 |
| `scream314_cicada3301` | 42 |

### Evidence missing from the historical report, not from its inputs

| Historical M04 list | Total under M04's method | Stored | Omitted |
| --- | ---: | ---: | ---: |
| Fetch-only sample | 468 | 100 | 368 |
| Log-only-token sample | 610 | 100 | 510 |
| Error rows | 612 | 300 | **312** |
| Unparsed-line sample | 1,896 | 50 | **1,846** |

M06 keeps all these rows and witnesses, without modifying M04. Thirteen
unparsed lines also exceeded M04's 160-character truncation. The one invalid
UTF-8 line is `_logs/bulk_fandom.log:713`; its lossless hex is checked against
the pinned original. M04's `_sources.json` result of zero URL mismatches had
**zero comparisons**, not 58 agreements. There are no actual basename
ambiguities in this pinned snapshot; ambiguity handling is a planted control,
not a newly discovered archive conflict.

### Empty/error payloads and unchanged disagreements

The two exact-path byte differences remain
`2016-2017/ia_troll-or-real-cicada.mp4` and
`2016-2017/pastebin_yEiTHhvF.txt`, with both recorded and observed fingerprints.
The MP4 manifest record is explicitly HTTP 500 / 170 bytes / suspect, not a
verified substantive video. Three other records are HTTP `000`, zero bytes,
failed, with null digests and no committed payload: the `207.noext` path and
the two literal `<space>.asc` / `<data-blob>.asc` names. No present manifest
payload is empty. A zero-length failed record is not an observed empty file.
Likewise, `!!` records the producer's failed/suspect flag, not necessarily an
HTTP error. HTTP 200 and nonzero length alone do not establish substantive or
authentic content.

## Original-checkpoint verification and negative results

- **49 integrity tests pass**, including 26 M06 tests. They cover same-size
  mutation, loss, baseline/report drift, all basename candidates, duplicate
  paths/keys, traversal, nonportable recorded names, links/reparse points,
  root isolation, scope additions, retries, empty/error separation, uncapped
  lists, long lines, invalid UTF-8, missing URLs, CRLF receipts, whitespace
  paths and output protection. Recorded-data gates check all 694 TSV witnesses,
  the corrected and historical counts, and byte-for-byte report regeneration.
- The original checkpoint notes reported six known-page regression checks.
  They were not rerun for this archival submission and are outside its
  verification scope; no cipher instrument or search is changed here.
- A separate Git export of the starting revision's Lane A files, baseline and
  M04 JSON, with only the new M06 checker/tests/report copied in, passed all
  26 M06 tests. Fresh report regeneration was **byte-identical** to the checkout
  despite the different M04 LF/CRLF transports. The combined check took
  3.497 seconds on this Windows/Python 3.14.5 run; timing is not in the JSON.
- The initial export check failed because the first M06 draft pinned the
  checkout's CRLF M04 bytes instead of Git's LF bytes.
  The final explicit transport policy fixes that portability defect without
  normalizing any archived evidence or rewriting M04.
- All eleven historical M04 headline comparisons reproduce **under M04's own
  path interpretation**. This is not endorsement of the corrected-away 610
  count. No new payload was recovered, no digest disagreement was resolved,
  no URL agreement was established and no publication date was inferred.

## Reproduce offline

From the repository root:

```sh
python -B research/integrity/acquisition_evidence.py
python -B -m unittest discover -s research/integrity
python -B -m research.maintenance.verify --export-check
```

The default checker only reads and compares. To create a **new** downstream
copy, use `--write NEW_FILE`; an existing destination or a destination under
an original-evidence root is refused. `--root EXPORT` reads both the archive
and pinned baseline/M04 JSON from that root, not the runner's checkout.

For an independent clean export after this milestone is committed, PowerShell:

```powershell
$export = Join-Path "$env:LOCALAPPDATA\Temp\opencode" ('m06-' + [guid]::NewGuid())
New-Item -ItemType Directory -Path $export
git archive -o "$export\input.tar" HEAD -- corpus/A-primary-artifacts research/integrity
python -B -c "import tarfile; t=tarfile.open(r'$export\input.tar'); t.extractall(r'$export', filter='data'); t.close()"
Push-Location $export
python -B research/integrity/acquisition_evidence.py --write fresh.json
python -B -m unittest research.integrity.test_acquisition_evidence
python -B -c "from pathlib import Path; assert Path('fresh.json').read_bytes() == Path('research/integrity/acquisition-evidence.json').read_bytes()"
Pop-Location
```

Only the locally created **Git export** is unpacked, not any downloaded
archive payload. No network, GnuPG or optional Python package is required.
The JSON is ASCII with LF terminators and has no wall-clock fields.

## Limits and handoff

This is complete evidence for the stated **manifest/TSV/status-log joins**,
not a semantic interpretation of every diagnostic line. Unparsed lines,
secondary CDX claims and M04's forensics/signature joins are not newly
adjudicated. New files outside the pinned scope, absent downloads, external
publication evidence and local history not used by this experiment remain
out of scope. Inputs must be quiescent: pre-open path checks are not a sandbox
against a concurrent filesystem attacker. The chosen root and its ancestors
must be trusted.

M04 and M05 remain available under their original filenames. Start with
[STATUS.md](../STATUS.md) and [BACKLOG.md](../BACKLOG.md) for a newly registered
archival question; do not rerun completed milestones or take a locally claimed
armada lane merely because its remote issue was not refreshed.
