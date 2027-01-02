# RESULTS — Round 52 Lane S2 (`S2-marglik`)

**Verdict:** `negative` — exact pure-NumPy marginal likelihood conditioned on `n = 86` doublets achieves only **0.105–0.165 TPR at 5% FPR** across English, Latin, and Old English (far below both the 0.80 bar and the 0.30 Q5 floor).  
**PREREG SHA-256:** `6db8b59086dccf4f726e0b2b75578e42a0f8e76b0686e1aaed2c6b29ff060c8e`  
**Reproduce:** `python3 liber-primus/analysis/round52/S2-marglik/run_s2.py` (seed `52020`, 200 streams/class, elapsed `6.04 s`, pure Python + NumPy, zero `scipy`/`numba`).

## Implementation Verification
- Generalized Gauss-Laguerre quadrature via Golub-Welsch tridiagonal Jacobi eigendecomposition (`np.linalg.eigh`): relative error **`5.08e-16`** against exact $\Gamma(9)/\Gamma(6) = 336$.
- Exact inter-doublet renewal-gap DP (exact empty-stream survival and `(n_runes - 2) - d[-1]` right tail, verified $\sum_{\mathbf{d}} P(\mathbf{d}) = 1.000000000000000$ at small $N$) + exact pure-NumPy truncated-FFT & discrete convolution DP for $P(D = n \mid H_1)$ (zero Gaussian approximation, zero wraparound).
- Direct pure-NumPy vectorized port of `challenges/examples/c5b_normalized_jben34.py`.

## Sealed Plant Results (200 streams/class, $N = 12{,}956$)
| Register | Exact `n=86` cond. AUC | Exact `n=86` cond. TPR@5% (Wilson 95%) | Uncond. vs `0.813` TPR@5% | C5b alt. AUC (50/cl) | LP2 $\log \text{BF}_{\text{cond}}$ (BF) | LP2 pct (M3L / Coin) | $P(D=86 \mid \text{M3L})$ |
|---|---:|---:|---:|---:|---:|---:|---:|
| **English** | 0.744 | **0.120** (0.082–0.172) | 0.845* | 0.512 | +0.5996 (1.82) | 71.5% / 86.5% | 0.00801 |
| **Latin** | 0.731 | **0.105** (0.070–0.155) | 0.165* | 0.537 | +1.0006 (2.72) | 98.0% / 99.5% | 0.03556 |
| **Old English** | 0.751 | **0.165** (0.120–0.223) | 0.610* | 0.534 | +0.6986 (2.01) | 79.0% / 92.0% | 0.02536 |

*\*Unconditioned power swings from `0.845` (EN) to `0.165` (LA) purely from corpus mean word length vs pinned coin `0.813`.*  
On LP2, the C5b alternating-session detector scores **`-1.9759`** (consistent with no macro-scale session structure).

## Positive Controls (`passed = True`)
- Periodic fixed word length $L = 5$ conditioned at exact `n = 86`: **AUC 1.000 / TPR@5% 1.000**.
- Pure-NumPy C5b port on 15 alternating sessions (contrast 2.5×, 40/class): **AUC 1.000 / TPR@5% 1.000**.

## Honest Note on Mean-$D$ Conditioning
Exact renewal-gap marginal likelihood improves AUC over R51's short-lag pair baseline (`0.681 → 0.744`), but **still cannot separate M3L from a coin at `n = 86` doublets**. On LP2 itself, the conditional Bayes factors (1.82–2.72) are weak/inconclusive across all three registers.
