# PREREG — Round 52 Lane S1 (`S1-statzoo`)

**Frozen before running any experiment or generating results.**  
**Date:** 2027-01-02  
**Hypothesis:** There exists a ciphertext-only statistic that separates M3L (strict anti-repeat inside true words, reset at every true word start, printed word lengths shuffled) from the coin filter at TPR ≥ 0.80 at FPR ≤ 0.05 on sealed plants of LP2 length ($N = 12{,}956$).

## Fixed Parameters & Data
- Stream length: $N = 12{,}956$ runes (`gpos 9877` sensitivity also evaluated at $N = 12{,}955$).
- Alphabet: $M = 29$ runes, uniform key mod 29.
- LP2 reference constants: $W = 2{,}896$ printed words, $D = 86$ doublets, $23/86$ straddling printed word breaks.
- Coin baselines (both run separately):
  1. **Pinned coin:** `supp = 0.813` ($p_0 = 0.187/29 = 0.00644828$).
  2. **Rate-matched coin:** $p_0 = 86/12955 = 0.00663836$ (`supp = 0.8074875`).
- Sealed plants: **250 streams/class** (500 per comparison) per language × coin pairing, fixed seed `52010`.
- Registers (letter-wise 1:1 Latin letter → rune mapping per `round51/I1-lettercount-instruments/lw.py`, 22 single-letter runes; OE explicitly folds `Æ→AE`, `Œ→OE`, `Þ→T`, `Ð→D`, diacritics stripped):
  - **English (`english`):** `pg2701_moby_dick.txt`, `pg1342_pride_prejudice.txt`, `pg1661_sherlock.txt`, `pg205_walden.txt`, `pg132_art_of_war.txt`, `pg2680_meditations.txt`.
  - **Latin (`latin`):** `pg218_caesar_bello_gallico_1_4_la.txt`, `pg18837_caesar_bello_gallico_5_8_la.txt`, `pg227_virgil_aeneid_la.txt`, `pg231_virgil_georgicon_la.txt`, `pg23306_descartes_meditationes_la.txt` (lines 146–2225), `pg28233_newton_principia_la.txt` (strip transcriber's note + line 14114+), `pg33849_augustine_confessiones_la.txt` (strip `[Sidenote: ...]` + line 11843+).
  - **Old English (`old_english`):** `oedt_ang_train.txt`, `oedt_ang_dev.txt`, `oedt_ang_test.txt`.

## Ten Pre-Registered Ciphertext-Only Statistics
**First 5 primary statistics (strict Q5 kill check):**
1. `S1_shortlag_pair_llr` — R51 baseline: short-lag doublet pair counts $\Delta \in \{1..12\}$ weighted by out-of-fold $\log(g_{\text{M3L}}(\Delta)/g_{\text{coin}}(\Delta))$.
2. `S2_gap_renewal_llr` — exact inter-doublet gap renewal log-likelihood ratio using DP-convolved gap PMF $f_{\text{gap}}(k)$ for $G = \sum_{m=1}^K L_m$, $K \sim \text{Geom}(1/29)$ vs homogeneous Bernoulli coin.
3. `S3_wordpos_joint` — log-likelihood ratio / chi-squared statistic of doublet position within printed word `(pos_in_word, wlen)` against uniform null.
4. `S4_sep_dist` — distance from each doublet to nearest printed word separator (plus straddle indicator).
5. `S5_dw_count` — exact Binomial LLR of observed doublet count $D$ given printed word count $W$: $\log \text{Binom}(D; W-1, 1/29) - \log \text{Binom}(D; N-1, p_0)$. (Carries zero signal by construction against rate-matched coin fitted to each stream's $D$.)

**Additional 5 statistics (6–10):**
6. `S6_gap_fft_power` — normalized spectral power of doublet indicator in the word-frequency band $[1/7, 1/2.5]$ cycles/rune.
7. `S7_runlength_fano` — filter-on inter-doublet gap regularity: negative coefficient of variation ($-\text{SD}/\text{mean}$) and T7 lag-1 gap autocorrelation reported alongside.
8. `S8_k_order_spacing` — excess/deficit of short-window clusters ($\Delta \le 3$ and $\Delta \le 6$ plus lag-2/3 renewal contrast).
9. `S9_markov_renewal_llr` — second-order inter-doublet gap/window transition score combining consecutive gap pair density $(g_j, g_{j+1})$ vs independent coin pairs.
10. `S10_composite_llr` — 5-fold cross-validated regularized logistic / linear-discriminant combination of the non-`D` spacing features (`S1, S2, S6, S7, S8, S9`) evaluated on rate-matched and pinned coin.

## Thresholds, Controls & Q5 Kill Rule
- **Decision bar:** TPR ≥ 0.80 at empirical FPR ≤ 0.05 (95th percentile of coin null, evaluated via 5-fold cross-validation where weights are learned to prevent overfitting).
- **Q5 kill rule:** If the best of the first 5 primary statistics achieves TPR@5%FPR < 0.30 on **rate-matched** English plants at $N = 12{,}956$, record the Q5 ceiling honestly; continue reporting all 10 statistics and Latin/Old English comparisons to satisfy the round's full contract.
- **Positive control:** Two planted high-signal controls (periodic fixed-length words $L = 5$ with $q = 1/29$ reset, and periodic $L = 5$ with $q = 0.5$ reset; 200 streams/class) MUST reach TPR@5%FPR ≥ 0.95 on `S2_gap_renewal_llr` / `S6_gap_fft_power`.
- **Ledger status rule:** Never emit `positive`/`solved`/`confirmed`/`hit`. File as `negative` (with `positive_control: "passed"`, `threshold_fixed_in_advance: true`, `not_covered`, `coverage`, `three_conditionals`) if no pure-structure statistic clears 0.80 at 5% FPR, or `measured` / `inconclusive` if mixed across pinned vs rate-matched coin.

## Non-Covered Scope
- Rival mechanisms (`F2` deletion, `Z4(m)` silent picker, `F3` two-layer shift, partial reset) are deferred to R1.
- Unshuffled word-order models are Round 54.
- T7 autocorrelation (+0.380) is not explained by either M3L or coin.
