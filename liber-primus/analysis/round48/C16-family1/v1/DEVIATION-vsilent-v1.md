# Deviations from PREREG.md (sha 040730d3…979139)

## D1 (2026-12-01, ~18:40 local): dead-beam scoring fix in the scored decoder

**Found:** the first search attempt (started 14:32 and stopped at 18:2x because the PC was needed) had finished the REAL
stream and surrogate 7201. Inspecting its saved screens for a resume showed that 2,292 (stream, register) maxima were
**exactly 0.0**, in REAL and the surrogate alike. Real language scores about −2 per rune, so 0.0 cannot be a real score.
The defect was found from that impossible value alone. No real-vs-null comparison was made.

**Cause:** `c11_rev2_scored.py` (our scored copy of rev2, `challenges/examples/`). When no beam path can explain a
cipher rune, the loop `break`s and the function scored the surviving partial path over the full `len(C)`. That is
exactly 0.0 if it died on the first rune, and inflated if it died later, so a key that cannot explain the window scored
*better* than any full decode. Under V-SILENT this happens with wrong keys: a printed rune needs (c − k) mod 36 < 30,
and the hidden steps are top-k limited. Under V-DELETE (mod 29) a printed rune is always explainable, so the beam
cannot die. The V-DELETE half's 14,820 screens contain no 0.0 and have maxima of about −3.9, so the V-DELETE half is
unaffected.

**Fix:** a dead beam now scores −99 per rune, the decoder's existing no-beam floor, and returns `dead: True`. Decoder
sha `1a0a141f…58b3e6` became `7c1f87c2…15eabca`. Before the fix, the old 0.0 case (REAL, key
`gen_py27_r29|3301`, sign −1, offset 2, NORSE) scored 0.0; after it, it scores −99.0.

**Consequence:**
- the first attempt's screens are void and kept for the record as `out/screens-BUGGY-deadbeam*.json`;
- the gate (plants) and the full search are rerun from scratch with the fixed decoder;
- the PREREG's hypothesis, keys, windows, LMs, null and decision rule are unchanged.

## D2 (same time): resume option (bookkeeping only)

`LANE_RESUME=1` reuses streams already complete in `out/screens.json`, but only if `out/screens.meta.json` records the
same decoder, LMs, script and key count. Otherwise it refuses and rescreens. Screens are seeded per (stream,
keystream), so a resumed run is identical to an uninterrupted one. This was tested on a 1-keystream run cut after 2
streams: `results.json` and `screens.json` were identical to the uninterrupted run. `LANE_MAX_KS` exists for that test
only; it is unset in the real run.

**Disclosure:** those two test runs screened the REAL window with one keystream (`gen_py27_r29|3301`). Its stage-2
scores were −4.7 to −4.9, against plant 5th percentiles of −2.8 to −2.9: not language. This is part of the
pre-registered search anyway.
