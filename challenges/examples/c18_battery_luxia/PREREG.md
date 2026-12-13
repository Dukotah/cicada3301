# PREREG: C18 28-Direction Orthogonal Null Audit of Liber Primus (LP2)

**Author:** Luxia (陆夏, `zhangkaige1226@gmail.com`, GitHub `eighthball888`)  
**AI collaboration:** Developed with Google Antigravity under the contributor's direction.  
**Pre-registration guarantee:** This document and all 28 standalone statistic modules (`s01_*.py` through `s28_*.py`) are committed and pushed to `eighthball888/cicada3301` (`c18-null-audit` branch) **before running `challenges/c18_null_audit.py` on real LP2**. Calibration of plants and Stage 1–3 verification were performed exclusively on synthetic streams from the 7 admitted null families without evaluating any statistic on real LP2.

---

## 1. Question & Decision Rule

Round 48 / M1 proved that all admitted LP2 null mechanisms (`F1 coin`, `D-01 flat`, `soft 0.813`, `Z4 picker m=35`, `Z4 picker m=36`, `F2 deletion`, `F3 two layers`) induce the same conditional increment law on the printed runes: zero increments at rate $p_0 \approx 86/12955$, and independent $\text{Uniform}(\{1,\dots,28\})$ increments otherwise.

Challenge **C18** (`challenges/c18_null_audit.py`, issue #32) asks whether the real 12,956-rune LP2 stream differs from this admitted law in **any direction other than the doublet count (fitted by construction) and T7 (the known lag-1 gap autocorrelation anomaly)**.

We run all 28 standalone statistics unmodified through the official isolated-sandbox checker at scored parameters (`--nulls 1000 --flukes 100 --fpr 0.01`):

1. **Discovery crossing (Stages 1–5):** Any statistic clearing all five stages (size $\le 0.01$ on `F1 coin`, size $\le 0.02$ on all 6 other null families, power $\ge 0.80$ on its own plant, LP2 empirical $p \le 1/7001$, and LP2 strictly exceeding the maximum over 100 T7-carrying chance nulls) is flagged to the human oracle (`liber-primus/HUMAN-ORACLE.md`) as a candidate newly discovered LP2 deviation.
2. **Bound crossing (Stages 1–3 across $\ge 20$ pre-registered directions):** If no statistic clears Stage 4/5 and $\ge 20$ of the 28 pre-registered statistics clear Stages 1–3 simultaneously on a single scored run (leaving headroom above 20 against finite-sample $\text{Beta}(10, 991)$ Stage-2 threshold variance across fresh maintainer seeds), this establishes the C18 bound: **LP2 is consistent with the admitted null law beyond the doublet count and T7, at measured power $\ge 0.80$ across $\ge 20$ orthogonal directions.**

---

## 2. Mathematical Invariance Across All 7 Null Families

Because `Z4 picker m=35` averages `~78.3` doublets and `Z4 picker m=36` averages `~90.0` doublets (against `F1 coin`'s `~86.0`), naive statistics correlated with doublet count $K$ fail Stage 2 by separating the null families from each other. Every statistic below is either:
- computed strictly on the **non-zero increment sequence** $nz_t = (x_t - x_{t-1}) \bmod 29 - 1 \in \{0,\dots,27\}$ (which is mathematically **exact i.i.d. $\text{Uniform}(\{0,\dots,27\})$** across all 7 null families),
- **conditioned on the observed doublet count $K$** (e.g., $\chi^2$ of doublet rune values, section dispersion conditioned on $K$, palindromic flanking equality $1/28$), or
- evaluated on **marginal / multi-lag rune properties** invariant to $p_0$ to $O(p_0^2)$.

All 28 `plant(seed, page)` generators start from the admitted `F1 coin` base law (`P0 = 86/12955`) and inject only the claimed deviation while keeping the doublet count centered near LP2's `~86` (never cheating by removing the doublet filter).

---

## 3. Pre-Registered 28-Direction Battery

### Family A — Higher-Lag Increment Process & Periodicity
| File | Statistic | Deviation detected (`CLAIM`) | Direction |
|---|---|---|---:|
| `s01_inc_unigram_chi2.py` | Non-zero increment Pearson $\chi^2$ (28 bins) | Non-uniform key/shift increment distribution | `+1` |
| `s02_inc_lag1_eq.py` | Lag-1 non-zero increment repeat z-score | Linear/affine key progression (`nz[t] == nz[t-1]`) | `+1` |
| `s03_inc_trans_chi2.py` | $28 \times 28$ Markov transition $\chi^2$ on `nz` | First-order increment coupling / LCG transition bias | `+1` |
| `s04_inc_lag2_eq.py` | Lag-2 non-zero increment repeat z-score | Interleaved 2-stream increment memory | `+1` |
| `s05_lag2_aba_echo.py` | Conditioned A-B-A cipher return z-score (`d[t]+d[t-1]==0`) | Non-doublet lag-2 cipher echo / no-discard null artifacts | `+1` |
| `s06_lag3_cipher_eq.py` | Conditioned lag-3 non-doublet cipher return (`27/784`) | 3-step cipher echo / small-period transposition | `+1` |
| `s07_inc_circ_acf_max.py` | Max circular phase autocorrelation on `nz` (lags 1..12) | Short-lag circular phase correlation across lags 1–12 | `+1` |
| `s08_period_max_eq.py` | Max cipher lag-equality z-score across lags 3..120 | Periodic polyalphabetic / Vigenère / grille echo | `+1` |

### Family B — Alphabet Marginals, Digrams, Trigrams & Two-Letter Digraph Subset
| File | Statistic | Deviation detected (`CLAIM`) | Direction |
|---|---|---|---:|
| `s09_rune_unigram_chi2.py` | 29-rune marginal frequency Pearson $\chi^2$ | Incomplete masking / letter-frequency leak | `+1` |
| `s10_rune_digram_chi2.py` | Off-diagonal $29 \times 28$ cipher digram $\chi^2$ | Static substitution / non-uniform cipher pairs | `+1` |
| `s11_rune_trigram_coll.py` | Standardized non-doublet cipher trigram collision rate | Repeated 3-rune motifs / low order-3 collision entropy | `+1` |
| `s12_digraph_frac_dev.py` | Two-sided deviation of the 7 GP digraph runes vs `7/29` | Over/under-representation of `TH,EO,NG,OE,AE,IA,EA` | `+1` |
| `s13_digraph_stickiness.py` | Conditional digraph-after-digraph transition z-score (`6/28`) | Clustering or repulsion among the 7 GP digraph runes | `+1` |

### Family C — Rune Values & Flanking Context at Doublet Sites
| File | Statistic | Deviation detected (`CLAIM`) | Direction |
|---|---|---|---:|
| `s14_doublet_val_chi2.py` | Rune-value Pearson $\chi^2$ at the $K$ doublet sites | Specific runes (e.g. `F` interrupter) over-represented in doublets | `+1` |
| `s15_doublet_val_digraph.py` | Two-sided digraph share among doublet rune values (`7/29`) | Digraph-dependent doublet suppression behavior | `+1` |
| `s16_doublet_flank_sym.py` | Palindromic flanking equality `x[dp-1] == x[dp+2]` (`1/28`) | Symmetric `A-B-B-A` context around doublet sites | `+1` |
| `s17_doublet_val_ac1.py` | Consecutive doublet-value equality z-score (`1/29`) | Value persistence across consecutive doublet events | `+1` |

### Family D — Per-Page & Per-Section Structural Heterogeneity
| File | Statistic | Deviation detected (`CLAIM`) | Direction |
|---|---|---|---:|
| `s18_page_unigram_hetero.py` | Sum of per-page 29-rune $\chi^2$ across all 55 pages | Page-local alphabet skew hidden in global sum | `+1` |
| `s19_page_inc_hetero.py` | Sum of per-page 28-bin non-zero increment $\chi^2$ (55 pages) | Page-local key/increment bias hidden in global sum | `+1` |
| `s20_section_doublet_disp.py` | 8-section doublet dispersion $\chi^2_7$ conditioned on $K$ | Heterogeneous doublet suppression across the 8 sections | `+1` |
| `s21_page_head_ioc.py` | Cross-page aligned Index of Coincidence (first 80 runes × 55 pages) | Shared/reused page-start keystream (in-depth alignment) | `+1` |

### Family E — Long-Range Dependence, Spectrum, Compressibility & Positional/Ordinal Structure
| File | Statistic | Deviation detected (`CLAIM`) | Direction |
|---|---|---|---:|
| `s22_fft_inc_spectral_max.py` | Max normalized FFT spectral power peak of `exp(2πi·nz/28)` | Hidden periodic/sinusoidal modulation at any frequency `1..M/2` | `+1` |
| `s23_long_range_dfa.py` | Multiscale variance-ratio of increment polarity (`B=64, 256, 1024`) | Slow long-range drift / non-stationarity over 10²–10³ runes | `+1` |
| `s24_lz_compress_ratio.py` | DEFLATE / LZ77 compressed ratio of `nz` bytes | Universal algorithmic compressibility / repeated long motifs | `-1` |
| `s25_prime_pos_inc_chi2.py` | Prime-index vs composite-index two-sample increment $\chi^2$ | Number-theoretic prime-position modulation | `+1` |
| `s26_pos_linear_ramp_chi2.py` | Progressive linear-index residual `(x[t] - t) mod 29` $\chi^2$ | Index-coupled progressive shift / Caesar ramp | `+1` |
| `s27_inc_polarity_runs.py` | Two-sided Wald-Wolfowitz runs test on `nz < 14` | Short-range clustering or alternation of increment magnitude | `+1` |
| `s28_ordinal_pattern_chi2.py` | Bandt-Pompe order-3 ordinal permutation $\chi^2_5$ on `nz` | Nonlinear chaotic / PRNG monotonicity motifs in increments | `+1` |

---

## 4. Exact Pre-Registered Evaluation Command

```bash
python3 challenges/c18_null_audit.py \
  --battery challenges/examples/c18_battery_luxia/s*.py \
  --nulls 1000 --flukes 100 --fpr 0.01 --seed 20261213 \
  --json c18_battery_20261213.json
```
