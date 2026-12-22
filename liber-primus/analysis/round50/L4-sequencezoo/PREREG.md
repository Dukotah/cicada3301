# R50-L4 SEQUENCE-ZOO — pre-registration

_Written 2026-12-21, after the instrument was built and debugged on one plant, BEFORE the calibration, the null, the
power plants, or any real OEIS decode was scored. Numbers marked (TBD-measured) are filled in from the null/power runs
before `real` is merged; the rule that turns them into a bar is fixed here._

## Question

Is any LP2 section/paragraph/page opened by a keystream that is an OEIS integer sequence (or a simple variant of one),
under the key-skip anti-repeat filter that the community's LiberPrayground OEIS closure (rigid alignment) could not see?

## Aiming test (doctrine R1–R5)

1. **Instrument before space.** The audited closure (LiberPrayground OEIS checker) decoded rigidly; under key-skip
   (~1 rejection / 30 runes) a rigid decode is misaligned after the first rejection. This lane's decoder is
   skip-aware (self-consistent skips, ≤2 consecutive rejections, LM-ranked beam W=8), so the audit *is* the instrument.
2. **Power measured at the actual window length.** OEIS `stripped` gives 20–200 terms (median 50), so windows are
   16–200 runes. Power is planted per length (20/30/40/60/100 key terms) in EN_MODERN, EN_KJV, LP1_REAL, LATIN held-out
   text, with and without F-interrupters, before real results are read.
3. **Null at the real trial count.** Same decoder, same starts/offsets/variants, on uniform random keystreams with the
   OEIS length distribution (25 % of the real key count, fixed seed 50404); family-wise bar by tail extrapolation
   (below).
4. **Persisted statistics.** Per unique OEIS residue vector × 8 variant cells: best z, packed argmax
   (start, offset, register, L); a global z histogram per interrupter setting (every decode). Null persisted the same way.
5. **Crosser handling.** Any crosser: STOP, re-decode at longer length (b-file / computed terms), CROSSER.md, no claim.

## Fixed design

- **Ciphertext:** LP2 pages 0–54, 12,956 runes (`r49lib.lp2_structure`), filter context = the real previous cipher rune.
- **Starts:** 62 = union of 55 page starts, 8 section starts, 17 paragraph starts.
- **Keystreams:** every OEIS `stripped` entry with ≥ 20 terms (314,059 entries); first ≤200 terms mod 29; exact
  duplicate residue vectors merged → 312,897 unique keys. Offsets into the sequence 0, 1, 2.
- **Variants (8 cells):** value v or v−1 (Cicada φ(p)=p−1 convention) × sign (p = c − s·k, s = ±1) × F-interrupters
  off/on (cipher F may be an unenciphered plaintext F, key not advanced).
- **Transition model:** output-side key-skip (key rejected iff it would repeat the previous cipher rune), ≤2
  consecutive rejections per position; rigid decoding is the zero-skip path inside the beam.
- **Recognizer:** interpolated trigram LM, two registers: ENG (EN_MODERN+EN_KJV+LP1_REAL train halves) and LAT
  (LATIN train half). Decode length L = runes decoded before the key runs out (≤200), L ≥ 16 to score.
  Per decode: m_r = mean log-likelihood/rune; z_r = (m_r − μ_r,intr(L)) / σ_r,intr(L), with μ, σ from a calibration on
  20,000 independent random keys (seed 50401) over all 62 starts; score = max(z_ENG, z_LAT).
  (IoC is not used for OEIS windows: at L≈40 its null sd is ~0.2 vs ~0.6-1.0 signal; the LM is the stronger
  short-window recognizer — measured in power.json.)
- **Trial unit:** (unique key, cell); trial statistic = max score over 62 starts × 3 offsets × 2 registers.

## Bar (fixed rule)

Let F be the null distribution of the trial statistic (null keys × 8 cells, ~625k trials). Fit an exponential tail to
the top 1 % of F (MLE above the 99th percentile); BAR = the score at which the expected number of real trials exceeding
it is 0.05 (N_real = 312,897 × 8 = 2,503,176), i.e. family-wise α ≈ 0.05. A real trial ≥ BAR is a **crosser**.
Secondary (reported, not a pass): real max vs null max, and real vs null upper-tail counts at fixed z levels.
Power is reported as the fraction of plants whose correct-key score ≥ BAR, per length and register.

## Arithmetic zoo (part 2)

Generated long sequences (≥ 13,000 terms): f(n), f(p_n) for φ, σ, τ, ω, Ω, μ, π, digit sum, digit reversal, prime
gaps, p_n mod k, n², triangular, Fibonacci, Lucas, Catalan-mod, partial sums and first differences of each, and
p_n − 1 etc. — the list is frozen in `zoo_seq.py`. Each decoded from all 8 section starts at offsets 0..OFFZ, 8
cells, over the full section length, recognizer = IoC·29 of the decode (order-free) plus the ENG/LAT LM mean;
bar = max over a matched random-key null (same number of keys) + reported z vs that null's mean/sd. Power: planted
English/Latin section-length plants with a zoo key.

## Out of scope (stated now)

OEIS entries with < 20 terms; terms beyond those in `stripped`; offsets > 2 into the sequence; keys applied from
positions other than the 62 starts; registers other than English/Latin for OEIS windows; ≥3 consecutive rejections;
non-additive combiners; Vigenère-style re-use of the sequence; value transforms other than v, v−1.

## Addendum A (2026-12-21, after calibration + power, BEFORE any null or real sweep result was read)

Speed forced three parameter changes; all apply identically to null, power and real:

1. Beam width W = 4 (was 8). Calibration (μ, σ) was run at W = 8; z is therefore a slightly mis-centred but
   monotone score — harmless, because the bar comes from the matched null, not from the z scale.
2. **Two-stage statistic.** Each decode is first scored on its first 16 runes (z16); only if z16 ≥ 1.0 is it
   continued to full length. Trial score = full-length z if z16 ≥ 1.0, else z16. Power below is measured with this rule.
3. Null size raised from 25 % to **100 %** of the real key count (312,897 random keys, OEIS length distribution,
   seed 50404) — the null is now the same size as the real sweep, so its max is a direct family-wise comparator.
   The bar rule (exponential tail on the top 1 % of null trial scores, expected 0.05 real exceedances) is unchanged.

Measured power (power.json; 60 plants per cell; real OEIS keys truncated to K terms; key-skip; random sign; plants at
real LP2 starts; correct-key trial score, median / 10th percentile):

| K (terms) | EN_MODERN | EN_KJV | LP1_REAL | LATIN |
|---|---|---|---|---|
| 20 (L≈19) | 6.7–6.9 / 5.4 | 7.1–7.2 / 6.1 | 5.9–6.0 / 4.9–5.1 | 7.2–7.4 / 6.1 |
| 30 | 8.7–8.8 / 7.2 | 9.1–9.3 / 7.6 | 7.6–8.1 / 6.5 | 9.6–9.7 / 8.3 |
| 40 | 9.9–10.2 / 8.2 | 10.1–10.6 / 9.3 | 9.0–9.1 / 8.0 | 11.3–11.4 / 9.4 |
| 60 | 12.8 / 9.7 | 13.1–13.3 / 10.2 | 11.2–11.4 / 9.6 | 13.9–14.2 / 9.2 |
| 100 | 16.5–16.9 / 8.8 | 17.0–18.0 / 10.2 | 14.3–15.1 / 6.4 | 18.5–18.9 / 7.1 |

(ranges = intr off/on). IoC·29 of the same correct decodes: median 1.4–1.95 vs a wrong-key null sd of ≈0.3 at L≈20–40,
confirming the LM is the right short-window recognizer. Detection rate vs BAR is computed in RESULTS.md once the bar
is fixed from the null.

## Addendum B (2026-12-21, written while the null was running, BEFORE any null or real block was read)

Measured throughput on the shared machine (load ~14 on 8 cores) is ~3x below the single-process estimate: a full-size
null would take ~48 min. The null is therefore **stopped at the first ~80-90 blocks (~80-90k random keys, ~0.7M
trials)** — a random subset of iid random keys, so still a valid null — and the bar uses the PREREG's original rule
(exponential tail fitted to the top 1 % of null trial scores, extrapolated to 0.05 expected exceedances among the
2,503,176 real trials). The real sweep runs in full.
Zoo part: 144 sequences (`zoo_seq.py`), 62 starts each decoded to the end of its section (cap 3,400), offsets 0..9,
8 cells, both LM rankings; null = one uniform random key per zoo sequence (same lengths, seed 50411).
Zoo statistics: z_IoC and z_LL vs the zoo null's per-(start, intr, register) mean/sd; bar = null maximum of each.
