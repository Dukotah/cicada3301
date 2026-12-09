# PREREG: C11-construction key-family search on LP2: null of the max
Written 2026-11-30T03:27:13Z, BEFORE any null output was generated.

## Honest status
- The REAL search (search.py, 2,202 key jobs) was already run and its outputs seen (2026-11-30, ~01:45 UTC):
  real best screen score V-DELETE -3.838, V-SILENT -4.681; full-decoder stage 2 real best V-DELETE -3.817, V-SILENT -4.399.
  So this is a post-hoc null registered after seeing the real statistic. It cannot make a real hit look stronger;
  it can only show the real maxima are (or are not) where noise puts them.
- Scorer is English-only (4-gram on GP29 transliteration of English books). Any negative is an English-only negative.

## Statistic
For each variant (V-DELETE, V-SILENT): the per-section maximum of the screen score (best beam log-likelihood per printed rune,
beam 12, hidden depth 2, top-k 3/2, 60-rune prefix), maximised over the identical job set
(12 numeric streams x offsets 0-60; panel fwd/rev x 256 offsets; 958 Cicada-authored keys x offset 0;
 x {+k, -k} x {plain, Atbash}) at each of the 8 section starts.

## Null
The identical search (same code, same jobs, same section offsets) on a SURROGATE LP2: 12,956 uniform runes drawn under
LP2's own soft anti-repeat filter (redraw a would-be doublet with p = 0.813; seed 3301), so the surrogate matches LP2's
marginal and doublet statistics (a plain shuffle would add doublets and bias the null low under strict-filter decoders).
One surrogate realisation -> 8 null section-maxima per variant.

## Decision rule
- A real section is a CANDIDATE only if its section-max exceeds the largest of the 8 null section-maxima for that variant
  AND its full-strength decode (beam 320, depth 3) on 150 runes reads as English to a human.
- Otherwise the real search is reported as consistent with noise, with coverage and the measured screen recall
  (V-SILENT weakest correct key z=5.4; V-DELETE ~70% recall) stated alongside.
- Any candidate is flagged-for-oracle per HUMAN-ORACLE.md, never self-certified.
