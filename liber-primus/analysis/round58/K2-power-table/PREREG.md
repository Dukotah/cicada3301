# Round 58 Lane K2 — Construction × Register Power Table PREREG

_Frozen 2027-01-02 before execution._

## Aiming Test
- **Q1 (hit & recognizer):** Plant held-out text from each of the 14 `panel-R51-14` registers (`testhalves-r36.npz` for registers 0..11; held-out second halves of `EN_LETTER` and `LA_LETTER` constructed disjointly from training halves) at `L = 240` printed runes under each of the 8 constructions, with fresh uniform random keys (mod 29, or mod 36 for `V-SILENT`). Measure:
  - **Mean LCS recovery** (`LCS(out, rec) / max(len(out), len(rec))`) and **fraction LCS >= 0.85**.
  - **Detection power** = fraction of plants whose `pmax14` exceeds the construction's null threshold at `T = 1`, `T = 1e6`, and `T = 1e7` (from `N_null = 500` matched wrong-key LP2/plant decodes per construction, Gaussian/exp-tail approximation reported separately from K4's full GPU null).
  - Target: recovery `>= 0.80` for readable constructions.
- **Q2 (prior fact):** R18 L7-A/L7-B showed unmeasured power invalidated ~10^10 prior decodes. The roadmap designates `K2-power-table/power_table.json` as the must-ship artefact of Round 58.
- **Q3 (boundedness):** `8 constructions × 14 registers × n_plants` (`n_plants = 20` per cell for fast decoders `KEYSKIP`, `V-NULL`, `V-BACK`, `V-PRODUCT`, `V-PREFIX`, `V-INTERVAL`; `n_plants = 12` per cell for CPU-heavy hidden-step beams `V-DELETE`, `V-SILENT`). Plus `N_null = 200` wrong-key controls per construction (wrong key false-positive rate measured).
- **Q4 (three conditionals):**
  1. Key space: uniform random keys (known key for recovery; independent wrong key for FPR).
  2. Transition model: the 8 named constructions (`V-TWOLAYER` excluded per C13).
  3. Register: all 14 registers of `panel-R51-14` (note: `V-SILENT` uses a spaced 4-gram English LM trained on `armada19` disjoint from `H.DEV_ENGLISH`, so non-English registers measure cross-register power under that decoder).
- **Q5 (kill / ceiling gate — fixed before running):** Any construction whose mean detection power on `EN_MODERN` (or `EN_LETTER`) at `L = 240`, `T = 10^7` is `< 0.60`, OR whose GPU-feasible beam recovery is `< 0.60` on held-out English, is **dropped from K3 real sweep** and filed as a measured ceiling.
  - Also report **GPU-beam parity**: if a construction's K3 sweep uses a tighter beam width `W_gpu` than K1's CPU default, K2 MUST measure power at `W_gpu` too; only `W_gpu` with power `>= 0.60` is permitted in K3!

## Must-Ship Artefact
`liber-primus/analysis/round58/K2-power-table/power_table.json`
