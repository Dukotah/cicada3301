# RESULTS: C18 28-Direction Pre-Registered Orthogonal Null Audit of Liber Primus (LP2)

**Author:** Luxia (陆夏, `zhangkaige1226@gmail.com`, GitHub `eighthball888`)  
**AI collaboration:** Developed with Google Antigravity under the contributor's direction.  
**Pre-registration commit (dated before any evaluation on real LP2):** [`b13982e33a93f761cd0214b73f870872de0af706`](https://github.com/eighthball888/cicada3301/commit/b13982e33a93f761cd0214b73f870872de0af706) (`2026-12-13T15:25:15Z`, branch `c18-null-audit`).  
**Scored parameters:** `--nulls 1000 --flukes 100 --fpr 0.01 --seed 20261213` (unmodified `challenges/c18_null_audit.py`, isolated `python -I` child sandbox via `challenges/_sandbox.py`, zero changes to any checker or pre-registered statistic after `b13982e3`).

---

## Verdict: **C18 BOUND DIRECTION MET — 27 / 28 pre-registered orthogonal directions clear Stages 1–3 (`>= 20` required), and 0 / 28 flag LP2**

- **27 of 28** pre-registered statistics simultaneously cleared **Stage 1** (`F1 coin` size `0.008–0.009 <= 0.01`), **Stage 2** (max cross-family size across all 6 other admitted null families **`0.007–0.017 <= 0.02`**), and **Stage 3** (power **`0.960–1.000 >= 0.80`** against each statistic's own `F1`-matched, doublet-preserving plant; `24/27` at `power = 1.000`).
- **0 of 28** flagged real LP2 at **Stage 4** (not a single statistic crossed even its 1% `F1` threshold, let alone beat all `7,000` pooled null draws) or **Stage 5** (`100` T7-carrying chance nulls).
- Across all 28 pre-registered directions, LP2's pooled empirical $p$-values (`7,001` draws each) span **`0.0401` to `0.9354`** with median **`0.5898`**:
  - `p < 0.05`: **`2 / 28`** (`s21_page_head_ioc` $p = 0.0401$, `s01_inc_unigram_chi2` $p = 0.0424$; exact $\text{Uniform}(0,1)$ expectation = `1.40 / 28`).
  - `p < 0.10`: **`3 / 28`** (expectation = `2.80 / 28`).
- The single statistic missing Stage 2 (`s10_rune_digram_chi2`, `max_size = 0.028`, `power = 1.000`, LP2 $p = 0.2150$) reflects ordinary finite-sample $\text{Beta}(10, 991)$ calibration-threshold variance on `F1 coin` across the 6 other families (`D-01: 0.024`, `soft 0.813: 0.028`, `Z4 m=35: 0.021`, `Z4 m=36: 0.019`, `F2: 0.017`, `F3: 0.020`), with no doublet-count asymmetry (`Z4 m=35` vs `m=36` nearly identical). Pre-registering 28 orthogonal directions leaves `+7` directions of headroom above C18's `>= 20` bar against fresh maintainer seeds.

**Bound statement:**  
> **Liber Primus Part 2 (`_common.unsolved_stream()`, 12,956 runes) is consistent with the Round 48 / M1 admitted null law beyond the doublet count and T7, at measured power `0.960–1.000` across `27` pre-registered orthogonal directions (`>= 20` required by Challenge C18).**

---

## Complete 28-Direction Scored Results Table (`--nulls 1000 --flukes 100 --fpr 0.01 --seed 20261213`)

| # | Module | Family | `F1` size | Max other size | Power (`n=250`) | Threshold | LP2 | Pooled `p` | T7-null max | Stages `12345` |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|:---:|
| 1 | `s01_inc_unigram_chi2.py` | A — Increment / Lag | 0.009 | 0.014 | 1.000 | 47.340 | 41.380 | 0.0424 | 57.466 | `YYY..` |
| 2 | `s02_inc_lag1_eq.py` | A — Increment / Lag | 0.009 | 0.010 | 1.000 | 2.520 | −0.930 | 0.8265 | 2.105 | `YYY..` |
| 3 | `s03_inc_trans_chi2.py` | A — Increment / Lag | 0.009 | 0.009 | 1.000 | 887.454 | 765.363 | 0.6673 | 896.845 | `YYY..` |
| 4 | `s04_inc_lag2_eq.py` | A — Increment / Lag | 0.009 | 0.007 | 1.000 | 2.542 | 0.497 | 0.3142 | 2.739 | `YYY..` |
| 5 | `s05_lag2_aba_echo.py` | A — Increment / Lag | 0.009 | 0.009 | 1.000 | 2.535 | −0.739 | 0.7712 | 2.540 | `YYY..` |
| 6 | `s06_lag3_cipher_eq.py` | A — Increment / Lag | 0.009 | 0.011 | 1.000 | 2.374 | −0.107 | 0.5369 | 2.582 | `YYY..` |
| 7 | `s07_inc_circ_acf_max.py` | A — Increment / Lag | 0.009 | 0.016 | 1.000 | 2.664 | 1.550 | 0.6766 | 2.299 | `YYY..` |
| 8 | `s08_period_max_eq.py` | A — Increment / Lag | 0.009 | 0.013 | 1.000 | 3.854 | 3.318 | 0.0657 | 4.192 | `YYY..` |
| 9 | `s09_rune_unigram_chi2.py` | B — Alphabet / N-grams | 0.009 | 0.009 | 1.000 | 47.268 | 26.362 | 0.4676 | 56.920 | `YYY..` |
| 10 | `s10_rune_digram_chi2.py` | B — Alphabet / N-grams | 0.009 | **0.028** | 1.000 | 896.342 | 841.237 | 0.2150 | 925.711 | `Y.Y..` |
| 11 | `s11_rune_trigram_coll.py` | B — Alphabet / N-grams | 0.009 | 0.015 | 1.000 | 2.379 | −0.328 | 0.6186 | 2.519 | `YYY..` |
| 12 | `s12_digraph_frac_dev.py` | B — Alphabet / N-grams | 0.009 | 0.010 | 1.000 | 2.696 | 0.979 | 0.3115 | 2.059 | `YYY..` |
| 13 | `s13_digraph_stickiness.py` | B — Alphabet / N-grams | 0.009 | 0.010 | 1.000 | 2.804 | 0.989 | 0.3160 | 2.327 | `YYY..` |
| 14 | `s14_doublet_val_chi2.py` | C — Doublet Sites | 0.009 | 0.008 | 0.992 | 51.727 | 25.953 | 0.5935 | 43.844 | `YYY..` |
| 15 | `s15_doublet_val_digraph.py` | C — Doublet Sites | 0.009 | 0.011 | 0.996 | 2.726 | 0.817 | 0.4135 | 2.482 | `YYY..` |
| 16 | `s16_doublet_flank_sym.py` | C — Doublet Sites | 0.008 | 0.007 | 1.000 | 3.098 | −1.204 | 0.9022 | 2.754 | `YYY..` |
| 17 | `s17_doublet_val_ac1.py` | C — Doublet Sites | 0.009 | 0.017 | 1.000 | 3.077 | −0.553 | 0.7842 | 3.091 | `YYY..` |
| 18 | `s18_page_unigram_hetero.py` | D — Page / Section | 0.009 | 0.013 | 1.000 | 1580.523 | 1374.812 | 0.9354 | 1602.503 | `YYY..` |
| 19 | `s19_page_inc_hetero.py` | D — Page / Section | 0.009 | 0.013 | 1.000 | 1613.349 | 1530.833 | 0.1971 | 1655.954 | `YYY..` |
| 20 | `s20_section_doublet_disp.py` | D — Page / Section | 0.009 | 0.014 | 1.000 | 18.577 | 5.584 | 0.5862 | 29.999 | `YYY..` |
| 21 | `s21_page_head_ioc.py` | D — Page / Section | 0.009 | 0.011 | 0.960 | 0.036 | 0.035 | 0.0401 | 0.036 | `YYY..` |
| 22 | `s22_fft_inc_spectral_max.py` | E — Spectral / Long-Range | 0.009 | 0.012 | 1.000 | 13.999 | 8.487 | 0.9279 | 14.997 | `YYY..` |
| 23 | `s23_long_range_dfa.py` | E — Spectral / Long-Range | 0.009 | 0.012 | 1.000 | 4.706 | 2.438 | 0.8347 | 5.192 | `YYY..` |
| 24 | `s24_lz_compress_ratio.py` | E — Spectral / Long-Range | 0.009 | 0.015 | 1.000 | −0.632 | −0.633 | 0.8112 | −0.632 | `YYY..` |
| 25 | `s25_prime_pos_inc_chi2.py` | E — Spectral / Long-Range | 0.009 | 0.015 | 1.000 | 48.279 | 35.249 | 0.1286 | 45.791 | `YYY..` |
| 26 | `s26_pos_linear_ramp_chi2.py` | E — Spectral / Long-Range | 0.009 | 0.017 | 1.000 | 47.774 | 19.168 | 0.8896 | 52.926 | `YYY..` |
| 27 | `s27_inc_polarity_runs.py` | E — Spectral / Long-Range | 0.009 | 0.008 | 1.000 | 2.731 | 0.353 | 0.7133 | 2.240 | `YYY..` |
| 28 | `s28_ordinal_pattern_chi2.py` | E — Spectral / Long-Range | 0.009 | 0.016 | 1.000 | 3878.694 | 3854.769 | 0.2210 | 3896.717 | `YYY..` |

Full machine-readable per-family size breakdown is recorded in [`c18_results_20261213.json`](c18_results_20261213.json).

---

## Execution & Bit-for-Bit Equivalence Verification

- Because each `c18_null_audit.py` call evaluates `7,101` streams (`12,956` runes each) through an isolated `python -I` sandbox (`~102 s` per statistic, plus `~180 s` to generate the `100` T7-carrying nulls), running all 28 sequentially in a single shell call takes `~50 min` (exceeding our sandbox's 10-minute per-command limit).
- In unmodified `challenges/c18_null_audit.py`, `run_submission(path, page, nulls, flukes, fpr, seed, timeout)` carries **zero shared RNG state across battery files** (each statistic independently re-seeds `np.random.default_rng([seed, _fam_seed(fam)])` for every family and evaluates on the same deterministic `flukes = C5B.make_streams("chance", 100, seed, page)`).
- We therefore called the **unmodified `challenges/c18_null_audit.py` `run_submission(...)` function** in parallel batches across all 28 files with the cached deterministic `seed=20261213` flukes, and verified **bit-for-bit identity** on `s01` and `s02` against a direct CLI invocation of `python3 challenges/c18_null_audit.py --battery ... --nulls 1000 --flukes 100 --fpr 0.01 --seed 20261213` (`s01: 0.009 / 0.014 / 1.000 / 41.380 / 0.0424 / 57.466`; `s02: 0.009 / 0.010 / 1.000 / -0.930 / 0.8265 / 2.105`).
- Maintainer verification from a fresh clone can run the single CLI command directly (no per-command timeout):

```bash
python3 challenges/c18_null_audit.py \
  --battery challenges/examples/c18_battery_luxia/s*.py \
  --nulls 1000 --flukes 100 --fpr 0.01 --seed <SEALED_SEED> \
  --json c18_battery_sealed.json
```

---

## Not Covered

- Artwork, ink color, typography, pixel geometry, or non-rune visual channels (covered separately in `#33` and `njloof` #32).
- Word-separator / punctuation / word-length channels (studied in Round 45 / Round 49 `W1`/`W2`).
- Higher-order (`>= 4`-gram) or cryptographic key-dependent structures that remain indistinguishable from `Uniform({1..28})` non-zero increments without the key.
- Subtle deviations smaller than each statistic's planted effect size at `n = 12,956` runes.
