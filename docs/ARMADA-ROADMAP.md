# Armada roadmap — the next ten rounds, pre-aimed, open for claim

_Written 2026-12-27 after Round 51. Covers forecast Rounds **52–61**. Refreshed when a round is claimed, filed or
re-aimed. Coordinator of record: Dukotah; each claimed round names its own coordinator._

Fifty-one rounds have run here. Most were planned the night before by the same coordinator, from the same seat, and the
[doctrine](../liber-primus/ARMADA-DOCTRINE.md) is the list of what that cost. This page is the other way round: the next
ten rounds are **aimed in advance, in writing, with the Aiming Test already answered**, so that anyone with a weekend of
agent budget and a laptop can pick one up, run it to the doctrine, and hand back lane folders the ledger can take.

These are plans and recorded claims, not a live-process report or a solve. Every round below is intended to end in
**bounds**, a **changed ledger row**, or an **instrument other people can use**, and says in advance which.

> **Delivery status — maintenance review, 2026-12-30.** No files under
> `liber-primus/analysis/round52/` through `round61/` are tracked in this
> checkout. The claim table and its dates reproduce the local documentation;
> remote issue status has not been refreshed. Pinned numbers and claimed lanes
> do not establish delivered outputs. Filenames in briefs and handoff contracts
> are required future artifacts, not evidence that those files exist or that a
> round is complete. Missing outputs are not fabricated by this review.

**[Claim a round →](#how-to-claim-and-run-a-round)** · **[The ten rounds →](#the-ten-rounds)** · **[Dependency map →](#dependency-map)**

---

## What "better than the last 51" means here

Each brief below was checked against the failures recorded in `ARMADA-DOCTRINE.md` §0, `round41/X1-redteam`,
`round49/SYNTHESIS.md`, and the Round 50 → 51 corrections. Concretely, every brief:

1. asks **one question** with a result in either direction, and says what the ledger does in each case *before* the run;
2. has the **Aiming Test (Q1–Q5)** answered up front, with file paths, so the claimant inherits the aim instead of re-deriving it;
3. names the **rows it must not re-run** (`LEDGER.json` ids), and the artefacts that already exist in the canonical tree
   (the Round 41 trap: side clones do not hold gitignored corpora; use `find`, never `rg`, before declaring anything absent);
4. adjudicates on **panel-R51-14 and bar14** (`round51/I1-lettercount-instruments/build_panel14.py`), never on an older panel;
5. plants **letter-wise** plaintext under **both** spacing hypotheses (in-order and M3L-shuffled) when spacing is load-bearing;
6. carries a **red-team lane** whose target is the round's own claims, reporting FOUND-ERROR / NO-ERROR-FOUND;
7. has a **kill condition at 10 % of budget** and a checkpoint at which the claimant posts it;
8. ships a **handoff contract**: the exact files a PR must contain, so adjudication is a diff, not a conversation.

Budgets are given in **agent-sessions** (one coordinated multi-agent run of a few hours) and **core-hours**, not dollars.
"Weekend" means two to three agent-sessions and under 200 core-hours on an 8-core box, unless a round says otherwise.

---

## The ten rounds

| # · claim issue | challenge | round | one line | class | hardware | claimable |
|---|---|---|---|---|---|---|
| **52** · [#82](https://github.com/Dukotah/cicada3301/issues/82) | **C28** | [Tell M3L from the coin](#round-52--tell-m3l-from-the-coin) | a statistic with power ≥ 0.80 separating "filter resets at word starts" from "coin everywhere" | instrument | laptop | **now** |
| **53** · [#83](https://github.com/Dukotah/cicada3301/issues/83) | **C29** | [Finish the exact side-channel, re-score S2](#round-53--finish-the-exact-side-channel-and-re-score-s2-on-panel-14) | close the draw→length PRNG test; bring the 44.14 pp Round-19-judged seeds onto bar14 | completeness, shardable | CPU, donatable | **pinned 53** · G3 claimed (branchjosh-arch, Jan 3); G1, G2 open |
| **54** · [#84](https://github.com/Dukotah/cicada3301/issues/84) | **C30** | [A register-matched unshuffle statistic](#round-54--a-register-matched-unshuffle-statistic) | an order model that sees LP1-style prose before another unshuffle seed is spent | instrument | laptop | **now** |
| **55** · [#85](https://github.com/Dukotah/cicada3301/issues/85) | **C31** | [The 19 % leak as a pipeline fingerprint](#round-55--the-19--leak-as-a-pipeline-fingerprint) | enumerate two-stage encipher pipelines whose *natural* leak is ~19 % | mechanism | laptop | after 52 opens, or now |
| **56** · [#86](https://github.com/Dukotah/cicada3301/issues/86) | **C32** | [T7 with fewer parameters](#round-56--t7-with-fewer-parameters) | model comparison across session / partial-reset / stateful-generator classes with the C5b detector; ship a candidate-key check | mechanism | laptop | **pinned 56** · M1, M2 claimed (hhall15, Jan 18); M3, R1 open |
| **57** · [#87](https://github.com/Dukotah/cicada3301/issues/87) | **C33** | [Re-adjudicate the conditional word-indexed rows](#round-57--re-adjudicate-the-conditional-word-indexed-rows) | the seven R51-flagged rows under both spacings with an arrangement-aware decoder | closure audit | CPU, days | after 52 |
| **58** · [#88](https://github.com/Dukotah/cicada3301/issues/88) | **C34** | [The construction axis at scale](#round-58--the-construction-axis-at-scale) | one certified multi-construction decoder, its power envelope, and the high-prior families re-run under every readable construction | bounded high-prior, shardable | CPU/GPU, donatable | after 57 starts |
| **59** · [#89](https://github.com/Dukotah/cicada3301/issues/89) | **C35** | [Every mark on the page, as data](#round-59--every-mark-on-the-page-as-data) | a machine-readable census of every non-rune mark mapped to stream position, then tested as selector and boundary | finite objects | laptop + eyes | **pinned 59** · P1 claimed (JunoAndEugene, Jan 17); P2, P3 open |
| **60** · [#90](https://github.com/Dukotah/cicada3301/issues/90) | **C36** | [Transcription lineage independence](#round-60--transcription-lineage-independence) | blind re-reads of pages nobody has re-read; a canon error-rate bound every decode inherits | data | vision models | **pinned 60** · T1 pp. 14–18 claimed (hhall15, Jan 10); T1 pp. 20–24 claimed (branchjosh-arch, Jan 3); rest of T1, T2, T3 open |
| **61** · [#91](https://github.com/Dukotah/cicada3301/issues/91) | **C37** | [Red team of 52–60, and the consolidated ceiling](#round-61--red-team-of-5260-and-the-consolidated-ceiling) | blind re-derivation of the claims the nine rounds made; `MEASURED-CEILING.md` and `PAPER.md` rewritten from them | red team | laptop | after ≥ 6 of 52–60 file |

Use the table's recorded claimability and dependency entries, not an assumption
that every lane is unclaimed. Recorded claims for 53, 59 and 60 do not establish
that their required artifacts have been delivered.

---

### Round 52 — Tell M3L from the coin

**Question.** Is there a ciphertext-only statistic that separates the M3L program (anti-repeat filter strict inside
words, cleared at every true word start, printed lengths shuffled) from the pinned coin filter (suppression 0.813
everywhere), at power ≥ 0.80 and false-win ≤ 0.05 on sealed plants?

**Why now.** Round 50 proposed M3L; Round 51's red team (R1) found rivals fit as well once they use letter-wise spacing,
and the best separating statistic has **14 % power** (`round51/PAPER.md` §2, §8 item 1). Two downstream claims hang on
this: "the 86 doublets mark word starts" and the conditional status of seven word-indexed rows (Round 57). Until this
round runs, neither may be leaned on.

**Aiming Test.**
- *Q1 hit shape:* a statistic whose sealed-plant ROC reaches TPR 0.80 at FPR 0.05 with M3L vs coin plaintext of LP2's
  length and letter-wise register; the checker is the lane's own `gate.py` run on 200 streams per class (the C5b pattern,
  `challenges/c5b_t7_gate.py`).
- *Q2 prior:* M3L is the only zero-parameter program of ten fitting every statistic but T7 (`round50/PAPER.md` §3); the
  separating problem is real, not a formality.
- *Q3 space:* bounded. Candidate statistics are enumerable: doublet position within printed word (joint with word length),
  doublet-to-separator distance distribution, line-start glyph bias as covariate (R50-L5), run-length of filter-on
  stretches, the C5b marginal-likelihood machinery with "reset at word start" as the alternative.
- *Q4 conditionals:* plaintext register panel-R51-14; both filter laws as specified in `round48/M1-INDEPENDENT-PASS.md`;
  LP2's printed spacing as transcribed (gpos 9877 excluded, see Round 60).
- *Q5 kill:* if the best of the first five candidate statistics is below power 0.30 after plants at N = 12,956, stop,
  file the bound, and record which statistics were tried.

**Lanes.**

| lane | aim | budget |
|---|---|---|
| **S1 statistic zoo** | implement ≥ 8 candidate statistics; sealed plants (200/class) under both programs with letter-wise English, Latin, Old English; report ROC each | 1 session |
| **S2 marginal likelihood** | adapt `c5b_normalized_jben34.py`: hypothesis "filter clears at word starts" vs "never clears"; power at n = 86 doublets | 1 session |
| **S3 covariates** | add line-start glyph-width bias (R50-L5) and page/line boundaries as covariates; does power move? | ½ session |
| **R1 red team** | attack S1/S2: do rivals (strict + 18.7 % deletion, m = 35–37 silent-symbol picker) also pass the winning statistic? If so the statistic separates "resets" from "coin", not M3L from everything | 1 session |

**Do not re-run.** `R48-M1-LEAK-MECHANISM-CENSUS`, `R48-C5B-SESSION-DETECTOR`, `R50-L3-AUTHORPROGRAM-JOINTFIT`, `R51-R1-REDTEAM-ROUND50`, `R51-D1-M3L-DECODER-READJUDICATION`. Read their
`coverage` first.

**Handoff contract.** `analysis/round52/{S1,S2,S3,R1}/PREREG.md` (hash committed before output), `RESULTS.md`,
`results.json`, `ledger_row.json`; `round52/SYNTHESIS.md` ≤ 1 page; `gate.py` for the winning statistic (or the best
loser) that a third party can run against new plants.

**What changes.** *Positive:* run the statistic on LP2; ledger gains `R52-M3L-COIN-SEPARATOR` with LP2's verdict; Round 57
runs under the winning spacing hypothesis only. *Negative:* the bound replaces "14 %"; Round 57 runs under both
hypotheses; `PICKUP-HERE.md` keeps the "M3L leading, not identified" line with the new number.

---

### Round 53 — Finish the exact side-channel, and re-score S2 on panel 14

**Question.** (a) For which remaining generators does the exact draw→length test (`round50/L1-spacegen/sg.c`,
`sh.c`; resumed in `round51/S1-sidechannel-resume/`) still have uncovered seed space, and does any seed pass? (b) Of the
2³² Python-2.7-MT `exact` seeds, 44.14 pp were judged only by the Round 19 panel (`VOL-S2-COMPLETE.not_covered`); do
any cross bar14 when re-scored on panel-R51-14?

**Why now.** Round 51 §8 items 2 and 4. Cheap, exact, plaintext-agnostic, and the last word on "LP2's printed word
lengths are raw generator output" for the period-appropriate generators. The S2 re-score is the one piece of
`VOL-S2-COMPLETE` that keeps it a *mixed-instrument* negative.

**Aiming Test.**
- *Q1:* an exact 14-rune-equivalent match of word-length sequence (a) or a seed with pmax ≥ bar14 at L = 240 (b);
  plants: `round51/S1-sidechannel-resume/` recovered its planted seeds; re-plant per generator before running.
- *Q2:* R18-L1 toolchain census (`round18/L1-toolchain/RESULTS.md` §6) promotes Perl 5.14, bash `$RANDOM`, Python 2.7,
  PHP 5; `PARKED.md` P-4 ranks PHP `mt_rand` highest-prior open.
- *Q3:* enumerable. Python 3 `randrange`, numpy `randint`, interleaved mt19937 / bash / MSVC draws, full 2³² for PHP 5 and
  Python 2.7 (draw→length). S2 re-score: 1,895,835,690 seeds × 1 decode each on the existing C engine (`grind27`).
- *Q4:* (a) generator set as listed, reduction `% 29` and `RAND_RANGE`, both rune orders; (b) panel-R51-14, keyskip1,
  `exact` construction.
- *Q5:* if `grind27` with the 14-register panel cannot sustain ≥ 20 M seeds/core-hour on the claimant's box after one
  session of tuning, stop and file the throughput; do not run a 44 pp sweep at a rate that cannot finish.

**Lanes.**

| lane | aim | budget |
|---|---|---|
| **G1 generators** | Py3 `randrange`, numpy `randint`, interleaving variants; small seeds [0, 2²⁵) first, then full ranges for PHP 5 and Py2.7 | 40–120 core-hours, shardable |
| **G2 S2 re-score** | shard the 44.14 pp exactly as `volunteer/make_shards.py` did; score on panel-R51-14; bar14 | 200–600 core-hours, **donatable** |
| **G3 kit fix** | `volunteer/verify_shard.py --full` rejects honest aarch64 runs (histogram ±1); compare candidate lists exactly, histograms with tolerance; document the platform pin | ½ session |
| **R1 red team** | re-derive bar14 for L = 240 from the null driver; confirm G1's reductions match the reference runtimes on 1,000 seeds each | ½ session |

**Do not re-run.** `VOL-S2-COMPLETE` shards already on panel-R36 (`volunteer/COVERAGE.md`), `R48-M1-GENERATOR-REPRODUCTION`,
`R49-T1e` PHP sign −1, `R50-L1-SPACEGEN`, and `R51-S1-SIDECHANNEL-RESUME` (nine generators over the ranges in its `RESULTS.md`).

**Handoff contract.** `analysis/round53/{G1,G2,G3,R1}/…` as above; for G2, results in the `volunteer/results/` shard
format so `coverage.py` reads them; any bar-crosser **flagged-for-oracle**, never adjudicated in the PR
(`HUMAN-ORACLE.md`).

**What changes.** *Positive:* oracle route; nothing else is claimed. *Negative:* `VOL-S2-COMPLETE` loses its
mixed-instrument caveat; `MEASURED-CEILING.md` "Py2.7-MT exact" line becomes unconditional at panel 14; the generator
table in `PARKED.md` P-4 gains measured rows.

---

### Round 54 — A register-matched unshuffle statistic

**Question.** Can a word-length-order model trained on LP1-style plaintext (koans, lists, verse, short imperatives;
punctuation-aware) tell an in-order length sequence from a shuffled one at power ≥ 0.80 on ~3,600 words, where the
current statistic is near-blind?

**Why now.** Round 51 found the unshuffle side-channel "near-blind on LP1-style plaintext" (`round51/SYNTHESIS.md`;
§8 item 3) and ruled that no unshuffle seed be spent before a register-matched statistic exists. M3L says the printed
order is a shuffle; if a statistic can detect order, the shuffle hypothesis becomes testable on LP2 directly.

**Aiming Test.**
- *Q1:* sealed plants: 200 in-order and 200 shuffled length sequences from held-out LP1-style text, letter-counted;
  ROC on the lane's statistic; the plants must be LP1-like, not novels (`round51/I1-lettercount-instruments/` has the
  letter-wise registers; LP1 solved text is in `SOLVED-PAGES.json`).
- *Q2:* R50-L3 letter-count finding; R51 §3 "printed word starts fall on true starts only 47 % of the time after 10 words"
  under shuffle, which is the signal an order model must exploit.
- *Q3:* bounded instrument work. Model classes: n-gram over length tokens with punctuation classes; HMM over
  sentence-position; a small sequence model trained on ≤ 1 M words of matched register.
- *Q4:* register = LP1-like English (and Latin as a second register); spacing law = M3L vs in-order; no key material.
- *Q5:* if no class exceeds power 0.40 on the sealed plants after two sessions, file the ceiling and stop; do not
  tune on LP2.

**Lanes.** **U1 corpus** (assemble and seal a matched-register length corpus, with a `fetch` script and sha256s) ·
**U2 models** (three classes, ROC each) · **U3 LP2 read** (only if U2 passes: run on LP2, report with the measured
false-win) · **R1 red team** (is the corpus leaking LP1 itself? is "punctuation-aware" smuggling in boundaries LP2 does
not print?).

**Do not re-run.** `round50/L1-spacegen` and `round51/S1-sidechannel-resume` seed sweeps; R49-W1/W2 order statistics.

**What changes.** *Positive:* a verdict on LP2's printed order (shuffled or not) with a stated false-win; if in-order, Round 57
collapses to one hypothesis and the unshuffle lane closes; if shuffled, Round 53's generator list gains the unshuffle
seed sweep as a sanctioned lane. *Negative:* the ceiling is filed and the unshuffle side-channel is parked with a
testable unpark threshold in `PARKED.md`.

---

### Round 55 — The 19 % leak as a pipeline fingerprint

**Question.** Which **two-stage** encipher pipelines (a check done in one representation, output in another) leak
repeats at ~19 % *for free*, with no fitted parameter, while also reproducing the doublet count D = 86 and the
lag-1 difference profile?

**Why now.** A deterministic one-stage rule leaks 0 % or ~1/29; 19 % is odd (`round50/PAPER.md` §7 item 3). Round 51-T1
tested **17 literal encoders** and found no match, and only "reset at word starts" gave ~19 % without a parameter
(`round51/PAPER.md` §5 Q2). The compositional space was not enumerated. The difference profile is non-flat at
p = 0.037 with d = 9 high and d = 17 low, which is where such a pipeline would leave its mark.

**Aiming Test.**
- *Q1:* a pipeline whose simulated leak lies within the LP2 interval (D 86 ± Poisson), whose difference profile matches
  at χ² p > 0.05, with **zero fitted parameters**. Plant: run the enumerator on a pipeline you built and confirm it is
  recovered as its own best match.
- *Q2:* the 19 % anomaly itself and the p = 0.037 non-flatness; both are measured, both are unexplained.
- *Q3:* bounded enumeration: stage-1 representation ∈ {rune index, Latin letter before transliteration, prime value,
  prime value mod 256, byte before mod 29, Gematria sum}, check ∈ {equality, equality mod k, adjacency}, stage-2
  reduction ∈ {mod 29, RAND_RANGE, lookup}; ≈ 10²–10³ pipelines.
- *Q4:* plaintext register panel-R51-14; spacing under both hypotheses (the "reset at word starts" family needs M3L);
  no key assumption beyond uniform keystream.
- *Q5:* if after the full enumeration no pipeline comes within 2× of the leak rate without a parameter, file the
  negative with the enumeration list and stop; do not add parameters.

**Lanes.** **F1 enumerator** · **F2 difference profile** (per pipeline, predicted lag-1 difference distribution vs the
d = 9 / d = 17 signature) · **F3 T7 check** (does any surviving pipeline also move T7 above 0.001? R51 says no literal one
does; record it) · **R1 red team** (is the 19 % an artefact of counting across separators? recompute with the
R48 straddle correction, 23/86).

**Do not re-run.** `R48-M1-LEAK-MECHANISM-CENSUS`, `R51-T1-T7-WORDDENSITY-LEAKFINGERPRINT` (the 17 encoders are listed in its `RESULTS.md`).

**What changes.** *Positive:* a named pipeline is a **constraint on the key generator** and goes to the top of Round 58's
construction list. *Negative:* "the leak needs a parameter or a reset" is filed as a bound; the reset-at-word-start
family inherits the prior.

---

### Round 56 — T7 with fewer parameters

**Question.** Among model classes that can produce T7 = 0.380 (alternating sessions, partial reset at 10–20 % of word
starts, generator state reset, hand-pad fatigue), which has the best description-length / marginal likelihood on the
86 doublet gaps, and does any predict something **outside** the doublet positions that a candidate key would have to
satisfy?

**Why now.** T7 is the only reproduced positive in either ledger and the one statistic no program reproduces
(`round51/PAPER.md` §5). C5b (Jben34) gave an instrument with power 0.855 for *one* alternative; its power under
differently-shaped structure is unmeasured. C22 found no alignment with page boundaries. Round 51 recorded a weak
partial-reset lead (runes 2750–4375, clears near 3139 and 3851) as a prediction. Nobody has compared the classes
on equal footing.

**Aiming Test.**
- *Q1:* a model-comparison table with each class's marginal likelihood (or MDL) on the 86 gaps, plus its measured
  power/false-win against each other class on sealed plants; plants: generate from each class, confirm the comparison
  recovers the generating class ≥ 0.80.
- *Q2:* T7 itself; `R44-W2B3-D01-FALSIFIER`; the C5b crossing (`R48-C5B-SESSION-DETECTOR`).
- *Q3:* bounded: four classes, ≤ 3 free parameters each; the detector machinery exists (`c5b_normalized_jben34.py`).
- *Q4:* filter law as in R48-M1; plaintext style ruled out as a cause (R51-T1 Q1, p ≤ 0.001); doublet positions as
  transcribed.
- *Q5:* if no class beats the constant-rate null by ≥ 3 nats after plants confirm the machinery, file "T7 not
  attributable at n = 86 to any ≤ 3-parameter class" and stop.

**Lanes.** **M1 class comparison** · **M2 prediction checker**: `t7_prediction_check.py` that takes a candidate key
module (same interface as `verify_solution.py --key-module`) and reports whether the implied filter state matches the
best class's prediction; this ships **regardless of M1's result** · **M3 page marks**: do the four rare red-mark
variants (pp. 36, 38, 49, 56; issue #33) or the heavy ghost-layer pages (22, 24–26, 32, 53, 55) fall at the model's
change points? Holm-corrected, pre-registered; this is a C22-style test with new boundary types · **R1 red team**.

**Do not re-run.** C22 in-house result (`challenges/c22/RESULTS.md`, 8 boundary types), `R45-T1`, the C5 broken gate.

**What changes.** *Positive:* the winning class goes into `PROBLEM.json` as the T7 model of record and every future
candidate key must pass `t7_prediction_check.py`. *Negative:* the bound is filed; `t7_prediction_check.py` still ships
with the partial-reset prediction as its only rule, labelled post-hoc.

---

### Round 57 — Re-adjudicate the conditional word-indexed rows

**Question.** For the seven rows Round 51 flagged as conditional on in-order spacing (R37-C1-U2 U2b, R37-C1-U3,
R38-C1 WORDNET/FREQRANK, R39-C1, R38-C2-G3, the R47-L2 rows, R41-C1-R14) plus the R44 7-gram row, what is the verdict
under letter-counted lengths and **both** spacing hypotheses, with an arrangement-aware decoder?

**Why now.** `round51/PAPER.md` §3: these rows have zero power if M3L's shuffle is true. R47-H2 showed an arrangement
beam recovers 78–88/100 at unknown key from a 65,536-key family, so the decoder limitation is closable. The rows
are bounded key families, which is the doctrine's preferred shape.

**Aiming Test.**
- *Q1:* each row's own plant set, letter-counted, planted under in-order and M3L spacing, recovered ≥ 0.80 by the
  arrangement-aware decoder *through the row's own glue*; only then the real run.
- *Q2:* the rows exist because their key families had cited priors (read each row's `prior` field).
- *Q3:* enumerable; sizes in each row's `coverage`.
- *Q4:* key spaces as the rows state; decoder = arrangement beam (R47-H2) + `beam_v3` keyskip; register panel-R51-14.
- *Q5:* if the arrangement decoder's plant recovery under M3L falls below 0.60 for a row, that row is filed
  "not re-adjudicable at measured power" rather than run.

**Lanes.** One lane per row group (**A1** R37 U2b/U3 · **A2** R38-C1 + R39-C1 · **A3** R38-C2-G3 + R47-L2 ·
**A4** R41-C1-R14 + R44 7-gram restatement) · **R1 red team** (sync check: did every lane write its SWEEPROW
language-agnostic statistics, doctrine R3? CI will refuse the ledger rows otherwise).

**Do not re-run.** The rows as originally run (in-order spacing, rune counts) are already measured; Round 57 adds
the second hypothesis, it does not repeat the first. Coordinate with C16 (#26, Carcey) where a family overlaps.

**What changes.** Either way the eight rows lose the `conditional` flag and gain a `spacing_hypotheses` field with a
verdict per hypothesis. A crosser is flagged-for-oracle.

---

### Round 58 — The construction axis at scale

**Question.** With one committed, C3-certified decoder that reads keyskip, V-NULL, V-DELETE, V-SILENT, V-BACK and the
C17 constructions (V-PRODUCT, V-PREFIX, V-INTERVAL), what is its measured power per construction × register, and do the
highest-prior bounded key families (Round 51-D1's 14.67 M-trial set: Cicada numeric streams incl. φ(p), LP1 keys and
keywords, hashed Cicada phrases, at all structural starts) still return nothing under every readable construction?

**Why now.** Every negative before Round 48 is conditional on *one* transition model (doctrine Q4 conditional 2).
Since then outside contributors crossed C9 (V-NULL, Luxia), C11 (V-DELETE / V-SILENT, Carcey), C13 (V-TWOLAYER
non-identifiable), C17 (three more constructions, RETSAM3301), and R47 found a one-backstep relation for V-BACK. The
pieces exist in `challenges/examples/`; nobody has unified them and re-run the high-prior families through them.

**Aiming Test.**
- *Q1:* plants per construction × register (panel-R51-14) at L = 240 with the correct key, recovered ≥ 0.80; the
  power table **is** the first deliverable and ships before any real decode.
- *Q2:* the families are the repo's highest-prior (`round51/D1-m3l-decoder/PREREG.md` lists them with citations).
- *Q3:* enumerable: 14.67 M trials × ≤ 7 constructions ≈ 10⁸ decodes; shardable by family × construction.
- *Q4:* key space = the D1 set; constructions = the seven named; register = panel-R51-14. V-TWOLAYER excluded as
  non-identifiable (C13).
- *Q5:* any construction whose plant power is < 0.60 at L = 240 is dropped from the real run and filed as a ceiling.

**Lanes.** **K1 decoder** (unify; pass `challenges/c3_decoder_gates.py` 7/7; freeze defaults) · **K2 power table** ·
**K3 sweep** (shards; SWEEPROW persisted) · **K4 bar** (matched nulls per construction; fixed bars are invalid at this N,
doctrine §4.4) · **R1 red team** (do the constructions' plants preserve the doublet law? a plant that breaks D = 86 ± is
not LP2-shaped).

**Do not re-run.** R51-D1 under plain keyskip (already negative at 14.67 M); C16 family 1 (R26-C, R37-U1 under V-DELETE /
V-SILENT, PR #27).

**Handoff contract.** The decoder lands under `challenges/examples/` with its C3 certificate; K3 results shard-wise in
`analysis/round58/K3/shards/`; one `ledger_row.json` per family × construction.

**What changes.** *Positive:* oracle. *Negative:* the single largest reduction of the Q4-conditional-2 caveat the ledger
has had; `MEASURED-CEILING.md` gains a construction column.

---

### Round 59 — Every mark on the page, as data

**Question.** If every non-rune mark in the 58 page scans (red diamonds and their dot counts, the two dot-flowers,
`$`-ornaments, the p53 red lines and arrow, the p15 grid, ghost-layer density, ornament bands, drop-caps) is
catalogued once, with page, pixel box and **nearest stream position**, does any mark class act as a selector or a
boundary for the rune stream at Holm-corrected p < 0.01?

**Why now.** Round 43's blind armada found that every NEW hypothesis the ledger had missed was a physical-page channel;
Round 44 opened it; issue #33 (Juno & Eugene) measured three artwork layers nobody had, and offered a full census.
OPEN-LANES Tier 3 still lists the `$` ornament, p53 and the digit/red-matrix census as open. The doctrine ranks
finite human-checkable objects first (R5). The census is worth having **even if every test is negative**, because data
corrections have been the highest-yield outside contributions here.

**Aiming Test.**
- *Q1:* for the selector reading, plant: a mark class placed at known positions must be recovered as a selector of a
  planted subsequence; for the boundary reading, re-use the C22 alignment test with the new boundary types.
- *Q2:* #33's measured constancy (left flower 3+2 on all 16 vine pages; 33/36 red marks identical, the 4 small
  variants on pp. 36, 38, 49, 56); P-8 haplography audit of the 86 doublet sites never written up.
- *Q3:* finite: ≈ 10² marks, ≤ 10 classes.
- *Q4:* image set = onion7 SHA-1-verified scans; stream positions per `data/PAGE-NUMBERING.md`; no key assumption.
- *Q5:* if the census cannot be reproduced by two independent readers to ≥ 95 % on 10 sample pages, stop and fix the
  protocol before testing anything.

**Lanes.** **P1 census** (the data artefact: `data/page-marks.json`, schema committed first, two readers) · **P2
selector tests** · **P3 boundary tests** (C22 machinery, + Round 56's change points if filed) · **P4 ghost composite**
(reproduce #33's stacked composite and per-page ink volume; publish the numbers) · **R1 red team** (reader agreement;
multiple-comparison accounting across all classes).

**Do not re-run.** R44 P1 red-ink and P2 p15 (closed form found, njloof #14), P3 punctuation spans; #33's negative
battery (listed in the issue).

**What changes.** *Positive:* a selector or boundary is a **key-schedule constraint** and feeds Rounds 56–58. *Negative:*
the census stands as a reusable artefact, Tier 3 of OPEN-LANES closes row by row, and the ledger gains one row per class.

---

### Round 60 — Transcription lineage independence

**Question.** What is the per-glyph-class canon error rate of the LP2 transcription, bounded from blind re-reads of
pages nobody has re-read, and does the one flagged candidate (gpos 9877, canon D, two readers M) go to canon or to
correction?

**Why now.** Every transcription traces to one 2017 root (OPEN-LANES Tier 2); C4 stands at **1/57** pages re-read;
R47 bounded O/A/AE ≤ 4.6 % and M/D ≤ 19.9 % from 27 glyphs, and left gpos 9877 flagged for the oracle. Three
transcription audits (A-01, A-02, A-05) have data on disk and no verdict (`PARKED.md` "Not parked, merely unfinished").
Vision models are the budget line most contributors have spare, and this is the round that spends it on something
every decode inherits.

**Aiming Test.**
- *Q1:* C4 protocol (`challenges/c4_transcription.py`): a blind reader (human or vision model, no canon shown) produces a
  full page; agreement is scored per glyph; plant: a page with 5 deliberately altered glyphs must be caught ≥ 4/5.
- *Q2:* the single-root risk and the measured M/D bound.
- *Q3:* finite: 57 pages × ~230 runes; 3 readers per page is ≈ 40 k glyph reads.
- *Q4:* image set as Round 59; reader models named with version; canon = `data/` transcription at the pinned commit.
- *Q5:* if inter-reader agreement on the first 5 pages is < 90 %, stop and fix prompting/cropping before scaling.

**Lanes.** **T1 re-reads** (claim pages on #18; ≥ 20 pages, 2 blind readers each) · **T2 9877** (third and fourth
blind readers on the window line; adjudicate per `HUMAN-ORACLE.md`) · **T3 A-01/A-02/A-05 write-ups** (the data exists;
produce verdicts and ledger rows) · **R1 red team** (are the readers independent of each other and of the canon? same
model family counts as one reader).

**Do not re-run.** R46 S2 template work, R47 S1/T2's 27 window-line glyphs (`round47/SYNTHESIS.md`), njloof's p51 match, `R50-L5-REDTEAM-CONSENSUS` glyph-width finding.

**What changes.** A per-class error-rate table in `data/TRANSCRIPTION-ERROR-BOUND.md` that `verify_solution.py`'s
documentation cites; any correction goes through the *Data correction* template with image evidence. C4's counter moves.

---

### Round 61 — Red team of 52–60, and the consolidated ceiling

**Question.** Of the headline claims filed by Rounds 52–60, which survive blind re-derivation from primary material plus
the lane folders alone, and what does `MEASURED-CEILING.md` say when rewritten from only the survivors?

**Why now.** Doctrine R6 and the Round 43 lesson: the most reliable findings came from auditing the project, and the two
terminal verdicts the repo published were both wrong. Nine rounds run by many hands need one round run against them.
This is also where C27's remaining gates (navigation, dead links, loose files) get closed, because a result nobody can
find is not a result.

**Aiming Test.**
- *Q1:* a FOUND-ERROR is a claim whose re-derivation disagrees with the filed number beyond its stated uncertainty, or a
  plant that the filed code misses; a NO-ERROR-FOUND is reported as such, never as "confirmed".
- *Q2:* the X1 record (R41, R42, R43) shows a non-zero error rate in every audited round.
- *Q3:* finite: the claims list is the union of the nine `SYNTHESIS.md` files.
- *Q4:* the auditors see primary data + lane folders, not `LEDGER.json` or the syntheses, until their report is filed
  (R43 F1 blind protocol, hygiene rules in its PREREG).
- *Q5:* none; this round runs to completion by design.

**Lanes.** **X1 blind re-derivation** (≥ 3 auditors, lenses assigned) · **X2 ledger consistency** (every new row
passes `validate_ledger.py`, counts regenerated, `PROBLEM.json` rebuilt) · **X3 ceiling rewrite** (`MEASURED-CEILING.md`,
`PAPER.md` §Where it stands, `AGENTS.md` §1 date and round) · **X4 one door** (C27 gates G0–G6) · **X5 next ten**
(this page, rewritten for Rounds 62–71 from what 52–60 found).

**What changes.** The repository's public statement of what is and is not known, dated and verifiable, and the next
roadmap.

---

## Dependency map

```
now:        52  53  59  60  56
             │                │
after 52:   54  55            │  (55 and 56 may also start now; 52 sharpens their spacing assumption)
             │
after 52:   57 ──► 58 (58 may start its decoder lane K1 at any time)
                        │
when ≥ 6 filed:        61
```

Rounds 53, 58-K3 and 60-T1 are **shardable**: several contributors can take shards of one round, S2-style
(`liber-primus/volunteer/`). Say so in the claim.

---

## How to claim and run a round

1. **Read** `AGENTS.md` §1, `CONTRIBUTING.md`, `liber-primus/ARMADA-DOCTRINE.md`, then the brief above. Then read
   every ledger row the brief names, including `not_covered`.
2. **Claim** by commenting on the round's `[armada]` issue (linked from the table at the top; one issue per round) with:
   your handle, the lanes you are taking (all, or a shard), where the work lives, your expected finish date, and the AI
   tools you will use. The coordinator pins the **round number** in reply; until then the number above is a forecast.
   A claim lapses after 21 days of silence; say so if you need longer.
3. **Run** in your fork. Each lane: `PREREG.md` (commit its sha256 in the claim thread before any output), plants
   through the lane's own glue, matched null, `RESULTS.md`, `results.json`, `ledger_row.json`; the round: `CAMPAIGN-PLAN.md`
   (copy the brief, add your changes as dated addenda), `SYNTHESIS.md` ≤ 1 page, the red-team lane's report. Write
   files only; the coordinator commits to `master`.
4. **Check** before you call it done: `python challenges/c28_armada_round.py --round NN` must print `CONTRACT COMPLETE`
   on your round folder; paste its output in the issue. It checks the contract below mechanically (lanes, PREREG hashes,
   red-team report, sound ledger rows, the must-ship artefact), not the science.
5. **Hand back** one PR titled `Round NN: <title> (claimed by <handle>)`. CI runs `tests/validate.py`,
   `validate_ledger.py` and the C27 shape checker. The coordinator runs its own X1 pass on your claims before any
   ledger row flips, and credits you in the row, the commit and `docs/HISTORY.md`.
6. **Crossers** go to the oracle (`HUMAN-ORACLE.md`), never into a PR as a verdict. **Bounds**, not verdicts, in prose.

Budget guidance, honestly: a round here is two or three multi-agent sessions and a laptop's weekend of CPU, except
53-G2 and 58-K3, which want donated cores. If you have spare agent budget this season and want a target that is
aimed, bounded and credited, this is the page.

---

## Changelog

- 2026-12-27 — page created after Round 51; Rounds 52–61 forecast; `[armada]` issues #82–#91 opened; registered as challenges C28–C37 in `CHALLENGES.md` with `challenges/c28_armada_round.py` as the done-checker.
- 2026-12-27 (later) — first claims: Round 53 pinned (lane G3, branchjosh-arch, PREREG sha256 `A1EEB311…` at `9fa0af9`); Round 59 pinned (lane P1, JunoAndEugene); Round 60 pinned (lane T1 pages 20–24, branchjosh-arch). Pinned numbers are no longer forecasts.
- 2026-12-29 — Round 56 pinned (lanes M1 and M2, hhall15, M1 PREREG sha256 `c67b6d06…`); Round 60 T1 pages 14–18 claimed (hhall15, PREREG sha256 `ebe8ad2c…`). Two sealed altered-page images for the Round 60 plant check added in `challenges/c36/`.
