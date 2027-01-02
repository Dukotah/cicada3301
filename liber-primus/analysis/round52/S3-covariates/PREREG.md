# PREREG — Round 52 Lane S3 (`S3-covariates`)

**Frozen before running any experiment or generating results.**  
**Date:** 2027-01-02  
**Hypothesis:** Incorporating the R50-L5 line-start glyph-width bias ($r = 0.728$, $\chi^2 = 81.4$) and LP2's page/line boundaries (55 pages, 594 lines) as covariates increases M3L-vs-coin separating power (ΔTPR@5%FPR or ΔAUC) on sealed plants of length $N = 12{,}956$.

## Fixed Plan
- Pure-NumPy re-derivation of R50-L5 glyph widths on canonical LP2 (`krisyotam_runes.txt`, 55 unsolved segments, 594 lines, 558 full lines with $\ge 19$ runes): OLS relative rune widths, separator width, `chi2_first`, `chi2_last`, Pearson $r$, Spearman $\rho$ (pure-NumPy rank implementation, zero `scipy`), and even/odd split-half check.
- **LP2 covariate tests on the 86 doublets:**
  1. Line-start rate (doublet begins on rune 0 of a line, or ends on rune 0 of a line) vs uniform expectation.
  2. Line-end rate vs uniform expectation.
  3. Page-start rate (54 inter-page breaks) vs uniform expectation.
  4. Glyph-width distribution of doublet runes vs all runes (and line-start doublet runes vs all line-start runes).
  5. Printed word-start / straddle rate ($23/86$).
- **Typesetting-aware sealed plant experiment (200 streams/class, seed `52030`):**
  - Simulate LP2-like line wrapping using the measured relative glyph widths and full-line capacity ($\approx 1.0$) so wrapped lines naturally reproduce the R50-L5 wide-glyph line-start bias.
  - Evaluate baseline score (`S2_gap_renewal_llr`), covariate-only score (line-start rate + page-start rate + line-start glyph-width z-score + word-start rate), and combined linear/logistic covariate score via 5-fold cross-validation.
  - Compare against **pinned coin (`supp = 0.813`)** and **rate-matched coin (`86/12955`)**; report exact **ΔAUC** and **ΔTPR@5%FPR**.
- **Positive control:** Synthetic line-start-biased doublet stream (200/class, 2.5× doublet enrichment at line starts) verifying the covariate detector achieves TPR@5%FPR ≥ 0.95.

## Decision Bar & Non-Covered Scope
- Meaningful covariate improvement defined as $\Delta\text{TPR}@5\%\text{FPR} \ge +0.05$ (and combined TPR ≥ 0.80 clears the round bar).
- Does not cover visual scan-level kerning or manuscript-margin anomalies (Round 59).
