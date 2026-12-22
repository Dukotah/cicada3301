# Letter-Wise Instruments, and What Round 50 Overstated

### Round 51: an armada against Liber Primus LP2

_2026-12-22. Five lanes: D1, I1, T1, S1 and R1. Every lane pre-registered (PREREG.md hashed before any real-text
output) and planted its own positive control. Ledger 452 → 461._

---

## Abstract

Round 50 found that LP2's printed word lengths are English word lengths counted in **Latin letters**, not runes.
Round 51 asked three questions:

1. Did that finding break the instruments?
2. Does the model built on it (M3L) decode anything?
3. Did Round 50 overstate anything?

**LP2 is not solved.** No lane produced readable plaintext, and nothing went to the oracle.

1. **The standing instruments survive the letter-count discovery** (I1, D1). The beam and screen were built for
   digraph-rune English. They still read letter-wise English: `beam_v3` power is 0.98 at 60 runes and 1.0 from 120,
   and the standing pipeline recovers 358/360 letter-wise plants. The margin over the bar shrinks by 1.3–3.8, so I1
   added two letter-wise registers (panel-R51-14), which win back 1.1–2.9. **No standing ≥ 60-rune negative is voided.**
2. **M3L as a decoding prior buys almost nothing** (D1). It gives about +5 % power at 24–36 runes, is equal at 60,
   and is weaker at 120 and above. A re-adjudication of 14.67 M structural-start trials at 240 runes gave best z 5.48
   against a bar of 9.51; the real score tail sits at or below the matched null's. **Negative.**
3. **Two Round 50 claims were overstated** (R1, red team):
   - "Exactly one program fits everything but T7." With letter-wise spacing, the coin, picker and deletion models
     fit too. M3L is favoured only ~7–9:1. **M3L is the leading model, not an identified one.**
   - The spacing-unshuffle test is near-blind on LP1-style plaintext (power ≈ 0.05–0.09). Its negatives cover
     novel-like prose only. The OEIS power is 0.69, not 0.75.
   - **The letter-count finding itself held (NO-ERROR-FOUND):** pooled G 24.7; the best non-English register scores 152.
4. **The exact PRNG side-channel test is now much wider** (S1): 1.32×10⁹ seeds across 9 generators under the
   i.i.d. draw→length model, with 0 first-stage passes. This test is exact and works for any plaintext.
5. **T7 is still unexplained** (T1). No natural register, style mixture or leak fingerprint reproduces it (best
   p = 0.001). There is one weak, post-hoc lead with a checkable prediction (§5).

The verdict is unchanged: LP2 is **OTP-class**. The instruments are now verified against the letter-wise process
that Round 50 found, so a future candidate key will be read by an instrument with measured power on that process.

---

## 1. Why these five lanes

Round 50 changed the model of how LP2 was made. Doctrine rule 1 says to aim at the instrument before the space,
so the first question was whether the instruments still see the plaintext the new model implies.

| lane | question | type |
|---|---|---|
| D1 | Does an M3L-aware decoder add power, and does it find anything? | instrument + re-adjudication |
| I1 | Do the standing screen, beam, panel and bars still have power on letter-wise plaintext? Which old rows depend on rune-counted spacing? | instrument audit |
| T1 | Can any natural register, style mixture or leak model produce T7? | anomaly |
| S1 | Resume the PRNG spacing side-channel: more generators, more seeds, more layouts | finite space |
| R1 | Red-team every Round 50 headline | audit |

During the round the coordinator relayed R1's mid-round power result to S1 and D1. S1 re-prioritised to the
exact i.i.d. test (PREREG Addendum B, hashed); D1 reported power under both M3L and coin-filter plaintext.

---

## 2. Red team of Round 50 (R1)

| Round 50 claim | verdict | detail |
|---|---|---|
| Printed lengths are Latin-letter counts | **NO-ERROR-FOUND** | English letters: pooled G 24.7, best single text 13.9 (p 0.24). Best non-English register is Dutch digraph runes at 152; Latin ≥ 767, Greek 232, OE 204. Best rune-counted English 117. Y-for-TH 185; vowel-drop ≥ 2,246. |
| Only M3L fits everything but T7 | **FOUND-ERROR (overstatement)** | The rivals in Round 50 used rune-counted spacing. Given letter-wise spacing, the coin, picker and deletion models fit all statistics but T7. M3L is favoured 7–9:1. Best separating statistic: power 14 %. P(D ≤ 86 \| M3L) = 0.085. |
| OEIS skip-aware negative, power ~0.75 | **HOLDS, power restated** | Early stopping costs ≤ 4/500; beam 8 = beam 4. An alternative tail fit gives bar 7.84 (7.44–8.26), and the real 7.17 stays below. Power is 0.69 letter-wise and 0.66 LP1-style. |
| Unshuffle negative (bar 10) | **FOUND-ERROR (power)** | The bar was conservative (family-wise 5 % is 8.4–8.9). But a correct seed on LP1-style plaintext scores z 3.2 ± 4.1 (6.1 ± 2.9 with 2012–13 texts). The negatives cover novel-like prose only. |

**Consequence.** Round 50 said "the 86 doublets mark word starts". That is true only if M3L is true. Under the coin
model, doublets carry no position information. Decoders here are therefore run and powered under both models.

Correction notes have been added in place to `round50/PAPER.md`. Nothing was deleted.

---

## 3. The instruments on letter-wise plaintext (I1, D1)

**Letter → rune map.** One Latin letter becomes one rune. K and Q map to C, V to U and Z to S. The digraph runes
(TH, NG, EA, OE, AE, IA, EO) are never used. This is the M3L plaintext.

**Standing pipeline power (I1).**
- Screen alone, 500 plants per cell: `pf_v4_12` passes 0.968–0.994 on letter-wise M3L and coin plants.
- Full path, 60 M3L plants per cell: 358/360 at L = 120 and at L = 240. Both misses are at the screen. The lowest
  true-key score is 14.46 against a bar of 10.49, and median recovery is 1.00.
- Median margin at L = 120 is 6.2–7.7 letter-wise vs 8.8–9.0 for the digraph twin: 1.3–2.6 smaller. At L = 240 it
  is 2.3–3.8 smaller.

**New registers (I1).** EN_LETTER and LA_LETTER join the 12-register panel to make **panel-R51-14**
(`build_panel14.py` rebuilds it byte-identically; the models are gitignored). They are correlated with EN_MODERN
(ρ 0.62) and LATIN (ρ 0.57) and win back 1.1–2.9 of margin. Screen `pf_v4_14` thresholds are 7.590/7.567 (FPR
8.8e-4). The bar shifts are small: bar14 is 10.678/10.607 at L = 120. The new registers are argmax on 12 % of
wrong-key decodes, so they do not inflate false positives.

**M3L-aware decoder (D1).** D1 built a decoder that knows M3L: it clears the filter at hypothesised word starts and
uses a letter-wise LM with a space symbol.

| length | D1 median z vs `beam_v3` letter-wise |
|---|---|
| 24–36 | +0.4–0.5 (~5 %) |
| 60 | equal |
| 120–240 | below (26.1 vs 29.3 / 31.0) |

Coin-filter plaintext costs only 1–3 % of z. Plants were recovered 12/12 (M3L) and 8/8 (coin).

**Re-adjudication at L = 240** (D1, status negative). 14.67 M trials at structural starts:

| family | trials | best z |
|---|---|---|
| numeric streams incl. φ(p), English | 8.36 M | 5.48 |
| numeric streams, Latin | 4.18 M | 4.78 |
| LP1 keys, keywords, shifts | 0.33 M | 4.69 |
| hashed Cicada phrases | 1.80 M | 5.35 |

The bar was 9.51 and the matched-null maximum 5.08. The real tail sits at or below the null: 37 trials at z ≥ 4
against 55 in the null.

**Re-runs with letter counts (I1).**
- R8 SKELETON (printed lengths against a resident corpus): 565/2,896, chance level (shuffled max 569). It was 584
  with rune counts. **Negative.**
- R45-W1 multiset: G 29.9, p 0.86. Rune counts had given 122.2, p 0.052.
- 2-length share: LP2 15.5 % sits inside English letter-count windows (p 0.14). The "deficit" is gone.

**Rows that depend on in-order spacing (I1 audit).** The word-indexed key-schedule rows are:
- R37-C1-U2 U2b
- R37-C1-U3
- R38-C1 WORDNET/FREQRANK
- R39-C1
- R38-C2-G3
- the R47-L2 rows
- R41-C1-R14 (order caveat)

These rows are still valid if the spacing is in order and letter-wise. They have **zero power** if M3L's shuffle
is true, or if digraph plaintext is printed with letter-counted lengths. In that case the printed word starts fall
on true starts only 47 % of the time after 10 words. They are flagged as conditional, not voided. The R44 7-gram
row needs restating, not re-running.

---

## 4. The PRNG spacing side-channel (S1)

**Idea.** If the decoy spacing was drawn by the same seeded generator that made the key, the spacing alone
identifies the seed. No plaintext is needed.

**Controls.**
- `sh2.c` matches real CPython 3.14, numpy 2.4.6, Perl List::Util 1.63 and PHP 5 on the real glibc stream.
- i.i.d. plants: 24/24 recovered across 9 generators.
- Unshuffle plants: 30/30 at the exact seed (z 16.5–32.4); the highest wrong seed scored 6.25.

**Draw → length (i.i.d.). Exact, plaintext-free, power ≈ 1.**
- 1.32×10⁹ seed-runs, **0 first-stage passes**. No wrong seed matched more than 30 of the 64 test words.
- Covered over the full 2012–14 time window and all seeds < 2²⁵: Perl/drand48, glibc, PHP 5 mt_rand (time
  window now complete), numpy, C++ mt19937, bash 4.2/5.0, MSVC.
- Python 2.7 over small seeds.
- The interleaved model (length draws mixed with key draws) for 5 generators.

**Unshuffle. Power depends on the plaintext style.**
- Small seeds < 2²⁰ plus 2012–14 dates, for Python 2.7, Python 3, numpy, Perl and PHP; 7 layouts (whole text,
  8 sections, 55 pages, two word-splitting conventions). Best z 8.02.
- Perl and PHP whole text up to 2²⁵: best z 7.74.
- Both are below the family-wise bar of 8.4 and the fixed bar of 10.
- **Coverage is novel-like prose only.** On LP1-style plaintext P(z ≥ 10) ≈ 0.05–0.09.

**Not covered.**
- Unshuffle: Python 3 and numpy over the time window; Python 2.7 above 3.1 M small seeds; section/page layouts
  beyond 2²⁰.
- Draw → length: Python 3 `randrange` and numpy `randint`; interleaving for mt19937/bash/MSVC; full 2³² seed
  ranges; auto-seeded and float-time seeds.

---

## 5. T7 (T1)

T7 is the lag-1 autocorrelation of doublet gaps: 0.380 in LP2.

**Q1: can plaintext style produce it?** No.
- 95 registers × 4,000 replicates: best P(T7 ≥ 0.380) = 0.001, pooled 0.00023.
- Concatenated style mixtures at change-point scales of 300–3,000 letters: ≤ 0.00075.
- Constant-rate chance: 0.00058.
- Natural word-density varies too little. Reaching T7 at p ≥ 0.05 would need a long/short mean-word-length ratio
  of ≥ 3.2 in ≤ 4 blocks. Real prose varies by a factor of only 0.01–0.08 (CV).

**Q2: does any leak mechanism leave a fingerprint?** No match among 17 literal encoders.
- Only "reset at word starts" gives the ~19 % leak rate without a fitted parameter.
- The difference-profile shows non-flatness at p = 0.037. Only Latin mod 26 with transliteration matches it, and
  that model is ruled out (D 278 vs 86; unigram χ² ~7,100).

**Exploratory lead.** This lead is post-hoc and weak.
- **The model.** A "partial reset" mode clears the filter at only 10–20 % of word starts. This reproduces T7 and D,
  but it has 2 free parameters plus a free location, and it was chosen with T7 in view.
- **Where it fits best.** The best single stretch is runes **2750–4375**. Its rate-change test gives p = 0.34, so it
  is not significant on its own. At that size the model produces T7 only about 1 % of the time.
- **Prediction.** If a candidate key is ever found, the filter in that stretch should stay on across word
  boundaries. It should clear only near sites 3139 and 3851.
- **Testing.** Recorded as a prediction to check against any future candidate key, not as evidence. A
  ciphertext-only test has no power here.

---

## 6. Housekeeping found this round

- **Mislabelled corpus.** `liber-primus/analysis/latin/latin_12472.txt` is French (Project Gutenberg, *Bataille de
  dames*), not Latin. It is used only by the length-match library searches (`round49/W2-lenmatch/results.json`,
  `round50/L3-authorprogram/lenmatch_letters.json`), not by any panel register. Those two results' "Latin" column
  includes one French text. The file is kept; this note is the correction.
- **Glyph-width bias.** The glyph-width bias at line starts (R50-L5) and the page-turn word joins in `r49lib` (32
  words) remain recorded. No Round 51 result depends on them.

---

## 7. Ledger

| row | status |
|---|---|
| R51-D1-M3L-DECODER-READJUDICATION | negative |
| R51-I1-LETTERWISE-REGISTERS | measured |
| R51-I1-STANDING-POWER-LETTERWISE | measured |
| R51-I1-SKELETON-LETTERCOUNT | negative |
| R51-I1-MULTISET-LETTERCOUNT | measured |
| R51-I1-PRINTED-LENGTH-INVENTORY | audit |
| R51-T1-T7-WORDDENSITY-LEAKFINGERPRINT | negative |
| R51-S1-SIDECHANNEL-RESUME | negative |
| R51-R1-REDTEAM-ROUND50 | audit |

Every negative row has a passed positive control. `round51/ledger_rows.py` merges the lane rows (452 → 461).

---

## 8. What moves the needle next (Round 52 plan)

The instrument side is now in good shape. The open problems are the key-generating process and T7.

1. **Separate M3L from the coin model.** Their best separating statistic has 14 % power. Look for a statistic with
   real power before building anything else on "doublets mark word starts". Candidates are the joint distribution
   of doublet position within printed words, combined with the line-start glyph bias as a covariate.
2. **Finish the exact side-channel.** It is cheap and works for any plaintext. Cover Python 3 `randrange`, numpy
   `randint`, interleaving for mt19937/bash/MSVC, and the full 2³² range for the 2–3 most likely generators
   (PHP 5, Python 2.7).
3. **Get a register-matched unshuffle statistic,** for example a punctuation-aware or LP1-trained length-order
   model, before spending more compute on unshuffle seeds. At present it is blind on the plaintext style that
   matters.
4. **Use the S2 C engine (grind27) with panel-R51-14.** All future key-space work should be adjudicated on the
   14-register panel with bar14.
5. **Restate the conditional rows** listed in §3 as conditional on in-order spacing, and restate R44.
6. **T7.** Test the partial-reset prediction (§5) against any candidate key before accepting it. Look for a
   mechanism with fewer free parameters.

---

## 9. Reproducibility

Each lane folder has PREREG.md, a prereg hash, RESULTS.md, results.json, ledger_row.json and the scripts.

Rebuildable artefacts are gitignored, each with its own `.gitignore`:
- D1: `out/` and the LM `.npy` files
- I1: `models/`
- T1: `texts.npz`
- R1: `corpora/` (fetched by `fetch_corpora.sh`, sha256 in `corpora_sha256.txt`)
- S1: the compiled binaries

The CI gates were run before commit.
