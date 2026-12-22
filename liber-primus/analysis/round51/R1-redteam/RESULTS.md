# R51-R1 RED-TEAM: results (2026-12-21)

_Audit lane, targeting Round 50's newest claims. Every verdict comes with numbers. This is an audit: there was no
PREREG, and each test's criterion is stated next to it. No key sweep was run and nothing was decoded, so there is
nothing to send to the oracle._

## Verdicts

| # | R50 claim | test | verdict | numbers |
|---|---|---|---|---|
| 1 | Printed lengths are English **Latin-letter counts** | Same G as L3/L5 (LP2's 2,896 lengths, classes 1–12+, df 11). Compared against: 17 non-English corpora × {native letters, folded letters, GP runes with digraphs, runes without digraphs}; English under 9 alternative conventions; 6 smooth decoy tables; 205 library texts (`t1_registers.py`) | **NO-ERROR-FOUND** | English letters: pooled G 24.7; 7/205 texts G < 30; best **13.9** (Ovid, Riley prose; p = 0.24, an exact fit). Best non-English: **152** (Dutch, digraph runes), then Dutch letters 176, Old English 204, Greek (native) 232, Latin ≥ 767, Esperanto ≥ 385, Welsh ≥ 1,170. Best rune-counted English text: 117. Y-for-TH 185, vowel-dropping ≥ 2,246, dropping THE/A/AN 82. Hyphen and apostrophe conventions are neutral (21.9–22.9). Best smooth table: log-normal (2 parameters) 85; dictionary types 6,046 |
| 1b | L3's long-word residual | Same G, by register and with 1-parameter extensions | descriptive | The excess is **register-specific, not structural**. Ovid prose (heavy on proper names) G 13.9 with no extra parameter. War and Peace with 2 % of spaces merged: 16.8. Pooled tokens plus 3 % dictionary types: 14.5. These three cannot be told apart |
| 2 | "**Exactly one** zero-parameter program of ten fits all but T7" | L3's own simulator rerun like-for-like, with **letter-wise** plaintext for the rivals, 200 reps (`t5_letterwise_rivals.py`). Then M3L vs a coin filter on the doublet point process, 3,000 reps (`t2_identify.py`) | **FOUND-ERROR (overstatement)** | With letter-wise spacing, M1L (coin), M5L (picker) and M7L (delete) **also fit every statistic except T7**. Outside the 99 % band: M1L none (T7 p 0.995), M5L T7, M7L T7, M3L T7. L3 simulated the rivals with digraph spacing, so their f2 and mean-length failures came from the spacing convention, not from the filter. What separates them on the ciphertext is only **D given W**: Bayes factor M3L:coin **6.9** (uniform prior on the keep fraction) or **9.2** (log-uniform); the coin MLE beats M3L by LR 2.8 before any Occam penalty. Short-lag doublet pair correlation: AUC 0.68, **power 0.14** at 5 %. LP2 sits at the 67th percentile under M3L and the 81st under coin. Partial-reset family: r̂ = 0.86, 95 % CI [0.70, 1.05] |
| 2b | D = 86 vs ~100 | Binomial(W − 1, 1/29) given the printed W | mild strain, not a rejection | P(D ≤ 86) = 0.085, two-sided p = 0.17. L3's simulation gives the 5.4th percentile, because its windows hold 3,018 words, not 2,896 |
| 3 | L4 OEIS: bar 8.36 from a 33 % null; W = 4; early stop; power ≈ 0.75 | Their `zoo.so` pipeline with identical plants (100 per cell, K = 20/30/40/60/100), varying only early stop, W and plaintext representation (`t3_power.py`). Null tail refit with a GPD plus a bootstrap (`t3_weight.py`) | **NO-ERROR-FOUND** on early stop, W and the bar. **FOUND-ERROR (minor)** on 0.75 | Early stop changed 0–4 of 500 true-key trials (z16 < 1 in ≤ 0.6 %). W = 8 vs 4 changed weighted power by ≤ 0.001. The bar is conservative: GPD (shape −0.027) gives 7.84, 95 % range [7.44, 8.26], against the exponential fit's 8.36 [8.28, 8.45]. The real maximum of 7.17 is below every version. Length-weighted power: EN_MODERN 0.755, same-words digraph 0.73, **letter-wise English 0.69**, LP1_REAL 0.66 (L4's own power.json: LP1 0.66–0.67, KJV 0.79–0.81, LATIN 0.80). "≈ 0.75" is the pooled figure. For the plaintext Round 50 itself favours (letter-wise, M3L), power is **0.69**. At K = 30, detection is 0.41 letter-wise vs 0.61–0.66 digraph |
| 4a | L1 unshuffle: best real z 8.59 is null | 200 k permutations of LP2's lengths (z ~ χ²₄₉ law), maximum over 6.58e7 seeds (`t4_unshuffle_bar.py`) | **NO-ERROR-FOUND** (borderline) | Null maximum over 6.58e7: median 7.6–7.8, 95th percentile 8.39–8.58. P(max ≥ 8.59) = 0.026–0.048 for one generator, about 0.08–0.14 for the best of 3. The empirical tail is heavier than χ² (z ≥ 5: 4.0e-5 vs 2.5–3.5e-5), so 8.59 is unremarkable. The family-wise α = 0.05 bar would have been **8.4–8.9**, so a bar of 10 was conservative |
| 4b | L1: "covered at power ≈ 1" (plants z 16–27, bar 10) | True-order z (what a correct seed scores) for 2,896-word windows of 201 library texts, and for Cicada's own plaintext (`t4b_cicada_register.py`) | **FOUND-ERROR (power overstated)** | Library: median 21.4, but **8 % of windows score < 10**, and 10 texts have a median below 10 (Shakespeare 5.5–8.2, Chemical Wedding 7.2, KJV John 9.5, Pilgrim's Progress 9.0). **LP1's plaintext:** z at 2,896 words = **3.2 ± 4.1**. LP1 + 2012–13 texts: **6.1 ± 2.9**. Both are below the wrong-seed maximum (~7.7), so in Cicada's own register the unshuffle test has **power ≈ 0.05–0.1 at bar 10**, and is near-blind even at the family-wise bar. The planted controls used novel prose, which has strong length order |
| 5 | Other overstatements in PAPER.md | Reading | see below | — |

## Target 5: where PAPER.md claims more than its evidence

1. **Abstract item 2 and the §3 table.** "Exactly one zero-parameter program, out of ten simulated, fits" (FOUND-ERROR, target 2).
   - With matched spacing, four programs fit equally well.
   - M3L's only advantage is Occam: a Bayes factor of 7–9 that depends on the prior.
   - The "86 free segmentation anchors" (§3, §7.2) hold only *if* M3L is true. Under the coin rival, only ~22 % of doublets sit at word starts. Any decoder that uses the anchors should carry r ∈ [0.70, 1.05] rather than r = 1.
2. **Abstract item 5 and §5.** The unshuffle sweep is reported against "planted controls z 16–27", with "power ≈ 1" in the L1 RESULTS.
   - That power applies only to plaintext with novel-like length order.
   - For LP1-register plaintext, the very hypothesis R50 favours (Cicada wrote it), a correct seed is expected at z ≈ 3–6. That is inside the wrong-seed noise.
   - The Python 2.7, Perl and PHP 5 unshuffle negatives should be read as covering **novel-prose plaintext only**.
3. **Abstract item 3 and §4.** "~0.75 length-weighted power" is pooled over registers. For the letter-wise plaintext R50 argues for, it is **0.69**, and for LP1's register 0.66. The OEIS negative stands; its power number should carry the register.
4. **§2, "the fit is not exact … residual is an excess of long words."** Against single registers the fit *is* exact: Ovid gives G 13.9 on 11 df, p = 0.24. The residual measures distance from the pooled held-out set, not a structural misfit. This one runs in R50's favour.
5. **Left standing:** the letter-count conclusion itself, including its English specificity; the D = 86 compatibility; and the OEIS 0-crosser verdict at any defensible bar.

## Files
`corpus_lib.py`, `fetch_corpora.sh` and `corpora_sha256.txt` (the foreign corpora are fetched into scratch and are not committed), `t1_registers.py`/`.json`/`.log`, `t2_identify.py`/`.json`/`.log`,
`t3_mkplants.py`, `t3_power.py` (WSL python3; uses `round50/L4-sequencezoo/bin/zoo.so` and data), `t3_power_5103.json`,
`t3_power.log`, `t3_weight.py`/`.json`, `t4_unshuffle_bar.py`/`.json`/`.log`, `t4b_cicada_register.py`/`.json`,
`t5_letterwise_rivals.py`/`.json`/`.log`, `build_results.py`, `results.json`, `ledger_row.json`.
