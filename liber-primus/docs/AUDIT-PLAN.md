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
| Corpus reads in flight | sixteen 38/54, seventeen 43/54, eighteen queued behind seventeen — all on the batched climb at 1024 restarts, per block, resumable |
| Library door | 27/54 pages on the repair-aware stream decode |
| Generator grid | **648 cells — complete**: 54 blocks x 6 families x 2 stream variants. drand48's missing 25 cells were read this turn (all null), which closes the count that had been reported as 410, then 515, then 623 in three commits while describing three different sets (`K-INST-187`). The closest cell over the whole grid is 31/java/redraw, 1.9905 nats below its own plant; the plant-recovery band is 0.9587 to 1.0000, and six cells sit under the lane's own 0.99 refuse rule (page 48's redraw column in five families at 0.9587, page 22's mt19937 redraw at 0.9898) |
| Is index 0 the right slice under a continuous stream | the power half is settled (`K-INST-179`): 12 of 12 plants at offsets 0–28 recover at ≥ 0.9958, so an index-0 plant does certify its decoder. The coverage half is settled for three blocks and two families (`K-INST-180`): offset freedom gains +0.0141 to +0.1855 while a known-wrong stream gains +0.0556 to +0.1410 over the same offsets. Extending it to the whole branch is row 1 |
| Are the 86 doublets 86 key equations | no (`K-INST-181`): at a surviving doublet the key runes are equal at 0 of 5, 0 of 7, 1 of 54 and 0 of 1 plants, because the cursor advances per written rune. No cheap screen exists at the doublets, which is why the public-pad branch has to be enumerated (row 7) |
| Phantom citation | `lane_520` justified its per-page read with `K-INST-215`, which does not exist (the highest `K-INST` is 178), and paraphrased it as the opposite of `K-STAT-19`. Corrected in place (`K-INST-183`); an absent cited id is now an intake defect and gets a lint (row 9) |

| V-NULL read on the corpus | **run and null**: 648 cells (54 blocks x 6 families x seeds 0-5 x 2 signs), best score -6.4037 against a pooled plant bar of -4.84, median gap 2.1338, minimum 1.5650, and the reader's own null branch firing in six cells at 3-11 nulls (`K-INST-190`). Bounded rather than established because the plant bar is pooled while the closest cells are the five shortest blocks — the per-block plant column is row 5. The class this turned out to cover is narrower than four intakes assumed: the reader's filter ties every null to the repeat condition, so free-skip insertion is outside its model and measures 0.04-0.45 recovery on its own plants (`K-INST-188`) || `519b` versus `519d` | settled this turn and it was a stale artifact, not an ambiguity: regenerated on the current decoder, the diagnostic recovers 1.0000 on all four fixtures with the planted repair sets, no wrong position, and found-score equal to true-score (`K-INST-186`). The stored 0.9917/0.9292/0.9780/0.9708 and the wrong run at 181-186 belong to the decoder revision before the two fixes of `K-INST-147`/`K-INST-148` |

| Continuous offset read | **run and null** (`K-INST-192`): cumulative offsets 0, 262, 528, 729, 946 … 12 899, four families, seeds 0-5, two modes, 432 cells, every one null. Page mode's minimum gap 2.1672 against continuous mode's 2.2099, so continuity is not merely unread — it is indistinguishable from the per-page reading, which removes the argument that a per-page search is structurally blind to it |
| Retention power | **measured, and it bounds the coin claim** (`K-INST-191`): on the book's own 56 block sizes, detection of page-to-page scatter is 0.8 % at 0.05, 13.3 % at 0.10, 60.1 % at 0.15. `K-STAT-23` is therefore demoted to **bounded** — one global *mean* stands, page-invariance is not supported by these counts || Noise ceilings 16–18 | landed: page 65 block/shuffle −11.7281/−11.5584, −11.6025/−11.6259, −11.4333/−11.4028; page 48 −12.5487/−12.4806, −12.4771/−12.3119, −12.4589/−12.4309 |

| Corpus seed list | **built and read** (`K-INST-193`, `K-INST-196`): 89 corpus-evidenced seeds (55 PGP signature timestamps in unix seconds, 34 file sha256 prefixes) plus 3 explicitly labelled priors, each entry carrying provenance, evidence class and reading assumption. First read null: 3960 cells over all six families and both variants on six blocks, closest 19/py27/raw at 2.1892 nats below its plant — the same distance arbitrary seeds 0-5 gave |

| Joint cursor over the body | **readable after a decoder fix, and the earlier verdict was wrong**: the gate recovers a 12 899-rune plant at 1.0000 with 371 of 371 plants found once the backtrace packs the repair count in 24 bits instead of 8 (`K-INST-200`, `K-INST-201`). `K-INST-198` is superseded — the 'no power at body length' reading was a silent overflow, not an information-theoretic limit, and it is kept in the ledger as the shape of that mistake |
| Catalogue fully spent at six blocks | 89 corpus-evidenced seeds x 6 families x 2 variants x 6 blocks = 6408 cells, zero hits, closest 19/py27/raw at 2.1892 nats below its plant — the same cell as when only the 55 timestamps were spent, so the 34 hash prefixes added nothing (`K-INST-199`) || Six-rune space under the exact mechanism | **closed at one block, independently of the climb.** Page 16's own pool, key repeated so the key is periodic and the mechanism exact: gate recovery 1.0000 with all 8 planted repairs found, best candidate is the pool's own winner `[5, 4, 11, 0, 18, 26]` at −13.5474 against a plant of −11.3602, gap 2.1872 nats over the best 300 (`K-INST-194`) || Is the −12.0 bar used at 17/18 | no: it is retired there (`K-INST-176`), the per-block shuffle is the whole test |
| Beaufort | read 56/56, negative, and demoted to a coverage check rather than a second result (`K-INST-175`) |
| Duplicate L16 read | found and killed: the old slow driver had started alongside the cheap one, doubling a core for the same rows |
| Marsaglia CDROM | still named, still unviewed — parked, see row 12 |
| Retention dispersion | still open (`K-INST-142`), now row 9 |

## The live queue

| rank | item | class | cost | status | id / evidence |
|---|---|---|---|---|---|
| A | **Settle the mechanism question before spending anything else on it, because it is the premise every decoder here rests on** — and the premise has just lost its only evidence. The two pages whose cipher is exactly reconstructable (03 under periodic DIVINITY, 14 under FIRFUMFERENFE, both 209/209 and 134/134 with no repair possible) carry 4 doubles in 343 pairs: retention 0.338 against the 1/29 null the branch is measured against, while the body carries 0.202, and the two rates are indistinguishable at exact one-sided p = 0.311. Page 14 alone sits at 0.216, which *is* the body's 0.1965 on a page no filter touched. So the deficit is not a fingerprint of a mechanism — it is what additive enciphering of this book's transliterated prose does. This is a rank-A item and not a footnote because it inverts the search order: an iid keystream predicts 3.44-3.49 % and is excluded by the ciphertext's own doublet count without any key, while the decoder that assumes repairs has a free parameter that can manufacture near-misses. The concrete work is (i) re-run the periodic and library reads with `max_repairs=0` and compare — a candidate that only recovers when repairs are free is not a candidate; (ii) add the doublet-rate check to `gate_decode.py` so any new family states its predicted rate beside its score | I1, premise | hours | open — **new, and it reorders the queue** | `K-INST-202`, `K-INST-203`, `EXP-545-DOUBLET-FINGERPRINT`, `K-STAT-23` |
| 1 | Continuity, readable again and now priced: the joint-cursor read **is exact** once the decoder's backtrace packing was widened — a 12 899-rune plant with 371 repairs returns 1.0000 with all 371 found in 126 s (`K-INST-201`, superseding `K-INST-198`, which had concluded 'no power at this length' from what turned out to be an eight-bit overflow, `K-INST-200`). So the remaining work is a pass, not a build: 126 s per family-seed cell, about two hours for six families × six seeds, then the same 29-offset question asked with one cursor instead of a fixed offset | I1 | ~2 h of CPU, resumable, one cell at a time | read: **null on 4 of 6 cells** — per window -13.8413/-13.8495/-13.8470/-13.8460 with 118-157 repairs placed, all 2.7786-2.7868 nats below a plant the same instrument recovers at 1.0000 (371 of 371 repairs, 126 s), so the gap is not the instrument. glibc seeds 1-2 still queued | `K-INST-205`, `EXP-543-READ`, `K-INST-201`, `K-INST-200` |
| 2 | Corpus at sixteen, seventeen, eighteen, every block judged against its own searched shuffle | I1 | running | 17 complete 56/56; 18 at 34/54 | `lane_534_corpus_batch.py`, `K-INST-172`, `K-INST-176` |
| 3 | The library door to 54 pages: a running key is the one place a positive is possible without a new idea | I1 | running | 37/54 | `lane_529_texts_fast.py`, `K-INST-149` |
| 4 | Per-position sign switching: 14.jpg reads with `c = p − v(key)`, so a sign that flips at an interrupter is a shape the book already uses, and no search here has ever enumerated it — it moves up because the seed and mechanism rows have each just returned a null at a known distance | I1 | hours | open | `K-INST-175`, `K-INST-108` |
| 5 | The C9 residual, and it is a power question rather than a key question: the corpus read used a pooled plant bar over 120-240 runes while its six closest cells are the five shortest blocks (85-159 runes), and at 240 the reader already prefers a spurious null on a rigid plant (`K-INST-189`). A per-block, length-matched plant column would make the negative unconditional instead of bounded | I3 | hours | open | `K-INST-189`, `K-INST-190` |
| 6 | What is left of the 0.62 re-screen: the 56 blocks are already covered (`K-INST-154`, `K-INST-185`), and the hundred forty-two stored candidates cannot be re-screened because lane 507 stored verdicts without keys. Either regenerate them from lane 489 or drop the row — but do not count the row as coverage while it says neither | I2 | hours of regeneration | residual, verified | `K-INST-185`, `K-INST-154` |
| 7 | The public-pad branch, reopened under repair — and it cannot be screened: with no key constraint at the doublets (`K-INST-181`) it is enumeration of 14.5 bn offsets × a repair-aware decode. Parked until a screen exists, and named here so it is not "reopened" by wish | I2 | blocked on an instrument | parked | `K-INST-181`, `K-OPEN-01` |
| 8 | Cited-id lint: every `K-*-NNN` written in a `.py` or `.md` exists in the ledger. `K-INST-215` did work in this tree — it made a per-page search look derived from a measurement — and a one-screen grep would have caught it | I4, defect-preventing | minutes | open | `K-INST-183` |
| 9 | Fresh-clone reproducibility: `data/kjv.txt` is gitignored while fifteen scripts read it, and `fetch_sources.py` does not fetch it, so a clean checkout dies on any screen that calls `pscreen.mixture()` | I4 | minutes | open, verified | intake 4 §3.7 |
| 10 | A repair prior that differs at word-initial positions. The existing measurement excludes an *elevated* boundary retention at 6σ (6 observed against 50.3 predicted by a doubling), so the audit's 2× worry is answered in that direction; what is not excluded is a further *halving* at junctions (12.6 predicted against 6 observed, 1.9σ) | I3 | hours | open, power named | `K-COR-68` |
| 11 | Per-page construction: the solved pages are five different ciphers, so "one mechanism for 56 blocks" is an assumption the book contradicts, and page-structure doors (vision, layout, initials) outrank another stream sweep | I2 | days | open; merges with the vision pass | `K-STAT-16`, `K-COR-40`, `K-OPEN-07` |
| 12 | The rest of the catalogue over the other 48 blocks: 89 corpus seeds x 12 family-variant pairs x 48 blocks is about a day, resumable — **demoted on evidence**, because six blocks gave 2.1892 nats and the 34 hash-prefix seeds moved the closest cell not at all (`K-INST-199`). Worth finishing for completeness of the coverage matrix, not for expected decrypt value | I2 | a day of CPU | open; 6 of 54 blocks | `K-INST-193`, `K-INST-199` |
| 13 | Register-aware objective: nothing here has ever been scored by one, so a body that is not prose is invisible to every negative | I2 | hours for the first screen | open | `K-OPEN-21`, `K-INST-22` |
| 14 | Reach nineteen and beyond on the cheaper climb | I2 | hours per length | open | `K-INST-171`, `K-INST-172` |
| 15 | Regenerate `FINDINGS-FOR-SOLVERS.md` from the ledger: it still says "information-theoretically unsolvable" and "periodic 1–40 closed", which is the pre-repair frame and tells an outside solver not to look | I4 | minutes | open, verified stale | `K-EX-18` (revoked), `K-STAT-16` |
| 16 | Sealed pre-registration per running lane, `gate_decode.py --self-test` as a CI step, and `map_ledger.py check` in CI — the check is clean at 742 records, but nothing gates it, so it cannot stay clean by itself. Same row carries the rule `K-INST-186` bought: a decoder change regenerates every artifact that quotes it in the same commit, because two files telling different stories about the same fixtures look like a contradiction and are only an age gap | I3 | under an hour | open | `K-INST-159`, `ci.yml` |
| 17 | Retention homogeneity stratified by page length, which is the residue of intake 4 §3.3 after the pooled test: the pooled χ² is 61.2 on 55 (p = 0.264), so anything left has to survive stratification to count | I3 | 20 minutes | open | `K-INST-178` |
| 18 | Re-price the *enumeration* at seven runes with a faster screen — not a read, the read exists | I2 | hours to price | open | `K-OPEN-22`, `K-INST-110` |
| 19 | Transcription and OCR: automatic glyph counting does not calibrate, so any prior taken from printed doublets carries an unmeasured channel term | I3 | days | open | `K-OPEN-14`, `K-COR-86` |
| 20 | Hygiene: ~21 open lanes carry no `reopens_if`, which is not a soundness problem (unsound negatives stay at 0) but is the field a future reader needs | I4 | hours | open | `validate_ledger.py` |
| 21 | Artifacts must carry the object they judged, not only the verdict — now with three witnesses: lane 507's verdicts without keys (`K-INST-185`), lane 417's candidate indices without runes (`K-INST-195`, recovered big-endian from the artifact's own winner key in four lines), and the stale diagnostic of `K-INST-186`. Make it a rule for new lanes and a field in the coverage matrix | I4 | hours | open | `K-INST-185`, `K-INST-195`, `K-INST-186` |
| 22 | Map hygiene: `LP2-KNOWN-MAP.md` describes the narrative up to the early lanes while the ledger is at 742 records | I4 | hours | open | this file |
| 23 | Four mandatory fields on every record, so a negative states its own border: `generator_model`, `adjudicator_register` (what kind of text the check can see), `power_envelope`, and `reopens_if` (the field the 18 open lanes are still missing). `reopens_if` exists as a schema field and is simply unpopulated | I4 | hours | open | intake 5 §3.3, `validate_ledger.py` |
| 24 | `HYPOTHESES-RU.md` is hand-kept while `HYPOTHESES.md` is generated from the ledger on every run (272 KB against 12 KB), so the Russian summary drifts silently and is the file a Russian reader opens first. Either generate it or stamp it with the ledger revision it describes | I4 | hours | open, verified | intake 5 §3.2 |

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

### 2026-12-13 — fourth review (outside audit: continuity, public pad, "86 doublet equations") — triaged item by item

This one opens with a claim the other reviews did not make: that the tree contradicts itself about where a page starts
in its key stream. Three of its items were settled by measurement in this turn rather than by reading, and two of them
settled the *opposite* way to the audit.

| audit item | disposition |
|---|---|
| §2 "`PICKUP-HERE.md` still says NOTHING IS RUNNING, killed by a host reboot 2026-09-15, while lanes 417/520/529/534 have live checkpoints" | **correct and fixed this turn.** The banner describes the October state and a December reader stops at it. Replaced with a dated pointer to the live checkpoints and to this file |
| §2 "`lane_417_page16_shard*` stand at next = 594 823 321 of 594 823 321 — finished but never swept into the artifact" | **correct, and the count is exact**: 29⁶ = 594 823 321, so shard 0 covers its universe completely and carries `complete: true`. What is missing is not coverage but a re-read of its top pool with the repair decoder; folded into row 6, which now names that instrument beside C2 |
| §2 "`lane_520_families.json` carries five families where `FAMILIES` promises six — ANSI is missing; and 410 of 606 against 457 in the snapshot" | **correct, and closed this turn.** `_ansi_raw` existed and had never been written: the scan had been launched with an explicit family list. 108 cells added, all null, closest 2.1384 nats below its plant — the widest gap of the six (`K-INST-182`). The grid is at 623 cells. The same intake found that the lane's own 0.99 refuse rule voids six cells (page 48 redraw ×5 at 0.9587, page 22 mt19937 redraw at 0.9898), now recorded instead of averaged in |
| §2 "`lane_529` 18/54, `lane_534` 13/56 and 5/56, 18 not started" | **stale by the time it was written**: library 27/54, seventeen 43/54, sixteen 38/54, eighteen queued |
| §2 "K-INST-142 and K-STAT-20 are diametrically opposed; χ² against the honest binomial reference is 61.2 on 55, so homogeneity is perfect and 301.1 is the deficit" | **already closed before the audit arrived, and the audit's arithmetic agrees with ours** — `K-INST-178` supersedes `K-INST-142` with exactly those numbers (61.2 on 55, p = 0.264, dispersion 1.096). Its by-side claim that `lane_518_retention.py` is absent is wrong: the file is in the tree and now computes both references |
| §2 "`map_ledger.py check` gives 27 problems (24 changed since pinned, 3 missing), CI does not run it" | **the number does not reproduce** — `check` is clean at 735 records, and the only drift of this turn was self-inflicted (this turn's docstring edit to `lane_520_families.py`, re-pinned for `K-INST-149/150/163`). The CI half is accepted: nothing gates the check, so it cannot stay clean by itself (row 17) |
| §3.1 "under continuity the index-0 plants do not describe the page they certify; the fix is one line, `stream[offset:]`, and this is the most underrated rework in the tree" | **accepted with the diagnosis corrected, and measured this turn.** The continuous formulation is not missing: `analysis/CONTINUOUS-FORMULATION-RESULTS.md` already runs one beam pass over all 12 956 runes per family with controls at 0.9985–0.9999 and reports nulls, and it opens by stating the same tension this audit found. What was missing is *continuity × the repair decoder*, since that pass filters skip-by-two. Measured now: the instrument's power is offset-invariant, 12 of 12 plants at offsets 0–28 recovering at ≥ 0.9958 (`K-INST-179`), so the plant objection is a coverage point, not a power point; and offset freedom gains the corpus +0.0141 to +0.1855 where a known-wrong stream gains +0.0556 to +0.1410 (`K-INST-180`). Row 1, and the cost is 20 s per block per family, so the item moved up because its price collapsed, not because its value rose |
| §3.2 "re-screen the two candidate classes first, then touch large areas; the gate belongs in the closing criterion, not in AGENTS" | **accepted**, row 6 unchanged, and the second half is row 17 |
| §3.3 "one coin, no second mode is still not one coin; run a binomial LRT stratified by page length; pages 40/43/35 are short with very low IoC" | **the headline agrees with our own correction** (`K-INST-178`), so there is nothing to reject. The residue is real and cheap: a length-stratified test of the same counts, row 18. The page-level detail (40/43/35 "short and low IoC") carries no id and is unverified, and the pooled p = 0.264 leaves little room for an effect that has to survive stratification |
| §3.4 "word-initial repair prior; the 731-junction measurement has no power against a 2× difference" | **accepted, with the power computed and half of it contradicting the audit.** K-COR-68 records 6 observed against 25.17 expected at the junctions. An *elevated* boundary retention (the direction "an author avoids doubling at word joins") predicts 50.3 and is rejected at z = −6.25; a further *halving* at junctions predicts 12.6 and is only at z = −1.86, so that direction is genuinely open. Row 11, priced as a separate prior at word-initial positions |
| §3.5 "raise the priority envelope to a machine format: per-cell family/construction/instrument/power/reach/cost" | **partly already built** (the coverage matrix of `b3f6e9c`), and the remainder is legibility, not reach: folded into rows 21–22 |
| §3.6.1 "the 86 corpus doublets are 86 equations k_i = k_{i−1}, a free pre-screen that uses the mechanism, run it on the generator families, the periodic residues and the library" | **rejected by measurement** (`K-INST-181`). Against this repository's own encoder, the key runes at a surviving doublet are equal at 0 of 5, 0 of 7, 1 of 54 and 0 of 1 positions at repair probabilities 0.85/0.80/0.00/1.00 — a survivor is a collision whose repair was skipped, and the cursor still advanced one step per written rune. The screen rejects the true stream, so it can only produce false negatives. Its consequence is recorded rather than dropped: no cheap key screen exists at the doublets, which is why row 7 now says the public pad has to be enumerated |
| §3.6.2 "the conditional distribution of key differences given a repeat should have a specific shape — an axis nobody ran" | **rejected as undefined**: the axis does not exist under the encoder. The key index advances by one per written rune, so "the difference at a collision" is the ordinary stream difference at a collision, and conditioning on the collision selects positions rather than values — the same measurement as §3.6.1, with the same answer |
| §3.6.3 "repair is local and deletion shifts the phase globally; 03.jpg has 1 event in 394 and 14.jpg 0, where deletion needs ≥ 13 — test the geometry, not the frequency" | **already closed before the audit arrived** — `K-INST-129` (0–1 repairs per 394 where shuffles need 34–62), `K-INST-130` (the deficit belongs to unsolved blocks only, 0.678 % against 3.10 %, z = −17.3) and `K-INST-136` (deletion is not invertible from ciphertext and key). The geometry the audit asks for is what those three count |
| §3.6.4 "run the 6-rune full repair-Viterbi on the top-25 of `lane_417`" | **accepted**, folded into row 6 |
| §3.7 "`data/kjv.txt` is gitignored while 140+ scripts read it and `fetch_sources.py` does not fetch it, so a fresh clone dies" | **verified this turn and accepted**: fifteen files under `analysis/` and `src/` read `data/kjv.txt`, `fetch_sources.py` does not fetch it, and the `.gitignore` comment beside it explains a *different* file (`self_reliance.txt`). Row 10, minutes |
| §3.7 "`SOLVED-PAGES.json` is a second source of truth beside the corpus page pairing" and "the ledger's 'unverified' mixes 'cannot reproduce' with 'external number'" | **accepted as hygiene**, folded into row 21 |
| §3.8 "if I had one CPU-day: rewrite 518, run the off-site invariant, re-read the 6-rune pool, word-initial, ANSI + library" | **two of the five are done in this turn** (518 was already fixed; ANSI is read), the off-site invariant is row 1 and is measured, the pool re-read is row 6, word-initial is row 11 |
| §4 "reopen the public pad under repair — the 14.5 bn offsets are not closed because they searched key = offset without the repair rule" | **accepted as the correct reason, and demoted to a parked row**: with §3.6.1 void there is no screen at the doublets, so the branch costs 14.5 bn × a repair-aware decode. Row 7 names the cost instead of the hope |
| §4 "build a seed catalogue from the corpus's own 200+ artifacts — dates, names, sha1, PGP — the generator branch's bottleneck is its seed list" | **accepted**, row 8, verified absent |
| §4 "a CI script that prints the four conditions of every open row and fails when one is missing" | **accepted**, folded into rows 17 and 21 |

Queue effect: two items closed (the ANSI family, the phantom citation), one item corrected into two measured claims
(`K-INST-179`, `K-INST-180`), and six rows added (1, 7, 8, 9, 11, 18). The continuity row moved from rank 3 to rank 1
because its price fell from "days, first step a joint run on two blocks" to "2 h for the whole branch" once the slice
turned out to be a loop parameter: the ranking changed with the cost, not with the argument. The rejection worth
remembering is §3.6.1 — it is the second time in two intakes that a proposed instrument died by being checked against a
plant, and the first time it died against the tree's own encoder rather than against the ledger.

### 2026-12-13 — the redraw row closed by measurement, and the 0.62 re-screen row corrected

The two rows this file carried as its oldest I1 gap and as "verified not done" were both decided by measurement, and both
moved out of the queue.

| item | disposition |
|---|---|
| Row 4 of the previous queue: "the redraw reading — a positive would not survive the wrong decoder" | **closed, and the reasoning was wrong in the direction that matters.** Redraw keeps the key aligned, so its decode *is* the zero-repair path, and the advance decoder searches that path rather than excluding it. Measured: 36 redraw plants (240 and 400 runes, redraw at 0.8, 0.5 and 0.0, six streams) recover at 1.0000 with the chosen repair count at zero, scoring −11.5505 to −11.0371 against −12.0930 to −11.3647 for a one-rune shift; the advance control recovers 3 of 3 and finds exactly its planted repairs (13, 8, 3). So a positive would survive. What the fork still costs is authorship, not detection: under redraw about a fifth of the author's repeats are replaced runes, so a redraw page decodes to clean plaintext that differs from the manuscript in 2–3 % of positions — the hit criterion has to stay a near-plant band, and it already does (`K-INST-184`) |
| Row 6 of the previous queue: "re-screen the 142 near-miss, 56 twelve-rune and library outputs with the 0.62 recognizer — verified not done" | **half wrong, and verified this time.** The 56 blocks are already covered: `K-INST-154` screens every unsolved block both as ciphertext and decoded with the stored keys of lengths twelve, fourteen and fifteen, and reads 0.0068 worst-case window passes where genuine plaintext reads 4.4–12.4 %. What genuinely remains is the 142 rows of `lane_507_wordscreen.json`, and they cannot be re-screened at all: the artifact stores length, page and shared run, no key and no decoded text (`K-INST-185`). The row now says "regenerate from lane 489 or drop it" instead of counting as coverage |
| Row 1 of the previous queue: "the generator grid at every offset, ~2 h" | **under-specified by me, corrected.** A page's start offset under continuity is everything consumed before it, and that depends on the number of repairs before it — about 3 % of the preceding runes, so tens to hundreds — not on a 29-rune phase. The cheap sweep I ran measures a *different* hypothesis and came back empty (`K-INST-180`); the continuity test proper is one joint decode of the 12 956-rune body with the cursor tracked, and that is now what row 1 says, with its real cost |
| New row 21: artifacts must carry the object they judged | added, because `K-INST-185` is a case and not a one-off: the instrument has improved once in this campaign (0.408 → 0.621) and any verdict stored without its object is frozen at the old instrument |

Queue effect: one I1 row closed by measurement (redraw), one row demoted to a residual with its impossibility stated
(0.62 re-screen), one row rewritten because its cost model was mine and wrong (continuity). Nothing was added to the
front of the queue: the four lanes ahead of all of this are the ones already running, and the next cheapest real door is
still C9 at rank 4.

### 2026-12-13 — fifth review (outside audit: three competing models, V-NULL, and a diagnostic that disagreed with its own experiment)

This one is mostly a reading of the campaign, and its two verifiable complaints were both right about the tree and both
settled by running something. It also asks for the thing this file has been circling: stop asking which key and ask which
mechanism.

| audit item | disposition |
|---|---|
| §3.1 "`lane_519b_stream.json` reports recovery 1.0000 on four fixtures while `lane_519d_diag.json` reports 0.9917, 0.9292, 0.9792, 0.9708 with mismatched repair positions — the saved diagnostic does not agree with the final JSON" | **correct, and it was a stale artifact rather than an ambiguity, which the audit itself guessed.** Regenerated on the current decoder: recovery 1.0000 on all four, repair sets equal to the planted ones, zero wrong positions, and the found path scoring identically to the true path (−2685.7, −2802.9, −2720.5, −2797.7). The stored numbers and the wrong run at 181–186 belong to the revision before `K-INST-147`/`K-INST-148` (`K-INST-186`). The rule it buys — a decoder change regenerates the artifacts that quote it, in the same commit — is folded into row 16 |
| §1Д "coverage is not complete: five families in the JSON, ANSI absent, drand48 partial" | **half stale, half correct and ours.** ANSI was read before this intake arrived (`K-INST-182`, 108 cells); drand48's 83 of 108 was a real gap that no earlier count had isolated, and it is now read — the grid is complete at 648 cells, 54 × 6 × 2, with drand48's 25 missing cells all null (`K-INST-187`). The audit's related figure, "closest to the plant ≈ 1.99 nats, median ≈ 2.33", matches the grid exactly: 31/java/redraw at 1.9905 |
| §1А "the 301.1 on 55 dof was the wrong null; against the pooled suppressed rate it is 61.2, p = 0.264, dispersion 1.096" | **already superseded before the intake arrived** — `K-INST-178`, same numbers, same conclusion. Its "the effect is local: strong at distance 1, uniform from 2 to 200" is the shape the doublet work measures |
| §1Б "`lane_513` gates the criterion, `lane_514` checks hidden transitions, `lane_519b` moves it to a non-periodic stream" | **accurate description, no action** — and its one caveat about `519d` is the item above, now closed |
| §1В "page-level C2 screen: 0.68 % max, 0.01 % mean on the 56 blocks against 4.4–12.4 % on real text" | **correct** — `K-INST-154` records 0.0068 worst case, and the artifact's summary carries the mean. Its caveat that this is an English detector rather than a universal one is accepted as standing doctrine (`AGENTS.md`, `ARMADA-DOCTRINE.md`) and is the reason row 13 exists |
| §1Г "`lane_520b_familycheck.py` validates six generators against external references, and caught the CPython 2.7 state-array seeding bug" | **correct, and the file is in the tree with two ledger references**. The audit's framing is right: without the external check the CPython defect would have produced thousands of clean negatives about a generator that does not exist |
| §1Д "the −12.0 bar is unusable at 16–18; page 65 at length 18 scores −11.4333 where its best shuffle scores −11.4028" | **already recorded and already retired** — `K-INST-176` and `K-INST-177` carry exactly those numbers, and the per-block searched shuffle is the rule |
| §2 Insight 1 "find the exact operation on the stream, not the exact key" | **accepted as the correct framing, with one correction.** The operation is not unidentified: an advance-with-cursor-tracking encoder reproduces the measured retention, and the competing reading is not a different search space (`K-INST-184`). What remains open is narrower than the audit thinks — V-NULL is the one mechanism never read (row 4) |
| §2 Insight 2 "three competing models — advance, redraw, V-NULL — must be separated" | **two of the three are separated and measured**: advance and redraw were compared by plant, and redraw turned out to be the zero-repair path inside the advance decoder, so no decrypt opportunity is lost to the fork (`K-INST-184`). V-NULL stays open, row 4 |
| §2 Insight 3 "run C9 V-NULL on the corpus before any new seed sweep" | **accepted, and it is row 4** — the same conclusion this file reached in intake 4, from the same evidence (`K-INST-153`). Agreement between two independent readings on the same instrument raises it rather than reordering it |
| §2 Insight 4 "a two-page joint decoder with the phase marginalised may matter more than new key lengths" | **accepted as the cheap first instance of row 1**, which is the joint body decode; the two-page version is now named in that row because it is the affordable way to start |
| §2 Insight 5 "stop assuming one cipher for all 56 blocks" | **already row 11**, and `K-STAT-16` is the measurement behind it |
| §2 Insight 6 "page 66 has no runes, page 67 has 92, no numeric pages in the transcript — part of the book never reaches the rune analyser" | **verified against `lane_527_inventory.json`**: `empty_pages: [66]`, `numeric_pages: []`, `pages_with_non_rune_content: []`. So the transcription carries 73 pages, one of them empty and none of them numeric, and the code pages exist only as images. Already recorded by that lane; the vision pass is row 11 |
| §3.2 "no single current source of knowledge: `LEDGER.json` has 172 records, `HYPOTHESES-RU.md` 215 claims, `LP2-ANALYSIS-SUMMARY-2026.md` and `AGENTS.md` point at old state" | **accepted, partly already fixed.** `PICKUP-HERE.md` was re-pointed at the ledger earlier this session and says the October pair is historical; `AGENTS.md` carries the pointer to this file. New row 24 covers the remaining one: `HYPOTHESES-RU.md` is hand-kept at 12 KB while the generated register is 272 KB, so it drifts silently |
| §3.3 "every record needs `generator_model`, `adjudicator_register`, `power_envelope`, `reopens_if`" | **accepted, new row 23.** Three of the four are already in prose in most records; `reopens_if` is a schema field that 18 open lanes leave empty, which is the same defect stated twice by two intakes now |
| §4 "do not run another anonymous length sweep; do not close families on one negative; do not use an English judge as a universal criterion; do not read the absence of a periodic signature as absence of a long periodic key; do not infer page independence from local statistics" | **accepted as doctrine, all five already in force** — the length ladder was retired at 16–18 (`K-INST-176`), the C2 caveat is row 13, and the independence caveat is why row 1 exists. Its `lane_524` point ("the repair rule can destroy a periodic signature at some lengths") names a file that exists and is not re-measured here, so it stays `unverified` by this file's own rule |
| §5 priorities 1–7 | **agrees with the queue after its first item is done**: 1 is closed above, 2 is our row 4, 3 is `K-INST-184` plus row 4, 4 is row 1's cheap instance, 5 is row 5's residual, 6 is rows 2–3, 7 is row 11 |
| §6 "a finite-state formulation S_i = (i, j, c_{i−1}, m_i), with Lean for the transitions" | **accepted as a description of what already runs**, not as new work: `decode_stream2` is that automaton with `m_i` the repair count and `c_{i−1}` folded into the emission. Its Lean suggestion is noted and not scheduled — the Lean work that changes verdicts here is the identifiability boundary already proved, and formalising three transition rules would produce a theorem about our own decoder |

Queue effect: two rows added (23, 24), one row's cheapest first step named (1), one rule folded into row 16, no reordering.
The intake's ranking and this file's ranking now agree on C9 as the next unread door, which is worth recording because the
previous four intakes each disagreed with the queue about that row.

### 2026-12-13 — row 4 closed: V-NULL read on the book, and the class turned out narrower than the plan said

The last mechanism class this plan had never read was read this turn, and reading it corrected the plan's own description
of it.

| step | what it produced |
|---|---|
| The reader's model, measured before any corpus number | **conditioned, not free.** A null is admissible only where the skipped key rune would have reproduced the previous ciphertext rune, which is the repeat condition. Plants that satisfy it come back at 0.95–1.00 (7 of 8); plants with unconditioned skips come back at 0.04–0.45 with scores 0.6–1.8 nats lower (`K-INST-188`). So four intakes of "the complementary mechanism" described a channel this instrument cannot see, while the dimension it *does* add — runs of several nulls, and backwards steps — is real and was unread |
| Its own power limit | at 240 runes on a rigid plant with no nulls at all, the reader prefers its null branch, returns a wrong-length decode and recovers 0.5774, where the same plant at 120 recovers 1.0000 (`K-INST-189`). Fourth time in this campaign that a power figure turned out to depend on length |
| The corpus read | 648 cells: 54 blocks × 6 families × seeds 0–5 × 2 signs, every cell null, best −6.4037 against a pooled plant bar of −4.84, median gap 2.1338, minimum 1.5650, the reader's own null branch firing in six cells at 3–11 nulls (`K-INST-190`). Recorded **bounded**, not established, because the bar is pooled while the six closest cells are the five shortest blocks |

Queue effect, and it is the largest re-rank this file has done: rows 4–7 were rewritten. The V-NULL row is gone, replaced
by its residual (the per-block plant column, row 5). The seed catalogue moved **up from row 7 to row 4**, and the reason is
what the last two closures exposed rather than a new argument: the generator grid is complete at 648 cells and the V-NULL
read is complete at 648, and both walked seeds 0–5 of six families. Every claim this plan has about the generator branch is
therefore a claim about thirty-six arbitrary seeds. That is a width problem, not a depth problem, and a catalogue built
from the corpus's own artifacts is the cheapest way to widen it.

What is *not* claimed: the corpus is not shown to have no generator key. It is shown that six families read through a
repeat-conditioned skip decoder with multi-null runs and backsteps, at six seeds each, produce nothing, and that the free
skip channel is unreadable by that reader — which leaves the class open in the only way that matters, with a measured
statement of what would close it.

### 2026-12-13 — sixth intake (the same review, plus an addendum that claims four runs) — reproduced where it can be, marked unverified where it cannot

The report body is the fourth intake's text again, so it was triaged there and its items are not re-litigated here. What is
new is the addendum: the auditor says it ran four experiments (A–E) and left artifacts at
`liber-primus/analysis/aud_[A-E]_*.{py,json}`. **Those files do not exist in this tree** (`ls analysis/aud_*` returns
nothing), so by this file's own rule every figure in the addendum starts as `unverified` and only becomes a fact here if it
is reproduced. Two of the four were reproduced this turn, because they are rows of this queue.

| addendum item | disposition |
|---|---|
| A. retention chi-square 61.6 on 55, z = +0.45, plus a power curve (7 %/37 %/76 % at scatter 0.05/0.10/0.15) | **reproduced, and the curve is blinder than it says.** Lane 540 on the book's own 56 block sizes with the 5 % critical value 73.3 at 55 dof: detection 0.0 % at 0.025, **0.8 % at 0.05, 13.3 % at 0.10, 60.1 % at 0.15**, 90.4 % at 0.20 (`K-INST-191`). Its qualitative conclusion is right and now has our numbers: the test cannot exclude cross-page scatter below about 0.10, so `K-STAT-23` is **promoted down to bounded** — one global mean stands, page-invariance does not follow |
| B. continuous vs per-page grid, 896 cells, "minimum gap 1.44 in continuous mode, 2.04 in page mode" | **reproduced at the same cumulative offsets and with a different verdict shape.** Lane 539: cumulative offsets 0, 262, 528, 729, 946 … 12 899 (identical to the addendum's), 4 families, seeds 0-5, both modes, 432 cells, all null — and the continuous mode is **not better**: minimum gap 2.2099 against page mode's 2.1672, medians 2.4981 against 2.5026 (`K-INST-192`). The addendum reads its own numbers as "indistinguishable"; ours say the same thing more strongly, since the page mode wins by 0.04 nats |
| C. 6 640 six-rune candidates decoded by the exact repair Viterbi, zero near miss, gaps 1.97–2.38, best key BGPOEYAE at −13.5557 | **not reproduced here, and reproducible cheaply** — the recipe is in the addendum and the candidate pools are in `lane_417_page16_shard*.json`, which this tree does carry. Left `unverified` deliberately: it is a claim about closure of a key length, and a closure reproduced from someone else's summary is not a closure. Queued as row 6's sibling |
| D. C2 re-screen of 6 720 candidates, zero flags, best p65 at 3 of 9 windows | **not reproduced here**, same reason. Note the addendum's own correction inside it — the threshold must be calibrated per length on the driver's nulls, not taken as the constant 1.786 — matches this tree's screen (`K-INST-154` calibrates at 1 % FPR over 12 001 negatives) |
| E. seed catalogue: 63 authenticated stamps = 8 build-window + 55 PGP timestamps; only one closed cell (8 stamps × ±5000 s × mt19937/drand48 on page 2); 152 open cells | **the material is verified present, the coverage table is not.** `corpus/A-primary-artifacts/SIGNATURE-TIMELINE.json` carries 56 distinct signatures, 139 rows and 55 inter-signature gaps, so the stamps exist in this tree. What does not exist here is the coverage cross-tab. This is now row 4's job, and the addendum's two principles are adopted into it: a numeric seed (3301, 1033, YYYYMMDD) is a **prior**, not a corpus-evidenced seed, and each cell must record which reading it assumes (page-restart versus continuous) instead of mixing them |
| Its §4 "public pad must be reopened under repair", §4 "seed catalogue is the branch's bottleneck" | **both already in the queue and both re-ranked by measurement**: the public pad is row 7 and parked because no screen exists (`K-INST-181`), and the seed catalogue is row 4, moved there two commits ago for the same reason the addendum gives |

Queue effect: row 1 rewritten into its residual (the joint body decode, where continuity is forbidden inside the search
rather than by choosing an offset), because both affordable forms of it are now measured empty. Two status rows added. One
ledger claim demoted. No new rows: the addendum's items are either reproduced, adopted into an existing row, or queued with
its recipe and left unverified until this tree runs them.

### 2026-12-13 — row 4 executed: a seed list the corpus actually wrote, and the six-rune space re-read exactly

| step | what it produced |
|---|---|
| The catalogue | built from `corpus/A-primary-artifacts/SIGNATURE-TIMELINE.json`: **89 corpus-evidenced seeds** — 55 distinct PGP signature-creation timestamps in unix seconds and 34 file sha256 prefixes behind those packets — plus the 3 priors the branch has been using by habit, each labelled `prior` rather than mixed in. Every entry carries its provenance and whether it assumes a page restart or a continuous stream, so a later scan cannot quietly conflate the two (`K-INST-193`) |
| The first read | 55 timestamps × 6 families × 2 variants × 6 blocks = **3960 cells, zero hits**, closest 19/py27/raw at 2.1892 nats below its plant — the same distance arbitrary seeds 0-5 produced (`K-INST-196`). Bounded: 6 of 54 blocks, 55 of 89 seeds. Finishing it is a day of ordinary compute, not a research question, so the row now says scheduling instead of thinking |
| The addendum's item C, reproduced | page 16's own pool re-read with the key *repeated*, so the key is periodic and the mechanism is the exact repair decoder — the combination `K-EX-41`'s climb never tested. Gate: the artifact's own winner key recovers a repair plant at **1.0000 with all 8 planted repairs found**. Best of the pool's top 300 is the pool's own winner `[5, 4, 11, 0, 18, 26]` at −13.5474 against a plant of −11.3602, **gap 2.1872 nats** (`K-INST-194`). So the six-rune closure was not an artefact of climbing a distorted landscape: with the mechanism exact the space reads further from plaintext, not closer |
| A defect, with its recipe | `lane_417` stores each candidate as `[index, score]` and no key, so the pool could not be re-read by a better instrument until the index convention was recovered — big-endian, confirmed because the artifact's own winner key maps to index 105 653 696 and lands in the stored pool where the little-endian reading does not (`K-INST-195`). Third instance of the class, so row 21 now carries three witnesses |
| One process failure, fixed at the root | the first run of the catalogue read was killed mid-write and left its own checkpoint unparseable, because the lane wrote the whole file after every cell *and* kept the catalogue in the same file it was rewriting. Both are now fixed structurally: catalogue and results are separate files, and writes go through a sibling-then-rename, so a killed writer cannot truncate a checkpoint. The lesson was already in this campaign's notes; it took a self-inflicted break to apply it here |

Queue effect: row 4 rewritten from "build the catalogue" to "spend it", and it stays at rank 4 because it is now bounded
work with a known price rather than an open design question. Row 21 gained its third witness. Nothing outranks the rows
above it: two corpus reads finished this session (sixteen and seventeen, 56/56 blocks each), the library door is at 31
pages, and the joint-cursor continuity decode is the only open row that needs building rather than running.

### 2026-12-13 — the joint cursor is built and void, the catalogue is spent, and two lanes counted the wrong thing

| step | what it produced |
|---|---|
| Joint cursor over the body | lane 543 runs `decode_stream2` once over the concatenated 12 899-rune body with one family stream, so a page boundary is just another position and a restart at it is not allowed rather than merely not chosen. The gate is what fails: a plant with **371 planted repairs decodes to 0.3386 with only 116 found**, where the same instrument is exact at 120–400 runes (`K-INST-198`). So continuity's last open form has **no power yet** — and the row changes character: it is now "fix the decoder", not "run the search" |
| Where that leaves row 1 | the three cheapest routes are named in the record so nobody re-derives them: a windowed decode that carries the found repair count across page joins and re-checks each join; a beam over (position, repairs) with a reserved backtrack budget; or the vendored C9 reader's backstep beam, which already carries a cursor through a whole page. All three are cheaper than the failed monolith and none needs new evidence |
| The catalogue, fully spent | 89 corpus-evidenced seeds × 6 families × 2 variants × 6 blocks = **6408 cells, zero hits**, closest 19/py27/raw at 2.1892 nats below its plant — the *same* cell as when only the 55 timestamps were spent, so the 34 hash-prefix seeds (2448 cells) moved nothing (`K-INST-199`). Row 4 therefore moves off the top: the hypothesis it was built to test, "the branch failed because the seeds were arbitrary", is now answered in the negative at this width |
| Row 4 replaced by | per-position sign switching (`K-INST-175`): 14.jpg reads with `c = p − v(key)`, so a sign that flips at an interrupter is a shape the book already uses and no search here has ever enumerated it. Everything above it has just returned a null at a known distance, so this is the cheapest untested *shape* left |
| Two lanes that printed the wrong count | the joint gate printed "body 12899, recovery 1.0000" while gating a 1 096-rune plant (this map's cleartext source is only that long and was silently truncated), and the catalogue run announced "89 seeds" then finished in seconds because its seed list filtered on one seed kind and skipped 34 (`K-INST-197`). Both were caught by checking a number against what it claimed — a gate taking 154 s where 1 s was expected, and a run announcing thousands of cells and returning at once. The rule they buy is now explicit: a lane asserts its plant length, its seed count and its cell count, and fails loudly when they disagree |

Queue effect: row 1 rewritten as a decoder job with three named routes; row 4 exchanged with row 12, so sign switching rises
to 4 and the catalogue's remaining 48 blocks drop to 12 with its demotion justified by measurement rather than taste. Two
status rows added. Nothing was added to the front: the two corpus reads and the library door are still running, and the
only open row that needs building is now the decoder above.

### 2026-12-13 — the joint cursor is built and void, the catalogue is spent, and two lanes counted the wrong thing

| step | what it produced |
|---|---|
| Joint cursor over the body | lane 543 runs `decode_stream2` once over the concatenated 12 899-rune body with one family stream, so a page boundary is just another position and a restart at it is not allowed rather than merely not chosen. The gate is what fails: a plant with **371 planted repairs decodes to 0.3386 with only 116 found**, where the same instrument is exact at 120–400 runes (`K-INST-198`). So continuity's last open form has **no power yet** — and the row changes character: it is now "fix the decoder", not "run the search" |
| Where that leaves row 1 | the three cheapest routes are named in the record so nobody re-derives them: a windowed decode that carries the found repair count across page joins and re-checks each join; a beam over (position, repairs) with a reserved backtrack budget; or the vendored C9 reader's backstep beam, which already carries a cursor through a whole page. All three are cheaper than the failed monolith and none needs new evidence |
| The catalogue, fully spent | 89 corpus-evidenced seeds × 6 families × 2 variants × 6 blocks = **6408 cells, zero hits**, closest 19/py27/raw at 2.1892 nats below its plant — the *same* cell as when only the 55 timestamps were spent, so the 34 hash-prefix seeds (2448 cells) moved nothing (`K-INST-199`). Row 4 therefore moves off the top: the hypothesis it was built to test, "the branch failed because the seeds were arbitrary", is now answered in the negative at this width |
| Row 4 replaced by | per-position sign switching (`K-INST-175`): 14.jpg reads with `c = p − v(key)`, so a sign that flips at an interrupter is a shape the book already uses and no search here has ever enumerated it. Everything above it has just returned a null at a known distance, so this is the cheapest untested *shape* left |
| Two lanes that printed the wrong count | the joint gate printed "body 12899, recovery 1.0000" while gating a 1 096-rune plant (this map's cleartext source is only that long and was silently truncated), and the catalogue run announced "89 seeds" then finished in seconds because its seed list filtered on one seed kind and skipped 34 (`K-INST-197`). Both were caught by checking a number against what it claimed — a gate taking 154 s where 1 s was expected, and a run announcing thousands of cells and returning at once. The rule they buy is now explicit: a lane asserts its plant length, its seed count and its cell count, and fails loudly when they disagree |

Queue effect: row 1 rewritten as a decoder job with three named routes; row 4 exchanged with row 12, so sign switching rises
to 4 and the catalogue's remaining 48 blocks drop to 12 with its demotion justified by measurement rather than taste. Two
status rows added. Nothing was added to the front: the two corpus reads and the library door are still running, and the
only open row that needs building is now the decoder above.

### 2026-12-13 — intake 7 (the same review plus an archaeology of the six-rune closure), and a decoder bug that decided a verdict

The report body and addendum I repeat intake 6 and are triaged there. What is new is **addendum II**, an archaeology of how
six-rune keys were closed, and it arrives at the opposite conclusion to its own opening hypothesis: rather than proving
that the climb closed a distorted landscape, it measures that climb recovers 40 of 40 plants with the true key at repair
probabilities 0/0.5/0.83/1.0, because a six-rune repair shifts the phase by exactly one rune and the screen maximises over
phases inside each window.

| item | disposition |
|---|---|
| Addendum II: "climb's six-rune closure is valid — 40/40 plants found, envelope 21 of 22 cells, the only failure at key length 10 where the repo already stopped using climb" | **accepted as independent support, unverified as figures.** `analysis/aud_*` still does not exist in this tree, so the numbers stay `unverified`; but the conclusion agrees with our own `K-INST-194`, reached the other way round — page 16's pool re-read with the key repeated under the exact repair decoder puts the best candidate 2.1872 nats below its plant. Two instruments, one verdict, and the closure now rests on both. The L=10 boundary is consistent with `K-EX-40`, which moved lengths above nine to the exact DP |
| Its process note: "I nearly published a provenance claim that −16.532 was page 16, checked the chronicle, found it was page 67, deleted the block before it went out" | **recorded as the same class this map logged twice today**: `K-INST-185` (a verdict stored without its object) and `K-INST-195` (candidate indices without runes). An audit of a closure is the only source of new findings *and* of new false findings, and the check that saves it is the same one: read the primary record before writing the citation |
| Addendum I (A–E), the earlier duplicate | already triaged as intake 6: A and B reproduced here (`K-INST-191`, `K-INST-192`), C reproduced at one block (`K-INST-194`), D and E left unverified with their recipes |

And then the turn's own finding, which belongs beside the intake because the intake's item C is what led to it: **the exact
stream decoder was exact only for inputs shorter than about 2 833 runes.** Its backtrace packed the repair count into eight
bits, so any decode whose window passed 255 repairs returned a corrupted path silently — no error, no diagnostic, just
gibberish that reads as an ambiguous objective (`K-INST-200`). Widened to 24 bits, all four 240-rune fixtures reproduce
byte-identically, so no per-block negative in this map moves: the largest block is 277 runes.

The consequence is that this session's own `K-INST-198` — "the joint cursor has no power at body length" — was an artefact of
that bug, and it is **superseded** by `K-INST-201`: after the fix the same 12 899-rune plant recovers at 1.0000 with all 371
repairs found in 126 s. Row 1 therefore changes a second time in two turns, from "blocked on the decoder" back to "a pass
that costs about two hours", and the ledger keeps the wrong verdict on purpose, because "a long decode that returns
gibberish looks exactly like an ambiguous objective" is the reusable lesson.

### 2026-12-13 — intake 8 (addendum III: "the branch's hygiene, 27 problems closed, R28-L3 filed")

The body repeats intakes 4-7 and is triaged there. What is new is an addendum that reports two pieces of work done
*elsewhere*: that `map_ledger.py check` stood at 27 problems (24 "changed since pinned", 3 "missing") and is now zero,
and that R28-L3's missing row was filed.

| item | disposition |
|---|---|
| "`map_ledger.py check` gives 27 problems right now: 24 changed-since-pinned plus 3 missing" | **does not reproduce in this tree**: the check is clean at 770 records. What reproduces is the *class*, and it is worse than a count: twelve of the 517 pinned sources resolve through a glob or point at a wrong root, so a fresh clone or a re-run manufactures exactly the drift the check then calls a changed proof. The rule this map already wrote down from `K-INST-186` — a live artifact is pinned to a frozen snapshot, and a decoder change regenerates every artifact that quotes it in the same commit — is the fix; `lane_543_gate_snapshot.json` is the third such snapshot and exists for this reason |
| "R28-L3 has a `RESULTS.md` and no ledger row" | **correct, and it was this map's omission.** Filed this turn from committed artifacts only, no new run: `EXP-544-R28L3-VERDICT`, pass — best pmax 6.3148 against frozen bars 7.3835/7.6342, hash gate 1500/1500 bit-exact against python 2.7, dictionary 1 201 672, zero oracle flags (`K-EX-48`). Note the addendum's own identifier is `EXP-538-R28L3-VERDICT`; this tree's sequence is at 544 and `EXP-538-*` is the V-NULL plant, so the two numbers cannot both name the same record — a fourth witness for row 21 |
| "CI runs `validate`, `pytest`, `benchmark` but not the mechanism decoders or the ledger check, and `MAP-STATE.md` is generated yet never rebuilt in CI" | already row 16, unchanged. It is the same defect as the twelve glob pins: the evidence exists, the gate over it does not |
| §3.3 "still not one coin" | no new measurement, and the two that exist stand: `K-INST-178` (pooled χ² 61.2/55, p = 0.264) and `K-INST-191` (power 0.8 % / 13.3 % / 60.1 % at scatter 0.05 / 0.10 / 0.15 — the claim is bounded, not refuted) |

Re-ranking: the top four do not move, because the addendum's two real items are hygiene rows 16 and 21 and neither
buys a read. Row 21 rises ahead of row 8, though, on a fourth witness — an artifact that cites the record it should
carry by a numbering that belongs to a different tree.

The queue has since moved on measurement, not on this intake: **row 1's first cell landed** — mt19937/0 scores
−13.8413 per window with 118 repairs found, 2.7786 nats below the 12 899-rune plant's bar — and **row 2's length 17
is complete at 56/56** while length 18 stands at 34/54; row 3's library sweep is at 37/54.

### 2026-12-13 — the deficit the whole mechanism branch explains appears on two pages no mechanism could have touched

This one was not asked for by an intake. It came out of a question the eighth intake's own framing made askable: if the
mechanism split is the project's main unknown, is there any page where the mechanism cannot have operated and the deficit
can still be measured? There are exactly two - pages 03 and 14, additive under periodic keys, reproducing rune for rune
(209/209 and 134/134), so any repair, redraw or skip would have broken the reconstruction.

| measurement | page 03 | page 14 | body |
|---|---|---|---|
| own plaintext doubles | 10 / 209 = 4.78 % | 5 / 134 = 3.73 % | unknown |
| ciphertext doubles | 3 / 209 = 1.44 % | 1 / 134 = 0.75 % | 82 / 11 744 = 0.70 % |
| retention against 1/29 | 0.416 | **0.216** | **0.202** |

Page 14's retention is the body's 0.1965 to two figures, on a page where no filter ran. Pooled control 4/343, exact
one-sided comparison with the body **p = 0.311**. The arithmetic is one line and had never been written down: a doublet
in an additive ciphertext happens exactly when the plaintext's adjacent difference equals minus the keystream's, so the
rate is a *product of two difference distributions* and equals 1/29 only if the plaintext's is uniform - which
transliterated prose with TH/NG/EO collapsed and no spaces in the stream is not. The map has compared the corpus to 1/29
for three days, which is the same defect `K-INST-142` and `K-INST-178` each caught once at other statistics.

Two consequences, filed as claims rather than left in prose:

- `K-INST-202` (established, bounded at n = 4 control events): the deficit is **not** a fingerprint of a filter, so no
  unread family should be ranked by how well it explains the deficit.
- `K-INST-203` (bounded): an iid keystream still predicts 3.44-3.49 % and is excluded by the ciphertext's own doublet
  count with no key at all - *given* no filter. That is a prior on keystream *shape* which costs one multiplication.

And the audit that keeps this from being read as "three days void": `K-INST-204` prices the decoder's repair allowance at
0.0000-0.1317 nats on eight blocks (median 0.0252) against null gaps of two nats and up, so **every existing negative
survives with the parameter switched off**, while a plant built with repairs cannot be read without it (0.3500 -> 1.0000).
The searches were shaped by the assumption; they were not inflated by it. Row A on the queue is that pairing.
