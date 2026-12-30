# M09 reconciliation of the historical Lane D inventory

The [M09 report](report.md) compares the saved records with the December 30
Wayback snapshot. These comparisons leave the original
[report](../../corpus/D-archives/REPORT-D.md), [gaps](../../corpus/D-archives/GAPS-D.md)
and [conflicts](../../corpus/D-archives/CONFLICTS-D.md) as written. See
`lane_d` in [report.json](report.json) for file, key and line witnesses.

## Where the #93 counts coincide and where they differ

The complete, fixed M09 sample gives **801 rows, 12 contributing identifiers,
92 non-missing digest tokens**. A source breakdown explains the numerical
coincidence with two of [#93](https://github.com/Dukotah/cicada3301/issues/93)'s
three totals. This is a **post-acquisition diagnostic**, not another primary
estimate. No identifiers were added, removed or substituted.

| Wiki source | Identifiers queried | Queries with rows / attempted | Rows | Exact keys | Contributors | Tokens |
|---|---:|---:|---:|---:|---:|---:|
| Summaries + Second Chance | 21 | 16 / 189 | 402 | 352 | 11 | 17 |
| Part 5 additions | 2 | 5 / 18 | 399 | 390 | 1 | 80 |
| Fixed union | 23 | 21 / 207 | 801 | 742 | 12 | 92 |

The first stratum has **11**, not 13, contributing identifiers. It contains
60 distinct original URLs and 17 distinct original hostnames across 16
nonempty queries. These units are not interchangeable. The second stratum
shares five tokens with the first. Its 399 rows all come from one label,
`jhiwjjlqpyawmpjx`, present both with and without a `??` suffix on
[line 12665](../../corpus/C-community/wikis/uncovering-cicada/export_cur_00000.xml#L12665).
The list [explicitly warns](../../corpus/C-community/wikis/uncovering-cicada/export_cur_00000.xml#L12652)
that some entries may be unrelated. That uncertainty was registered before
collection. Its `.onion.to` listing alone (primary receipt 72) has 357 rows,
318 of them 302s carrying 63 tokens. No replay of this label was requested.

The 23 identifiers above are **our** selection. The [original issue and reply](issue93.json)
give suffixes and aggregates, not the full list, raw queries, row table or
counting implementation. The issue's wildcard example is a separate observation.
We cannot attribute the difference to any particular choice by the reporter,
or say that even the 402 rows are the *same* rows. Resolving that requires
the reporter's original identifiers and responses with dates, query flags,
duplicate/alias handling and digest definition. Neither source membership
nor shared CDX metadata establishes what every archived body contained.

### Overlap with Lane D

The [old targets](../../corpus/D-archives/targets.tsv) combine 33 identifiers
with [nine suffixes](../../corpus/D-archives/build_targets.py#L52-L57).
Only 19 identifiers and six suffixes overlap
M09 (**114** shared query strings). Three M09-only suffixes are `tor2web.org`,
`tor2web.fi` and `onion.nu`; the historical alternatives were `onion.lt`,
`onion.sh` and `onion.ws`. See `lane_d.scope` for the exact set differences.
The query modes also differ: old `domain` with adjacent digest collapse,
current `host` without collapse. All **161** saved rows in the overlap are
present in the 372 current rows, preserving multiplicity. The other 93 M09
queries yielded 429 rows outside that comparison. The 57 historical jobs in
the overlap have 40 distinct receipt keys (41 lines) and 17 failure keys.

The adjacent-digest projection reproduces 113/114 shared files in order.
For `auqgnxjtvdbll3pv.onion.to` the 68 current rows collapse to 33 versus
31 saved. The extra retained rows are **46 and 47** (primary receipt 12):
an HTTPS `robots.txt` 200, then an HTTP 302. All 31 saved rows are still
present. The differently filtered Round 43 projection matches all six checked
files, including two empty files. These observations do not date index changes.

M09 itself has **773 distinct full rows** across 742 exact keys. Of 36 repeated
keys, nine have only identical rows; the other 27 vary only in CDX `length`.
Some also have exact repeats, so 28 excess identical occurrences and 27
conflicting keys are not additive. The 36 ties fall on 2018-09-13 (18),
2018-09-24 (5), 2018-10-14 (12) and 2018-11-21 (1). They are separate from
the five historical conflicts below.

## What the 25,064 records count

- [targets.tsv](../../corpus/D-archives/targets.tsv) lists **354 targets**.
  The pinned tree and [historical manifest](../../corpus/D-archives/MANIFEST.json)
  contain **348 CDX files**. The six missing target files are all `host_*`
  aggregator queries. The [CDX log](../../corpus/D-archives/logs/cdx.log)
  contains a successful response entry for each of the 297 individual Lane D
  onion queries. All **266** empty CDX files have logged HTTP 200s. The missing
  six are not zero-row results.
- The 348 files reproduce all **25,064** records for **15,474** original URL
  strings in [TIMELINE.json](../../corpus/D-archives/TIMELINE.json), including
  repeats. Four files reach the requested 3,000-row limit, including
  `cicada3301.org` besides the three named in the historical report. This
  flags possible truncation; it does not measure omitted rows.
- There are **23,917** different `(timestamp, original URL)` keys. Of these,
  **1,143** occur more than once. Two nonempty responses are identical in full:
  `reddit.com_r_a2e7j6ic78h0j.json` and `www.reddit.com_r_a2e7j6ic78h0j.json`.
  Their 1,140 rows account for **1,140 excess identical occurrences**. The
  old timeline retains both copies; an occurrence is not necessarily a second
  observation of that page by the crawler.
- **Five** keys carry conflicting CDX metadata, including one also present
  in the duplicated pair. The counts overlap. `lane_d.conflicting_keys`
  records the complete tuples and row numbers. None is on a registered
  gateway host. No conflict is resolved by picking the first or last row.

### Five simultaneous keys, twelve different rows

The table cites one-based data rows in `corpus/D-archives/cdx/<target>.json`.
The [supplemental receipt](supplemental/requests.jsonl) number points to an
exact-second query with no collapse. All **12** distinct seven-field tuples
reappear. Row order and extra canonical-URL aliases do not break ties.

| UTC token | Historical target and rows | What differs | Supplemental line |
|---|---|---|---:|
| 20250223211204 | `reddit.com_r_a2e7j6ic78h0j` and `www.` counterpart, 168–169 in each | Two 200 digests; lengths 119330/119314; both rows copied in the second file | 3 |
| 20250311084104 | `cicadasolvers.com` 29–32 | Four 200 digests; lengths 18290/18291/18291/18293 | 4 |
| 20250406180352 | `cicadasolvers.com` 2653–2654 | Two 403 digests despite equal length 2584 | 5 |
| 20250619201626 | `reddit.com_r_cicada` 77–78 | Two 200 digests; lengths 124575/124577 | 7 |
| 20251001201259 | `cicada3301.org` 2642–2643 | 200 HTML vs 503 plain text, different digests and lengths 13451/934 | 6 |

Line 4 also includes three 301s for other original URL strings. They are
retained in its response but excluded from that exact-key comparison. Three
of the five seconds occur in jobs for **different URLs**. None of the five
exact keys is in the job set, fetch receipts, failure log or byte-comparison
manifest. The 15 saved Lane A CDX logs share 493 keys with Lane D, all with
matching six-field claims; their two ties are different keys. The variant
sets are corroborated as index metadata. No matching body or WARC offset
selects a preferred variant.

### Missing CDX files and capped listings

The [last six target rows](../../corpus/D-archives/targets.tsv#L349-L354)
name `onion.link`, `onion.to`, `onion.city`, `tor2web.org`, `hiddenwiki.org`
and `thehiddenwiki.org` as whole-domain queries. None has a CDX log line,
summary row, catalog entry or baseline CDX file. Their cause is unknown.
The 476 log lines are 348 successful responses plus 128 errors on 106
targets that eventually have a 200 (121 `URLError`, four 429, two `FAIL`,
one `HTTP504`). Those errors do not explain the six absent files. The
`remaining 0` in `logs/run_onion3.txt` can describe a filtered queue; it
cannot establish coverage of `host_*` (see `cdxwalk2.py` lines 4–6).
The registration excludes new broad gateway queries.

All saved counts and min/max capture times match `logs/cdx_summary.tsv`;
the 348 saved CDX byte counts and SHA-256 values match `MANIFEST.json`, and
their catalog `mtime_utc` values match the corresponding success log times.
`cdxwalk.py` and `cdxwalk2.py` explicitly requested `limit=3000`, without
continuations. In the old tree `GAPS-D.md` D-G-03 says four but lists three;
`REPORT-D.md` §5 names the same three. The fourth is `cicada3301.org`.

| Target | Log line | Summary line | Current 3,001-row receipt | First differing row | Exact rows shared | Later than old query time |
|---|---:|---:|---:|---:|---:|---:|
| `cicada3301.org` | 17 | 9 | 14 | 154 | 2,962 | 1 |
| `reddit.com_r_cicada` | 11 | 337 | 15 | 80 | 2,993 | 3 |
| `uncovering-cicada.fandom.com` | 4 | 345 | 18 | 18 | 2,933 | 62 |
| `uncovering-cicada.wikia.com` | 3 | 346 | 17 | 502 | 2,942 | 0 |

The offset control returned exactly the **first** two saved rows for all
four, so it supplies no evidence for row 3,001. The expanded queries above
each returned 3,001 rows, but every new endpoint sorts *before* the old
last `(urlkey, timestamp)`. The Wikia difference in particular cannot be
explained simply by captures dated after the old query. A different saved
[Round 43 Wikia query](../../liber-primus/analysis/round43/F5-stored/cdx_fetch.sh#L9)
contains 1,042 distinct URL keys sorting beyond Lane D's last key, starting
at data row 1162. It uses 2014–2016 and URL-key collapse. Its 2,203 rows
share 1,131 exact tuples with Lane D. It is not a continuation page.

A third check asked for one final row (`limit=-1`) with capture time no
later than the corresponding 2026-08-19 CDX log time. Each returned a
`(urlkey, timestamp)` sorting beyond the saved endpoint. Supplemental lines
**25, 27, 21, 22**, respectively in table order, give `tree2.png`
(2025), `/r/Cicadaworks/` (2025), a Fandom script URL (2024), and a Wikia
subdomain (2019). The Reddit query used the prefix `reddit.com/r/cicada`
without a trailing slash; it includes other names starting with that text.
The returned times predate Lane D, but their presence in the August *index*
is unproven. The extent of truncation then cannot be reconstructed from
today's ordering. No new row was spliced into the old inventory.

## What the 253 manifest lines count

Every one of the **2,734** distinct [planned jobs](../../corpus/D-archives/fetchjobs.json)
has a matching timeline claim (time, original, status, MIME, digest, length).
The outcome sets below are disjoint and their union is the complete job set.

| Historical evidence | Count | Unit |
|---|---:|---|
| [Failure log](../../corpus/D-archives/logs/fetch_fail.jsonl) | 2,496 | distinct failed request keys |
| [Manifest](../../corpus/D-archives/manifest.jsonl), Wayback | 238 | distinct request keys |
| Wayback manifest including repeats | 240 | receipt lines (173 HTTP 200, 67 HTTP 4xx/5xx) |
| Separate `archive.org-item` records | 13 | receipt lines outside Wayback jobs |
| Total manifest | 253 | receipt lines, **not** 253 successful captures |

Two keys each have two receipts (lines **147/149** and **150/152**). Another
pair, **69/201**, has different original schemes at the same timestamp but
the **same destination path**. `fetch.py` builds paths from host, timestamp
and path, not scheme. The pair reports the same error-body hash; only the
HTTPS source is recorded at that path in `MANIFEST.json.files[286]`. These
three pairs explain how 240 receipts map to 237 historical `captures/` paths.
The [M02 baseline](../integrity/SHA256.jsonl) contains **none** of those 237
paths. An inventory claim is distinct from bytes in the checkout.

The duplicate requests were recorded seven seconds apart (147/149) and five
seconds apart (150/152). The first receipt of each pair differs from the
catalog only in retrieval time. For line 69, the different fields are the
original and archive URLs, CDX digest and retrieval time. These are the only
three receipts lacking a catalog match on every shared field. All 237 catalog
path/size/hash triples recur in the later [archival bundle manifest](../../liber-primus/handoff/archival-bundle.manifest.tsv).
Its [line 1551](../../liber-primus/handoff/archival-bundle.manifest.tsv#L1551)
repeats the 368-byte claim under the request-time path. This is a second
register, not an independent timestamp observation.

The original report's 764-file figure agrees with an older catalog: comparing
`06d5c93` with `009e924` gives 767 entries after adding the three Lane D
reports and updating `PROGRESS.md`. Both versions already list 348 CDX files.
The archived text claims in `lane_d.fetches.text_claims` (nine supporting
files) match after expanding LF to CRLF **in memory**. All 348 CDX bodies
match raw. Reproduce the catalog comparison with
`git diff 06d5c93 009e924 -- corpus/D-archives/MANIFEST.json`.

CDX status and replay HTTP status differ on **50** receipt lines (including
three unknown CDX statuses). Redirects and replay-layer responses make this
possible. In particular, an Internet Archive HTTP 503 HTML response obtained
during M09 has the same 11,832-byte size and SHA-256
`e084d527921708642a79724e9f0210da659bbc0905c6ce9a3a1f416e4628091c` as
manifest lines **33, 65, 72**. The preserved response identifies itself as
“Internet Archive: Temporarily Offline.” All three older receipts say HTTP
503, including a path ending in `.mp3` whose CDX record says 200. This is
evidence for a common archive error response, not the named content. The
old bodies are absent; only their **recorded fingerprints** were compared.

## January 7, 2014: why the timestamps differ

[CDX data rows 1–3](../../corpus/D-archives/cdx/onion_cu343l33nqaekrnw_to.json)
and [manifest line 156](../../corpus/D-archives/manifest.jsonl#L156) help explain
the timestamp in [D-C-06](../../corpus/D-archives/CONFLICTS-D.md#L250-L260).
The old collector's
[request code](../../corpus/D-archives/fetch.py#L34-L37) uses `urlopen`
with default redirect handling. Its [receipt](../../corpus/D-archives/fetch.py#L54-L63)
uses the requested timestamp and URL with the resulting body and headers.
M09 observed an [empty 302](raw/requests.jsonl#L7) from that HTTP replay to
the [14:03:33 HTTPS replay](raw/requests.jsonl#L6).
The latter matches the historical receipt on size, SHA-256, WARC source,
origin Date, Last-Modified, ETag and Content-Length. This supports a redirect
explanation; the actual 2026-08-19 redirect chain was not logged. There is
no basis here for dating the 368-byte body to 12:56:33. The two old direct
HTTPS failures at [line 25](../../corpus/D-archives/logs/fetch_fail.jsonl#L25)
and [line 27](../../corpus/D-archives/logs/fetch_fail.jsonl#L27) remain failures.

The 368-byte response has `Memento-Datetime` 14:03:33, origin `Date`
14:03:35 and `Last-Modified` 13:40:01. The corresponding 430-byte values
are 19:39:16, 19:39:18 and 19:30:01. Both Memento times match the respective
CDX rows; the 368-byte origin date is 4,022 seconds later than the 12:56:33
request token. Across 240 Wayback receipts, 51 have no origin `Date`, 48
equal the requested second and 141 differ. The JSON groups every line by
signed offset. Origin dates can reflect caches, server clocks or redirects;
an offset alone is not a correction. The [December correction](../../liber-primus/analysis/anend_hunt/FINDINGS.md#L72-L76)
and D-C-06 retain their historical wording. Use **14:03:33 UTC** for the
verified 368-byte replay and **19:39:16 UTC** for the 430-byte one.

Keeping the first row of each consecutive equal digest run in the current
64-row focal listing reproduces all 31 saved Lane D rows in order. Keeping
the first row of each consecutive equal URL key reproduces all three
[Round 43 rows](../../liber-primus/analysis/round43/F5-stored/cdx/onion-cu34-to.json).
That second selection keeps only the HTTP redirect for the root; both later
HTTPS 200s have the same URL key. In the other direction, the 12:56:23 HTTP
`robots.txt` redirect is in Round 43 and M09 but absent from Lane D. This
is a concrete example of two different partial views of one index.
