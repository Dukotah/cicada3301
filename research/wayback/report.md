# M09 — Wayback recovery and provenance

[Issue #93](https://github.com/Dukotah/cicada3301/issues/93) · [Registration](PREREG.md) · [Method](METHOD.md) · [Lane D witnesses](LANE-D.md) · [JSON](report.json)

Pinned primary snapshot · 2026-12-30T15:16:01Z to 2026-12-30T17:00:43Z

## Confirmed observations

- 2014-01-07 19:39:16 UTC: recovered 430 bytes at the exact HTTPS Memento. Size and SHA-256 match #93 (primary receipt 5).
- 2014-01-07 14:03:33 UTC: recovered 368 bytes at the exact HTTPS Memento. Size and SHA-256 match #93 (primary receipt 6).
- The earlier body is an exact prefix of the later one, which adds 62 bytes.
- 12:56:33 UTC is the HTTP request key. Its empty 302 points to 14:03:33 HTTPS. Lane D manifest line 156 matches that later body and five headers, including the WARC source.
- 207/207 valid primary listings: 801 rows, 742 exact keys, 12 contributing identifiers, 92 non-missing CDX digest tokens.
- The complete registered panel does not reproduce the three #93 totals together.
- Source diagnostic: the 21 summary/Second Chance labels yield 402 rows, 11 contributing identifiers and 17 tokens. Of the two Part 5 labels, 1 contributed 399 rows and 75 additional tokens; 5 tokens occur in both strata.
- The summary/Second Chance stratum matches the reported row and token counts, but its 11 contributors differ from the reported 13. This post-acquisition comparison does not identify the original sample.
- Even one record per exact key exceeds the reported 402 captures. Repeated keys alone cannot account for the difference.
- One Part 5 query, jhiwjjlqpyawmpjx.onion.to (receipt 72), returned 357 rows and 67 tokens. Its 318 HTTP 302 rows alone carry 63 tokens. This is index metadata, not a count of distinct recovered pages.
- Lane D: 25,064 rows reproduce the timeline multiset for 15,474 URLs. 23,917 distinct keys; 1,140 excess identical rows; 5 keys with differing metadata.
- Exact-key checks reproduce all 12 distinct variants across the 5 tied Lane D keys. The ties are present in the index itself.
- All four offset checks returned the saved first two rows instead of the intended boundary. Only the separate 3,001-row queries test for an additional row.
- All four expanded queries returned 3,001 rows. Their first 3,000 rows differ from the saved listings; appending a new last row would mix two index versions.
- Each date-limited tail check found a capture dated before the old query, sorting beyond its final saved row. This does not show when that record entered the index.

### 7 January 2014 · identity replays

| UTC | HTTP | Bytes | SHA-256 | Exact check |
|---|---:|---:|---|---|
| 12:56:33 | 302 | 0 | [`e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`](raw/objects/e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855.bin) | redirect |
| 14:03:33 | 200 | 368 | [`b9722427c162f3b2cc15ea5f9785ead5a5ba0ffb702010bcce85591e83fcf1dc`](raw/objects/b9722427c162f3b2cc15ea5f9785ead5a5ba0ffb702010bcce85591e83fcf1dc.bin) | body |
| 19:39:16 | 200 | 430 | [`75c2c847998a3ccab1e17c9d9b6f5606b484f6250e2dd48df3ac3145b76ad400`](raw/objects/75c2c847998a3ccab1e17c9d9b6f5606b484f6250e2dd48df3ac3145b76ad400.bin) | body |

## The registered panel versus #93

The reported **402 captures / 13 identifiers / 17 digests** are a comparison target. The [issue and reply](issue93.json) do not give the list of 23 or the table of rows. This independent inventory cannot establish which identifiers the reporter counted.

23 fixed identifiers × 9 suffixes, `matchType=host`, all dates, schemes, paths and statuses. No collapse or wildcard. The table counts successful listings only. A dash means no valid listing.

| Identifier or stratum | Valid / planned | Rows | Exact keys | Contributors | Tokens | Exclusive tokens |
|---|---:|---:|---:|---:|---:|---:|
| `4l6uipnstbggwjyv` | 9 / 9 | 0 | 0 | 0 | 0 | 0 |
| `auqgnxjtvdbll3pv` | 9 / 9 | 75 | 71 | 1 | 10 | 4 |
| `avowyfgl5lkzfj3n` | 9 / 9 | 16 | 14 | 1 | 3 | 0 |
| `cginiziglyaobyph` | 9 / 9 | 0 | 0 | 0 | 0 | 0 |
| `cu343l33nqaekrnw` | 9 / 9 | 66 | 62 | 1 | 9 | 3 |
| `e75g73jqcudlwcrn` | 9 / 9 | 0 | 0 | 0 | 0 | 0 |
| `emiwp4muu2ktwknf` | 9 / 9 | 17 | 14 | 1 | 2 | 0 |
| `eq6emgv2ehsrix6t` | 9 / 9 | 0 | 0 | 0 | 0 | 0 |
| `erwfcsdvx6pm2rsk` | 9 / 9 | 0 | 0 | 0 | 0 | 0 |
| `fv7lyucmeozzd5j4` | 9 / 9 | 72 | 65 | 1 | 5 | 0 |
| `gbyh7znm6c7ezsmr` | 9 / 9 | 0 | 0 | 0 | 0 | 0 |
| `jhiwjjlqpyawmpjx` | 9 / 9 | 399 | 390 | 1 | 80 | 75 |
| `ky2khlqdf7qdznac` | 9 / 9 | 14 | 14 | 1 | 3 | 0 |
| `ll5afyskb6v6g7ga` | 9 / 9 | 0 | 0 | 0 | 0 | 0 |
| `p7amjopgric7dfdi` | 9 / 9 | 32 | 25 | 1 | 4 | 0 |
| `pklmx2eeh6fjt7zf` | 9 / 9 | 39 | 29 | 1 | 4 | 0 |
| `q4utgdi2n4m4uim5` | 9 / 9 | 0 | 0 | 0 | 0 | 0 |
| `qw7mhchzvuq6f2mf` | 9 / 9 | 0 | 0 | 0 | 0 | 0 |
| `sq6wmgv2zcsrix6t` | 9 / 9 | 0 | 0 | 0 | 0 | 0 |
| `ut3qtzbrvs7dtvzp` | 9 / 9 | 19 | 19 | 1 | 5 | 3 |
| `wzwmcwmsk5cb7gjn` | 9 / 9 | 25 | 18 | 1 | 4 | 0 |
| `xsxnaksict6egxkq` | 9 / 9 | 27 | 21 | 1 | 5 | 1 |
| `y2wyuvrqraowagc5` | 9 / 9 | 0 | 0 | 0 | 0 | 0 |
| `source:part5` | 18 / 18 | 399 | 390 | 1 | 80 | 75 |
| `source:summaries + second chance` | 189 / 189 | 402 | 352 | 11 | 17 | 12 |
| `suffix:onion` | 23 / 23 | 19 | 19 | 1 | 11 | 11 |
| `suffix:onion.cab` | 23 / 23 | 0 | 0 | 0 | 0 | 0 |
| `suffix:onion.city` | 23 / 23 | 18 | 18 | 1 | 2 | 1 |
| `suffix:onion.direct` | 23 / 23 | 0 | 0 | 0 | 0 | 0 |
| `suffix:onion.link` | 23 / 23 | 7 | 7 | 2 | 2 | 1 |
| `suffix:onion.nu` | 23 / 23 | 0 | 0 | 0 | 0 | 0 |
| `suffix:onion.to` | 23 / 23 | 725 | 666 | 11 | 72 | 71 |
| `suffix:tor2web.fi` | 23 / 23 | 0 | 0 | 0 | 0 | 0 |
| `suffix:tor2web.org` | 23 / 23 | 32 | 32 | 6 | 8 | 7 |

Exclusive tokens occur only in that group within the observed panel. Groups overlap. The source split is a diagnostic, not a change of sample. The Part 5 list cautions that entries may be unrelated.

- Primary listing outcomes: empty: 186, rows: 21. CDX status codes: -: 19, 200: 183, 301: 10, 302: 450, 401: 10, 404: 4, 500: 121, 502: 4.
- 36 repeated keys, 28 excess identical rows, 27 conflicting keys (length: 27), 0 missing digest rows.
- Lane D has 161 rows in 114 shared queries. Of 114 compared, 113 are reproduced in order by keeping the first of each consecutive digest run.
- Within compared queries: 161 exact row matches, 211 excess current rows, 0 excess saved rows. Another 429 current rows come from 93/93 queries outside Lane D's host set.
- Focal host `cu343l33nqaekrnw.onion.to`: 64 rows, 60 keys, 8 tokens.

## Historical anomalies · supplemental metadata checks

| UTC token | Saved variants | Disagreeing fields | Current variants matching saved |
|---|---:|---|---|
| 20250223211204 | 2 | digest, length | 2 matching, 0 other |
| 20250311084104 | 4 | digest, length | 4 matching, 0 other |
| 20250406180352 | 2 | digest | 2 matching, 0 other |
| 20250619201626 | 2 | digest, length | 2 matching, 0 other |
| 20251001201259 | 2 | mimetype, statuscode, digest, length | 2 matching, 0 other |

| At 3,000 | Saved URLs | CDX log line | Returned (limit 3,001) | Same first 3,000 | Exact row overlap | Earlier-dated tail beyond old endpoint |
|---|---:|---:|---:|---|---:|---|
| `cicada3301.org` | 1866 | 17 | 3001 | no | 2962 | yes |
| `reddit.com_r_cicada` | 2682 | 11 | 3001 | no | 2993 | yes |
| `uncovering-cicada.fandom.com` | 2315 | 4 | 3001 | no | 2933 | yes |
| `uncovering-cicada.wikia.com` | 1835 | 3 | 3001 | no | 2942 | yes |

A later index can show records past the limit but cannot reconstruct the historical tail. All supplemental data is excluded from the panel.

## Acquisition and gaps

- Primary: 344 attempts including 134 retries. 200: 209, 302: 1, 503: 106, 504: 12, transport_failure: 16.
- Transport failures: URLError: 4, curl 28: 6, curl 35: 5, curl 56: 1.
- Supplemental: 27 attempts including 8 retries. 200: 19, 502: 1, 503: 7.
- Failure witnesses: `source.failures` and `supplemental.source.failures` in JSON. Each entry cites its own [primary](raw/requests.jsonl) or [supplemental](supplemental/requests.jsonl) receipt log.
- The two [catalog receipts](catalog/catalog.jsonl) refer to Internet Archive file listings.
- Lane D did not log the original redirect chain. Origin Date, Last-Modified and request time are not interchangeable with capture time. The public catalog does not verify private WARC bytes.
- #93 reports 402 captures / 13 identifiers / 17 digests. The issue and its reply supply neither the complete identifier list nor the row table. Equal sampling, index date and counting rules cannot be established. A row-level replication needs the original list, queries and results.
- No tied variant is preferred. The six absent aggregate listings have no logged outcome. The number omitted by each historical 3,000-row cutoff is unknown.
- The panel is a sample of archived community references, not an attribution. CDX tokens are not verified body counts. No inference about authorship or first publication follows.

## Reproduce offline

From the repository root, Python 3.12+:

```sh
python -B -m research.wayback.audit
python -B -m unittest research.wayback.test_audit -q
python -B -m unittest discover -s research/integrity -q
python -B -m research.integrity.inventory
```

Primary receipt log SHA-256: `00200a824ee2c9963cb8d93b3cedd5dc784ad9ca7260fc5166bc44ab6aefc21f`.

JSON SHA-256: `3c816148570746e92b981663e122013dfb863bb9097a270f37fdcd03edd71a5d`.
