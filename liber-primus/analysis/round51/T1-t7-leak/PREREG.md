# R51-T1 T7 + LEAK — PRE-REGISTRATION

_Written 2026-12-21, before any confirmatory run. Stamped by `prereg.sha256`. Only `texts.py` (word-length tables of the
registers, no doublet or T7 computation) and a check that `t1lib.t7_from_sites` returns LP2's 0.380 / D = 86 were run
before this file. Anything run later and not listed here is labelled exploratory in RESULTS.md._

## Fixed facts used

- **T7** = Pearson lag-1 autocorrelation of the gaps between doublet sites, site = 0-based index of the first rune of
  an adjacent equal pair. This is `round44/W2-B3-doublet-sites/b3lib.battery_stats["T7_gap_ac1"]` and
  `round50/L3/l3lib.t7`; re-implemented as `t1lib.t7_from_sites` and checked equal on LP2 (0.38002, D = 86).
- Event of interest: **T7 ≥ 0.380** in a 12,956-rune stream.
- **M3L law** (R50-L3): uniform key; at each true word start the filter is cleared, so a doublet occurs with prob 1/29;
  strictly none inside words. Then D ~ Binomial(W−1, 1/29) whatever the order of the words, and the doublet
  positions depend on the plaintext only through its word-start positions. Simulated by `t1lib.m3l_sites` (literal
  encoder equivalence re-checked in `t7_main.py` before anything else).
- Word lengths are letter-wise (`l3lib.word_to_runes(digraphs=False)`: one rune per letter, Q → CW).

## Q1 — main confirmatory test (T7 under M3L with natural word-density variation)

**Conditions.**
- **A. Single registers.** Every register in `texts.json` (95 texts: 4 novels, KJV, Agrippa, Book of the Law, Self-Reliance,
  King in Yellow, Mabinogion, armada18/armada19 libraries incl. LP1 plaintext, Cicada koans, Book of Lies, Liber 777,
  Psalms, Job, Constitution, Tao Te Ching, Latin Aeneid). Texts with < 1.2 × 12,956 letters are tiled from a random rotation
  (flagged). Random contiguous 12,956-letter window per replicate. **R = 4,000 per register.**
- **B. Concatenations with change points.** Plaintext built by alternating segments from two registers, segment
  lengths exponential with mean B ∈ {300, 1,000, 3,000} letters, each segment a random contiguous run of its register.
  Register pools (selection rule fixed here, from `texts.json` only): SHORT = 6 non-tiled registers with lowest mean
  word length; LONG = 6 non-tiled with highest; VAR = 6 non-tiled with highest full-text CV of word counts in
  1,000-letter windows. Pairings: SHORT×LONG, VAR×VAR, and an **LP1-like** pool (lp1_english_forward, cicada_koans,
  crowley_book_of_lies, crowley_liber777, kjb_psalms, us_constitution, book_of_the_law, tao_te_ching, kjb_job,
  declaration_of_independence) mixing any two at each change point. Each replicate draws its registers at random.
  **R = 4,000 per (pairing, B).**
- p_T7 = fraction of replicates with T7 ≥ 0.380; also the joint p_J = P(T7 ≥ 0.380 and 76 ≤ D ≤ 96).

**Decision rule (fixed).**
- *Reproduces*: any condition in A or B has p_T7 ≥ 0.05 → "M3L + natural density variation can produce T7".
- *Does not reproduce*: every condition has p_T7 < 0.01.
- Otherwise *weak*.
- The reference is the homogeneous-rate chance level of T7 (R44 p ≈ 0.001), which is re-measured here (Bernoulli sites at
  constant rate with LP2's D).

**Positive control (must pass before negatives count).** A planted two-regime word-length plaintext with rate contrast equal
to C5b's MECHANISM class (alternating 16 blocks, rate ratio 3.24) must give p_T7 clearly above the homogeneous level
(> 10× it), showing the pipeline sees density-driven T7 when it is there.

## Q1 — descriptive (not decision-bearing)

- **C. Required variance.** Rearrange LP2's own printed-length multiset (which under M3L IS the true multiset) into
  blocks alternately biased towards short and long words, with a mixing parameter from random order to fully
  segregated, and block counts {4, 8, 16, 32}. Report the density CV (words per 1,000 letters) and p_T7 per setting,
  and the CV at which p_T7 reaches 0.05 and 0.5. Compare with the natural registers' CVs.
- **D. Leak inside words.** reset prob ρ ∈ {0.86, 0.7, 0.5, 0.3, 0} at word starts plus an in-word coin leak q set so
  E[D] = 86; and ρ = 1 with q ∈ {0.05, 0.1, 0.2}. Run on the condition of A/B with the highest p_T7 and on Moby-Dick.
- LP2's T7 stretch (sites 2739 → 4388, two interior doublets in 1,649 runes): word count a 1,649-letter stretch would need
  for this under M3L, compared with the minimum observed in natural registers.

## Q2 — leak fingerprint (confirmatory part)

**Data.** LP2 lag-1 differences d = (c_i − c_{i−1}) mod 29 over the 12,955 adjacent pairs; the 28 non-zero bins.

**Candidates** (literal encoders on letter-wise English windows; plaintext rune index = Gematria Primus letter map):
K0 M3L reference; K1 key no-repeat + M3L (c = p − k), K1b same with c = k − p, K1c key no-repeat only; K2 byte key 0..255,
v = p + k, c = v mod 29, filter on v; K2b byte key mod 29 (bias) + M3L; K2c filter on (p + k) mod 256; K3a filter on
prime(c) mod 29 congruence + M3L reset; K3b filter on prime value (= rune check); K4 strict filter then uniform-rune
insertion (rate r) and fixed-ᚠ insertion; K5 Vigenère mod 26 on Latin letters with Latin no-repeat, then letter-wise
transliteration, K5b same with digraph transliteration; K6 R48 picker m = 36; K7 re-roll only inside key blocks of length B.
For each: natural leak λ = D / (12,955/29), predicted D, unigram χ² (exclusion by LP2's 26.4), and expected 28-bin
non-zero-difference profile π_K (from ≥ 2 M simulated differences).

**Test.** For every candidate whose π_K is non-flat (max |π_K·28 − 1| > 0.005), LLR_K = Σ_d n_d log(28 π_K(d)).
Null = multinomial(N_nz, uniform 1/28), the exact law of non-zero differences under any uniform-key, equality-only filter
(M3L included); 100,000 draws; p_K = P_null(LLR ≥ observed). Holm across the non-flat candidates at α = 0.05. Power of
each test = fraction of LP2-sized streams simulated from K whose LLR exceeds the null 95th percentile. Also: the flat
χ² (L2's 41 / 27 df) with its Monte-Carlo p.

A candidate **matches** only if (i) LP2's D = 86 is inside its 99 % predicted band and (ii) Holm p < 0.05 with power ≥ 0.5.
A non-match with power < 0.5 is reported as underpowered, not as an exclusion.
