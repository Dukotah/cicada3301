# Round 58 (C34) — The Construction Axis at Scale

## Outcome
Completed all 5 lanes (K1–K4 + R1) on `panel-R51-14` (`L=240`, 14 registers, `g2_lmt14.f32`). **0 crossers** across **`52,447,980` trials** (`5` constructions × `10,489,596` R51-D1 trials in `F1/F2/F3`). Two hidden-step constructions (`V-DELETE`, `V-SILENT`) are documented as intrinsic `L=240` power ceilings (`power_T1e7 = 0.00`).

## Key Artifacts
- **K1 Unified Decoder:** `challenges/examples/c34_unified_decoder.py` — C3 **7/7 QUALIFIED** (`K1-decoder/c3_certificate.txt`), R3 stats (`ioc_n`, `min_distinct_32`, `compress_ratio`).
- **K2 Power Table (must-ship):** `K2-power-table/power_table.json` (`sha256: 49186d8b3f3c586e…`).
- **K4 Matched Nulls:** `K4-bars/k4_bars.json` (`2,097,152 × 5 = 10,485,760` trials, `sha256: dcc844c160612f3e…`).
- **K3 Shards:** `K3-sweep/shards/*.json` (15 shards, all `done=True`, `sum(hist) == expected`).
- **R1 Red Team:** `NO-ERROR-FOUND` on all 8 claims; doublet law 8/8 preserved (`|z| <= 0.37`); GPU/CPU parity `max|dp| = 0.00001` (320 trials); 15/15 top-1 CPU re-decode `max|err| = 0.000003`.

## Summary Table (K3 + K4)
| Construction | K2 pow (`EN_MOD`/`EN_LET`) | K4 `bar_T_cons` | K4 `bar_T_all5` | F1 max | F2 max | F3 max | Verdict |
|---|---:|---:|---:|---:|---:|---:|---|
| `V-PREFIX` | 1.00 / 1.00 | 7.670 | 8.120 | 6.127 | 5.297 | 6.324 | negative (0 hits) |
| `V-NULL` | 1.00 / 1.00 | 7.509 | 7.940 | 6.575 | 5.782 | 6.286 | negative (0 hits) |
| `V-BACK` | 1.00 / 1.00 | 7.930 | 8.320 | 6.787 | 6.021 | 6.730 | negative (0 hits) |
| `V-INTERVAL` | 1.00 / 1.00 | 13.050 | 13.522 | 11.968 | 11.480 | 11.634 | negative (0 hits) |
| `V-PRODUCT` | 1.00 / 1.00 | 12.426 | 12.893 | 10.772 | 10.754 | 10.952 | negative (0 hits) |
| `V-DELETE` | 0.00 / 0.00 (`bw=64`) | ~25.6 (K2) | — | — | — | — | `parked-with-cause` (0/4 at `bw=400`) |
| `V-SILENT` | 0.00 / 0.00 (`bw=64`) | ~24.4 (K2) | — | — | — | — | `parked-with-cause` (0/4 at `bw=400`) |
| `KEYSKIP` | 1.00 / 1.00 (`bw=400`) | — | — | — | — | — | excluded (R51-D1) |
| `V-TWOLAYER` | — | — | — | — | — | — | excluded (C13) |

## What Changes in the Ledger
Removes the 'one transition model' caveat for `F1/F2/F3` across five distinct skip/feedback/transport constructions (`V-PREFIX`, `V-NULL`, `V-BACK`, `V-INTERVAL`, `V-PRODUCT`) at `power = 1.00`, and adds quantitative `L=240` measured-ceiling entries for `V-DELETE` and `V-SILENT`.

## Not Covered
Word-indexed rows (pending Round 57 / C33 `#87`), arbitrary mid-page offsets beyond R51-D1, `L < 240`, non-panel-R51-14 languages/registers, and `V-TWOLAYER`.
