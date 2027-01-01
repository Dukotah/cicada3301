# R53-G1 MEGA GPU — RESULTS (filed 2027-01-01)

Continuation of `round50/L1-spacegen/` and `round51/S1-sidechannel-resume/` for **Round 53 (C29) Lane G1** ([Dukotah/cicada3301#83](https://github.com/Dukotah/cicada3301/issues/83)).

## Verdict: **NEGATIVE** (0 stage-1 passes, 0 crossers)

Across **88,881,082,880 seeds** (**880,859,530,240** interval tests and **96,011,930,112** bin/modbin/rejbin tests across **80 groups / 1,487 chunks**, **62.43 min** wall time on RTX 4060):
- **Stage-1 passes:** `0`
- **Crossers:** `0`
- **Max interval survival (out of 64 words):** `31` (well below the stage-1 screen `64`)
- **Max rejection-bin survival (bucket×4 out of 256 words):** `124` (well below `256`)
- **Histogram conservation check:** `80/80` groups exact (`sum(hist) == interval_tests` for stream groups, `sum(hist) == seeds` for rejection groups)

## Pre-registration & Provenance

- **Claim + PREREG hash posted on `#83`:** [`#issuecomment-8284158218`](https://github.com/Dukotah/cicada3301/issues/83#issuecomment-8284158218) at `2027-01-01T15:18:32Z` (before run start `2027-01-01T15:25:35Z`).
- **`PREREG.md` SHA-256:** `4559b24e1c0b3f80ac24979e47013650eced288d1b6b5c8ae352137804e75c9f` (matches `prereg.sha256` and `results.json:meta.prereg_sha256`).
- **Canonical `JOIN` (`lp2_lengths.txt`, 2,896 words):** `0d8d1f2037ef3555b8fc787fce78196fb53aec78c7d17a02fbae16f917694a68` (`match=True`).
- **Canonical `SPLIT` (`lens_split.txt`, 2,928 words):** `947c1f1c60b25b48bc0a2359cc51afa166a84fe8633723b3030de27a76d48caa` (`match=True`).
- **Prior pilot disclosure:** v1 `quick` benchmark ran earlier on `JOIN` (`M2_SMALL` 9 gens, `M1_SMALL` 4 gens, `php5 [0, 2^27)`, `570,425,344` seeds, `0` passes), disclosed in `PREREG.md` and `#83` claim.
- **Hardware & Runtime:** `NVIDIA GeForce RTX 4060` (`sm_89`, 24 SMs, 8188 MB VRAM), `nvrtc-13.0` (CUDA 13.0, V13.0.88), Windows 11 (`Windows-10-10.0.26300-SP0`), Python `3.11.9`, NumPy `1.26.4`.

## Positive Controls & Reference Validation (all passed before sweep)

1. **CPU parity vs official `sg.c` (VPS, `g++ -O3 -Wall -Wextra -Werror`):** `36/36` `SUMMARY + PASS` checks across all 9 original generators × `mode 0 (OB=1)`, `mode 0 (OB=0)`, `mode 1`, `mode 2` (`[0, 1000)`).
2. **GPU `selftest` on RTX 4060 (`nvrtc-13.0`):**
   - `108/108` stream dumps (`12` gens × `9` edge seeds including `0`, `1`, `3301`, `1325376000`, `4294967295`) × `200` draws = `0` mismatches.
   - `126/126` rejection-sampling dumps (`py3rb` vs live CPython `3.11.9 random.randrange`, `npri` vs live NumPy `1.26.4 RandomState.randint`) across `7` edge seeds × `9` `n` sizes (`8, 9, 14, 15, 29, 31, 40, 200, 256`) × `60` draws = `0` mismatches.
   - `21/21` planted positive controls recovered (`14` interval across `mode 0/1/2` incl. `py3u32`, `1` `py3u32 modbin n=29`, `6` `rejbin` for `py3rb`/`npri` at `n=14, 29, 40`).
   - Also cross-verified on VPS against CPython `3.14.4` and NumPy `2.5.5` (`0` mismatches).

## Summary by Block

| Block | Groups | Seeds | Interval tests | Bin tests | Max surv | Elapsed |
|---|---:|---:|---:|---:|---:|---:|
| `CORE32_M0` | 10 | `42,949,672,960` | `687,194,767,360` | `0` | `31` | `2801.0 s` |
| `M2_SMALL` | 10 | `335,544,320` | `1,342,177,280` | `0` | `28` | `10.9 s` |
| `M2_TIME` | 10 | `658,368,000` | `2,633,472,000` | `0` | `30` | `21.3 s` |
| `M1_SMALL` | 5 | `167,772,160` | `671,088,640` | `0` | `28` | `4.5 s` |
| `M1_TIME` | 5 | `329,184,000` | `1,316,736,000` | `0` | `29` | `8.9 s` |
| `M0_OB1_SMALL` | 1 | `33,554,432` | `0` | `2,818,572,288` | `0` | `3.4 s` |
| `M0_OB1_TIME` | 1 | `65,836,800` | `0` | `5,530,291,200` | `0` | `6.6 s` |
| `REJ_SMALL` | 4 | `134,217,728` | `0` | `5,637,144,576` | `124` | `11.2 s` |
| `REJ_TIME` | 4 | `263,347,200` | `0` | `11,060,582,400` | `120` | `22.1 s` |
| `SPLIT_SMALL` | 10 | `335,544,320` | `5,368,709,120` | `23,957,864,448` | `30` | `44.5 s` |
| `SPLIT_TIME` | 10 | `658,368,000` | `10,533,888,000` | `47,007,475,200` | `30` | `87.2 s` |
| `FULL32_M1` | 5 | `21,474,836,480` | `85,899,345,920` | `0` | `30` | `361.2 s` |
| `FULL32_M2` | 5 | `21,474,836,480` | `85,899,345,920` | `0` | `30` | `362.9 s` |
| **TOTAL** | **80** | **`88,881,082,880`** | **`880,859,530,240`** | **`96,011,930,112`** | **`31` (int) / `124` (rej)** | **`3745.7 s` (`62.43 min`)** |

## Full Group Table (80 groups)

| Group | Gen | Seg | Mode | Seeds | Interval tests | Bin tests | Max S | Pass | Sec | Ms/s |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| `CORE32_M0` | `py27` | `JOIN` | `m0` | `4,294,967,296` | `68,719,476,736` | `0` | `31` | `0` | `380.0` | `11.30` |
| `CORE32_M0` | `py3u32` | `JOIN` | `m0` | `4,294,967,296` | `68,719,476,736` | `0` | `30` | `0` | `370.0` | `11.61` |
| `CORE32_M0` | `mtg53` | `JOIN` | `m0` | `4,294,967,296` | `68,719,476,736` | `0` | `30` | `0` | `274.6` | `15.64` |
| `CORE32_M0` | `mt32` | `JOIN` | `m0` | `4,294,967,296` | `68,719,476,736` | `0` | `31` | `0` | `267.4` | `16.06` |
| `CORE32_M0` | `php5` | `JOIN` | `m0` | `4,294,967,296` | `68,719,476,736` | `0` | `30` | `0` | `267.6` | `16.05` |
| `CORE32_M0` | `d48` | `JOIN` | `m0` | `4,294,967,296` | `68,719,476,736` | `0` | `30` | `0` | `248.6` | `17.28` |
| `CORE32_M0` | `glibc` | `JOIN` | `m0` | `4,294,967,296` | `68,719,476,736` | `0` | `31` | `0` | `260.8` | `16.47` |
| `CORE32_M0` | `bash42` | `JOIN` | `m0` | `4,294,967,296` | `68,719,476,736` | `0` | `27` | `0` | `246.5` | `17.42` |
| `CORE32_M0` | `bash50` | `JOIN` | `m0` | `4,294,967,296` | `68,719,476,736` | `0` | `27` | `0` | `247.3` | `17.37` |
| `CORE32_M0` | `msvc` | `JOIN` | `m0` | `4,294,967,296` | `68,719,476,736` | `0` | `27` | `0` | `238.3` | `18.02` |
| `M2_SMALL` | `py27` | `JOIN` | `m2` | `33,554,432` | `134,217,728` | `0` | `26` | `0` | `2.5` | `13.25` |
| `M2_TIME` | `py27` | `JOIN` | `m2` | `65,836,800` | `263,347,200` | `0` | `27` | `0` | `5.0` | `13.26` |
| `M2_SMALL` | `py3u32` | `JOIN` | `m2` | `33,554,432` | `134,217,728` | `0` | `27` | `0` | `2.2` | `15.23` |
| `M2_TIME` | `py3u32` | `JOIN` | `m2` | `65,836,800` | `263,347,200` | `0` | `29` | `0` | `4.3` | `15.22` |
| `M2_SMALL` | `mtg53` | `JOIN` | `m2` | `33,554,432` | `134,217,728` | `0` | `26` | `0` | `1.3` | `26.05` |
| `M2_TIME` | `mtg53` | `JOIN` | `m2` | `65,836,800` | `263,347,200` | `0` | `27` | `0` | `2.5` | `26.04` |
| `M2_SMALL` | `mt32` | `JOIN` | `m2` | `33,554,432` | `134,217,728` | `0` | `28` | `0` | `1.0` | `33.52` |
| `M2_TIME` | `mt32` | `JOIN` | `m2` | `65,836,800` | `263,347,200` | `0` | `26` | `0` | `2.0` | `33.51` |
| `M2_SMALL` | `php5` | `JOIN` | `m2` | `33,554,432` | `134,217,728` | `0` | `27` | `0` | `1.0` | `33.50` |
| `M2_TIME` | `php5` | `JOIN` | `m2` | `65,836,800` | `263,347,200` | `0` | `26` | `0` | `2.0` | `33.51` |
| `M2_SMALL` | `d48` | `JOIN` | `m2` | `33,554,432` | `134,217,728` | `0` | `26` | `0` | `0.5` | `62.75` |
| `M2_TIME` | `d48` | `JOIN` | `m2` | `65,836,800` | `263,347,200` | `0` | `30` | `0` | `1.0` | `62.77` |
| `M2_SMALL` | `glibc` | `JOIN` | `m2` | `33,554,432` | `134,217,728` | `0` | `26` | `0` | `0.7` | `49.21` |
| `M2_TIME` | `glibc` | `JOIN` | `m2` | `65,836,800` | `263,347,200` | `0` | `27` | `0` | `1.3` | `49.22` |
| `M2_SMALL` | `bash42` | `JOIN` | `m2` | `33,554,432` | `134,217,728` | `0` | `27` | `0` | `0.5` | `62.53` |
| `M2_TIME` | `bash42` | `JOIN` | `m2` | `65,836,800` | `263,347,200` | `0` | `26` | `0` | `1.1` | `62.62` |
| `M2_SMALL` | `bash50` | `JOIN` | `m2` | `33,554,432` | `134,217,728` | `0` | `27` | `0` | `0.5` | `62.29` |
| `M2_TIME` | `bash50` | `JOIN` | `m2` | `65,836,800` | `263,347,200` | `0` | `26` | `0` | `1.1` | `62.30` |
| `M2_SMALL` | `msvc` | `JOIN` | `m2` | `33,554,432` | `134,217,728` | `0` | `27` | `0` | `0.5` | `63.14` |
| `M2_TIME` | `msvc` | `JOIN` | `m2` | `65,836,800` | `263,347,200` | `0` | `26` | `0` | `1.0` | `63.06` |
| `M1_SMALL` | `py3u32` | `JOIN` | `m1` | `33,554,432` | `134,217,728` | `0` | `26` | `0` | `2.0` | `16.91` |
| `M1_TIME` | `py3u32` | `JOIN` | `m1` | `65,836,800` | `263,347,200` | `0` | `29` | `0` | `3.9` | `16.90` |
| `M1_SMALL` | `mt32` | `JOIN` | `m1` | `33,554,432` | `134,217,728` | `0` | `28` | `0` | `1.0` | `35.19` |
| `M1_TIME` | `mt32` | `JOIN` | `m1` | `65,836,800` | `263,347,200` | `0` | `27` | `0` | `1.9` | `35.17` |
| `M1_SMALL` | `bash42` | `JOIN` | `m1` | `33,554,432` | `134,217,728` | `0` | `26` | `0` | `0.5` | `63.28` |
| `M1_TIME` | `bash42` | `JOIN` | `m1` | `65,836,800` | `263,347,200` | `0` | `26` | `0` | `1.0` | `63.20` |
| `M1_SMALL` | `bash50` | `JOIN` | `m1` | `33,554,432` | `134,217,728` | `0` | `26` | `0` | `0.5` | `62.79` |
| `M1_TIME` | `bash50` | `JOIN` | `m1` | `65,836,800` | `263,347,200` | `0` | `27` | `0` | `1.0` | `62.72` |
| `M1_SMALL` | `msvc` | `JOIN` | `m1` | `33,554,432` | `134,217,728` | `0` | `26` | `0` | `0.5` | `63.35` |
| `M1_TIME` | `msvc` | `JOIN` | `m1` | `65,836,800` | `263,347,200` | `0` | `27` | `0` | `1.0` | `63.38` |
| `M0_OB1_SMALL` | `py3u32` | `JOIN` | `m0` | `33,554,432` | `0` | `2,818,572,288` | `0` | `0` | `3.4` | `9.92` |
| `M0_OB1_TIME` | `py3u32` | `JOIN` | `m0` | `65,836,800` | `0` | `5,530,291,200` | `0` | `0` | `6.6` | `9.93` |
| `REJ_SMALL` | `py3rb` | `JOIN` | `m0` | `33,554,432` | `0` | `1,409,286,144` | `124` | `0` | `3.5` | `9.66` |
| `REJ_TIME` | `py3rb` | `JOIN` | `m0` | `65,836,800` | `0` | `2,765,145,600` | `120` | `0` | `6.8` | `9.65` |
| `REJ_SMALL` | `npri` | `JOIN` | `m0` | `33,554,432` | `0` | `1,409,286,144` | `116` | `0` | `2.1` | `15.63` |
| `REJ_TIME` | `npri` | `JOIN` | `m0` | `65,836,800` | `0` | `2,765,145,600` | `120` | `0` | `4.2` | `15.63` |
| `REJ_SMALL` | `py3rb` | `SPLIT` | `m0` | `33,554,432` | `0` | `1,409,286,144` | `120` | `0` | `3.5` | `9.67` |
| `REJ_TIME` | `py3rb` | `SPLIT` | `m0` | `65,836,800` | `0` | `2,765,145,600` | `116` | `0` | `6.8` | `9.66` |
| `REJ_SMALL` | `npri` | `SPLIT` | `m0` | `33,554,432` | `0` | `1,409,286,144` | `116` | `0` | `2.1` | `15.63` |
| `REJ_TIME` | `npri` | `SPLIT` | `m0` | `65,836,800` | `0` | `2,765,145,600` | `120` | `0` | `4.2` | `15.63` |
| `SPLIT_SMALL` | `py27` | `SPLIT` | `m0` | `33,554,432` | `536,870,912` | `1,409,286,144` | `29` | `0` | `3.9` | `8.56` |
| `SPLIT_TIME` | `py27` | `SPLIT` | `m0` | `65,836,800` | `1,053,388,800` | `2,765,145,600` | `29` | `0` | `7.7` | `8.58` |
| `SPLIT_SMALL` | `py3u32` | `SPLIT` | `m0` | `33,554,432` | `536,870,912` | `2,818,572,288` | `26` | `0` | `5.1` | `6.56` |
| `SPLIT_TIME` | `py3u32` | `SPLIT` | `m0` | `65,836,800` | `1,053,388,800` | `5,530,291,200` | `29` | `0` | `10.0` | `6.56` |
| `SPLIT_SMALL` | `mtg53` | `SPLIT` | `m0` | `33,554,432` | `536,870,912` | `1,409,286,144` | `27` | `0` | `3.7` | `9.14` |
| `SPLIT_TIME` | `mtg53` | `SPLIT` | `m0` | `65,836,800` | `1,053,388,800` | `2,765,145,600` | `28` | `0` | `7.2` | `9.15` |
| `SPLIT_SMALL` | `mt32` | `SPLIT` | `m0` | `33,554,432` | `536,870,912` | `2,818,572,288` | `27` | `0` | `4.9` | `6.88` |
| `SPLIT_TIME` | `mt32` | `SPLIT` | `m0` | `65,836,800` | `1,053,388,800` | `5,530,291,200` | `30` | `0` | `9.6` | `6.87` |
| `SPLIT_SMALL` | `php5` | `SPLIT` | `m0` | `33,554,432` | `536,870,912` | `2,818,572,288` | `29` | `0` | `4.9` | `6.87` |
| `SPLIT_TIME` | `php5` | `SPLIT` | `m0` | `65,836,800` | `1,053,388,800` | `5,530,291,200` | `27` | `0` | `9.6` | `6.87` |
| `SPLIT_SMALL` | `d48` | `SPLIT` | `m0` | `33,554,432` | `536,870,912` | `1,409,286,144` | `26` | `0` | `3.3` | `10.04` |
| `SPLIT_TIME` | `d48` | `SPLIT` | `m0` | `65,836,800` | `1,053,388,800` | `2,765,145,600` | `28` | `0` | `6.6` | `10.04` |
| `SPLIT_SMALL` | `glibc` | `SPLIT` | `m0` | `33,554,432` | `536,870,912` | `2,818,572,288` | `30` | `0` | `4.8` | `6.92` |
| `SPLIT_TIME` | `glibc` | `SPLIT` | `m0` | `65,836,800` | `1,053,388,800` | `5,530,291,200` | `28` | `0` | `9.5` | `6.92` |
| `SPLIT_SMALL` | `bash42` | `SPLIT` | `m0` | `33,554,432` | `536,870,912` | `2,818,572,288` | `27` | `0` | `4.7` | `7.20` |
| `SPLIT_TIME` | `bash42` | `SPLIT` | `m0` | `65,836,800` | `1,053,388,800` | `5,530,291,200` | `27` | `0` | `9.1` | `7.20` |
| `SPLIT_SMALL` | `bash50` | `SPLIT` | `m0` | `33,554,432` | `536,870,912` | `2,818,572,288` | `26` | `0` | `4.7` | `7.18` |
| `SPLIT_TIME` | `bash50` | `SPLIT` | `m0` | `65,836,800` | `1,053,388,800` | `5,530,291,200` | `27` | `0` | `9.2` | `7.18` |
| `SPLIT_SMALL` | `msvc` | `SPLIT` | `m0` | `33,554,432` | `536,870,912` | `2,818,572,288` | `26` | `0` | `4.5` | `7.51` |
| `SPLIT_TIME` | `msvc` | `SPLIT` | `m0` | `65,836,800` | `1,053,388,800` | `5,530,291,200` | `27` | `0` | `8.8` | `7.51` |
| `FULL32_M1` | `d48` | `JOIN` | `m1` | `4,294,967,296` | `17,179,869,184` | `0` | `29` | `0` | `67.9` | `63.22` |
| `FULL32_M2` | `d48` | `JOIN` | `m2` | `4,294,967,296` | `17,179,869,184` | `0` | `30` | `0` | `68.4` | `62.79` |
| `FULL32_M1` | `glibc` | `JOIN` | `m1` | `4,294,967,296` | `17,179,869,184` | `0` | `30` | `0` | `85.9` | `50.01` |
| `FULL32_M2` | `glibc` | `JOIN` | `m2` | `4,294,967,296` | `17,179,869,184` | `0` | `29` | `0` | `87.4` | `49.13` |
| `FULL32_M1` | `bash42` | `JOIN` | `m1` | `4,294,967,296` | `17,179,869,184` | `0` | `28` | `0` | `68.0` | `63.12` |
| `FULL32_M2` | `bash42` | `JOIN` | `m2` | `4,294,967,296` | `17,179,869,184` | `0` | `30` | `0` | `69.0` | `62.23` |
| `FULL32_M1` | `bash50` | `JOIN` | `m1` | `4,294,967,296` | `17,179,869,184` | `0` | `28` | `0` | `68.4` | `62.84` |
| `FULL32_M2` | `bash50` | `JOIN` | `m2` | `4,294,967,296` | `17,179,869,184` | `0` | `30` | `0` | `68.8` | `62.39` |
| `FULL32_M1` | `msvc` | `JOIN` | `m1` | `4,294,967,296` | `17,179,869,184` | `0` | `29` | `0` | `71.0` | `60.49` |
| `FULL32_M2` | `msvc` | `JOIN` | `m2` | `4,294,967,296` | `17,179,869,184` | `0` | `27` | `0` | `69.2` | `62.04` |

Note: `Max S` is max survival out of 64 words for stream interval tests (`m0/m1/m2`), or `bucket * 4` out of 256 words for `py3rb`/`npri` rejection-sampling bin tests.

## PHP 5 `RAND_RANGE` Coverage Note

PHP 5's `RAND_RANGE(n, min, max, tmax)` maps 31-bit `n = mt_next() >> 1` via `min + (long)((double)(max - min + 1.0) * (n / (tmax + 1.0)))`:
- Direct `L = mt_rand(min, max)` (any `min, max`): non-decreasing in `n` → covered by `php5` `interval_test` over full `2^32` (`JOIN`, `mode 0, OI=16`) and `SMALL ∪ TIME` (`SPLIT` and `JOIN mode 2`).
- `L = table[mt_rand(0, k - 1)]` (arbitrary unsorted table): covered by `php5` `bin_test` at `n = k` for `k ∈ NSET` (incl. `8..40`, covering `29`) on `SMALL ∪ TIME` (`SPLIT`).
- **Caveat:** floating-point edge rounding was not validated against a live PHP 5.x binary (none available); legacy MT19937 twist matches `sg.c` bit-for-bit.

## Not Covered (explicitly left open)

- **PHP 5 live binary validation** (no `php` 5.x runtime available).
- **.NET `System.Random`**, **BBS**, **ISAAC**, **LFSR/Geffe/Gollmann**, **KISS/MWC/WELL** (no reference runtime per `PARKED.md` P-4).
- **Reverse rune order** (canonical forward word-length order only for `JOIN` and `SPLIT`).
- **Offsets beyond `OI=16` (`mode 0`) / `OI=4` (`mode 1, 2`) / `OB=1` (`bin/modbin/rejbin`)**.
- **`py3rb` / `npri` beyond `SMALL ∪ TIME`**, and **`mode 1` / `mode 2` for `py3rb` / `npri`**.
- **`py27 / py3u32 / mtg53 / mt32 / php5` full `2^32` for `mode 1` and `mode 2`** (covered on `SMALL ∪ TIME` here; `FULL32` `mode 1/2` completed for the 5 fast non-MT gens: `d48, glibc, bash42, bash50, msvc`).
- **`JOIN` `bin/modbin` (`OB=1`) for the 9 original gens** (covered previously by R50/R51 on `SMALL ∪ TIME`, and covered here for `py3u32` on `JOIN` and for all 10 stream gens on `SPLIT`).
- **Float / millisecond / PID / `/dev/urandom` / multi-word seeds**, and **Fisher–Yates unshuffle (`sh2.c`)**.
- **Round 53 Lane G2** (`VOL-S2-COMPLETE` 44.14 pp panel-R51-14 re-score) and **R1** independent red-team audit of G1.

## Reproduction

```bash
# GPU (Windows, CUDA 11/12/13, no cl.exe / MSVC required):
python run_g1_gpu.py --preset mega_plus
# Or CPU reference verification (Linux/macOS/WSL):
python3 run_g1_gpu.py --cpu --preset selftest
# Compare sg_cuda.cu against official round50/L1-spacegen/sg.c:
g++ -O3 -Wall -Wextra -Werror -x c++ -o sg_cpu_v2 sg_cuda.cu
gcc -O3 -fopenmp -o sg_ref ../../round50/L1-spacegen/sg.c
```

_Note: `PREREG.md` references `lp2_lengths.txt` and `lens_split.txt` by SHA-256; canonical files live in the repository (copies not duplicated here to keep the PR minimal)._
