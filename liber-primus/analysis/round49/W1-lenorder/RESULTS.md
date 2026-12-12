# R49-W1 RESULTS — LP2's printed word lengths carry less order than prose in any panel language

_2026-12-11. **Not pre-registered** (run as a quick extension of R45-W1); treat as descriptive, no verdict-bearing
bar. `results.json`; reproduce with `python run.py` (~3 min, stdlib + numpy)._

## Question

R45-W1 found no sequential order in LP2's 2,896 printed word lengths, but its order test was trained/calibrated on
English. Is "no length order" something some other plaintext language would show?

## Statistic

Model-free adjacent length-class mutual information (8 classes, R45 `w1lib.mi`), z against 400 within-window
shuffles, on 2,896-word windows (8 windows per register spread across each corpus).

## Results

| text | MI z (min / median over 8 windows) |
|---|---|
| **LP2 printed lengths** | **0.02** (whole 2,896 words) |
| LP1 solved, printed (694 words) | 2.92 (≈ 6.0 scaled to 2,896 words) |
| EN_MODERN | 12.8 / 17.7 |
| EN_KJV | 13.3 / 22.8 |
| LATIN (Caesar, Newton) | **0.1** / 15.7 |
| OE | 2.8 / 7.5 |
| DE | 2.7 / 8.7 |
| CY | 15.4 / 19.0 |
| GREEK | 9.0 / 13.2 |
| HEBREW | 3.5 / 9.1 |
| NORSE | 11.9 / 13.2 |
| EN_NOVOWEL | 6.7 / 8.6 |

- 79 of 80 prose windows show length order at z ≥ 2.7; LP2 shows none. The single exception is a real Latin prose
  window (Caesar, *De Bello Gallico* I, checked by eye), so near-zero length order is *possible* in natural prose,
  but rare (1/80).
- **Composition** check (log-likelihood of LP2's length multiset under each register's length distribution): best
  fit EN_MODERN (−6,275) and DE (−6,277); LATIN poor (−6,544; Latin has 11.6 % 3-rune words vs LP2's 24.8 %).
  So the one register that can match LP2's *order* does not match its *composition*.

## Reading

LP2's printed spacing has an English/German-like length multiset with order at the level of 1 prose window in 80,
and 6 sigma below Cicada's own solved English. This strengthens R45-W1's "English-like lengths, order destroyed"
description across 10 registers. It supports (does not prove) that the printed spaces are **not** in-order plaintext
word boundaries: either the words were permuted, or the spacing is a decoy. Every space-dependent negative in the
ledger stays conditional, as R45-I1 listed.

## Not covered

Registers outside the panel; poetry/verse/list genres; length-as-number readings of the spacing.
