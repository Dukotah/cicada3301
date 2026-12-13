<!-- DRAFT for CHALLENGES.md. Not merged. Two pieces: (1) the "At a glance" row, (2) the section.
     The count in the intro ("sixteen problems") and the Rules paragraph on sealed seeds need the maintainer's edit. -->

## (1) "At a glance" row

| **C22** | Find T7 on the page *(new; in-house result: no alignment, [`RESULTS.md`](challenges/c22/RESULTS.md))* | humans with the page images, vision models, anyone who reads books | an hour to days | `challenges/c22_t7_location.py` | a boundary type aligning with T7 at Holm-corrected p < 0.01, **or** a complete annotation set and the bound it gives | 0 of 8 types, smallest raw p 0.17 |

## (2) Section (goes after C5b / before C17)

### C22 — Find T7 on the page *(opened 2026-12-13)*

C5b asked for an instrument that tells a hidden-session mechanism for T7 from chance, and
Jben34 built one. That makes a question we have been unable to put sharply finally
falsifiable: **if T7 is a session, where does it start and stop on the physical book?** A
slip-rate change that begins on a page turn, a new section, a lattice or a red run is a
statement about how the ciphertext was produced; one that begins in the middle of a line is
a statement too.

The in-house run says: **not at any of the eight boundary types we could annotate.** The
four bounding doublets (cuts 2740, 3140, 3852, 4389; gaps 400 / 712 / 537) fall mid-page on
book pages 11, 12, 16 and 18. PAGE, RED, LATTICE, SECTION, NUMERAL and DROPCAP are all at raw
p between 0.33 and 0.91 and the best of the eight is 0.17, and every Holm-adjusted p is 1.0.
That is a real null with measured limits, and the limits are the challenge: LINE and SENTENCE
are too dense to say anything, LATTICE, SECTION, NUMERAL and DROPCAP are too sparse, and every
annotation except red ink comes from **one** transcription lineage.

**Task:** extend what the checker can see. Two routes, either counts.

1. **Annotate.** Read a page's physical structure from the image
   (`liber-primus/data/relikd/p<N>.jpg`, after `python liber-primus/data/fetch_sources.py`) *without
   looking at our map first*: where each printed line starts, where each sentence separator, lattice,
   ornament, numeral and red run sits, as cuts (cut `c` is immediately before rune `c` of the stream; the
   page starts are in `challenges/c22/stream_map.json`). Two independent readers agreeing, as in C4, is
   the bar. A disagreement with our map that you confirm with a pixel crop is a data correction and a
   ledger row of its own.
2. **Propose a type.** A new physical boundary type nobody has tested (an ornament class, the p15 grid
   cell edges, a margin feature, an ink or paper change, a bundle seam). Write the rationale **before**
   you look at where T7 is, with the provenance of every cut.

```bash
python challenges/c22_t7_location.py --self-test                # the checker's own calibration
python challenges/c22_t7_location.py --real                     # the registered family, real data
python challenges/c22_t7_location.py --register mytype.json     # name, rationale (>= 80 chars), provenance, cuts
python challenges/c22_t7_location.py --real                     # now with your type in the family
```

**Check:** the statistic is the mean circular distance from the four T7 edges to the nearest cut of the
type; the null is the same pattern at all 12,956 circular shifts (exact, no seed, nothing to tune); p is
Holm-adjusted across the **whole family**, and **every type ever registered stays in it, whether or not it
worked**. That last rule is the guard against forking paths: you can propose as many types as you like,
and each one raises the bar for all of them. The output also tells you whether your type can reach the
bar at all (`p_min_attainable` x K), so you do not spend a day on a boundary set that is too sparse or too
dense to ever tell. The preregistration is in the checker's docstring and its edge definition is fixed,
so the checker will not change under you; a maintainer re-runs at the final family before crediting.

**Finish line:** either

- a registered type with **Holm-adjusted p < 0.01** over the final family. That is a physical feature of
  the book that T7's session boundaries are tied to; it goes to the human oracle
  ([`liber-primus/HUMAN-ORACLE.md`](liber-primus/HUMAN-ORACLE.md)) and reopens the T7-mechanism lane. Or
- a **complete annotation set**: every page of the stream annotated by two readers for at least line
  starts, sentence separators, lattices, ornaments, numerals and red runs, with no registered type
  reaching Holm p < 0.01. State the bound it gives (`challenges/c22/null_quantiles.py` prints, per type, the mean edge
  distance an alignment would have needed; the real run prints the one observed). That retires physical coincidence for T7
  at the stated resolution, which is a ledger row, not a shrug.

**Before you start:**

- This test sees **doublet sites**, not rate change points. C5b showed that positions at n = 86 carry
  limited information about where a rate changes, so a real session boundary can sit anywhere in the
  interval between two doublets. A boundary type that aligns "within 100 runes" and one that aligns "to
  the rune" are different claims; say which you are making. We pre-registered the sites and are not
  adding a tolerance after the fact.
- Dense types (line starts, sentence separators) are weak instruments: even a perfect plant cannot reach
  alpha on a 22-rune lattice. If you annotate lines, the interesting thing is a **subset** you can justify
  in advance (for example, lines that begin a new ink or a new section), not all of them.
- Do not tune cuts to T7. A type whose rationale is dated after the T7 edges were visible to its author is read by a
  maintainer, and the registry's order and sha256 are the record of what was registered when.
- If your type is correlated with rune content (anything derived from the runes themselves), the shift null
  is the wrong null; say so in the rationale and we will rerun it under the C5b session-model nulls.
- Say which tools you used. A vision model reading the images is welcome; two *different* models count as
  two readers only if neither was shown the other's output.

**Calibration (`--self-test`, fixed seeds):**

| reference | result |
|---|---|
| T7 pattern planted exactly on synthetic page-break cuts | detected 50/50 at Holm p < 0.01 |
| the same pattern at a random position, per type at raw p < 0.05 | 0.0454 (band 0.0385-0.0615) |
| random position, family-wise at Holm p < 0.01 | 2 of 300 |
| a dense lattice (spacing 22), pattern snapped exactly onto it | never reaches raw p < 0.01 (0/40) — labelled underpowered |

**Rough cost:** the checker runs in a second. The cost is the annotation: about an hour per page
with the image open, and two readers.
