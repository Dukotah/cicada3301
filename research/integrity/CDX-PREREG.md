# M07 · Saved CDX capture-index provenance — registration

**Registered December 30, 2026, before implementation or experiment output.**
Starting revision: `f8a51d2a284dee354817bdf280ef37243e89e3e8` on local
`master`. This file and the M07 backlog entry will be committed before the
new experiment. The immutable registration commit, not a rewritten date or
an armada issue, is the pre-output record. No external claim is made.

## Question and routing

Which acquisition references have an **exact timestamp + original URL**
witness in the saved Lane A CDX indexes, and what do those witnesses actually
say? Which references instead have other-timestamp witnesses, no witness,
or an unsupported capture-URL format? What prevents treating index listings
as proof of acquired payloads or publication dates?

M01–M06 are complete. The locally committed `docs/ARMADA-ROADMAP.md` marks
Round 53 / C29 / G3 claimed; its Round 61 / C37 dependency is at least six
filed Rounds 52–60, also stated in `CHALLENGES.md`. No such round folders are
committed at the starting revision. Neither route is taken. M04 counted CDX
rows/hosts only and M06 explicitly excluded their adjudication. This is new,
non-cryptanalytic archival work, not an armada round or `CONTRACT COMPLETE`.

## Fixed input scope

- The existing M02-A `research/integrity/SHA256.jsonl`, pinned at SHA-256
  `fcbaa4458a34cda771ad493f2150bab8bd2a6e6e382a75328a3836d6c5d16311`.
- Only its registered `corpus/A-primary-artifacts/_logs/cdx_*.txt`, original
  `MANIFEST.json` and `_logs/*.tsv` files. The 15 CDX filenames are already
  documented by M04; no inventory is regenerated or source URL refreshed.
- Reuse M06's unchanged input/path/serialization helpers, with helper-code
  SHA-256 `30933cf09d0932915b95881ff1675741d6d16055cd987d40d153ce575902e6f5`.
  Do not rerun M06's acquisition audit as the new experiment.
- Ignore additions outside this pinned scope. Read all evidence from the
  supplied `--root`; reject changed or missing registered inputs and
  links/reparse points. Original evidence stays byte-for-byte unchanged.

## Fixed method

1. Retain every nonblank CDX line with original input path, 1-based physical
   line witness and raw text. Preserve undecodable bytes losslessly and label
   them. The expected six columns, as already visible in the inputs, are
   timestamp, original URL, MIME type, HTTP status, digest token and CDX
   length. Keep malformed/unknown lines as evidence, never silently drop them.
2. Validate the 14-digit Gregorian timestamp and field shapes. A `-` is
   missing information, not zero or success. Keep `warc/revisit`, redirects
   and HTTP errors distinct from ordinary 2xx records. A digest's format is
   not evidence that the corresponding payload is available or authentic.
   CDX record length is not a measured local payload length.
3. Retain every manifest `source_url` and `effective_url`, and each TSV URL,
   with path, source index or line and reported labels/dates. Distinguish
   non-Wayback URLs, unsupported wrappers and valid capture references.
   Recognize explicit 14-digit Wayback capture URLs, with their modifier
   retained; preserve the original URL substring verbatim. Do not URL-decode,
   lowercase, remove a port/slash, equate HTTP with HTTPS or apply fuzzy joins.
4. Join valid references to all exact `(timestamp, original_url)` CDX rows.
   Retain duplicates and equal timestamps. If none match, report the absence
   **from these saved indexes**; separately list same-original-URL captures at
   other times, without substituting one. A successful replay fetch and a
   successful original-host capture are different claims, not interchangeable
   HTTP verdicts.
5. Publish a separate deterministic JSON report, checker and results note.
   Include the full input fingerprints, exact checker/helper version,
   counts, positive and negative findings, and limitations. Default operation
   compares only; `--write NEW_FILE` requires a new destination outside the
   original-evidence roots. No original inventory, previous milestone report,
   cryptanalytic ledger or archive payload is edited.

## Controls and finish line

Before trusting joins, plant fixtures for exact and missing captures,
same-original/other-time captures, URL case/scheme/encoding/slash/port
differences, tied/duplicate timestamps, conflicting duplicate records,
HTTP errors, redirects, missing fields and revisits. Malformed timestamps,
field counts and digest/length shapes must remain visible and must not
support exact matches. Also test invalid UTF-8, uncapped lists/long lines,
changed/missing inputs, unsafe/duplicate paths, links, root isolation,
read-only comparison and write protection. A match is index corroboration
only, never promoted to signature validity or independently dated publication.

Run the complete required suites before committing:

```sh
python -B -m unittest discover -s research/integrity
cd liber-primus
python -B -X utf8 tests/validate.py
```

Reproduce the new report byte for byte in a separate local Git export using
only committed evidence and the new checker/tests. Record timing outside the
deterministic JSON. Verify the original M02-A baseline without rewriting it.
Update `research/STATUS.md`, `research/BACKLOG.md`, `README.md`,
`docs/HISTORY.md` and `liber-primus/PICKUP-HERE.md`. Commit directly to local
`master`, without branches, PRs or pushing.

## Explicit exclusions

No network, payload retrieval, execution of archived scripts, extraction of
downloaded archives, cryptanalysis, cipher-instrument changes, seed search,
reconstruction of missing evidence, nearest-capture selection, publication
date inference, or authentication of secondary indexes. Saved index absence
does not establish historical absence from the Wayback Machine.
