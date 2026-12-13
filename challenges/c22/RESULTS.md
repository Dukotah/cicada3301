# C22 — In-house result: T7 vs the book's physical structure

Run 2026-12-13 with `python challenges/c22_t7_location.py --real --out challenges/c22/results.json`.
The checker and its docstring pre-registration were committed first (commit `eb20dba`); this result was
produced by that file unchanged (checker sha256 and git HEAD are recorded in `results.json`).
Exact enumeration over all 12,956 circular shifts, so there is no seed and nothing to re-roll.

## Verdict

**No boundary type aligns with T7. Zero of eight pre-registered types reach Holm-adjusted p < 0.01, and
none comes close: the smallest raw p is 0.168 (SENTENCE), and every Holm-adjusted p is 1.000.**
T7's four bounding doublets sit where an arbitrary placement of the same pattern would sit.

| type | boundaries | S real | S null mean | p raw | p Holm | can this type reach alpha? |
|---|---:|---:|---:|---:|---:|---|
| PAGE | 55 | 77.75 | 61.97 | 0.782 | 1.000 | yes |
| LINE | 594 | 5.25 | 5.53 | 0.468 | 1.000 | dense; see below |
| SENTENCE | 173 | 18.25 | 33.60 | 0.168 | 1.000 | dense; see below |
| LATTICE (`&`) | 17 | 585.75 | 367.75 | 0.906 | 1.000 | **no, underpowered** (p_min 0.0035 x K = 8) |
| SECTION (`$`) | 8 | 588.75 | 489.44 | 0.758 | 1.000 | **no, underpowered** |
| NUMERAL | 6 | 964.25 | 1516.16 | 0.331 | 1.000 | **no, underpowered** |
| RED ink transitions | 26 | 578.00 | 415.67 | 0.829 | 1.000 | yes |
| DROPCAP | 13 | 588.75 | 427.63 | 0.826 | 1.000 | **no, underpowered** |

S = mean over the four T7 edge cuts (2740, 3140, 3852, 4389) of the circular distance to the nearest
boundary of that type, in runes. Lower = more aligned. For PAGE, LATTICE, SECTION, RED and DROPCAP the
real S is **larger** than the null mean, i.e. T7's edges are, if anything, slightly farther from those
boundaries than chance. We do not claim that; the test is one-sided and the p-values are 0.76-0.91.

## What this does and does not say

- **Pages.** The nearest page break to each edge is 80, 54, 90 and 87 runes away (typical page: 236
  runes, so the farthest a cut can be is ~118). T7 edges fall mid-page, on book pages 11, 12, 16 and 18.
  A session boundary that is a page turn is **excluded at the power below** for the four edges as defined.
- **Detectable effect, for the types with power** (null-side quantities only, `c22/null_quantiles.json`).
  To reach raw p <= 0.00125 (the worst-case Holm bar for one true type in a family of 8) the edges would
  have needed a mean distance of **8.9 runes for PAGE** (null mean 62.0), **73.9 for RED** (415.7), and
  84.0 for LATTICE / DROPCAP (367.8 / 427.6). The real values are 77.8 and 578.0 for PAGE and RED.
  An alignment of the strength a planted page-break pattern would show (self-test (a): detected 50/50) is
  therefore not present.
- **Dense types are weak instruments.** LINE (594 cuts, mean spacing 21.8) and SENTENCE (173) have null
  mean distances of 5.5 and 33.6 runes; the self-test shows that even a pattern snapped exactly onto a
  22-rune lattice cannot reach raw p < 0.01 (0/40). All four edges are within 1-11 runes of a line
  start and three of them within 3-16 runes of a sentence separator (descriptive, `results.json -> edge_locations`), but so is
  almost every position in this stream. LINE and SENTENCE non-alignment is **not** evidence of absence.
- **Sparse types are underpowered by construction.** LATTICE (17), SECTION (8), NUMERAL (6) and DROPCAP
  (13) cannot reach alpha = 0.01 after Holm over 8 types with a 4-edge pattern whose offsets are fixed.
  Their non-alignment is "no evidence", not a bound.
- **The family is the finish line, not the hypothesis.** A session mechanism for T7 is not refuted: it is
  only shown not to coincide, to within the resolution above, with these eight physical boundary types at
  the edge positions defined here. Doublet *site* positions are themselves a noisy proxy for where a rate
  changes (C5b measured that), so the true change points may lie anywhere between the preceding and the
  following doublet; this test uses the doublet sites only, as pre-registered.
- **Descriptive, not tested.** The 712-gap (cuts 3140-3852) spans book pages 12-16 and so contains p15
  (the grid page, the red title `FULM AEAYOEA` at 3603 and the lattice/`$` at the start of segment 15).
  Both internal edges are far from them (RED 463 and 229 runes). Containing a famous page is not a
  pre-registered alignment and is not claimed as one.

## Annotation gaps (what the outside challenge fills)

1. LINE, SENTENCE, LATTICE, SECTION and NUMERAL come from one transcription lineage (krisyotam). No page
   has had its line breaks re-read against the image by two independent readers.
2. The rune-line structure is the file's; the printed line count per page (12-13) is unverified, and
   margin furniture and folios are not recorded at all.
3. RED covers only the R44 census rule (>= 20 px components; one ink tone). 13 pages carry red.
4. `$` is unmapped (njloof #16); it is used only as round44's section delimiter.
5. Not annotated: p15 grid cell boundaries, other ornaments/chapter glyphs, illustration extents,
   image-level rune positions (needed for any geometric, not sequential, boundary).

## Validation of the map

`python challenges/c22/build_stream_map.py` asserts, before writing `stream_map.json`: the 55 per-page rune
counts equal `_common.unsolved_stream()` and round44 `channel.json` `page_lens`; page starts equal
`page_starts`; book-page numbering around the p50 gap (49, 51, 52); red title (3603) and the closing
word (12644) flagged red; and the `&` / `$` counts equal the raw marker counts in segments 0-54.

## Reproduce

```bash
python challenges/c22/build_stream_map.py
python challenges/c22_t7_location.py --self-test
python challenges/c22_t7_location.py --real
python challenges/c22/null_quantiles.py
```
