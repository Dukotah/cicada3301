# C20 tier 1 — reveal record (crossed 2026-12-14, recorded 2026-12-15)

Tier 1 was crossed twice, independently, one calendar day after C20 opened. Per the reveal
policy in `CHALLENGES.md` (a tier is revealed when it is cracked and the method reviewed),
this file records everything the crossings established and the verification trail. Ledger
row: `R49-C20-TIER1-CROSSED`.

## The two crossings

| order | who | when (UTC, 2026-12-14) | form | verified |
|---|---|---|---|---|
| 1st | **RETSAM3301** + Dingzhen ([#49](https://github.com/Dukotah/cicada3301/issues/49)) | 05:38 | sealed salted digest, plaintext withheld to avoid spoiling the tier | 2026-12-15: sha256(`C20-T1/RETSAM3301/2026-12-14:` + canonical two-digit stream) recomputed here against the confirmed plaintext = `9272970926d3c90f9bfe9d5de622f6a9f904edf9d70e716e98a6000f67266a45` — **exact match**, so they held the committed plaintext at that timestamp |
| 2nd | **mak777uh** ([#50](https://github.com/Dukotah/cicada3301/issues/50) → [#52](https://github.com/Dukotah/cicada3301/issues/52)) | 17:00 | open reading, `tier1_read_full.txt` in [mak777uh/cicada3301](https://github.com/mak777uh/cicada3301) `liber-primus/analysis/c20/` | run here through the committed checker from this tree: 1,881 runes, 19/19 blocks, `FULL MATCH`, exit 0 |

Both match the pre-committed `plaintext_sha256`
`132773a4419afcc850448b8e470537ff837a10b7a666542403642f919a8eecdd`
(`challenges/c20/COMMITMENTS.json`, committed 2026-12-13, before any submission).

## What the crossings established about the construction

- **Plaintext:** 1,881 runes (1,889 printed − 8 spliced interrupters), 19 blocks of 100
  (last block short). The text itself lives in mak777uh's reading file; it is not
  reproduced here so the block-decoy structure of the other tiers stays uninformative.
- **Key:** period 8, cycle `[20, 23, 19, 24, 4, 10, 6, 3]` — which, read out as Gematria
  Primus letters, spells **MARIGOLD**, rotated to start on L. The maker's convention is a
  memorable English word in runes, not a random vector. Neither crosser was told this;
  both recovered the cycle blind (lag-8 coincidence peak / quadgram climb).
- **Interrupters:** 8 of the 79 printed `ᚠ` runes are spliced interrupters that consume no
  key symbol, at printed positions **77, 84, 306, 325, 977, 1169, 1700, 1845**. The other
  71 are real ciphertext with value 0.
- **Advance accounting** (mak777uh, read off the recovered plaintext): 1,829 one-symbol
  key steps + 51 two-symbol steps = 1,932 key symbols consumed; every `(c − p) mod 29`
  falls in the cycle; nothing left over.
- **An instructive nonuniqueness:** RETSAM3301's path description says the 51 extra
  advances sit where the skipped step would have repeated the previous rune; mak777uh's
  measurement of their own path finds **0/51** satisfy that strict condition and 16/16
  would-be doublets printed. Both paths re-encode all 1,889 printed runes and both hash-match.
  The digest certifies the **plaintext**, not the advance schedule: several schedules
  produce the same printed stream. (This is the same lesson as C13's COLLIDE row, met in
  the wild within a day.)

## What is still sealed

The generator source (`generator_sha256`
`in COMMITMENTS.json`), the tier-1 parameter preimage (`params_sha256`, salted with a
private 128-bit nonce) and tiers 2–3 remain sealed on the machine that generated them.
When the generator is revealed (per policy: tiers crossed + reviewed, or 12 months after
2026-12-13), anyone can check that its hash and the tier-1 parameters reproduce
`tier1.txt` and the committed hashes exactly. `reopens_if` on the ledger row covers the
case where they do not.

## What tier 1 measures, honestly

A **published** construction family of LP2's shape — periodic-keyword Vigenère through an
LP2-band doublet filter with spliced interrupters, keyword outside every list this repo
holds — fell in under a day to two independent outside pipelines given only the
ciphertext and the family name. Our own blind baseline read 0/3 tiers. So the open
question C20 was built to ask now has a sharp edge: **tiers 2 and 3 are untouched**, and
whatever Liber Primus 2 is, it is not tier 1.
