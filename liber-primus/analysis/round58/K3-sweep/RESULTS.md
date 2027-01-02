# K3-sweep — RESULTS

- **Total trials executed:** **`52,447,980`** (`5` constructions × `10,489,596` R51-D1 trials each, scored across all 14 `panel-R51-14` registers on RTX 4060).
- **Crossers above `bar_T_cons` (or `bar_T_all5`):** **`0`**.
- **Independent CPU re-decode of all 15 shard top-1 winners:** `max|gpu - cpu| = 0.000003` (`R1-red-team/k3_top1_cpu_redecode.json`).

| Construction | Family | Trials | Best `pmax14` | `bar_T_cons` | `bar_T_all5` | Best Reg | `ioc_n` | `min_d32` | `compress` | Verdict |
|---|---|---:|---:|---:|---:|---|---:|---:|---:|---|
| `V-PREFIX` | `F1` | 8,360,056 | 6.127 | 7.670 | 8.120 | `DE` | 1.012 | 16 | 0.742 | clean |
| `V-PREFIX` | `F2` | 325,252 | 5.297 | 7.670 | 8.120 | `CY` | 0.997 | 15 | 0.736 | clean |
| `V-PREFIX` | `F3` | 1,804,288 | 6.324 | 7.670 | 8.120 | `HEBREW` | 1.066 | 16 | 0.740 | clean |
| `V-NULL` | `F1` | 8,360,056 | 6.575 | 7.509 | 7.940 | `GREEK` | 1.034 | 15 | 0.717 | clean |
| `V-NULL` | `F2` | 325,252 | 5.782 | 7.509 | 7.940 | `LP1_REAL` | 1.010 | 14 | 0.725 | clean |
| `V-NULL` | `F3` | 1,804,288 | 6.286 | 7.509 | 7.940 | `EN_LETTER` | 1.025 | 16 | 0.725 | clean |
| `V-BACK` | `F1` | 8,360,056 | 6.787 | 7.930 | 8.320 | `EN_KJV` | 1.097 | 15 | 0.717 | clean |
| `V-BACK` | `F2` | 325,252 | 6.021 | 7.930 | 8.320 | `OE` | 1.092 | 15 | 0.708 | clean |
| `V-BACK` | `F3` | 1,804,288 | 6.730 | 7.930 | 8.320 | `GREEK` | 1.000 | 16 | 0.721 | clean |
| `V-INTERVAL` | `F1` | 8,360,056 | 11.968 | 13.050 | 13.522 | `EN_MODERN` | 1.199 | 16 | 0.708 | clean |
| `V-INTERVAL` | `F2` | 325,252 | 11.480 | 13.050 | 13.522 | `EN_MODERN` | 1.123 | 15 | 0.704 | clean |
| `V-INTERVAL` | `F3` | 1,804,288 | 11.634 | 13.050 | 13.522 | `EN_MODERN` | 1.199 | 14 | 0.721 | clean |
| `V-PRODUCT` | `F1` | 8,360,056 | 10.772 | 12.426 | 12.893 | `EN_MODERN` | 1.235 | 14 | 0.721 | clean |
| `V-PRODUCT` | `F2` | 325,252 | 10.754 | 12.426 | 12.893 | `EN_MODERN` | 1.102 | 13 | 0.721 | clean |
| `V-PRODUCT` | `F3` | 1,804,288 | 10.952 | 12.426 | 12.893 | `EN_MODERN` | 1.286 | 15 | 0.704 | clean |

## Ceilings & Exclusions
- `V-DELETE`, `V-SILENT`: `parked-with-cause` (K2 `power_T1e7 = 0.00` at both `bw=64` and `bw=400` sensitivity check).
- `KEYSKIP`: not re-run (already swept in R51-D1).
- `V-TWOLAYER`: excluded (non-identifiable per C13).
