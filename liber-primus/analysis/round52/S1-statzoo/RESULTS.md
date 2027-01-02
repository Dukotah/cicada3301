# RESULTS — Round 52 Lane S1 (`S1-statzoo`)

**Verdict:** `negative` — no ciphertext-only statistic separates M3L from a rate-matched coin filter at power ≥ 0.80 (FPR ≤ 0.05) at $N = 12{,}956$.  
**PREREG SHA-256:** `0cdfffa498386c7715c7cb5e8affce3228d14ac0182353141cdffb7de74f8b54`  
**Reproduce:** `python3 liber-primus/analysis/round52/S1-statzoo/run_s1.py` (seed `52010`, 250 streams/class, elapsed `8.23 s`, pure Python + NumPy).

## Corpus Summary (SPEC Section 4 cleaning slices applied)
| Register | Files | Words | Mean word length | $E[W]$ at 12,956 | $E[D_{\text{M3L}}]$ |
|---|---:|---:|---:|---:|---:|
| **English** | 6 | 698,155 | 4.2961 | 3,015.76 | 103.96 |
| **Latin** | 7 | 360,292 | 5.5628 | 2,329.05 | 80.28 |
| **Old English** | 3 | 47,222 | 4.6595 | 2,780.53 | 95.85 |

## Ten Statistics (English, 250 streams/class, 5-fold CV where fitted)
| # | Statistic | Primary (Q5) | vs Pinned `0.813` (AUC / TPR@5%) | vs Rate-Matched `86/12955` (AUC / TPR@5%) | LA matched TPR@5% | OE matched TPR@5% |
|---:|---|:---:|---:|---:|---:|---:|
| 1 | `S1_shortlag_pair_llr` | ✓ | 0.657 / 0.188 | 0.683 / 0.088 | 0.064 | 0.124 |
| 2 | `S2_gap_renewal_llr` | ✓ | 0.950 / 0.776 | 0.872 / 0.444* | 0.024* | 0.192* |
| 3 | `S3_wordpos_joint` | ✓ | 0.509 / 0.048 | 0.545 / 0.072 | 0.060 | 0.076 |
| 4 | `S4_sep_dist` | ✓ | 0.479 / 0.016 | 0.516 / 0.028 | 0.060 | 0.032 |
| 5 | `S5_dw_count` | ✓ | 0.938 / 0.736 | 0.900 / 0.556* | 0.252* | 0.420* |
| 6 | `S6_gap_fft_power` | — | 0.562 / 0.064 | 0.574 / 0.064 | 0.100 | 0.096 |
| 7 | `S7_runlength_fano` | — | 0.488 / 0.024 | 0.520 / 0.024 | 0.104 | 0.028 |
| 8 | `S8_k_order_spacing` | — | 0.654 / 0.104 | 0.604 / 0.036 | 0.052 | 0.044 |
| 9 | `S9_markov_renewal_llr` | — | 0.761 / 0.300 | 0.738 / 0.244 | 0.076 | 0.168 |
| 10 | `S10_composite_llr` | — | 0.947 / 0.776 | 0.863 / 0.408* | 0.052* | 0.116* |

*\*Mean-$D$ confounder (flagged by R1):* English ($E[D]=104.0$) and Old English ($E[D]=95.9$) exceed the rate-matched coin ($86.0$), whereas Latin ($E[D]=80.3$) falls **below** it and flips `S2` to `0.024`. Pure-structure statistics (`S1`, `S3`, `S4`, `S6`, `S7`, `S8`) stay in **0.024–0.124** across all three languages; exact `n = 86`-conditioned power is measured in `S2-marglik` (**0.105–0.165**).

## Q5 Kill Check & Positive Controls
- Best primary-5 vs rate-matched coin (unconditioned): `S5_dw_count` (`TPR = 0.556`, driven by mean-$D$ offset `104.0` vs `86.0`); best pure-spacing primary-5: `S1_shortlag_pair_llr` (`TPR = 0.088`, `AUC = 0.683`, reproducing R51's `0.6814`).
- Best all-10 vs pinned `0.813` coin: `S2_gap_renewal_llr` (`TPR = 0.776`, `AUC = 0.950`), still **below 0.80** and invalid against Latin (`0.200`) or `Z4(m=37)` (see R1).
- **Positive controls (`passed = True`):** Periodic $L=5$ ($q = 1/29$) `renewal_llr`: **AUC 1.000 / TPR 1.000**; periodic $L=5$ ($q = 0.5$) `fft_p5`: **AUC 1.000 / TPR 1.000**.

## LP2 Evaluation & `gpos 9877` Sensitivity
- Canonical LP2 ($N=12{,}956, W=2{,}896, D=86$): `S1 = 0.6951`, `S2_pinned = -1.0481`, `S2_matched = -1.0843`, `S5_pinned = -0.9914`, `S7_t7_ac1 = 0.380`.
- Excluding `gpos 9877` (rune index `23`, neighbors `[19, 23, 26]`): **`D = 86` unchanged**, `S2_matched = -1.0828` ($\Delta = +0.00147$).
