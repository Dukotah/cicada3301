# Deviations from PREREG.md (sha 67a9a3f1…)

## D1 (2026-12-01, before any output of this search): dead-beam scoring fix in the shared decoder

This search uses `c11_rev2_scored.py` from `REPO/challenges/examples/`, which the PREREG does not stamp. On
2026-12-01 a defect was found there while running lane #26's V-SILENT half (see
`LP2-clues/lane26-family1-vsilent/DEVIATION.md` D1): a decode whose beam died scored its partial path over the full
window, exactly 0.0 when it died on the first rune, so wrong keys under V-SILENT outranked real decodes. The fixed
decoder (sha `7c1f87c2…15eabca`) scores a dead beam at −99 per rune.

- **V-DELETE:** unaffected, because the beam cannot die under mod 29.
- **V-SILENT:** this search would have had all-0.0 null bars without the fix.

No output of this search existed when the fix was made. At D1, `rpkf.py` and the stamped files were unchanged; D2 below changes `rpkf.py`, so
`night2.sh` will log a hash mismatch for it. That is expected and covered by D2.

## D2 (2026-12-02, before any output of this search): stage-2 picks cover every register

The PREREG says stage 2 runs on "the top 2 real screens per register whatever happens". The stamped `rpkf.py` kept only
each job's top 3 screens across all registers, so registers that never score high would get no stage-2 pick. The
same code in lane #26 gave stage 2 to only 3–5 of 11 registers. `screen_task` now keeps each job's top 2 per
register, which makes the global top 2 per register exact. Nothing else changed. `rpkf.py` sha `f03be32f…` became
`07b8b5e1…`.

## D3 (2026-12-02, before any output of this search): SWEEPROW persistence and resume

Doctrine R3 requires every sweep to persist a language-agnostic record per decode at sweep time. The maintainer called
this "non-negotiable" for C16 on #26 on 2026-12-01; this search ran under the same instrument, so it adopts the rule
before its first run.
- **Rows:** `rpkf.py` writes one SWEEPROW/1 row (with `degenerate`) for every screen decode, real and surrogate,
  via `analysis/round19/I2/adjudicate.py` on the decode's rune indices. They go to `OUT/sweep/<stream>.jsonl`, header
  first. That is 774,976 rows per stream, about 4.6 M and 0.65 GB per construction.
- **Kid:** `<stream>|<job index>|<sign>|<section>|<atbash>|<register>`. `OUT/jobs_table.json` maps each job index to
  its name, offset and wrap, because some Cicada key names contain arbitrary characters.
- **Header:** records the key space, decoder, LMs and surrogates (Q4's conditionals), plus `lane_window` = 240. The
  schema's own `window` stays the 32-rune `mds` window.
- **Post-pass** (`sweeprow_post.py`): validates every store and writes the header, the top 50 per statistic on REAL
  (with decode text) and per-stream histograms. Decodes under 3 runes (V-SILENT dead beams) are counted and left out
  of the histograms.
- **Not used in the decision.** The SWEEPROW statistics are persisted, not used in this PREREG's decision rule, which
  is unchanged.
- **Resume:** `RPKF_RESUME=1` reuses only complete streams made with the same decoder, LMs and scripts.
- **The SWEEPROW panel** is built locally as in `LP2-clues/lane26-family1-v2/PREREG.md` Q4: CY is round36's frozen
  bytes, and KJV and Mabinogion are the fallback copies. The header records every corpus hash.

`PREREG.sha256` stays as the original stamp. `DEVIATION.sha256` stamps the current files, and `night2.sh` checks that
one.

**Not test-run.** The user needed the CPU when this was written. The row and store code is the same as
`lane26-family1-v2`'s, which was tested on 1 keystream per construction (every store passed `validate_store`). The
rpkf-specific parts are untested: the kid format, `jobs_table.json` and the post-pass re-decode. A failure there would
stop that construction's search or post-pass with an error in its log; it cannot silently change a verdict.
