# M03 · Historical file evidence in local Git

**December 27, 2026.** Expanding the [historical comparison](PROVENANCE.md)
to every blob reachable from `4821d6b4802f925e20faf60599cbf9d76670588c`
accounted for **11 additional distinct digest claims**. Of 1,672 distinct
recorded digests, 936 now have a raw or LF-expanded match and 736 remain
unmatched. The added evidence includes two matches elsewhere in the baseline
snapshot and nine in prior versions. No archived bytes were changed or restored.

## Evidence for the gaps

Of the 1,325 missing and five different rows, 212 have matching bytes under
the rules below and 1,118 remain unmatched. This includes copies already
identified in M02-B. The counts describe records, with repetitions.

| Location of selected match | Raw | LF expanded to CRLF |
|---|---:|---:|
| Earlier version at the recorded path | 3 | 3 |
| Other path at the baseline commit | 181 | 19 |
| Other path in earlier history only | 5 | 1 |

**129 of the 212 matches have limited archival value.** The expected content
is empty for 122 G rows and three D rows. G indices 102, 103, 104 and 111
match a single 14-byte `404: Not Found` response at `8463828:liber-primus/data/tmp.txt`.
This is evidence for an error body. It cannot validate any image named by a path.

* **Primary acquisitions.** No missing A path occurs under its recorded name
  in reachable history. Index 403 matches a prior blob at `8463828`. Indices
  464 and 467 match other paths in the baseline after LF expansion. These
  three additional digests raise coverage of A from 82 to **85 of 412**.
  The remaining 327 lack a match in the checked history. The A-sign result
  stays at 80 of 80.
* **Five different files.** C index 1 (`PROGRESS.md`) matches the 611-byte
  blob at `bf78985` and changed in `06d5c93`. Capsule index 67 matches the
  `5886afa` version after LF expansion and changed in `6b94529`. No reachable
  blob reproduces the older claims for B-derived 3, C 0 or F 4. Their paths
  have one, two and two observed versions, respectively.
* **Missing capsule paths.** Four files at indices 77–80 existed at `8463828`
  and were removed in `88da99e`. Two match raw and two after LF expansion.
  Index 82 matches an earlier file at a different path after LF expansion.
  No file was restored. A different path and equal bytes alone do not prove
  a rename. None of the six missing `in-repo` paths or the missing `RECOVERED`
  path from M02-B occurs under its recorded name in these commits.

## Method and reproduction

Run from the repository root with a complete local Git history and Python
3.12+. A tar export has no object database. No network or Git credentials
are needed. This tool refuses a shallow clone and disables lazy fetching and
replacement objects. Keep the original Git objects available for replication.

```sh
python -B -m unittest discover -s research/integrity -v
python -B research/integrity/history.py
```

[history.py](history.py) pins the input [historical.jsonl](historical.jsonl)
and examines all its `missing` and `different` claims. Git's raw parent diffs,
including root commits and merge parents, identify paths and versions. The
commit and blob sets must agree with a separate reachable object inventory.
The run covered 409 commits, 7,993 distinct paths and 8,271 file blobs. Each
blob was read once by object ID. Both raw bytes and the same LF expansion as
M02-B were compared by size and SHA-256. The single run took 6.66 s on Windows
with Git 2.54.0.windows.1 and Python 3.14.5. All 15 integrity tests passed.

[history.json](history.json) reports counts by source and a witness for each
match or observed target path. Join `source` and `index` with M02-B.
`versions` maps observed target blob IDs to example commits. A match gives
an example `path`, `blob` and `commit`. Selection prefers the recorded path,
then another path in the baseline, then any prior path. Within each class it
prefers raw bytes, then lexical path and blob ID. Where several commits show
the same change, the least commit ID is a deterministic witness. It carries
no priority or dating claim. Unlisted gaps have no matching content or
recorded path in this history. A separate check looked up all 225 commit/path
pairs, including 13 target versions, and reproduced all 212 matches.

Inspect metadata for any witness using `git ls-tree COMMIT -- PATH`. To check
the two observed text changes and the four deletions, use `git log --no-renames
--name-status 4821d6b -- PATH` with each M02-B path. Other branches, dangling
objects, uncommitted files and external archives remain outside this claim.
