# K4-bars — RESULTS

- **Frozen before K3 execution:** `k4_bars.json` (SHA-256 `dcc844c160612f3e3143e355ca820a19352c246b4ba19dac620fdfebb3127004`).
- **Matched random-key nulls:** `2,097,152` trials per construction (`10,485,760` total) on real LP2 structural starts, `±1` signs, `{id, atbash}` maps, scored across all 14 `panel-R51-14` registers on RTX 4060 (`r58_cuda.cu` Zero-MSVC NVRTC).
- **Familywise threshold formula:** exponential tail fit at `q_target = 0.001` (`bar_T_cons` for `T = 10,489,596`, `bar_T_all5` for `5×T = 52,447,980`, `α = 0.05`).

| Construction | `n_null` | `null_max` | `t_q` | `β` | `bar_T_cons` | `bar_T_all5` | RTX 4060 rate |
|---|---:|---:|---:|---:|---:|---:|---:|
| `V-PREFIX` | 2,097,152 | 6.351 | 4.236 | 0.280 | **7.670** | **8.120** | 14,762,211/s |
| `V-NULL` | 2,097,152 | 5.795 | 4.200 | 0.268 | **7.509** | **7.940** | 3,733,866/s |
| `V-BACK` | 2,097,152 | 6.835 | 4.956 | 0.243 | **7.930** | **8.320** | 2,099,743/s |
| `V-INTERVAL` | 2,097,152 | 11.345 | 9.400 | 0.294 | **13.050** | **13.522** | 3,569,798/s |
| `V-PRODUCT` | 2,097,152 | 11.184 | 8.800 | 0.290 | **12.426** | **12.893** | 612,451/s |
