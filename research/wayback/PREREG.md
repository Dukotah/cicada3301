# M09 — Wayback Archive Recovery and Provenance Verification

Registered 2026-12-30 before new archive requests and comparison output.
Base: Dukotah/cicada3301 `b5880fba14fa71a8be44b59648ec7aec019492c1`.
This is an independent descriptive archive follow-up to [#93](https://github.com/Dukotah/cicada3301/issues/93)
by maeguillermo2-lab and [Dukotah's reply](https://github.com/Dukotah/cicada3301/issues/93#issuecomment-8203015001).
M04–M08 were reviewed separately (open [#94](https://github.com/Dukotah/cicada3301/pull/94));
their code is not a dependency. Keep the original archive, inventories,
historical reports and 1,715-file preservation baseline unchanged. Store
new evidence separately here. No live origins, broad gateway discovery,
signature, puzzle or cryptanalytic work.

## Fixed comparisons

1. Request only the two specified public Wayback `id_` HTML replays of
   `https://cu343l33nqaekrnw.onion.to/` and check the historical HTTP
   redirect separately, without following redirects. Record UTC, URL, HTTP
   status, relevant headers (including Memento time and archive source when
   present), size and SHA-256 over unmodified response bytes. Require exact
   timestamp evidence, successful replay and the reported fingerprint before
   claiming an exact recovery. Retain different or unavailable outcomes as
   such. Never reconstruct bytes or use a nearby capture. Reported controls:

   | UTC token | bytes | SHA-256 from #93 |
   |---|---:|---|
   | 20140107140333 | 368 | `b9722427c162f3b2cc15ea5f9785ead5a5ba0ffb702010bcce85591e83fcf1dc` |
   | 20140107193916 | 430 | `75c2c847998a3ccab1e17c9d9b6f5606b484f6250e2dd48df3ac3145b76ad400` |

2. Attempt Wayback CDX `matchType=host`, no wildcard or collapse, all
   dates, schemes, paths and statuses. Retain raw responses and row order,
   distinguish errors and incomplete listings from successful empty lists.
   Count raw capture rows, contributing identifiers, distinct non-missing
   CDX digest **tokens**, and unique (timestamp, verbatim original URL)
   keys separately. Report against **402 / 13 / 17** without selecting
   hosts or dropping records to fit. Matching totals cannot establish equal
   populations: the issue supplies neither its 23 identifiers nor its rows.

   Independent panel of 23 (labels only, no claim of attribution): use
   the saved Uncovering Cicada wiki's `What Happened` 2012–2014 summaries
   (including post-2014) and `The second chance (2012)`; exclude the
   explicitly named SMS4TOR service. Include two further v2 labels listed
   without a `??` suffix at least once in the 2013 list of `CICADA 3301
   2014 PUZZLE FACTS PART 5`. The list itself warns of possible unrelated
   entries. Source: `corpus/C-community/wikis/uncovering-cicada/` exports
   `01780`, `00840`, `00000`. Fix the following identifiers before querying:

   ```text
   cu343l33nqaekrnw auqgnxjtvdbll3pv fv7lyucmeozzd5j4 avowyfgl5lkzfj3n
   q4utgdi2n4m4uim5 ut3qtzbrvs7dtvzp ky2khlqdf7qdznac sq6wmgv2zcsrix6t
   eq6emgv2ehsrix6t cginiziglyaobyph emiwp4muu2ktwknf xsxnaksict6egxkq
   p7amjopgric7dfdi pklmx2eeh6fjt7zf gbyh7znm6c7ezsmr y2wyuvrqraowagc5
   4l6uipnstbggwjyv erwfcsdvx6pm2rsk ll5afyskb6v6g7ga qw7mhchzvuq6f2mf
   wzwmcwmsk5cb7gjn e75g73jqcudlwcrn jhiwjjlqpyawmpjx
   ```

   For each, use the issue's `onion`, `onion.to`, `onion.city`, `onion.cab`,
   `onion.link`, `onion.direct`, `onion.nu`, `tor2web.org`, `tor2web.fi`
   suffixes as **archive query parameters only**. Record service limits and
   retries; stop on persistent denials. Supplementary public index witnesses
   must be labelled and kept out of the primary counts.

3. Compare exact keys and all attached metadata against Lane D saved CDX,
   timeline, manifest and failure records. Its historical domain queries
   used digest collapse and different hosts. Distinguish query scope from
   differences within shared coverage. Preserve duplicates, conflicting
   fields, redirects, failures and missing paths. Compare Round 43's saved
   `onion-cu34-to.json` (URL-key collapse) for the focal host. An index row
   is not a body, CDX length is not payload size, and equal digests alone
   do not prove equal captures, authorship or first publication.

## Acceptance

Provide deterministic offline JSON and a concise summary, input and code
fingerprints, explicit gaps, exact source/row witnesses and fresh-checkout
reproduction. Test exact and wrong-time/wrong-byte controls, duplicates,
conflicts, failure versus empty, preservation and tampering. Reject changed
inputs and unsafe paths. No statistical search, fitted threshold or null
model applies to these exact archival joins. A blocked acquisition is a
coverage limit, never an observed zero or a disproof of #93.
