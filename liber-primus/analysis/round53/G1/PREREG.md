# R53-G1 MEGA GPU — PREREG (written 2027-01-01, before any v2 full/TIME/SPLIT/rejection run)

This lane continues `round50/L1-spacegen/` and `round51/S1-sidechannel-resume/` under Round 53 (C29) Lane G1 (`Dukotah/cicada3301#83`).
Its scope is the exact table-free draw→length side-channel hypothesis (`sg.c`, ported verbatim to CUDA `sg_cuda.cu` and extended with Python 3 and NumPy rejection sampling).
Unshuffle (`sh2.c`) and S2 panel-14 re-score (Lane G2) are **out of scope** for this package.

## Prior Pilot Disclosure (transparency against post-hoc bias)

Before writing this v2 PREREG, an exploratory v1 benchmark (`preset=quick`, `lp2_lengths.txt` / JOIN only) ran on the claimant's RTX 4060 (2027-01-01, 20 s total, 570,425,344 seeds, 0 stage-1 passes, 0 crossers):
- `M2_SMALL` (`[0, 2^25)`, `mode 2`, `OI=4`): 9 original generators (`py27, mtg53, mt32, php5, d48, glibc, bash42, bash50, msvc`).
- `M1_SMALL` (`[0, 2^25)`, `mode 1`, `OI=4`): 4 generators (`mt32, bash42, bash50, msvc`).
- `PHP5_BENCH` (`[0, 2^27)`, `mode 0`, `OI=16`): `php5`.

No `TIME`, no full `2^32`, no `SPLIT` (`lens_split.txt`), no `py3u32`, and no rejection-sampling (`py3rb`, `npri`) cells have been run on LP2 prior to committing this PREREG hash.

## Aiming Test (Round 53 doctrine, Q1–Q5)

1. **Q1 — What would a hit look like?**
   A single seed whose draws make LP2's word-length sequence a monotone step function (interval test) or a deterministic bin function (bin / modbin / rejbin test) of the PRNG output.
   - Stage-1 screen: interval `E ≤ 3` over `KI = 64` words; bin/modbin/rejbin `V ≤ 3` violations over `KB = 256` words across 42 table sizes `NSET`.
   - Crosser bar (unchanged from R50/R51): `E ≤ 12` (interval, 1,024 words) or `V ≤ 12` (bin/modbin/rejbin, 1,024 words). Any crosser is **flagged-for-oracle** and never adjudicated in the PR.
2. **Q2 — Why these generators?**
   R18-L1 toolchain census (Perl 5.14 / `drand48`, bash `$RANDOM`, Python 2.7, PHP 5), `PARKED.md` P-4 (`php5 mt_rand()` highest-prior open, fixed only in PHP 7.1, Dec 2016 → PHP ≥ 7.1 excluded by Jan 2014 LP2 date), and `r51_ledger.json` `not_covered` (Python 3 `randrange`/raw 32-bit, NumPy `RandomState.randint`, `mode 1`/`mode 2` gaps, `SPLIT` segmentation, full `2^32` seed spaces).
3. **Q3 — Seed spaces (fixed before v2 runs):**
   - `SMALL` = `[0, 2^25)` (33,554,432 seeds — covers `0`, `1`, `42`, `1033`, `3301`, all `YYYYMMDD` 2012–2014).
   - `TIME` = `[1325376000, 1391212800)` (65,836,800 seeds — 2012-01-01 to 2014-02-01 UTC).
   - `FULL32` = `[0, 2^32)` (4,294,967,296 seeds).
4. **Q4 — Canonical inputs & exact reductions:**
   - `JOIN`: `lp2_lengths.txt` (2,896 words, `1..14`, SHA-256 `0d8d1f2037ef3555b8fc787fce78196fb53aec78c7d17a02fbae16f917694a68`).
   - `SPLIT`: `lens_split.txt` (2,928 words, `1..14`, SHA-256 `947c1f1c60b25b48bc0a2359cc51afa166a84fe8633723b3030de27a76d48caa`).
   - 10 stream generators (`py27, py3u32, mtg53, mt32, php5, d48, glibc, bash42, bash50, msvc`): interval test (`mode 0, 1, 2`), plus `bin` `(u * n) >> bits` and (for integer gens) `modbin` `u % n` over 42 `NSET` sizes:
     `{8..40, 48, 50, 64, 80, 96, 100, 128, 200, 256}`.
   - `py3rb` (CPython 3.2+ `random.randrange(n)` / `choice()`): `_randbelow_with_getrandbits(n)` — `k = n.bit_length()` (NOT `(n-1).bit_length()`), `b = u32 >> (32 - k)`, reject `b >= n`; `init_by_array([seed])`.
   - `npri` (NumPy `RandomState(seed).randint(0, n)`): `off = n - 1`, `mask = (1 << off.bit_length()) - 1`, `b = u32 & mask`, reject `b > off`; `init_genrand(seed)`.
   - **PHP 5 `RAND_RANGE` note:** PHP 5's `RAND_RANGE(n, min, max, tmax)` maps 31-bit `n = mt_next() >> 1` via `min + (long)((double)(max - min + 1.0) * (n / (tmax + 1.0)))`. For direct `L = mt_rand(min, max)` (any `min, max`), the mapping is non-decreasing in `n` and is covered identically by `php5` `interval_test`. For `L = table[mt_rand(0, k - 1)]` with an arbitrary unsorted table of size `k`, it is covered by `php5` `bin_test` at `n = k` (for `k ∈ NSET`, incl. `8..40`, which includes `29`). Note: floating-point rounding at exact bin edges is NOT separately verified against a live PHP 5 binary (no `php` runtime on VPS).
5. **Q5 — Throughput gate & kill condition:**
   - First run `preset=quick` after posting this PREREG hash to verify RTX 4060 `nvcc` build, selftest (`12×9×200` stream parity, `2×7×9×60` rejection-sampling parity, planted controls), and measured `Ms/s` across all 12 generators.
   - Kill condition: zero crossers across every cell whose planted control passes rejects that cell's `(generator, model, seed_space, segmentation)` hypothesis.

## Planned Sweep Matrix (`preset=mega` / optional `mega_plus`)

| Group | Generators | Seed space | Input | Model | Offsets |
|---|---|---|---|---|---|
| `CORE32_M0` | 10 stream gens (`py27, py3u32, mtg53, mt32, php5, d48, glibc, bash42, bash50, msvc`) | `FULL32` `[0, 2^32)` | `JOIN` | `mode 0` interval | `OI=16` |
| `M2_SMALL`, `M2_TIME` | 10 stream gens | `SMALL ∪ TIME` | `JOIN` | `mode 2` interval | `OI=4` |
| `M1_SMALL`, `M1_TIME` | 5 uncovered (`py3u32, mt32, bash42, bash50, msvc`) | `SMALL ∪ TIME` | `JOIN` | `mode 1` interval | `OI=4` |
| `M0_OB1_SMALL`, `M0_OB1_TIME` | `py3u32` | `SMALL ∪ TIME` | `JOIN` | `mode 0` bin+modbin (42 `n`) | `OB=1` |
| `REJ_SMALL`, `REJ_TIME` | `py3rb`, `npri` | `SMALL ∪ TIME` | `JOIN` & `SPLIT` | `mode 0` rejbin (42 `n`) | `OB=1` |
| `SPLIT_SMALL`, `SPLIT_TIME` | 10 stream gens | `SMALL ∪ TIME` | `SPLIT` | `mode 0` interval + bin/modbin | `OI=16, OB=1` |
| `FULL32_M1`, `FULL32_M2` (`mega_plus` only) | 5 fast non-MT (`d48, glibc, bash42, bash50, msvc`) | `FULL32` `[0, 2^32)` | `JOIN` | `mode 1`, `mode 2` interval | `OI=4` |

## Not Covered (explicitly left open)

- **PHP 5 live binary validation** (no `php` 5.x runtime available; legacy MT19937 twist matches `sg.c` byte-for-byte).
- **.NET `System.Random`**, **BBS**, **ISAAC**, **LFSR/Geffe/Gollmann**, **KISS/MWC/WELL** (no reference runtime available per `PARKED.md` P-4).
- **Reverse rune order** (not tested in `sg_cuda.cu`; only canonical forward word-length order for `JOIN` and `SPLIT`).
- **Offsets beyond `OI=16` (`mode 0`) / `OI=4` (`mode 1, 2`) / `OB=1` (`bin/modbin/rejbin`)**.
- **Rejection-sampling `py3rb` / `npri` beyond `SMALL ∪ TIME`**, and **`mode 1`/`mode 2` for `py3rb` / `npri`**.
- **Float / millisecond / PID / `/dev/urandom` / multi-word-seeded PRNGs**, and **Fisher–Yates unshuffle (`sh2.c`)**.
- **Round 53 Lane G2** (`VOL-S2-COMPLETE` 44.14 pp panel-R51-14 re-score).

## Validation Requirements Before Trusting Any Output

1. `sg_cuda.cu` CPU parity check against official `round50/L1-spacegen/sg.c` (`36/36` `SUMMARY` checks across 9 original gens × 4 configs).
2. `run_g1_gpu.py --preset selftest` must pass on the target GPU (`108` stream dumps × 200, `126` rejection dumps × 60 against real CPython `random.Random` and NumPy `RandomState` if installed, plus all `21` planted positive controls).
3. Any `PASS` emitted by GPU kernels is independently re-evaluated in Python over up to 1,024 words (`256` for `mode 1/2` interval where sequence length limits key-skip draws).
