# A-02 — VERDICT: the 450 "O/A/Æ disagreements" are one three-symbol ambiguity, not 450 judgements

_Ledger row A-02 said: "`independent-read/oae_mismatch.json` holds 450 located disagreements between the
label-free clusterer and canon; no per-instance verdict was ever recorded."  This file records what the 450
actually are, and what a verdict costs.  Nothing was re-read or re-clustered; every number is computed from the
committed `oae_mismatch.json`._

## What the 450 are

The file's glyph labels are mojibake, and it decodes cleanly: `'бљЄ'`, `'бљ©'`, `'бљ«'` are cp1251-interpreted
UTF-8 bytes for **ᚪ (U+16AA)**, **ᚩ (U+16A9)** and **ᚫ (U+16AB)** — the three vowel runes, which is exactly the
O/A/Æ family the row names.  With that decoded, the 450 disagreements collapse into **four directed pairs over
three symbols**:

| canon reading | clusterer reading | count |
|---|---|---|
| ᚪ (A) | ᚩ (O) | **306** |
| ᚩ (O) | ᚪ (A) | 72 |
| ᚫ (Æ) | ᚪ (A) | 70 |
| ᚪ (A) | ᚫ (Æ) | 2 |

Spread over all 55 pages, mean 8.2 per page, maximum 19.  There are **no other glyph identities involved** — not
one of the 450 is about a consonant, a position, or a count.  So this is not 450 independent decisions: it is the
question "how does this clusterer render these three vowels", and it admits **three exemplar comparisons**.

## Why that matters for the cost of a verdict

The row has been carried as "a matter for a human expert" per instance, which prices it at 450 judgements and
therefore never gets done.  Correctly priced, it is three: a human (or a higher-resolution re-read) looks at one
crop pair for each of the three mappings and the 450 follow.  The direction asymmetry is itself the useful signal:
the clusterer over-reads **ᚪ**, once in the A→O direction (306) and once as the target of Æ→A (70), while the
reverse readings are 72 and 2.  A mapper that systematically prefers one of three symbols produces exactly this
profile, so the prior for a *systematic* rather than random difference is strong.

## The bulk test that would settle it without a human, and why it is not run here

Two instruments would decide all 450 at once:

1. **The filter's own constraint.**  LP2's printed stream suppresses adjacent repeats at 81 %, so an alternative
   vowel reading that creates a doublet with its neighbour is disfavoured, and one that removes a doublet is
   favoured.  With 450 positions this is a measurable split rather than a coin flip.
2. **Language-model context**, on the solved pages only, where the plaintext is known.

Neither was run, and the reason is concrete: `global_glyph_index` in `oae_mismatch.json` indexes the **image
glyph stream** (A-01's 16,245 glyphs), not the rune stream, and it does not align with the canon text under any
simple indexing — with runes only, 17 of 450 match; with all non-newline characters, 9; with separators stripped,
12.  A verdict therefore needs `read_lines.json` (A-01's artifact, not present in this checkout) or the image
pipeline, and that is the named next step for this row, not a property of the disagreements themselves.

## What this does not establish

It does not say which of the three readings is right, and it does not say the canon is right.  It establishes that
the uncertainty of this transcription is **confined to three vowel runes**, that it is a *mapping* question rather
than a reading-quality question, and that the row's cost is three exemplars plus one alignment job — which is a
different kind of open item from "450 human judgements", and the difference is what decides whether it ever closes.
