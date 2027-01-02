# PREREG — Round 52 Lane S2 (`S2-marglik`)

**Frozen before running any experiment or generating results.**  
**Date:** 2027-01-02  
**Hypothesis:** A pure-NumPy C5b-style normalized marginal likelihood ratio comparing H1 ("anti-repeat filter clears at hidden true word starts drawn from the letter-wise word-length law") against H0 ("constant coin doublet rate everywhere") achieves TPR ≥ 0.80 at FPR ≤ 0.05 at $n = 86$ doublets ($N = 12{,}956$).

## Method (Zero `scipy`/`numba`)
- **Exact renewal-gap marginal likelihood (`log_ml_h1 - log_ml_h0`):**
  - Given observed doublet positions $0 \le d_1 < \dots < d_D < N$, inter-doublet gaps $g_j = d_{j+1} - d_j$ follow a geometric-compound sum $G = \sum_{m=1}^K L_m$, $K \sim \text{Geom}(q = 1/29)$, with exact PMF $f_{\text{gap}}(k)$ computed by 1D dynamic programming (pure NumPy) from the training word-length PMF $P(L = \ell)$ (with exact start-of-stream equilibrium distribution and right-censored end tail $S_{\text{gap}}(N - 1 - d_D)$).
  - Unconditioned log Bayes factor compares $H_1$ (reset rate $q = 1/29$ at hidden word starts) against:
    - $H_0^{\text{pinned}}$ (`supp = 0.813`, $p_0 = 0.187/29$), and
    - $H_0^{\text{matched}}$ (constant rate MLE $\hat{p} = D/(N-1)$ or $86/12955$).
  - Conditioned on $D = n$ (`n = 86`): normalizes by the exact count probability $P(D = n \mid H_1) = \sum_w P(W = w) \cdot \text{Binom}(n; w - 1, 1/29)$ computed via pure-NumPy FFT of $P(L)$ (with exact boundary rounding check), yielding the exact conditional marginal-likelihood ratio $\log \frac{P(\mathbf{d} \mid D = n, H_1)}{P(\mathbf{d} \mid D = n, H_0)}$.
- **C5b-adapted alternating/normalized Gauss-Laguerre marginal likelihood:**
  - Direct pure-NumPy port of `challenges/examples/c5b_normalized_jben34.py` using `np.polynomial.laguerre.laggauss(16)` and `math.lgamma` (zero `scipy`/`numba`), verifying both zero-dependency execution and whether a C5b alternating-session detector fires on M3L vs coin.

## Sealed Evaluation & Controls
- Fixed seed: `52020`.
- Sealed plants: **200 streams/class** at $N = 12{,}956$ across English, Latin, and Old English, plus an **exact $n = 86$-conditioned plant experiment** (200/class conditioned via rejection/exact thinning to $D = 86$) directly answering the brief's "power at $n = 86$ doublets".
- **Positive control:** Periodic fixed word-length $L = 5$ stream ($q = 1/29$, 200 streams/class, and $q = 0.5$ sanity check) MUST achieve TPR@5%FPR ≥ 0.95 under the conditional renewal marginal likelihood.
- **Decision bar:** TPR ≥ 0.80 at empirical FPR ≤ 0.05 on English/Latin/Old English conditioned plants ($n = 86$).
- **LP2 evaluation:** Report exact `log_ml_h1`, `log_ml_h0`, `log_bf_uncond`, `log_bf_cond_n86`, and `c5b_score` on canonical LP2 ($N = 12{,}956$, $D = 86$) and `gpos 9877`-excluded stream ($N = 12{,}955$).

## Non-Covered Scope
- Word-length autocorrelation between adjacent words (partially covered in S1 `S9`, neglected in i.i.d. renewal DP).
- Non-M3L filter laws (tested in R1).
