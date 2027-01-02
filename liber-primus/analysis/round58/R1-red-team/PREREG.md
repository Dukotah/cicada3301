# Round 58 Lane R1 — Red Team Audit PREREG

_Frozen 2027-01-02 before execution._

## Aiming Test
- **Q1 (hit & recognizer):** Audit returns explicit `NO-ERROR-FOUND` or `FOUND-ERROR` in `R1-red-team/RESULTS.md` covering four checks:
  1. **Doublet-law preservation (Roadmap R1 mandate):** Generate `n = 20` full-length (`N = 12,956` printed runes) plants per construction (all 8 constructions) using real held-out English prose, and compare doublet count `D` (real LP2 = `86`), lag-1 repeat rate (`0.00664`), and lag-2 repeat rate (`0.0340`). Flag any construction whose plants deviate from `D = 86` beyond the central 99% Poisson/empirical envelope.
  2. **CPU vs GPU numerical parity:** On every construction swept in K3, cross-check `>= 64` trials (mix of planted true keys and random LP2 keys) between the pure-Python reference decoder (`c34_unified_decoder.py`) and the CUDA kernel output (`pmax14`, `arg14`, `plain_idx`). Fail if max `|delta pmax14| > 0.05` or planted recovery mismatches.
  3. **Provenance & hygiene:** Verify every lane's `prereg.sha256` matches `PREREG.md`, check no training/held-out corpus overlap, confirm `c3_decoder_gates.py` runs sandboxed (7/7), confirm `V-TWOLAYER` excluded, confirm `KEYSKIP` not re-run in K3, confirm all R3 fields present in shards and `ledger_row.json`.
  4. **Statistical bar sanity:** Verify K4 empirical null max <= K4 bar, verify K4 tail fit `beta > 0`, and check real vs null tail counts (`n(pmax14 >= 5.0)`, `>= 6.0`) to confirm no unflagged anomaly or bug.
- **Q2 (prior fact):** Roadmap R58 R1 explicitly asks whether constructions' plants preserve LP2's doublet law (`D = 86 ± ...`).
- **Q3 (boundedness):** `8 × 20 = 160` full-length streams + `64 × n_constructions` CPU/GPU spot checks.
- **Q4 (three conditionals):**
  1. Key space: synthetic uniform keys for doublet audit; planted + LP2 random keys for parity.
  2. Transition model: exact encoders from `c9_rejection_loops.py`, `c11_alt_constructions.py`, `c17_retsam3301/*.py`.
  3. Register: `panel-R51-14` for parity; English prose (`H.english_sentences`) for doublet law.
- **Q5 (kill condition):** Any `FOUND-ERROR` halts final PR handback until resolved or transparently documented as a ceiling/deviation.
