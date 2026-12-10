# LIBER PRIMUS (LP2) — AUDIT BRIEF

A self-contained statement of what is known with evidence, what has been excluded and with what
power, which defects were found, which premises remain unrepresented, and what an external auditor
should try to break. Every number below was produced by code in this repository or is quoted from a
named upstream file. Nothing is asserted without a control.

Written for external review by other models/labs. If a claim here is wrong, the falsifier is named
next to it.

---

## 0. Conditions on every claim below — read this first

Every negative in this document, mine and upstream's, is conditional on three things. The brief as
first written named only the first. Naming them is not pedantry: it is the difference between a
measured null and a null about a coordinate system.

| # | condition | what it excludes | status here |
|---|---|---|---|
| C1 | **key space** | which generator, which seed, which ladder, which seed block | stated per lane; lane 36 enumerates four named PRNGs and a 2012–2015 timestamp block, lane 35 six ladder families |
| C2 | **transition model** | how plaintext becomes printed runes: keyskip, deletion, silent alphabet, two-layer shift | **all four are now covered, and each has a decoder that reads its own plant with the key** (lanes 25, 26, 30, 33, 35, 50, 54–55): 0.998 keyskip, 0.919 silent, 0.837 deletion, 0.819 two-layer at 240 runes |
| C3 | **adjudicator register** | the language the scorer was trained on | **retired for lane 35's instrument, alive for anything scored with English quadgrams** (lane 37) |

Round 48 / M1 showed that four constructions reproduce LP2's 86 doublets and cannot be told apart at
this size: `KEYSKIP` (strict filter over the key), `V-DELETE` (18.7 % of cipher runes deleted),
`V-SILENT` (mod 36, seven silent symbols), `V-TWOLAYER` (keyskip plus a second shift jumping at
0.186). A null measured with an instrument built for the first says nothing about the other three.
Lanes 21–26 measured exactly that: with the *correct key* handed over, the original instrument
recovers 0.583 of a keyskip plant and 0.297 of a `V-DELETE` plant, which is the noise floor.

**Two structural facts, not one.** §3 below now carries T7 — the lag-1 autocorrelation of the 85
inter-doublet gaps, **+0.3795**, z = **+3.71** against a site-matched null, independently reproduced
at p = 0.0006 by an external group. It is the only structure in the corpus that no admissible
construction generates, and the earlier version of this brief did not mention it. An auditor reading
"flat everywhere" would never go and look at it.

Lanes 51–53 then measured what T7 is, and the answer is narrower than "sessioned generation": the
doublet **counts** are at the null at both scales (z +0.53 over the 55 segments, +0.90 over 13 bins of
1000), so there is no rate heterogeneity to see — what is anomalous is that the **long gaps cluster**
(clusters at gap indices 8–9, 17–19, 63–64; 10 gaps above 300 against 11.7 expected, but four adjacent
pairs against 1.6). A per-segment rate inflates the count dispersion fivefold and leaves the
autocorrelation at +0.03..+0.09, so it is not the mechanism; two to five low-rate episodes of ~1000
runes reproduce the dispersion and halve the excess (+4.38 σ → +1.8..+2.4 σ), and the clusters cross
page boundaries at exactly the rate length predicts (20 against 19.1 ± 1.4), so they are not page
sessions either. **The corpus cannot go further**: 80 % power to identify the episode model needs
52 000 to 104 000 runes, four to eight books. T7 is a real structure and an underpowered one.

---

## 1. The task

Cicada 3301's *Liber Primus* is a book of runic pages. The 29-rune **Gematria Primus** alphabet is
fixed. Status:

| part | runes | state |
|---|---|---|
| five LP1 pages (`Runes - 01.jpg`, `03.jpg`, `05.jpg`, `06.jpg`, `14.jpg`) | 1,796 | **solved** |
| `AN END` (inside the LP2 corpus) | 85 | **solved** (prime-totient stream, rigid) |
| `PARABLE` | 95 | plaintext in the corpus |
| **LP2, 55 pages, book order** | **12,956** | **unsolved — the target** |

Solved-page methods, exactly as committed in `SOLVED-PAGES.json`:

| page | method | key | interrupters |
|---|---|---|---|
| `Runes - 01.jpg` | `atbash+shift+0` | – | 0 |
| `05.jpg` | `shift+0` | – | 0 |
| `06.jpg` | `atbash+shift+3` | – | 0 |
| `03.jpg` | `vigenere` | `DIVINITY` (period 8) | 7 |
| `14.jpg` | `vigenere` | `FIRFUMFERENFE` (period 13) | 2 |

The task, stated honestly: recover the LP2 plaintext, or establish with measured instruments that a
class of explanations is impossible. Everything below is the second kind of result plus the
mechanism proof from the first kind.

---

## 2. Sources and links

**Primary rig (source of record):**
- https://github.com/Dukotah/cicada3301 — branch `master`, `liber-primus/LEDGER.json` = **427** entries,
  rounds up to 48 (2026-11-30). Statuses: 143 `negative`, 142 `measured`, 63 `audit`,
  25 `partially-run`, 20 `open`, 14 `inconclusive`, 10 `never-run`, 5 `superseded`, 5 `eliminated`.
  **No entry is positive.** Two independent corroborations found there: `R45-S1-CANON-ERROR-RATE`
  adjudicated 0 erroneous glyphs out of 398 against the page masters (CP95 upper bounds 2.49 %–5.44 %),
  which matches lane 14 below; and **no entry in the 427 addresses the plaintext-numbering premise**,
  which is what lane 18 closes.
- Round-44 self-audit (`analysis/round44/A0-fresh-eyes-audit/AUDIT.md`) is the most useful single
  document in the tree: it lists every lane that ran without power and every premise no decoder in
  the repository represents.

**This work (fork + pull request):**
- https://github.com/mak777uh/cicada3301 — branch `vibe/lp-audit-2026-12`
- **https://github.com/Dukotah/cicada3301/pull/39** — base `master`, head `mak777uh:vibe/lp-audit-2026-12`.
  All lanes below are in `liber-primus/analysis/` (`lane_*.py`, `dpdecode.py`, `dpfast.py`,
  `insertion_model.py`, `page_reset_test.py`, `within_page_spectrum.py`, `lag_spectrum.py`,
  `autokey.py`) and are documented in `liber-primus/analysis/CONTINUOUS-FORMULATION-RESULTS.md`.

**Parallel effort (large, automated):**
- https://github.com/FlareZ123/liber-primus — 28,493 files of agent-driven pad sweeps and workflows.
  Its issues #1328 (original PDF) and #1665 (AN END page) are the live external searches.
- Other labs seen: `pnotisdev/cicada3301`, `RiskAverseTech/cicada-ioc`,
  `TheronEagle/liber-primus-research`, `Pitchfork-and-Torch/liber-research`.
- Web check, December 2026: **LP2 remains unsolved, no verified decryption anywhere.**

**Data provenance (important, and a limitation):**
- `data/krisyotam_runes.txt` is the corpus. `analysis/foundation/disagreement_map.txt` records that
  **all seven available transcriptions descend from ONE master** (rtkd/iddqd): `cicadasolvers`,
  `r4nd0mD3v3l0p3r`, `relikd`, `uncovering_wiki` are byte-identical over their length, `krisyotam` is
  the canon, the `dude123124144` OCR is identical after one normalisation, `scream314` differs by 3
  edits. "Seven sources" is one source. The ciphertext has **no independent verification**.
  It is, however, clean where it can be checked (see §4.6).

---

## 3. Corpus facts, measured (the raw material)

Alphabet `N = 29`, Gematria Primus. LP2 unsolved block, 55 pages, book order, `n = 12,956` runes.

| quantity | value | note |
|---|---|---|
| rune entropy | 4.8565 bits | maximum is log2(29) = 4.85798 |
| IoC × N | **0.9999** | 1.0 = uniform |
| monogram chi² | **26.4** on 28 df | uniform expectation 28 ± 7.5 |
| doublets (`c_i = c_{i+1}`) | **86** = 0.664 % | uniform expectation 446.8 |
| F runes | **458** = 0.0354 | uniform 446.8 ± 20.8 |
| per-page IoC × N | [0.825, 1.099] | no page with \|z\| > 3 against 200 surrogates |
| coincidence at lag 1 | **0.00667** | z = −17.3 |
| coincidence at lags 2–200 pooled | **0.03425** vs 0.03448 | z = −1.59 over 1,504,173 comparisons |
| page lengths | 66 … 272 | 55 pages |
| **T7: ac1 of the 85 inter-doublet gaps** | **+0.3795** | site-matched null −0.0096 ± 0.1048, **z = +3.71, p = 1.0e-4**; external reproduction p = 0.0006 |
| T7 localisation | gaps 17, 18, 19 = **400 / 712 / 537** | three consecutive large gaps, not a doublet-free void |

**Two structural facts.** The coincidence spectrum deviates from a uniform stream at adjacent runes
(by a factor 5.1) and in the *shape* of the doublet process: T7, the lag-1 autocorrelation of the
inter-doublet gaps, is +0.3795 at z = +3.71. Everywhere else (1.5 million comparisons) the spectrum
*is* uniform. An earlier version of this brief asserted there was one fact; there are two, and the
second is the one with no known generator.

Two consequences of the lag-1 suppression, both used below:

1. this excludes a randomising/homophonic substitution, which would scale every lag equally;
2. with a uniform keystream the residual doublet rate calibrates the anti-repeat rule at
   **0.8075 ± 0.0207** key-free (sd; the ±0.047 of the first version was a 95 % half-width labelled as sd), against the `0.83` the rig hard-codes in `enc_book`.

**What this means.** On every statistic computable without a key, the LP2 block is consistent with an
*ideal* keystream. Any explanation must therefore come from the keystream generator, from the
mechanism, or from outside the ciphertext.

---

## 4. Established by measurement

### 4.1 The encoder's mechanism, proven on the pages where the answer is known

`src/lp/ciphers.py::transform_runes` says the interrupter is the rune **F** (`gp.INTERRUPTER`,
index 0) and that it **does not advance the keystream** — insertion, not key-skip.

The rig's shortcut "every F in the ciphertext is an interrupter" is **false on real data**:
`03.jpg` has **16** F runes but only **7** interrupters; the all-F decryption gives `WELCOFA` and then
garbage. An exact DP over the correct model (`analysis/insertion_model.py::dp_insert`; F-only
interrupters, quadgram scoring) reproduces **both** keyed solved pages character for character:

| page | ciphertext | F runes | DP interrupters (committed) | plaintext vs `SOLVED-PAGES.json` |
|---|---|---|---|---|
| `03.jpg` | 394 | 16 | **7** (7 ✓) | **409/409 identical** |
| `14.jpg` | 319 | 5 | **2** (2 ✓) | **338/338 identical** |

`AN END` (85 runes, inside the LP2 corpus) decodes **rigidly** under the prime-totient stream with the
F runes left in place and **zero** interrupters:

```
ANENDWITHINTHEDEEPWEBTHEREEXISTSTAPAGETHATHASHESTO…
```

Treating its F runes as interrupters destroys it. So the one readable page of the LP2 section uses no
interrupter layer at all.

**Therefore the premise "LP2 has 458 F-interrupters" is false**, and it is used by
`STRUCTURE-FINDINGS.md` ("total 458, mean 8.18"), `NEXT-ARMADA-ROADMAP.md` S1 ("interrupter-position
channel") and the planted controls of `round10b/PA-2`. The arithmetic: on the solved pages there are
**2.29 and 2.50 F runes per true interrupter**; and if LP2 used the `03.jpg` interrupter rate (0.0178)
its F share would be **0.0516** (uniform keystream) or 0.0394 (short-keyword body) — observed
**0.0354**, i.e. **z = −8.4** and −2.4. The observed F share is the *no-interrupter* prediction.

*Falsifier:* show a page where the F count equals the interrupter count, or a page set where the F
share exceeds 0.05.

### 4.2 The keystream does not reset at page boundaries

Under per-page reset every page would share `K[0..T)`, so within-page offset columns would be English
shifted by one constant; under continuity they are uniform. Detector (`page_reset_test.py`) with a
likelihood-ratio statistic and a simulated null:

- **positive control** (plant with per-page reset, totient ladder): z = **+22.68**, p = 0.005, and it
  points at the totient ladder;
- **negative control** (continuous plant): z = −0.39, p = 0.652;
- target: ladder hypotheses z = −1.9 … −3.6 (p ≥ 0.983); **model-free** (best shift per column)
  z = +1.01, **p = 0.155**.

The offset-0 column shows no marker structure (24 distinct runes over 55 pages, maximum multiplicity
5, Poisson noise). *Falsifier:* a page set where the model-free statistic reaches p < 0.01.

### 4.3 No periodic keystream up to period 200 under keyskip - and the power map that bounds it

If a page used a keyword of period `m`, then `P(c_i = c_{i+m})` would be the plaintext's coincidence
(~0.066) instead of 1/29. Because a per-page keyword resets its **phase**, the test is computed
*inside* each page and summed over all 55 (≈12,500 comparisons per lag; agnostic to keyword, phase,
sign and atbash). `within_page_spectrum.py`:

| control | result |
|---|---|
| per-page keys of period 8, each page a different random keyword | detected at d = 8: **z = +18.34** |
| per-page keys of period 13 | detected at d = 13: **z = +19.26** |
| continuous uniform stream | max \|z\| beyond lag 1 = 2.50 |

Target over lags 1–200 (Bonferroni bound 3.66): largest effect beyond lag 1 is **z = −3.10** (lag 11);
lag 177 = +2.00. **Nothing clears the bound.** A block-level spectrum is also flat (family-wise
p = 0.102).

This supersedes the rig's 567-word semantic keyword sweep (`round10b/B3`, negative): it covers *every*
word of *every* period ≤ 200, not only the words someone thought to spell. The upstream equivalent
(`R44-A0-PERIODIC-KEY-DRIFT`) scanned lags 2…12,454 rigidly (max z 4.22, flat) but is blind to
phase-resetting keywords, which is exactly the gap this closes.

*Falsifier:* a planted per-page key not detected, or a real corpus with |z| > 3.66 at a lag ≥ 2.


**Power map, so "up to 200" is not read as more than it is.** Page lengths run 66...272. Within-page
comparisons at lag `m` exist only for `m < len(page)`:

| m | 150 | 200 | 240 | 260 | 277 |
|---|---|---|---|---|---|
| within-page comparisons | 4,983 | 2,599 | 955 | 280 | **0** |

Full power to `m ~ 150`, marginal 200-240, structural blindness above ~260 - not "no key found" but
"no comparison exists". A continuous key of any period is covered separately by the block-level
spectrum, and upstream warns that a key of period ~ 400 is IoC-invisible, which is the same limit
stated from the other side.

**This test is keyskip-only, and that is measured, not assumed.** Under `V-DELETE` a printed pair at
distance `m` corresponds to an *original* distance `k >= m`, so the key phase aligns only when
`k = 0 (mod m)`: a planted period-8 key reads **z = +2.45** under deletion, below the 3.66 bar, and
the same instrument fires at the wrong lag under `V-SILENT` (max +6.22 at d = 6). Lane 29 is that
measurement. The powered form under deletion is lane 30: 88 periodic families (periods 2...60 plus the
multiples of 8 and 13 up to 200) x 28 pointer-only deletion rules, decoded by a zero-freedom decoder
scored on the **recovered visible text**; best 0.0346 against a practical bar of 0.0466, null 0.0345 -
a null with power. Value-dependent deletion rules had to be excluded, and the reason is recorded: a
period-7 plant scored 0.0588, identical to the true period-8 key, because a rule that reads the key
*value* can decimate a wrong periodic key into a near-constant stream.

### 4.4 Combiners other than `C = P + K`

The rig's own audit (`R44-A0-UNREPRESENTED-PREMISES`, **status open**) records that its instrument
gives a *correct* key a noise score under `C = P + K + 1`, Beaufort and Atbash-then-add. My decoder
had the same gap for a reflected ciphertext. Closed here (`lane_premises.py`):

- `p = atbash(c) + K` (Atbash-then-add), `p = K − c` (Beaufort), and every constant `C = P + K + m`,
  `m ∈ 1..28`, implemented as a keystream shift `p = c − (K + m)`;
- controls: every combiner plant-and-recovered end to end through the same reflection mapping,
  recovery **1.0000**;
- 244 decodes over five families: best **−7.200**; correct-key level −4.36; noise −7.2…−7.4.

### 4.5 The stream may start anywhere (page heads)

The audit notes that "the 8 section heads and 54 other page heads are unused" and that a start at a
section head is noise to every decoder. Closed (`lane_start_axis.py`): stream assumed to begin at the
first rune of each of the 55 pages, 5 uniform-alphabet families, 8 variants (sign, atbash, direction)
= **2,160 cells**, screened on 120 runes.

- control at page 20 (rune 4,833): **−4.350**, a correct key's level;
- **0 of 2,160 false cells reach it**; best false −6.453;
- whole-suffix confirmation of the top 10: −7.086 … −7.327.

### 4.6 Transcription quality

The corpus is single-origin (§2), so this matters. Decoding the three keyless solved pages with their
committed methods and scanning every 14-character window for local quadgram anomalies finds **no
junk**: the weakest windows are the 29-rune alphabet's own losses (`AWARNNG` = A WARNING, `BELIEUE`,
V→U; `THNG` = THING, NG rune; `CNOW`, K→C; `FUNCTIAN`; `UOID`; `SCENCE`). The full texts read as
continuous English. Also: under an additive running key a wrong ciphertext rune damages exactly one
plaintext rune and propagates no further, so a few percent of transcription error could not hide a
correct decode — it would read as "nearly English", not as −7.2.

---

## 5. What has been excluded, and with what power

All rows below are **exact** decodes of the whole block with a skip-aware Viterbi unless marked
"screen". Correct-key level on 12,956 runes: **−4.36**. Noise: **−7.2 … −7.4**.

| family | coverage | controls | best |
|---|---|---|---|
| prime ladder / φ(prime) ladder, offsets 0–250 | 292 + 251 | recovery 0.9994 | −7.2 |
| 6 inner-cipher compositions (`atbash`, `shift+3`, `atbash+3`, `vigenère DIVINITY/FIRFUM`) | 36 | 0.999 + | −7.2 |
| Py2.7 MT (string and page-sum seeding), Perl, TeX, glibc, bash 4.2 | 6 families | 0.92–0.97 | −7.2 |
| corrected X3b (key = **actual** solved plaintext, starts 0–40) | 41 | 0.9613 | −7.29 |
| value channel: prime, φ, index, gap, 3 decimal digit planes, 2 cumulative sums | 9 × 2 × 4 = 72 | 9/9 at 1.0000 | −7.18 |
| π, e, √2 in 3 reductions each; SHA-256/MD5 of a counter; page lengths; cumulative lengths | 18 × 2 × 3 = 108 | 18/18 at 1.0000 | −7.20 |
| ciphertext autokey / difference streams, lags 1–8, 13, 29, three orders, page-local resets, previous-page-ciphertext key, 29 plaintext-feedback seeds | 73 | deterministic | ≤ −7.46 |
| **pgf default seeds** (`\time × \year`, 2010–2015) × 8 variants | **69,016 screens**, then 262-rune and full-book | plant −4.350, **0 false cells above it** | −7.29 |
| start axis (page heads) × 8 variants × 5 families | 2,160 cells | plant −4.350, 0 above | −7.09 |
| **language-free adjudicator** (IoC of the best path), ladders 0–250 + index + 2 hashes + 8,627 pgf seeds, sign ± × plain/reflected | **36,528 cells** | relabelled plant 1.751 = plain plant; null max 1.365 | 30 cells above, all pgf, **all dead at −7.21…−7.28 on the full book** |

**Free pruner (adds no decodes).** Since `C = P + K`, a keystream whose own symbol distribution is far
from uniform forces the ciphertext monogram away from uniform, and the ciphertext's is 26.4 on 28 df.
Measured per family: prime/φ ladders 31.8, index 30.9, SHA-256 37.0 (**live**); prime gaps **773.6**,
digit planes **499.6 / 2,805.6** (**excluded key-free** at hundreds of sigma). Two of my own earlier
lanes (gaps, digit planes) were therefore void before they ran — their nulls are true but worthless,
and this is stated rather than hidden.

**Screens and their power.** A 120-rune screen with the same decoder puts a planted correct key at
**−4.35** and the best false key at −6.3…−6.45, so a screen is a *score* test, not a recovery test.
Recovery from a 120-rune window is only ~0.03 even on a correct plant — the granularity limit — so
screens never claim recovery; they claim that nothing reaches the plant's level.

---

## 6. Defects found (in upstream and in this fork)

| # | defect | evidence |
|---|---|---|
| 1 | `round22/C-literal-imperatives/imperatives.py::solved_key_stream()` returns `known_english(4000)` = `data/kjv.txt[5000:11000]`, i.e. the King James Bible, not the solved plaintext its docstring promises — so X3b, the only "decrypted text keys the undecrypted text" lane, ran a Bible running key. **Still true at upstream HEAD.** | code read; fixed and re-run here (null) |
| 2 | `round26/C/sweep.py:158` escalates on `score >= 5.0` while the score is a **negative** log-probability; its own `summary.json` records `best_screen_score −6.5781` and `survivors_escalated 0` — the path to `hitfn20` was unreachable, so the lane could not have flagged anything even on a perfect decode | committed `summary.json`; fixed to rank-based + EN band; re-run 4,274 screens, 25 adjudicated, 0 hits |
| 3 | `src/lp/ciphers.py::_sieve_primes` was trial division: 4,448 primes ≈ 0.41 s, **122,652 primes never finished** — one book-length ladder was ungeneratable | replaced by a bytearray sieve, element-for-element identical, 0.08 s |
| 4 | "LP2 has 458 F-interrupters" (`STRUCTURE-FINDINGS`, roadmap S1, PA-2 controls) rests on counting F runes, but on solved pages 2.3–2.5 F runes correspond to one interrupter and LP2's F share is the no-interrupter prediction | §4.1 |
| 5 | `R44-A0-LOADER-CORPUS-PARSE` (upstream, already filed): `corpus.parse()` takes an OutGuess note for a plaintext, flagging pages 0–2, the first 119 runes of page 3 and pages 53–54 as solved. Two Round-26 lanes were aimed mid-book because of it. My loader (`load_pages`, `%`-split of the krisyotam file) yields 55 pages / 12,956 runes and is unaffected | upstream ledger |
| 6 | **The ILP32 "343,896-state cycle" does not reproduce.** The audit proposes that one pass over 343,896 bash 4.2 phases "closes every seed, every explicit `RANDOM=`, every date and every offset at once". Against the repo's own `round19/G1/gen_bash.py::bash4.2_i32`: the output sequence shows **no period below 798,800** (exhaustive scan of all offsets), and Brent detection on the state map first collides at **868,183** steps. A pass at 343,896 phases covers ~40 % of the cycle, not all of it | measured here |
| 7 | Upstream `R44-A0-UNREPRESENTED-PREMISES` (open): seven decoder premises are unrepresented, so a correct key reads as noise under `C=P+K+1`, Beaufort, Atbash-then-add, a key burned at word boundaries, a non-zero stream start, deletion-type avoidance, and a **relabelled plaintext numbering** | partly closed here (§4.4, §4.5); the last three remain |

---

## 7. What is NOT closed (honest list)

1. ~~**Plaintext numbering.**~~ **Closed for the swept families (lane 18, `analysis/blind_screen.py`).**
   All results above are scored by English quadgrams and were therefore conditional on Gematria-order
   numbering of the plaintext. A language-free adjudicator that scores the best decoded path by index
   of coincidence — invariant under any permutation of the plaintext alphabet — was validated first:
   a plain plant scores 1.751, a **relabelled** plant scores the *bit-identical* 1.751, Beaufort 1.759,
   combiner constant +7 1.751, reflected ciphertext 1.751, against a 400-key null maximum of 1.332.
   The target was then swept through it: **36,528 cells** (ladders at offsets 0–250, index ladder, two
   SHA-256 counters, the whole 8,627-seed pgf space; sign ± and plain/reflected). 30 cells crossed the
   2,000-key null maximum (1.365), all pgf, the largest 1.515 against a plant level of 1.751; **all
   five largest hits decode at −7.210 … −7.278 on the whole book**, i.e. they are not keys, and the
   excess tail is explained by the screen taking a maximum over legal paths (pgf streams admit 85
   legal paths versus 63 for uniform keys). **So the number of a symbol does not hide the message in
   this coverage** — the premise remains open only for numbering *plus* a generator nobody has named.
2. **randomtex default seeds** = **3,214,080** (`((time·388 + year)·31 + day)·97 + month`, plus three
   discarded warm-up draws), declared enumerable in `round19/G4/PREREG.md` and, per the audit, never
   run with power. **Being swept now** through the exact fast adjudicator (`analysis/blind_fast.py`,
   selftest `max |slow−fast| = 0.0`; 1.7 ms per cell ⇒ ≈6 h for 3,214,080 × 4). Partial coverage:
   ~10,000 of 12.86 M cells, 7 seeds above the null maximum (IoC 1.37–1.51 against a plant level of
   1.751), and **all three largest decode at −7.22…−7.24 on the whole book**, i.e. not keys.
   Coverage must be described as partial until `randomtex_state.json` reaches 3,214,080.
3. **glibc clock-second band**, ≈2.7 × 10⁷ seeds for 2011-12 … 2014-04. Needs a vectorised screen;
   not run.
4. **pdfTeX explicit seeds**, 2²⁸ = 268,435,456 — too large for a screen at this cost; its default is
   clock-microseconds and is not enumerable.
5. **lcg package default seed** depends on `\inputlineno` and `\value{page}`, so it is samplable, not
   enumerable (`PREREG` §3.2 says so explicitly).
6. **Rejection models beyond two-draw.** Every null in §5 is conditional on the encoder rule
   `j += 2` on a would-be doublet (legality `K[j+2] − K[j] = C[i] − C[i−1]`). The single-draw variant
   (`j += 1`, legality `K[j+1] − K[j] = C[i] − C[i−1]`, the form the upstream audit states) was
   invisible to it: a single-draw plant scores **1.751** on its own adjudicator but **1.235** on mine,
   against a null maximum of 1.373 — i.e. previously reported as a clean null. **Closed for the
   ladder/hash families (lane 20):** 1,460 cells, best 1.324, 0 above the null maximum. Deletion-type
   rejection (drop the second rune of a would-be doublet with no key draw) remains unrun here; the
   audit records it as unrepresented in the rig too.
7. **The p28/p42 anomaly.** `D = c28 − c42` over 269 runes has chi² **74.1** on 28 df (p = 4.8e-6),
   the top of 1,326 aligned page pairs (2.65 normalised; next 2.12; median 0.97). It is *not* a
   repeated block (longest common substring 3 runes, same as control pairs) and *not* layout (F sits
   beside a `/` at 4.9 %/3.9 % vs 4.6 % baseline). The excess is value-concentrated: F contributes
   14.8 of the 74.1, then D 8.2, C 6.4, O 4.9. The obvious reading (same key, two English plaintexts)
   was tested upstream with a joint decoder (70–94 % on plants) and came out **negative**. Unexplained.
7. **Page order.** Every continuous lane assumes the corpus's book order equals the enciphering order.
   A wrong order is invisible in the ciphertext (it can only be detected by a successful decode), so
   this is an assumption of the whole programme, not a measurement.
8. **External, and the only paths that do not depend on the ciphertext:** the `AN END` `.onion` page
   (hash `36367763ab73783c7af284446c59466b4cd653239a311cb7116d4618dee09a8425893dc7500b464fdaf1672d7bef5e891c6e2274568926a49fb4f45132c2a8b4`) has never been recovered — Tor v2 died in
   2021 — and the original PDF/PostScript of the pages is not public, so `/BaseFont` and TJ kerning
   are unavailable. **If LP2 is a per-page one-time pad, no ciphertext analysis can open it.**

---

## 8. What an auditor should try to break

Ranked by what would change the picture most:

1. **Falsify §4.1.** If the F-share argument or the insertion DP is wrong, the whole
   "no interrupter layer" conclusion and the 458-interrupter correction go with it.
2. **Attack the plaintext-numbering premise (§7.1).** Construct a relabelled plaintext, encipher it
   with a known key, and show my decoder fails to see it. If it does fail, every null in §5 is
   conditional on Gematria-order numbering, and that should be stated at the top of the file, not in
   this list.
3. **Check the screen's power claim.** The screens say "0 false cells above the plant". Verify with an
   independently implemented encipherer and decoder (no shared code) that a planted key at L = 120
   lands where claimed, across sign, atbash, direction and combiner constant.
4. **Re-derive the monogram gate.** It prunes generator families key-free; if the arithmetic is wrong,
   families were discarded for nothing (or kept for nothing).
5. **Propose a generator family with a uniform output alphabet** that is not in §5 and not in the
   upstream ledger. That is the only class that survives all the exclusions.
6. **Look for a structural lever I have not used.** The corpus is information-theoretically flat
   except at lag 1; if you can see a second-order statistic that is not flat, it is worth more than
   another sweep.

---

## 9. How to reproduce

```bash
# trust anchors (must pass before any lane)
python3 tests/validate.py              # 6 pages incl. AN END
python3 verify_solution.py --selftest

# the instruments
python3 liber-primus/analysis/dpdecode.py            # exact Viterbi, self-test recovery 0.9994
python3 liber-primus/analysis/dpfast.py              # 4.3x faster, same output
python3 liber-primus/analysis/insertion_model.py     # author's mechanism, exact on 03.jpg and 14.jpg
python3 liber-primus/analysis/page_reset_test.py     # lane 8
python3 liber-primus/analysis/within_page_spectrum.py# lane 10
python3 liber-primus/analysis/autokey.py             # lane 13
python3 liber-primus/analysis/lane_value_channel.py  # lane 11
python3 liber-primus/analysis/lane_constants.py      # lane 12
python3 liber-primus/analysis/lane_premises.py       # lane 15
python3 liber-primus/analysis/lane_tex_seeds.py 1    # lane 16, stage 1
python3 liber-primus/analysis/lane_start_axis.py     # lane 17
```

Notes that cost time if rediscovered: `data/kjv.txt`, `data/keys/mabinogion.txt` and the panel model
are gitignored and must be fetched/built; `dpfast` sets `sys.argv = ["x"]` on import, so capture
`argv` before importing it; the decoder always subtracts its keystream, so `c = p − K` must be tested
by negating `K`, never by flipping the encoder (flipping both double-subtracts and plants a false
failure).

---

## 10. Bottom line

LP2 is not enciphered the way any solved page is, **under the three conditions of section 0**. What is
excluded, and how strongly:

* no interrupter layer - restated as a **bound**: at a uniform body an interrupter share up to
  **rho <= 0.0044** (~57 runes) is 2-sigma-compatible with the data, and up to ~222 if the body is
  English. A single 85-rune page (`AN END`) has P(0 of 85 | rho = 0.0044) = 0.69, so it does not
  decide the point on its own;
* no per-page reset of a shared key;
* no periodic key of period <= 200 under keyskip (full power to ~150, blind above ~260), and no
  periodic key of period 2...200 under pointer-driven deletion (lane 30, null with power);
* no combiner constant - now a theorem rather than a sweep: adding a constant to every key symbol
  leaves key differences, and the skip predicate, unchanged (lane 31, kernel-checked, axioms only
  `propext/choice/Quot.sound` for the algebraic half). The 244-decode sweep over m = 1..28 was
  re-testing one hypothesis 28 times;
* no page-head start;
* no prime-derived, constant-derived, hash-derived or PRNG-derived stream among those swept at
  power - with the seed space of four named generators enumerated exactly (lane 36) and the
  generator-as-keystream hypothesis tested with a language model, which upstream's run-match
  criterion does not test at all;
* no strict-filter keyskip and no two-layer shift at Q2 in [0.02, 0.186] for six ladder families in
  four registers, at 27 sigma to 242 sigma of power per arm (lanes 35, 37);
* and `V-TWOLAYER` at the rate its own doublet census fits is **not readable even with the key in
  hand**: 49 % of segments undecidable and 77 % of runes recovered by an oracle handed the true
  pointer trajectory (lane 33).

**What is *not* excluded, and this is the honest headline.** The lag-1 suppression is a property of the
filter, but the **doublet gap process is not flat**: T7 = +0.3795, z = +3.71, reproduced externally at
p = 0.0006, and no admissible construction generates it. A rate drift between 1-in-1,000 and
1-in-4,000 is excluded as its cause (chi2 15.1 and 11 against a p95 of 18.7), and no single gap drives
it (leave-one-out +0.278...+0.385). So the corpus carries **one structure with no generative
explanation**, and lanes 51-53 have since measured its shape: not a varying rate (the counts are at the
null at both scales, and a fitted per-segment rate leaves the autocorrelation at the null), but a
clustering of long gaps at indices 8-9, 17-19, 63-64, which two to five low-rate episodes of ~1000 runes
reproduce to within the corpus's own resolution. Cross-checked against the layout: the clusters contain
20 page boundaries against 19.1 +- 1.4 expected, so they are properties of the stream, not of the
manuscript. **The corpus cannot identify the mechanism** - that needs 52 000 to 104 000 runes at 80 %
power.

Three explanations survive: a long non-periodic stream from a generator nobody has named **and whose
rate varies between sessions**; a genuine per-page one-time pad, which no amount of ciphertext
analysis can open; or a construction outside the additive model. The external paths (`AN END`, the
original PDF) are the only ones that do not depend on guessing a generator.

---

## 11. NOT CLAIMED - statements this brief refuses to make

Each of these was a verdict in an earlier version. Each is now a bound or a conditional.

| not claimed | what is claimed instead | evidence |
|---|---|---|
| "no interrupter layer" | rho <= 0.0044 at a uniform body, 2 sigma; `AN END` alone does not decide it | sect. 4.1 |
| "no periodic key up to period 200" | under **keyskip**: null to ~150, marginal 200-240, no comparison above ~260; under **pointer-driven deletion**: null over 88 families with power | lanes 29, 30 |
| "flat everywhere except lag 1" | flat except lag 1 **and** T7, which no admissible construction generates | sect. 3 |
| any decode-negative as unconditional | every such negative carries key space, transition model and register | sect. 0 |
| the monogram gate as universal | per construction: under `V-SILENT` the printed subset is a biased mod-36 sample, so the arithmetic of "P English + K => monogram C" changes | sect. 4.3 |
| "T7 is sessioned generation" | T7 is a clustering of long gaps; a varying rate is excluded as its cause (dispersion at the null, and a fitted rate leaves ac1 at the null), episodes of ~1000 runes reproduce about half the excess, and identifying the mechanism needs 4-8 books | lanes 51-53 |
| "`V-TWOLAYER` is unreadable even with the key" | it reads 0.819 at 240 runes with a plaintext trigram; the earlier 0.251 and 0.079 were a decoder that could not skip | lanes 54-55 |
| "transcription is unverified" | one attestation root (2015-01-23, `translation/liber_primus.rne`, 13,136 runes) but two independent blind re-readings, 0 glyph errors in 279; a single root strengthens the dating argument, it does not weaken the text | sect. 4.6 |

---

## 12. What changed after this brief was first written

The first version was written against upstream as of 12 November. Since then:

| lane | result |
|---|---|
| 21 | coverage: the original instrument implements 1 of the 4 admissible constructions - 0.583 on a keyskip plant with the correct key, 0.297 on `V-DELETE`, which is the noise floor |
| 22 | Lean: `strict_keyskip_cannot_print_corpus` - the strict-filter keyskip **cannot** print LP2 at all, for any plaintext and any key; `any_plaintext_fits_corpus` - every 12,956-rune plaintext is compatible with some key stream |
| 24 | Berlekamp-Massey refused **with its control**: an LFSR of degree 8 alone reads LC 8, but English plus that same LFSR reads 750 = n/2, so the instrument is blind by construction |
| 25 | `V-DELETE` with zero decoder freedom: 86 deterministic rules, 39 key families, whole-book coincidence 0.0345 against a null of 0.0346 - a null whose control recovers at rank 1 |
| 26 | `V-SILENT` at mod 36: the same, control rank 1 of 86 families, and one **false HIT** caught from a wrong-population null |
| 27 | positional entropy inside printed words (the Voynich test): a real-English plant fires at z = +144.8; LP2 reads z = +1.28 inside the shuffle null - printed words carry no positional structure |
| 28 | T7 shape: survives removal of the localised run (+0.2235, z = +2.19), no single gap drives it, and rate drift at 1-in-1,000...4,000 is excluded |
| 29 | the lag-coincidence test under the other constructions: a period-8 plant reads +6.70 under keyskip, **+2.45** under deletion, and fires at the wrong lag under silent |
| 30 | periodic keys under deletion: 88 families x 28 pointer rules gives null (0.0346) against a practical bar of 0.0466 |
| 31 | Lean: IoC invariance under alphabet relabelling, and the combiner constant cancels - so a sweep over it is a redundancy, measured as 2,879,992 grid cells with zero difference and three controls firing |
| 32 | Lean: the OTP-class statement as a bijection (`enc q p k = c <-> k = (c + q - p) mod q`), no Mathlib needed |
| 33 | `V-TWOLAYER` is a per-segment Caesar ambiguity; with the key and the pointer trajectory handed over it reads 0.772 of runes (the row as first written said "unreadable", which lane 54 corrected: it is readable, and 0.772 was that lane's decoder, not a ceiling) |
| 34-35 | a decoder whose objective is a shift-invariant difference chain recovers strict-filter keyskip at **0.907** at full corpus length and gives the first **powered** null for `V-TWOLAYER` at any rate: z = +113 (keyskip), +115 (Q2 = 0.02), +117 (0.05), +59 (0.186); corpus best z = +1.51 |
| 36 | seed space of `drand48`, `java.util.Random`, MT19937 `init_genrand`, CPython - 16.65 M streams, B = 24.0, longest run 7 against a bar of 10; and the generator-as-keystream hypothesis null at max z = +3.04 with 133 sigma of power |
| 37 | register: the difference-chain instrument ranks the correct key +25.8 sigma above false keys on Welsh and +28.2 sigma on Latin, where the quadgram scorer has power 0.00 and 0.33; corpus null in all four registers |
| 50 | the C17 readability denominator on **one** ruler (order-2 difference chain, 200k English, seed 7; four random-key nulls per construction in the same process): keyskip 0.998, silent 0.919, deletion 0.837, two-layer 0.079 — and the last row is the decoder, not the corpus (see 54). Power 39 / 16 / 21 sigma; the four nulls sit at one level, −4.08 to −4.46 nats per rune |
| 51 | T7 split into count dispersion and gap autocorrelation: counts at the null (+0.53 over the 55 segments, +0.90 over 13 bins of 1000 — the bin counts that were read as a "fourfold rate contrast" are a chi2 of 15.7 on 12 df, p about 0.20), autocorrelation +0.3800 at z **+4.38**. A per-segment rate fitted to the dispersion (tau 0.5..3.0) inflates it from 54 to 210 and leaves ac1 in +0.025..+0.089: the rate is not the mechanism |
| 52 | T7's shape is a clustering of long gaps, not a variation of the rate; two to five low-rate episodes of ~1000 runes (parameters read off the clusters, not fitted) reproduce the dispersion (−0.2 to −0.9 sigma) and the doublet count (87.5..91.9 against 86) and halve the autocorrelation excess to +1.8..+2.4 sigma. The clusters are **not page-aligned**: 20 boundaries inside 4580 runes against 19.1 +- 1.4 |
| 53 | T7's own power: 80 % power to identify the episode model needs 52 000 to 104 000 runes (0.10 / 0.40 / 0.75 / 0.88 at 13k / 26k / 52k / 104k). T7 can reject uniformity on this corpus and cannot identify its mechanism — the finish line is stated in runes |
| 54 | `V-TWOLAYER` corrected: `lane_twolayer_markov.decode` could not skip (the hard filter condition collapsed to `eq` against a base mask of `~eq`, so every `k > 0` transition scored −inf; measured 0.629 recovery with `supp = 0` and 0.121 with `supp = 0.83`, drift frozen at 1 against 10 true skips). With a working skip branch and an exact Viterbi over (drift, last skip, s_{i−1}, s_i) on a plaintext trigram, 240 runes read **0.819** and the shift trajectory is recovered at the same rate |
| 55 | order 1 against order 2 on the same search: a corrected bigram reads 0.644 at 240 runes, the trigram 0.819 — most of lane 48's deficit was the dead skip branch, not the language model. Corpus row re-measured: readability 0.896, null −3.443 +- 0.077, plant at **+11.4 sigma**, best null draw +1.44 sigma |
