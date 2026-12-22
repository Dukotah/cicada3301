# R51-T1 T7 + LEAK — RESULTS

_2026-12-21. PREREG.md was written and sha256-stamped (`prereg.sha256`) before any confirmatory run. Files named
`explore_*.py` are exploratory (run after the confirmatory results were read) and say so in their docstrings.
**No solve, no plaintext, no crosser.**_

## Headline

1. **Natural variation in word density does not produce T7 under M3L.** This was pre-registered and is **negative**.
   - 95 registers, each with 4,000 replicates: the highest p(T7 ≥ 0.380) was **0.001** (Milton). Pooled over all
     380,000 replicates the rate was 0.00023.
   - Every concatenation of styles with change points (short × long registers, high-variance registers, an
     LP1-like pool of koans, Liber 777 lists, Psalms, the Constitution, Tao Te Ching, Job and the LP1 plaintext; mean
     segment length 300, 1,000 or 3,000 letters) stayed at **≤ 0.00075**.
   - These rates are no higher than chance T7 at a constant rate (0.00058).
   - The positive control (a planted rate ratio of 3.24 over 16 blocks) gave 0.0115, 20 times the homogeneous level.
     So the pipeline does see T7 when density drives it.
2. **The required variance is not reachable.**
   - Natural text varies very little in word density: the coefficient of variation (CV) of words per 1,000 letters
     is 0.01–0.08 for single registers and ≤ 0.094 for mixtures.
   - A two-regime plaintext reaches p(T7) ≥ 0.05 only when the long-word regime has **≥ 3.2× the mean word length**
     of the short one, in ≤ 4 long blocks. That is a CV of about 0.4.
   - The observed length multiset sets an upper limit. Under M3L the printed multiset *is* the true one. Rearranged as
     adversarially as possible (all of LP2's longest words segregated into one stretch, or K = 4 fully sorted blocks),
     it reaches p(T7) of only **0.013–0.023**.
   - The T7 stretch has 2 interior doublets in 1,649 runes. Under M3L that would need about 70 words in 1,649 letters.
     The sparsest 1,649-letter stretch in any of the 95 registers (12 M words) has 258 words, which gives
     P(≤ 2 interior doublets) = 0.007. A typical stretch has about 369 words, giving 0.0003.
3. **Letting the filter leak inside words makes T7 less likely, not more.** Every (ρ, q) cell gave p ≤ 0.001.
4. **Leak fingerprint (Q2): no procedure matches, and only M3L gives LP2's ~19 % leak with no free parameter.**
   - Each alternative representation has its own natural leak, and none is near 0.19:
     - pre-reduction bytes: 0.89
     - (p + k) mod 256: 0.89
     - a check on the key instead of the cipher: 1.00
     - prime values: 0
     - Latin mod 26 then transliteration: 0.62
   - Interrupter insertion, the m = 36 picker and key blocks all reach 0.19, but only with one fitted parameter
     (r ≈ 0.1, m = 36, B = 5).
   - The only procedures whose difference profile matches LP2's beyond chance are Latin mod 26 + transliteration
     (Holm p = 0.036, driven by d = 2). They are excluded by D (278 against 86) and by the unigram χ² (about 7,100
     against 26.4).
   - The D-compatible procedures with non-flat profiles all give p ≥ 0.84 (key no-repeat + M3L, either sign; prime mod
     29). Their profile tests have power 0.41–0.63.
   - LP2's flat-profile χ² of 41.4 on 27 df has a Monte-Carlo p of 0.037. That is single-test level, and it was found
     after a lag scan.

**On "a mechanism that reproduces T7 and D jointly": none from the pre-registered set.** The exploratory section
below describes a two-parameter, post-hoc family that can do it. It is the C5b "session" class restated in M3L terms,
and at the size the data themselves fit it gives T7 only about 1 % of the time.

## Q1 — confirmatory numbers (`t7_main.py` → `t7_results.json`)

**Calibration checks**

| check | result |
|---|---|
| Literal encoder vs `m3l_sites` (20 streams) | D 98.5 vs 102.9; 100 % of literal doublets fall on true word starts |
| Homogeneous rate, LP2's D (40,000 replicates) | p(T7 ≥ .380) = 0.000575, 99.9th percentile of T7 = 0.356 |
| Positive control (rate ratio 3.24, 16 blocks, CV 0.37) | p = 0.0115, 20× homogeneous: **PASS** |

**A. Single registers.** All 95 registers have p < 0.01, so the pre-registered rule says "does not reproduce".

| register | p(T7 ≥ .380) |
|---|---|
| Milton | 0.0010 |
| Agrippa | 0.00075 |
| Blavatsky v1 | 0.00075 |
| Grimm | 0.00075 |
| Paine | 0.00075 |
| Constitution | 0.00075 |
| Liber 777 (highest CV, 0.083) | 0.0005 |
| Book of the Law | 0.0005 |

The mean D ranges over 78–114, and D does not depend on word order.

**B. Concatenations** (4,000 replicates per cell; pools fixed by rule in `t7_results.json → pools`).

| pairing | B = 300 | B = 1,000 | B = 3,000 | CV range |
|---|---|---|---|---|
| SHORT × LONG | 0.00025 | 0.00075 | 0.00025 | 0.064–0.094 |
| VAR × VAR | 0 | 0.00025 | 0.00025 | 0.059–0.067 |
| LP1-like | 0.0005 | 0.0005 | 0.00025 | 0.059–0.068 |

**C. LP2's own multiset, rearranged into K short/long blocks** (descriptive).

| CV / p | K = 4 | K = 8 | K = 16 | K = 32 |
|---|---|---|---|---|
| fully segregated (mix 1.0) | CV 0.42, p 0.0135 | CV 0.39, p 0.006 | CV 0.28, p 0.0005 | CV 0.16, p 0 |
| mix 0.5 | CV 0.32, p 0.004 | CV 0.32, p 0.002 | CV 0.21, p 0.001 | CV 0.13, p 0 |
| random order (mix 0) | CV 0.033, p ≤ 0.0005 | | | |

No arrangement reaches 0.05, so neither the "0.05" nor the "0.5" CV is attained.

**D. Leak inside words** (Milton = best condition, and Moby-Dick).
- With ρ ∈ {0.86, 0.7, 0.5, 0.3, 0} and the in-word coin leak q matched to D: p ≤ 0.001.
- With ρ = 1 and q ∈ {0.05, 0.1, 0.2}: D = 117–171, p ≤ 0.0005.
- Deviation, stated: the coin also applies at non-reset word starts, so the realised D was 86–110 rather than exactly
  86. This does not change the verdict.

## Q1 — exploratory

- **`explore_contrast.py`**: a piecewise doublet rate with mean D = 86, K blocks, and rate ratio r = long/short
  mean word length. Each cell gives p(T7).

  | r | K = 2 | K = 4 | K = 16 |
  |---|---|---|---|
  | 2 | 0.008 | 0.007 | 0.001 |
  | 3.24 | 0.058 | 0.053 | 0.012 |
  | 5 | 0.13 | 0.13 | 0.035 |
  | 10 | 0.31 | 0.26 | 0.06 |

  The implied CVs are 0.24–0.90. No English register comes within a factor of 4.
- **`explore_sparse.py`**: LP2's longest words packed into one stretch of S letters. The best case is S = 4,000:
  p = 0.023, and jointly with 76 ≤ D ≤ 96, 0.010.
- **`explore_noreset.py`**: one stretch of U letters with *no* resets.
  - This fixes D: at U ≈ 2,000, D is about 86, against M3L's 100–104.
  - It does not produce T7 (p ≤ 0.0005), because an empty stretch makes one huge gap, not three large consecutive
    gaps.
- **`explore_partial.py`**: one stretch in which the filter resets at only a fraction ρ_in of word starts, as if that
  passage was enciphered per phrase or per line instead of per word. This is the one family that gives T7 and D
  jointly:

  | U | ρ_in | p(T7) | mean D |
  |---|---|---|---|
  | 1,650 | 0.1–0.2 | 0.012 | 92–94 |
  | 2,500 | 0.1 | 0.095 | 86 |
  | 4,000 | 0.1 | 0.28 | 75 |
  | 4,000 | 0.2 | 0.20 | 78 |

  It has 2 free parameters plus a free location, and was chosen with T7 in view.
- **`explore_cpfit.py`**: the maximum-likelihood single stretch on LP2's real sites is **[2750, 4375)**, 1,625 runes
  with 2 doublets, a rate ratio of 6.0 (≈ ρ_in 0.17).
  - Its likelihood ratio (LR) against a homogeneous rate is 11.8, **p = 0.34** under the free-scan null. The rate
    dip alone is not significant; only T7's three-consecutive-gap shape is.
  - At the fitted size (U ≈ 1,650) the partial-reset family gives T7 about **1 %** of the time. So it does not
    explain T7 better than "chance at p ≈ 10⁻³ × mechanism prior".
  - It also crosses the section boundary at 3612, and C22 found no physical boundary aligned with T7.

**Checkable prediction if the partial-reset session is right.** Inside runes ≈ 2750–4375 the key-skip filter was
*not* cleared at most word starts. A decoder (D1) should therefore run strict no-repeat across word boundaries
there, with resets only near sites 3139 and 3851, which mark phrase or line starts. Under plain M3L it would reset at
every word start. A ciphertext-only test of this cannot separate it from chance: that is C5b's bound, and the free
scan here gives p = 0.34. It becomes testable only with a candidate key.

## Q2 — leak fingerprint (`leak.py` → `leak_results.json`; `q2_test.py` → `q2_results.json`)

These are literal encoders on letter-wise English windows, 200 streams each (about 2.5 M differences). λ = D /
(12,955 / 29). LP2 has D = 86, λ = 0.193 and unigram χ² = 26.4.

| candidate | λ | mean D [99 %] | unigram χ² mean | profile (sim χ² vs flat) | LLR p (Holm) | power |
|---|---|---|---|---|---|---|
| K0 M3L | 0.231 | 103 [74, 132] | 26 | flat | | |
| K1 key no-repeat + M3L (c = p − k) | 0.230 | 103 | 27 | non-flat (±3 %) | 0.84 (1.0) | 0.44 |
| K1b same, c = k − p | 0.228 | 102 | 27 | non-flat | 0.96 (1.0) | 0.41 |
| K1c key no-repeat only | 1.00 | 447 ✗ | 28 | non-flat | 0.89 (1.0) | 0.50 |
| K2 byte key, filter on p + k before mod 29 | 0.89 | 399 ✗ | 29 | flat | | |
| K2b byte key mod 29 (bias) + M3L | 0.230 | 103 | 27 | flat | | |
| K2c filter on (p + k) mod 256 | 0.89 | 396 ✗ | 50 | flat | | |
| K3a filter on prime(c) mod 29 + M3L | 0.232 | 104 | 31 | non-flat (±4 %) | 0.86 (1.0) | 0.63 |
| K3b filter on prime value, no reset | 0 | 0 ✗ | 27 | flat | | |
| K4 strict, then uniform insertion r = .05 / .1 / .2 | .09 / .18 / .33 | 42 ✗ / 81 / 149 ✗ | 27 | flat | | |
| K4b strict, then fixed ᚠ insertion r = .05 | 0.095 | 42 ✗ | 853 ✗ | flat | | |
| K5 Latin mod 26 + no-repeat, letter-wise translit. | 0.62 | 278 ✗ | 7,158 ✗ | non-flat (d = 2 ×2.0) | **0.006 (0.036)** | 1.00 |
| K5b same, digraph translit. | 0.62 | 279 ✗ | 7,038 ✗ | non-flat | **0.007 (0.036)** | 1.00 |
| K6 picker m = 36 (1 parameter) | 0.201 | 90 | 26 | flat | | |
| K7 re-roll only inside key blocks of 5 (1 parameter) | 0.201 | 90 | 27 | flat | | |

Reading the table:

- **Zero-parameter natural leaks.** Only filters keyed to *word boundaries* (M3L, and its variants K1/K2b/K3a, whose
  leak comes from the same resets) land near 0.19. Every "other representation" filter leaks 0, 0.62, 0.89 or 1.0.
  None gives about 19 % for free.
- **Profile.**
  - Any uniform i.i.d. key with an equality-only filter gives an exactly flat profile. That covers M3L, picker,
    insertion, key blocks and bytes.
  - Non-flat profiles come from key no-repeat (deviation ∝ −(plaintext lag-1 difference frequency), ±3 %), from
    prime-congruence filters (±4 %) and from Latin-alphabet arithmetic (up to ×2).
  - LP2 leans *against* K1, K1b and K3a (p 0.84–0.96). The tests have only modest power (0.41–0.63), so these are
    not exclusions.
  - LP2's profile does correlate with K5's (r = +0.39), carried by d = 2 (LP2 +9.7 %, K5 +102 %). K5 itself is
    impossible. A diluted K5 strong enough to give LP2's d = 2 excess (~10 % admixture) predicts a unigram χ² of
    about 97 against 26.4, so it is excluded too.
- **L2's χ² = 41.4 / 27 df.** The Monte-Carlo p is 0.037 (asymptotic 0.038). The top bins are d = 9 (510), 2 (504)
  and 13 (504); the bottom bins are d = 17 (404), 22 (421) and 8 (426). No pre-registered candidate that is
  D-compatible explains it. Correlations of ±0.37 also appear for flat candidates from simulation noise, so the
  correlation column on its own means nothing; the multinomial-null LLR is the test.
- **Deviation, stated.** PREREG's "non-flat if max |28π − 1| > 0.005" was below the simulation noise (SE of about
  0.003 per bin; flat candidates showed 0.006–0.012). It was replaced *before the LLR tests were read* by a χ²
  flatness test of the simulated profile, at p < 10⁻³. The Holm family is therefore 6 candidates.
- **Unigram check.** `uni_ok` uses "LP2 ≤ the candidate's 99.5 % and candidate mean < 60" (flat streams average
  about 27). Exclusions under it are by factors of 30 or more.

## Limits

- Q1 covers English (plus one Latin text) letter-wise registers and their mixtures. A register that is not natural
  language (tables, numerals, ciphertext-in-plaintext) was not modelled, except through the LP2-multiset bound in C
  and the exploratory sparse arrangement, which bound *any* arrangement of the observed lengths.
- Q2's candidate list is finite.
- Profile power against ±3–4 % deviations is at most 0.63 at LP2's size. Key no-repeat is untested beyond that power.
- The partial-reset session is post hoc and has 2 parameters plus a location.

## Files

- Pre-registration: `PREREG.md`, `prereg.sha256`
- Library and text tables: `t1lib.py`, `texts.py` → `texts.json` (`texts.npz` is regenerable, ignore it)
- Q1: `t7_main.py` / `.log` → `t7_results.json`
- Q2: `leak.py` / `.log` → `leak_results.json`, `q2_test.py` → `q2_results.json`
- Exploratory: `explore_sparse.py`, `explore_contrast.py`, `explore_noreset.py`, `explore_partial.py`,
  `explore_cpfit.py` (each writes the `.json` of the same name)
- `results_build.py` → `results.json`; `ledger_row.json`
