# PREREG — R49-T1: order-free, alphabet-free recognition of Cicada-style key families

_Written 2026-12-11 before any real-LP2 key-family output. Seen before writing: `aim.json` (plants on held-out
corpora; a 400-draw random-key null on the real LP2 heads) and one timing call that decoded the first 120 runes of
LP2 under `phi_primes` offsets 0-19,999 (max IoC 1.397, which is inside the random-key range and is disclosed here)._

## Why

Every standing screen (pf_v4: 24-rune ordered-trigram head screen), decoder (beam_v3: LM-driven skip choice) and
adjudicator (panel-R36: ordered trigrams) reads ORDER. Three constructions defeat order-reading in whole or part:
(a) a rune-level transposition of the plaintext before the keystream; (b) a monoalphabetic layer on the plaintext
(atbash, a shift, an arbitrary substitution) not modelled by the panel; (c) a plaintext register not in the panel.
`aim.json` measures the blind spot: on the TRUE transposed plaintext the panel z drops from 19-40 (ordered) to 7-12
at L=120 (below the bar of record 9.63-10.46 in most registers) and 10-17 at L=240; the 24-rune head screen on a
transposed head is not separable from noise. The IoC of the decoded runes is invariant under (a) and (b) and is
high for every natural language (c).

## Aiming Test

1. **Hit / power.** Order-free beam decode (`t1lib.decode_ioc`: skips only where the cipher makes them
   self-consistent, beam 8, branches ranked by a pooled unigram), statistic IoC·29. Plants (`aim.json`, 10 per
   register × length, key `phi_primes` at random offsets, random sign, key-skip filter): median IoC 1.66-2.47 at
   L=120 and 1.66-2.33 at L=240 for all 12 registers, ordered and transposed alike. Null on real LP2 heads (400
   random keys): L=120 mean 1.013 sd 0.062 max 1.373; L=240 mean 1.011 sd 0.033 max 1.147.
2. **Coverage.** Key families: 17 numeric streams (primes, φ(p) = AN END's family, φ(n), naturals, Fibonacci and
   Lucas mod 29, prime gaps, squares, triangular, prime-indexed primes, the GP prime cycle, p//2, reversed-digit
   φ(p), digits of π, e, √2, φ) at key offsets 0-24,999; 70+ Cicada keywords as periodic keys at every phase; at
   every page, section and paragraph start (deduplicated), both signs. Every decode counted.
3. **Null.** The identical sweep on 17 uniform random keystreams (`sweep_null.json`): the matched null for the
   family maximum.
4. **Three conditionals.** Key space as listed / output-side key-skip, up to 2 consecutive rejections, beam 8 /
   register-free (IoC), order-free and alphabet-relabelling-free.
5. **Bar (fixed now).** Stage 1 (L=120): candidates = every family's top 40. Stage 2: re-decode each candidate at
   L=480 from the same start; **flag if IoC·29 at L=480 ≥ 1.30** (the random-key L=240 null max is 1.147 and the
   sd shrinks with L; every register's plants sit ≥ 1.65). Also flag if a real family's stage-1 max exceeds the
   max of all 17 null families by ≥ 0.10. A flag goes to the human oracle with its decode; it is not a solution.

## Persisted (R3)

`sweep_*.json`: per family the full IoC histogram over every decode (251 bins, 0.5-3.0), the top 40 rows (ioc,
start, sign, offset) and the decode count. `confirm.json`: stage-2 rows with IoC, unigram LLR per register and
panel z at L=480.

## Addendum A (2026-12-11, before any output of the lanes it governs)

Written after the numeric/words/null sweeps and their stage 2 were read (all negative) and after the T1d
hash-phrase STAGE-1 output was read (24 cells, maxima 1.48-1.62, inside the random-key family range 1.48-1.61);
and after T1d's stage 2 was run and read (see the T1c/T1d paragraph); before any output of T1b, T1c or T1e. The
T1d bar below is therefore not fixed in advance of its data.

**T1b bash 4.2 orbit (`bash_of.py`).** Seed set as R37-I2 (74 × 2^20 per ABI), LP2 offset 0, both signs,
keyskip1 and keyskip2 (`decode_ioc_adv`, beam 8, ≤ 2 consecutive rejections), every seed decoded at L=120, top 200
per run kept. Selftest (`bash_selftest.json`): generator identical to round19/G1 gen_bash.raws for 4 seeds × 2 ABIs;
12/12 transposed plants recovered through the sweep path (IoC 1.93-2.73). Stage 2: top 200 re-decoded at L=480;
flag at IoC·29 ≥ 1.30.

**T1c running-key texts (`run_texts.py`), T1d hash phrases (`hashphrase.py`).** As in the PREREG body; stage 2 at
L=480 from the same start, bar 1.30. Starts with fewer than 480 runes left are not a stage-2 test (disclosed after
the hashphrase stage 2 first ran with start 12,880 included: 130 rows from that 76-rune page reached 1.68 there;
the matched random-key null on that page reached 1.74).

**T1e PHP mt_rand, full 2^32 (`php_of.py`).** Cell of record: legacy twist, mt_rand(0,28) scale, both signs.
Decoder `decode_fast` (beam 4, ≤ 4 consecutive rejections, exit after 60 runes below IoC 1.10); screen IoC ≥ 1.40
at L=120, every screen-passer re-decoded at L=240. Measured: generator identical to round32 php_mt.ks (5 seeds × 4
cells × 700 draws); 12/12 transposed plants (one per register) pass the screen (min 1.40, EN_NOVOWEL) and score
1.51-2.37 at L=240; wrong keys: screen pass rate 1.4e-5, max L=240 among 2^20 seeds 1.245. Candidates with L=240
≥ 1.35 are re-decoded at L=480; **flag at L=480 ≥ 1.30**.

**Known limit (measured, all T1 lanes).** decode_ioc / decode_ioc_adv / decode_ioc_v follow at most 2 consecutive
rejections at one position; a run of 3 needs three equal key values and occurs at ~4e-5 per rune (≈ 0.5 % of
120-rune windows); one of 8 PHP plants hit it (php_selftest.json, IoC 1.05). decode_fast follows up to 4.
