# R50-L1 SPACE-GEN — RESULTS (2026-12-21)

**Verdict: NEGATIVE for everything covered. No seed crossed any bar.** The spacing behaves exactly like i.i.d.
draws (or a whole-text shuffle) of a length table. But no covered generator × seeding × model produces it:
not as i.i.d. draws, and not as a Fisher-Yates shuffle of the true lengths. No CROSSER.md was written.

Machine records: `phaseA.json`, `phaseA2.json`, `validate_gens.json`, `plant_results.json` (+ `_v1`),
`shuffle_plant.json`, `sweep_results.json`, `sh_stage2.json`, `results.json`, `out/*.txt` (one file per 10^7-seed
chunk, each ends with a SUMMARY line), `progress.log`. PREREG.md (+ Addendum A for the unshuffle test) was written
before any Phase B run on real LP2.

## 1. Segmentation (verified on the raw transcription)

`-` and `.` separate words, and so do `&` and `$`. `/` (a line end) and `%` (a page end) do NOT separate words:
458 of 604 lines end mid-word, and 32 words run across a page break. Digits (the 1-5 list on pages 36-38, and one
`7`) are ignored. This gives **2,896 words and 12,956 runes**, the same as `round49/r49lib.lp2_structure()`. If page
breaks are made to split words, you get 2,928 words; that variant is not swept. Lengths 1..14:
83, 448, 720, 513, 317, 256, 216, 156, 78, 52, 32, 18, 4, 3.

## 2. Phase A: is the length sequence i.i.d.? (`phaseA.py`, `phaseA2.py`; descriptive)

| statistic (z against shuffles) | LP2 | English prose, 2,896-word windows (EN_MODERN / KJV) | DE |
|---|---|---|---|
| lag-1 autocorrelation | −0.71 | −5.7 … −11.2 | −1.1 … −3.2 |
| adjacent equal lengths | −0.57 | −2.1 … −5.6 | +0.6 … −4.9 |
| page-to-page homogeneity χ² | −0.67 | −0.6 … +4.2 | 0.1 … 21.7 |
| 50-word block-mean variance | +0.59 | −1.9 … +2.3 | |

Lags 2, 3, 5 and 10, the runs test (+1.48) and turning points (+0.50) are all within ±1.5. Sentence-first and
sentence-last words are not short or long (z −0.22 and −1.20). Sentence lengths in words have CV 0.88, against
0.97 for a geometric distribution (173 sentences). Words that run across a line break have mean length 6.07,
against a size-biased expectation of 5.67. That is ordinary typesetting.

**Composition** (G against LP2's own saturated fit, about 13 df): geometric per-rune Bernoulli 1,331, uniform
randint(1,14) 3,019, Poisson+1 482, EN_MODERN rune-length table 284, DE 287, KJV 459, LATIN 821. So per-rune
Bernoulli spacing, a uniform randint and every fixed corpus table are excluded. A table built by the author (or
L3's letter-count lengths) is not tested by this, which is why Phase B is table-free.

What survives Phase A: i.i.d. draws from some unknown English-like table, or a permutation of real lengths. Both
are consistent with every order statistic. Prose is not: English has lag-1 z ≤ −5.7 in every window.

## 3. Phase B instrument and its power

`sg.c` (draw → length; table-free). INTERVAL: sorted by draw, each length must occupy one block, with
E = runs − distinct ≤ 3 over 64 words. BIN: the length must be a function of `floor(u·n)` or `r mod n`, with ≤ 3
violations over 256 words, for n ∈ {8..40, 48, 50, 64, 80, 96, 100, 128, 200, 256}. Interleave mode 0 (own
stream, offsets o = 0..15 for interval, o = 0 for bin). Mode 1 (one length draw, then L key draws per word) is
implemented and its plants pass, but it was not swept on real LP2 (see §5).

`sh.c` (unshuffle, Addendum A). It inverts one whole-text Fisher-Yates and scores adjacent length-class MI
(`w1lib.mi`) as z against 20,000 permutations (μ0 0.0085551, σ0 0.0017387). The printed order scores z = 0.05.

- **Generator validation** (`validate_gens.json`, ALL_OK). Every generator matches an independent reference for
  1,400 draws and 6 seeds, including 0 and 2^32−1: CPython `random`, numpy RandomState/MT19937, the PHP port
  validated in round32, real glibc `srandom`/`srand48` compiled in WSL, real `perl -e srand/rand`, and the bash
  ports from round19/G1.
- **Positive control, i.i.d. models** (`plant_results.json`). 35 of 35 plants were recovered at the exact seed.
  The plants cover all 9 generators × {CDF table in a random order at a random offset 0..15; CDF with one
  mis-transcribed length; bin n ∈ {12, 23, 37, 64, 100}; mod-bin for integer generators} + mode 1 for py27 and php5.
  There were **0 wrong-seed passes in 1.4 M seeds**. They were re-run on the final optimised binary and again
  recovered 35 of 35. The final binary gives identical survival histograms to v1.
- **Positive control, unshuffle** (`shuffle_plant.json`). 6 of 6 planted shuffles of English letter-count lengths
  were recovered at the exact seed, with z = 16.2–26.9 (equal to the true-order z). Wrong seeds in those 120 k
  reached at most z 5.63. Python re-derivation of the 14 real py27 passers reproduces sh.c's z to 3 decimals
  (`sh_stage2.json`).
- **Null / false-pass rate.** Shuffled LP2 lengths, 10^6 seeds per generator: 0 stage-1 passes, and no wrong seed
  ever survives more than 25 of the 64 interval words. The real sweeps are themselves ~10^9 wrong-seed trials:
  0 passes. The interval bar is out of reach of a wrong seed; the analytic bound is ≲ 1e-30 per test. For the
  unshuffle test the null is right-skewed: the maximum over 6.6e7 seeds is z ≈ 8–8.6. The fixed crosser bar is
  z ≥ 10, and every plant scored ≥ 16.

## 4. Sweep results on real LP2 (TIME = int(time.time()) 2012-01-01 … 2014-02-01, 65,836,800 seeds)

| cell | seeds | tests | stage-1 passes | crossers |
|---|---|---|---|---|
| **unshuffle py27** (Python 2.7 `random.shuffle`) | 65,836,800 (TIME, full) | 6.6e7 | 14 at z ≥ 7, max **8.59** (seed 1332861985). The prose signature lag-1 z of these 14 is −3.9 … +3.9, centred on 0 | **0** |
| **unshuffle d48** (Perl `List::Util::shuffle`) | 65,836,800 (full) | 6.6e7 | 8 at z ≥ 7, max **8.03** | **0** |
| **unshuffle glibc** (PHP 5 `shuffle()` = `random()` after `srand`) | 65,836,800 (full) | 6.6e7 | 13 at z ≥ 7, max **8.10** | **0** |
| **i.i.d. py27** (`random.seed(int)`; interval o 0..15 + 42 bins) | 65,836,800 (full) | 1.05e9 interval + 2.77e9 bin | 0 | **0** |
| i.i.d. php5 (`mt_srand`, `mt_rand`; interval + bin + mod-bin) | 10,000,000 (TIME 2012-01-01 … 2012-04-26 only) | 1.6e8 interval + 8.4e8 bin | 0 | 0 |
| explicit null (shuffled LP2), all 9 generators | 10^6 each | 1.44e8 interval + 6.5e8 bin | 0 | — |

The driver was stopped by the lane at its time budget during php5 (`progress.log`). Every z ≥ 7 unshuffle passer
is listed in `sweep_results.json`. All 35 sit in the null tail: the three generators' maxima are 8.03–8.59, every
plant scored ≥ 16, and the bar is 10.

## 5. Coverage × power, and what is NOT covered

Covered at power ≈ 1 (plant recovery 100 %, false-pass ≈ 0): Python 2.7/3.x `random.seed(int)` with
time-of-day seeds over 25 months, both as i.i.d. length draws (any CDF table in any order, randint, `choice` from
a list of 8..40 / 48..256) and as one whole-text `random.shuffle`. Perl `srand(time)` + `List::Util::shuffle`
and PHP 5 `srand(time)` + `shuffle()` over the same window.

Not covered:

- **Budget.** The machine was shared, with load 12–21 on 6 cores, and was suspended mid-run. These cells are not
  covered: i.i.d. tests for php5 (partial), d48, glibc, mtg53/mt32, bash42/50 and msvc over TIME; mode 1
  interleave on real LP2; the SMALL seed range [0, 2^25); and full 2^32 for any generator. The driver
  `run2.sh` resumes where it stopped (chunk-level).
- **Seedings that are infeasible here.** Python `random.seed()` with no argument (urandom), `seed(time.time())`
  (float, µs resolution), PHP auto-seed (`time*pid ^ lcg`), Java (ms), bash auto-seed (`time^usec^pid`). Only
  explicit integer-second seeds are covered.
- **Shuffles.** Python 3 `_randbelow` shuffle, numpy shuffle, PHP ≥ 7.1 mt shuffles, Ruby. Also shuffles of
  sub-units (per page, section, sentence or line), two-pass shuffles, and shuffling words before the rune stream
  was laid out. The test assumes a shuffle of lengths only, with the stream order intact.
- **Draw models.** Spacing drawn after the whole keystream (offset ≈ 13 k + redraws), interleaves with
  key-filter redraws, bin tables with n > 256 or n ∉ the listed set, Python 3 `randrange` via `getrandbits`
  rejection, numpy `randint` masks, and the page-break-splits-words segmentation (2,928 words).

## 6. Three conditionals

- **key_space:** the generators and seed windows listed above; integer seeds only.
- **transition_model:** spacing as either (a) i.i.d. draws through a step/lookup table from the listed draw
  primitives, or (b) one whole-text Fisher-Yates permutation of the true lengths. The rune stream itself is not used.
- **adjudicator_register:** none needed for (a): it is exact and table-free. For (b) it is adjacent word-length
  order (MI), which is strong in every English window (z 6–27) and weaker in some Latin, OE and DE windows (R49-W1).
  A plaintext whose true lengths carry little order would escape (b).

## 7. What reopens this

The test needs a seed of one of the uncovered seedings, or a different generator. It also needs evidence that
the shuffle unit is smaller than the whole text, or that lengths were drawn interleaved with key redraws. The
binaries take any seed range: `./sg <gen> lo hi lp2_lengths.txt 0 16 1` and
`./sh <gen> lo hi lp2_lengths.txt 0.008555094369545529 0.0017387190169980051 7`. A full 2^32 run is about 1 core-hour
for d48/bash/msvc in i.i.d. mode, and about 30 core-hours for the py27 unshuffle on an idle machine.
