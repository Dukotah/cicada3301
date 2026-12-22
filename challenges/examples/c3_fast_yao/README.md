# Cicada 3301 Challenge C3 (`#17`) Qualified Fast Decoder Report

## 1. Official Gate Verification (`challenges/c3_decoder_gates.py`)

Command executed from the repository root:

```text
$ python challenges/c3_decoder_gates.py challenges/examples/c3_fast_yao/c3_fast_decoder.py
C3 - c3_fast_decoder.py
  [PASS] running_key/no_filter/rigid            recovered -4.154  wrong -7.435
         recovery 100.0%   THEPRIMESARESACREDANDTHETOTIENTFUNCTIONISSACREDA
  [PASS] running_key/skip_filter/beam           recovered -4.154  wrong -7.435
         recovery 100.0%   THEPRIMESARESACREDANDTHETOTIENTFUNCTIONISSACREDA
  [PASS] running_key/rewrite_filter/beam        recovered -4.174  wrong -7.376
         recovery 99.1%   THEPRIMESARESACREDANDTHETOTIENTFUNCTIONISSACREDA
  [PASS] derived_sha256_ctr/skip/beam           recovered -4.154  wrong -7.395
         recovery 100.0%   THEPRIMESARESACREDANDTHETOTIENTFUNCTIONISSACREDA
  [PASS] seeded_prng/skip/beam                  recovered -4.154  wrong -7.346
         recovery 100.0%   THEPRIMESARESACREDANDTHETOTIENTFUNCTIONISSACREDA
  [PASS] rigid_vs_beam/DIAGNOSTIC               recovered -4.154  wrong -6.855
         recovery 100.0%   THEPRIMESARESACREDANDTHETOTIENTFUNCTIONISSACREDA
  [PASS] shuffled_plant/NEGATIVE                recovered 0.000  wrong 0.000

7/7 gates passed
QUALIFIED
```

Exit code: `0` (`7/7` gates passed in both C99 `ctypes` mode with MSVC `cl.exe` fallback on Windows and `C3_PURE_PYTHON=1` pure-Python fallback mode, plus `5/5` reverse-direction `sign=+1` checks).

## 2. Gate-by-Gate Score & Recovery Comparison (`L = 212` Runes)

All scores are reported strictly on the canonical `lp.score.Quadgram.score_norm` scale (`ENGLISH >= -5.2`, `NOISE_CEIL <= -6.0`, `MIN_RECOVERY >= 85%` or `80%` on value-rewrite).

| Gate | Ref Pos | Fast Pos | Ref Wrong/Null | Fast Wrong/Null | Ref Recovery | Fast Recovery |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `running_key/no_filter/rigid` | -4.154 | -4.154 | -7.435 | -7.435 | 100.0% | 100.0% |
| `running_key/skip_filter/beam` | -4.154 | -4.154 | -7.217 | -7.435 | 100.0% | 100.0% |
| `running_key/rewrite_filter/beam` | -4.229 | -4.174 | -7.248 | -7.376 | 98.6% | 99.1% |
| `derived_sha256_ctr/skip/beam` | -4.154 | -4.154 | -7.178 | -7.395 | 100.0% | 100.0% |
| `seeded_prng/skip/beam` | -4.154 | -4.154 | -7.111 | -7.346 | 100.0% | 100.0% |
| `rigid_vs_beam/DIAGNOSTIC` | -4.154 | -4.154 | -6.855 | -6.855 | 100.0% | 100.0% |
| `shuffled_plant/NEGATIVE` | n/a | n/a | 0.000 | 0.000 | 0.0% | 0.0% |

In-process 7-gate `gates.run_all()` runtime: `234.0 ms` (`c3_fast_decoder.py`) vs `557.8 ms` (reference beam), where most remaining time in `FAST` comes from Gate 6's internal reference beam comparison.

## 3. Reproducible Benchmark & Why Uniform vs Planted Speedups Differ

Run the included benchmark suite from repository root to reproduce every measurement below:

```bash
python challenges/examples/c3_fast_yao/benchmark_c3.py
python challenges/examples/c3_fast_yao/benchmark_c3.py --quick
python challenges/examples/c3_fast_yao/benchmark_c3.py --include-full-lp2
python challenges/examples/c3_fast_yao/benchmark_c3.py --include-ref-12956
```

Why a single uniform random `(C, K)` spot-check gives `~70x–109x` while planted skip gates give `~824x–1,481x`:
* Reference `sk.beam_decode` keeps unmerged `(state, key_pos)` hypotheses capped at `beam_w = 400`, so its work per rune scales directly with active beam occupancy `mean_beam_w / 400`. On uniform random inputs, low-branching pairs prune rapidly (only a fraction of the 400 slots stay active), whereas planted skip inputs match high-scoring quadgrams across multiple skip alignments and saturate toward `400/400`.
* `c3_fast_decoder.py` runs a fixed-size `29^3 = 24,389`-state DP trellis in C99 (`0.0378–0.0608 ms` at `L = 212`), largely invariant to input branching.

### 3.1 Five-Regime Comparison at `L = 212` (`50` Runs/Pairs, `beam_w = 400`, `max_skip = 3`)

| Regime | Mean `beam_w` | Med `beam_w` | End `beam_w` | Ref (`ms`) | Fast PY (`ms`) | Fast C99 (`ms`) | C99 Speedup |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `uniform_low_branch_1pair` (10th pct) | 11.46/400 | 11.46 | 56.0 | 4.104 | 0.499 | **0.0378** | **108.6x** |
| `uniform_50_distinct_pairs` | 70.27/400 | 52.25 | 263.4 | 18.039 | 0.699 | **0.0459** | **392.7x** |
| `gate2_running_key_skip` | 113.90/400 | 113.90 | 400.0 | 45.282 | 0.719 | **0.0550** | **823.9x** |
| `gate4_sha256_ctr_skip` | 205.00/400 | 205.00 | 400.0 | 84.821 | 1.651 | **0.0608** | **1,394.4x** |
| `planted_skip_multipair` (50 pairs) | 125.64/400 | 126.96 | 356.2 | 54.543 | 1.203 | **0.0535** | **1,018.7x** |

`uniform_low_branch_1pair` (`11.46/400`, `108.6x`) matches `@Dukotah`'s `~70x` uniform single-pair spot-check up to compiler and CPU differences.

### 3.2 Multi-Length Scaling (Uniform Random vs Planted `sha256_ctr` Skip)

| `L` | Unif `w` | Unif Ref (`ms`) | Unif PY (`ms`) | Unif C99 (`ms`) | Unif Speedup | Plant `w` | Plant Ref (`ms`) | Plant PY (`ms`) | Plant C99 (`ms`) | Plant Speedup |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 30 | 2.67 | 0.117 | 0.047 | 0.0243 | 4.8x | 2.80 | 0.128 | 0.102 | 0.0141 | 9.1x |
| 60 | 4.22 | 0.412 | 0.085 | 0.0145 | 28.4x | 6.77 | 0.626 | 0.174 | 0.0187 | 33.6x |
| 120 | 8.15 | 1.743 | 0.327 | 0.0435 | 40.0x | 55.51 | 12.362 | 0.920 | 0.0626 | 197.5x |
| 212 | 48.23 | 18.884 | 0.644 | 0.0393 | 480.3x | 205.00 | 85.801 | 1.633 | 0.0579 | 1,481.4x |
| 400 | 269.76 | 250.890 | 3.034 | 0.1780 | 1,409.6x | 296.65 | 255.973 | 5.033 | 0.4444 | 576.0x |
| 12,956 | 395.24 | skipped | 753.718 | 20.1940 | n/a | 396.81 | skipped | 653.620 | 15.8111 | n/a |

At full LP2 length `L = 12,956`, `c3_fast_decoder` finishes in **`20.1940 ms`** (uniform) and **`15.8111 ms`** (planted) in C99, and **`753.718 ms`** / **`653.620 ms`** in pure Python. Pass `--include-ref-12956` to include the ~250s reference run at `L = 12,956`.

## 4. Minimum Recovery Length & Constant-Run Stress Curves

Across `90` paired positive + PRNG wrong-key trials per length (`30` general key-skip, `30` active `>= 1` interior key-skip, and `30` value-rewrite plants over wrapped sliding windows of `primes`, `warning`, and `b04`), `c3_fast_decoder` reaches `86/90` (**`95.6%`**) at `L = 18` (`85/90 = 94.4%` at `L = 20`) and stays monotonically **`>= 95%` from `L = 22`** (`88/90 = 97.8%`), compared with **`L = 28`** for the reference beam (`100.0%` at `L = 40` for both):

| Length `L` | Ref Pass (`90`) | Fast Pass (`90`) | Ref Wrong OK | Fast Wrong OK | Ref Mean Rec | Fast Mean Rec |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 6 | 69/90 (76.7%) | 70/90 (77.8%) | 80/90 | 80/90 | 98.5% | 98.7% |
| 8 | 73/90 (81.1%) | 74/90 (82.2%) | 83/90 | 82/90 | 98.5% | 98.5% |
| 10 | 73/90 (81.1%) | 77/90 (85.6%) | 84/90 | 85/90 | 98.4% | 98.6% |
| 12 | 70/90 (77.8%) | 79/90 (87.8%) | 83/90 | 85/90 | 98.4% | 99.0% |
| 15 | 79/90 (87.8%) | 82/90 (91.1%) | 87/90 | 87/90 | 98.4% | 98.6% |
| 18 | 82/90 (91.1%) | **86/90 (95.6%)** | 90/90 | 90/90 | 98.8% | 99.0% |
| 20 | 83/90 (92.2%) | 85/90 (94.4%) | 90/90 | 90/90 | 98.8% | 99.0% |
| 22 | 86/90 (95.6%) | **88/90 (97.8%)** | 89/90 | 89/90 | 98.9% | 99.2% |
| 24 | 85/90 (94.4%) | **89/90 (98.9%)** | 90/90 | 90/90 | 98.8% | 98.9% |
| 28 | 86/90 (95.6%) | **89/90 (98.9%)** | 90/90 | 90/90 | 98.7% | 98.8% |
| 32 | 87/90 (96.7%) | **88/90 (97.8%)** | 90/90 | 90/90 | 98.8% | 98.9% |
| 36 | 89/90 (98.9%) | 89/90 (98.9%) | 89/90 | 89/90 | 98.8% | 98.9% |
| 40 | 90/90 (100.0%) | 90/90 (100.0%) | 90/90 | 90/90 | 98.8% | 98.9% |
| 60 | 90/90 (100.0%) | 90/90 (100.0%) | 90/90 | 90/90 | 98.8% | 99.0% |
| 120 | 90/90 (100.0%) | 90/90 (100.0%) | 90/90 | 90/90 | 99.0% | 99.2% |
| 212 | 90/90 (100.0%) | 90/90 (100.0%) | 90/90 | 90/90 | 99.0% | 99.3% |

On the constant-run pad stress family (`>= 4` consecutive skips inside run-8 repeated key blocks, `40` paired trials/length):

| Constant-Run `L` | Ref Pass (`max_skip=3`) | Ref Mean Rec | Fast Pass (`max_skip=64`) | Fast Mean Rec |
| ---: | ---: | ---: | ---: | ---: |
| 16 | 0/40 (0.0%) | 47.7% | **38/40 (95.0%)** | **98.9%** |
| 24 | 0/40 (0.0%) | 53.2% | **40/40 (100.0%)** | **100.0%** |
| 32 | 0/40 (0.0%) | 51.2% | **40/40 (100.0%)** | **97.5%** |
| 60 | 1/40 (2.5%) | 47.1% | **40/40 (100.0%)** | **100.0%** |
| 120 | 1/40 (2.5%) | 38.3% | **40/40 (100.0%)** | **100.0%** |
| 212 | 1/40 (2.5%) | 39.3% | **40/40 (100.0%)** | **99.7%** |
