# L3 — RESULTS (written from the committed artefacts; no new runs)

_Round 28, lane L3, `seed(str)` semantics at dictionary scale.  The sweep finished on 2026-09-08
(`progress28.json`: `stopped: all-items-complete`, elapsed 7,828.7 s) and the pre-registration, the controls, the
hash-image gate and the per-item progress were all committed — but no `RESULTS.md` was ever written, so the lane
has been sitting in the ledger as "sweep finished, verdict missing".  This file reconstructs the verdict from the
artefacts in this directory.  **No decode was re-run to write it**; every number below is read from
`progress28.json`, `controls.json`, `control_e2e.json`, `hash_gate.json`, `subsumption.json` and `dict_meta.json`.

## Outcome

**NULL in every cell.**  The best pmax anywhere in the sweep is **6.3148** (`Graplin`, cell `r29_exact_t1c`)
against the frozen claim bars **7.3835 / 7.6342** (pair / exact) — a margin of at least 1.07, and no row reached the bar, so the
`FLAGGED-FOR-ORACLE` path never fired (`flagged_survivors: []`).

| cell | reducer | relation | tier | candidates | best pmax | best seed |
|---|---|---|---|---|---|---|
| `r29_pair_t0` | random29 | pair | 0 | 32,298 | 5.3150 | `204 966 278` |
| `r29_exact_t0` | random29 | exact | 0 | 32,298 | 4.9988 | `25 AUGUST 2012` |
| `grbmod_pair_t0` | grb5_mod | pair | 0 | 32,298 | 5.2915 | `BIBLE-DOUAY-RHEIMS` |
| `grbrej_pair_t0` | grb5_rej | pair | 0 | 32,298 | 5.2081 | `4397` |
| `shuf_pair_t0` | shuffle29 | pair | 0 | 32,329 | 5.3251 | `APOEMOFFADINGDEATHNAMEDF…` |
| `r29_pair_t1` | random29 | pair | 1 | 389,789 | 6.0952 | `sestole` |
| `r29_exact_t1` | random29 | exact | 1 | 389,789 | 5.7037 | `actaeonidae` |
| `r29_pair_t1b` | random29 | pair | 2 | 389,782 | 5.7584 | `UNDERLOOKER` |
| `r29_exact_t1b` | random29 | exact | 2 | 389,782 | 5.7581 | `IMPLORATORY` |
| `r29_pair_t1c` | random29 | pair | 3 | 389,772 | 5.9478 | `Galvanoplastic` |
| `r29_exact_t1c` | random29 | exact | 3 | 389,772 | **6.3148** | `Graplin` |

Total **2,500,207** candidate seeds across eleven cells, plus 31 corpus-excluded images dropped from tier 0
(`skipped_excluded: 31`, deliberate and recorded).

The right tail in the tier-0 histogram behaves as a null should: over 32,298 draws the counts fall
monotonically through 4.2 (21), 4.6 (5), 5.0 (2), 5.3 (1) — a maximum of 5.3 where a Gaussian would put the
expected maximum near 4.6, which is the DP's usual fat tail and not a signal.

## The gates, all passed before the sweep ran

* **Per-cell plant gate** (`controls.json`, 5/5 cells `pass`): the word `THE PRIMES ARE SACRED`, hashed under the
  pinned 2.7 string semantics, is recovered at **pmax 25.239 with recovery 1.000** in every cell, against bars of
  7.383–7.3835.  The control is 3.4× the bar, so the cells were powered to see a real key.
* **End-to-end probe** (`control_e2e.json`, 10 plants per cell): screen bar 5.0, and every plant passes screen and
  the three-clause stage-B gate with `end_to_end: true`, minimum stage-A pmax 17.931.  This is the *real* code
  path, not a reimplementation, which is the point of running it twice.
* **Hash-image pinning** (`hash_gate.json`): a real `python2.7` (2.7.18 amd64) binary hashed 1,500 sampled
  strings with **0 mismatches** against this lane's implementation.  The whole lane rests on emulating the
  pre-randomisation Python 2 string hash; this is the gate that says the emulation is the real thing.
* **Subsumption check** (`subsumption.json`): 200/200 string seeds produce keystreams identical to
  `init_by_array([hash32])`, i.e. the i386 image is a subset of the integer word space already swept by R27-S1
  (and by this project's clock and contiguous blocks), so it is *returned as subsumed* rather than re-swept.

## The dictionary

`dict_meta.json`: 1,213,552 raw candidates → 1,201,672 after dropping 11,878 hash-image collisions.  Tier 0 is a
32,329-item corpus-priority list (which is what this lane swept in five cells), tiers 1/1b/1c are the 389k
wordlist in lower, UPPER and Title forms (swept in six more).  The wordlist's sha256 is pinned in the file.

## What this does not cover

* **The dictionary is the boundary.**  The 2⁶⁴ amd64 image of `seed(str)` is not enumerable; what is closed here is
  "no string in this 1.2 M list", not "no string".  Any seed outside the list reopens the cell.
* **Two relations, three reducers.**  `pair` and `exact` only; `random29`, `grb5_mod`, `grb5_rej`, `shuffle29` on
  tier 0 and `random29` on the wordlist tiers.  A fourth reducer on tiers 1–3 was never run.
* **One construction.**  This is the keyskip/pair instrument; V-DELETE, V-SILENT and V-TWOLAYER remain unread by it
  (measured at 0–2.4 σ of blindness elsewhere in this project), so the null is a null under one transition model.
* **The scores are not comparable across lanes** without the bar in hand: `pmax` here is on a 0–28 scale with its
  own null, and it should not be mixed with the batched scorer's z used in this project's seed-space lanes.
