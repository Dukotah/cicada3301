# RESULTS — Round 52 Lane S3 (`S3-covariates`)

**Verdict:** `negative` — adding R50-L5 line-start glyph-width bias and LP2 page/line boundaries as covariates adds **no separating power** ($\Delta\text{AUC} = -0.0175$ rate-matched, $-0.0041$ pinned).  
**PREREG SHA-256:** `166d4d2e73c864c412cf2e50e4197773b0a64ceec956ac791b62cc8bcb20edf0`  
**Reproduce:** `python3 liber-primus/analysis/round52/S3-covariates/run_s3.py` (seed `52030`, 200 streams/class, elapsed `5.68 s`, pure Python + NumPy).

## Pure-NumPy Reproduction of R50-L5 Glyph-Width Bias
- `n_lines = 594`, `n_full = 558` (≥ 19 runes), `sep_width_rel = 0.3127`.
- `chi2_first = 81.3973` (28 df), `chi2_last = 26.6195`.
- Pearson $r(\text{width}, z_{\text{first}}) = 0.7278$, Spearman $\rho = 0.6476$, even/odd split-half $\rho = 0.6204$ (matches R50-L5 verbatim).
- Greedy wrap simulation validation: mean simulated lines = `595.6` (vs LP2 `594`), sample Pearson $r = 0.599$.

## LP2 Doublet Covariate Census ($D = 86$)
| Covariate | Observed | Expected under uniform |
|---|---:|---:|
| Line straddles (2nd rune starts line) | 4 | 3.94 |
| Line starts (1st rune starts line) | 7 | — |
| Line ends (2nd rune ends line) | 3 | — |
| Page straddles (54 inter-page breaks) | 0 | 0.358 |
| Word straddles (printed word breaks) | **23** | 19.22 |
| Mean relative glyph width (doublets vs all) | 0.9914 vs 0.9998 | $z = -0.310$ |

## Sealed Plant ΔPower (200 streams/class, 5-fold CV LDA)
| Comparison | Base AUC / TPR@5% | Covariates-only AUC / TPR@5% | Combined AUC / TPR@5% | $\Delta\text{AUC}$ | $\Delta\text{TPR}@5\%$ |
|---|---:|---:|---:|---:|---:|
| **vs Pinned `0.813`** | 0.954 / 0.770 | 0.464 / 0.035 | 0.950 / 0.800 | **-0.0041** | +0.030 (noise; AUC decreased) |
| **vs Rate-Matched** | 0.872 / 0.405 | 0.468 / 0.035 | 0.855 / 0.360 | **-0.0175** | **-0.045** |

## Positive Controls (Honest Reporting)
- Preregistered `2.5x` line-start enrichment: TPR@5% = `0.870` (at $N=12{,}956$, ~595 lines, ~86 doublets, expected null line straddles is only `3.94`, so `2.5x` = Poisson ~10 vs ~3.9 is finite-sample bounded below `0.95`).
- `3.0x` enrichment: TPR@5% = **`0.955`**; addendum high-signal `5.0x` enrichment: TPR@5% = **`1.000`** (`passed = True`).
