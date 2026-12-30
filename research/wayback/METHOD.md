# M09 evidence and reproduction

[Findings and inventory](report.md) · [Machine-readable evidence](report.json) ·
[Historical reconciliation](LANE-D.md) · [PR text](PR.md)

The [registration](PREREG.md) was committed as `d172f04` on top of
`b5880fb` before acquisition. The comparator uses the published counts and
fingerprints from [issue #93](https://github.com/Dukotah/cicada3301/issues/93)
and [the maintainer's response](https://github.com/Dukotah/cicada3301/issues/93#issuecomment-8203015001).
The [issue evidence](issue93.json) records the public API URLs, retrieval times,
response and body fingerprints, and relevant line-numbered excerpts. It is a
selection, not a mirror of the full responses. The issue, its one comment and
the [timeline](https://github.com/Dukotah/cicada3301/issues/93/timeline)
were reviewed on 2026-12-30 UTC. The referenced correction is at `b5880fb`.
No table or complete list of 23 identifiers was attached at review time. The independent
panel's source lines are in `source.panel_sources` in [report.json](report.json).
The verifier re-extracts the 21 eligible labels from the named summaries and
Second Chance, excluding SMS4TOR, and the two additions from the Part 5 list
(lines 12648–12665, an unmarked occurrence suffices). It requires exact set
equality with the registration before reporting. Inclusion is not attribution.

## Verify the snapshot offline

From the repository root, Python 3.12+ standard library:

```sh
python -B -m research.wayback.audit
python -B -m unittest research.wayback.test_audit -q
python -B -m unittest discover -s research/integrity -q
python -B -m research.integrity.inventory
```

The first command regenerates JSON and Markdown in memory, compares bytes and
prints both SHA-256 values. It never refreshes a URL. The last command verifies
the original archive roots. All new evidence lives here so that their independent
baseline still applies. The M04–M08 branch ([#94](https://github.com/Dukotah/cicada3301/pull/94))
is not a dependency.

To repeat against a **clean checkout** from this branch, use new, unused paths:

```sh
git worktree add --detach ../m09-check HEAD
cd ../m09-check
python -B -m research.wayback.audit
python -B -m research.wayback.audit --write ../m09-check.json
python -B -c "from pathlib import Path as P; import sys; sys.exit(any(P('research/wayback/report'+s).read_bytes() != P('../m09-check'+s).read_bytes() for s in ('.json','.md')))"
python -B -m unittest research.wayback.test_audit -q
python -B -m unittest discover -s research/integrity -q
python -B -m research.integrity.inventory
git status --short
```

For the existing archival regressions, use the script paths on this base.
History needs a complete local Git graph. The signature checks use `gpgv`
on PATH (Git for Windows includes it under `usr/bin`). The verifier's one
expected invalid and one expected unsigned record are documented in the
[Lane A replay](../../corpus/A-primary-artifacts/replay/README.md).

```sh
python -B research/integrity/reconcile.py
python -B research/integrity/history.py
python -B -m unittest discover -s corpus/A-primary-artifacts/replay -q
python -B corpus/A-primary-artifacts/replay/check_signatures.py
```

For `research.wayback.audit`, `--root DIR` reads all evidence from a supplied
checkout or export. `--write` requires a new `.json` and sibling `.md` outside
the input and runner trees. Use quiescent trees and trusted root ancestors.
The read checks reject links and reparse points
within a tree, not concurrent filesystem mutation. The checker pins the
original [baseline](../integrity/SHA256.jsonl), registration, auxiliary
sources and acquisition logs, verifies the recorded size/SHA-256 of each
object and includes input and implementation hashes. It never opens a
historical manifest path to obtain missing bytes. JSON is sorted ASCII/LF,
Markdown UTF-8/LF, with acquisition times from receipts, not the verifier's
clock. Verify against a trusted commit. Local hashes cannot attest to the
remote server's history or detect simultaneous replacement of verifier and evidence.

## Verification results

On 2026-12-30 UTC, the working tree and a fresh detached checkout of the
evidence commit `ec49f9e6e1b034035b0de77e60a469870d8fcb12` passed the checks
above on Windows with Python 3.14.5 and `gpgv` 2.4.9. The separate `--write`
outputs matched both checkouts and the Git blobs byte for byte. The detached
checkout was clean after verification.

| Report | Bytes | SHA-256 |
|---|---:|---|
| [JSON](report.json) | 867,426 | `3c816148570746e92b981663e122013dfb863bb9097a270f37fdcd03edd71a5d` |
| [Markdown](report.md) | 9,378 | `f121bb4a92d279f7f2443bb29cdd969770ddb34d94fd39ee3aa533a3d21c41ec` |

- **44 tests passed per checkout:** 24 [M09 controls](test_audit.py), 15
  integrity tests and five Lane A replay tests. The M09 controls include
  wrong timestamps and bytes, failed versus empty listings, duplicate rows,
  conflicting claims, tampering, unsafe paths and independent row reconstruction.
- The baseline verified **1,715 files**, 1,170 distinct contents and
  113,123,301 bytes. Historical reconciliation reproduced its recorded gaps.
  The history check covered 409 commits, 8,271 blobs and 1,330 source records.
- The existing Lane A replay reproduced **56/56 valid signature IDs** without
  relying on the repaired copy, and 80 distinct recorded hashes. The expected
  bad signature and unsigned file retained their recorded outcomes. This
  regression check concerns Lane A only; it does not authenticate the replays.

Separately, the UTF-8 body hashes and all seven excerpts in [issue93.json](issue93.json)
matched the public GitHub issue and maintainer comment at verification time.
That source check is independent of the offline commands above.

## Acquisition checkpoint and pins

All acquisition times below are UTC on 2026-12-30. The original `pass2`
process (PID 1800) was observed through exit **0** at 16:40:47. Its 241
receipts already included five prior batches. It had attempted all 207 CDX
hosts, with 131 HTTP 200s and **76 outstanding**. [handoff.json](handoff.json)
records the exit observation and hashes of exact receipt ranges. To recover
the `pass2` log, take primary lines 5–245 inclusive, keeping the final LF.
The process observation is historical; the verifier checks the slices and
recomputes the coverage, not the process exit itself.

The resumed run copied those 241 lines and the four earlier Python failures
once. Lines 246–344 record **99** further attempts against only the 76
outstanding hosts: 76 successes, 21 HTTP 503 and two 504. No previously
successful request was reissued. All 210 primary request keys had an outcome
by 17:00:43. The 19 supplemental keys completed by 17:20:45. These logs
retain failures even when a retry later succeeded. Ordering is receipt order,
not necessarily start or finish order across concurrent workers.

| Evidence log | Attempts | Stored objects in its directory | SHA-256 of log |
|---|---:|---:|---|
| `raw/requests.jsonl` | 344 | 27 | `00200a824ee2c9963cb8d93b3cedd5dc784ad9ca7260fc5166bc44ab6aefc21f` |
| `supplemental/requests.jsonl` | 27 | 21 | `bc7db258d2636653beb26beb1eafb0b5188f2f708ebb2d332083cfa3398b3975` |
| `catalog/catalog.jsonl` | 2 | 2 | `b728b26d76c0d5fa96c80c7f4c93f2cdc97fea9bbc725f59d14d72e65c20d40f` |

## Evidence map

- [Primary receipts](raw/requests.jsonl): one JSON line per attempt, including
  retries. `key` is the CDX query host or replay request token. `url` is the
  requested and checked effective archive URL. UTC start/end use the collector
  clock; response `Date`, `Memento-Datetime` and `X-Archive-Orig-*` are separate
  observations. A null status is a transport failure (curl 28 = timeout,
  35 = TLS connection error, 56 = receive error), not
  an empty response. HTTP errors retain their bodies. The HTTP entity bytes,
  after transport framing, are `raw/objects/<sha256>.bin`, including the empty
  redirect. Equal bytes share a file, not an observation. No decoding, newline
  conversion, HTML rewriting or gateway stripping. Only selected response
  headers are stored; these are not full HTTP exchanges or raw WARC records.
  The first four rows are Python TLS failures without HTTP responses. These
  and later failures never contribute captures. Preliminary connectivity
  checks outside the collector (including a throttled HEAD and an exploratory
  replay) are not counted as acquisition receipts.
- [Public catalog receipts](catalog/catalog.jsonl): the two `archive.org/metadata/…/files`
  JSON responses are `catalog/<key>.bin`. Match the exact `item/filename`
  from `X-Archive-Src` against every `result` record. `private: "true"` applies
  to the referenced WARC, not to the public file listing. WARC sizes and hashes
  are catalog claims only. No WARC was accessed. This additional cross-check
  was added after seeing the replay headers.
- [Supplemental Wayback receipts](supplemental/requests.jsonl): same convention
  under `supplemental/objects/`. Both time maps (lines 1, 11) match the primary
  responses byte-for-byte (lines 8, 341). Line 2 is the earlier 503. The
  other checks use **only CDX metadata**: five exact-second conflict queries,
  four two-row offset controls, four 3,001-row prefixes and four `limit=-1`
  tail checks ending at the saved query times. The latter two checks were
  added after the offset result. `to=` filters capture time, not index age.
  These are separately logged, post-registration comparisons of views of
  the same archive. They do not add rows to the registered inventory.
- `report.json` → `queries[host]` gives the corresponding **one-based**
  receipt lines, successful response line when present, Lane D target name
  (`corpus/D-archives/cdx/<target>.json`), query log witnesses and any Round 43
  source path. `captures` is the union by exact `(timestamp, original)`;
  `current`, `lane_d` and `round43` preserve every occurrence. `row` is the
  **one-based data row**, also the JSON array index after the header at zero.
  `line` is one-based; `index` and `*_indices` are zero-based array positions.
  `timeline_indices` refer to `TIMELINE.json[original].captures`. `job_indices`
  refer to `fetchjobs.json`; per-capture `fetches` and `failures` cite `manifest.jsonl`
  and `logs/fetch_fail.jsonl`. `catalog` in a **historical fetch** refers to
  Lane D `MANIFEST.json.files`, distinct from the public IA catalog above.

## Comparison rules

The CDX requests use `matchType=host`, no wildcard, no collapse, no date or
status filter. A compact retry also used the endpoint defaults for the limit
and continuation. Count successful, structurally valid listings only, once per
host. Reject continuations, invalid data, differing successful responses to
one query, unexpected hosts and results reaching the 5,000-row guard. Preserve
`www.` in originals when returned under the same host query. Keep non-200s,
revisits and `-` markers. A missing digest does not contribute a distinct
token. Equal tokens are not counted as verified equal bodies. Compare the
recovered bodies with issue SHA-256 values and, separately, with the CDX
Base32 SHA-1 tokens. Only `id_` HTTP 200, exact original link, exact Memento
time, identity encoding and matching size/SHA-256 qualify as exact recoveries.

Use exact original text including scheme, case, port and slash. Full CDX
row comparison uses **multiplicity**: two equal rows vs one equal row means
one match and one excess row, not another new key. Tied keys with different
claims retain all values. `length` describes the archive record, not payload
length. The historical [Lane D collector](../../corpus/D-archives/cdxwalk2.py)
requested `matchType=domain&collapse=digest`; the [Round 43 collector](../../liber-primus/analysis/round43/F5-stored/cdx_fetch.sh)
used `collapse=urlkey`. For comparison, keep the first row of each **consecutive**
equal-token run in current response order. Exact reproduction of a saved view
is evidence of a selection effect; differences are not necessarily changes
to the archive. A host outside Lane D's queries is a separate coverage class.
Only the registered overlap enters the shared comparison. The six Round 43
listings include five supplementary controls beyond the registered focal one.
`inventory.breakdown` reports the full panel by suffix, by identifier and
by wiki source. This last split is a **post-acquisition diagnostic** of panel
sensitivity, not a replacement panel or a way of selecting the reported total.
Digest sets can overlap across groups; do not add their cardinalities.
See the [CDX API](https://github.com/internetarchive/wayback/blob/master/wayback-cdx-server/README.md)
for the definition of adjacent collapse, limits and matching, and the
[Internet Archive field guide](https://archive.org/developers/tutorial-compare-snapshot-wayback.html)
for record length and revisit status. The returned data, rather than the
documented semantics alone, determine the offset result.

`lane_d` also reconciles all saved CDX rows with the timeline as a multiset
of original URL, timestamp, MIME, status, digest and length. The timeline
does not carry `urlkey`. The acquisition comparison retains the original
producer's request keys even when a redirect may have changed its final
response. Current redirects are direct observations, not a transcript of
the historical collector. Fingerprint matches to error pages and empty
responses must not be treated as recovery of the named resources.

## Optional new observation

Only the explicit acquisition command below uses the network (curl 7.83+):

```sh
python -B -m research.wayback.acquire ../m09-new
python -B -m research.wayback.audit --fresh ../m09-new --write ../m09-new.json
```

Use `--only 20140107193916 20140107140333 20140107125633` on `acquire` for
the replay checks alone. After a partial run, `python -B -m research.wayback.acquire ../m09-resumed --after ../m09-new`
copies the checked receipts and objects into a new directory and requests
outstanding hosts. Supply only the latest cumulative directory. The default
is one additional attempt per outstanding transient failure. `--max-attempts 6`
sets the total per key including history; six is the hard ceiling. `--supplemental`
selects the 19 separate controls and needs a separate destination and history.
The resumed collector defaults to serial requests, allows at most two workers,
spaces starts by 2.5 seconds, backs off per key (15, 30, 60, 120, 180 seconds),
backs off globally on consecutive service errors, respects `Retry-After` and
stops on long deferrals, denials or persistent errors. The primary resume used
two workers and a ceiling of six; no primary key needed more than five attempts.
It only contacts `web.archive.org` and never
follows redirects. The registered identifiers appear as archive parameters.
The first Python TLS client failed certificate verification before receiving
HTTP responses; acquisition used system curl with certificate checking enabled.
Early retries adjusted pacing, ordering and timeout (45 to 75 seconds).
The stored logs preserve the actual requests, not a simulated rerun of those
settings. The comparator for a fresh run still uses the pinned historical,
supplemental and catalog evidence. A new archive observation may differ from
this snapshot. To check the supplemental public metadata separately, GET the
URLs in those receipts without redirects and compare the raw bytes and source
fields. A live observation is never a requirement for offline verification.
