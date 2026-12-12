# PREREG — R49-D1: generator-agnostic key reuse ("depth") inside LP2

_Written 2026-12-11 before any real-LP2 output of this lane. Seen before writing: only the planted power table
`power.json` (held-out corpora, synthetic keys). No LP2 pair has been scored._

## Hypothesis

Two segments of LP2 (two of the 8 `$`-sections, or two of the 55 pages) were enciphered from the **same keystream**,
from the same or different start points, whatever the generator (PRNG, KDF, hash, true pad re-used, book). Equivalent:
the author reset or re-seeded the key at a section or page boundary, or re-used a pad. The ceiling lists "reset per
page / per line" as unrepresented; no ledger row tests a shared unknown key between segments (R44-W2C2 tested page
*i* as the key of page *j*, a different question).

## Aiming Test

1. **What a hit looks like / does the instrument see it.** A pair whose pair-HMM local forward score (`pairhmm.py`:
   matched pair log-odds `log(29·Pdiff(a−b))`, Pdiff from the register's train-half unigram; gaps model one stream
   using a key index the other skipped) exceeds its null. Planted power (`power.json`, 40 reps per cell, power at the
   single-test 95 % point of independent-key nulls):
   - value-rewrite filter: 0.93–1.00 at L ≥ 729 in all four registers; 0.55–0.85 at L = 240;
   - key-skip filter (the ledger's leading model): 0.53 (EN_MODERN) – 1.00 (GREEK) at L = 1500, 0.25–0.78 at 729,
     0.25–0.72 at 240. **Page-level depth under key-skip is not powered; section-level is partly powered.**
2. **Coverage.** All 28 unordered section pairs and all 1,485 unordered page pairs; plus the whole stream against
   itself at every lag ≥ 30 (any re-used stretch of a cycled or re-used pad).
3. **Null.** Per length pair, 200 pairs of uniform doublet-filtered random streams of the same lengths (LP2 is IoC-flat,
   IoC·N 0.9999, so this is the structure-matched null for a keyless statistic). Whole-stream self-score: 40 random
   doublet-filtered streams of 12,956.
4. **Three conditionals.** Key space: any; transition model: shared key index with independent key-skip (g = 0.034)
   or no-desync value-rewrite (g = 0.002); register: unigram difference tables of EN_MODERN, LATIN, EN_NOVOWEL, GREEK.
5. **Bar (fixed now).** Per pair, empirical p against its null, for each of 4 registers × 2 filter models; family-wise
   Bonferroni over (pairs × 8). Sections: flag if family-wise p < 0.01. Pages: flag if p < 0.01 family-wise. Whole
   stream: flag if the self score exceeds the null max of 40 by more than 3 null SDs. A flag goes to the Viterbi
   locator and a two-stream crib read (human oracle); it is **not** a solution.

## Persisted (R3)

`rows_sections.json`, `rows_pages.json`, `rows_self.json`: every pair's score per register × model, its null mean/sd,
empirical p; language-agnostic by construction (the statistic uses no ordered language model).
