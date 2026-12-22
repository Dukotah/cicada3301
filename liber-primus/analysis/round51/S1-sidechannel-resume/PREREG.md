# R51-S1 SIDE-CHANNEL RESUME — PREREG addendum to R50-L1 (written 2026-12-21, before any real-LP2 run in this lane)

This lane continues `round50/L1-spacegen/` (its PREREG.md + Addendum A are binding here and are NOT restated). Same
idea: LP2's printed word spacing is PRNG output, either (a) i.i.d. draws through an unknown length table (table-free
draw→length test, `sg.c`, copied unchanged) or (b) a Fisher-Yates shuffle of the true letter-count lengths
(unshuffle + adjacent length-class MI z, `sh2.c` = R50 `sh.c` generalised). Nothing in round50/ is modified.

## Aiming Test (doctrine)

1. *What would a hit look like?* One seed whose draws make the lengths a step/bin function of the draw (sg: E ≤ 12 /
   ≤ 12 violations over 1,024 words), or whose inverse shuffle restores prose-like adjacent length order (sh2: z ≥ 10).
2. *Power?* Measured by plants before trust (below); R50 plants: 35/35 + 6/6.
3. *Coverage?* Stated per cell in RESULTS as generator × seed space × model, with the cells NOT run listed.
4. *Why this space?* It is exactly R50-L1's "Not covered" list, prioritised by the coordinator (CAMPAIGN-PLAN S1).
5. *Kill condition?* Zero crossers in every cell whose plant passed → that cell's hypothesis is rejected.

## New instrument parts (validated before use)

- `sh2.c` adds generators **py3** (CPython 3.2+ `random.shuffle` = `_randbelow(i+1)`: k = bit_length(i+1),
  r = genrand_uint32 >> (32−k), reject r ≥ i+1; seeding = init_by_array([seed]) as 2.7) and **np** (numpy
  `RandomState(seed).shuffle`: `random_interval(i)`, mask = smear(i), r = u32 & mask, reject r > i; init_genrand), and
  unit modes: **whole**, **cont** (each unit shuffled in place in order, one continuing stream), **reseed** (same seed
  re-seeded at each unit start). MI is always over the whole restored sequence. A `multi` mode scores several
  configs per seed from one generated stream.
- `validate_sh2.json` (ALL_OK, done before this file): forward shuffles equal real CPython 3.14 `random.shuffle`, real
  numpy 2.4.6 `RandomState.shuffle` (ndarray and list), real perl List::Util 1.63 `shuffle` after `srand`, the PHP 5
  `shuffle()` reference on the real glibc `random()` stream, and the 2.7 algorithm — 6 seeds incl. 0 and 2^32−1; and
  per-section cont/reseed against per-unit Python/perl references for all 5 generators. `sh2 multi` J_whole
  reproduces R50's top py27 seed (1332861985, z 8.59 → 8.65 with this lane's own null).
- Units (`units.py`, `units.json`): 8 sections at word starts 0,158,413,798,1233,1457,1783,2161 (join convention,
  2,896 words; rune starts identical to `r49lib.lp2_structure()['sect_starts']`), 55 pages. Split convention (page
  break ends a word): 2,928 words, sections at 0,160,419,806,1245,1472,1801,2181.
- Nulls (`nulls.json`): per config, 20,000 within-unit random permutations → mu0, sd0. Printed order z ≈ 0.04–0.29.

## Configs scored per seed by `sh2 multi` (cfg_real.txt)

J_whole, J_sect_cont, J_sect_reseed, J_page_cont (join, 2,896 words); S_whole, S_sect_cont, S_page_cont (split,
2,928 words). Per-section INDEPENDENT seeds and per-page reseed are NOT tested: a single section (158–735 words)
carries too little MI signal to beat a 10^7-seed null tail (z scales ~√n: ~6–9 for a 360-word English section).

## Bars (fixed now, unchanged from R50)

- Unshuffle: stage-1 print z ≥ 7; **crosser z ≥ 10** for every config and generator. Multiple configs per seed raise
  the number of trials ~7×; the measured max z per config is reported as the null tail. If a z ≥ 10 appears: STOP,
  write CROSSER.md (exact command to reproduce), report.
- Draw→length: unchanged (`sg.c` byte-identical copy): stage 1 E ≤ 3 / 64 words (interval, offsets 0..15), ≤ 3
  violations / 256 words (bin, 42 n's; + mod-bin for integer generators); crosser E ≤ 12 / ≤ 12 over 1,024 words.

## Positive controls (required before a cell's negative is reported)

`plant_s1.py`: (B) sg plants at SMALL seeds for all 9 generators × {interval at random offset, bin, mod-bin} —
already run: 24/24 recovered (the one "wrong-seed pass" is glibc seed 0, which `srandom` maps to seed 1: an alias,
not a false pass). (A) sh2 plants: 5 generators × 6 configs, English letter-count lengths (Self-Reliance, King in
Yellow) shuffled forward by `sh2 apply` at a planted SMALL or TIME seed, 20,000-seed windows: required recovery at
z ≥ 10, wrong-seed max z recorded.

## Seed spaces and run order (budget ≈ 2.5 h on ≤ 2 cores of a machine at load ~20; cut from the bottom)

SMALL-A = [0, 2^20) ∪ [20120101, 20141232) (covers seed(1), 42, 3301, 1033, all YYYYMMDD 2012-2014).
SMALL = [0, 2^25). TIME = [1325376000, 1391212800) (R50).

Q1 (1 thread): sh2 plants → sg TIME d48 (Perl/drand48) → sg TIME glibc → sg TIME php5 remainder
[1335376000, 1391212800) → sg TIME bash42 → bash50.
Q2 (1 thread): sh2 multi SMALL-A for py27, py3, np, d48, glibc → sg SMALL-A for all 9 generators → sh2 J_whole
SMALL-B [2^20, 2^25) py27, d48, glibc → sg SMALL-B py27, php5, d48, glibc → sh2 multi TIME py3, np.
Whatever is not finished at the budget is listed as not covered.

## Addendum B (21:25, after the coordinator's message relaying R51-R1 target 4; before any Q3 output)

R1 measured the unshuffle test's power: a correct seed on **LP1-register** plaintext scores z 3.2 ± 4.1 (LP1 +
2012-13 Cicada texts: 6.1 ± 2.9); 8 % of 2,896-word library windows score < 10; the family-wise α = 0.05 max over
6.58e7 wrong seeds is 8.4–8.9. Consequences, fixed now:
- **Re-prioritised**: the Q2 queue (unshuffle SMALL-A first) was stopped at 21:22 after py27 and py3 SMALL-A
  completed (np SMALL-A partial); queue3.sh runs the exact i.i.d. draw→length test first (sg SMALL-A, dates,
  SMALL-B, TIME for msvc/mtg53/mt32, SMALL-B for the rest), and only then the remaining unshuffle SMALL-A cells.
- **Second unshuffle bar**: alongside the crosser bar z ≥ 10, any z ≥ 8.4 (R1's family-wise bar, lower end) is
  listed as a "family-wise candidate" and its prose lag-1 signature reported; it is not a crosser.
- **Power is reported per plaintext style** for every unshuffle cell: novel-like prose (our plants, z 16–32;
  library P(z ≥ 10) ≈ 0.92) vs LP1-like (R1: P(z ≥ 10) ≈ 0.05–0.09, P(z ≥ 8.4) ≈ 0.10–0.21). Unshuffle negatives
  here cover **novel-like prose plaintext only**.
