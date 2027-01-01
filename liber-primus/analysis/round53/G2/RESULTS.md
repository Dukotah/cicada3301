# Round 53 (C29) Lane G2 — `VOL-S2-COMPLETE` on `panel-R51-14`: RESULTS

Date: `2027-01-01`. Status: **measured (negative: 0 crossers of `bar14 = 10.6777`, 0 crossers of `bar12 = 10.4645`; 1 known legacy-bar anchor `35563892` collapsed on independent `L=240` oracle tail)**.
Claim comment: https://github.com/Dukotah/cicada3301/issues/83#issuecomment-8286188681
PREREG SHA-256: `3552c8baf3c29a757bd55b3f7a3db57cfe23d5b94fff3188c0ba7668a988fc02` (frozen before full sweep; verified byte-exact).

## Summary

| Field | Value |
|---|---|
| Lane / relation | `Py2.7 MT19937 random29`, `keyskip1 'exact'` (`pair=0, max_skip=3, offset=0, sign=-1, beam_w=64, L=120`) |
| Panel | `panel-R51-14` (`panel-R36` 12 registers + `EN_LETTER`, `LA_LETTER`; simultaneous `panel-R36` 12-reg scoring) |
| Seed coverage | **`1,950,696,430`** (`45.4181905%` of `2^32`, exact union of 6 `state_after` intervals from Round 36) |
| Hardware / kernel | `NVIDIA GeForce RTX 4060` (`sm_89`, 24 SMs, NVRTC 13.0, zero-MSVC), **`fast64`** (bit-exact FP64, partial MT twist `320` words, `KS_FAST=160` + full `480` fallback) |
| Wall / kernel time | `4039.8 s` wall / `4035.96 s` kernel (**`483,329 seeds/s`** — `~18.5x` Round 36's 2-vCPU laptop) |
| Histogram conservation | `sum(hist14) = 1,950,696,430`, `sum(hist12) = 1,950,696,430`, `cand_overflow_total = 0` |
| Saved candidates (`>= 6.5`) | **`259`** (`hist12 >= 6.5`: `257`; difference = 2 `EN_LETTER` noise seeds: `1713838125`, `1661230714`) |
| Crossers (`bar14 = 10.6777`) | **`0`** |
| Crossers (`bar12 = 10.4645`) | **`0`** |
| Crossers (legacy `S2 = 7.6342`) | **`1`** (known R19/R36 anchor **`35563892`**, `pmax14 = 7.670723299260`, `skips=0`, collapsed at `L=240`) |
| Max `pmax14` observed | **`7.670723299260`** (`seed=35563892`, `LP1_REAL`, `skips=0`, `ptr_end=119`) |

## Gate, Self-Tests & Exact-Skip Control

All 5 verification gates passed bit-exact on the RTX 4060 before the sweep and are documented here:
1. **`V1` (`S1 pair=1`, `64` vectors vs `engine.dat`):** PASS (`worst |dpmax| = 8.882e-16`, `worst |dbeam| = 0.000e+00`).
2. **`V2` (`S1 pair=1`, plant `777`):** PASS (`pmax12 = 17.931158509762`).
3. **Published anchors:**
   - `S2 325254043`: `7.125634315257357` (`|d|=1.776e-15`, re-found live inside `w0`!)
   - `S1 2149309687`: `6.825835461843650` (`|d|=8.882e-16`)
   - `S2 1288211095`: `7.839010536552472` (`|d|=0.000e+00`, outside `state_after` intervals)
   - `S2 35563892`: `7.670723299260088` (`|d|=0.000e+00`, re-found live inside `w0`!)
4. **Held-out `S2 exact` plants:** `EN_LETTER_heldout` (`1234567891`, `pmax14 = 20.402009147899`, `|d|=0.000e+00`), `LA_LETTER_heldout` (`3000000017`, `pmax14 = 18.983673654452`, `|d|=0.000e+00`).
5. **Natural exact-skip `S2` planted control** (addressing Round 36's Caveat): `seed=2027001337` (`EN_LETTER`, 5 natural skip events / 7 skips, `ptr_end=126`, `117/120` true runes recovered): `pmax14 = 19.811732188788`, `arg14 = EN_LETTER`. *Audit note:* raw `results.json` from the full sweep recorded `"exact_skip_plant": null` because the `full` run carried forward the selftest dict without that field; the same `exact_skip_plant` was independently re-verified in pure Python (`oracle_l240.json`, `|d|=0.00e+00`, `skips=7`, `ptr_end=126`, `plain_matches_expected=true`).

## Histogram Tail Counts

| Threshold | `hist14` (`>= thr`) | `hist12` (`>= thr`) |
|---|---:|---:|
| `5.0` | 229,204 | 220,702 |
| `5.5` | 28,409 | 27,502 |
| `6.0` | 2,965 | 2,875 |
| `6.5` | 259 | 257 |
| `7.0` | 18 | 18 |
| `7.3` | 7 | 7 |
| `7.5` | 1 | 1 |
| `7.6342` (legacy `S2`) | 1 | 1 |
| `10.4645` (`bar12`) | 0 | 0 |
| `10.6777` (`bar14`) | 0 | 0 |

## Independent Pure-Python `L=120` & `L=240` Oracle Check

All 6 inspected seeds (`35563892`, top 3 overall, R36 anchor `325254043`, and both `EN_LETTER` noise seeds `>= 6.5`) match GPU `float64` at `L=120` to **`|d| = 0.00e+00`** (`oracle_l240.json`). On the independent held-out second half `[120:240]` of LP2 page 0, every candidate collapses into bulk noise:

| Seed | Role | `L=120` `pmax14` (`arg14`, skips) | `|d|` vs GPU | `L=240` `z` (`L=120` units) | Independent tail `[120:240]` `z14` |
|---|---|---|---|---|---|
| `35563892` | R19/R36 anchor & only legacy >=7.6342 | `7.670723` (`LP1_REAL`, sk=0) | `0.00e+00` | `+4.000` (`LP1_REAL`) | `+1.535` (`LP1_REAL`) |
| `2286867315` | #2 overall (CY) | `7.461927` (`CY`, sk=7) | `0.00e+00` | `+4.744` (`OE`) | `+2.950` (`OE`) |
| `778991110` | #3 overall (LP1_REAL) | `7.425777` (`LP1_REAL`, sk=6) | `0.00e+00` | `+3.289` (`LP1_REAL`) | `+1.420` (`OE`) |
| `325254043` | R36 state_after anchor | `7.125634` (`LP1_REAL`, sk=5) | `0.00e+00` | `+3.553` (`LP1_REAL`) | `+1.019` (`EN_NOVOWEL`) |
| `1713838125` | #1 new-reg EN_LETTER | `6.724247` (`EN_LETTER`, sk=3) | `0.00e+00` | `+3.714` (`EN_MODERN`) | `+3.121` (`EN_MODERN`) |
| `1661230714` | #2 new-reg EN_LETTER | `6.709399` (`EN_LETTER`, sk=3) | `0.00e+00` | `+2.961` (`EN_LETTER`) | `+1.061` (`OE`) |

## Interval Breakdown (`r36_state_after_intervals`)

| Worker | Interval `[start, end)` | Seeds | Best `pmax14` (packed f32 key) |
|---:|---|---:|---|
| w0 | `[0, 328,686,333)` | 328,686,333 | `7.670723` @ `35563892` |
| w1 | `[715,827,882, 1,040,747,175)` | 324,919,293 | `7.425777` @ `778991110` |
| w2 | `[1,431,655,764, 1,755,896,913)` | 324,241,149 | `7.127643` @ `1547983601` |
| w3 | `[2,147,483,646, 2,472,374,267)` | 324,890,621 | `7.461927` @ `2286867315` |
| w4 | `[2,863,311,528, 3,186,858,917)` | 323,547,389 | `7.410307` @ `3168427051` |
| w5 | `[3,579,139,410, 3,903,551,055)` | 324,411,645 | `7.180336` @ `3864096881` |

## Not Covered (explicitly left open)

- **Remaining `54.5818%` of `2^32`** (`2,344,270,866` seeds outside the 6 `r36_state_after_intervals` windows).
- **Non-zero `offset` (`offset != 0`), `sign = +1`, `max_skip > 3`, and `beam_w > 64`.**
- **Registers outside `panel-R51-14`** (only the 12 `panel-R36` registers plus `EN_LETTER` and `LA_LETTER` were scored).
- **Full per-seed candidate archival below `pmax = 6.5`** (full `hist14[2600]` / `hist12[2600]` counts are archived in `results.json`; Round 36 separately archived `[5.0, 6.5)` on `panel-R36`).
- **PRNGs other than `Py2.7 MT19937 random29`**, and **non-`exact` relations (`pair`, `skip`, `autokey`, etc.)**.
