# R49-D1 RESULTS — key reuse ("depth") inside LP2: negative, with an honest power statement

_2026-12-11. PREREG.md, DEVIATION.md (two deviations, both disclosed; the page null is post-data)._

## Question

Were two LP2 sections or pages enciphered from the same keystream (a reset, a reseed, a re-used pad), whatever the
generator? Subtracting two such segments cancels the key, so this is the one test that covers every key family at
once. No ledger row tested a shared unknown key between segments (R44-W2C2 tested page *i* as the key of page *j*).

## Instrument (pair-HMM, `pairhmm.py`)

Local forward score of "A and B share one keystream": matched pairs log-odds `log(29·Pdiff(a−b))` with Pdiff the
register's plaintext difference distribution; gaps model a key index used by one stream and skipped by the other.

**Power (planted, `power.json`, 40 reps/cell, single-test 95 % point of independent-key nulls):**

| filter model | L = 240 | L = 729 | L = 1,500 |
|---|---|---|---|
| value-rewrite (key never desyncs) | 0.55-0.85 | 0.93-1.00 | 1.00 |
| key-skip (the ledger's leading model) | 0.25-0.72 | 0.25-0.78 | 0.53 (EN_MODERN) - 1.00 (GREEK) |

**Why key-skip depth is nearly invisible (new, measured):** the plaintext-difference stream carries only
0.03-0.05 nats/rune of information in GP runes (unigram/bigram/trigram difference models, every register: 0.012 OE
to 0.083 GREEK), while two independently skipping streams change relative alignment about every 15 runes. The
information between alignment changes (~0.6 nats) is below the cost of locating a change. A two-time pad under the
key-skip filter is close to information-theoretically unrecoverable at page length and weakly detectable only at
section length. Under a value-rewrite filter it is strongly detectable from ~700 runes.

## Results

- **Pages (1,485 pairs × 4 registers × 2 filter models).** Against uniform doublet-filtered nulls the top pairs reach
  z 6-15 (`rows_pages.json`, `recheck_top.json`, exact-length nulls of 1,000). That is a null failure, not depth:
  under the **paired real-data control** (A vs B against A vs reversed B: same lengths, same compositions, LP2's own
  statistics, no alignment possible) real and reversed are indistinguishable in every model (mean-difference z −1.99
  to +0.34; in 6 of 8 models the reversed maximum is the larger; the fraction of pairs where real beats reversed is
  0.48-0.50). Inspection of the top pair (10, 51): best diagonal 20 equal runes vs 7.7 expected (ordinary over ~7e5
  diagonals), longest common substring 3 runes. **Negative. The paired null is post-data and labelled so.**
- **Sections (28 pairs × 8 cells), paired control fixed before reading.** One cell exceeds the page-derived gap
  bar: sections 5-6, LATIN|rewrite, gap 1.733 vs 1.496. Re-tested against 200 block-shuffled controls of section 6
  (40-rune blocks permuted and reversed): p = 0.010, control max 8.21 above the real 7.08. With 224 cells, about 2
  such p values are expected. **Negative.**
- **Lesson for the instrument record:** uniform doublet-filtered random streams are NOT an adequate null for
  pairwise statistics on real LP2 pages. Real page pairs score systematically above uniform pairs under the
  pair-HMM, and real and reversed pairs score the same. Any future pairwise lane should use a paired real-data control.

## Three conditionals

Key space: any (generator-agnostic). Transition model: one shared key index, independent key-skip (g = 0.034) or
value-rewrite (g = 0.002); local alignment (any start). Register: unigram difference tables of EN_MODERN, LATIN,
EN_NOVOWEL, GREEK.

## Not covered

Key-skip depth at page length (no power by construction); keyskip2 (`skip_by_two`) desync; depth at line or
paragraph scope; depth between LP2 and LP1 or other Cicada ciphertexts; bigram/trigram difference emissions (≤ 30 %
more information, would not rescue key-skip page depth); a 2,000-draw paired null at section length.

## Reproduce

`python power.py 40 && python run_real.py pages && python recheck_top.py && python paired_control.py &&
python sections_paired.py && python recheck_s56.py` (numba; pages ~5 min, sections ~10 min on 12 cores).
