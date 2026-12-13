# Audit plan: one queue, re-ranked after every audit

This file is the single place where incoming audits land. Every audit is decomposed into items, each item is checked
against the ledger before it is accepted, and the queue is re-sorted by impact after each new audit. The ledger stays the
source of truth for *what is established*; this file holds *what to do next, and why that order*.

## How the file is maintained

1. An audit arrives. It gets a dated entry in the log at the bottom.
2. Each finding becomes an item with a disposition: `accepted`, `already closed — id`, `rejected — with the measurement
   that rejects it`, or `accepted, needs a measurement first`.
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
| 1 | Generator grid to 606 cells, then the library door to 56 pages: the only lanes where a positive is possible without a new idea | I1 | running | grid 515/606, library 22/56 | `lane_520_families.py`, `lane_529_texts_fast.py`, `K-INST-149` |
| 2 | Corpus at sixteen, seventeen, eighteen, every block judged against its own searched shuffle | I1 | running | 23/56, 29/56, queued | `lane_534_corpus_batch.py`, `K-INST-172`, `K-INST-176` |
| 3 | Cross-page phase continuity as a search constraint: the solved pair shows the stream crossing the page break with no restart, and the per-page search cannot see a key that continues through it | I1 | days | open; first step is the joint run on two blocks with the phase marginalised | `K-COR-82`, `K-OPEN-19` |
| 4 | The vendored C9 V-NULL reader over the 56 blocks: the last mechanism hole, with a measured 0.88–0.95 recovery and 0.00 wrong-key false positives, never pointed at the book | I2 | hours | open | `K-INST-153`, `challenges/examples/c9_vnull_luxia.py` |
| 5 | Re-screen the stored candidates with the 0.62 recognizer: 142 near-miss, 56 twelve-rune and the library outputs were all closed by a 0.41-power instrument | I2 | under an hour | open, verified not done | `K-INST-152`, `K-INST-154`, `K-INST-127` |
| 6 | Per-position sign switching: 14.jpg reads with `c = p − v(key)`, so a sign that flips at an interrupter is a shape the book already uses, and it has never been enumerated | I1 | hours | open | `K-INST-175`, `K-INST-108` |
| 7 | Register-aware objective: nothing in the map has ever been scored by one, so a body that is not prose is invisible to every negative here | I2 | hours for the first screen | open | `K-OPEN-21`, `K-INST-22` |
| 8 | Reach nineteen and beyond on the cheaper climb | I2 | hours per length | open | `K-INST-171`, `K-INST-172` |
| 9 | Retention dispersion: probe whether the retention of a block correlates with its typography rather than its stream | I3 | hours | open | `K-INST-142` |
| 10 | Sealed pre-registration for every running lane: one JSON decision rule per run, hashed before the result is opened; and `gate_decode.py --self-test` as a CI step | I3 | under an hour | open | `K-INST-159`, `ci.yml` |
| 11 | Re-price the *enumeration* at seven runes with a faster screen — not a read, the read exists | I2 | hours to price | open | `K-OPEN-22`, `K-INST-110` |
| 12 | Vision pass: pages 66–68, the 5×5 grids on pages 5 and 16, the magic square | I2 | not compute | parked | `K-OPEN-07`, `handoff/PARKED.md` |
| 13 | Transcription and OCR: automatic glyph counting does not calibrate, so any prior taken from printed doublets carries an unmeasured channel term | I3 | days | open | `K-OPEN-14`, `K-COR-86` |
| 14 | Map hygiene: `LP2-KNOWN-MAP.md` describes the narrative up to the early lanes while the ledger is at 723 records | I4 | hours | open | this file |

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
