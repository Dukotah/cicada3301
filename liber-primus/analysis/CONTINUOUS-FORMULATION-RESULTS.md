# Continuous-formulation lanes — results, with controls

_Written from the outside (an audit + extension pass over this repository, 2026-12).
Every number below was produced by the scripts named here and every lane was gated by a
plant-and-recover control before its null was allowed to count._

## Why a new formulation was needed

`R19-C2` records that **2,530,301,788 of 2,531,663,008** published derived-key decodes were
run at key offset 0, and that only **16 distinct key offsets** have ever been tested
(`{0,1,2,3,4,5,8,13,16,29,64,128,256,512,1024,3301}`). Every sweep therefore restarts the
key on every page. But `CAMPAIGN-IV` / `CAMPAIGN-XIV` conclude that the keystream is
**continuous across the whole book, with no reset at page joins**.

Those two facts are in tension, and the tension hides a whole formulation: if the stream is
continuous, the key index of page N is *not* 0 — it is everything consumed before it. This
document reports that formulation, tested for every generator family the repo considers
plausible — **a single beam pass over all 12,956 unsolved runes in book order**, with the
decoder tracking the key cursor internally.

Scope note: continuity cannot cross the AN END join. That page (73.jpg / LP2 56) is
ladder-solved starting at key index 0, and the totient-of-prime ladder at index 0 agrees with
itself at index 12956 on only **2.9 %** of positions (chance), so a stream that started at
book index 0 could not place AN END where its own solve puts it. Continuity is therefore only
testable *inside* LP2 0–54, which is exactly the target below.

## Protocol

- decoder: `round19/I1/driftbeam.beam_decode` (`pair` = keyskip2, and `drift` = permissive
  lam=12 where noted), `beam_w=64`, `want_path=True`
- control: an English book of the **same 55 page lengths** (self_reliance, offset 5000),
  enciphered with the *same generator* under this repo's own skip-by-two filter (supp=0.83),
  then decoded by the identical pipeline; recovery is measured on **rune indices**
  (`AGENTS.md` §4 — never on the transliteration)
- refuse rule: if any generator fails to recover the plant at ≥ 0.90, no null is reported
  for it

Controls observed (recovery of the planted book):

| generator | control recovery |
|---|---|
| totient-of-prime ladder / prime ladder | 0.9994 |
| Py2.7 MT `random29`, `grb5_mod`, `grb5_rej` | 0.9995 |
| Perl glibc `rand` | 0.9997 |
| TeX `pgf` / `randomtex` | 0.9999 / 0.9994 |
| glibc `random()` initstate128 / `drand48` | 0.9985 / 0.9996 |
| bash 4.2 / 5.1 `$RANDOM` | 0.9999 / 0.9992 |

`exact` (keyskip1) recovers the plant at **0.0377** — the repo's own round-18 found-error,
reproduced: the rigid instrument cannot recover a skip-by-two stream even with the right key.

## Results (all NULL)

| lane | decodes | best book score | median |
|---|---|---|---|
| prime / totient ladder × pair/drift × ±sign × atbash | 16 | −6.836 | −7.291 |
| Py2.7 MT × 31 Cicada phrases (str seeds) × 3 modes × 2 presets | 186 | −6.846 | −7.254 |
| Py2.7 MT × 102 page-derived seeds (full-page reductions + cumulative) × 3 modes | 306 | −7.254 | −7.311 |
| Perl glibc + TeX pgf/randomtex × chain seeds and period-correct default seeds | 404 | −7.252 | −7.312 |
| glibc `random`/`drand48` + bash `$RANDOM` × 48 seeds | 192 | see `cont4_results.json` | — |

Calibration for reading these: genuine English on this alphabet scores ≈ −4.2; this repo's
noise band is ≈ −7.5. No configuration came within 2.6 of the English band, and every head
(transliterated plaintext prefix) is gibberish.

## Two premises re-measured independently

1. **Global statistics reproduce:** IoC·N = 0.9999, 86 doublets = 0.664 % over 12,956 runes.
2. **The block is homogeneous:** per-page IoC·N ∈ [0.825, 1.099] against a 200-surrogate
   shuffle null with no page at |z| > 3; doublet χ² across the 55 pages = 66.2 at df = 54
   (p ≈ 0.13). There is no lighter pocket inside 0–54 to attack separately.

## Two instrument defects found on the way (both present at upstream HEAD)

1. `analysis/round22/C-literal-imperatives/imperatives.py::solved_key_stream()` returns
   `known_english(4000)`, i.e. `run_stats.english_baseline()` = `data/kjv.txt[5000:11000]` —
   the King James Bible, not the solved plaintext its docstring promises. X3b, the lane's
   only "the decrypted pages key the undecrypted ones" test, therefore ran a Bible running
   key. Patched here to read `SOLVED-PAGES.json` (which is *derived* by the rig, not
   transcribed).
2. `analysis/round26/C/sweep.py` escalates on `score >= SCREEN_BAR` with `SCREEN_BAR = 5.0`,
   while `beam_decode`'s score is a **negative** normalised quadgram log-probability. Its own
   committed `summary.json` records `best_screen_score = -6.5781` and
   `survivors_escalated = 0`: the path to `hitfn20` was unreachable, so the lane could not
   have flagged anything even on a perfect decode. Patched to rank-based escalation (top-25
   always adjudicated) plus the −5.5 English band; re-run gives **4,274 screens, 25
   adjudicated through `hitfn20`, 0 hits** — the null survives, but now it is evidence.

Also fixed: `src/lp/ciphers.py::_sieve_primes` was trial division (4,448 primes ≈ 0.41 s;
122,652 primes never finished, i.e. one book-length ladder was ungeneratable). It is now a
bytearray sieve — element-for-element identical, 122,652 primes in 0.08 s — which is what
makes the ladder lanes above affordable at all.

## Reproduce

```bash
python  lane_continuous2.py      # ladder family        + control
python  lane_prng_continuous.py  # Py2.7 MT, phrases    + control
python  lane_prng_chain.py       # Py2.7 MT, page sums  + control
python  lane_continuous3.py      # Perl + TeX           + control
python  lane_continuous4.py      # glibc + bash         + control
```

Each writes its own `cont*_control.json` and `cont*_results.json`.

## Lane 8 — does the keystream reset at page boundaries? (closed, negative, controls pass)

Every statistic in the rig is position-independent: IoC, entropy, the doublet deficit, the
difference profiles. All of them are blind to the one property that separates the two
formulations of "one stream":

| formulation | ciphertext | consequence |
|---|---|---|
| continuous | `c_i = p_i + K[i + k_i]` | within-page offset columns are uniform across pages |
| per-page reset | `c_i = p_i + K[(i - start) + k_i]` | every page shares `K[0..T)`, so offset column `t` is an **English-unigram sample shifted by one constant** |

This had never been tested, and it is the cheapest possible discriminator between them: take the
55 unsolved pages in book order, collect the rune at within-page offset `t` from each page (55
samples), subtract a candidate key prefix, and sum the English-unigram log-likelihood ratio
against uniform (`data/kjv.txt` letters → rune indices via `skipdecode.eng_to_idx`).

Instrument and its validation (`page_reset_test.py`, output `page_reset.json`):

* **positive control** — an English book of the same 55 page shapes, enciphered **with per-page
  reset** under the totient ladder and the rig's own skip-by-two filter (`p = 0.83`): detected at
  LLR `+191.98`, **z = +22.68**, `p = 0.005`, and it points at `totient_prime` ✓. The detector has
  the power to see a reset if one exists.
* **negative control** — the same book enciphered **continuously**: `z = −0.39`, `p = 0.652`, not
  detected ✓.

Target result, `T = 12` offsets × 55 pages = 660 runes, null calibrated by 400 simulations of
uniform ciphertext with the same page shapes (family-wise over the four hypotheses):

| hypothesis | LLR | z | p (family-wise) |
|---|---|---|---|
| `prime +` | −557.11 | −1.92 | 0.983 |
| `prime −` | −559.84 | −2.01 | 0.993 |
| `totient_prime −` | −565.26 | −2.18 | 0.998 |
| `totient_prime +` | −608.54 | −3.56 | 1.000 |

and, **without assuming any ladder** (best shift per column, the model-free version):
observed max column mean-LLR `−0.128` vs null `−0.197 ± 0.069`, **z = +1.01, p = 0.155**.

So the reset formulation is excluded not just for the ladder family but for *every* constant
shift per column. The significant negative for `totient_prime +` is not a lead: the offset-0
column shows no marker structure (24 distinct runes over 55 pages, max multiplicity 5, ≈ Poisson
noise), so it is the unigram model's own bias accumulating over 660 samples, and it lies *below*
the null, i.e. also not a reset.

Consequence worth stating plainly: the corpus is, on every statistic that can be computed without
a key, consistent with an ideal keystream. `page_reset_test.py` is therefore also the cheapest
existing test of the **page-order** caveat — a wrong book order cannot be detected from the
ciphertext, only from a successful decode, which is why the order remains an assumption of every
continuous lane (the rig's own and this one's) rather than a fact.
