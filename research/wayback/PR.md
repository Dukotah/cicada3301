# M09: Preserve both Wayback replays from #93 and reconcile the Lane D index

Refs #93. Thanks to maeguillermo2-lab for publishing the two replay fingerprints
and to Dukotah for [identifying the missing 19:39 response](https://github.com/Dukotah/cicada3301/issues/93#issuecomment-8203015001).

Both January 7, 2014 HTTPS replays match the reported timestamps, sizes and
SHA-256 values. The [430-byte response at 19:39:16 UTC](raw/objects/75c2c847998a3ccab1e17c9d9b6f5606b484f6250e2dd48df3ac3145b76ad400.bin)
extends the [368-byte response at 14:03:33 UTC](raw/objects/b9722427c162f3b2cc15ea5f9785ead5a5ba0ffb702010bcce85591e83fcf1dc.bin)
by 62 bytes. The 12:56:33 HTTP request returned an empty redirect to 14:03:33.
Lane D manifest line 156 matches the 14:03:33 response on size, hash and five headers;
the original redirect chain was not logged.

## How the index compares with #93

All **207/207** [preregistered listings](PREREG.md) returned valid results:
21 with rows and 186 empty. The [inventory](report.md) preserves 801 rows
and 742 distinct timestamp/URL pairs, including duplicates and conflicts.

| Sample | Rows | Contributing identifiers | Distinct digest tokens |
|---|---:|---:|---:|
| Reported in #93 | 402 | 13 | 17 |
| M09: all 23 identifiers × 9 suffixes | 801 | 12 | 92 |
| M09: 21 summary/Second Chance identifiers only | 402 | 11 | 17 |

The last row is a post-acquisition breakdown. One of the two additional
community-list identifiers contributed 399 rows. The issue does not include
the original list or row table, so the two matching totals cannot establish
that these are the same captures. The [row-level evidence](report.json) and
[Lane D comparison](LANE-D.md) preserve the differences. The original archive
and its baseline remain intact; all additions are under `research/wayback/`.

## Verification

- **44 tests passed** in both the working tree and a fresh detached checkout:
  24 M09 controls, 15 integrity tests and five Lane A replay tests.
- Offline regeneration reproduced both reports byte for byte (867,426-byte
  JSON and 9,378-byte Markdown). [Commands and SHA-256 values](METHOD.md#verification-results).
- All **1,715** baseline files verified. Historical reconciliation and the
  full-history check reproduced their recorded outcomes, including gaps.
- The existing signature replay verified **56/56** valid IDs without the repair
  and reproduced the expected bad signature and unsigned file.

Run `python -B -m research.wayback.audit` from the repository root with
Python 3.12+ to check the snapshot offline. This work is independent of #94.

AI assistance: OpenAI GPT-6.3 Astra via OpenCode.
