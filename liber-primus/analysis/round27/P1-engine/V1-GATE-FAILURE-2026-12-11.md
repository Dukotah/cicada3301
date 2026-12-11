# V1 gate failure on a fresh host: the panel cannot be rebuilt here, and CY proves it

_2026-12-11. Found by rebuilding `grind27` and running its own gate, not by reading code.
`./grind27 --self-test` **FAILS** on this checkout: V1 = 8/64 vectors exact (worst
|Δpmax| 1.985), V2 planted = 17.9321066008507 vs ref 17.931158509762 (|d| 9.481e-4).
The sweep was therefore **not launched**, and R27-S2 stays parked at 44.14 % — a resumed
lane whose binaries disagree with its own frozen vectors cannot produce a comparable null._

## 1. The failure is in the panel, not in the cipher or the beam

Isolation, each step measured:

| check | result |
|---|---|
| ciphertext in `vectors.json` vs current corpus (`lib_numchannel.unsolved()`) | **0 mismatches** in `C_SCREEN` (120) and `C_HIT` (879) |
| decode structure per failing seed (C vs vectors) | `ptr 129/129`, `skips 10/10`, `nchars 150/150` — **exact** |
| `beam_score` (C vs vectors) | `dbeam = 0.000e+00` on every failing seed |
| `pmax` (C vs vectors) | off by 0.42–1.99 |
| Python reference (`P2-harness/pyref.py` → R25 pipeline verbatim) vs vectors | **exact** for seed 4156072673: pmax `0.8930802379349165`, beam `-7.203759209139643` |

So the engine decodes identically and the Python side reproduces the frozen truth. Only the
nine-register panel score differs.

## 2. Reproducing the C's arithmetic locates it exactly

Computing the C's own panel path in Python — 118 rune trigrams of the decoded plain, means
over the exported `panel_lm.f32`, z-normalised by the `MU`/`SD` lines of `engine.dat`:

| seed | C-style pmax | vectors pmax | z per register (C-style) |
|---|---|---|---|
| 4156072673 | **2.3329** (preg 6) | 0.8931 | `[0.50, 0.75, 0.06, **0.89**, -0.14, 0.15, **2.33**, 0.52, 0.35]` |
| 0 | 2.5785 (preg 6) | 2.4607 | `[1.52, 2.44, 1.67, -0.34, 1.98, 1.54, **2.58**, 1.11, 1.41]` |
| 4229592429 | 1.7960 (preg 6) | 1.2417 | `[0.83, -0.41, -0.27, 0.65, 1.24, 0.85, **1.80**, 0.79, 0.15]` |

Register 3 holds the **true** pmax (0.893 = the vector value), and **register 6 wins
spuriously in every case**. `pmax` is a max, so one inflated register silently becomes the
score: 2.333 − 0.893 = **1.44**, exactly the C's reported `dpmax`.

## 3. Why register 6 — the panel is a rebuild, and its CY corpus is a fragment

| i | register | MU (vectors.json) | SD | MU (panel.npz) | LM row mean | MU − LMmean | in σ |
|---|---|---|---|---|---|---|---|
| 0 | EN_MODERN | -1.992675 | 0.058274 | -1.991886 | -1.9923 | -0.0003 | 0.01 |
| 1 | EN_KJV | -1.985632 | 0.055954 | -1.985330 | -1.9858 | +0.0001 | 0.00 |
| 2 | LP1_REAL | -1.784191 | 0.036897 | -1.784337 | -1.7842 | 0.0000 | 0.00 |
| 3 | LATIN | -2.022767 | 0.059705 | -2.023030 | -2.0226 | -0.0002 | 0.00 |
| 4 | OE | -1.925304 | 0.059928 | -1.924896 | -1.9254 | +0.0001 | 0.00 |
| 5 | DE | -1.937212 | 0.049145 | -1.937467 | -1.9369 | -0.0003 | 0.01 |
| **6** | **CY** | **-1.986413** | **0.063620** | **-1.868342** | **-1.8681** | **-0.1183** | **+1.86 σ** |
| 7 | EN_HALFVOWEL | -1.923119 | 0.059832 | -1.935514 | -1.9366 | +0.0135 | +0.23 σ |
| 8 | EN_NOVOWEL | -1.809500 | 0.045561 | -1.809601 | -1.8094 | -0.0001 | 0.00 |

Eight of nine registers agree with the frozen constants to <0.0003. **CY is off by 0.1183
in μ = 1.86 σ**, and EN_HALFVOWEL by 0.23 σ — which is also why the *passing* seeds still
drift in the 3rd decimal rather than matching bit-exactly.

`panel.npz` is **gitignored** ("rebuildable"); the one on disk is dated 2026-12-10 07:20,
i.e. it was generated in this workspace. Its CY source (`build_models.py` →
`data/keys/welsh/welsh_mabinogion.txt`) is **15 666 bytes** — a fragment, not the corpus
behind the September panel. With a different amount of Welsh text the trigram smoothing
gives a different μ, and that is the whole discrepancy.

`export_data.py` then writes `MU`/`SD` from `vectors.json` (`panel_mu_n120`) while writing
`panel_lm.f32` from the rebuilt `panel.npz`. **The engine is therefore handed an LM and a
normalisation that come from two different panels** — the pairing is the bug's delivery
mechanism, and no sha check can catch it because the sha it verifies is self-generated.

## 4. Consequences

1. **The rebuilt instrument is a different instrument.** Its CY register is 1.86 σ hotter,
   so `pmax` is systematically inflated and CY wins the argmax. On a sweep this *raises*
   the candidate rate (costly, not dangerous: it cannot hide the true key) and it moves
   every Gumbel-derived bar, including the claim bars in `sweep_plan.json`. Any null
   produced with it would not be comparable to the September lanes.
2. **R27-S2 cannot be resumed here.** Its checkpoint at 44.14 % was produced with the
   original panel on the original host. Continuing from that cursor with a different
   instrument would splice two instruments into one coverage number.
3. **Python adjudication here is near-, not exact.** With the rebuilt panel,
   `adjudicate()` gives 2.4491544233259135 for seed 0 where the vector says 2.460673749327229
   (Δ 0.0115) — while still reproducing other seeds exactly. Any verdict computed on this
   host inherits that.
4. **Not affected:** S1's published closeout, and the standing OTP-class verdict. Those were
   produced on the host where V1 passed 64/64.

## 5. What would fix it, and the exact acceptance test

- **(a) Pin the panel.** Commit `panel.npz` (or at least `panel_lm.f32` + the MU/SD used with
  it) with its sha256 in the round's trust surface, and stop treating it as rebuildable.
  This is the only option that makes a fresh host reproduce the gate.
- **(b) Restore the CY corpus** (the full Welsh Mabinogion, not the 15 KB fragment), rebuild
  the panel, regenerate `vectors.json` from it, and **re-derive every bar** — then re-run
  the controls. This changes the instrument and needs the full gate again.
- **(c) Minimum consistency patch, not a fix:** make `export_data.py` take MU/SD from the
  same `panel.npz` it takes the LM from. That makes the engine self-consistent but still not
  the September instrument; it would still fail V1 against the frozen vectors, by design.

**Acceptance test, unchanged and non-negotiable:**
`./grind27 --self-test` must print `V1 vector parity: 64/64 ... -> PASS` and
`V2 planted screen ... |d| <= 1e-9 ... -> PASS`, and `--drill` must give 6.82583546184365.
Until then no lane may be launched or resumed on this host.

## 6. Named limits

- This is one host, one compiler (`gcc`, `-O3 -march=native -ffp-contract=off`), one
  rebuild. The failure is attributed to the *data* pairing, not to code drift: the same
  `grind27.c` reproduces the vectors exactly in register 3's value (0.8931), which a broken
  code path would not do.
- The CY diagnosis uses μ agreement across nine registers as the discriminator; it does not
  re-derive the September panel from scratch.
- Reopen trigger: a committed `panel.npz` (or full CY corpus) appears → rebuild, re-run
  `--self-test`, and if 64/64 returns, resume S2 from the 44.14 % cursor.
