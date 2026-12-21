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

Exit code: `0` (`7/7` gates passed in both C99 `ctypes` mode and `C3_PURE_PYTHON=1` pure-Python fallback mode, plus `5/5` reverse-direction `sign=+1` verification).

## 2. Gate-by-Gate Score & Recovery Comparison (`L = 212` Runes)

All scores are reported strictly on the canonical `lp.score.Quadgram.score_norm` scale (`ENGLISH >= -5.2`, `NOISE_CEIL <= -6.0`, `MIN_RECOVERY >= 85%` or `80%` on value-rewrite), preserving direct threshold compatibility with `liber-primus/benchmark/null.py`.

| Gate | Ref Pos | Fast Pos | Ref Wrong/Null | Fast Wrong/Null | Ref Recovery | Fast Recovery |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `running_key/no_filter/rigid` | -4.154 | -4.154 | -7.435 | -7.435 | 100.0% | 100.0% |
| `running_key/skip_filter/beam` | -4.154 | -4.154 | -7.217 | -7.435 | 100.0% | 100.0% |
| `running_key/rewrite_filter/beam` | -4.229 | -4.174 | -7.248 | -7.376 | 98.6% | 99.1% |
| `derived_sha256_ctr/skip/beam` | -4.154 | -4.154 | -7.178 | -7.395 | 100.0% | 100.0% |
| `seeded_prng/skip/beam` | -4.154 | -4.154 | -7.111 | -7.346 | 100.0% | 100.0% |
| `rigid_vs_beam/DIAGNOSTIC` | -4.154 | -4.154 | -6.855 | -6.855 | 100.0% | 100.0% |
| `shuffled_plant/NEGATIVE` | n/a | n/a | -7.232 | -7.442 | n/a | n/a |

## 3. Wall-Clock Runtime & Sweep Throughput Comparison

* **End-to-end CLI (`python challenges/c3_decoder_gates.py`)**: `1151.63 ms` (`c3_fast_decoder.py`, including isolated `python -I` child-process spawn and JSON pipe IPC) vs `1297.26 ms` (in-process reference beam).
* **In-process 7-gate `gates.run_all()`**: `630.31 ms` vs `1139.10 ms` (**`1.8x` faster**, where virtually all remaining `inproc_fast_ms` is Gate 6's internal reference `_beam` call).
* **Active 5 decoder-parameterized gates (9 beam calls at `L = 212`)**: **`248.342 ms`** vs `912.70 ms` (**`3.7x` faster**).

| Stream Length `L` | Ref Beam (`ms`) | Ref (`dec/s`) | Fast Pure-Py (`ms`) | Fast C99 (`ms`) | Fast C99 (`dec/s`) | C99 Speedup |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 30 | 0.119 | 8,404.7 | 0.070 | 0.0134 | 74,423.2 | **8.9x** |
| 60 | 0.415 | 2,411.1 | 0.139 | 0.0360 | 27,794.4 | **11.5x** |
| 120 | 11.120 | 89.9 | 0.555 | 0.0474 | 21,076.3 | **234.4x** |
| 212 | 72.324 | 13.8 | 2.363 | 0.0764 | 13,090.6 | **946.8x** |
| 400 | 378.195 | 2.6 | 7.447 | 0.1958 | 5,106.9 | **1,931.4x** |
| 12,956 | 249478.041 | 0.0 | 2138.533 | 45.0278 | 22.2 | **5,540.5x** |

## 4. Minimum Recovery Length & Multi-Skip Envelope Comparison

Across 90 paired positive + wrong-key trials per length (30 general key-skip, 30 active `>= 1` interior key-skip, and 30 value-rewrite plants across `primes`, `warning`, and `b04`), `c3_fast_decoder` lowers the monotonic `>= 95%` gate-qualification threshold from **`L = 28` to `L = 20`** and lowers the monotonic `100%` gate-qualification threshold from **`L = 60` to `L = 40`**:

| Length `L` | Ref Pass (`90` trials) | Fast Pass (`90` trials) | Ref Wrong-Key OK | Fast Wrong-Key OK | Ref Mean Rec | Fast Mean Rec |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 6 | 71/90 (78.9%) | **71/90 (78.9%)** | 79/90 | 79/90 | 99.4% | **99.3%** |
| 8 | 72/90 (80.0%) | **72/90 (80.0%)** | 81/90 | 81/90 | 97.8% | **97.8%** |
| 10 | 69/90 (76.7%) | **70/90 (77.8%)** | 83/90 | 84/90 | 98.6% | **98.6%** |
| 12 | 79/90 (87.8%) | **79/90 (87.8%)** | 88/90 | 88/90 | 98.7% | **98.9%** |
| 15 | 85/90 (94.4%) | **86/90 (95.6%)** | 90/90 | 90/90 | 98.5% | **99.1%** |
| 18 | 84/90 (93.3%) | **84/90 (93.3%)** | 90/90 | 90/90 | 98.8% | **98.9%** |
| 20 | 85/90 (94.4%) | **86/90 (95.6%)** | 90/90 | 90/90 | 99.1% | **99.2%** |
| 22 | 86/90 (95.6%) | **87/90 (96.7%)** | 89/90 | 89/90 | 98.8% | **99.1%** |
| 24 | 85/90 (94.4%) | **88/90 (97.8%)** | 90/90 | 90/90 | 98.6% | **99.0%** |
| 28 | 88/90 (97.8%) | **88/90 (97.8%)** | 90/90 | 90/90 | 98.9% | **99.0%** |
| 32 | 88/90 (97.8%) | **89/90 (98.9%)** | 90/90 | 90/90 | 99.0% | **99.0%** |
| 36 | 89/90 (98.9%) | **89/90 (98.9%)** | 90/90 | 90/90 | 99.0% | **99.2%** |
| 40 | 89/90 (98.9%) | **90/90 (100.0%)** | 90/90 | 90/90 | 98.7% | **99.1%** |
| 60 | 90/90 (100.0%) | **90/90 (100.0%)** | 90/90 | 90/90 | 99.0% | **99.2%** |
| 120 | 90/90 (100.0%) | **90/90 (100.0%)** | 90/90 | 90/90 | 98.9% | **99.1%** |
| 212 | 90/90 (100.0%) | **90/90 (100.0%)** | 90/90 | 90/90 | 99.0% | **99.3%** |

On the Round 18 L7-B constant-run pad stress family (`>= 4` consecutive skips inside run-8 repeated key blocks, 40 paired trials per length), the reference beam (`max_skip = 3`) qualifies **`0/40` (`0.0%`)** at `L = 16..60` and **`1/40` (`2.5%`)** at `L = 120..212`, whereas `c3_fast_decoder` (`max_skip = 64` constant-run walk) qualifies **`37/40` (`92.5%`)** at `L = 16`, **`39/40` (`97.5%`)** at `L = 24..32`, and **`40/40` (`100.0%`)** from `L = 60` through `L = 212`.

| Constant-Run `L` | Ref Pass (`max_skip=3`) | Ref Mean Rec | Fast Pass (`max_skip=64`) | Fast Mean Rec |
| ---: | ---: | ---: | ---: | ---: |
| 16 | 0/40 (0.0%) | 33.1% | **37/40 (92.5%)** | **98.3%** |
| 24 | 0/40 (0.0%) | 41.6% | **39/40 (97.5%)** | **98.9%** |
| 32 | 0/40 (0.0%) | 37.7% | **39/40 (97.5%)** | **99.1%** |
| 60 | 0/40 (0.0%) | 41.8% | **40/40 (100.0%)** | **99.8%** |
| 120 | 1/40 (2.5%) | 40.9% | **40/40 (100.0%)** | **99.9%** |
| 212 | 1/40 (2.5%) | 28.2% | **40/40 (100.0%)** | **99.9%** |
