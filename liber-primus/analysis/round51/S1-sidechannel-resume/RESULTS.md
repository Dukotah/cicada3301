# R51-S1 SIDE-CHANNEL RESUME — RESULTS (2026-12-21/22)

**Verdict: NEGATIVE for everything covered. 0 crossers, 0 draw→length stage-1 passes in 1.3 × 10⁹ seeds, no
unshuffle z ≥ 8.4 (max 8.02).** No CROSSER.md was written.

PREREG.md (+ Addendum B, after the coordinator relayed R1's power finding) was written before any real-LP2 run;
hashes in `prereg.sha256` / `prereg_addB.sha256`. Machine records: `results.json` (per-cell coverage, passes,
survival histograms, per-config z histograms), `out/*.txt` (one file per chunk, each ends in SUMMARY),
`progress.log`, `plant_s1.json`, `validate_sh2.json`, `nulls.json`, `units.json`, `aggregate.log`.

## 1. Instruments and controls

- `sg.c` is byte-identical to R50's (validated there against CPython, numpy, real glibc, real perl, PHP and bash
  ports). `sh2.c` generalises R50 `sh.c`: + **py3** (`_randbelow` via getrandbits rejection) + **np** (numpy
  `RandomState.shuffle`, masked rejection) + unit modes (per-section / per-page, continuing stream or re-seeded).
  **Validation (`validate_sh2.json`, ALL_OK):** forward shuffles equal real CPython 3.14 `random.shuffle`, real
  numpy 2.4.6 `RandomState.shuffle` (ndarray and list), real perl List::Util 1.63 `shuffle`, PHP 5 `shuffle()` on
  the real glibc `random()` stream, and the 2.7 algorithm, at 6 seeds incl. 0 and 2³²−1. Per-section cont/reseed
  equal Python/perl per-unit references for all 5 generators. `sh2 multi` reproduces R50's top py27 seed
  (1332861985: z 8.59 in R50, 8.65 with this lane's null).
- **Positive controls (`plant_s1.json`).**
  - sg: 24/24 plants recovered at SMALL seeds, incl. seeds 0/1/7/42/1033/3301/20121231. The plants cover 9
    generators × {CDF table at a random offset, bin, mod-bin}. There was 1 "wrong-seed pass": glibc seed 0. This is
    an alias, not a false pass: `srandom(0)` ≡ `srandom(1)`, and `sg dump glibc 0` = `sg dump glibc 1`. So in
    effect 0 false passes in 0.96 M seeds.
  - sh2: 30/30 plants recovered at their exact seed, at z ≥ 10. The plants cover 5 generators × 6 configs, using
    English letter-count lengths (Self-Reliance, King in Yellow). Planted z was 16.5–32.4, equal to the true-order z.
    The maximum wrong-seed z in the 30 × 20,000 windows was 6.25.
- **Nulls (`nulls.json`):** for each config, 20,000 permutations within units. The printed order scores
  z 0.04–0.29.

## 2. Coverage × verdict

TIME = int(time) 2012-01-01..2014-02-01 (65,836,800 seeds). SMALL = [0, 2²⁵) = all seeds < 33,554,432. This
includes 1, 42, 1033, 3301 and every YYYYMMDD date. SMALL-A = [0, 2²⁰).

**(a) i.i.d. draw→length (`sg`, exact, independent of the plaintext).** Mode 0 is the length draws on their own
stream: interval at offsets 0..15, plus 42 bin sizes, plus mod-bin for integer generators. Mode 1 is per word: one
length draw, then L key draws (interval, offsets 0..3).

| generator (what it models) | TIME mode 0 | TIME mode 1 | SMALL mode 0 | SMALL mode 1 | stage-1 passes | max words survived /64 |
|---|---|---|---|---|---|---|
| py27 (Python 2.7/3.x `seed(int)` + `random()`) | R50 (full) | **full** | **full** | **full** | 0 | 29 |
| php5 (`mt_srand` + `mt_rand`) | **full** (R50 first 10 M + R51 rest) | **full** | **full** | **full** | 0 | 29 |
| d48 (Perl `srand` + `rand`, drand48) | **full** | **full** | **full** | **full** | 0 | 28 |
| glibc (C `srand`/`srandom` + `rand`/`random`) | **full** | **full** | **full** | **full** | 0 | 30 |
| mtg53 (numpy `RandomState(s)`, init_genrand res53) | **full** | **full** | **full** | **full** | 0 | 28 |
| mt32 (C++ `mt19937`, raw 32-bit) | **full** | — | **full** | — | 0 | 30 |
| bash42 / bash50 (`RANDOM=s; $RANDOM`) | **full** / **full** | — | **full** / **full** | — | 0 | 27 |
| msvc (`srand`/`rand`) | **full** | — | **full** | — | 0 | 27 |

In total, 1.32 × 10⁹ seed-runs, 1.5 × 10¹⁰ interval tests and 5.9 × 10¹⁰ bin tests: **0 stage-1 passes.** No
wrong seed survived more than 30 of the 64 interval words. A correct seed survives all 64, and the stage-1 bar
already allows 3 errors. Power ≈ 1 for any plaintext. The test is exact and table-free, so it needs neither a
plaintext register nor a length table.

**(b) Unshuffle (`sh2 multi`).** Configs:
- J = join convention, 2,896 words; S = split, 2,928 words.
- whole: one Fisher-Yates over the whole text.
- sect_cont / page_cont: each of the 8 sections, or each of the 55 pages, is shuffled in order from one
  continuing stream.
- sect_reseed: each section is shuffled with the same seed, re-seeded at the section start.

| generator | SMALL-A + dates, 7 configs | SMALL-B [2²⁰, 2²⁵), J_whole only | TIME |
|---|---|---|---|
| py27 (2.7 `random.shuffle`) | done; max z 7.16 | 3.1 M of 32.5 M; max 6.57 | R50: J_whole only (max 8.59) |
| py3 (3.2+ `random.shuffle`) | done; max 7.35 | — | — |
| np (numpy `RandomState.shuffle`) | done; max 6.93 | — | — |
| d48 (Perl List::Util `shuffle`) | done; max **8.02** (S_page_cont, seed 746306) | **full**; max 7.68 | R50: J_whole only (max 8.03) |
| glibc (PHP 5 `shuffle()`) | done; max 6.58 | **full**; max 7.74 | R50: J_whole only (max 8.10) |

1.05 × 10⁸ config-seed scores were run here. There were 15 scores at z ≥ 7, all listed in `results.json`. None
reached the family-wise bar of 8.4 (Addendum B), and none reached the crosser bar of 10. The largest, 8.02, is inside
the measured null tail: R50 gave 8.0–8.6 per 6.6 × 10⁷ seeds.

**Power of the unshuffle test depends on the plaintext style (R51-R1, target 4b).**
- **Novel-like prose** (our 30 plants, z 16–32; library windows: P(z ≥ 10) ≈ 0.92). Here power ≈ 0.9–1.
- **LP1-register plaintext.** A correct seed scores z 3.2 ± 4.1 (LP1 alone) or 6.1 ± 2.9 (LP1 + 2012-13 texts).
  So P(z ≥ 10) ≈ 0.05–0.09 and P(z ≥ 8.4) ≈ 0.10–0.21. The test is near-blind here.

**The unshuffle negatives above therefore cover novel-like prose plaintext only.** For a Cicada-register plaintext
they say almost nothing, which is why this lane gave the exact i.i.d. test priority (§3).

## 3. Process notes

- At 21:22 the coordinator relayed R1's power measurement. Unshuffle queue Q2 was stopped (`progress.log`), and the
  i.i.d. work moved first (queue3.sh). Interleave mode 1 turned out to be very cheap (~4 s per 10⁶ seeds), so
  queue5 ran it over TIME and SMALL before the leftover unshuffle cells. Queue4 was stopped at 23:58 by budget,
  during the py27 SMALL-B unshuffle.
- When the driver scripts were edited, queue.sh (Q1) printed `error reading input file`. That happened after its
  last job (iid_bash50) had finished. Every chunk file is complete (ends in SUMMARY), and no `.tmp` files remain.
- Both cores were used throughout, on a machine at load 16–20. Wall time was about 3 h of compute.

## 4. Not covered

- **Unshuffle:**
  - py3 and np over TIME;
  - py27 SMALL-B except [2²⁰, 3,145,728), and py3/np SMALL-B;
  - section/page configs over TIME for every generator, and over SMALL-B (only J_whole was run there);
  - per-section INDEPENDENT seeds (no power: one section is too short), per-page reseed, per-sentence/line
    shuffles, two-pass shuffles;
  - anything where the plaintext has weak length order. In particular LP1-register plaintext (see §2(b)) is
    effectively uncovered by every unshuffle cell, R50's included.
- **i.i.d.:**
  - mode 1 for mt32/bash/msvc;
  - mode 2 (key-then-length);
  - interleaves with key-filter redraws;
  - spacing drawn after the whole keystream;
  - bin tables with n > 256 or outside the set;
  - Python 3 `randrange`/`randint`/`choice` (getrandbits rejection, not monotone in `random()`);
  - numpy `randint`/`choice` without p (masked rejection);
  - PHP ≥ 7.1 `mt_rand` range scaling;
  - the split segmentation (2,928 words) for sg;
  - seeds outside TIME ∪ SMALL, including full 2³².
- **Seedings:** urandom/auto-seed (Python, PHP, bash), float `time.time()`, ms-resolution (Java, JS), PID-mixed.

## 5. Three conditionals

- **key_space:**
  - i.i.d.: 9 generators × (TIME ∪ SMALL) integer seeds, mode 0; and mode 1 for py27, php5, d48, glibc, mtg53.
  - Unshuffle: py27, py3, np, d48 and glibc × (SMALL-A ∪ dates) × 7 configs, plus d48/glibc SMALL-B whole.
- **transition_model:** either i.i.d. step/bin lookup draws (own stream at offsets 0..15, or interleaved with one
  key draw per rune), or one Fisher-Yates per unit (whole / section / page) of the true lengths.
- **adjudicator_register:**
  - For i.i.d.: none needed (exact).
  - For unshuffle: adjacent word-length order (MI). It is strong for novel prose and weak or absent for LP1-register
    text, so those negatives are register-conditional.
