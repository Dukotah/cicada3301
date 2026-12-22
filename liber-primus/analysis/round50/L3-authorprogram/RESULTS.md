# R50-L3 AUTHOR-PROGRAM — RESULTS

_2026-12-21. PREREG.md was written and sha256-stamped (`prereg.sha256`) before any confirmatory run. Exploratory work
done first is labelled as such. **No solve and no readable plaintext.** No CROSSER.md._

## Headline

1. **The printed word lengths are Latin letter counts, not Gematria Primus rune counts.** This was pre-registered as
   P1 and **CONFIRMED on 5 of 5 held-out texts**. LP2's length multiset fits English counted as `len(word)` far
   better than English counted in GP runes with digraphs (ΔlogL +54 to +139 nats). This explains the "2-rune-word
   deficit": LP2 has 15.5 % two-rune words, letter-count English has 16–21 %, and rune-count English has 23–29 %,
   because THE = ᚦᛖ has 2 runes but 3 letters. **LP1 is different:** its printed lengths are rune counts (739 of 739,
   R49-W2). So LP2's spacing did not come from LP1's "transliterate the English, keep the spaces" route.
2. **Exactly one zero-parameter program fits every statistic except T7.** Call it M3L. The plaintext is English
   transliterated one letter per rune (no TH/NG/EA digraph runes). The key-skip no-repeat filter is cleared at every
   true word boundary: either each word is encrypted in its own call, or a space symbol passes through the filter. The
   printed spaces are the true letter-count lengths in shuffled order. M3L predicts D = 103 [79, 137] doublets
   (LP2: 86, at the 4.9th percentile). It reproduces the 23 of 86 doublets that fall across a printed gap, the
   orderless lengths, f2 and the mean length.
3. **T7 is still unexplained.** Every program that fits D reaches T7 ≥ 0.380 in 0 of 400 replicates (M5: 1 of 400).
   Neither session mixtures nor punctuation or line resets produce it. The low-doublet stretch at runes 2739–4388
   contains normal printed-word density (mean length 4.36) and crosses the section boundary at 3612.
4. **Decoder consequence: no new transition algebra is needed.** The key-skip relation in beam_v3 is a superset of
   M3L's, and a planted M3L text with the known key was read at 100 % (6 of 6 per cell). What changes is the
   **register** (plaintext written letter by letter) and **any instrument that uses printed lengths**: those must use
   letter counts. The in-order library search redone with letter counts found nothing (P5).

## Mechanism table (`sim.py`, `sim_results.json`; 400 replicates on real English windows; mean [0.5 %, 99.5 %], p = fraction of sims below LP2)

LP2: D 86 · fraction across printed gaps 0.267 · T7 0.380 · MI z ≈ 0 · f2 0.155 · mean length 4.47 · triples 0 · unigram χ² 26.4 · bigram χ² 841.

| program | D | frac across | T7 | MI z | f2 | mean len | outside 99 % |
|---|---|---|---|---|---|---|---|
| M0 coin, true spaces | 85.8 [63,109] .52 | .25 .65 | −.015 [−.25,.30] **1.00** | 16.5 **.00** | .239 **.00** | 4.04 **1.00** | T7, MI, f2, len |
| M1 coin, shuffled lengths | 85.9 .52 | .24 .68 | **1.00** | 0.10 .59 | .237 **.00** | 4.05 **1.00** | T7, f2, len |
| M2 word-reset, true spaces | 112 **.007** | 1.00 **.00** | **1.00** | 18.8 **.00** | **.00** | **1.00** | 5 stats |
| M3 word-reset, digraph, shuffled | 111 [82,138] .019 | .25 .68 | **1.00** | .07 .61 | .237 **.00** | 4.03 **1.00** | T7, f2, len |
| **M3L word-reset, letter-wise, shuffled** | **103 [79,137] .049** | .23 .82 | **1.00** | −.18 .66 | **.172 .14** | **4.31 .79** | **T7 only** |
| M4 punctuation reset | 16.4 **1.00** | | .95 | | **.00** | **1.00** | D, f2, len |
| M5 Z4 picker m = 36 | 89.6 .35 | .25 .63 | **.998** | −.30 .72 | **.00** | **1.00** | T7, f2, len |
| M6 sections strict w.p. q = 0.22 (1 fitted) | 86.9 [32,138] .49 | .25 .66 | **1.00** | .06 .60 | **.00** | **1.00** | T7, f2, len |
| M7 delete 18.7 % (F2) | 87.6 .42 | .25 .67 | **1.00** | .07 .59 | **.00** | **1.00** | T7, f2, len |
| M8 reset at each printed line | 20.5 **1.00** | | .97 | | **.00** | **1.00** | D, f2, len |

Triples, unigram χ² and bigram χ² are inside the bands for every program (full numbers in `sim_results.json`).

How to read the table: f2 and mean-length failures belong to the **spacing step**, not to the leak. M1, M5, M6 and M7
would pass f2 and mean length with letter-count spacing. On the ciphertext, M1/M5/M7 cannot be told from M3L
(R48-M1 addendum: they are the same law of increments). What M3L adds is that **it has no free parameter**: D follows
from the word count. It reads the printed word count (2,896) as the true word count, which predicts
2,895/29 = 99.8 doublets. LP2 has 86 (P4: two-sided Poisson p = 0.18, not rejected). Under that reading, R48's
"6–8 silent symbols in a 35–37-symbol alphabet" is simply the space character, since 1/4.47 ≈ (m−29)/(m−1) at m ≈ 36.

## Pre-registered predictions

| id | prediction | measured | outcome |
|---|---|---|---|
| P1 | LP2 lengths fit letter counts better than rune counts on ≥ 4/5 held-out texts | 5/5. King in Yellow +75, Mabinogion +91, Self-Reliance +79, Book of the Law +139, LP1 plaintext +54 nats | **CONFIRMED** |
| P2 | doublets per page track printed words (zero-parameter, local word reset) | ΔlogL(WR − coin) = −2.14; corr(doublet rate, word rate) = −0.26 | local WR **disfavoured**; consistent with globally shuffled lengths |
| P3 | T7 percentile under the surviving programs | 0/400 for M3L, M1, M6, M7; 1/400 for M5 | T7 **unexplained** |
| P4 | D ~ Poisson(2,896/29) | 86 vs 99.9, p = 0.18 | WR **not rejected** |

Follow-ups. Descriptive ones were not pre-registered.
- **P1 absolute fit** (`p1_gof.json`). Neither convention fits exactly. G = 87 for letter counts vs 255 for rune
  counts (both p < 0.001 against pooled held-out English). The letter-count residual is an excess of long words
  (7, 8, 10, 11, 12+). Exploratory: letter-count English with about 6 % of spaces dropped (merged words) reaches
  G = 24 on 11 df (`p1_merge.json`). A register with longer words would do the same.
- **P5, follows from P1** (`lenmatch_letters.json`). This repeats R49-W2's in-order exact-run search using letter
  counts. Across 126 library texts (12.0 M words) there are **0** runs of 14 matching lengths, against 0.079
  expected. The control (a 45-word planted run) was found whole. Letter-count spacing is not copied in order from
  any library text.
- **Shuffle scope** (`page_shuffle.json`). The between-page variance of mean printed length sits at the 72nd
  percentile of a global shuffle and the 54th of real text. It cannot tell a global shuffle from a local one.
- **LP1 continuity** (`explore.log`, exploratory). LP1's ciphertext pages have normal doublet rates (for example
  14 vs 13.6, 9 vs 11.0). The LP2 filter is new in LP2.

## Implied decoders

- **M3L (best).** The transition algebra is key-skip inside words and none at true word starts. beam_v3's
  `keyskip` relation allows a skip wherever the coincidence holds, so it is a strict superset and represents M3L.
  C11's hidden-step decoder is not needed: no symbols are lost. The planted check (`planted_decoder.py`, known key,
  400-rune plants from war/kjv) gave 100 % rune accuracy for letter-wise and digraph plants under both LMs (6 of 6
  each). With the key known, the LM barely matters. **The gap is in key search and adjudication.**
  1. Add a **letter-wise English register** to the panel. A proxy trigram LM trained on digraph English scores
     letter-wise English at z = 21.5 above random, against 23.5 for digraph English (`register_check.json`). That is
     degraded but not blind, so panel-R36 negatives are probably not voided, but their margins shrink. The
     transliteration-based quadgram scorer in `adjudicate` sees letter-wise text as plain English.
  2. Rebuild every **printed-length instrument** with letter counts. R49-W2 is done here as P5; R8 SKELETON, R45-W1
     and length-scheduled key lanes are not.
  3. Under M3L, each doublet marks a true word start: its second rune begins a plaintext word. That gives 86 free
     segmentation anchors to any word-level decoder or crib-dragger. This is not yet exploited anywhere.
- **Spacing step.** "Shuffled true lengths" and "lengths drawn by a PRNG from a letter-count table" cannot be told
  apart here. That question goes to L1, which should **use `len(word)` on Latin text, not GP rune counts**, in any
  table-based spacing generator.

## Limits

Ten programs make up a finite list. English only for the spacing convention. The plaintext windows come from four
novels and the KJV. The T7 test statistic is fragile (R45: one extra doublet removes it). M3L's D percentile (4.9 %)
is inside the band but low.

## Files

`PREREG.md`, `prereg.sha256`, `l3lib.py`, `explore.py`/`.log`, `sim.py`/`sim.log`/`sim_results.json`,
`predict.py`/`predict_results.json`, `p1_gof.py`/`.json`, `p1_merge.py`/`.json`,
`lenmatch_letters.py`/`.json`/`.log`, `planted_decoder.py`/`.json`, `register_check.py`/`.json`,
`page_shuffle.py`/`.json`, `results_build.py`, `results.json`, `ledger_row.json`.
