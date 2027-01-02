# Round 52 (C28, #82) Synthesis — Tell M3L from the coin

**Verdict: `negative`.** No ciphertext-only statistic separates **M3L** (strict anti-repeat inside true words, cleared at every true word start, shuffled printed lengths) from the **coin filter** at power ≥ 0.80 and FPR ≤ 0.05 at LP2's length ($N = 12{,}956$) and doublet count ($D = 86$).

The previous R51 baseline (`14%` power, `AUC = 0.681`) improves slightly under the **exact renewal-gap marginal likelihood** (`S2-marglik`, `AUC = 0.731–0.751`), but pure-structure power conditioned on `n = 86` doublets remains only **12.0 % (EN), 10.5 % (LA), and 16.5 % (OE)** — below both the 0.80 bar and the 0.30 Q5 kill floor.

## Lane Summary
| Lane | Result | Key Numbers (TPR@5%FPR / AUC) | PREREG SHA-256 (prefix) |
|---|---|---|---|
| **S1** `S1-statzoo` | `negative` | 10 stats × 250/cl × {EN, LA, OE}. R51 baseline `S1`: EN `0.088 / 0.683`, LA `0.064 / 0.703`, OE `0.124 / 0.720`. Pure spacing stats `0.024–0.124`. `gpos 9877`: `D=86` unchanged ($\Delta S_2 = +0.00147$). Positive controls `1.000`. | `0cdfffa49838` |
| **S2** `S2-marglik` | `negative` | Pure-NumPy exact `n=86` renewal DP: EN **`0.120 / 0.744`**, LA **`0.105 / 0.731`**, OE **`0.165 / 0.751`**. LP2 $\log\text{BF}_{\text{cond}}$: `+0.59` (EN), `+0.99` (LA), `+0.69` (OE). C5b alternating port blind (`0.51–0.54`, LP2 `-1.98`). Controls `1.000`. | `6db8b59086dc` |
| **S3** `S3-covariates` | `negative` | R50-L5 repro exact (`594` lines, $\chi^2=81.40$, $r=0.7278$). LP2 doublets show zero boundary enrichment (`4/3.94` line, `0/0.36` page, `23/19.22` word straddles, width $z=-0.31$). $\Delta\text{AUC} = -0.0175$ (matched), $-0.0041$ (pinned). `5.0x` control `1.000` (`2.5x` prereg `0.870`). | `166d4d2e73c8` |
| **R1** `R1-redteam` | `audit` | **`2 FOUND-ERROR`, `5 NO-ERROR-FOUND`**: flags mean-$D$ confounder in unconditioned `S1` (`EN 0.444` vs `LA 0.024`) and rival failures (`Z4 m=37` FPR **`0.515`**, partial-reset `r=0.861` FPR **`0.380`** at `0.813` thr). All hashes, LP2 anchors, and isolated `gate.py` verified clean. | `ce6212e79fc1` |

## Must-Ship Artifact
`liber-primus/analysis/round52/gate.py` runs standalone under `python3 -I` (stdlib + NumPy only; zero `scipy`/`numba`):
- `python3 -I liber-primus/analysis/round52/gate.py --self-test` → `SELF-TEST PASS` (`cond_n86: AUC 0.6986, TPR 0.070`; `vs_pinned_0813: 0.610`; `periodic L=5 control: 1.000`).

## Why Apparent High Power vs `0.813` Is Misleading
At fixed $N = 12{,}956$, corpus mean word length drives $E[D_{\text{M3L}}]$: **EN `104.0`**, **OE `95.9`**, **LA `80.3`**, versus pinned coin `83.5` and LP2 `86`. Any unconditioned test against `supp = 0.813` mostly detects mean-$D$ offset — it leaps to `0.845` on English, collapses to `0.165` on Latin, and triggers **51.5% false positives** on the memoryless `Z4(m=37)` picker ($D \approx 99.5$).

## What Changes
- **M3L remains leading, not identified.** The 86 doublets cannot be proven to mark true word starts from ciphertext statistics alone (replace "14 %" with **10.5–16.5 % exact `n=86` renewal-likelihood bound**).
- **Round 57** must continue testing conditional word-indexed rows under **both** spacing hypotheses (in-order and shuffled M3L).
- **T7 (+0.380)** remains unexplained by M3L, coin, `F2`, `Z4(m=35–37)`, and `F3`.
- **Pre-registration comments on #82:** Claim `#issuecomment-8314134521`, PREREG SHA-256 `#issuecomment-8314148462` (both posted before any experiment ran).
