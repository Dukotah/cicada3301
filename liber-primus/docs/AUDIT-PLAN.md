# Audit plan: one queue, re-ranked after every audit

This file is the single place where incoming audits land. Every audit is decomposed into items, each item is checked
against the ledger before it is accepted, and the queue is re-sorted by impact after each new audit. The ledger stays the
source of truth for *what is established*; this file holds *what to do next, and why that order*.

## How the file is maintained

1. An audit arrives. It gets a dated entry in the log at the bottom.
2. Each finding becomes an item with a disposition: `accepted`, `already closed — id`, `rejected — with the measurement
   that rejects it`, or `accepted, needs a measurement first`.
   A figure has to carry its claim id. A number without an id is `unverified` by default, and the audit carries the id,
   not the reader.
3. Accepted items enter the queue with an impact class, a cost and the id they would produce.
4. The queue is re-sorted by impact, then by cost. The log records the move.
5. Nothing is deleted. A rejected finding stays with the number that rejects it, because the same finding arrives again
   from the next reader.

## Impact classes

| class | meaning |
|---|---|
| **I1 decrypt** | could yield body plaintext or a named key. Nothing outranks this. |
| **I2 reach** | opens a space that has never been read: a length, a mechanism, an alphabet. |
| **I3 instrument** | changes what existing negatives are worth: calibration, null, decoder exactness, power. |
| **I4 legibility** | makes the state reproducible for a reader or an outside auditor. |

## Status block (the audit's open questions, answered from the checkpoints)

| question | answer at 23:05Z |
|---|---|
| Corpus reads in flight | sixteen 23/56, seventeen 29/56, eighteen queued behind seventeen — all on the batched climb at 1024 restarts, per block, resumable |
| Library door | 22/56 pages on the repair-aware stream decode |
| Generator grid | 515 of 606 cells; frozen snapshot of 457 cells is what the claim pins, the live file is ahead of it |
| Noise ceilings 16–18 | landed: page 65 block/shuffle −11.7281/−11.5584, −11.6025/−11.6259, −11.4333/−11.4028; page 48 −12.5487/−12.4806, −12.4771/−12.3119, −12.4589/−12.4309 |
| Is the −12.0 bar used at 17/18 | no: it is retired there (`K-INST-176`), the per-block shuffle is the whole test |
| Beaufort | read 56/56, negative, and demoted to a coverage check rather than a second result (`K-INST-175`) |
| Duplicate L16 read | found and killed: the old slow driver had started alongside the cheap one, doubling a core for the same rows |
| Marsaglia CDROM | still named, still unviewed — parked, see row 12 |
| Retention dispersion | still open (`K-INST-142`), now row 9 |

## The live queue

| rank | item | class | cost | status | id / evidence |
|---|---|---|---|---|---|
| 1 | Generator grid to 606 cells, then the library door to 56 pages: the only lanes where a positive is possible without a new idea | I1 | running | grid 515/606, library 27/56 | `lane_520_families.py`, `lane_529_texts_fast.py`, `K-INST-149` |
| 2 | Corpus at sixteen, seventeen, eighteen, every block judged against its own searched shuffle | I1 | running | 23/56, 31/56, queued | `lane_534_corpus_batch.py`, `K-INST-172`, `K-INST-176` |
| 3 | Cross-page phase continuity: the solved pair shows the stream crossing the page break with no restart, and the per-page search is blind to a key that continues through it | I1 | days | open; first step is the joint run on two blocks with the phase marginalised | `K-COR-82`, `K-OPEN-19` |
| 4 | The redraw reading of the same suppression: the retention number cannot tell "advance the key" from "redraw the colliding rune", the settled map describes redraw while every search here is built on advance, and the two decoders differ on the ~2.8 % of positions that are erasures under one and recoverable under the other | I1 | hours to build, hours to read | open; the negatives survive either way (0.04 nat), a positive would not | `K-COR-20`, `K-STR-09`, `K-INST-132` |
| 5 | The vendored C9 V-NULL reader over the 56 blocks: the complementary mechanism, 0.88–0.95 recovery, 0.00 wrong-key false positives, never pointed at the book | I2 | hours | open | `K-INST-153`, `challenges/examples/c9_vnull_luxia.py` |
| 6 | Re-screen the stored candidates with the 0.62 recognizer: 142 near-miss, 56 twelve-rune and the library outputs were all closed by a 0.41-power instrument | I2 | under an hour | open, verified not done | `K-INST-152`, `K-INST-154`, `K-INST-127` |
| 7 | Per-page construction: the solved pages are five different ciphers, so "one mechanism for 56 blocks" is an assumption the book contradicts, and page-structure doors (vision, layout, initials) outrank another stream sweep | I2 | days | open; merges with the vision pass | `K-STAT-16`, `K-COR-40`, `K-OPEN-07` |
| 8 | Per-position sign switching: 14.jpg reads with `c = p − v(key)`, so a sign that flips at an interrupter is a shape the book already uses | I1 | hours | open | `K-INST-175`, `K-INST-108` |
| 9 | Register-aware objective: nothing here has ever been scored by one, so a body that is not prose is invisible to every negative | I2 | hours for the first screen | open | `K-OPEN-21`, `K-INST-22` |
| 10 | Reach nineteen and beyond on the cheaper climb | I2 | hours per length | open | `K-INST-171`, `K-INST-172` |
| 11 | Regenerate `FINDINGS-FOR-SOLVERS.md` from the ledger: it still says "information-theoretically unsolvable" and "periodic 1–40 closed", which is the pre-repair frame and tells an outside solver not to look | I4 | minutes | open, verified stale | `K-EX-18` (revoked), `K-STAT-16` |
| 12 | Sealed pre-registration per running lane and `gate_decode.py --self-test` as a CI step | I3 | under an hour | open | `K-INST-159`, `ci.yml` |
| 13 | Re-price the *enumeration* at seven runes with a faster screen — not a read, the read exists | I2 | hours to price | open | `K-OPEN-22`, `K-INST-110` |
| 14 | Transcription and OCR: automatic glyph counting does not calibrate, so any prior taken from printed doublets carries an unmeasured channel term | I3 | days | open | `K-OPEN-14`, `K-COR-86` |
| 15 | Hygiene: ~21 open lanes carry no `reopens_if`, which is not a soundness problem (unsound negatives stay at 0) but is the field a future reader needs | I4 | hours | open | `validate_ledger.py` |
| 16 | Map hygiene: `LP2-KNOWN-MAP.md` describes the narrative up to the early lanes while the ledger is at 726 records | I4 | hours | open | this file |

Dropped from the queue by this audit: **retention dispersion** (rank 9 last revision). There is no dispersion to explain —
the 301.1 was the test's reference, not the book's, and against the suppressed rate the same counts give 61.2 on 55
(`K-INST-178`). The item is deleted rather than re-ranked, and the direction it was pointing at (a per-block prior, EXP-526)
is closed with it.

Retired, with the id that retires them: the payload as the AN END keystream (`K-INST-135`), as an elementary stream
(`K-EX-25`), as a modulus (`K-EX-27`); the sign gap as a corpus read (`K-INST-175`); lengths 10–15 as periodic space
(`K-INST-173`); the fixed bar at 16+ (`K-INST-176`).

## Log

### 2026-12-13 — maintainer thread on the crossed challenges
Four instrument findings: a screen whose escalation trigger was unreachable because the score is a negative log-probability;
a lane that resolved its key stream through the English baseline and so ran on the Bible; a sieve by trial division where a
bytearray is interchangeable; and a claimed 343,896-state cycle that Brent's shows is minimal, the larger figure being a
first-collision step. All four are I3 and this tree carries the same class: `K-INST-147` (the repair decoder made exact),
`K-INST-170` (the returned path does attain its reported maximum, checked against an independently written DP and against
exhaustive enumeration), `K-INST-152`/`K-INST-153` (upstream readers re-measured here, not taken on trust). The request for
one `[result]` per claim is adopted as the shape of every ledger claim. Queue effect: none — I3 cannot outrank I1.

### 2026-12-13 — review of the campaign's own negatives (register, nulls, construction)
Five findings: the register blind spot; the null must be mechanism-matched; the deletion sweep may test a construction the
fork rejected; retention has an unmeasured channel term; T7 needs one statistic and one null declared in advance.
Disposition: the null question produced `K-INST-174`, `K-INST-176`, `K-INST-177` — the search's own ceiling rises with the
key length, a shuffle clears the registered bar at 16/17/18, and the closest block sits at the noise floor at all nine
lengths (−0.09 mean excess). Register is row 7; the retention channel term is row 13; T7 sits behind rows 1–3.

### 2026-12-13 — full session review (three days, twelve insights) — triaged item by item

| audit item | disposition |
|---|---|
| 1. Grid and library are the only lanes with non-zero decrypt probability; finish them before new ideas | **accepted**, row 1. It is already the case, and the review is right that everything else measures the instrument |
| 2. Run the C9 V-NULL reader over the 56 blocks (hours) | **accepted**, row 4. Verified: vendored, measured, never pointed at the book |
| 3. Re-screen the stored candidates with the 0.62 recognizer | **accepted**, row 5, and verified not done: `K-INST-152` reproduced the 0.621 recognizer and `K-INST-154` built the page screen at that power, but no claim re-screens the 142 stored candidates with it |
| 4. Do not record any 17/18 negative without a per-block shuffle and a length-matched ceiling | **already closed before the audit arrived** — `K-INST-176`, `K-INST-177`, and the ceilings are in the status block above. The audit was written against a commit where they were still in flight |
| 5. Length seven is uncovered and cheap now (29⁷ = 17.2 bn, old price 12.4 h a page) | **rejected as a coverage gap**: the corpus *is* read at seven and eight with the complete mechanism (`K-INST-110`: per window −13.413 to −12.741 at seven, −13.394 to −12.723 at eight, plants whole at both, shuffle excesses +0.112 to −0.034) and at nine (`K-INST-115`). What is missing is the *enumeration* of 29⁷ keys, which is a different object, and the cheaper climb does not buy enumeration — it buys reach per minute. The surviving part is a re-price of the enumeration with a faster screen, which is row 11 |
| 6. Turn the gate into a mechanism: CI step plus a no-negative-without-plant rule | **partly accepted**, row 10. `ci.yml` already gates planted-signal recovery for the front-door gates, but `gate_decode.py` itself is not a CI step, and no rule requires a plant in the same commit as a negative |
| 7. Retention dispersion: layout or generator? | **accepted**, row 9 |
| 8. Beaufort is not a second result; the real sign question is per-position switching | **accepted**, row 6, and it agrees with our own demotion (`K-INST-175`). The frame it adds is new: the book already uses per-page sign conventions on the solved pages, so a sign that flips at an interrupter is a shape to enumerate, not a curiosity |
| 9. Cross-page phase continuity: the middle case (key continues with a repair-shifted phase across some boundaries) | **accepted**, row 3, and it is the highest-value structural item on the list because the per-page search is blind to it by construction |
| 10. Vision doors are where computation has no door | **accepted**, row 12, parked as `handoff/PARKED.md` already frames it |
| 11. Sealed sha256 pre-registration per in-flight run | **accepted**, row 10. Our bar discipline exists (`K-INST-165`) but the criterion for 16–18 was sharpened after two of those runs had started; sealing the rule before opening the result is the fix |
| 12. No new corpus statistics without proving it is not a rerun of a closed one | **accepted as a rule**, and it is already the shape of the daily work: every negative carries its instrument's power |

Queue effect: rows 3, 5, 6 and 7 are new entries from this audit; 4 and 9 are new entries from the two earlier reviews.
The order changed where the audit's own argument holds — the grid and the library move to the top because they are the only
places a positive can appear, and the cross-page continuity run enters above the C9 campaign because it is I1 and the C9
campaign is I2. Item 5 of the audit would have entered at rank 2; it is rejected and replaced by the narrower enumeration
re-price at rank 11, which is where the *actual* gap sits.

### 2026-12-13 — second review, with the retention chi-square recomputed independently

This is the first audit that came with a number rather than a reading, so it was checked before it was accepted: the
chi-square was recomputed from `lane_509_doublets.json` in this tree, not taken from the review.

| audit item | disposition |
|---|---|
| §2 the retention overdispersion is an artifact of testing suppressed counts against the unsuppressed rate | **accepted, verified, fixed.** My recomputation: 301.1 on 55 dof against `pairs/29`; 61.2 on 55 against the pooled suppressed rate, p = 0.264, Poisson dispersion 1.096, 13 zero-doublet blocks against 11.6 expected. `lane_518` now computes both and reports the homogeneity figure as the test; `K-INST-178` supersedes `K-INST-142`; the pre-fix artifact is frozen beside it as `lane_518_retention_pre_nullchoice_fix.*`. The queue item "retention dispersion" is deleted, not re-ranked |
| §2 the same defect was already named at the word level (K-STAT-25) and recurred at the block level | **accepted as the real lesson.** The lint (`analysis/null_choice_lint.py`) is in the tree with a self-test — and with its precision measured: on 898 files it flags four, and on reading all four none is the defect (a docstring, a uniformity test that excludes the diagonal, a matched null, and a test that conditions on the doublet count). Precision zero, recorded in `EXP-535-LINTPRECISION`, so it is used as a prompt and not as a detector |
| §3(a) the retention number cannot distinguish advance-the-key from redraw-the-rune, and the searches bet on advance while the settled map describes redraw | **accepted**, new rank 4. This is the sharpest item in the review: our negatives survive either reading (0.04 nat), but a positive would only appear in the decoder that matches the book |
| §3(b) C9 V-NULL is the most valuable unrun instrument | **accepted**, rank 5 — it was already rank 4 last revision and moves down one place only because the redraw item is sharper |
| §3(c) the book is an anthology; "one mechanism for 56 blocks" is an assumption the solved pages contradict | **accepted**, new rank 7, merged with the vision pass: page-structure doors outrank another stream sweep |
| §3(d) marginal value of another rune-stream sweep is ~0; the open doors are not search doors | **accepted**, and it is the same conclusion our own `K-INST-174`/`K-INST-176` reached from the other side |
| §4 `FINDINGS-FOR-SOLVERS.md` is stale and tells outside solvers not to look | **accepted**, rank 11, verified: it still carries the pre-repair frame while `K-EX-18` is revoked |
| §4 ~21 open lanes without `reopens_if` | **accepted**, rank 15. Hygiene, not soundness — unsound negatives stay at 0 |
| §5 ranking | **accepted with one change**: the fix to lane 518 was done in the same session rather than first in the queue, because it took minutes |

Queue effect: one item deleted (retention dispersion — there is nothing to explain), two added (redraw, per-page
construction), one promoted (the stale solver doc, because a document that tells a solver not to look is a cost paid by
every future reader), and the order otherwise unchanged. Ranks 1–2 stay where they are: both are running and both are the
only places a positive can appear without a new idea.

### 2026-12-13 — third review (agent summary of the three days) — figures checked against the ledger one by one

This one restates numbers rather than recomputing them, so each was looked up. The rule this adds to the intake protocol,
and the reason it is being added now: **a figure with no claim id is unverified by default**, and it is the audit's job to
carry the id, not the reader's job to hunt for it.

| audit claim | disposition |
|---|---|
| retention 0.1965, 88 doubles in 12 985 pairs, repair keeps the plaintext | **correct, already recorded** — `K-STAT-23`, `K-INST-132` |
| "overdispersion in retention: per-block 0.107 to 0.691, chi-square 301.1 on 55 dof (5.47 per dof), so each block has its own fingerprint and every sweep must compare a block with its own null" | **rejected — refuted the same day** (`K-INST-178`): the 301.1 is the test's reference, not the book's. Against the pooled suppressed rate the same counts give 61.2 on 55, p = 0.264, dispersion 1.096. There is no fingerprint to exploit. This is the first regression of a correction inside the same day, which is exactly why the log keeps rejected findings instead of deleting them |
| length table: "6 closed, hit 1.00, 95 s; 8 closed, 178 s; 12 closed, 447 s" | **misattributed.** `K-INST-143` records those as the *plant recovery* times of the ladder — thirty-odd restarts on a fixture — not as closures of the corpus at those lengths. Six and eight are closed by exhaustive enumeration, twelve by the 56-block read (`K-INST-173`) |
| "rotation ambiguity: at length 12 the key comes back up to a cyclic shift, so text recovery is 0.842 for the correct key" | **unverified, and contradicted where it can be checked**: `K-INST-143` records the twelve-rune plant coming back *exactly*, hit 1.00, with no rotation qualification, and every hit in this map is measured as the best cyclic alignment (`hit_of`). No record in the tree reads 0.842 |
| clock block: "1 578 240 minutes of 2011–2015 scanned, best z = +5.17 on drand48, decaying to +0.51 with length, so closed" | **plausible but uncited.** No ledger claim carries 5.17 or 1 578 240; the authored-clock family is recorded under different wording and the per-family coverage is in `K-GEN-01`–`K-GEN-06`. Marked unverified: the conclusion (closed) agrees with the ledger, the number does not appear in it |
| C screen: "179 930 keys/s single-thread, 1 205 876 on twelve threads, 29^6 in eight minutes, 6.7×" | **plausible, uncited.** `analysis/cscreen.py` exists and its own docstring claims two orders over the Python statistic; logs contain 179 904 and 179 968 keys/s. Nothing in the ledger carries the figure, so it stays a log number until a claim pins it |
| "length scaling is linear, not cubic; 20+ needs distributed computing" | **unestablished, and the current instrument says something else.** Measured today on the batched climb at 1024 restarts, a block costs 89 s at sixteen, 95 s at seventeen, 84 s at eighteen — flat in that range because the cost lives in the restart count, not the table. What actually scales is the number of restarts needed for reach (`K-INST-162`: 256 restarts gives hit 0.19 at sixteen where 1024 gives 1.00), so the planning rule is "restarts × length", not an exponent |
| coincidence screening is dead under repair | **correct, already recorded** — `K-INST-140` |
| the `phi == v` trap | **correct, already recorded** — `K-INST-171` |
| matched null should be the baseline | **correct, already the practice** — `K-INST-141`; the motion is recorded in `K-INST-174`/`K-INST-176` |
| "library sweep outranks the generator grid because the grid is only confirmatory" | **accepted as a tie-break, not as a reordering.** It contradicts the previous audit, which put the grid first for the opposite reason. Both are running and the order between them is set by throughput, so the tie-break is: whatever is already running finishes first. Library is at 27 of 56, the grid is paused at 515 of 606 |
| ledger statistics "704 records, 405 claims, 299 experiments" | **stale by the time it was written**: 726 records, 416 claims, 310 experiments, check clean |

Queue effect: no additions, no deletions, no reordering. One item's *reason* changed — the per-block prior is closed rather
than pending — and the intake protocol gained the citation rule above.
