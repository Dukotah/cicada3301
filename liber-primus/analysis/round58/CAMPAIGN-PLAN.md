# Round 58 (C34) — Campaign Plan: The Construction Axis at Scale

_Pre-registered 2027-01-02 by `aadct` before any K2, K3, K4, or R1 execution output. Issues: #88 (C34)._
_Reads: `docs/ARMADA-ROADMAP.md#round-58--the-construction-axis-at-scale`, `liber-primus/ARMADA-DOCTRINE.md`, `CONTRIBUTING.md`, `challenges/c28_armada_round.py`._

## Objective

Reduce doctrine Q4 conditional #2 ("one transition model") at scale across the **panel-R51-14** register panel:

1. **K1 (`K1-decoder/`)**: Unify all eight named constructions (`KEYSKIP`, `V-NULL`, `V-BACK`, `V-DELETE`, `V-SILENT`, `V-PRODUCT`, `V-PREFIX`, `V-INTERVAL`; `V-TWOLAYER` excluded as non-identifiable per C13) into one committed decoder (`challenges/examples/c34_unified_decoder.py`) certified 7/7 on `challenges/c3_decoder_gates.py`.
2. **K2 (`K2-power-table/`)**: Measure recovery and detection power per **construction (8) × register (14 on `panel-R51-14`)** at `L = 240` on strictly held-out texts. Must-ship artefact: `K2-power-table/power_table.json`. Apply Q5: drop any construction with power `< 0.60` at `L = 240` from K3 and file as a measured ceiling.
3. **K4 (`K4-bars/`)**: Compute **per-construction matched random-key null distributions** and family-wise exponential-tail bars (`alpha = 0.05` over actual `T`) on LP2 structural starts **before** reading any real K3 scores (doctrine §4.4).
4. **K3 (`K3-sweep/`)**: Sweep Round 51-D1's bounded high-prior key families (**F1** numeric streams `8,360,056`, **F2** LP1 keys/keywords/shifts `325,252`, **F3** hashed Cicada phrases `1,804,288` → `10,489,596` trials/construction, each scored simultaneously across all 14 registers of `panel-R51-14`) on every construction surviving K2's Q5 gate, **excluding plain `KEYSKIP`** (already negative in R51-D1). Execute via Zero-MSVC NVRTC CUDA kernels on RTX 4060 in short checkpointed slices (`<= 15 min` each) respecting `gpu-queue`. Persist shards in `K3-sweep/shards/` and one `ledger_row.json` per family × construction. Persist R3 language-agnostic statistics (`ioc_n`, `min_distinct_32`, `compress_ratio`, `best_non_en`).
5. **R1 (`R1-red-team/`)**: Independent audit: (a) doublet-law preservation (`D = 86 ± ...`, lag-1 and lag-2 repeat rates on full-length `N = 12,956` streams) for all 8 constructions; (b) CPU vs GPU cross-verification on planted and random keys; (c) PREREG hash & corpus-hygiene audit; (d) explicit `NO-ERROR-FOUND` or `FOUND-ERROR` verdict.

## Dependency Disclosure

The roadmap notes K3 starts "after Round 57 starts." As of `2027-01-02`, issue `#87` (Round 57) has 0 claims and depends on Round 52 (`#82`, 0 claims). Round 58 K3 re-runs **Round 51-D1's F1/F2/F3 families** at LP2 **structural starts** (`page ∪ sect ∪ para`), which are **not** word-indexed and do not depend on Round 52/57 spacing hypotheses. If Round 57 later alters any start/spacing definition, K3's `not_covered` states exact start positions swept.

## Do-Not-Re-Run List

- **R51-D1 under plain `KEYSKIP`** (already negative at 14.67 M trials).
- **C16 family 1** (`R26-C`, `R37-U1` under `V-DELETE` / `V-SILENT`, PR #27).
- **`V-TWOLAYER`** (excluded as non-identifiable per C13).

## Crossers & Safety

Any real trial crossing its construction's K4 bar triggers an immediate STOP, independent CPU re-decode at `L = 240, 480, 960`, `CROSSER.md`, and `status: "flagged-for-oracle"` (never `positive` or `solved`).
