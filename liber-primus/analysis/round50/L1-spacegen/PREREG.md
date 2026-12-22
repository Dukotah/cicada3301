# R50-L1 SPACE-GEN — PREREG (written 2026-12-21, before any Phase B run on real LP2)

Phase A (descriptive, `phaseA.py` → `phaseA.json`) already ran; it carries no verdict. Generator validation
(`validate_gens.py`) and plants (`plant.py`) use no LP2 data except LP2's length multiset for plant tables.

## Hypothesis

LP2's printed word spacing (2,896 words, `common.py`; matches `round49/r49lib.lp2_structure()` exactly) is a decoy:
the word lengths L_0..L_2895 are outputs of a seeded PRNG, through an unknown length table.

## Instrument (table-free, language-free, plaintext-free) — `sg.c`

For a candidate (generator, seed, interleaving, offset) the draw keys d_i (uint64, monotone in the generator's float
or integer output) are tested against the lengths:

- **INTERVAL** (covers inverse-CDF tables in ANY order, randint/randrange via int(random()*n)+a, scaled ints,
  numpy `choice(p=...)`, Perl `int(rand(n))`, PHP `mt_rand(a,b)`): sorted by draw, each length must occupy one
  contiguous block. E = #runs − #distinct lengths over the first **K_I = 64 words**. Stage-1 pass: **E ≤ 3**
  (tolerates ~1-2 mis-transcribed lengths).
- **BIN** (covers `table[int(u*n)]`, `random.choice(list_of_n)`, and for integer generators `table[r % n]`, with
  an unsorted table): lengths must be a function of the bin. Greedy violations over the first **K_B = 256 words**,
  n ∈ {8..40, 48, 50, 64, 80, 96, 100, 128, 200, 256}. Stage-1 pass: **≤ 3 violations**.
- Interleaving: mode 0 = lengths are consecutive draws after skipping o draws (own instance; or lengths drawn
  before the key; or after o other draws), o ∈ 0..15 (interval), o = 0 (bin). Mode 1 = per word one length draw
  then L key draws (one per rune, no filter redraws), o ∈ 0..3, interval test only.

**Crosser bar (fixed in advance):** a stage-1 passer is re-tested on words 0..1023 with the same statistic;
crosser iff E ≤ 12 (interval) or ≤ 12 violations (bin) over 1,024 words. For a wrong seed the stage-1 survival
probability is measured (survival histogram printed by every run) and the 1,024-word bar is out of reach by >100
orders of magnitude (P(E ≤ 3 over 64 i.i.d. words) is already ~1e-30 analytically: a random ordering of 64 words
with ~10 classes is a near-sorted multiset permutation). Any crosser → STOP, CROSSER.md, human oracle. No solve
claim.

## Generators × seed spaces (ordered by prior; all validated against independent references, `validate_gens.json`)

| gen | what | seeds |
|---|---|---|
| py27 | CPython 2.7 / 3.x `random.seed(int)` + `random()` | TIME, SMALL |
| php5 | PHP 5 `mt_srand(int)` legacy twist, `mt_rand()` | TIME, SMALL |
| d48 | drand48 / Perl `srand(int)`, `rand()` | TIME, SMALL |
| glibc | C `srand/srandom(int)`, `rand()` | TIME, SMALL |
| mtg53 / mt32 | MT19937 `init_genrand` (numpy `seed`, C++ `mt19937`) res53 / raw32 | TIME, SMALL |
| bash42 / bash50 | `RANDOM=int` then `$RANDOM` | TIME, SMALL |
| msvc | MSVC `srand(int)`/`rand()` | TIME, SMALL |

TIME = int(time.time()) over 2012-01-01 .. 2014-02-01 UTC = [1325376000, 1391212800), 65,836,800 seeds.
SMALL = [0, 2^25) (all small/meaningful integers incl. 3301, 1033, YYYYMMDD dates 2012-2014).
Budget-limited: bin tests and mode 1 only where listed in RESULTS (machine is shared, ≤ 2 cores).

## Positive control (mandatory, `plant.py`)

For every generator: planted seeds (random, inside TIME) with (a) interval/CDF model at a random offset 0..15,
(b) interval model with 1 mis-transcribed length in the prefix, (c) bin model with n ∈ {12,23,37,64,100},
(d) mod-bin for integer generators, plus mode-1 interleave for py27 and php5. Each run over a 40,000-seed window.
Required: every plant recovered at its seed; wrong-seed passes counted (false-pass rate). A negative is only
reported for cells whose control passed.

## Null / false-pass rate

The real sweeps themselves are > 99.99% wrong seeds: the stage-1 survival histogram and the pass count per cell
give the empirical false-pass rate; shuffled-LP2 lengths (`shuf_lengths.txt`) over a 10^6-seed window per
generator are run as an explicit null.

## Kill condition

If every covered cell returns zero crossers with its plant recovered, the hypothesis "spacing = output of
{these generators} × {these seedings} × {these table/interleave models}" is rejected for that coverage. Not covered
(stated up front): urandom/auto-seeded Python (`random.seed()` with no arg: infeasible), float-time seeds
(`seed(time.time())`, µs resolution), Java (ms seeds, 48-bit), seeds outside the listed ranges, shuffles of real
words, per-rune Bernoulli spacing (excluded by Phase A composition, G = 1,331), interleavings with key-filter
redraws, lengths drawn after the whole keystream (offset ≈ 13k), tables of size > 256 drawn by bin.

## Addendum A (2026-12-21, coordinator request from L3; written after the plants below, before any real-LP2 unshuffle run)

L3 found LP2's printed lengths fit English word lengths counted in LETTERS; its best program prints the TRUE word
lengths in SHUFFLED order. The draw→length tests above do not apply to a shuffle, so an UNSHUFFLE test is added
(`sh.c`): for each seed, invert one whole-text Fisher-Yates (structure `for i=n-1..1: j=floor(u*(i+1)); swap`) and
score adjacent length-class MI (round45 `w1lib.mi`, classes min(L,8)) as z against mu0/sd0 from 20,000 random
permutations of LP2's multiset (`shuffle_plant.py`: mu0 = 0.0085551, sd0 = 0.0017387; printed order z = 0.05).

- Generators: **py27** Python 2.7 `random.shuffle` (j = int(random()*(i+1)); NOT 3.x `_randbelow`), **glibc** =
  PHP 5 `shuffle()` (php_rand = random() after `srand(seed)`, RAND_RANGE), **d48** = Perl `List::Util::shuffle`
  (XS, Drand01 after `srand(seed)`). Seeds: TIME first (py27, then d48, glibc), budget permitting.
- Positive control (`shuffle_plant.json`, run BEFORE any real unshuffle): 6/6 planted shuffles of English
  letter-count lengths (Self-Reliance, 2,896-word windows) recovered at their exact seed with z = 16.2-26.9 (= the
  true-order z); wrong seeds in the 6 x 20,000 windows reached at most z = 5.63.
- Stage-1 print bar z ≥ 7. **Crosser bar (fixed now): z ≥ 10** (every plant ≥ 16; the MI null is right-skewed,
  so the sweep's own z histogram + max is reported as the measured null tail). Crosser → CROSSER.md, oracle.
- Not covered: shuffles of sub-units (per page/section/sentence), Python 3 `_randbelow` shuffle, numpy shuffle,
  PHP ≥ 7.1 / mt-based shuffles, two-pass shuffles, non-time seeds unless listed in RESULTS.
