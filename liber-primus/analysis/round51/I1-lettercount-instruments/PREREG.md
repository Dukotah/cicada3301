# R51 I1 LETTER-COUNT INSTRUMENTS — PREREG

_Written 2026-12-21, before any confirmatory measurement. Done before this file (build/smoke only, no power numbers read
beyond one smoke plant): `lw.py` (letter map + M3L encoder), `build_panel14.py` → `models/panel-r51-14.npz`
(sha `a4b0e669…`, 12-block of panel-R36 reproduced to 7e-9) and a one-plant timing smoke (EN_LETTER, bash seed
1350000000: pf_v4_12 passed, v3 pmax 16.3 L=120 under panel-R36). That smoke plant is excluded from the confirmatory
draws (different RNG seeds below)._

## Aiming Test
1. **Hit / would the instrument recognise it?** This lane is the instrument audit itself: does the standing chain
   (pf_v4_12 screen → beam_v3 `panel_max` under panel-R36 → bar of record `survivor12`) recognise a correct key when the
   plaintext is written one Latin letter per rune (R50-L3 M3L)? And does adding letter-wise registers change it?
2. **Measured fact raising the prior:** R50-L3 P1 (5/5 held-out texts, red-teamed): LP2's printed lengths are Latin
   letter counts; M3L is the only zero-parameter program fitting all but T7. So letter-wise plaintext is now the
   best-supported register.
3. **Bounded space:** a fixed plant design (below) + a fixed inventory of ledger rows (the LEDGER.json search terms in
   the task). No key space is swept.
4. **Three conditionals** of every number: key space = bash 4.2 orbit seeds (LP64/ILP32 alternating), the R41 control
   protocol; transition = `keyskip1` / `keyskip2` (beam_v3, lam_u 4, beam 400); registers = panel-R36 (12) and
   panel-R51-14 (12 + EN_LETTER + LA_LETTER).
5. **What changes:** each MEASURED-CEILING row's power statement either holds for letter-wise plaintext or is restated
   (proposed restatements only; LEDGER.json is not edited).

## Letter → rune map (fixed)
One Latin letter → one GP rune (22 runes used); K,Q→C, V→U, Z→S (panel folds, 1:1 so rune count = letter count);
Latin also J→I, Æ→AE, Œ→OE as two letters. Digraph runes never produced. Documented in `lw.py`.

## Registers (fixed, not tuned)
EN_LETTER: letter-wise self_reliance + mabinogion (the EN_MODERN sources/loader); LA_LETTER: letter-wise latin_218 +
latin_28233 (the LATIN sources). build_models_r36.build_lm, lambdas (0.70,0.20,0.09,0.01), first half of words trains.
Null calibration = build_models_r36.calibrate (20,000 × 14 lengths, seed 3301). Plant-only source KJV_LETTER
(letter-wise KJV, held-out half; NOT a register — the out-of-training-corpus English test).

## Plant design
Sources: EN_LETTER, KJV_LETTER, LA_LETTER held-out halves (letter-wise, true word starts known); reference
EN_DIGRAPH = the same held-out EN text with the panel's digraph map per word (`detectors.text_to_runes` per word).
Encoder: **M3L** (strict anti-repeat inside words, filter cleared at each true word start; keyskip1 advance 1,
keyskip2 advance 2). Secondary encoder for the screen only: R37's coin encoder (supp 0.83, no reset). Plant start at a
random word start; only filter = realised C[:40] doublet-free (as R41/R37).

## Measurements and fixed criteria
- **M-A screen power** (`screen_power.py`): 500 plants/source/relation/encoder; pass = either relation's threshold.
  pf_v4_12 as frozen (thr 7.4155/7.4412). pf_v4_14: same statistic, lse over 14 registers, thresholds re-set to the
  same per-relation FPR 0.0005 on 2^18 LP64 + 2^18 ILP32 wrong-key heads at the real C[:24] (`calib_pf14.py`;
  the same run must reproduce pf_v4_12's thresholds within ±0.15 or the calibration is reported as failed).
- **M-B wrong-key null** (`null14.py`): random bash seeds over the R41 prefix set, real LP2 head; survivors of pf_v4_12
  decoded under panel-R36, survivors of pf_v4_14 under panel-14, keyskip1+keyskip2, L=120 (target ≥2,000 survivors per
  panel) and L=240 (target ≥600). Harness validity: panel-12 survivor median at L=120 within ±0.15 of R41's
  2.809/2.828. bar14 (primary) = R41 bar of record + [Gumbel bar(panel-14 pop) − Gumbel bar(panel-12 pop)] from this
  run, at N=1e6 and at N=131,786 (R41 fit method, `round34/I1-v3-null/fit.py tailfit`).
- **M-C pipeline power** (`pipeline_power.py`): 60 plants per source × relation (M3L), R41 run_control path: 4096-seed
  chunk → screen → v3 at L=120 and L=240 on the true key → pass if pmax ≥ bar (N=1e6 bar of record). Standing
  pipeline = pf_v4_12 + panel-R36 + survivor12; new = pf_v4_14 + panel-14 + bar14.
- **Verdict rule per MEASURED-CEILING row family:** "power holds" if standing-pipeline path power on every
  letter-wise English source ≥ 0.90 at the row's L (Wilson point estimate) AND ≥ the row's stated power − 0.05;
  "margin shrinks" if it holds but median pmax − bar falls by ≥ 1.0 vs the EN_DIGRAPH reference; "falls below its bar"
  if path power < 0.90. LA_LETTER judged the same way against the rows' LATIN register claims.
- **Inventory (part 3):** every LEDGER.json row matching word-length / skeleton / W1 / (b′) / arrangement /
  word-indexed / R8 SKELETON / R45 / R46 / R47 / R41 W1–W4 / R37 U2b–U3 / R38-C2-G3; cheap ones re-run with
  letter-count semantics (each rerun states its own control), the rest listed with what changes.

Compute: one process at a time, OMP threads 1 (≤1.5 cores). No git commit. LEDGER.json untouched.

## Addendum A1 (2026-12-21, after calib attempt 1, before any plant/power number was computed)
Calibration attempt 1 (2^18/ABI) FAILED the pre-registered ±0.15 reproduction check for pf_v4_12 (a1 7.370 vs 7.415 ok;
a2 7.775 vs 7.441, off 0.33), although the frozen point's realised total FPR on that draw (8.96e-4) reproduces R37's
8.9e-4: the 0.0005 quantile of the a2 statistic is flat-tailed and noisy. Kept as `calib_pf14_attempt1_failedcheck.json`.
Change: 2^19 heads per ABI (R37's size), and pf_v4_14's thresholds are set by **matched FPR**: per relation, the
quantile of the 14-register statistic at the exceedance rate the FROZEN pf_v4_12 thresholds realise on the same keys.
The ±0.15 split-half check is still reported.

## Addendum A2 (2026-12-21, during M-B, no bar computed yet)
Wrong-key decodes cost ~3 s per survivor (both relations, L=120+240), so M-B targets are cut from 2,200 / 700 to
1,300 survivors per panel at L=120 and 450 at L=240. bar14 SE is reported by bootstrap; the decision rule is unchanged.
