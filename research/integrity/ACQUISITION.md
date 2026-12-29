# M04 - Acquisition logs against later inventories

Offline cross-check of Lane A fetch records against `MANIFEST.json`,
`_sources.json`, the SHA-256 baseline, `SIGNATURE-TIMELINE.json` and the
G-forensics image register. No payloads extracted; committed bytes are
re-hashed directly.

## Counts

- Manifest items: **531**; `_sources.json` keys: **58**
- Payloads committed under Lane A: **63**; fetch records without committed payload: **468**
- Committed payloads verified (file hash = manifest digest = baseline): **61**
- Fetch log rows: TSV **1316**, ok **682**, error **612**, unparsed lines **1896**
- CDX index files: **15**
- Signature timeline: **56** signatures, **139** carried-by paths
- Forensics register: **486** targets, **288** digests

## Agreement

- `_sources.json` keys resolved by basename in Lane A: 58/58; unresolved: 0
- Resolved source paths absent from manifest: 58; manifest paths without a source record: 531
- Source-URL mismatches: 0
- Committed payload digest mismatches: 2; missing digest field: 0; not in baseline: 0
- Fetch-only records by top dir: {'2012': 10, '2014': 3, '2015-1033': 6, 'cijhho123': 447, 'ibotpeaches': 2}
- Log paths absent from manifest: 610 {'0x676f64_Cicada-3301': 19, '2017-1711141131131': 33, '2018-842659713': 4, 'BHQST_3301': 84, 'Hadyn_cicada': 61, 'cijhho123': 13, 'krisyotam': 351, 'micheloosterhof_cicada-2016': 3, 'scream314_cicada3301': 42}
- Manifest paths never appearing in logs: 0
- Carried-by files not found: 22
- Forensics digests absent from committed corpus: 100

## Limits

A fetch record without a committed payload means the bytes are not
offline-verifiable in this repository - not that the fetch failed. CDX
files are secondary index listings, counted not adjudicated. Error and
unparsed log rows are preserved verbatim in `acquisition.json`.
