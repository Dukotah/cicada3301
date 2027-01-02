# RESULTS — Round 52 Lane R1 (`R1-redteam`)

**Summary:** **`2 FOUND-ERROR`, `5 NO-ERROR-FOUND`** (seed `52099`, 200 sealed streams/class for S1/S2/`gate.py`, 60/class for S3 greedy-wrap covariates, elapsed `14.71 s`, zero `scipy`/`numba`).  
**PREREG SHA-256:** `ce6212e79fc1086330732f41e2724d7af6f6c815ecf146689c20bbd30e3d83cb`  
**Reproduce:** `python3 liber-primus/analysis/round52/R1-redteam/run_r1.py`

## Audit Table
| Claim | Verdict | Evidence |
|---|---|---|
| PREREG SHA-256 hashes match on-disk `PREREG.md` for all 4 lanes | **NO-ERROR-FOUND** | Exact 64-hex match on `S1`, `S2`, `S3`, `R1` |
| LP2 canonical anchors (`N=12956`, `W=2896`, `D=86`, `23` straddles, SHA-256, `55` pp., `594` lines) | **NO-ERROR-FOUND** | Independently re-parsed from `krisyotam_runes.txt`; SHA-256 `023312066df471005264b9cbe7997cb77d2a9a6a2dc9b3316d22674023af1585`; `gpos 9877` leaves `D=86` |
| Standalone `gate.py` runs under `python3 -I --self-test` with zero `scipy`/`numba` | **NO-ERROR-FOUND** | Exit 0, `SELF-TEST PASS`, zero `scipy`/`numba` imports |
| S1 unconditioned `S2_gap_renewal_llr` / `S5_dw_count` vs rate-matched coin isolates spacing from mean $D$ | **FOUND-ERROR** | EN `S2 TPR=0.444` vs LA `S2 TPR=0.024` because EN $E[D]=104.0$ and LA $E[D]=80.3$ vs coin `86.0`; `S2-marglik` exact `n=86` conditioning removes this confounder (EN `0.120`, LA `0.105`, OE `0.165`) |
| Rival resistance: unconditioned coin-`0.813` score resists `Z4(m=37)` and partial-reset M3L (`r=0.861`); exact `n=86` resists rivals | **FOUND-ERROR** | Unconditioned `0.813` thr flags `Z4(m=37)` (**47.5% FPR** S2, **45.5%** `gate.py`) and `M3L r=0.861` (**35.5% FPR** S2, **33.5%** `gate.py`). Under true exact `n=86` conditioning, **every** rival stays far below 0.80 (`M3L vs rival` S2 TPR@5% = **`0.040–0.180`**, AUC **`0.518–0.748`**) |
| S2-marglik pure-NumPy Gauss-Laguerre quadrature & exact `n=86` renewal DP reproduce on fresh R1 seed | **NO-ERROR-FOUND** | Quadrature error `5.08e-16`; controls `1.000`; fresh-seed EN exact `n=86` R1 `AUC=0.6941, TPR@5%=0.135` vs S2 `AUC=0.7437, TPR@5%=0.120` ($\Delta\text{AUC}=-0.0496$, $\Delta\text{TPR}=+0.015$, within 200/class sampling SE) |
| S3-covariates R50-L5 repro and delta-power claim | **NO-ERROR-FOUND** | `chi2_first=81.3973`, `r=0.7278`; `delta_AUC=-0.0175` (rate-matched); `5.0x` control `1.000`; R1 exact `n=86` S3-cov-only M3L vs Coin `AUC=0.571` (60/class) |

## Part 1 — Exact `n = 86` Conditioned Audit (Primary, Zero Mean-$D$ Confounder)
Fresh-seed reference **M3L vs Coin** at exact `D = 86`:
- `S2` exact DP `cond_renewal_llr`: **`AUC = 0.6941`, `TPR@5% = 0.135`** (thr `+0.6383`; vs S2-marglik `0.7437 / 0.120`)
- `S1` rate-free short-lag pair score: **`AUC = 0.6436`, `TPR@5% = 0.075`**
- `gate.py` `renewal_llr`: **`AUC = 0.6992`, `TPR@5% = 0.195`**
- `S3` covariates-only 5-fold CV LDA (60/class): **`AUC = 0.5706`, `TPR@5% = 0.083`**

| Rival Mechanism (exact `D = 86`) | S2 FPR at `Coin(86)` thr | M3L vs Rival `S2` AUC / TPR@5% | M3L vs Rival `S1` short-lag AUC | M3L vs Rival `gate.py` TPR@5% | M3L vs Rival `S3` cov AUC (60/cl) |
|---|---:|---:|---:|---:|---:|
| `F2_strict_del_0187` (strict + 18.7% del) | 0.050 | 0.709 / 0.145 | 0.665 | 0.130 | 0.503 |
| `F2_strict_del_01925` (strict + 19.25% del) | 0.035 | 0.748 / 0.175 | 0.705 | 0.175 | 0.655 |
| `Z4_silent_picker_m35` ($m=35$) | 0.090 | 0.669 / 0.060 | 0.626 | 0.055 | 0.555 |
| `Z4_silent_picker_m36` ($m=36$) | 0.030 | 0.732 / 0.180 | 0.665 | 0.195 | 0.482 |
| `Z4_silent_picker_m37` ($m=37$) | 0.100 | 0.681 / 0.060 | 0.622 | 0.055 | 0.586 |
| `F3_twolayer_shift_0187` (2-layer shift) | 0.080 | 0.688 / 0.070 | 0.655 | 0.080 | 0.509 |
| `M3L_partial_reset_r0861` ($r=0.861$) | 0.090 | 0.546 / 0.040 | 0.483 | 0.055 | 0.578 |
| `M3L_partial_reset_r050` ($r=0.50$)* | 0.105 | 0.518 / 0.060 | 0.517 | 0.090 | 0.433 |

*\*Note:* For `r = 0.50`, unconditioned `E[D] = 52.7`, so `D = 86` is a `~4.6σ` tail. Sampled via exact Bayes-rule importance reweighting (`pool = 40,000` corpus windows, `ESS = 12,635.2`, posterior `mean_B = 3,159.3` true word starts); all other rows use exact literal rejection sampling.

## Part 2 — Unconditioned vs Pinned `0.813` Audit (Mean-$D$ Confounded View)
Kept strictly separate from Part 1. Against a single scalar `Coin(0.813)` 95% threshold (`m3l_D_mean = 105.33`, `coin_D_mean = 82.66`), unconditioned `M3L vs Coin` reaches `AUC = 0.966 / TPR@5% = 0.840` — **entirely driven by mean $D$**, which falsely flags rivals with higher $D$:

| Rival Mechanism (unconditioned) | Emp. $D$ (SD) | Exact $E[D]$ | S2 FPR at `0.813` thr | `gate.py` FPR at `0.813` thr | M3L vs Rival S2 TPR@5% |
|---|---:|---:|---:|---:|---:|
| `F2_strict_del_0187` | 86.08 (9.22) | 85.95 | 0.115 | 0.090 | 0.720 |
| `F2_strict_del_01925` | 88.98 (9.79) | 88.46 | 0.190 | 0.165 | 0.600 |
| `Z4_silent_picker_m35` | 79.03 (8.69) | 78.83 | 0.040 | 0.035 | 0.865 |
| `Z4_silent_picker_m36` | 88.11 (10.06) | 89.34 | 0.175 | 0.160 | 0.575 |
| `Z4_silent_picker_m37` | **99.75 (10.40)** | **99.27** | **0.475** | **0.455** | **0.250** |
| `F3_twolayer_shift_0187` | 83.53 (10.44) | 83.54 | 0.105 | 0.100 | 0.640 |
| `M3L_partial_reset_r0861` | **90.28 (10.29)** | **90.69** | **0.355** | **0.335** | **0.445** |
| `M3L_partial_reset_r050` | 51.39 (7.86) | 52.67 | 0.000 | 0.000 | 1.000 |

## Why `cond_renewal_llr` Must Never Be Thresholded Across Differing `D`
Null quantile diagnostic (`300` exact-`k` pure Coin draws per row, evaluated against the `k = 86` 95th percentile threshold `+0.6383`):
- `k = 78`: mean `-0.242`, `q95 = +0.559`, FPR at `k=86` thr = **`0.000`**
- `k = 86`: mean `-0.508`, `q95 = +0.648`, FPR at `k=86` thr = **`0.057`**
- `k = 99`: mean `-0.728`, `q95 = +0.810`, FPR at `k=86` thr = **`0.233`**
- `k = 105`: mean `-0.920`, `q95 = +0.952`, FPR at `k=86` thr = **`0.257`**

**Bottom line:** Unconditioned scores against `supp = 0.813` do *not* identify M3L — they confuse M3L with `Z4(m=37)` and partial-reset M3L (`r=0.861`). Under exact `n = 86` conditioning, **none** of `S1`, `S2`, `S3`, or `gate.py` separates M3L from any memoryless rival (`F2`, `Z4`, `F3`: `S2 TPR@5% = 0.060–0.180`) or partial-reset M3L (`0.040–0.060`).
