# Corpus integrity report

## M02-A · December 27, 2026

The audited snapshot is `4821d6b4802f925e20faf60599cbf9d76670588c`.
All **1,715 files** in the four [registered roots](../BACKLOG.md) matched by
path, size and SHA-256 in the checkout, a clean Git export and the original
Git blobs. [SHA256.jsonl](SHA256.jsonl) has **1,170 groups**, one per distinct
content including singletons. Its SHA-256 is
`fcbaa4458a34cda771ad493f2150bab8bd2a6e6e382a75328a3836d6c5d16311`.
This is a new preservation baseline. The [historical comparison](PROVENANCE.md)
reports the older file claims and the limits of offline verification.

| Collection | Files | Distinct within collection | Bytes across all paths |
|---|---:|---:|---:|
| A · Primary artifacts | 228 | 183 | 43,134,886 |
| B · Liber Primus | 52 | 52 | 1,610,145 |
| C · Community | 468 | 464 | 31,246,251 |
| D · Archives | 530 | 200 | 29,039,639 |
| E · Tooling | 63 | 63 | 1,756,652 |
| F · Press and academic | 14 | 14 | 274,080 |
| G · Forensics | 42 | 42 | 1,209,145 |
| H · Branch recovery | 113 | 113 | 1,607,725 |
| Top-level corpus files | 3 | 3 | 23,784 |
| archive | 200 | 141 | 3,219,061 |
| puzzles | 1 | 1 | 501 |
| sources | 1 | 1 | 1,432 |
| **Union** | **1,715** | **1,170** | **113,123,301** |

## Copies and limits

There are 989 singletons and 181 repeated groups covering 726 paths. Counting
each group once gives 94,004,523 bytes. Of the repeated groups, 104 span table
rows and 102 span top-level roots. These counts overlap. No files were removed.

* All 101 groups with copies in H and `archive/` include the same path suffix
  under `corpus/H-branch-recovery/recovered/` and `archive/branches-2026/`.
  The public key group beginning `8ddb7c873fd5` also has a copy in A.
* The largest group (`37517e5f3dc6`) contains 266 copies of `[]` followed by
  LF. The four zero-byte files include a favicon in A and a ZIP path in D.
  Common empty content carries little information about shared origins.

Equal bytes alone cannot establish copying direction, author, publication date,
or an independent source. All supporting scripts and indexes inside the roots
are included. Ignored downloads, remote archives and the research tree outside
the four roots are outside this inventory. See the [collection notes](../../corpus/INVENTORY.md)
and [known gaps](../../corpus/GAPS.md). A trusted reference commit is necessary
to detect simultaneous replacement of both the reference and the archive.

## Reproduce offline

Use Python 3.12+ with the standard library, Git and a POSIX shell or Git Bash.
Run from the repository root at a revision containing this report. The commands
leave the export under a fresh temporary directory for inspection.

```sh
set -eu
tmp=$(mktemp -d)
git archive -o "$tmp/input.tar" 4821d6b4802f925e20faf60599cbf9d76670588c -- archive corpus puzzles sources
tar -xf "$tmp/input.tar" -C "$tmp"
python -B -m unittest discover -s research/integrity -v
python -B research/integrity/inventory.py --root "$tmp"
python -B research/integrity/inventory.py --root "$tmp" --write "$tmp/copy.jsonl"
cmp research/integrity/SHA256.jsonl "$tmp/copy.jsonl"
```

Omit `--root` to check the local tree including untracked files. Use `-B` to
avoid creating Python caches in an audited directory. Verification fails on
changed, missing or unexpected files, links, reparse points, unsupported file
types, read errors and any difference in the reference serialization. Use a
quiescent tree. Empty directories, permissions and timestamps are excluded.
`--write` requires a new filename outside the collection. Review any future
baseline updates separately from the archived inputs.

The manifest stores one ASCII JSON object per LF-terminated line, sorted by
`(sha256, bytes)`. Each object lists sorted repository-relative `paths` using
forward slashes. Hashing streams raw bytes with no text normalization.
For an independent check, `git ls-tree -r -z` supplied the raw path and blob ID
for each file. The size and SHA-256 of each `git cat-file --batch` blob were
then compared with every group and path in the manifest. The Git comparison
took 0.765 s. On Windows, Python 3.14.5, the first exported-tree check took
48.388 s and immediate regeneration took 0.964 s. These are individual runs.

Six regression tests cover a known SHA-256 vector, deterministic grouping,
same-length mutation, removal and addition, LF and CRLF, bad references,
simulated link metadata and output protection. All passed.
