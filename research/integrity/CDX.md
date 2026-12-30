# M07 · Saved CDX capture-index provenance

**December 30, 2026 — verified offline.** Across 15 saved capture-index files,
the new [checker](cdx.py) retains **1,261 records** and joins acquisition
references without normalizing their original URLs. **48 of 52 distinct
requested captures** have exact timestamp + URL witnesses. Four requests lack
witnesses in this saved subset. Two unrequested timestamp/URL keys each have
different digest claims; both rows are preserved. These are secondary-index
observations, **not payload authentication or publication dates**.

[Evidence JSON](cdx.json) · [Registration](CDX-PREREG.md) ·
[Tests](test_cdx.py) · [Backlog](../BACKLOG.md)

## Question, routing and prior record

Which recorded acquisition references have exact capture-index witnesses,
and which have only other-capture witnesses or none? What does each witness
claim, without confusing a recorded capture with a successful local fetch?

M01–M06 were complete at starting revision
`f8a51d2a284dee354817bdf280ef37243e89e3e8`, on clean local `master`.
M04 counted CDX rows and hosts only; [M06's limits](ACQUISITION-EVIDENCE.md#limits-and-handoff)
explicitly left their adjudication open. The M07 backlog entry and
`CDX-PREREG.md` were committed **before implementation/output** in
`b20da884a2afc67710c886b0b21ce5c4e73a4fa3`. That immutable registration was
not rewritten after results. No completed milestone was rerun as new research.

Both the committed [roadmap](../../docs/ARMADA-ROADMAP.md) and
[challenge list](../../CHALLENGES.md) were checked first. G3 is locally marked
claimed; Round 61 requires at least six filed Rounds 52–60, whose round folders
are absent from the starting commit. Those are **local recorded statuses**,
not refreshed remote issue claims. M07 extends the archival backlog; it does
not claim an armada lane or `CONTRACT COMPLETE`.

## Inputs and versions

The **29 inputs** are the existing SHA-256 baseline, the fixed registration,
the original Lane A manifest, 15 `_logs/cdx_*.txt` files and 11 `_logs/*.tsv`
files. Input paths, raw byte counts and digests are listed in the JSON. All
archive inputs must match the M02-A
`4821d6b4802f925e20faf60599cbf9d76670588c` scope exactly. Additions outside
that scope are ignored, not substituted. No original inventory is regenerated.

| Version pin | SHA-256 |
| --- | --- |
| M02-A baseline | `fcbaa4458a34cda771ad493f2150bab8bd2a6e6e382a75328a3836d6c5d16311` |
| Immutable M07 registration | `de3b6a3a0758c67fa2ab381b065599beca9d96025baf76cfc06adcf2d73110a8` |
| Unchanged M06 helper | `30933cf09d0932915b95881ff1675741d6d16055cd987d40d153ce575902e6f5` |
| M07 checker, 15,010 bytes | `72aed1fdc34f3917393e1dff523b183b3f523f076021d8fd2470190f039c906a` |
| M07 evidence, 3,543,897 bytes | `cac9ed4f870e7557b0da487b26251acc3058662b7ad56972103fdf89554404f1` |

Only M06's pinned input/path/serialization helpers are reused; its acquisition
experiment is not rerun by this checker. The helper's version is checked
explicitly. No payload is opened, downloaded, extracted or executed. Raw
archive bytes are not line-ending-normalized.

## Fixed methodology

1. Verify every selected input before parsing. Input paths come from the
   pinned preservation baseline, not URLs or paths named inside secondary
   records. Reject links/reparse points, traversal, duplicate JSON keys and
   duplicate/case-colliding baseline or manifest paths. All evidence comes
   from the supplied `--root`, not a second checkout.
2. Retain every nonblank physical CDX line with its input, 1-based line
   number, raw text and all six tokens: timestamp, original URL, MIME, HTTP
   status, digest and CDX length. Preserve undecodable lines with lossless
   hex. Validate Gregorian timestamp and field shapes; malformed records
   stay visible but cannot support a join. `-` means missing, not success or
   zero. CDX length remains a decimal **string**, not a local payload size.
3. Retain both URL fields for all 531 manifest rows, including missing values,
   and all 1,316 TSV rows with their full fields and notes. Manifest references
   preserve acquisition date, HTTP status, size/digest and derivation/error
   labels separately. Every reference identifies its original row/field or
   line; they are not deduplicated as independent evidence.
4. Recognize explicit 14-digit Wayback capture wrappers and preserve their
   modifier and original-URL substring. Join only by **exact timestamp and
   exact original URL text**. No case folding, scheme equivalence, URL decoding,
   port/slash removal, digest-based substitution or nearest-capture selection.
   Same-original-URL captures at other timestamps are listed separately.
5. Retain every tied/duplicate capture, including different metadata at the
   same timestamp and URL. The `conflicting_claims` flag means the stored
   MIME/status/digest/length tuples differ; it does not establish which is
   correct or that either is fraudulent. Keep revisits, redirects and HTTP
   errors distinct from ordinary 2xx records.

There were no deviations from the committed registration. Recorded-data
regressions were added after observing results and are labelled tests of the
published report, not independent advance predictions.

## Results

| Measure | Result |
| --- | ---: |
| Saved CDX files / records | 15 / 1,261 |
| Structurally eligible / malformed records | 1,261 / 0 |
| Ordinary 2xx / redirects / HTTP errors / revisits | 806 / 227 / 185 / 43 |
| Missing CDX digest / length tokens | 0 / 0 |
| Duplicate timestamp/URL keys / keys with different metadata | 2 / 2 |
| Original manifest rows / TSV rows | 531 / 1,316 |
| Retained URL-field references | 2,378 |
| Explicit capture references / non-Wayback / missing URLs | 82 / 2,294 / 2 |
| Exact capture-reference joins / unmatched references | 78 / 4 |
| Distinct requested captures / exact-witness captures | **52 / 48** |
| Requests with only other-timestamp witnesses | 0 |
| Unsupported capture wrappers / invalid-UTF-8 lines | 0 / 0 |

The 78 exact joins are **15 manifest source URLs + 15 manifest effective URLs
+ 48 TSV URLs**. They are not 78 independent captures. All their exact index
witnesses are ordinary 2xx records. All 82 references use the `id_` modifier;
modifier handling for other wrapper forms is a planted control, not an
observed additional payload class.

### Four requests without a saved-index witness

All four occur in `corpus/A-primary-artifacts/_logs/batch_deadweb.tsv` and
request original URLs under `http://842659713.xyz/`:

| TSV line | Capture token | Original path |
| --- | --- | --- |
| 34 | `20181126000900` | `/beauty.mp3` |
| 35 | `20181126000852` | `/` |
| 36 | `20181128083823` | `/e.v.e.r.y.w.h.e.r.e/` |
| 37 | `20181128081327` | `/together/` |

None has a same-original-URL witness at another timestamp in these 15 files
either. This establishes **no saved-index corroboration here**, not absence
from the historical Wayback Machine or proof that an acquisition failed.
The requests and their original notes remain intact. No remote check was made.

### Two duplicate keys with different stored digests

`_logs/cdx_1711141131131.xyz.txt:575–578` contains two rows each for
`http://ww25.cpanel.1711141131131.xyz/` and
`https://ww25.cpanel.1711141131131.xyz/`, all at capture token
`20240925045528`:

| Lines | Original scheme | Digest tokens | CDX length tokens |
| --- | --- | --- | --- |
| 575, 576 | HTTP | `32GJMEXXLJFZALFESTJ6PLMZQF5E5GR4`, `GFWJ42YIMDNK4CU255FRB4FW2XBDGC4Q` | `1403`, `1397` |
| 577, 578 | HTTPS | `23LGOVSYRSCLY7CSUF3L623AVHH6QFQI`, `WAWUWBN4XSOKFCYP5OHXBDNEQEVYNP4P` | `1390`, `1390` |

All four are recorded as HTTP 200. **Neither key is requested by an in-scope
acquisition reference.** No row was discarded or chosen as the definitive
capture, and the HTTP/HTTPS keys remain distinct. These 2024 secondary-index
records do not establish a contradiction in a signed Cicada artifact.

### An index witness does not repair a failed fetch

Manifest row 11 requests capture `20150818174704` of
`http://1033adacic.cf/207`, with the destination
`2015-1033/1033adacic.cf_207.noext`. The exact saved record is
`_logs/cdx_1033adacic.cf.txt:11`, reporting `audio/mpeg`, HTTP 200, digest token
`L7OXTGGOOJ3M4ZQWYGILEPCJENFLTGXJ`, CDX length `765228`.

The acquisition record nonetheless remains **HTTP `000`, failed, zero
reported bytes, null digest**, retrieved `2026-08-19T22:19:44Z`. Its equal-digest
`207.mp3` index entry is not substituted. The new audit does not recover,
reclassify or authenticate either payload. A capture time, replay retrieval
time and public release time are different claims.

## Original-checkpoint verification and negative findings

- **82 integrity tests passed**, including **33 M07 tests**. The first 21
  planted tests passed before the first live corpus run. Coverage includes
  exact/no/other-time joins, URL case/scheme/encoding/port/slash/query handling,
  duplicate and tied records, conflicting digests, errors/revisits, malformed
  tokens/dates, missing URLs, invalid UTF-8, long lines/large decimal fields,
  uncapped lists, mutation/loss, pinned versions, traversal/links, root
  isolation, read-only comparison and output protection. Recorded-data gates
  compare every CDX/TSV line and manifest reference against its pinned input,
  independently enumerate join lists, and replay the report byte for byte.
- The original checkpoint notes reported six known-page checks. They were not
  rerun for this archival submission and are outside its verification scope.
  No cipher instrument or search is changed here.
- The M02-A baseline still verifies **1,715 files, 1,170 distinct contents,
  113,123,301 bytes**. No archive file or M01–M06 report was edited.
- A separate Git export of registration revision `b20da88`, with only the new
  M07 checker, tests and JSON copied in, passed all 33 M07 tests. Fresh
  regeneration was **byte-identical** to the checkout report. Export plus
  checks took 3.437 seconds on Windows/Python 3.14.5; timing is not in the JSON.
- No malformed live index row, undecodable input line, unsupported wrapper,
  or other-time-only request was observed. Those behaviours are validated by
  planted controls, not represented as findings in the archive.
- Four requests remain uncorroborated by this saved subset; two conflicting
  keys remain unresolved; no downloaded payload was recovered; neither
  existing manifest digest mismatch was resolved. No stronger authenticity
  or publication-date conclusion follows.

## Reproduce offline

From the repository root:

```sh
python -B research/integrity/cdx.py
python -B -m unittest discover -s research/integrity
python -B research/integrity/inventory.py
python -B -m research.maintenance.verify --export-check
```

The default checker reads and compares only. `--write NEW_FILE` creates a
**new**, never-overwritten report outside original-evidence roots.
`--root EXPORT` reads evidence and registration from that root; the pinned
helper is the one alongside the executing checker. No network, GnuPG or
third-party Python package is required.

Clean export after committing the result, PowerShell:

```powershell
$export = Join-Path "$env:LOCALAPPDATA\Temp\opencode" ('m07-' + [guid]::NewGuid())
New-Item -ItemType Directory -Path $export
git archive -o "$export\input.tar" HEAD -- corpus/A-primary-artifacts research/integrity
python -B -c "import tarfile; t=tarfile.open(r'$export\input.tar'); t.extractall(r'$export', filter='data'); t.close()"
Push-Location $export
python -B research/integrity/cdx.py --write fresh-cdx.json
python -B -m unittest research.integrity.test_cdx
python -B -c "from pathlib import Path; assert Path('fresh-cdx.json').read_bytes() == Path('research/integrity/cdx.json').read_bytes()"
Pop-Location
```

This unpacks only a newly created local Git export, **not a downloaded
archive payload**. JSON is deterministic ASCII/LF with no wall-clock fields.

## Limits and remaining backlog

These are unauthenticated, potentially incomplete secondary indexes; their
digest tokens are not compared with missing or present payload bytes. The
audit neither evaluates the underlying CDX service nor reconstructs a WARC
record. URL identity deliberately remains strict even where redirects or
normalization might connect resources. Every reference is a recorded request
or manifest claim, not an independent witness to a publication date.

The code validates the selected root and its relative paths before opening;
it is not a sandbox against concurrent filesystem mutation. Use quiescent
inputs and trusted root ancestors. Archived programs are never executed.

**Next archival question (M08, queued only):** complete path/digest witnesses
for the G-forensics target-register join, still only summarized by M04 and
explicitly excluded by M06. This is hash/path provenance only, not image
inspection, steganography or cipher work. Register its exact experiment before
implementation. G3 remains locally claimed; Round 61 remains dependency-gated.
No remote claim status was refreshed, no new lane was claimed and nothing
was pushed. See [STATUS.md](../STATUS.md) and [BACKLOG.md](../BACKLOG.md).
