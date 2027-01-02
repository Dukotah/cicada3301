# RESULTS — Round 52 Lane R1 (`R1-redteam`)

**Summary:** **`2 FOUND-ERROR`, `5 NO-ERROR-FOUND`** (seed `52099`, 200 sealed streams/class, elapsed `2.25 s`, zero `scipy`/`numba`).  
**PREREG SHA-256:** `ce6212e79fc1086330732f41e2724d7af6f6c815ecf146689c20bbd30e3d83cb`  
**Reproduce:** `python3 liber-primus/analysis/round52/R1-redteam/run_r1.py`

## Audit Table
| Claim | Verdict | Evidence |
|---|---|---|
| PREREG SHA-256 hashes match on-disk `PREREG.md` for all 4 lanes | **NO-ERROR-FOUND** | Exact 64-hex match on `S1`, `S2`, `S3`, `R1` |
| LP2 canonical anchors (`N=12956`, `W=2896`, `D=86`, `23` straddles, SHA-256, `55` pp., `594` lines) | **NO-ERROR-FOUND** | Independently re-parsed from `krisyotam_runes.txt`; SHA-256 `023312066df471005264b9cbe7997cb77d2a9a6a2dc9b3316d22674023af1585`; `gpos 9877` leaves `D=86` |
| Standalone `gate.py` runs under `python3 -I --self-test` with zero `scipy`/`numba` | **NO-ERROR-FOUND** | Exit 0, `SELF-TEST PASS`, zero `scipy`/`numba` imports |
| S1 unconditioned `S2_gap_renewal_llr` / `S5_dw_count` vs rate-matched coin isolates spacing from mean $D$ | **FOUND-ERROR** | EN `S2 TPR=0.444` vs LA `S2 TPR=0.024` because EN $E[D]=104.0$ and LA $E[D]=80.3$ vs coin `86.0`; `S2-marglik` exact `n=86` conditioning removes this confounder (EN `0.120`, LA `0.105`, OE `0.165`) |
| Rival resistance: unconditioned coin-`0.813` threshold rejects `Z4(m=37)` and partial-reset M3L (`r=0.861`) | **FOUND-ERROR** | `Z4(m=37)` hits **51.5% FPR** and `M3L r=0.861` hits **38.0% FPR** at the unconditioned `0.813` threshold; even under conditioned LLR, M3L vs `Z4(m=37)` is only `TPR=0.255` and vs `r=0.861` is `TPR=0.235` |
| S2-marglik pure-NumPy Gauss-Laguerre quadrature & exact `n=86` renewal DP soundness | **NO-ERROR-FOUND** | Quadrature error `5.08e-16`; controls `1.000`; fresh-seed EN cond AUC reproduces |
| S3-covariates R50-L5 repro and delta-power claim | **NO-ERROR-FOUND** | `chi2_first=81.3973`, `r=0.7278`; `delta_AUC=-0.0175` (rate-matched); `5.0x` control `1.000` |

## Rival Construction Attack Matrix (200 streams/class, $N=12{,}956$)
| Rival Mechanism | Mean $D$ (SD) | Uncond. FPR at `0.813` thr | M3L vs Rival Uncond. TPR@5% | Cond. FPR at coin thr | M3L vs Rival Cond. TPR@5% |
|---|---:|---:|---:|---:|---:|
| `F2_strict_del_0187` (strict + 18.7% del) | 86.5 | 0.150 | 0.715 | 0.050 | 0.435 |
| `F2_strict_del_01925` (strict + 19.25% del) | 88.2 | 0.175 | 0.710 | 0.045 | 0.475 |
| `Z4_silent_picker_m35` ($m=35$) | 78.2 | 0.045 | 0.895 | 0.025 | 0.605 |
| `Z4_silent_picker_m36` ($m=36$) | 88.7 | 0.185 | 0.640 | 0.035 | 0.485 |
| `Z4_silent_picker_m37` ($m=37$) | **99.5** | **0.515** | **0.270** | **0.130** | **0.255** |
| `F3_twolayer_shift_0187` (2-layer shift) | 84.3 | 0.105 | 0.770 | 0.020 | 0.490 |
| `M3L_partial_reset_r0861` ($r=0.861$) | **89.5** | **0.380** | **0.535** | **0.175** | **0.235** |
| `M3L_partial_reset_r050` ($r=0.50$) | 52.3 | 0.000 | 1.000 | 0.010 | 0.755 |

**Bottom line:** Unconditioned scores against `supp = 0.813` do *not* identify M3L — they confuse M3L with `Z4(m=37)` and partial-reset M3L (`r=0.861`) and vary wildly across EN/LA/OE word lengths. Pure-structure `D`-conditioned tests remain severely underpowered against every rival (`0.105–0.165` vs coin, `0.235–0.605` vs rivals).
