# R50-L4 SEQUENCE-ZOO — results (2026-12-21)

**Verdict: NEGATIVE for OEIS (no crosser; real tail = null tail). Arithmetic zoo: 27 IoC "crossers", all re-checked
as an interrupter-branch artifact (CROSSER.md) — negative on re-check. No solve claimed.**

## Part 1 — every OEIS sequence, skip-aware (the audited closure)

Coverage: OEIS `stripped` of 2026-12-21: 403,028 entries; 314,059 with ≥20 terms → **312,897 unique mod-29 residue
keys** (first ≤200 terms; median 50). × **62 starts** (55 page + 8 section + 17 paragraph, deduplicated) × **offsets
0,1,2** × **8 cells** (value v / v−1 × sign ± × F-interrupters off/on) × 2 LM registers (ENG, LAT) =
**930,936,640 decodes**, transition model = output-side key-skip (≤2 consecutive rejections, self-consistent skips,
LM-ranked beam W=4; the rigid path is included). Trial statistic: max over starts/offsets/registers of the length-
calibrated trigram-LM z; two-stage (continue past 16 runes only if z16 ≥ 1).

| | null (random keys, OEIS lengths) | real OEIS |
|---|---|---|
| trials (key × cell) | 832,000 | 2,503,176 |
| decodes | 309,425,986 | 930,936,640 |
| median / 99 % / 99.99 % of trial z | 2.96 / 4.48 / 5.79 | 2.94 / 4.47 / 5.76 |
| trials ≥ 5.0 / 6.0 / 7.0 (null scaled to real size) | 4,272 / 105 / 6.0 | 4,341 / 86 / 2 |
| max | 7.70 | **7.17** (A377871, v−1, s−1, LAT, start 2397, L=71) |
| **BAR** (exp. tail on top 1 %, α_FW = 0.05) | **8.36** | **0 crossers** |

The real distribution is indistinguishable from random keys at every quantile — exactly what a keyspace with no
correct key gives.

**Measured power** (power.json; 60 plants per cell, real OEIS keys truncated to K terms, held-out text, key-skip,
plants at real LP2 starts; detection = correct-key trial score ≥ BAR; intr off / on):

| K terms | EN_MODERN | EN_KJV | LP1_REAL | LATIN |
|---|---|---|---|---|
| 20 | 0.03 / 0.00 | 0.03 / 0.15 | 0.00 / 0.00 | 0.12 / 0.05 |
| 30 | 0.72 / 0.60 | 0.73 / 0.82 | 0.30 / 0.23 | 0.90 / 0.88 |
| 40 | 0.87 / 0.88 | 0.95 / 0.95 | 0.83 / 0.85 | 0.97 / 0.93 |
| 60 | 0.95 / 0.95 | 0.93 / 0.93 | 0.93 / 0.98 | 0.93 / 0.92 |
| 100 | 0.92 / 0.92 | 0.98 / 0.93 | 0.85 / 0.83 | 0.82 / 0.93 |

Weighted by the real OEIS length distribution: **power ≈ 0.75** (blind below ~25 terms, ≥0.85 from 40 terms).
Power losses at K=100 come from alignment loss (≥3 consecutive rejections / beam W=4).

## Part 2 — arithmetic zoo (long keys, full sections)

144 sequences (`zoo_seq.py`: f(n) and f(p_n) for φ, σ, τ, ω, Ω, μ, π, digit sum, reversal, spf/lpf/rad, n, n², n³,
triangular, 2ⁿ, 3ⁿ, Fibonacci, Lucas, partitions, composites, squarefree, semiprimes, p_n, p_n±1, (p_n−1)/2, p_n²,
p_n mod {3,4,6,10,30}, p_(p_n), φ/σ/τ(p_n−1), φ/σ(p_n+1), φ/σ/τ(composites), φ(n²), digit sum(n²) — each raw, partial
sums, first differences; 20,000 terms), 62 starts each decoded to the **end of its section** (cap 3,400; 60 starts
with ≥50 runes scored), offsets 0–9, 8 cells, 2 LM rankings = 1,382,400 decodes; null = 144 random keys, same.
Power: 18/18 section-length plants (EN_MODERN, LP1_REAL, LATIN; random zoo keys) recovered, IoC·29 1.61–2.18,
−2.16…−2.60 nats/rune (zoo_power.json).

| statistic | null max (bar) | real max | crossers |
|---|---|---|---|
| LM z | 5.63 | 4.99 | 0 |
| IoC z | 6.72 | 7.23 | 27 → all artifacts on re-check (CROSSER.md) |

The 27 IoC crossers are 6 distinct decodes, all with F-interrupters on, raw IoC 1.05–1.12 (language ≥1.6), LM
−4.06…−4.31 nats/rune (random), IoC → 1.02 at 3,400 runes, intr-off twins ≈1.00: the free "plaintext F" branch
inflates F (to ~7 %) under constant/structured keys, which a uniform-random-key null does not reproduce.

## What this settles / does not
- **Settles:** the community OEIS closure is now re-run skip-aware: no OEIS sequence (≥20 terms, offsets 0–2, v or
  v−1, either sign, with/without F-interrupters) opens any LP2 page, section or paragraph as English or Latin, at
  ~0.75 length-weighted power (≥0.85 for sequences with ≥40 terms).
- **Not covered:** sequences with <20 terms (and power ≈0 at 20–25 terms); terms beyond `stripped`; offsets >2; keys
  starting mid-paragraph; registers other than EN/LAT for OEIS windows (zoo IoC is register-free but invalidated for
  intr=1 by the artifact above — intr=0 zoo IoC max 6.18 vs its own null max 6.36); value transforms other than v, v−1 (e.g. ×k, +c,
  primes-of-value); ≥3 consecutive rejections; non-additive combiners; other filter variants (keyskip2, value-rewrite).
- Instrument lesson: an order-free IoC with a free interrupter branch needs a key-structure-matched null or an
  F-excluded IoC.

## Files
PREREG.md (+ Addenda A, B, before results), prep.py, zoo.c (C hot loop, built under WSL), zoolib.py, run_scan.py,
power.py, bar.py, analyze.py, zoo_seq.py, run_zoo.py, recheck_zoo.py, recheck2.py; outputs calib_summary.json,
power.json/.log, bar.json, results_oeis.json (tails, top-40, histograms of every decode's z), trial_best.csv.gz (per
OEIS key × 8 cells best z + argmax — the persisted per-trial statistics), results_zoo.json, zoo_power.json,
recheck_zoo.json, recheck2.json, CROSSER.md, results.json, ledger_row.json. Data (OEIS stripped.gz, data/, bin/) is
gitignored and rebuilt by prep.py / gcc.

## Deviations
W=8→4, two-stage z16 statistic, null stopped at 104k keys (33 %) for compute — all declared in PREREG Addenda A/B
before any null/real result was read. prep.py's first run let r49lib write its corpus cache into round49/ (deleted;
the lane keeps its own copy in data/corp.npz).
