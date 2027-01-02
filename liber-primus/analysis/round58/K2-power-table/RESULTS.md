# K2-power-table — RESULTS

- Must-ship artefact: `power_table.json` (SHA-256 `49186d8b3f3c586ec098500a13636677c412763a907c92240cc49c1ef0811995`), `panel-R51-14` (`L=240`, 14 registers).
- **Qualifying for K3 (`power >= 0.60`):** `V-NULL`, `V-BACK`, `V-PRODUCT`, `V-PREFIX`, `V-INTERVAL`
- **Excluded (already swept in R51-D1):** `KEYSKIP`
- **Dropped as honest power ceilings (`power_T1e7 = 0.00`):** `V-DELETE`, `V-SILENT`
- **Excluded (non-identifiable per C13):** `V-TWOLAYER`

| Construction | `bw` | null mean | `bar_T1e7` (K2 est.) | EN_MOD lcs | EN_MOD pow | EN_LET pow | mean14 | Decision |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `KEYSKIP` | 400 | 2.14 | 11.09 | 0.999 | 1.00 | 1.00 | 1.00 | `excluded_do_not_rerun_R51_D1` |
| `V-NULL` | 16 | 1.55 | 11.87 | 0.994 | 1.00 | 1.00 | 1.00 | `qualifies` |
| `V-BACK` | 16 | 2.51 | 9.80 | 0.999 | 1.00 | 1.00 | 1.00 | `qualifies` |
| `V-DELETE` | 64 | 11.75 | 25.57 | 0.798 | 0.00 | 0.00 | 0.06 | `dropped_ceiling_power_lt_0.60` |
| `V-SILENT` | 64 | 9.15 | 24.41 | 0.396 | 0.00 | 0.00 | 0.01 | `dropped_ceiling_power_lt_0.60` |
| `V-PRODUCT` | 16 | 5.93 | 13.64 | 0.991 | 1.00 | 1.00 | 0.99 | `qualifies` |
| `V-PREFIX` | 16 | 1.33 | 7.96 | 1.000 | 1.00 | 1.00 | 1.00 | `qualifies` |
| `V-INTERVAL` | 16 | 6.42 | 15.68 | 0.962 | 1.00 | 1.00 | 0.97 | `qualifies` |

## `bw=400` sensitivity check (`bw400_sensitivity.json`, n=4 EN_MODERN plants + 4 wrong keys)

- `V-SILENT` (`bw=400`): true mean `pmax14 = 17.18` ([17.41, 11.49, 20.73, 19.09]) vs wrong mean `8.65` ([7.38, 9.18, 9.68, 8.37]), `mean_lcs = 0.573`; **0/4** reach `bar_T1e7 ≈ 24.41`.
- `V-DELETE` (`bw=400`): true mean `pmax14 = 16.42` ([19.35, 15.02, 19.91, 11.4]) vs wrong mean `11.72` ([11.78, 10.9, 12.33, 11.88]), `mean_lcs = 0.63`; **0/4** reach `bar_T1e7 ≈ 25.57`.
- Dropping `V-SILENT` and `V-DELETE` at `L=240` reflects an intrinsic wrong-key score-inflation ceiling, not `bw=64` truncation.
