# R1-red-team — RESULTS

Independent audit of all Round 58 (C34) claims, data provenance, parity, doublet-law preservation, and top-1 shard re-decodes.

| Claim | Check | Verdict |
|---|---|---|
| K1 decoder C3 certification | `c3_certificate.txt` 7/7 passed after final edit | `NO-ERROR-FOUND` |
| Doublet-law preservation (8 constructions) | 20 × `N=12,956` streams each vs LP2 `D=86` (`|z| <= 0.37`) | `NO-ERROR-FOUND` |
| K2 power table & ceiling drops | `power_table.json` + `bw=400` sensitivity check (`0/4` clear bars) | `NO-ERROR-FOUND` |
| GPU vs CPU parity (5 constructions × 64 trials) | `max|dp| = 0.00001`, `arg_match = 1.000` (after pre-sweep parity-pack fix) | `NO-ERROR-FOUND` |
| K4 matched random-key bars (`2,097,152 × 5`) | `sum(hist) == 2,097,152` on all 5; SHA-256 frozen before K3 | `NO-ERROR-FOUND` |
| K3 sweep completeness (`52,447,980` trials) | All 15 shards `done=True`, `sum(hist)==expected`, `0` crossers | `NO-ERROR-FOUND` |
| K3 top-1 independent CPU re-decode (15/15) | `max|gpu - cpu| = 0.000003` across F1/F2/F3, ±1, id/atbash | `NO-ERROR-FOUND` |
| R58 dependency disclosure (#87 / C33) | Disclosed in `CAMPAIGN-PLAN.md` (F1/F2/F3 not word-indexed) | `NO-ERROR-FOUND` |

## Pre-sweep bugs caught & fixed
- `c34_unified_decoder.py`: `decode_hidden_beam` updated to match `c11_beam_hidden_rev2.py` verbatim; C3 re-certified 7/7.
- `pack_r58_data.py`: `V-PREFIX` `sign=+1` plant generation now negates only `take(29)` shifts; `V-NULL`/`V-BACK` parity plants sliced `[:240]` before CPU reference decode.
- `run_r58_gpu.py`: removed unsupported NVRTC `-O3`, replaced `ctypes.byref` with `ctypes.addressof`, added adaptive `save_thr` per construction, fixed F3 `elapsed_s`.

## Minor non-blocking note
- Windows `time.time()` ~15.6 ms resolution under-reports `V-PREFIX`/`V-INTERVAL` F1 `elapsed_s` (`0.01s`); no effect on scores, histograms, or coverage.
