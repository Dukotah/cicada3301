# Historical evidence and provenance

## M02-B · December 27, 2026

**The primary acquisition inventory has 412 distinct recorded SHA-256 values.
The checked files reproduce 82 of them.** Of those, 73 have a raw byte match
and nine more require LF expansion. This leaves 330 without a match in the
checked population. The earlier [signature replay](../../corpus/A-primary-artifacts/replay/README.md)
covers a different set of 80 digests. All 80 reproduce here too.

The [registered comparison](../BACKLOG.md) uses the same Git export as the
[preservation baseline](README.md), `4821d6b4802f925e20faf60599cbf9d76670588c`.
The question is whether the recorded byte counts and hashes can be reproduced
offline. Evidence of a later change or an earlier version needs a history check.

### Outcomes by source record

| Source and array | Rows | Exact | CRLF | Different | Missing | Other | Missing with raw / CRLF copy |
|---|---:|---:|---:|---:|---:|---:|---:|
| [A](../../corpus/A-primary-artifacts/MANIFEST.json) · items | 531 | 61 | 2 | 0 | 465 | 3 | 20 / 11 |
| [A-sign](../../corpus/A-primary-artifacts/SIGNATURES.json) · messages | 140 | 110 | 6 | 0 | 24 | 0 | 18 / 6 |
| [B](../../corpus/B-liber-primus/MANIFEST.json) · fetched | 34 | 27 | 2 | 0 | 5 | 0 | 0 / 0 |
| B-derived · derived_in_repo | 6 | 2 | 3 | 1 | 0 | 0 | 0 / 0 |
| [C](../../corpus/C-community/MANIFEST.json) · files | 465 | 458 | 5 | 2 | 0 | 0 | 0 / 0 |
| [D](../../corpus/D-archives/MANIFEST.json) · files | 767 | 507 | 22 | 0 | 238 | 0 | 4 / 0 |
| [F](../../corpus/F-press-academic/MANIFEST.json) · files | 53 | 8 | 4 | 1 | 40 | 0 | 0 / 0 |
| [G](../../corpus/G-forensics/TARGETS.json) · top-level array | 486 | 4 | 13 | 0 | 469 | 0 | 138 / 0 |
| [H](../../corpus/H-branch-recovery/RECOVERED.json) · files | 101 | 101 | 0 | 0 | 0 | 0 | 0 / 0 |
| [capsule](../../liber-primus/handoff/capsule/MANIFEST.json) · items | 104 | 15 | 3 | 1 | 84 | 1 | 1 / 0 |
| **Total** | **2,687** | **1,293** | **60** | **5** | **1,325** | **4** | **181 / 17** |

The copy column is a subset of missing rows. The 2,683 file records cover
2,560 distinct paths and 1,672 distinct expected digests. No shared path has
conflicting expected digests. Across all sources 868 digests have raw matches,
57 more have CRLF matches, and 747 remain unrepresented under these rules.
The combined A and A-sign records cover 424 distinct digests, 94 reproduced.
Repeated references to one file do not constitute independent corroboration.

### What the records establish

* **A** includes 447 missing paths under `cijhho123/`. The three `000`
  retrievals recorded no digest. The suspect HTTP 500 response named
  `2016-2017/ia_troll-or-real-cicada.mp4` reproduces at 170 bytes after
  expansion. This verifies the recorded response bytes only. Among A's 31
  missing paths with alternate evidence, the first matching copies are in A
  (17), C (3) and D (11). A's `2014/ia_onion5_data.mp3` matches the bytes of
  `2014/signed_interconnectedness_decoded.bin`. Names alone cannot identify the
  original publisher or the direction of copying.
* **C, D and F** explicitly label 80, 426 and 13 rows `UNRECORDED`. Even an
  exact match leaves those origins unknown. A recorded source or timestamp
  describes the collector's metadata. It cannot independently date publication.
  The [original inventory](../../corpus/INVENTORY.md) and [gap notes](../../corpus/GAPS.md)
  describe the historical collection. The [project provenance](../../PROVENANCE.md)
  describes attribution for the repository itself.
* **H** supplies original paths and branch references. Its 101 recovered
  copies match recorded size and SHA-256. See [mirror relationships](README.md).
  A copy in this tree alone cannot verify its historical branch tip.
* **Capsule** has six missing paths labeled `in-repo` (indices 68, 69, 71,
  72, 73, 76), one missing path labeled `RECOVERED` (74), and 77 missing paths
  labeled `gitignored-fetchable`. One row describes a derived value without a
  file path. The labels remain as recorded. No external retrieval was attempted.
* **E** has a [tool catalog](../../corpus/E-tooling/TOOLS.json) with no
  equivalent lane file inventory. All 63 files are in the preservation baseline.
  This comparison counts the file lists in the table. Acquisition logs and
  secondary indexes are separate records that can repeat their claims.

### Five differing files

| Source and zero-based index | File | Expected bytes | Export bytes |
|---|---|---:|---:|
| B-derived 3 | LINEAGE-2015.json | 14,455 | 13,742 |
| C 0 | GAPS-C.md | 18,960 | 19,672 |
| C 1 | PROGRESS.md | 611 | 1,578 |
| F 4 | PROGRESS.md | 4,691 | 4,669 |
| capsule 67 | analysis/pp49_51/canonicalize.py | 5,656 | 5,931 |

These are observed differences. The [local history audit](HISTORY.md) found
matching older versions for two of these five claims.

### Machine-readable evidence and reproduction

[historical.jsonl](historical.jsonl) records one outcome per input row in
table order. Use `source` and zero-based `index` to recover the original URL,
timestamp or notes from the linked array. The report omits headers and URLs.
Its SHA-256 is `4ef17f08c0b6b5b44dd954c26908ce5e763bd121cb24fe1940fabb2c3d4cf1fb`.

[reconcile.py](reconcile.py) verifies the 1,715-file baseline first, pins the
capsule inventory separately and checks 36 additional existing paths named
under `liber-primus/`. A, A-sign, C, D and F use lane-relative paths. B and
the capsule use repository paths. H uses `recovered_to`. G retains the path
after the historical `/cicada3301/` prefix. File lookup is exact and case
sensitive within enumerated paths, independent of local disk case handling.

For each file both `bytes` and `sha256` must agree. A mismatch prompts a
second check with every LF expanded to CRLF in memory. A match is reported
as `crlf`, otherwise `different`. Both outcomes preserve the raw size and
digest. `missing` stays missing even with a copy. The first sorted raw copy
is preferred (`exact_copy`), then the first matching LF expansion among
mismatched paths (`crlf_copy`). This bounds the copy search to the checked
population. `failed` and `non-file` do not enter the file denominator.

Use the full export for this check in Git Bash or another POSIX shell with
Python 3.12+ and the standard library. Run from the repository root.

```sh
set -eu
tmp=$(mktemp -d)
git archive -o "$tmp/input.tar" 4821d6b4802f925e20faf60599cbf9d76670588c
tar -xf "$tmp/input.tar" -C "$tmp"
python -B -m unittest discover -s research/integrity -v
python -B research/integrity/reconcile.py --root "$tmp"
python -B research/integrity/reconcile.py --root "$tmp" --write "$tmp/copy.jsonl"
cmp research/integrity/historical.jsonl "$tmp/copy.jsonl"
```

**Exit zero reproduces the recorded outcomes, including gaps.** The full Git
export contained 7,721 files. On Windows with Python 3.14.5, the first check
took 48.046 s and regeneration took 1.640 s. Both reports matched byte for
byte. A separate pass checked paths, raw bytes and alternate matches from the
export. All 11 integrity tests passed, including five reconciliation tests.
