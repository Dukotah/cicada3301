# M09 · Wayback recovery for issue #93

Both HTTPS replays reported by maeguillermo2-lab in
[Dukotah/cicada3301#93](https://github.com/Dukotah/cicada3301/issues/93)
match the reported sizes and SHA-256 values. The 430-byte response fills a
gap in Lane D's saved fetches. The earlier 368 bytes are its exact prefix.

| January 7, 2014 (UTC) | Observed replay | [Receipt](raw/requests.jsonl) |
|---|---|---:|
| 12:56:33 | HTTP 302, empty body, points to 14:03:33 HTTPS | [7](raw/requests.jsonl#L7) |
| 14:03:33 | HTTPS 200, [368 bytes](raw/objects/b9722427c162f3b2cc15ea5f9785ead5a5ba0ffb702010bcce85591e83fcf1dc.bin) | [6](raw/requests.jsonl#L6) |
| 19:39:16 | HTTPS 200, [430 bytes](raw/objects/75c2c847998a3ccab1e17c9d9b6f5606b484f6250e2dd48df3ac3145b76ad400.bin) | [5](raw/requests.jsonl#L5) |

The [registered sample](PREREG.md) yielded 801 index rows across 207
listings. The issue's original 23 identifiers and row table are unavailable,
so we cannot compare the two samples row by row. See the [counts by source,
identifier and suffix](report.md), [row-level evidence](report.json) and
[Lane D comparison](LANE-D.md) for the differences and remaining gaps.

## Verify offline

From the repository root with Python 3.12 or later:

```sh
python -B -m research.wayback.audit
python -B -m unittest research.wayback.test_audit -q
```

The [method and verification results](METHOD.md) include the clean-checkout
procedure, report fingerprints and earlier archive checks. M09 stores its
evidence here so the original 1,715-file archive can still be checked against
its [preservation baseline](../integrity/README.md).
