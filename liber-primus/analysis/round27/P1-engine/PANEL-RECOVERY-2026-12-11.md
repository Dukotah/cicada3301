# Recovering the panel: 8 of 9 registers rebuilt bit-exact, CY is lost by construction

_2026-12-11. Follows `V1-GATE-FAILURE-2026-12-11.md` (V1 = 8/64 exact, worst |dpmax| 1.985).
Result: **V1 = 55/64 exact, worst |dpmax| 0.738, V2 planted = bit-exact PASS**, and eight of the
nine panel rows are now **byte-identical** to the panel frozen upstream in Round 36. The ninth
(CY) cannot be recovered because its input file no longer exists anywhere — which is upstream's
own finding (R35-P1), independently reproduced here._

## 1. What was actually wrong: two inputs, not one

The failure note named one cause (the Welsh corpus is a 15 666-byte fragment). There were two.
`build_models.py` rebuilds the panel from nine register corpora, and three of them are gitignored
and therefore re-fetched on a fresh host. Two of those re-fetches had drifted.

| register(s) | input | was on disk | R19 pin | now |
|---|---|---|---|---|
| EN_MODERN, EN_HALFVOWEL, EN_NOVOWEL | `data/keys/mabinogion.txt` | 627 474 B | **617 362 B, sha 80dc6f0d** | restored, byte-exact |
| EN_KJV, LP1_REAL (backbone) | `data/kjv.txt` | 4 555 921 B | **4 436 268 B, sha 0f1a83cb** | restored, byte-exact |
| CY | `data/keys/welsh/welsh_mabinogion.txt` | 15 666 B (Wikipedia fragment) | 524 561 B, sha 4b3fd926 | substitute frozen upstream, 746 690 B, sha b2e16dcd |

The two English files are recoverable exactly, right now, from the sources the upstream record
names — `https://www.gutenberg.org/files/5160/5160-0.txt` and `/files/10/10-0.txt`. Both downloads
reproduce the pinned sizes **and** the pinned sha256 prefixes on the first try, so the drift was
a stale local copy (the R32 cache/epub substitutes), not a source that moved.

    curl -sSL -o data/keys/mabinogion.txt https://www.gutenberg.org/files/5160/5160-0.txt   # 617362 B, 80dc6f0d
    curl -sSL -o data/kjv.txt           https://www.gutenberg.org/files/10/10-0.txt         # 4436268 B, 0f1a83cb
    # CY: upstream's frozen copy, liber-primus/analysis/round36/P1-panel-r36/inputs_frozen/welsh_mabinogion.txt
    git show upstream/master:liber-primus/analysis/round36/P1-panel-r36/inputs_frozen/welsh_mabinogion.txt \
        > data/keys/welsh/welsh_mabinogion.txt                                             # 746690 B, b2e16dcd

`python3 build_models.py` (full 20 000 null draws, 27 s) then `python3 export_data.py` and
`./grind27 --self-test` in this directory.

## 2. The evidence that eight rows are now right

Two independent checks, both bit-level rather than statistical.

**(a) Against upstream's frozen engine input.** Round 36 froze `panel_lm.f32` (12 × 24 389 f32,
sha `e46d4bb7…`, `round36/P1-panel-r36/engine_inputs_copy/`). Its first nine rows are the same
nine registers in the same order, so they are a direct reference. Rebuilding here from the three
inputs above gives, per register, `max|Δ|` against that file:

| register | max&#124;Δ&#124; vs upstream row | Δmu (full build) vs `vectors.json` |
|---|---|---|
| EN_MODERN | **0.000000** | −0.000073 |
| EN_KJV | **0.000000** | −0.000308 |
| LP1_REAL | **0.000000** | +0.000362 |
| LATIN | **0.000000** | −0.000567 |
| OE | **0.000000** | +0.000246 |
| DE | **0.000000** | −0.001155 |
| **CY** | **0.000000** (vs upstream's substitute row) | **−0.011600** |
| EN_HALFVOWEL | **0.000000** | −0.000353 |
| EN_NOVOWEL | **0.000000** | −0.001062 |

Every row is bit-identical to upstream's, including the substitute CY row. The mu residuals for
the eight recovered registers are at the null-draw noise level; CY is not.

**(b) Against the frozen vectors.** `./grind27 --self-test` now reports

    V1 vector parity: 55/64 seeds exact (worst |dpmax| 7.385e-01, worst |dbeam| 0.000e+00) -> FAIL
    V2 planted screen: seed 777 pmax 17.931158509762 (ref 17.931158509762, |d| 0.000e+00) -> PASS

against 8/64 and worst 1.985 before. V2 — the planted-seed construct, which exercises the whole
quadgram→beam→adjudicate path — is now **exact to the last digit**. That is the strongest single
fact here: the decode, the quadgrams and eight of the nine model rows are all correct, and what
is left cannot be a coding error in the engine.

## 3. Why CY cannot be recovered, and why 55/64 is the ceiling

Round 19's Welsh input is `4b3fd926…`, **524 561 B**, and it is gone: not in this checkout, not in
`upstream/master`, not on any mirror. Upstream reached exactly this point in R35-P1, tried six
archive.org candidates and recorded the failure; the same file is the only thing R34-S1 named as
blocking a resume of R27-S2. Independently, this session tried three more (the archive.org
`pedeirkeincymabi00will_djvu.txt` at 769 060 B, sha `8da1e1dd`; upstream's frozen substitute at
746 690 B, `b2e16dcd`; and the 15 666 B Wikipedia fragment). Four Welsh files are in circulation,
none is the missing one:

| variant | size | sha256 (first 8) | CY mu |
|---|---|---|---|
| R19 pin (lost) | 524 561 | 4b3fd926 | **−1.9864127** (frozen in `vectors.json`) |
| upstream disk version (CRLF) | 761 030 | 624ffc97 | — |
| upstream frozen copy (LF) | 746 690 | b2e16dcd | −1.9980411 |
| archive.org Pedeir Keinc djVu text | 769 060 | 8da1e1dd | −1.9799027 |
| Wikipedia fragment (what this host had) | 15 666 | — | −1.8683417 |

The residual nine vectors are therefore not divisible without the missing file, and cannot be
attributed to "the CY row only": the C's pmax path runs through the pcon whitening, whose
coefficients come from the panel's 9 × 9 `corr` matrix, and `corr` is computed from null draws
through **all nine rows**. A wrong CY row contaminates the whitening of the other eight, which is
why the nine remaining failures are spread across `EN_HALFVOWEL`, `LP1_REAL`, `EN_NOVOWEL`,
`EN_KJV`, `LATIN` and `OE` rather than sitting on CY.

**Consequence, stated plainly.** The Round 19 gate is not reproducible on any host that does not
have a 524 561-byte Welsh file that no longer exists. `8/64` was never "our engine is broken";
the true state is "the pin is unrecoverable". Two things must not be done on the strength of it:

1. Do **not** resume R27-S2 from its parked 44.14 % checkpoint against this panel. A lane resumed
   with MU/SD/`corr` it was not scored under produces a null that is not comparable to its own
   head — the exact failure mode the gate exists to prevent.
2. Do **not** present 55/64 as "nearly passing". It is the arithmetic maximum under the recovered
   inputs, and upstream's governance answer (Round 36 `GATE-CHANGE.md`) is to retire this gate
   rather than chase it.

## 4. What replaces it

Adopt panel-R36, which is fully frozen and reproducible: 12 registers, 53 recorded inputs,
byte-identical under three hash seeds, and its power gate passes for every register at L=120 and
L=240 (bars **4.394** and **4.717**, both ≥ 0.90 power; `EN_NOVOWEL` is the weak cell at 0.917/1.000
at L=120). The engine inputs for it are frozen at
`round36/P1-panel-r36/engine_inputs_copy/` (`panel_lm.f32`, `engine.dat`, `grind27.c`).

Nothing else in this repository depends on the nine-register panel: the GPU lanes
(`analysis/lane_gpu_drift_kernel.py`, `lane_driver.py`) score with `lp.score`, not with the panel,
so their nulls and bars are unaffected by everything above.

**Named limits.** (i) The 8/9 bit-identity is against *upstream's Round 36 build of the same nine
rows*, not against Round 19's own `panel.npz` — no copy of that file survives, so this is the
strongest available reference and it is a downstream one. (ii) V2 being exact does not by itself
isolate CY, because V2's construct lives in the quadgram path; it shows the engine is sound, not
which register is wrong. (iii) A future host that finds `4b3fd926…` (524 561 B, Welsh Mabinogion
with `ch`/`dd`/`ll`/`ff`/`rh` digraphs) can close V1 to 64/64 by dropping it in and re-running the
three commands in §1 — that is the reopen trigger, and it is a single file.
