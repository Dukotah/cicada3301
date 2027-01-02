# PREREG — Round 52 Lane R1 (`R1-redteam`)

**Frozen before running any experiment or generating results.**  
**Date:** 2027-01-02  
**Mandate:** Blind independent red-team audit of Round 52 lanes `S1-statzoo`, `S2-marglik`, `S3-covariates`, and must-ship `gate.py`. Check whether any headline claim confuses "reset-at-word-start" (M3L) with a rival construction, or confuses mean-$D$ difference with spatial separability.

## Audit Checks (Fixed in Advance)
1. **Rival construction attacks** (200 sealed streams/class each, independent seed `52099`):
   - **`F2` strict + 18.7% deletion:** strict anti-repeat filter followed by independent rune deletion at $p_{\text{del}} = 0.187$ (and matched $p_{\text{del}} = 0.1925$).
   - **`Z4(m)` silent-symbol picker:** draw uniform from $m \in \{35, 36, 37\}$ symbols, never repeating the last draw, printing only symbols $0..28$.
   - **`F3` two-layer shift:** strict filter under a second random shift layer resetting every $\approx 5.35$ runes.
   - **Partial-reset M3L:** `r = 0.861` (R51 MLE for $D=86, W=2896$) and `r = 0.50`.
   - Test every rival through `S1`'s winning statistics, `S2`'s marginal likelihood, `S3`'s covariate model, and `gate.py`. Verify whether any claimed separator mistakenly flags rivals (or fails to separate M3L from rivals).
2. **Independent recomputation of LP2 anchors:**
   - Stream length `12,956`, canonical SHA-256 of comma-joined indices `023312066df471005264b9cbe7997cb77d2a9a6a2dc9b3316d22674023af1585`, `W = 2,896`, `D = 86`, `23/86` straddling printed word breaks, `55` pages, `594` lines, `gpos 9877` sensitivity.
3. **PREREG SHA-256 verification:** Recompute SHA-256 of `S1`, `S2`, `S3`, and `R1` `PREREG.md` files and verify exact match with `prereg.sha256`.
4. **Metric & dependency verification:** Recompute S1/S2/S3 headline AUC/TPR@5%FPR on fresh independent RNG seed, verify `gate.py` executes cleanly under `python3 -I gate.py --self-test` with zero `scipy`/`numba` imports.
5. **Explicit verdict tagging:** Report `FOUND-ERROR` or `NO-ERROR-FOUND` for every audited claim in `RESULTS.md`.
