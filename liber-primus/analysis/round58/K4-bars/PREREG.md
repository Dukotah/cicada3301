# Round 58 Lane K4 — Per-Construction Matched Nulls & Bars PREREG

_Frozen 2027-01-02 before execution and before reading any K3 real-key score._

## Aiming Test
- **Q1 (hit & recognizer):** For each construction entering K3, measure the distribution of `pmax14` (max z-score over all 14 `panel-R51-14` registers, `L = 240`) on **independent uniform random keys** applied to the real LP2 structural-start windows (identical decoder, identical `W_gpu`, identical `sign`/`rmap` treatment as K3).
- **Q2 (prior fact):** Doctrine §4.4 forbids fixed bars at high `N` (`T ~ 10^7` per construction); each construction has a distinct effective hypothesis freedom (e.g., deterministic `V-PREFIX` vs branching `V-PRODUCT` / `V-INTERVAL` / `V-BACK` / `V-NULL`).
- **Q3 (boundedness):** `N_null = 524,288` (`2^19`) matched random-key GPU trials per construction across the 61 LP2 structural starts (or `>= 262,144` if a construction exceeds 5 min for `2^19`). Exponential tail fit to the top `q = 0.001` (`k = max(50, int(0.001 * N_null))`) of null trials:
  `bar(T) = t_q + beta * ln(q * T / 0.05)`
  plus empirical null max and predicted median null max `t_q + beta * ln(q * N_null / ln 2)`.
  Also compute a global family-wise bar across **all** K3 constructions combined (`T_all = sum_c T_c`).
- **Q4 (three conditionals):**
  1. Key space: iid uniform keys mod `M` (`M = 29`, or `36` for `V-SILENT`).
  2. Transition model: exact same CUDA kernel + beam width `W_gpu` as K3 for each construction.
  3. Register: `panel-R51-14` (all 14 registers simultaneously, exact `mu14/sd14` at `L = 240`).
- **Q5 (kill condition):** If any K4 null run fails CPU-vs-GPU cross-check (max `|delta pmax14| > 0.05` on 64 spot-checked trials) or yields `beta <= 0` / NaN, K3 may not read real keys until fixed.
