# Round 58 Lane K1 — Unified Construction-Aware Decoder PREREG

_Frozen 2027-01-02 before execution._

## Aiming Test
- **Q1 (hit & recognizer):** Single Python module `challenges/examples/c34_unified_decoder.py` exposing `decode(C, K, sign=-1, construction="KEYSKIP", ...)` covering all 8 constructions (`KEYSKIP`, `V-NULL`, `V-BACK`, `V-DELETE`, `V-SILENT`, `V-PRODUCT`, `V-PREFIX`, `V-INTERVAL`) with `V-TWOLAYER` explicitly excluded (C13). Must pass `python3 challenges/c3_decoder_gates.py challenges/examples/c34_unified_decoder.py` **7/7 QUALIFIED** inside `_sandbox.py`.
- **Q2 (prior fact):** Individual pieces exist across `challenges/examples/` (C9 `c9_vnull_luxia.py`, C11 `c11_beam_hidden_rev2.py`, C17 `c17_construction_aware_decoders.py`, `c17_retsam3301/*.py`, R47 `V-BACK`). Unifying them removes ad-hoc incompatibilities.
- **Q3 (boundedness):** Deterministic software deliverable; 7 C3 gates + construction smoke tests across held-out plants.
- **Q4 (three conditionals):**
  1. Key space: C3/C9/C11/C17 synthetic plants with known or wrong keys.
  2. Transition model: the 8 named constructions; `V-TWOLAYER` excluded.
  3. Register: `panel-R51-14` trigram LM (`EN_MODERN`..`LA_LETTER`, SHA `f81d4134...`) plus C3 English quadgrams (`lp.score`).
- **Q5 (kill condition):** If `c34_unified_decoder.py` fails any of the 7 C3 gates, freeze stops and decoder is fixed before K2/K3 may run.

## Frozen Default Parameters
- `KEYSKIP`: `skipdecode.beam_decode(o=0, beam_w=400, max_skip=3)`.
- `V-NULL`: sparse algebraic jump DAG Viterbi (`supp = H.EXACT_SUPP`, `LOG_NULL = log(supp/28)`, `LOG_SURV = log(1-supp)`, `max_null_run = 6`, panel-R51-14 LM).
- `V-BACK`: key-pointer beam (`beam_w = 128`, `max_back = 3`, `p_back = H.EXACT_SUPP`, panel-R51-14 LM).
- `V-DELETE`: hidden-step beam mod 29 (`delta = 0.187`, `beam_w = 128`, `extra = 3`, top-k `(4,3,2)` by LM).
- `V-SILENT`: hidden-step beam mod 36 (`M = 36`, `beam_w = 128`, `extra = 3`, top-k `(4,3,2)` by spaced 4-gram LM).
- `V-PRODUCT`: multiplicative-feedback beam (`inv` mod 29, `p_rew = 0.0276 * (1 - 29*86/12955)`, `beam_w = 128`, panel-R51-14 LM).
- `V-PREFIX`: exact deterministic O(L) prefix decoder (skip doublets, `d = 1 + (a + take(28)) % 28`, escape `27`).
- `V-INTERVAL`: exact 2-rune block joint integer-transport beam (`n = 29^b`, `m = 28^(#nonzero)`, `beam_w = 128`, max candidates per block `64`, panel-R51-14 LM).
- All decodes compute doctrine R3 statistics: `ioc_n`, `min_distinct_32`, `compress_ratio`, `pmax14`, `arg14`.
