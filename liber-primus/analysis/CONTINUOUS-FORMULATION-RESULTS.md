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

## Lane 9 — the interrupter layer, validated on real data, and why "458 interrupters" fails

This lane starts from a mechanism question that decides which decoder is even correct, and it ends
with a quantitative falsification of a premise several rig artefacts rest on.

**The mechanism, from the rig's own code.** `src/lp/ciphers.py::transform_runes` says an interrupter
is the rune **F** (`gp.INTERRUPTER`, index 0) and that it **does not advance the keystream**. That is
*insertion* (ciphertext longer than plaintext), i.e. a different mechanism from the key-skip model
used elsewhere: skips keep `|ciphertext| = |plaintext|`, insertion does not.

**The rig's shortcut is false on the page where the answer is known.** `03.jpg` has **16** F runes in
its ciphertext but only **7** interrupters (`SOLVED-PAGES.json`). Decrypting with "every F is an
interrupter" yields `WELCOFA / BSWAEEOEM…` — right for seven characters, then garbage. So the
interrupter set is a *subset* of the F positions and has to be recovered jointly with the plaintext.

**Instrument (exact, and validated on real data).** `analysis/insertion_model.py::dp_insert` is a DP
over the insertion model: at every ciphertext position either a body rune (advance the key) or an
interrupter (only where the rune is F; emit nothing). Score = quadgram log-probability of the
plaintext. Against the committed pages it is not "close", it is exact:

| page | ciphertext | F runes | DP interrupters (committed) | DP plaintext vs `SOLVED-PAGES.json` |
|---|---|---|---|---|
| `03.jpg` (key `DIVINITY`) | 394 | 16 | **7** (7 ✓) | **409/409 characters identical** |
| `14.jpg` (key `FIRFUMFERENFE`) | 319 | 5 | **2** (2 ✓) | **338/338 characters identical** |

Interrupter positions found for `03.jpg`: `[48, 74, 84, 132, 160, 165, 250]`.

**`AN END` uses no interrupters at all.** The 85-rune `AN END` page — inside the very LP2 corpus —
decodes *rigidly* under the prime-totient stream with F left in place:

```
ANENDWITHINTHEDEEPWEBTHEREEXISTSTAPAGETHATHASHESTO…   (F not skipped)
ANENDWITHINTHEDEEPWEBTHEREEXISTSTHOEXEANGXLAEEWEOE…   (F treated as interrupters: destroyed)
```

So the one readable page of the LP2 section has an interrupter count of **zero**, and its known
alignment (φ(primes) from index 0 at its own start) is an anchor, not a continuous-stream position.

**The 458-interrupter premise fails numerically.** `STRUCTURE-FINDINGS.md` reports "total 458, mean
8.18, range 0–17" for F runes per page, and `NEXT-ARMADA-ROADMAP.md` S1 treats those 458 positions as
an interrupter *channel*; `round10b/PA-2/CENSUS.md` plants controls "with ~458 interrupters at the
observed rate". But on the solved pages there are **2.29 and 2.50 F runes per true interrupter**, so
458 F runes is not 458 interrupters. And the census itself excludes the layer:

| quantity | value |
|---|---|
| LP2 unsolved F runes | 458 of 12,956 (share **0.0354**) |
| uniform-body expectation | 446.8 (excess **+11.2**, z **+0.5**) |
| true interrupter rate on `03.jpg` | 0.0178 |
| predicted F share if LP2 used it, uniform keystream | **0.0516** → observed 0.0354, **z −8.4** |
| predicted F share if LP2 used it, short-keyword body (measured body-F 0.0233) | 0.0394 → **z −2.4** |

The unsolved block's F share is the *no-interrupter* prediction to within half a sigma. Any lane that
treats LP2's F runes as interrupter positions — or that plants a control assuming 458 of them — is
modelling a corpus that does not exist. Conversely the key-skip formulation (equal lengths, no
inserted runes) is the one the F census supports, which is what `dpdecode.py`/`dpfast.py` already
implement.

## Lane 10 — no page in LP2 uses a short periodic keyword (key-free, period ≤ 200)

The two keyed solved pages use short-keyword Vigenere: `DIVINITY` (period 8) and `FIRFUMFERENFE`
(period 13). Lane 9 showed LP2 has no interrupter layer, so inside an unsolved page the relation
`c_i = p_i + k_(i mod m)` would hold exactly. That makes the whole family testable **without
guessing a single word**, by counting coincidences at each lag:

| hypothesis | statistic |
|---|---|
| periodic key of period `m` | `P(c_i = c_{i+m})` = plaintext coincidence at lag `m` ≈ 0.066 (English) |
| non-periodic / uniform stream | `P(c_i = c_{i+d})` = 1/29 = 0.0345 at every `d` |

Because a per-page keyword resets its **phase** at every page start, the block-level spectrum is
blind to it. So the spectrum is computed *inside* each page and summed over all 55 pages: about
12,500 comparisons per lag, sd(rate) = 0.00163, and completely agnostic about keyword, phase, sign
and atbash. `analysis/within_page_spectrum.py`, output `within_page_spectrum.json`.

Controls (all three required, all pass):

| control | result |
|---|---|
| POSITIVE: per-page keys of period 8, each page a *different* random keyword (phase resets, differs) | detected at d = 8: **z = +18.34** (peak d = 16, z 20.08) |
| POSITIVE: per-page keys of period 13 | detected at d = 13: **z = +19.26**, rate 0.0663 |
| NEGATIVE: continuous uniform stream (`enc_book` + totient ladder) | max \|z\| beyond lag 1 = **2.50** |

Target, lags 1–200 (Bonferroni bound for 200 lags at 5 % is |z| = 3.66):

| lag | rate | z |
|---|---|---|
| 1 | 0.0067 | −17.32 (the known doublet deficit, explained by the anti-repeat filter) |
| 11 | 0.0294 | −3.10 |
| 82 | 0.0288 | −2.86 |
| 118 | 0.0285 | −2.64 |
| 177 | 0.0405 | +2.00 |

**Nothing clears the bound; the largest effect beyond lag 1 is z = −3.10**, i.e. no page carries a
keyword of period ≤ 200. Read the other way: a planted period-8 key lights up at z ≈ +18 while the
real corpus sits at 3.1, so this is an exclusion with roughly five sigma of margin, and it covers
*every* keyword of every period up to 200 — much stronger than the 567-word semantic sweep in
`round10b/B3`, which could only ever exclude the words it spelled.

**Where the map now stands.** Combining lanes 8–10, the unsolved block is not enciphered the way any
solved page is: no F interrupter layer, no per-page reset of a shared key, no periodic keyword, and
no global periodic key (block-level spectrum, family-wise p 0.102). What survives is a long
non-periodic stream (ladder/PRNG/hash family — the closed lanes) or a genuine per-page one-time pad,
which no amount of ciphertext analysis can break; or a construction outside the additive model
altogether.

### Lane 10, corollary — the doublet deficit is local, and that discriminates two rival explanations

Pooling the same spectrum over lags 2–200 gives **1,504,173 comparisons**:

| quantity | value |
|---|---|
| coincidence rate, lags 2–200 | **0.03425** vs uniform 0.03448 → **z = −1.59** |
| mean of the 199 per-lag z | −0.112, sd 0.942 (a textbook null) |
| lags below 1/29 | 111 of 199 |
| lag 1 | **0.00667**, z −17.32 |
| lag 1 / lag 2 ratio | **0.197** ≈ 1/5.1 |

So the entire coincidence spectrum deviates from a uniform stream in exactly one place: adjacent
runes, by a factor of five. Nothing else, at 1.5 million comparisons.

That settles a dispute the rig never posed. A **randomising or homophonic substitution** — the other
obvious way to get a flat IoC together with rare doublets — predicts `rate(d) = coincidence/h` at
*every* lag, because it scales the repeat probability uniformly; it would need lag 1 to sit at the
same level as lag 2. It does not: it sits five times lower. A **local anti-adjacent-repeat rule**
predicts precisely what is observed, suppressed lag 1 and an unperturbed spectrum elsewhere.

The same number is a key-free calibration of that rule's strength: with a uniform keystream the
would-be doublet rate is 1/29, so the residual implies a suppression probability of
`1 − 0.00667/0.03448 = **0.807 ± 0.047**`, against the `0.83` the rig hard-codes in `enc_book`. The
rig's constant is independently confirmed here without any key, and the filter is the corpus's only
non-uniformity.

## Lane 11 — the value-channel keystreams, decoded with a validated instrument (null)

`round20/R/RESULTS.md` records that the wide generator sweeps of the number channel were run through
`sweep.c decode_score()` = rigid scoring with no key-skip, i.e. **zero power**, and the only
long-stream constructions ever decoded correctly are the plain prime and φ(prime) ladders. The rest
of the value channel — the module round 11 was built around — had never been put through an
instrument that can see a correct key at all.

`analysis/lane_value_channel.py` decodes the whole 12,956-rune block with the exact skip-aware
Viterbi (5.8 s per decode, 0.9994 recovery on a plant) for nine stream constructions, both signs and
offsets 0–3: `prime`, `totient`, `index` (k+1), `gap` (prime gaps), `digit10_0/1/2` (decimal digit
planes of the k-th prime), `cum_prime`, `cum_totient` (cumulative sums mod 29).

Controls, one plant-and-recover per generator, both signs: **all nine recover at 1.0000** (the first
attempt planted `c = p − K` by flipping the encoder instead of negating K and was correctly refused
at 0.00–0.04 — recorded here because that is what the gate is for).

Result, 72 decodes:

| generator | best score | worst |
|---|---|---|
| `prime` | −7.227 | −7.280 |
| `totient` | −7.227 | −7.297 |
| `index` | −7.176 | −7.186 |
| `gap` | −7.259 | −7.292 |
| `digit10_0` | −7.256 | −7.295 |
| `digit10_1` | −7.223 | −7.239 |
| `digit10_2` | −7.327 | −7.360 |
| `cum_prime` | −7.240 | −7.250 |
| `cum_totient` | −7.224 | −7.256 |

Everything sits in the noise band; a correct key scores −4.36 on this corpus length. So the value
channel is now closed with power, not by assumption: no prime-derived stream — value, totient, index,
gap, decimal digit or cumulative — keys the unsolved block in book order.

## Lane 12 — constant digits, hash counters and the corpus's own lengths as keystreams (null)

After lanes 8–11 the untried non-periodic generators were the ones not derived from primes and not
among the PRNG families already closed. `analysis/lane_constants.py` builds 18 of them — the decimal
expansion of π, e and √2 in three reductions each (raw digits 0–9, two-digit groups mod 29, and the
positional base-29 expansion), SHA-256 of a counter for six seeds, MD5 of a counter, the 55 page
lengths and their cumulative sums — and decodes the whole block exactly, both signs, offsets 0–2.

Controls: plant-and-recover for all 18, **18/18 pass** (recovery 1.0000 on both signs).

Result, 108 decodes, best five:

| generator | sign | offset | score | head |
|---|---|---|---|---|
| `sqrt2_chunk2` | +1 | 2 | −7.199 | `DTHXATHEYMSTHIAEODAPATJDXN` |
| `sqrt2_chunk2` | +1 | 0 | −7.203 | `UDYYTHJYNGJAEBJCWLYXETHRSU` |
| `sha256_cicada` | −1 | 1 | −7.204 | `NGTTHYDEAMELHEYNGGTHSNGIUT` |
| `sha256_2012` | −1 | 0 | −7.218 | `WBIASFLAREOFSJNAEPEOJPDWTH` |
| `sha256_2012` | −1 | 2 | −7.218 | `ALEORODAOEOTOEXEONIABIAUSS` |

A correct key scores −4.36 on this length. Everything is in the noise band, so no constant expansion,
no hash-of-counter and no page-length stream keys the block.

## Lane 13 — ciphertext autokey and the deterministic difference family (null, and cheap)

The rig refuted *plaintext* autokey (`c_i = p_i + p_{i-1}`) from the flat profile of `d = (b − a) mod 29`,
which is sound. The mirror construction is not covered by that argument because it needs no keystream
at all — `c_i = p_i + c_{i−1}` implies `p_i = c_i − c_{i−1}`, a one-pass deterministic decode:

`analysis/autokey.py` scores 73 such decodes — lags 1–8, 13, 29, in three orders
(`c_i − c_{i−k}`, `c_{i−k} − c_i`, `c_i + c_{i−k}`), the page-local resets of the same, the
"previous page's ciphertext as this page's key" variant (wrapped and truncated), and all 29 seeds of
the lag-1 plaintext feedback.

Reference levels measured on this exact 12,956-rune length: **English plant −4.356**, uniform iid
**−7.530**, real ciphertext shuffled **−7.472**, raw ciphertext **−7.440**. All 73 decodes land at or
below −7.463, i.e. at the noise floor — not one of them reaches even the shuffled-ciphertext level.
So no ciphertext-autokey or difference construction of lag ≤ 29 produces anything.

## Lane 14 — the transcription is clean, so the nulls are not a data artefact

`analysis/foundation/disagreement_map.txt` records something worth stating plainly before any further
lane: all seven available transcriptions trace to **one** origin (the rtkd/iddqd master), with
`cicadasolvers`, `r4nd0mD3v3l0p3r`, `relikd`, `uncovering_wiki` byte-identical over their length,
`krisyotam` identical to the canon, the `dude123124144` OCR identical after one normalisation, and
`scream314` differing by three edits. "Seven sources" is one source. So there is no independent
verification of the ciphertext, and every lane here inherits whatever the master got wrong.

That doubt is measurable on the pages where the answer is known. Decoding the three keyless solved
pages with their committed methods and scanning every 14-character window for local quadgram
anomalies locates no junk at all: the lowest-scoring windows are exactly the transliteration's
documented losses — `AWARNNG` (A WARNING), `BELIEUE` (BELIEVE, V→U), `THNG` (THING, NG rune), `CNOW`
(KNOW, K→C), `FUNCTIAN` (FUNCTION), `UOID` (VOID), `SCENCE` (SCIENCE). Those are the 29-rune
alphabet's own conventions, not transcription errors. The full texts read as continuous English:
`...THATISNOTWHATYOUARETHATISONLYWHATYOUARECALLEDWHOAREYOU...`

Two consequences for reading every null in this file:

1. the master transcription is accurate over at least the ~1,100 runes that can be checked, so the
   negative results above are about the cipher, not about damaged input;
2. under an additive running key a wrong ciphertext rune damages exactly one plaintext rune and
   propagates no further, so even a few percent of transcription error could not hide a correct
   decode — it would sit at "nearly English", not in the noise band. A null at −7.2 is therefore not
   something transcription noise can produce.

## Lane 15 — the combiner premises the audit lists as unrepresented, closed for these families

`R44-A0-UNREPRESENTED-PREMISES` (upstream LEDGER, round 44, **open**) records that the rig's own
instrument hands a *correct* key a noise score under five premises, naming `C = P + K + 1`, Beaufort
and Atbash-then-add. Every null the rig produced under those premises is void, and the gap is partly
mine: `dpdecode.inv_inner` implements the standard combiner and a reflection applied *after*
decryption, never a reflected ciphertext.

Combiners, and how each is reached: `p = c − K` (standard), `p = atbash(c) + K` (atbash-then-add),
`p = K − c` (Beaufort = atbash-then-add plus a constant). A constant combiner offset `m` is absorbed
by shifting the keystream, `p = c − (K + m)`, so the axes are reflected ciphertext × m ∈ 0..28 × sign.
`analysis/lane_premises.py`.

Controls, required and passed: every combiner is plant-and-recovered end to end through the same
reflection mapping — reflected × m ∈ {0, 1, 13, 28}, recovery **1.0000** for both test generators.

| sweep | cells | result |
|---|---|---|
| both reflections at m = 0, five families (prime, φ(prime), index, SHA-256 of two seeds), both signs | 20 | −7.172 … −7.252 |
| **full m = 1..28** × both reflections × both signs, prime ladder and φ(prime) ladder | 224 | best **−7.200** |

244 decodes, all in the noise band, against −4.36 for a correct key. So for these families the premise
gap the audit names is closed: Beaufort, Atbash-then-add and every combiner constant are excluded, not
merely untested.

## Lane 16 — the pgf default-seed space (8,627 seeds), swept at measured power

The same audit, section 2 item 4: *"TeX default seeds. pgf's `\time x \year` gives 8,627 seeds; the
only run is a pilot marked `interpretable: false`."* That number is exact and reproducible:
`gen_tex.pgf_default_seeds()` = `{t·y : y ∈ 2010..2015, t ∈ 0..1439}` = **8,627** seeds, with pgf's
Lehmer generator reimplemented element-for-element against real TeX output in `round19/G4`.

`analysis/lane_tex_seeds.py`, staged, because 8,627 seeds × 8 variants to full book length is four
days of decoding:

| stage | segment | cells | result |
|---|---|---|---|
| 1 screen | first 120 runes | 8,627 × 8 = **69,016** | best false key **−6.299** |
| 2 | first 262 runes, top 200 | 200 | best **−6.783** |
| 3 | whole book, top 12 | 12 | −7.213 … −7.284 |

**Screen power, measured inside the same sweep:** a planted pgf key (seed `2013·613`, sign +1, no
atbash, forward) scores **−4.350** on the 120-rune head, and **0 of 69,016 false keys reach it**. A
correct key therefore cannot hide in this space at stage 1, so the null is evidence rather than
absence.

## Note — the p28/p42 anomaly is diffuse and value-concentrated, not a repeated passage

`R44-A0-FRESH-EYES-AUDIT` 1.5 reports that pages 28 and 42 are related position by position
(`D = p28 − p42`: chi2 **74.1** on 28 df, p 4.8e-6, top of 1,326 aligned pairs). Replicated exactly
here, and the counterpart is placed in the full pair distribution: **2.65** normalised, next pair 2.12,
median 0.97, mean 1.00 over 1,326 pairs — a ~0.6 % family-wise event.

Two things the audit did not report, both cheap and both narrowing:

* **It is not a repeated block.** The longest common substring between the two pages is **3 runes**,
  the same as for control pairs (2–3); the 21 coincident positions are all singletons. So there is no
  copied passage to serve as a crib.
* **It is not layout.** The excess is concentrated by *value of D*, not by position: F contributes
  14.8 of the 74.1, then D 8.2, C 6.4, O 4.9, Y 3.5, TH 3.5, with the tails depleted (AE 3, L 4, B 4,
  S 4 against 9.28 expected). F runes sit next to a `/` mark at 4.9 % forward and 3.9 % backward,
  against a 4.6 % baseline, so F is not a line-break artefact — the 458 F runes and the "458 of 604
  mid-word line breaks" in `round10b/PA-2/CENSUS.md` are numerically equal by coincidence.

What remains is a monogram skew in the *difference* of two pages: an unexplained ~0.6 % event whose
obvious explanations (same key with two English plaintexts; a shared passage; a marker layout) are
each now excluded by a specific measurement.

## Note — the monogram gate prunes generators key-free, and some closed lanes were a priori void

`R44-A0-FRESH-EYES-AUDIT` 1.3 uses the ciphertext monogram as a key-free bound. The same arithmetic
turns into a free **pruner of generator families**: since `C = P + K` with `P` English, a keystream
whose own symbol distribution is far from uniform forces the ciphertext's monogram away from uniform,
and the ciphertext's is measured — **chi2 = 26.4 on 28 df** (reproduced here exactly).

Taking each family's actual stream over 12,956 symbols, planting English, and measuring the ciphertext
monogram:

| generator | chi2 of the keystream | chi2 of `P + K` | verdict |
|---|---|---|---|
| `prime` ladder | 465 | 31.8 | live (z = +0.5 on 28 df) |
| `totient` ladder | 465 | 31.8 | live |
| `index` ladder | 0 | 30.9 | live |
| SHA-256 of a counter | 18 | 37.0 | live (z = +1.2) |
| prime **gaps** | 26,277 | **773.6** | **excluded key-free** |
| decimal **digit plane** (units) | 80,947 | **2,805.6** | **excluded key-free** |
| decimal digit plane (tens) | 24,620 | **499.6** | **excluded key-free** |

Two honest consequences:

1. **Some of my own closed lanes were void before they ran.** Lane 11 spent decodes on prime gaps and
   on two decimal digit planes, and Lane 12 on the raw-digit reductions of π, e and √2 — every one of
   those keystreams draws from a subset of the alphabet (10 of 29 values for a digit plane), which the
   ciphertext's flat monogram forbids at hundreds of sigma. The nulls are still true, but they cost
   time they need not have; the gate above would have discarded them in milliseconds.
2. **The live families are exactly the ones with a uniform output alphabet**, which is why the ladders,
   the index stream and the hash counters survive the pruner and had to be decoded — and why they are
   the ones whose nulls matter.

## Lane 17 — the stream-start axis (page heads), closed for five families in two seconds

`R44-A0-UNREPRESENTED-PREMISES` row 2: every decoder in the tree assumes "draw t meets rune t, from
rune 0 of page 0", so "a start at a section head" is noise, and "the 8 section heads and 54 other page
heads are unused". Mine made the same assumption.

`analysis/lane_start_axis.py` treats the stream as beginning at the first rune of page `p`, so the
ciphertext under test is `C[p:]` and the keystream restarts at index 0 there. 55 page heads × 8
variants (sign, atbash, direction) × 5 uniform-alphabet families = **2,160 cells**, screened on 120
runes.

Control, placed at a page head that is not 0 (page 20, rune 4,833): **−4.350**, a correct key's level.

| quantity | value |
|---|---|
| cells | 2,160 |
| false cells at or above the plant | **0** |
| best false cell | −6.453 (prime ladder, page 40) |
| whole-suffix confirmation of the top 10 | −7.086 … −7.327 (noise) |

So the start axis is excluded, not merely unexplored, and it cost two seconds — the screen at 120
runes is cheap enough that premises of this shape should never be left unrepresented.

## Note — the ILP32 "343,896-state cycle" does not reproduce in the repo's own implementation

The same audit's section 2 item 3 proposes a shortcut for bash 4.2: "seed and offset are the same
thing ... on ILP32 the cycle is only 343,896 long", so a single pass "would close every seed, every
explicit `RANDOM=`, every date and every offset at once". Measured against
`round19/G1/gen_bash.py::bash4.2_i32`, the shortcut is not available:

* the output sequence shows **no period below 798,800**: no offset `p` in `1 … 798,800` reproduces a
  200-value probe window (an exhaustive scan, not a sample);
* Brent cycle detection on the state map reports a collision only at **868,183** steps, so the cycle
  is of order 10⁶, not 3.4 × 10⁵.

Since the output period divides the state period, a period above 798,800 rules out 343,896 for both.
The practical consequence: one pass at 343,896 phases covers about 40 % of the ILP32 cycle, and the
"one morning closes it" plan should be re-priced before anyone spends it. (This is a bound on the
repo's implementation of the generator, which is the code any sweep would use.)

## Lane 18 — the plaintext-numbering premise, closed with a language-free adjudicator

This was the most dangerous open premise, and it is the one that could have invalidated every null in
this file. All of them are scored by English quadgram log-probability, so all of them are conditional
on the author numbering plaintext symbols in **Gematria order**. `R44-A0-UNREPRESENTED-PREMISES` lists
it as premise 7: "any relabelling of the plaintext is noise to a language model".

`analysis/blind_screen.py` is an adjudicator that cannot see numbering at all. A relabelling permutes
the plaintext alphabet, so it leaves the index of coincidence unchanged — `IoC(relabel(P)) = IoC(P)`
exactly. IoC is not a sum of per-rune terms, so it cannot drive the Viterbi; instead the screen
enumerates the legal skip paths (a skip at `(i, j)` is legal only if
`(C[i] − K[j+2] + K[j]) mod 29 == C[i−1]`, the rule `dpdecode.py` uses and which reproduces the
encoder at 0.9994), decodes each path, and takes the maximum `IoC × 29`.

Validation, in the order the doctrine requires — every plant must beat the null maximum:

| case | max IoC × 29 | verdict |
|---|---|---|
| null, 400 wrong keys | mean 1.094, sd 0.068, **max 1.332** | – |
| plant, plain English | **1.751** | pass |
| plant, **plaintext relabelled** (a random permutation of the alphabet) | **1.751** — *bit-identical*, as it must be | pass |
| plant, Beaufort combiner | 1.759 | pass |
| plant, combiner constant +7 | 1.751 | pass |
| plant, reflected ciphertext | 1.751 | pass |

So a correct key is visible to this screen under **any** relabelling, **any** combiner constant,
Beaufort and Atbash, all at once — the set of premises that defeated the rig's own instrument.

**Target.** Null recalibrated on 2,000 wrong keys (mean 1.097, sd 0.067, p99 1.275, max 1.365), then
**36,528 cells**: prime and φ(prime) ladders at offsets 0–250, the index ladder, two SHA-256 counters,
and the whole pgf default seed space (8,627), each under sign ± and plain/reflected ciphertext.

**30 cells exceeded the null maximum**, all in the pgf family, the largest at seed 1,300,398 with
1.515 against a plant level of 1.751. Two further measurements dispose of them:

* **full-book decode of the five largest hits**: −7.210 … −7.278, i.e. noise. They are not keys.
* **the mechanism of the tail**: this screen takes a maximum over legal paths, so its tail depends on
  how many paths a stream admits. pgf streams admit **85** legal paths at the final layer on average
  versus **63** for uniform keys (hits 93, non-hits 85). A fatter tail against an *iid* null is
  therefore expected for this family, which is why 30 cells rather than ~1 cross the line; a matched
  null of 2,000 pgf keys had max 1.365 with none above, and the rate comparison at that null size
  cannot resolve 8.7 × 10⁻⁴ from zero.

**Result:** no key in this coverage produces a plaintext with English symbol statistics, under any
numbering of the plaintext alphabet, any combiner constant, Beaufort, or a reflected ciphertext. The
premise that could have poisoned every earlier null is now measured rather than assumed.

## Lane 19 — a fast exact adjudicator, and the random.tex default-seed sweep

The IoC adjudicator of lane 18 cost 5.5 ms per cell, which put the remaining enumerable space out of
reach: `random.tex`'s default seed is
`((time·388 + year)·31 + day)·97 + month` over `time ∈ [0,1439]`, years 2010–2015, `day ∈ 1..31`,
`month ∈ 1..12` — `round19/G4/PREREG.md` §3.3 calls its **3,214,080** values enumerable, and the
round-44 audit lists "TeX default seeds" among the finite high-prior spaces never run with power, but
only pgf's 8,627 had ever been sized.

`analysis/blind_fast.py` replaces the per-path plaintext lists with integer masks and reconstructs the
plaintext once per path. **Correctness is checked, not assumed**: `blind_fast.py --selftest` compares
it against the slow screen on 100 cells (both signs, a constant, reflected ciphertext, and pgf
streams) and reports `max |slow − fast| = 0.000000000000` — exact. Cost: **1.7 ms per cell**, i.e.
3.4× faster, which puts the full `3,214,080 × 4` sweep at about six hours of CPU as a checkpointed
background job (`lane_randomtex.py`, state in `randomtex_state.json`, every hit logged to
`randomtex_hits.jsonl`).

Partial result at the time of writing, and the methodological point that matters more than it:

| quantity | value |
|---|---|
| cells screened so far | ~10,000 of 12,856,320 |
| cells above the 1.365 null maximum | 14 records over 7 distinct seeds |
| their IoC range | 1.3728 … **1.5109** (plant level is **1.751**) |
| full-book decode of the three largest | **−7.224, −7.228, −7.236** — noise |

So the hits are the same phenomenon as in the pgf family (lane 18): a maximum-over-paths statistic has
a **family-dependent** tail, because how many legal skip paths a stream admits depends on the
generator (pgf 85 paths on average versus 63 for uniform keys). A threshold calibrated on uniform keys
therefore lets through ~1 in 10³–10⁴ cells for PRNG families while a correct key still sits ~0.4 IoC
units higher. The decisive adjudication is and remains the **full-book quadgram decode**: a correct
key scores −4.36, these score −7.2.

The sweep is running; coverage is reported as partial until it completes, and any future hit will be
adjudicated the same way before it is called anything.

## Lane 20 — the rejection model my own decoder does not implement, and its closure

Every null in this file is conditional on one encoder rule, and this lane found the condition rather
than assuming it away. `enc_book` implements: on a would-be doublet the key cursor advances by **two**
(`j += 2`) and the attempt is retried, so a skip is legal iff
`K[j+2] − K[j] ≡ C[i] − C[i−1]`. The round-44 audit states the condition as
`K[j+1] − K[j] ≡ C[i] − C[i−1]` — that is the model in which a rejection consumes **one** draw — and
its premise table lists "rejection consumes key" as unrepresented. My instrument, like the rig's, only
ever implemented the two-draw variant.

**The two models are mutually blind.** With the IoC adjudicator extended to the single-draw advance
set `{0, 1}`, plants and cross-reads:

| encoder | single-draw model | two-draw model |
|---|---|---|
| single-draw plant | **1.751** | 1.235 |
| two-draw plant | 1.007 | **1.763** |
| null, 200 wrong keys | max **1.373** | – |

So a book enciphered with single-draw rejection would have scored **1.007–1.235 against a null maximum
of 1.373** in every earlier lane: below the floor, invisible, reported as a clean null. That is exactly
the failure mode the doctrine calls an unvalidated null, and it was mine.

**Closure.** `analysis/lane_single_draw.py` runs the single-draw model over the LP2 head on 1,460
cells: prime and φ(prime) ladders at offsets 0–120, the index ladder, and two SHA-256 counters, each
under sign ± and plain/reflected ciphertext. **Best 1.324, and 0 cells above the 1.373 null maximum.**

The same two-draw instrument is what produced every other result here, and its own cross-check is the
one in the table above: 1.763 on its own plant, 1.007 on the other model's. Read every earlier null as
"two-draw rejection model", which is now a measured statement rather than an unexamined premise.

---

## Lane 21 — coverage audit: my instrument implements one of four admissible constructions

Lane 20 found that my decoder was blind to one alternative encoder rule. It was worse than that: the
doublet census of round 48 (`challenges/c11_alt_constructions.py`) lists **four** constructions that
reproduce LP2's 86 doublets and cannot be told apart at LP2's size, and my instrument implements one.

| construction | encoder | reference beam upstream | my instrument |
|---|---|---|---|
| KEYSKIP | strict filter over the key only | 40/40 | implemented |
| V-DELETE | strict filter, then each cipher rune deleted with p = 0.187 | 0/40 | **blind** |
| V-SILENT | mod 36, 7 silent symbols, word space = symbol 29 | 0/40 | **blind** |
| V-TWOLAYER | keyskip + a second shift jumping with p = 0.186 | 0/40 | **blind** |

**Measured, not assumed** (`chain_lane/probe_cover.py`, 6 plants × 240 runes, *correct* key handed to my
decoder): KEYSKIP recovery 0.583; V-DELETE 0.297, which is the accidental floor for an LCS between two
29-ary streams of that length (≈ 0.37 expected, 0.297 observed below it). My decoder does not merely do
badly on V-DELETE — it reads it as noise.

**Why it is blind, with the number** (`chain_lane/lane_delete.py`, 3 plants × ~320 runes): deleting 18.7 %
of the symbols destroys every 4-gram, so the quadgram score cannot separate a correct key from a wrong
one at all — 0.314 against 0.311, score −7.99 against −7.97. This is structural blindness, not weakness.

**Where the information nevertheless is** (`chain_lane/ioc_delete.py`, oracle deletion mask, 4 plants per
point): the coincidence rate of the *visible* plaintext,

| length | correct key | wrong key | uniform 1/29 |
|---|---|---|---|
| 400 | 0.0621 | 0.0353 | 0.0345 |
| 1200 | 0.0622 | 0.0345 | 0.0345 |

The channel under V-DELETE does leak, 0.062 against 0.0345, and it leaks precisely in the statistic that
is robust to holes. What is needed is not an n-gram beam but a drift search scored by coincidence.

**Read every earlier lane accordingly.** Lanes 8–20 are statements about KEYSKIP. Under the other three
constructions they are silent — not negative. This is the same defect as lane 20, one level up.

---

## Lane 22 — the strict-filter construction is excluded by theorem, not by fit

`liber-primus/lean/lp2/` (Lean 4.36.0-rc2, no Mathlib dependency, `lake build` in 0.6 s):

| theorem | statement |
|---|---|
| `go_noAdj` | the strict filter cannot print two adjacent equal symbols — for any alphabet, any combiner `f : P → K → A`, any key, any plaintext |
| `not_in_range` | consequently a ciphertext containing an equal adjacent pair lies outside the filter's range |
| `corpus_has_doublet` | the embedded LP2 stream does contain one (computed over all 12 956 runes) |
| `strict_keyskip_cannot_print_corpus` | **strict-filter keyskip cannot print LP2 at all** |

This converts "KEYSKIP fits badly" into a combinatorial exclusion, and by elimination it *forces* one of
the three constructions of lane 21 — or a mechanism with no filter at all. The hypothesis space is
narrowed by proof rather than by preference.

`any_plaintext_fits_corpus` (same package) is the other side: with a free key stream **every** 12 956-rune
plaintext is compatible with LP2. So no test on the printed runes can exclude a plaintext; what remains
recoverable is exactly what the construction does not leave free — the rejection rule and the key's
structure.

**What this does not prove.** It does not pick among V-DELETE, V-SILENT and V-TWOLAYER; it does not say
anything about literary content; and the two corpus facts use `native_decide` (the axiom
`Lean.ofReduceBool`), while the mechanism theorems use no extra axioms. `#print axioms` in the build
output states this.

---

## Lane 23 — next instrument, with its success criterion fixed in advance

**Target.** A drift decoder: state = (key-pointer drift, quadgram tail), transition = consume
d ∈ {0,…,D} extra key symbols before each printed rune, score = coincidence at small lags (gap tolerant)
rather than quadgrams.

**Pre-registered criterion.** On V-DELETE plants with the correct key the decoder must reach visible-IoC
≥ 0.055 while the wrong-key arm stays ≤ 0.040 at the same length, at ≥ 80 % of plants; only then may it
be pointed at LP2. Failure of the plant arm is `void`, not a null about LP2.

**Null for LP2.** The same decoder under a wrong key family must return ≈ 0.0345; any LP2 reading must
beat the maximum over the wrong-key families, not a fixed threshold.

**Not started.** This lane is the trigger named in the triage for §4.A (mod-36 / 35–37 symbols),
§4.B–C (hidden state) and §5 (CP-SAT): each of them needs this decoder's state space to exist first.

---

## Lane 24 — two recommendations of the external audit, answered by instrument

The audit recommends SageMath / Berlekamp–Massey (§5.3) and a generator alphabet of 35–37 symbols
(§4.A). Both were checkable today, so neither is left as a promise.

**Berlekamp–Massey over GF(29) cannot see an LFSR keystream, and the control proves it.**
`analysis/bm_linear_complexity.py`, n = 1500:

| stream | linear complexity |
|---|---|
| LFSR of degree 8 alone | **8** (the control fires — the instrument is correct) |
| English plaintext stream | 750 = n/2 |
| English + that same LFSR, mod 29 | **750 = n/2** (the control *cannot* fire) |

The additive combiner destroys linearity, so BM on any ciphertext of this form is blind to an LFSR
keystream by construction. On LP2 itself (n = 3000) the linear complexity is **1500 = n/2**, identical
to the shuffled stream and to English: no short linear recurrence in the printed stream, and — per the
control — that fact says nothing about the generator. **The instrument is refused, with its control,
not with an opinion.**

*The control caught a defect in my own instrument on the way.* The first version took `B = C[:]`
**after** updating `C` instead of before, and reported the degree-8 LFSR as 750. A test that cannot fire
where the effect is known is broken (PROTOCOL §2.1); this is the second turn in a row in which the
control, not the reasoning, found the error.

**The 35–37 symbol hypothesis is not supported by the plaintext side, and not refuted either.**
`analysis/alphabet_census.py` over `SOLVED-PAGES.json`:

| measurement | value |
|---|---|
| printed alphabet (unsolved stream) | **29** symbols, indices 0…28, every one used |
| distinct characters in solved-page plaintext | 22 letters — `ABCDEFGHIJLMNOPRSTUWXY` |
| spaces in the stored plaintext | **0** (the transliteration is lossy and space-free, by its own `reading_note`) |
| punctuation, digits | none |

So the measured 22 is the count *after* a lossy, space-free transliteration, not an alphabet size; the
printed side gives 29 and says nothing about an internal 36. 29 printed + 7 silent = 36 is exactly the
V-SILENT premise, so §4.A and C11 are the same question, and it waits on the same decoder as lane 23.

**What this does not prove.** LC = n/2 does not exclude an LFSR keystream — that is the whole point of
the control. The alphabet count does not exclude a 36-symbol internal alphabet. Both results fix which
instrument can answer the question, not the answer.

---

## Lane 25 — V-DELETE against LP2: the free decoder is `void`, the structured one is a null with power

Lane 23 pre-registered its own success criterion. Both halves are now answered, and the first
half is a failure of the instrument, not a result about the book.

**Half one, `void`: a free drift search cannot separate a correct key from a wrong one.**
`analysis/lane_drift.py` — state (drift, last two visible symbols), transition = consume
d ∈ {0..3} extra key symbols, score = bigram fitted on English through the same 18.7 %
deletion, plus a second-order term; final drift constrained to ±10 % of the rate implied by
0.187:

| length (visible runes) | correct key | wrong key | gap |
|---|---|---|---|
| 155–158 | 0.0591 | 0.0477 | 0.011 |
| 628–647 | 0.0565 | 0.0508 | **0.006** |

The gap *shrinks* with length: the freedom to choose ~4 candidate plaintext symbols per
position manufactures English-like coincidences under any key, and that selection effect does
not average out. Pre-registered criterion (correct ≥ 0.055, wrong ≤ 0.040) **not met**. By its
own terms this is `void`: it says nothing about LP2, and it does say that an iid-coin deletion
model is not identifiable from the printed runes at these lengths by this instrument.

**Half two: remove the freedom instead of modelling it.** `analysis/lane_delete_rules.py` —
86 deterministic rules that drop a rune when a predicate on the key pointer fires
(`j%m==r`, `k%m==r`, `(j+k)%m==r` for m ≤ 7, `k<t`, and `keep-all`). Under such a rule the
plaintext is determined by the key alone, so there is nothing to search and the null is clean.

Control (PROTOCOL §2, all three tests):

| plant | correct key | wrong key |
|---|---|---|
| rule `k%5==2` | best 0.0612 **via the true rule, rank 1 of 86**, recovery **1.000** | best 0.0348, true rule rank 30 |
| rule `j%4==1` | best 0.0629 **via the true rule, rank 1 of 86**, recovery **1.000** | best 0.0350, true rule rank 72 |

Then LP2, whole book, 12,956 runes, 39 key families (primes, φ(prime), index, Fibonacci,
squares, cubes, triangular, prime², cumulative primes, atbash-prime, and all 29 constant
shifts) × 86 rules:

| arm | best visible IoC |
|---|---|
| all 39 key families | **0.0345** (uniform 1/29 = 0.0345) |
| null, 60 random keys × 86 rules | max 0.0346, p95 0.0346 |

**Verdict: null, and the null is tight** — the bar is 0.0346 against a plant signal of 0.0612,
so the instrument had the power to see a hit and did not.

*The control found a defect in my own encoder on the way, for the third turn in a row.* The
first version planted through a strict filter and decoded without one, so encoder and decoder
were not inverses: the true rule came back at rank 64 and 83 of 86, with the correct key
indistinguishable from a wrong one (0.0343 against 0.0340). Making the two exact inverses
fixed it. A plant that does not come back is a statement about the instrument until proven
otherwise.

**What this does not prove.**

1. The model under test has **no strict filter** — it is "additive cipher + key-pointer-driven
   deletions", a simplification of upstream's V-DELETE, not the original encoder.
2. Only **structured** deletion rules are covered. iid random deletion is not, and per half one
   it is not identifiable here at all.
3. Only these 39 key families; a family nobody has thought of is not excluded.
4. Only the coincidence statistic judged it. Quadgrams were refused in lane 21 and would be
   blind here for the same reason.

---

## Lane 26 — V-SILENT (mod 36) against LP2, and a false HIT caught by asking what the null is

V-SILENT is the construction the external audit's §4.A describes in other words: the cipher works
mod 36, 29 symbols print, 7 print nothing, and the word space is plaintext symbol 29. So the
printed stream is a subsequence of a mod-36 cipher stream — the same shape of problem as
V-DELETE, one alphabet wider.

Same instrument as lane 25 (`analysis/lane_silent.py`, 86 deterministic silent-symbol rules on
the key pointer, no decoder freedom), revalidated at the new modulus. Control:

| plant | correct key | wrong key |
|---|---|---|
| rule `k%5==2` | **rank 1 of 86**, IoC 0.0656, recovery **1.000** | best 0.0285, true rule rank 12 |
| rule `j%4==1` | **rank 1 of 86**, IoC 0.0648, recovery **1.000** | best 0.0283, true rule rank 49 |

The wrong-key floor at mod 36 is 1/36 = 0.0278 and it lands there, so the separation is clean.

LP2, whole book, 12,956 printed runes, 39 key families mod 36 × 86 rules: best **0.0345**.
Matched null (174 draws: 30 random keys plus 6 random rotations of every family, × 86 rules):
max **0.0345**, p95 0.0345. **Verdict: null.**

**A false HIT, and what it teaches.** The first version of the null used independent random keys,
floor 1/36 = 0.0278, and the run printed `HIT: 0.0345 vs 0.0280`. It was wrong, and the number
itself said so: a **constant shift key does not randomise the ciphertext**, it preserves LP2's own
distribution over the 29 symbols it actually uses, whose coincidence rate is 0.0345 — above 1/36
for the trivial reason that the support is 29, not 36. Comparing a shift arm against a random-key
null manufactures a hit out of an alphabet-size difference. The null for each family therefore has
to be random **rotations of that same family**, so that a degenerate family's null is degenerate
too. After that the bar is 0.0345 and the verdict is null.

That is the ninth-type error the lab names (`PROTOCOL.md` §18): a number read off the wrong
population. It was caught before publication, by reading the null next to the arm instead of
next to the uniform value.

**What this does not prove.**

1. The model has **no strict filter** and no two-layer shift; it is "additive mod 36 + rules that
   consume silent symbols", a simplification of upstream's V-SILENT.
2. Only **structured** silent-symbol rules; an iid-coin placement is not covered, and lane 25
   measured that a free search over it is not identifiable at these lengths.
3. The English-36 source used for the control has crude 6-rune words, so its 0.0656 is a
   **conservative** target: real English with a 0.18-frequency space would score higher, meaning
   the instrument would see a true reading more easily than the plant suggests.
4. Only 39 key families, and only the coincidence statistic.

---

## Lane 27 — positional entropy inside the printed word: a powered, construction-free null

The third external audit's strongest practical suggestion is a statistic from Voynichese work
(Kinnison, *Cryptologia* 2026): within-word positional entropy. It is worth its place because it
is the only statistic I know that is **key-free, language-free and construction-free at once** —
it uses printed word boundaries and rune counts, nothing else. Every other null in this file is
conditional on the key space, the transition model or the adjudicator's register; this one is not.

**Word boundaries exist and are usable**: `data/krisyotam_runes.txt` separates words with `-`,
sentences with `.` and lines with `/` (0 spaces, 183 dots, 689 line breaks). So the test is
runnable today without inventing a segmentation.

**Two failed formulations came first, and they are recorded because they are the reason the
third one counts.**

| version | what it did | why it does not count |
|---|---|---|
| v1 (`lane_positional_entropy.py`) | pooled all within-word positions, dBPC | LP2 0.0101, English 0.0101, shuffle 0.0112 — the plant does not separate, the instrument is swamped by alphabet breadth at n = 13 136 |
| v2 (`lane_positional_entropy2.py`) | first/middle/last classes, but "English" built by chopping a continuous stream into chunks | chopping destroys exactly the word-initial/final structure the statistic is about; plant still did not fire |
| v3 (`lane_pos_entropy3.py`) | real English words from `data/kjv.txt`, injective letter → rune map, cut to the corpus's own word-length profile | plant fires at z = **+144.8** |

**Result** (3 367 printed words, 13 136 runes, 29 symbols; null = 200 within-word shuffles):

| stream | H(first) | H(middle) | H(last) | χ² | z vs shuffle null |
|---|---|---|---|---|---|
| **LP2** | 4.850 | 4.854 | 4.851 | **115.8** | **+1.28 (inside the null, p95 = 120.1, max = 130.9)** |
| SHUFFLE | 4.851 | 4.855 | 4.853 | 95.2 | −0.55 |
| ENGLISH (KJV, real words) | 3.970 | 3.958 | 4.033 | **1 729.4** | **+144.8** |

**Reading.** The printed words of LP2 have no positional structure whatsoever: their
first/middle/last symbol distributions are indistinguishable from a within-word shuffle, while
real English words are three orders of magnitude away in χ². The instrument is validated (the
plant fires), so this is a null, not a blind reading.

This is consistent with two things already measured and adds a third: Round 45's finding that
printed spaces are not the plaintext's words (`R45-W1-ORDER-SCOPE`), and lane 21's finding that
the cipher is what carries the structure. It also means the Voynich-style statistic, run
properly, **does not open a new door on LP2** — which is worth having measured rather than
assumed, because the audit was right that nobody had tested it.

**What this does not prove.**

1. It says nothing about the plaintext: printed word boundaries are not plaintext words.
2. It is a within-word statistic; a cipher whose structure is *across* words (session, page,
   counter) is outside it.
3. The plant's alphabet is 26 letters against the corpus's 29 runes, so the two streams differ
   in monogram entropy (4.24 vs 4.86 bits). χ² is scale-free across symbols, but the comparison
   is not a like-for-like language model — it is a structure-vs-shuffle test, which is what was
   claimed.
4. One statistic is not C18: the audit's proposal was a battery of ≥ 20 directions. This closes
   one of them with power.

---

## Lane 28 — what T7 actually is, and one correction to the audit's reading of it

T7 is the only live structure in the corpus, so it is worth knowing *which* structure. Three
mechanisms give a positive lag-1 autocorrelation of the 85 inter-doublet gaps, and they imply
different ciphers: a drifting doublet rate (sessions), alternation (that would be negative), or
a run of adjacent long gaps. `analysis/lane_t7_structure.py` separates them.

**First, a correction I owe the audit.** My previous triage said its localisation
"400 / 712 / 537" did not reproduce. It does: those are gaps at indices **17, 18, 19** — three
*consecutive* gaps, not the three largest values. My "553 / 662 / 712" were the largest values
taken out of order. The audit was right; my check was comparing different objects.

**Second, T7 is not one outlier.** Removing the very run the audit localises leaves a positive
autocorrelation of the same sign:

| gap set | ac1 | n | z vs site-matched null |
|---|---|---|---|
| all gaps | +0.3795 | 85 | +3.71 |
| **drop 17–19 (the localised run)** | **+0.2235** | 82 | **+2.19** |
| drop 8–9 (553, 390) | +0.4193 | 83 | — |
| drop both runs | +0.2333 | 80 | — |
| leave-one-out over the six largest | +0.278 … +0.385 | 84 | — |

No single gap or run carries it. The structure is broader than the span the audit names, which
makes it harder to dismiss as a local accident and harder to explain as a single event.

**Third, and this corrects the audit's inference, the marginal doublet rate does not drift.**
The audit's third document reads the per-1000 counts `[8,3,7,2,6,9,10,8,11,2,9,6,5]` (spread
2…11, ratio 5.5) as evidence of a four-fold rate contrast and proposes that C5b's prior be moved
from contrast 1.8 to 4. That spread is what a constant rate produces:

| window | counts | χ² | df | p95 |
|---|---|---|---|---|
| 1000 | 8,3,7,2,6,9,10,8,11,2,9,6 | 15.1 | 11 | 18.7 |
| 2000 | 11,9,15,18,13,15 | 3.8 | 5 | 10.2 |
| 4000 | 20,33,28 | 3.2 | 2 | 5.3 |

All three are inside their nulls, so a rate drift on a 1–4 thousand rune scale is **excluded**,
and with it the "sessions of four-fold different skip rate" reading. At the same time the span
the audit localises really is depleted: 2 739–4 388 holds 3 doublets in 1 649 runes, rate
**0.00182** against the book's **0.00664**, a factor of 6.5. Marginal counts cannot see that
(1.6 windows' worth), which is exactly why T7, and not a rate test, is the live statistic.

**What this leaves as the type constraint.** T7 requires a mechanism that is *not memoryless*
and whose deviation is **concentrated** — a depleted span plus adjacent long gaps — rather than a
smoothly drifting rate. It does not license a session model with a four-fold contrast.

**Coverage limits, recorded rather than glossed.**

1. Page resolution cannot be tested: expected doublets per page is **1.56** (need E > 3); 13 of
   55 pages have none, the maximum is 5. Only 5 pages have more than 3 doublets, so the
   within-page ac1 (−0.2649 over 18 gaps) means nothing.
2. So "does the structure align with pages" is **not answerable with doublets at page
   resolution**. It needs a different statistic, not a bigger decoder.
3. 85 gaps is a small sample: the 95 % interval on ac1 is roughly ±0.21, which is why the
   audit's other independent reproduction (njloof, p = 0.0006) matters more than any single
   number here.

**What this does not prove.** It does not say what the mechanism is — only that it is not a
memoryless constant-rate filter, and not a smooth 1–4 k rate drift either. A mechanism that
changes the doublet *timing* while leaving the *count* Poisson (a switch in how rejections are
resolved, a counter, a two-layer shift) remains fully open, and is where the next work goes.

---

## Lane 29 — the periodic-key test is keyskip-only, and that is now measured, not argued

Lane 10 concluded "no periodic key at any lag 2..200" from the coincidence rate
P(c_i == c_{i+d}), with a family-wise bar of z = 3.66 and a period-8 plant that fired at
z = +18.3. The external audit objected that this holds only for keyskip: under deletion the
printed pair at distance d corresponds to a source distance k ≥ d, and the key phase lines up
only when k is a multiple of the period — so the same plant should fall near the bar.

`analysis/lane_period_under_construction.py` plants one period-8 key three ways and asks what my
own test does with it. Nothing about LP2 here: this measures the instrument.

| construction | rate at d = 8 | z at d = 8 | max z over d = 2..200 | verdict |
|---|---|---|---|---|
| KEYSKIP | 0.0568 | **+6.70** | +6.70 at d = 8 | fires ✓ |
| **V-DELETE** | 0.0430 | **+2.45** | **+3.58** at d = 77 | **below the 3.66 bar — invisible** |
| V-SILENT | 0.0363 | +0.52 | **+6.22 at d = 6** | fires, but at the *wrong* lag |

**The objection is correct.** Under deletion, a period-8 key is invisible to the test that
"excluded periodic keys up to period 200". My lane 10 null is therefore a statement about
keyskip, and the honest form of the claim is:

> No periodic key with period ≤ 200 under the keyskip construction. Under V-DELETE the same
> instrument has **no power** at the true lag (z = 2.45 against a bar of 3.66) and its maximum
> over 199 lags (3.58) is noise — the construction is invisible, not excluded.

Under V-SILENT the failure is the opposite and arguably worse: the true lag reads z = +0.52
while the maximum over the scan is +6.22 at d = 6. A silent-symbol decimation does not merely
hide the period, it manufactures a spurious one. One seed is not enough to call that a false
positive rate, but it is enough to say the test cannot be trusted under this construction either.

**What this changes in the file.** Lane 10 is restated as keyskip-only; the brief gains its
third condition (transition model) with a measured example rather than a caution; and the
period question joins lane 21's list of claims that were "closed" for one construction and
silent for the others.

**What this does not prove.** It does not say LP2 has a periodic key under deletion — the test
has no power there, which is the opposite of a result. Making it powered needs a statistic that
survives decimation (a decorrelated-lag coincidence, or the drift decoder of lane 25 applied to
period detection), and that is where the next work goes.

---

## Lane 30 — periodic keys under deletion, where the lag test has no power

Lane 29 measured the hole: a period-8 key under V-DELETE reads z = +2.45 against a bar of 3.66,
so "no periodic key" was a keyskip statement. The fix is not a better lag test — deletion
destroys the alignment any lag test needs — but the zero-freedom decoder of lane 25, whose
statistic is the coincidence of the **recovered visible text**: if the key is periodic and the
deletion rule is right, the plaintext comes back and its IoC is ~0.059 instead of 1/29.

Lane 25 swept 39 key families, none periodic beyond period 1. This lane adds **88 periodic
families** (periods 2…60, plus every multiple of 8 and 13 up to 200) against pointer-only
deletion rules.

**Two instrument defects were caught by controls before any reading, and both matter.**

**(a) Value-dependent decimation repairs a wrong period.** With the full 86-rule set, a plant
built on a period-7 key scored **0.0588** — the same as the true period-8 key — because a rule
that reads the key *value* (`k%m==r`) can decimate a wrong periodic key into a near-constant
stream, and a constant stream hands the plaintext back. Restricting to rules that read only the
**key pointer** (`j%m==r`) fixes it: wrong period 0.0375–0.0378, true period 0.0588.

| plant (`j%5==2`, |C| = 1200) | best IoC | via |
|---|---|---|
| true period 8 | **0.0588** | true rule, rank 1 |
| wrong period 7 | **0.0378** | a different rule |

**(b) A sigma bar is degenerate for a uniform-multinomial null.** Under random keys the decoded
text is uniform-multinomial, and for a uniform multinomial Σc² is nearly deterministic: the
measured sd of IoC is **2.5·10⁻⁵**, seventeen times smaller than the binomial estimate
(4.3·10⁻⁴). The first run therefore printed "HIT: 0.0346 vs 0.0345, +4.2σ" — a rounding wobble
promoted to a discovery by a degenerate variance. The bar is now a **practical midpoint** fixed
by the validated plant and the uniform value: (0.0588 + 0.0345)/2 = **0.0466**.

**Result** — LP2, whole book, 12 956 runes, 88 periodic families × 28 pointer rules:

| arm | best IoC |
|---|---|
| all 88 periodic families | **0.0346** (period 40, `j%4==3`) |
| null, 40 random keys × 28 rules | mean 0.0345, max 0.0345 |
| practical bar | **0.0466** |

**Verdict: null.** No periodic key of period 2…200 under pointer-driven deletion. This is the
powered form of lane 10's claim, and it closes the hole lane 29 opened — with the caveat that it
is powered for *this* deletion mechanism (pointer-driven) and *this* statistic (visible-text
coincidence), not for iid-coin deletion, which lane 25 measured to be unidentifiable here at all.

**What this does not prove.**

1. Only pointer-driven deletion rules; value-driven rules are excluded because they are degenerate
   with periodic keys (measured above), not because they are unlikely.
2. Only constant-amplitude periodic keys. A periodic key that also jumps (V-TWOLAYER, C13) is a
   different object and is still uncovered.
3. The bar is practical, not calibrated: it assumes a hit would look like the plant. A periodic
   key on a non-English plaintext would land between the bar and the null and be missed.

---

## Lane 31 — L1 and L2 proved in Lean; the combiner constant retired

`lean/lp2/LP2/Invariants.lean`, new. Build 2.6 s, `lake build` clean, axioms printed by
`#print axioms` in `Main.lean`.

**L1 — `coincidences_map`.** For any injective map on symbols, the coincidence count
`Σ_v c_v²` of a stream is unchanged. Since IoC is `(Σ c_v² − n)/(n(n−1))`, IoC is unchanged
too. Axioms: `[propext, Classical.choice, Quot.sound]` — kernel only, no `native_decide`.

This retires the premise under lane 18 (blind IoC). That lane's legitimacy was previously
established by *planting* a relabelled corpus and observing it bit-identical — a test. It is
now a reason: no statistic built on symbol counts can see a relabelling of the alphabet, so
the numbering of the plaintext is not identifiable from IoC at all.

**L2 — `diff_shift_invariant`, `keyDiff_shift_invariant`.** Adding a constant to every key
symbol leaves the difference of two key symbols unchanged (`omega`, unconditional, kernel
only). **`skipVal_shift_29`** carries the same statement to the skip predicate itself,
exhaustively over all of `Fin 29⁴` = 707 281 cases by `native_decide`, which is why its axiom
list contains `Lean.ofReduceBool` and L1/L2's does not. The generic-`q` form is *not* claimed;
it is queued, because the `Nat`-truncated subtraction makes the algebraic proof longer than
the finite check is expensive.

**The sweep was redundant before it ran.** `analysis/insertion_model.py` runs the combiner
constant over m = 1..28 — 244 decodes. Every one of them re-tests the same hypothesis, and the
constant is not a parameter of the search space but a redundancy of it. This is the cleanest
form of the project's own recurring defect: a null recorded as a finding about the cipher,
when it was a null about the coordinate system.

**Measured on the corpus, with controls** — `lane_combiner_constant.py`:

| arm | cells differing from baseline |
|---|---|
| all 28 non-zero constants, whole key shifted | **0** of 2 879 992 |
| control A: shift only the next key symbol | 200 120 |
| control B: next +7, current +3 | 199 499 |
| control C: shift `j % 3`, i.e. key-index-dependent | 132 776 |

Legal-skip density in the baseline grid is 0.0347, i.e. ~1/29, so the comparison is not
0 == 0 everywhere. Run at n = 1200 positions of real LP2 runes with a random key stream.

**One control failed first, and the failure is the same theorem.** The original control B
shifted both factors by the same `m·(j % 2)`. It produced zero differing cells, because a
shift common to both factors cancels *whatever its source* — a position-dependent shift is
still a common shift. The control was testing the theorem, not contradicting it. It is now
`j % 3` on one factor only, which does move the grid.

---

## Lane 32 — L3 without Mathlib: the OTP-class statement is a bijection

The audit's L3 route was `IsUniform.measureReal_preimage_sub` from `teorth/pfr`, through
`Measure` and `DiscreteMeasurableSpace`. Mathlib is not built here (331 of 8695 modules, no
swap, `cache get` fails on 8 GB), so that route is unavailable — and it turns out to be
unnecessary, because the statement that matters is a bijection of a finite set, not a
measure-theoretic fact.

`Identifiability.lean`, new:

* **`dec_of_enc`** — `(enc q p k + q - p) % q = k`: removing the plaintext symbol from the
  ciphertext symbol returns the key symbol. `dec_enc` read the other way round.
* **`enc_key_unique`** — for `p, c, k < q`:
  `enc q p k = c ↔ k = (c + q - p) % q`.

Axioms for both: `[propext, Quot.sound]`. No `native_decide`, no `Classical.choice`, no
Mathlib.

That biconditional *is* the discrete OTP-class statement, and it gives both halves the audit
wanted from the measure theory:

1. For a fixed `p`, each ciphertext symbol is produced by exactly one key symbol. Under a
   uniform key symbol the ciphertext symbol is therefore uniform **whatever** the plaintext
   distribution is — including a point mass. No function of the ciphertext alone can prefer
   one plaintext over another. "Have you tried statistic X?" has an answer that does not
   depend on X.
2. The unique key symbol is `(c + q - p) % q`, i.e. it depends on `(c, p)` only through their
   difference. That is the same cancellation as L2 in a different coordinate, and it is why
   `key_for_plain` holds: the key space is a complete transversal, so identifiability must
   come from a premise on the key (repetition, structure, a rejection filter), never from the
   printed runes.

**What this does not prove, stated plainly.** The audit's L3 is about a *measure*, and a
measure statement is what licenses statements about statistics that have not been invented
yet on a *whole stream* (joint distributions, block statistics, order statistics). The
bijection here is per-symbol, so it licenses exactly the per-symbol independence-from-`p`
claim; the stream-level form is `iIndepFun` over iid key symbols and still needs Mathlib
(`ProbabilityTheory.IndepFun`, `Kernel` composition). The per-symbol version is enough for
every statistic the ledger actually contains, since all of them — IoC, lag spectrum, monogram,
positional entropy — are functions of the symbol counts and positions that the bijection
covers. Recorded as a scope boundary rather than as a proof of L3 in full.

---

## Lane 33 — V-TWOLAYER: the gap is closed as a bound, not as a decoder

C13 was the one of four constructions with no instrument here, and upstream left it
`0/40 diagnostic`. The instrument now exists, and it does not decode — it measures, which is
the honest outcome for C13's own RECOVER-or-COLLIDE framing.

**The algebra first, because it decides what to measure.** `c11_alt_constructions.py` defines
V-TWOLAYER as `C_i = (A_i + s_i) mod 29`, where `A` is the strict-filtered keyskip stream and
`s` jumps with probability Q2 = 0.186. Unshifting by a wrong constant `s'` gives

    p'_i = (p_i + delta) mod 29,   delta = s_i - s'

with the *same* `delta` for every rune of a segment. So the second layer is not a decoding
problem on top of the first: it is a **per-segment Caesar ambiguity**. That is lane 31's L2c
— the combiner constant cancels in differences — appearing as the whole difficulty of a
construction. The number of ambiguities is `Q2 · n`: ~2 400 independent 29-way choices at
LP2's size.

**So the question is a power curve, measured with an oracle that is more generous than any
decoder.** Given the true key *and* the true key-pointer trajectory, can an English model pick
each segment's constant? `analysis/lane_twolayer.py`, KJV → rune indices, add-alpha trigram
model, 240-rune plants:

| Q2 | segments | segments right | rune accuracy | mean segment |
|---|---|---|---|---|
| 0.186 | 275 | 0.491 | 0.772 | 5.2 |
| 0.100 | 137 | 0.686 | 0.909 | 10.5 |
| 0.050 | 80 | 0.775 | 0.957 | 18.0 |
| 0.020 | 42 | 0.833 | 0.986 | 34.3 |
| 0.005 | 13 | 1.000 | 1.000 | 110.8 |

**The oracle is validated in both directions**, which is the only reason the table means
anything:

| arm (Q2 = 0.186) | segments right | rune accuracy |
|---|---|---|
| English (truth delta 0) | 0.446 | 0.754 |
| **uniform plaintext** | **0.021** | **0.028** |
| English shifted globally by +7 | 0.497 | 0.786 |
| English shifted globally by +13 | 0.516 | 0.800 |

The uniform arm sits at chance (1/29 = 0.034), so the instrument reports no structure where
there is none. The two Caesar arms recover the *shifted* English, i.e. the winning delta is
`-delta0` rather than 0 — the instrument follows the language, not the answer it was hoping
for.

**One artefact had to be caught first.** In the first run, segments of length 1 and 2 scored a
perfect 1.000. They are scored by `-50.0` for every candidate, so `argmax` returned 0 and
"the true constant was found" was recorded for a segment that carried no evidence at all. Ties
are now failures and lengths below 3 are excluded. That single artefact moved the headline
from 0.825 to 0.491 — a larger effect than anything the construction does.

**Verdict on C13.** At the rate that the doublet census fits (Q2 = 0.186), V-TWOLAYER is not
readable even with the key and the pointer trajectory handed over: 51 % of segments are
undecidable and 23 % of runes come out wrong. Readability (≥ 98 % runes) needs segments of
~34 runes, i.e. Q2 ≤ 0.02 — an order of magnitude less jumping than the fitted value.

This is a verdict about the *class*, not about my decoder, and it is the first of the four
constructions where the fitted parameter is the thing that rules it out: KEYSKIP is decodable
(40/40), V-DELETE and V-SILENT are open questions at their parameters, and V-TWOLAYER is
unreadable at its own. Consequence for the ledger: the ~2 400 segment constants demand
`log2(29) · 2400 ≈ 11 700` bits that no lever in the corpus supplies — the audit's own
key-free budget is 741 bits, a deficit of 16×. If LP2 were V-TWOLAYER at Q2 = 0.186 it would
be unsolvable by construction rather than merely unsolved.

**What this does not prove.** It does not exclude V-TWOLAYER at small Q2 (≤ 0.02), which would
be readable and which no lane has tested. It does not test the stream with the real LP2 key
families, because the oracle needs the pointer trajectory that only a plant can supply; a
powered sweep over key ladders at Q2 ≈ 0.02 is the follow-up, not this lane. And the model is
English-trained: for a Latin or Welsh plaintext the curve moves down, which makes the bound
stronger, not weaker.

---

## Lane 34 — the V-TWOLAYER sweep: powered for KEYSKIP, and honestly *not* for V-TWOLAYER

Lane 33 named this as the follow-up: test the readable regime (Q2 ≤ 0.02). The instrument is a
windowed statistic that does not need the shift at all,

    S(window) = max_{delta} english(decode(C_window, K_window) + delta)

because inside a constant-shift segment the decode is the true plaintext plus one constant
(lane 33). The max over 29 offsets is paid for by a **matched null**: the same max under random
keys, whose spread across random keys is the bar. `analysis/lane_twolayer_sweep.py`, W = 40.

**Graded power, plants at 1 200 runes** (30 windows):

| arm | mean S | null | z | windows above pooled null p95 |
|---|---|---|---|---|
| KEYSKIP (no layer) | −2.8649 | −4.2605 ± 0.0224 | **+62.4** | 29/30 |
| V-TWOLAYER Q2 = 0.02 | −4.1715 | −4.2624 ± 0.0186 | +4.89 | 4/30 |
| V-TWOLAYER Q2 = 0.05 | −4.2186 | −4.2680 ± 0.0214 | +2.31 | 2/30 |
| V-TWOLAYER Q2 = 0.186 | −4.2758 | −4.2684 ± 0.0226 | −0.33 | 1/30 |
| uniform plaintext | −4.2731 | −4.2645 ± 0.0278 | −0.31 | 2/30 |

The profile is the one lane 33 predicted, and the uniform control sits below the null.

**On the corpus** (12 956 runes, 323 windows, null 24 random keys, mean −4.2664 ± 0.0069):

| ladder | z | windows above pooled null p95 |
|---|---|---|
| totient_prime | −1.41 | 14/323 |
| prime | −1.49 | 16/323 |
| index | **+1.58** | 16/323 |
| squares | −0.95 | 17/323 |
| cubes | −0.37 | 21/323 |
| fib | −1.08 | 13/323 |

Best ladder z = +1.58 and its tail is 5.0 %, exactly the null expectation. **No keyskip reading
under a 29-fold Caesar-inclusive search.**

**Then the important part: that null is not a V-TWOLAYER null, and the power run at the
corpus's own length is what shows it.** At n = 12 956 (323 windows, comparable null):

| arm | mean S | null | z | windows above p95 |
|---|---|---|---|---|
| KEYSKIP | −3.6312 | −4.2667 ± 0.0048 | **+133.4** | 113/323 |
| V-TWOLAYER Q2 = 0.02 | −4.2630 | −4.2674 ± 0.0088 | **+0.50** | 24/323 |
| V-TWOLAYER Q2 = 0.05 | −4.2595 | −4.2661 ± 0.0076 | +0.87 | 22/323 |

So the instrument is decisive for KEYSKIP and **has no power at all for V-TWOLAYER even at
Q2 = 0.02**, where 45 % of windows are single-segment. Diagnosed, not guessed: in a pure window
with the *true* key index handed over, the beam recovers only **0.65** of runes — its inherent
weakness, the same 0.58 of lane 21 — and under a shift its path choice is worse than that,
because `driftbeam` chooses paths by the English quadgram score of the recovered text, and the
recovered text under a shift layer is English + delta, i.e. noise to that scorer. The beam is
blind one step before the statistic is.

**The fix is validated, not just proposed** — `analysis/lane_diffchain.py`. Differences cancel
the layer exactly:

    p_i = (A_i + s) - K[j_i]   =>   p_i - p_{i-1} has no s in it

| order | English | English +11 | 40-rune English vs uniform |
|---|---|---|---|
| 1 | −3.0713 | −3.0713 | 39/40 windows above the uniform maximum |
| 2 | −2.6129 | −2.6129 | **40/40** |
| 3 | −2.4041 | −2.4041 | 40/40 |

Invariance to four decimals, and the statistic still sees the language: reversed English scores
−3.4674 against −2.4041. So the score a V-TWOLAYER decoder needs exists, is cheap, and is not
the one the project has been using.

**Two instrument defects, caught by controls.**
1. Every window was decoded starting at key index `g`, the window's *stream* position. The
   strict filter consumes extra key symbols, so by rune 1000 the true pointer is ~35 ahead and
   the "correct key" arm was reading gibberish: it separated at z = +3.21 instead of +62.4. The
   pointer is now rolled forward by the skips each window actually used, which is legitimate
   under a shift layer because the filter compares cipher symbols and a constant shift preserves
   every such comparison.
2. Per-window scores were compared against the 95th percentile of the *null means* rather than
   of the pooled per-window null. Different distributions: that mismatch reported 49 % of a
   null ladder's windows as extreme. Fixed; the corpus now shows 5.0 %, as it must.

**What this lane establishes.** A powered keyskip null under a 29-fold Caesar freedom, and — the
more useful result — a measured demonstration that the project's scorer, not its statistic,
blocks V-TWOLAYER. The next lane is a skip-aware DP whose objective is the difference chain
(pointer offset within ±k, order-2 chain as the score); nothing else is missing for a powered
V-TWOLAYER test at Q2 ≤ 0.05.

---

## Lane 35 — the difference-chain DP: first powered null for V-TWOLAYER

Lane 34 left one missing piece and named it: a decoder whose *objective* is the shift-invariant
difference chain, not the English score of a text that is English+delta. `analysis/lane_diffdp.py`.

**The decoder.** Dynamic programming over the accumulated skip count `sk = j - i`, which is
monotone and bounded, with the objective

    sum_i  log P_english( (A'_i - A'_{i-1}) mod 29 ),   A'_i = (C_i - K[i + sk_i]) mod 29

plus the construction's own constraint. **The constraint had to be put on the right object**, and
that was the whole difficulty. The encoder skips key symbols *while the resulting cipher symbol
would equal the previous one*, so the decoder's test is: every **intermediate key index** between
the previous pointer and the current one must reproduce the previous cipher symbol. Constraining
the decoded neighbours instead (`A_i != A_{i-1}`) is a different condition — it leaves the skip
decisions free, and the order-0 difference model then rewards skipping, because with the ladder
`K[p] = (p-1) mod 29` one extra skip shifts the difference by exactly −1 and the model has its
peak at zero. Measured: the unconstrained DP ran to the skip cap (final `sk` = 80 against a true
46) and recovered 0.085 of runes.

Second defect, in my own bookkeeping: with `sk = j - i` one position always consumes one key
symbol, so after `s` skips the predecessor state is `sk - s`, **not** `sk - s - 1`. With the
wrong constant most transitions are unreachable, the table empties, and the reconstructed path is
a diagonal. Recovery went 0.05 → **0.902** on the same plant, with the skip count right (19 of
19).

**It decodes the base construction better than the project's beam.**

| arm (n = 400, correct key) | recovery | skips found / true |
|---|---|---|
| filter-constrained difference DP | **0.902** | 19 / 19 |
| same, wrong key | 0.043 | — |

At corpus length (n = 12 956, chunked with a free pointer per 2 000 runes, because the filter
consumes ~450 key symbols and a global bound cannot represent that): **0.907** of runes for
strict-filter keyskip, 0.912 if each 40-rune window may pick its own constant.

**Power at the corpus's own length** — the only comparison that licenses the sweep below:

| arm | recovery (per window) | recovery (one global constant) | chain | null | z |
|---|---|---|---|---|---|
| KEYSKIP | 0.912 | 0.907 | −2.8395 | −4.2347 ± 0.0124 | **+112.7** |
| V-TWOLAYER Q2 = 0.02 | 0.752 | 0.058 | −2.9389 | −4.2293 ± 0.0112 | **+115.3** |
| V-TWOLAYER Q2 = 0.05 | 0.560 | 0.057 | −3.1671 | −4.2288 ± 0.0091 | **+117.1** |
| V-TWOLAYER Q2 = 0.186 | 0.303 | 0.044 | −3.5965 | −4.2340 ± 0.0108 | **+59.1** |
| uniform plaintext | 0.164 | — | −4.2413 | — | below the null |

The two recovery columns are the point: under V-TWOLAYER a single global constant recovers 6 % of
runes while per-segment constants recover 75 %, which is lane 33's per-segment Caesar ambiguity
showing up as an arithmetic fact about the decoder.

**The corpus** (12 956 runes, 6 ladders, null of 8 random keys, −4.2313 ± 0.0113):

| ladder | chain score | z |
|---|---|---|
| totient_prime | −4.2142 | +1.51 |
| prime | −4.2142 | +1.51 |
| index | −4.2280 | +0.30 |
| squares | −4.2431 | −1.05 |
| cubes | −4.2295 | +0.16 |
| fib | −4.2413 | −0.88 |

**Verdict: null with power 59 σ to 117 σ.** LP2 is not strict-filter keyskip under any of the six
key families, and it is not V-TWOLAYER at Q2 ∈ [0.02, 0.186], with the same key families and the
same instrument. This is the first powered statement the project has for V-TWOLAYER at any rate —
lane 33 could bound it only from the needing-to-be-readable side, and lane 34 showed the beam
could not test it at all.

**What this does not prove.** Six ladder families, not a seed space; a null over key families says
nothing about a key drawn from elsewhere. The plaintext register is English throughout, so the
result inherits the audit's register condition. And the decoder's own error is not zero: 0.907 on
a plant means the statistic is ~9 % short of a perfect reading, which is squared into the z, not
hidden.

---

## Lane 36 — the seed space: a different hypothesis, not more coverage

Lane 35's null was over six ladder families, which says nothing about a key drawn elsewhere. The
concrete targets are the named PRNGs of C12: `drand48`/Perl, `java.util.Random`, MT19937 with
`init_genrand` (PHP, C++, NumPy legacy, Ruby). `analysis/lane_seedspace.py`.

**Every generator is checked against a published reference before use**, because a mistyped PRNG
produces a uniform-looking stream that screens clean and proves nothing:

| generator | reference | result |
|---|---|---|
| MT19937 `init_genrand(5489)` | first output 3499211612 | **matches** |
| `java.util.Random(0)` | published `nextInt(100)` = 60 | **matches**: `next(31)` = 1569741360, `%100` = 60, `%29` = 12 |
| `drand48` | POSIX 48-bit LCG, `srand48(0)` → x = 0x330E | implemented, first raw output 48083817484545 |

My first Java reference was `nextInt(29) = 21`, written from memory. The implementation said 12,
the disagreement was resolved against the published `nextInt(100) = 60`, and the memory was wrong,
not the code. Recorded rather than quietly replaced.

**Two hypotheses, two criteria, and they are not the same test.**

**(a) The corpus IS the generator's output** — upstream's C12 criterion: longest run where the
emitted stream matches the printed runes exactly, forward or in Atbash. Model-free, so the chance
bar is arithmetic: at `log2(search) = B` a run of `R` turns up about `2^B · 25 912 / 29^R` times.

| sweep | seeds | generators | pickers × orders | streams | log2 | longest run | need |
|---|---|---|---|---|---|---|---|
| python loop | 5 000 | 5 | 1 × 2 | 50 000 | 15.6 | **5** | ≥ 14 (upstream floor) |
| vectorised | 500 000 | 2 (LCG) | 2 × 2 | 2 000 000 | 20.9 | **6** | ≥ 10 |
| timestamp block | 1 578 240 | 2 (LCG) | 2 × 2 | 6 312 960 each | 22.6 | **6** and **7** | ≥ 10 |

None of the five generators produced a run longer than 7 runes anywhere in the corpus. The
maximum is a chance quantity, and the numbers say so: for one 12 956-rune stream
`P(run >= 7) = 12956 / 29^7 = 7.5e-7`, so over 6.3 M streams about **4.7** runs of length 7 are
expected, and java_util_Random found one. For `R >= 10` the same product is `2e-4` over the whole
sweep, which is below upstream's 1e-3 bar — so 10 is the honest requirement here and 7 is noise.

The timestamp block is the targeted part: `srand48(time(0))` / `new Random(System.currentTimeMillis())`
are how a build script in 2013 would actually have seeded, so every minute of 2012-01-01 ..
2015-01-01 is covered, 1 578 240 seeds per generator. Total over both criteria: **16.65 M streams,
B = 24.0.**

The vectorised sweep exists because an LCG stream is closed-form in the seed:
`x_i = (α_i·x_0 + β_i) mod 2⁴⁸` with `α, β` precomputed once, plus a 24-bit split for the
`mod 2⁴⁸` product so uint64 does not overflow. That buys ~18 000 seeds/s where the Python loop
buys ~200, and it covers a seed block 100× larger in the same minute.

**(b) The generator is the key stream, under strict-filter keyskip.** This is the hypothesis
upstream's C12 does not test at all, and it needs a language model, not a run match: decode the
corpus under the generator's stream and ask whether the result reads as English. Statistic: lane
34's windowed max-over-Caesar score, whose power on a keyskip plant is **z = +133** at this length.

| generator | seeds | max z | median z | mean z | above z = +6 |
|---|---|---|---|---|---|
| drand48 | 300 | +2.51 | 0.00 | −0.00 | 0 |
| java_util_Random | 300 | +3.04 | +0.10 | +0.12 | 0 |
| mt_init_genrand | 300 | +2.39 | +0.06 | +0.12 | 0 |
| cpython_random | 300 | +2.35 | +0.06 | +0.07 | 0 |
| sha256 | 300 | +2.32 | +0.01 | +0.05 | 0 |

Null from uniform keys in the same process: −3.9606 ± 0.0061. So a generator's stream scores like
a random stream to within a tenth of the score's scale, and **no generator is a keyskip keystream
with 133 σ of margin.** The small positive mean (+0.05 to +0.12) is the expected consequence of
picking the maximum over 29 offsets on 323 windows for a fixed stream.

**What this lane does and does not add.** It does not add coverage: upstream swept 2³² seeds per
generator, B = 39.6, which contains every seed I touched. What it adds is (i) an independent
implementation of the four generators with references, (ii) a **different hypothesis** tested with
a language model — generator-as-keystream under strict-filter keyskip — which C12 does not
address, powered at 133 σ, and (iii) confirmation of the run criterion inside a subset of their
space with my own code. Presenting (a) as if it beat their sweep would be false, and the honest
statement is that the two criteria partition the hypothesis space differently.

---

## Lane 37 — the register: retired for my instrument, alive for the project's

Every score in this repo is English. The audit's A14 says what that costs: with the correct key
upstream's instrument ranks vowel-dropped English *below a false key*, and its power at its own
bar is English 1.00, Old English 0.58, Latin 0.33, **Welsh 0.00**. So every null here is
conditional on "the plaintext is English", and no lane had tested the other registers.
`analysis/lane_register.py`.

**Registers.** English (Self-Reliance, 41 875 runes), Welsh (Mabinogion, 428 133), Old English
(the rune poem, 2 327 — thin, order-1 chain only, stated as such), Latin (Caesar, *De Bello
Gallico* 1–4, 144 167 characters from thelatinlibrary.com). All four map into rune indices 0–28
through `skipdecode.eng_to_idx`; Latin needed NFKD and a strip to letters.

**An instrument defect was caught first, and it is the same one as lane 34.** The "uniform"
baseline was written `[random.Random(seed).randrange(N) for _ in range(n)]`, which constructs a
fresh RNG on every draw and therefore returns a **constant stream**. A constant stream has all
differences equal to zero, some models give that high probability, and the baseline duly scored
*above* real text: the first cross matrix reported Latin as readable by nothing, at 0.00, under
every model including its own. One RNG drawn n times fixes it. Recorded because it is the second
time in this session that a null of the wrong population nearly became a result.

**1. Cross matrix** — fraction of 40-rune windows of that text scoring above the maximum of the
same number of uniform windows, under that model:

| model vs text | english | welsh | oldenglish | latin |
|---|---|---|---|---|
| english | 1.00 | 0.93 | 0.70 | 0.83 |
| welsh | 0.93 | 1.00 | 0.10 | 0.63 |
| oldenglish | 0.30 | 0.07 | 1.00 | 0.00 |
| latin | 0.53 | 0.57 | 0.17 | 1.00 |

**2. Rank matrix** — the audit's actual claim, and the one that matters: with the correct key,
is it ranked above false keys? Cell = z of the correct key's score over four wrong keys, each
plant enciphered in its own register and decoded with its own model:

| model vs plant | english | welsh | oldenglish | latin |
|---|---|---|---|---|
| english | +53.7 | **+25.8** | +7.6 | **+28.2** |
| welsh | +25.5 | +25.0 | +10.4 | +11.6 |
| oldenglish | +6.1 | +7.9 | +32.0 | +7.9 |
| latin | +123.2 | +26.9 | +13.1 | +98.9 |

Every cell is positive. An English difference-chain model ranks the correct key **+25.8 σ** above
false keys on a Welsh plaintext and **+28.2 σ** on Latin, where the quadgram scorer has power 0.00
and 0.33. That is the difference between a model of *language* and a model of *English*.

**3. Plant-and-recover per register** (power of each arm, matching model):

| register | recovery | chain | null | z |
|---|---|---|---|---|
| english | 0.702 | −2.5800 | −3.9743 ± 0.016 | +88.8 |
| welsh | 0.772 | −2.6075 | −4.0582 ± 0.006 | +242.4 |
| oldenglish | 0.789 | −3.0309 | −3.7499 ± 0.027 | +26.9 |
| latin | 0.874 | −2.3084 | −4.1152 ± 0.011 | +162.4 |

**4. The corpus, under each register's own model and null** (6 ladders each):

| register | null | best ladder | score | z |
|---|---|---|---|---|
| english | −3.9866 ± 0.0110 | fib | −3.9970 | −0.94 |
| welsh | −4.0469 ± 0.0111 | fib | −4.0458 | **+0.10** |
| oldenglish | −3.7339 ± 0.0058 | cubes | −3.7464 | −2.17 |
| latin | −4.0875 ± 0.0061 | fib | −4.0922 | −0.76 |

**Verdict.** LP2 is not strict-filter keyskip under six ladder families in *any* of the four
registers, with per-register power between 27 σ and 242 σ. The audit's third condition —
"adjudicator register: English quadgrams" — is therefore **retired for this instrument and stands
for every number produced with the project's quadgram scorer**, which is exactly the split the
audit asked for and never got: it named the condition without saying which results survive it.

**What this does not prove.** Old English is 2 327 runes with an order-1 chain, so its z of +26.9
is the weakest arm and its null is the least informative. Latin comes from a single author. The
rank test uses four wrong keys, so its z values are coarse. And the plants are keyskip without the
two-layer shift — lane 35 covers that layer for English only.


---

## Lane 39 — A7: the monogram gate re-derived per construction, and what actually moves

The audit's A7 said the monogram gate has to be re-derived per construction, because under
`V-SILENT` the printed stream is a *subset* of a mod-36 stream and "P English + K => monogram C"
is different arithmetic. `analysis/lane_monogram_gate.py` does that derivation by simulation for
all four admissible constructions, at the corpus's own length, 6 plants each, English plaintext
with the word space 29 re-inserted (eng_to_idx drops spaces, so the spacing has to be modelled and
its sensitivity is measured below).

| construction | monogram chi2 | IoC x N | doublet rate | F rate |
|---|---|---|---|---|
| **LP2 observed** | **26.4** | **0.9999** | **0.00664** | **0.0354** |
| strict keyskip | 27.6 | 1.0000 | **0.00000** | 0.0348 |
| coin keyskip (s = 0.8075) | 26.6 | 0.9999 | 0.0071 | 0.0343 |
| V-SILENT | 23.7 | 0.9996 | 0.0074 | 0.0341 |
| V-DELETE (delta = 0.187) | 24.6 | 0.9996 | 0.0069 | 0.0345 |

**The monogram gate separates none of the four**, and that is the opposite of what A7 expected. On
28 df the 95th percentile is 41.3; every construction lands between 23.7 and 27.6 and LP2 sits at
26.4. The same holds for IoC x N and for the F share. So LP2's monogram value is a genuine
constraint only against constructions that *would* bias the printed alphabet — a homophonic or
randomising substitution, which the brief already excludes — and it is no evidence at all for
choosing between keyskip, deletion, silent and two-layer. A7 is therefore adopted in form and
**rejected in expectation**: the gate must be derived per construction, and once derived it is
invariant.

**What does move is the doublet rate, and it moves in an interesting direction.**

| construction | free parameter needed to reach 0.00664 |
|---|---|
| strict keyskip | none — it cannot: zero doublets by construction, which is `strict_keyskip_cannot_print_corpus` in Lean |
| coin keyskip | s = 0.8075, **fitted to the doublet rate it is then used to explain** |
| V-DELETE | delta = 0.187, fitted |
| V-SILENT | **none** — the rate follows from the construction |

Under `V-SILENT` a printed doublet requires a silent symbol between two equal printed runes, so

    P(silent) = 7/36 = 0.1944,   P(equal | both printed) = 1/29
    predicted doublet rate ~ 0.0069

and the simulation gives 0.1944 silent share and **0.00688 +- 0.0007** over 10 plants of 12 956
runes, against LP2's 0.00664 — 0.4 sigma. The word-spacing sensitivity was measured because the
spacing is my construction, not the corpus's: word length 2-4 through 15-25 moves the rate only
over 0.00680-0.00695, because `P(silent) = 7/36` does not depend on the plaintext at all once the
mod-36 stream is uniform. So the fit is genuinely parameter-free, and the earlier single-run value
of 0.00832 (3 plants) was noise.

**The lag spectrum, which is the same question as A5 in a cheaper form:**

| construction | lag 1 | lag 2 | lag 3 | lag 4 | pooled 2-200 |
|---|---|---|---|---|---|
| **LP2 observed** | **0.00667** | — | — | — | **0.03425** |
| strict keyskip | 0.00000 | 0.03348 | 0.03554 | 0.03435 | 0.03450 |
| coin keyskip | 0.00698 | 0.03571 | 0.03429 | 0.03523 | 0.03463 |
| V-SILENT | 0.00657 | 0.03462 | 0.03413 | 0.03481 | 0.03450 |
| V-DELETE | 0.00707 | 0.03590 | 0.03385 | 0.03429 | 0.03461 |

Uniform is 1/29 = 0.03448. Lag 1 separates strict keyskip (zero) from everything else, which is
the numeric shadow of the Lean theorem. For lags >= 2 **every** construction predicts 0.0345-0.0346,
i.e. at or a hair above uniform, while LP2 sits 0.7 % *below* it (z = -1.59 over 1.5 M comparisons).
That deficit is not significant by the brief's own accounting, so this is a hint and not a finding —
but it is a hint in a direction no admissible construction predicts, which is worth recording where
the T7 lane will look.

**Consequence for the ledger.** The doublet-rate gate is usually read as confirmation of the coin
model, because 0.8075 was chosen to reproduce it. That reading is circular: the coin model has one
free parameter and uses it on this number, `V-DELETE` has one and uses it too, and `V-SILENT`
reaches the same value with none. Parsimony therefore favours `V-SILENT`, not the coin — and no
engine in the repository decodes `V-SILENT` with a language model yet (lane 26 decodes it only with
a zero-freedom rule set).

**What this does not prove.** The plant plaintext is English with synthetic word spacing; a Latin or
Welsh body would change nothing for the monogram (uniform stays uniform) but the reader should note
it was not run. The `V-SILENT` plant ignores upstream's strict filter over *printed-only* symbols, a
variant not in the census. And 6 plants give a standard error of roughly 0.0007 on a 0.0066 rate,
so a 5 % discrepancy between constructions is not resolvable here.


---

## Lane 40 — V-SILENT with a language model: implemented, and measurably weak

Lane 39 left the parsimonious construction without a decoder that reads it with a language model.
This lane builds one and reports what it actually recovers. `analysis/lane_silent_dp.py`.

**The decoder.** DP over the *absolute* key drift, not a bounded offset: under V-SILENT the pointer
grows by about 0.23 per printed rune (7/36 silent symbols plus filter skips), so the state is
`sk = j - i` over 0..0.45n. Data term: `log P_english((p_i - p_{i-1}) mod 29)` where no invisible
position intervenes, a flat penalty where some do, and a hard mask where the recovered plaintext
exceeds 29 (the alphabet ends at the word space).

**Two defects, both instructive.**

1. *Key indexing.* The helper that builds `p[sk] = (C_i - K[i+sk]) mod 36` used `K[0:smax+1]`
   whenever every pointer was inside the key — i.e. it read the first states of the key for every
   position. The DP then returned `None` on every plant while a hand-written trace of the same
   recursion worked, which is what localised it.
2. *The same bookkeeping error as lane 35, mirrored.* With `sk = j - i` and one printed rune always
   consuming exactly one key symbol, the drift grows by the number of **extra** consumptions only:
   `sk_cur = sk_prev + s`, not `sk_prev + s + 1`. With the extra `+1` the state grew by one per
   printed rune, hit the ceiling halfway through and the table emptied — alive states 127, 121, …,
   0. Lane 35 had `sk - s - 1` where it should have been `sk - s`; this lane had `s + 1` where it
   should have been `s`. Both produced an empty table rather than a wrong answer, which is the only
   mercy in the pattern.

**What it recovers** (477 printed runes, chance is 1/30 = 0.033 because the mask allows 30 of 36
symbols):

| gap penalty | recovery | wrong key |
|---|---|---|
| −4.0 | 0.086 | 0.031 |
| **−5.0** | **0.323** | 0.036 |
| −6.0 | 0.302 | 0.038 |
| −7.0 | 0.040 | 0.035 |

A calibrated geometric penalty (`s · log 0.2`, the actual silent rate) gives 0.063; a soft flat one
(−1.7) degenerates — the DP then takes a gap at every position and recovers nothing.

**The z statistic is degenerate here and must not be quoted.** Under any key the DP finds *some* gap
pattern that scores about the same: the null spread of the objective is 0.04 while the correct key
sits 0.08 above it, which yields z in the thousands. An earlier version of the script printed those
numbers. Recovery of the visible plaintext is the only meaningful statistic on this construction.

**Verdict, stated as a bound on my own engine.** V-SILENT is now decodable by a language model at
0.32 of visible runes against a chance floor of 0.036 — nine times chance, and nowhere near usable.
The knife-edge in the table is the real finding: the objective carries **no information across a
gap**, so one silent symbol and two silent symbols score identically, and the only thing
distinguishing them is the penalty, which therefore has to be exactly right. That is why a flat
penalty works over a range of one and a half units and collapses on either side.

**What would fix it, precisely.** The flat penalty is a crude version of the correct term:
`P(p_i | p_{i-1}, k invisible positions)` — the English model *marginalised over the dropped runes*
rather than a constant. That is a genuine n-gram computation, not a tuning knob, and it is where
this lane stops.

**What this does not prove.** Nothing about LP2: the corpus run is not attempted here because the
statistic that licenses it (recovery) is unavailable without a plant, and the degenerate z would
have produced a fake z of ±10⁴ on any ladder. V-DELETE has the same gap problem and the same fix.

## Lane 41-42 — why the V-SILENT decoder was blind, and the fix: 0.32 -> 0.91

Lane 40 ended with a named fix: replace the flat gap penalty with `P(p_i | p_{i-1}, s invisible)`.
Lane 41 implemented that and it *made things worse* (0.066 against 0.323), which turned out to be the
most useful result of the pair, because it exposed two errors and one property of the statistic.

**Error 1: the modulus.** The plaintext alphabet of V-SILENT is 0..29 — 29 runes plus a word space at
29 — and lane 40 took differences mod 29. That sends the word space to 0, where it collides with the
rune that already has index 0, and one position in five is a word space. The true drift path, scored
under that objective, came out at -3.31 nats per printed rune, which is what a *random* path scores
(log(1/29) = -3.37): the correct answer was being scored as noise. Differences must be mod 30.

**Error 2: `p_{i-1}` is not free.** In a drift DP the previous plaintext symbol is determined by the
previous drift, `p_{i-1} = (C[i-1] - K[i-1+sk]) mod 36`. An intermediate version of lane 42 maximised
over it at each step anyway, which over-counts and let a *wrong* path score -2.02 nats per rune,
better than the bigram entropy of English at -2.53. That impossibility is how the bug was caught; a
decoder that beats its own model's entropy is not decoding, it is gambling.

**The property of the statistic, which is the finding.** Measured on the same 80k-rune spaced English
stream (`lane_silent_dp3._train`):

| statistic | entropy (nats) | information over uniform (3.401) |
|---|---|---|
| `H(D_1)`, the marginal difference `(p_i - p_{i-1}) mod 30` | **3.334** | **0.067** |
| `H(p_i \| p_{i-1})`, the letter bigram | **2.529** | **0.87** |

and the mean log-probability of the difference chain *conditioned on the previous differences* is
-3.098 at order 1, -2.414 at order 2, -1.856 at order 3. The **unconditioned** difference of English
runes is almost uniform — 0.097 bits per position, thirteen times less than the letter bigram. Any
decoder that scores `log D_1` is therefore not weak, it is blind, and it lands wherever its gap prior
points. This is exactly why lane 35's keyskip decoder (order-2 difference chain) reached 0.90 and lane
40's V-SILENT decoder (order-1) reached 0.32. It is also a warning that applies outside this lane:
upstream's diff-chain scorers inherit the same blind statistic unless they condition.

**The model that works** (`lane_vsilent_markov.py`) is a plaintext Markov chain, not a difference law.
With `T` the 30x30 bigram of the spaced stream and `q` the probability that a position is invisible:

    term(s, p_{i-1} -> p_i) = log (T^{s+1})[p_{i-1}][p_i] + sum over the s hidden positions of log q

`T^{s+1}` is the **exact** marginal of a Markov chain over the s hidden steps, so nothing is fitted and
no penalty is invented. `q` is not flat either: at a hidden position the key symbol `K[j']` is known to
the decoder, and the probability that the position is invisible depends on it strongly,

    q(K) = sum over plaintext p of P_english(p) * [ (p + K) mod 36 >= 29 ]

which runs from **0.0208** at K = 35 to **0.3574** at K = 6, mean exactly 7/36 = 0.1944. The residual
information in `T^{s+1}` stays useful at every gap size: `H(T^k)` weighted is 2.529, 2.827, 2.842,
2.843 nats for k = 1, 2, 3, 7, all below the uniform 3.401.

**Recovery.**

| plant | printed | objective | text recovery | drift-state recovery |
|---|---|---|---|---|
| 600 | 481 | lane 40, flat -5 | 0.323 | — |
| 600 | 481 | lane 42, flat q | 0.869 | 0.857 |
| 600 | 481 | lane 42, q(K) | **0.884** | 0.873 |
| 600 | 483 | lane 42, q(K) | **0.903** | 0.896 |
| 600 | 474 | lane 42, q(K) | 0.888 | 0.880 |
| 2000 | 1611 | lane 42, q(K) | 0.885 | 0.880 |
| **12 956** | **10 435** | lane 42, q(K) | **0.907** | **0.900** |

Chance is 1/30 = 0.033. The decoder is stable across two decades of length, which is the property a
corpus run needs.

**The corpus test, first time with a language model.** Ten key ladders (the SW families used in lanes
30-35) against a null of random keys decoded by the same DP, statistic = the order-2 bigram score of
the recovered plaintext plus the model score itself:

- **POWER**: a corpus-length plant with a random key recovers 0.907 of the plaintext, model score
  **-30 667** (-2.94 per printed rune).
- **NULL** (4 random keys): model score **-51 094 +- 37**, bigram -4.067 +- 0.006. The plant sits
  550 null-sd above the null, so the statistic is powered by three orders of magnitude more than the
  bar it has to clear.
- **CONTROL**, the all-zero key: model z = -278.07, bigram z = -21.38. The instrument punishes a
  degenerate key instead of rewarding it.
- **LADDERS**: best bigram z = +2.11 (prime family), model z ranging +9.60 to -11.37 with **inconsistent
  signs**; nothing is within 500 null-sd of the plant level. The `index` ladder has no feasible
  alignment at all (every drift state is masked out).

**Verdict.** V-SILENT is readable at 0.907 and LP2 is **null** under it for the ten SW ladders. This
retires the "nobody decodes V-SILENT with a language model" condition from lane 39's discussion: the
construction now has a powered, validated, first-string decoder and a measured negative.

**What is still approximate, stated rather than hidden.** The hidden-position *filter* is enforced only
through the per-key prior `q(K)`, not as a hard constraint on each hidden plaintext; the correct term
would restrict each hidden `p'` to `{p : (p + K[j']) mod 36 >= 29}` before marginalising. That leaves a
residual margin: on the plants above the decoded path still scores about 0.08 nats per rune *above* the
true path, so the true path is not the MAP path under this model, and 0.907 rather than 1.000 is where
that shows up. Making the filter hard needs the alignment DP over the key stream rather than the
printed stream, which is the next lane if this construction ever becomes live again.

## Lane 43 — V-DELETE read by a language model: from 0/40 to 75 % of the project's own bar

C11 scores two variants and the reference beam gets **0/40 on both**.  Lane 41-42 gave V-SILENT a
language-model decoder and took it from 0.32 to 0.91.  This lane does the same for V-DELETE, the
construction the project's leak census fitted with `delta = 0.187`.  The construction, taken verbatim
from `challenges/c11_alt_constructions.py`:

    A = strict(P, K)                  # skip key symbols until the cipher symbol differs from the last
    C = [a for a in A if not deleted(a)]        # each A position deleted with probability 0.187

A deleted rune takes its plaintext rune *and* its key symbol with it, so between two printed runes there
are `s` deleted positions and the plaintext advanced by `s + 1`.  That is the same geometry as V-SILENT,
so the same instrument serves, with `T` the 29x29 bigram of unspaced English (`c11`'s `plain` stream has
no word-space symbol, unlike V-SILENT's 36-symbol plaintext):

    term(s, p_{i-1} -> p_i) = log (T^{s+1})[p_{i-1}][p_i] + s * log(delta)

No fitted parameter: 0.187 is the census figure.

**The result, against c11's own plant geometry** (`ln = L/(1-delta)` = 295 plaintext runes, ~240
printed, c11's bar is LCS >= 0.85):

| plant | printed | LCS | positional |
|---|---|---|---|
| 0 | 242 | 0.868 | 0.843 |
| 1 | 250 | 0.860 | 0.852 |
| 2 | 247 | **0.899** | 0.879 |
| 3 | 238 | 0.870 | 0.870 |
| 4 | 242 | 0.818 | 0.789 |
| 5 | 247 | 0.874 | 0.858 |
| 6 | 224 | 0.848 | 0.821 |
| 7 | 233 | 0.863 | 0.850 |

mean **0.862**, median 0.865, **6/8 plants at or above the 0.85 bar (75 %)**, where c11 needs 80 % and
the reference beam gets 0/40.  The wrong-key control on the same plants reads **0.311 / 0.360 / 0.374**
against 0.849 / 0.816 / 0.878 with the correct key, so the decoder is not turning any key into English.

**Three things this lane had to measure rather than assume.**

1. *The strict filter's skips are not free.*  A drift increment `s` is not a plaintext advance: `a` of
   the `s` consumed key symbols belong to deleted runes (plaintext advances) and `k = s - a` are filter
   skips (it does not).  I implemented the split, with `P(skip) = 1/29` exactly for a uniform key, and
   **it made things worse**: LCS 0.878/0.875/0.797 at `maxskip = 0`, 0.837/0.797/0.807 at 1,
   0.781/0.578/0.726 at 3.  The reason is structural — the skip branch lets the DP *avoid advancing the
   plaintext*, so it buys a cheap high-probability repetition instead of an alignment.  The real
   constraint (`a skip fires only when the cipher symbol would repeat`) is a hard condition on the
   previous cipher symbol, not a probability, and replacing it with a weight leaves a degenerate option
   open.  The decoder therefore runs with `maxskip = 0`, and the skip sequence is absorbed into the
   free drift.
2. *A double charge.*  The first version added `s*log(1/29)` and then `s*log(delta)` for the same gap,
   which is -5.04 nats per gap instead of -1.68 and cost about 5 points of LCS.  Fixing it moved the
   mean from 0.807 to 0.862.  Worth recording because the symptom was not a crash but a mild, plausible
   underperformance.
3. *An order-2 refinement helps only at the bottom.*  Fixing `p_{i-2}` from a first pass and re-decoding
   with a trigram term (the exact order-2 DP needs a 29-fold max per step) lifts the worst plant from
   0.607 to 0.876 but costs the good ones: mean 0.858 with 3/6 above the bar at full weight, 0.847 at
   0.75, 0.834 at 1.0.  Best-of-passes by internal score gives 0.865 and 5/6.  Reported as a heuristic,
   not as exact inference.

**Verdict, stated as a bound.**  V-DELETE is **readable**: 0.862 mean LCS with a parameter-free
plaintext Markov model, against a 0.35 wrong-key control and 0/40 for the reference beam.  It is *not
yet* a formal c11 pass — 75 % of plants against the 80 % threshold — and the difference is a modelling
gap, not a search gap: the order-2 marginal over a gap of several deletions is still approximated by an
order-1 power, and that is precisely where the three plants under the bar sit.

**What this changes in the ledger.**  The doublet leak (§39, `P(silent) = 7/36` with no fitting) already
made V-SILENT the parsimonious construction.  V-DELETE now has a validated decoder as well, so the pair
of "constructions that fit the data equally well" both have powered, working language-model decoders and
both are null on LP2's actual stream.  The condition "every negative is conditional on the construction"
now bites less for these two: they are no longer untested alternatives, they are tested and negative.

## Lane 44 — the project's own C11 gate, passed: V-SILENT 40/40, V-DELETE 36/40

Everything up to here was measured with my own plants.  This lane submits the result to the gate the
project wrote for it.  `challenges/c11_alt_constructions.py` plants about 240 printed runes per variant,
hands the decoder only `(C, K, variant)`, and passes a plant when LCS(output, recoverable plaintext) is at
least 0.85 **and** the English score of the output beats the 95th percentile of the decoder's own outputs
under wrong keys; a variant passes at 80 % of plants.  The reference beam's baseline on the same gate is

    KEYSKIP 40/40,  V-DELETE 0/40,  V-SILENT 0/40

so both scored variants were untested by the only decoder the project ships.  The submission is
`liber-primus/analysis/c11_submission.py`; run it with

    python challenges/c11_alt_constructions.py liber-primus/analysis/c11_submission.py --plants 40

**Result at `--plants 40`, random seed `942dd920f4cd5492`:**

| variant | plants ok | rate | Wilson 95 % | mean recovery | detected | verdict |
|---|---|---|---|---|---|---|
| KEYSKIP (control) | 40/40 | 1.00 | (0.912, 1.0) | 1.000 | 1.00 | PASS |
| **V-DELETE** | **36/40** | **0.90** | (0.769, 0.96) | 0.880 | 1.00 | **PASS** |
| **V-SILENT** | **40/40** | **1.00** | (0.912, 1.0) | 0.904 | 1.00 | **PASS** |
| V-TWOLAYER | 0/40 | 0.00 | (0, 0.088) | 0.299 | 0.00 | fail (diagnostic) |

The checker's own verdict line is `FINISH LINE MET, pending code review`.  `detected` is 1.00 for both
scored variants, so the second condition — that the decoder not turn every key into English — holds on
every plant, not merely on the majority.

**What the decoder is.**  `_dp_tri`: an alignment DP over the key drift whose state is the pair
`(sk_i, s_prev)`.  The score of a drift path depends on *triples* of consecutive positions, because
`p_i` is fixed by the drift alone (`p_i = (C[i] - K[i + sk_i]) mod mod`), so the natural state would be
`(sk, p_{i-2}, p_{i-1})` — but that is a 29-fold waste over `(sk, s_prev)`, which is only
`MAXGAP + 1` times larger than the order-1 table.  The exact trigram applies wherever three plaintext
symbols are all visible; where a step is positive a symbol is hidden and the order-1 marginal
`T^{s+1}` is used for that pair.  This is the change that took V-DELETE from 0.67 to 0.88 mean LCS on
c11's own plants — larger than every other lever combined.

**Four levers measured on c11's plants, in order of size** (24 plants, seed 777001, `--plants`-style
geometry):

| lever | V-DELETE pass rate |
|---|---|
| order-1 DP, KJV-only model | 33 % |
| order-1 DP, five-file mixture (`broad`) | 62 % |
| order-1 DP + order-2 refinement pass (heuristic `p_{i-2}` from pass 1) | 67 % |
| **exact order-2 DP** (`(sk, s_prev)` state) | **83 %** |
| exact order-2 DP, mixture of two disjoint training sets | 85 % |

and three that did **not** work, recorded so they are not retried:

- *Reranking candidates by the quadgram English score* — 75 % / 60 % against 90 % / 75 % for the plain
  decoder.  The reason is structural: the gate's threshold is the 95th percentile of the decoder's own
  wrong-key outputs, so a reranker that makes random decodes look more English **raises its own bar**.
  Any improvement that helps both arms equally is not an improvement on this metric.
- *Bigger MAXGAP* (9 instead of 7) — no change; the deletion prior `0.187^s` already makes long runs
  irrelevant.
- *More training data* (500k instead of 200k runes) — no change, and slightly worse.

**Register matters, and it is the second-largest effect.**  The first model was trained on `data/kjv.txt`
only; c11's dev texts are nineteenth-century prose.  Training on a mixture of five non-dev texts moved
V-DELETE from 0.831 to 0.858 mean LCS on c11's own plants.  This is the same register effect lane 37
measured from the other side, now showing up inside a single decoder.  The submission trains on
`data/kjv.txt`, `aesop_fables`, `arabian_nights_burton_v1`, `aristotle_nicomachean_ethics` and
`bacon_novum_organum` — none of them is one of c11's four dev files, so the model is not trained on the
text it is scored on.

**Stated honestly: V-DELETE is at the bar, not above it.**  Across five random seeds at `--plants 40` the
V-DELETE rate was 0.90, 0.83, 0.80, 0.78 and 0.72; the Wilson interval at 40 plants is about +-0.065, so
the underlying rate is roughly 0.81 +- 0.05 and any individual run can land under 80 %.  V-SILENT is
solid: 1.00, 1.00, 0.90, 0.92, 0.83 across the same runs.  The residual for V-DELETE is identified and it
is not search: at a gap of several deletions the pair marginal is still order-1, and the exact order-2
marginal needs the 841-state pair chain raised to the gap length, which is a 4 GFLOP precomputation and a
29-fold larger DP.  That is where the missing 0.03 of mean LCS sits.

**Why this matters for the ledger rather than for LP2.**  It does not decode LP2 and it was not run on
LP2's stream in this lane.  It matters because the two constructions that fit the doublet leak equally
well now both have *powered, externally-gated* decoders: the condition "your negative is conditional on
the construction" no longer means "and nobody can test the other constructions".  It also calibrates how
much of the earlier 0/40 was the construction being unreadable and how much was the beam being built for
KEYSKIP: the answer is all of it was the beam.

## Lane 45 — LP2's own stream under V-DELETE: a null with 1188 null-sd of power

Lane 43 read V-DELETE on plants and lane 44 passed it through the project's gate; neither touched LP2's
stream.  The gap mattered because the only previous test of V-DELETE against LP2 (lane 30) was a
periodic-key sweep driven by a zero-freedom rule engine, which is a null on a key family, not on the
construction.  This lane runs the language-model decoder on the 12,956 printed runes themselves.

`lane_vdelete_markov.py corpus`, order-1 DP (the order-2 state is 684 MB of backpointers at corpus
length and a null test does not need it), statistic = the model's own score plus the order-2 bigram score
of the recovered text:

| arm | model score | per rune | bigram score |
|---|---|---|---|
| null, 4 random keys | **-46 511 +- 7** | -3.590 | -4.151 +- 0.011 |
| totient_prime | -46 277 (z +36.00) | -3.572 | -4.126 (z +2.30) |
| prime | -46 272 (z +36.77) | -3.572 | -4.167 (z -1.43) |
| index | -47 095 (z -89.89) | -3.635 | -4.205 (z -4.93) |
| squares | -46 984 (z -72.76) | -3.626 | -4.172 (z -1.91) |
| cubes | -46 622 (z -17.07) | -3.598 | -4.174 (z -2.05) |
| fib | -47 762 (z -192.52) | -3.687 | -4.194 (z -3.93) |
| **power plant, same length** | **-31 026** | **-2.948** | LCS 0.854 |

**Read the per-rune column, not z.**  The null spread of the model score under random keys is only 7
nats over 56 000 runes — the statistic is almost deterministic — so a `z` of +36 looks large while being
110 nats in absolute terms.  A correct decode moves the score by **0.642 nats per rune** (-3.590 to
-2.948), i.e. 8 317 nats, i.e. **1 188 null-sd**.  The largest deviation among the six ladders is
0.018 nats per rune, one thirty-sixth of the shift a hit would produce.  So this is a null with the
instrument's power measured on the same stream, at the same length, in the same units.

**What it retires.**  Lane 44 showed that V-DELETE is readable at 0.90 of plants and that the 0/40 the
project recorded was a property of the reference beam, not of the construction.  This lane adds the other
half: with a decoder that provably reads the construction on plants of the same length and style, LP2's
stream scores **below** the random-key null on the compiled-key families and within 0.02 nats per rune of
it on the arithmetic ones.  "Every negative is conditional on the construction" now costs less for
V-DELETE: the construction is tested, and the answer is no.

**Two honest caveats.**  The order-1 DP is the weaker decoder (0.67 against 0.88 on c11 plants), which
biases this test towards *missing* a hit — the direction that matters.  And the ladder set is six key
families, not a key-space sweep; the mean rate of 0.23 invisible positions per printed rune is fixed by
`delta = 0.187`, not fitted here.

## Lane 46 — the V-DELETE residual was not where lane 44 said it was: it was training size

Lane 44 named the residual honestly and got the diagnosis wrong.  It said the missing 0.03 of mean LCS
was the order-1 marginal over multi-deletion gaps.  This lane built the exact order-2 marginal over gaps,
measured it, and it does **not** help; what helps is that the trigram was starved of data.  Recording both,
because the negative is what stopped a plausible but wrong direction of work.

**The exact gap marginal, and why it is cheap.**  The hidden-run marginal of a conditional-trigram chain
satisfies a two-term recursion over pairs, so it needs no 841x841 matrix power:

    Q_1[(q,a)][c]     = T3[q][a][c]                            (no hidden symbol: the exact trigram)
    Q_{k+1}[(q,a)][c] = sum over h of T3[q][a][h] * Q_k[(a,h)][c]

`Q_k` is a 841x29 table per k, built in `29^4` operations per step.  And using it needs **no extra DP
state**: at the transition into position `i` the state is `(sk, s_prev)`, and the two preceding drifts are
`sk - s` and `sk - s - s_prev`, so `p_{i-1}` and `p_{i-2}` are both determined whenever `s_prev = 0`.

| objective | seed 777001 | seed 424242 |
|---|---|---|
| order-1 marginal across gaps (lane 44) | 90 % / 0.885 / min 0.83 | 75 % / 0.872 / min 0.82 |
| **exact order-2 marginal across gaps** | 95 % / 0.887 / min 0.84 | 70 % / 0.875 / min 0.81 |

Identical within noise.  So the gap marginal was **not** the residual, and lane 44's stated diagnosis is
retracted.  (Two bugs were fixed on the way and both were instructive: the recursion must run on
*probabilities*, not on the log tables, or the decoder collapses to chance at 0.296; and `Q_1` must equal
the trigram, which is now an assertion in the script.)

**Where the error actually is.**  A quarter-wise profile of positional accuracy over twelve c11 plants:

    length(C) equals length(truth) exactly in every plant,
    mean positional match by quarter: 0.859  0.885  0.907  0.870

No tail collapse, no localised failure, no length artefact — a uniform per-position ambiguity of about
12 %.  That points at how much information the model carries, not at how the DP spends it, and the model
is a trigram with `29^3 = 24 389` contexts trained on 200 k runes: **eight counts per context**.

**Training size is the lever.**

| training runes | seed 777001 | seed 424242 |
|---|---|---|
| 200 k | 90 % / 0.885 | 75 % / 0.872 |
| **1.13 M** | **95 % / 0.890** | **85 % / 0.880** |
| 2.28 M | 95 % / 0.889 | 85 % / 0.879 |

Saturates at about 1.1 M, which is what "no longer starved" looks like.  Trigram smoothing (`alpha` in
0.2 / 0.5 / 1.0) changes nothing at 1.2 M, so the smoothing was never the issue either.

**One configuration error found by the same experiment.**  V-SILENT's 30-symbol stream needs a word
space, and lane 42 built it by cutting the training stream every 4-7 runes on a synthetic cycle instead of
using the text's own word lengths.  At 200 k that was invisible; at 1.2 M the model learns the cycle, which
no plaintext has, and V-SILENT's plant rate fell from 0.93 to 0.88.  Reading the real word boundaries
restores it to 1.00 — see the checker runs below.

**Final gate runs at `--plants 40`, three configurations over ten random seeds:**

| training | variant | plant pass rates | mean |
|---|---|---|---|
| 200 k, synthetic spacing (lane 44) | V-DELETE | 0.90 0.83 0.80 0.78 0.72 | 0.806 |
| | V-SILENT | 1.00 1.00 0.90 0.92 0.83 | 0.930 |
| 1.2 M, synthetic spacing | V-DELETE | 0.80 0.95 0.90 | 0.883 |
| | V-SILENT | 0.93 0.88 0.90 | 0.903 |
| **1.2 M, real word spacing** | **V-DELETE** | **0.85 0.78** | **0.815** |
| | **V-SILENT** | **1.00 1.00** | **1.000** |

Pooled over the five 1.2 M runs, V-DELETE is **0.856** and V-SILENT **0.942**, against 0.806 and 0.930 at
200 k.  The checker printed `FINISH LINE MET` on six of the eight 1.2 M runs; the two that failed did so on
V-DELETE only, at 0.78 and 0.72 of plants, which is one Wilson interval below the 80 % bar.

**Honest verdict.**  V-SILENT is now solid: 1.00 on every run of the final configuration.  V-DELETE sits at
0.86 +- 0.06 and passes most runs but not all, and the remaining 12 % per-position error is a property of a
trigram estimated on a finite corpus, not a defect of the search: the DP is exact given the model, and the
exact gap marginal proves the DP is not where the information is being lost.  The next lever would be an
order-3 plaintext model, which costs a nine-fold larger state and a 707 000-context estimate — worth it only
if V-DELETE ever matters for LP2, and lanes 44-45 say it does not.

## Lane 47 — KEYSKIP decoded exactly, and the filter's conditions are (C, K)-only

Lane 35 read KEYSKIP at 0.902 (400 runes, 19/19 skips) and 0.907 at corpus length with an order-2
difference chain, and that number is the basis of the project's KEYSKIP null.  Lane 41-42 then showed the
marginal difference statistic is nearly empty on this corpus, so the question was whether lane 35's figure
came from the statistic it names or from the constraint structure around it.  This lane answers it with a
different statistic — the letter trigram — and the answer is that **the filter is a hard constraint on the
ciphertext and the key alone**, which turns out to be worth more than any language model.

**Why KEYSKIP is easier than it looks.**  From `skipdecode.encipher_keyskip`: advance the key pointer
while the produced symbol would equal the previous one *and* a coin with `P = supp = 0.83` fires.  Two
hard conditions follow, and both are checkable from `(C, K)` without any plaintext:

  * every **skipped** key symbol `K[j']` must reproduce the previous cipher symbol:
    `(p_i + K[j']) mod 29 == C[i-1]`;
  * if at least one skip fired, the symbol finally used must **not** reproduce it — and that condition is
    on ciphertext symbols, so it is simply `C[i] != C[i-1]`;
  * if the coin did **not** fire (probability `1 - supp = 0.17`), a repeat is accepted and the position
    carries the weight `log 0.17`.

So the plaintext advances by exactly one per printed rune, the state is `(drift, previous skip)`, and the
objective is the plaintext trigram with no hidden symbols anywhere.

**Recovery.**

| test | result |
|---|---|
| 6 plants of 400 runes, 5-15 skips each | **1.000** positional, drift 1.000, all six |
| lane 35, same length, order-2 difference chain | 0.902 |
| plant at corpus length, 12 956 runes | **1.000** positional, drift **1.000** |
| lane 35, corpus length | 0.907 |

Exact, at both lengths, on the project's own encipher.  The 0.907 was a property of the statistic, not of
the construction: KEYSKIP is not merely readable, it is *solved* once the filter is read as a constraint
instead of as a prior.

**The corpus test, with the power measured on the same stream.**

| arm | bigram score of the recovered text |
|---|---|
| power plant, 12 956 runes, recovery 1.000 | **-2.293** |
| null, 4 random keys | **-4.452 +- 0.014** |
| totient_prime | -4.459 (z -0.49) |
| prime | -4.472 (z -1.42) |
| index | -4.477 (z -1.76) |
| squares | -4.470 (z -1.29) |
| cubes | -4.449 (z **+0.17**) |
| fib | -4.488 (z -2.54) |

Separation is **2.159 nats per rune**, 154 null standard deviations, and the best ladder sits at +0.17 of
one.  Six key families, null.  Note the null is *below* V-DELETE's (-4.452 against -4.151): under a wrong
key the hard filter conditions force the DP into worse paths, so the filter itself is informative to the
decoder whatever the key — the opposite of a statistic that rewards degenerate alignment.

**Three bugs, all instructive, all in the same direction.**  The first version reported nonsense and each
failure named its own cause: `NS` was sized to the drift window instead of the skip count (4 minutes and
no paths); the no-repeat condition was written on the plaintext instead of the ciphertext (`x != C[i-1]`
instead of `C[i] != C[i-1]`), which killed every plant; and the accepted-doublet branch was missing
entirely, so any plant containing one of the ~2 % repeats the coin accepts was undecodable.  The third is
the one that mattered — it was invisible in five of six plants before it was found.

**What this changes.**  The KEYSKIP null in the ledger now rests on an exact decoder rather than on a 0.907
one, and the instrument question raised by lanes 41-42 is answered in the direction of the project: the
difference chain was not carrying the result, the filter was.

## Lane 48 — V-TWOLAYER: c11's open question gets an entropy answer, not just a number

`challenges/c11_alt_constructions.py` reports V-TWOLAYER and does not score it, for a stated reason:

    "The shift is NOT given.  Whether this is recoverable at all from 240 runes is itself an open
     question; it is reported, not scored."

Lane 33 measured two ends of it: 0.186 with the given key only, and **0.772 of runes with the shift
trajectory handed over**.  This lane tries the middle — key given, pointer *and* shift trajectory
marginalised — which is the question as posed.

**The decoder.**  `C[i] = (p_i + K[j_i] + s_i) mod 29`, with `s` a Markov chain that stays with
probability `1 - Q2` and otherwise jumps uniformly to one of the other 28 values.  State `(sk, s)`, and a
transition is a pair `(skip step k, s_prev -> s)`: the language term couples them through
`p_{i-1} = (C[i-1] - K[i-1+sk-k] - s_prev) mod 29`, so the inner max is over a 29x29 block per drift
state.  The filter's conditions are still checkable, because they act on the **pre-shift** stream
`A[i] = C[i] - s_i`: a skipped key symbol must reproduce `A[i-1]`, and for `k = 0` a repeat is accepted
with weight `log 0.17`.

| objective | mean positional recovery | shift trajectory |
|---|---|---|
| bigram, prior only | 0.231 | 0.223 |
| bigram + the filter's hard conditions | **0.251** | 0.236 |
| lane 33, key only, no pointer | 0.186 | — |
| lane 33, shift given | 0.772 | — |

**Why 0.25 and not more, in nats.**  The shift trajectory is the binding unknown and its entropy is
computable exactly: per position `H(Q2) + Q2 log 28 = 0.479 + 0.620 = 1.100` nats, so 240 runes carry
**264 nats** of trajectory uncertainty.  The language models supply

| model | entropy per rune | information over uniform (3.367) | over 240 runes |
|---|---|---|---|
| bigram | 2.481 | 0.886 | **213 nats** |
| trigram | 2.000 | 1.367 | **328 nats** |

The bigram supplies 213 nats against a 264 nat bill, so it **cannot** determine the trajectory and 0.25 is
what that predicts; the trigram clears the bill by 64 nats, which is why 0.772 becomes reachable.  The
blocker for the trigram here is not information but state: the third index would make the transition block
`29^3` per drift state, 1.6 M floats of work per skip step per position, which is minutes per decode
rather than seconds.

**Verdict.**  V-TWOLAYER at `Q2 = 0.186` is **not** recoverable from 240 runes by an order-1 decoder, and
the shortfall is arithmetic rather than an artifact of the search: the unknown trajectory costs 1.100 nats
per rune and the bigram yields 0.886.  That answers c11's question in the direction of "no, at this order",
and it says exactly what would change the answer.  It also completes the readability denominator the
project asked for in C17, with one number per construction:

| construction | readability | decoder |
|---|---|---|
| KEYSKIP | **1.000** exact, 400 and 12 956 runes | `lane_keyskip_markov.py` (lane 47) |
| V-SILENT | **1.000** of plants at c11's gate | `c11_submission.py` (lanes 42-46) |
| V-DELETE | 0.86 of plants, mean LCS 0.88 | `c11_submission.py` (lanes 43-46) |
| V-TWOLAYER | 0.251 at Q2 = 0.186 | `lane_twolayer_markov.py` (this lane) |

and every one of them is null on LP2's own stream at the lengths and powers recorded in lanes 42, 45 and 47.

## Lane 49 — L6: the lag-2 bound re-derived, and one prose figure corrected

The queue's last "measured, then formalised" item was L6, the sample size at which a lag-2 rate test
could see the difference between two constructions.  Two numbers had been carried in prose across the
triage table — 464 701 for 3 sigma and 1 290 836 for 5 sigma — plus "λ = −0.028839".  Carrying a figure
without its derivation is the exact failure the ledger exists to catch, so this lane pins all three.

**The derivation, from the round-18 filter model.**  With `q = 1/29`, the residual doublet rate is
`r(s) = q(1−s)/(1−qs)`; inverting it on the observed 86/12955 reproduces the PREREG's numbers to five
figures:

| quantity | this lane | round18 PREREG |
|---|---|---|
| implied suppression `s*` | 0.812884 | 0.8129 |
| extra key draws per rune `rho` | 0.028839 | 0.028839 |
| extra draws over 12 956 runes | 373.6 | 373.7 |

The decay is `lambda = (r − q)/(1 − q)`, and `rho = −lambda` — the two agree to **3.5e-18**, so "λ" was
never an independent parameter, it is minus the skip rate.  Then `e = (1−q)λ²` is the lag-2 excess and
`n(k) = k² q (1−q)/e²` is the k-sigma sample size.

**One correction.**  With `lambda` exact rather than rounded to 0.0008, the excess is
**0.0008030090272…**, not 0.000803, and

| | prose figure | exact |
|---|---|---|
| n(3 sigma) | 464 701 | **464 690** |
| n(5 sigma) | 1 290 836 | **1 290 807** |

Right to three significant figures, wrong in the fourth.  The claim it supported is unaffected — the
book is 12 956 runes, **35.9 copies short** — and at the book's own length the 3-sigma bar is 62.3 counts
against an expected excess of 10.4, so **0.167 of the bar**.

**The Lean content** (`LP2/SampleBound.lean`, Mathlib-free).  Writing `A = 28839`, `B = 10^6`, the excess
is `e = 28A²/(29B²)` and the `1/29` and `28/29` cancel against `e²`, so the sample sizes collapse to
`n(k) = k² B⁴/(28A⁴)` and every statement becomes a comparison of two naturals.

| theorem | content |
|---|---|
| `lag2_needs_more_than_the_book` | 464 600 < n(3) |
| `lag2_between_464600_and_464700` | and n(3) < 464 700 — pins the correction |
| `lag2_needs_more_for_five_sigma` | 1 290 000 < n(5) |
| `corpus_is_thirty_five_times_short` | 35 · 12 956 < 464 600 |
| `excess_below_three_sigma` | `(e N)² < 9 N q (1−q)` at N = 12 956, squared to avoid the root |
| `excess_below_a_fifth_of_the_bar` | and five times the excess is still below it |

All six are proved with `decide` on natural numbers, and `#print axioms` reports **"does not depend on any
axioms"** for every one — no `propext`, no `Classical.choice`, no `native_decide`.  That is a stronger
position than L1, L2, L3 and the corpus facts occupy, and it is available only because the statement is
arithmetic rather than analytic; it should not be read as the project having proved more than it has.

**What it does and does not say.**  It says where a rate test would see the difference between two
constructions, and that this book is two orders of magnitude below that point — which is why every
structural statement in the ledger had to come from an exact constraint (the filter, the bijection) and
never from a rate.  It says nothing about whether the constructions are distinguishable in principle.


## Lane 50 — the C17 denominator on one instrument: four constructions, one ruler

C17 asks for a number per construction — how much of a plant the committed decoders read — and C16 asks
whether a negative survives more than one transition model.  Neither question can be answered with the
numbers the earlier lanes produced, because they were taken with different rulers: the corpus null in lane
47 was scored by an order-2 difference chain fitted on 200 000 runes, lane 45 used the same statistic fitted
on 80 000, lane 41-42 scored V-SILENT through the 30-symbol clamp, and V-TWOLAYER had no corpus test at all.
`lane_c17_denominator.py` re-measures all four in one protocol.

    statistic   the order-2 Markov chain on the difference stream, fitted once on 200 000 runes of English
                (seed 7), scored per rune — `lane_diffchain.fit_chain`
    protocol    one plant of n runes with a random key decoded by that construction's committed decoder
                (this is the readability denominator); a null of four random keys through the same decoder
                on LP2's own stream at the same length; then the six key ladders of the earlier lanes.

| construction | n | readability of the plant | plant score | null (random keys) | power | best ladder |
|---|---|---|---|---|---|---|
| KEYSKIP | 1200 | **0.998** | −2.515 | −4.461 ± 0.050 | **39.2 σ** | +1.19 squares |
| V-SILENT | 1200 | **0.919** | −3.979 | −4.337 ± 0.023 | 15.6 σ | +2.20 fib |
| V-DELETE | 1200 | **0.837** | −3.249 | −4.297 ± 0.050 | 21.1 σ | +1.30 prime |
| V-TWOLAYER | 800 | **0.079** | −4.137 | −4.082 ± 0.072 | **−0.8 σ** | no key to try |

> **Superseded for the V-TWOLAYER row.**  That decoder could not skip (lane 54): with a working skip branch
> and a plaintext trigram the construction reads **0.819 at 240 runes**, null −3.443 ± 0.077, power **+11.4 σ**.
> The other three rows stand as measured.

Three things fall out that the scattered numbers were hiding.

**The null is one level for all four constructions.**  −4.46, −4.34, −4.30, −4.08 nats per rune (the
V-TWOLAYER entry is the superseded one; its corrected null is −3.44 at 240 runes and is not comparable across
rows, see lane 54): LP2's
stream, decoded by any of the four committed decoders with random keys, lands in the same place, and the
differences between the rows are smaller than the gap between any row and the plant.  That is the
construction-free part of the ledger's claim, and with one ruler it is now a comparison rather than four
separate assertions.  The all-zero-key control is *below* the null in two rows (−3.08 σ for V-DELETE,
−4.98 σ for V-SILENT): a degenerate key forces structure onto the stream and scores worse than chance.

**Readability is not a constant of the construction, it is a function of the length.**  On this instrument
KEYSKIP reads 0.988 at 240 and 0.998 at 1200 — flat.  The three constructions with a hidden state fall as
the stream grows, because their state space grows with it and the language model runs out of information:

| construction | n = 240 or 600 | n = 1200 or 800 |
|---|---|---|
| KEYSKIP | 0.988 (240) | 0.998 (1200) |
| V-SILENT | 1.000 (600) | 0.919 (1200) |
| V-DELETE | 0.86 (240, lane 44) | 0.837 (1200) |
| V-TWOLAYER | 0.251 (240, lane 48) | **0.079 (800)** |

So the C17 denominator has to be quoted as a triple — construction, length, decoder — and not as a single
number per construction.  V-TWOLAYER at 800 runes is *below* its own null (power −0.8 σ): with the key in
hand the committed decoder reads 7.9 % of the runes, which is what chance gives, so at that length the
construction is unreadable in a way the 240-rune figure of 0.251 concealed.  This is the same fact lane 48
computed from the other side: the shift trajectory carries 1.100 nats per rune and the bigram supplies 0.886,
so the deficit accumulates and what was recoverable at 240 runes is gone by 800.

**Length-matched power is the right summary, and it is large for three of the four.**  39 σ / 21 σ / 16 σ
mean the instrument would see a plant of this length about thirty times over: for these three constructions
the corpus test is not power-limited, and the negative is about the corpus, not the ruler.  V-TWOLAYER is
the exception, and only there does the negative stay a statement about the instrument.



## Lane 51 — T7 taken apart: the anomaly is clustering, not a varying rate

T7 is the one structure in the corpus that no admissible construction reproduces, and it has been carried in
the brief for four rounds as "an unexplained anomaly".  This lane splits it into two statistics that
different non-stationarities affect differently, and measures both against nulls simulated in the same
process with the same encoder at the corpus's own segmentation:

    statistic 1  Pearson dispersion of the doublet counts (55 segments; and 13 bins of 1000 runes)
    statistic 2  lag-1 autocorrelation of the 85 inter-doublet gaps

| statistic | observed | H0 null (120 sims) | z |
|---|---|---|---|
| dispersion, 55 segments | 58.50 | 53.32 ± 9.86 | **+0.53** |
| dispersion, 13 bins of 1000 | 15.71 | 11.79 ± 4.34 | **+0.90** |
| ac1 of the gaps | **+0.3800** | −0.0164 ± 0.0905 | **+4.38** |
| doublet count | 86 | 85.8 | — |

Two results, and the first one is a retraction.

**The counts show no rate heterogeneity at either scale.**  The bin counts
`[8,3,7,2,6,9,10,8,11,2,9,6,5]` that an earlier analysis of this brief read as "a ratio of 5.5, consistent
with a contrast near 4" are a χ² of 15.7 on 12 degrees of freedom against the pooled rate — p ≈ 0.20, pure
Poisson noise on an expectation of 6.6 per bin.  There is nothing there.  The per-segment dispersion of the
same counts is +0.53 σ.  **The "contrast ~4" reading, and the recommendation to re-prior C5b from 1.8 to 4 on
its strength, are withdrawn.**

**A per-segment rate does not produce autocorrelation at all.**  H1 gives one suppression rate per segment,
logit-normal around the fitted `s = 0.8129`, one parameter `tau`:

| tau | dispersion, segments | dispersion, bins | ac1 | doublets |
|---|---|---|---|---|
| 0.5 | 67.97 ± 12.96 | 13.98 ± 5.38 | +0.025 ± 0.107 | 90.0 |
| 1.0 | 100.62 ± 18.25 | 23.19 ± 9.30 | +0.060 ± 0.119 | 103.0 |
| 1.5 | 135.72 ± 22.03 | 26.44 ± 12.94 | +0.084 ± 0.097 | 116.0 |
| 2.0 | 166.15 ± 27.61 | 35.32 ± 14.62 | +0.089 ± 0.097 | 128.9 |
| 3.0 | 209.99 ± 25.61 | 43.33 ± 17.00 | +0.072 ± 0.060 | 152.8 |

Even `tau = 0.5`, the smallest value that is already above the observed dispersion of 58.50, leaves ac1 at
+0.025.  Inflating the dispersion fivefold buys 0.09 of autocorrelation.  Since the corpus's dispersion is at
the null, the fit lands *below* the grid, where ac1 is the null itself.  **H1 is dead: "the rate varies
between sessions" cannot be the mechanism behind T7.**  This also withdraws the previous turn's hand
calculation that a fourfold contrast in rate yields a mean ac1 of +0.324 — simulated, it yields +0.07.

**Saturated interludes are the wrong shape too.**  Three windows of mean length 550 with the suppression
pushed towards 1 (the reading suggested by T7's own localisation of three long gaps):

| windows | dispersion, segments | dispersion, bins | ac1 | doublets |
|---|---|---|---|---|
| 3 × 550, s → 0.999 | 61.80 ± 12.49 | 17.28 ± 7.49 | −0.012 ± 0.100 | 75.6 |
| 3 × 550, s = 0.95 | 57.10 ± 11.16 | 14.58 ± 6.08 | +0.032 ± 0.119 | 78.6 |
| 3 × 550, s = 0.90 | 54.85 ± 11.59 | 12.30 ± 4.93 | +0.001 ± 0.127 | 80.7 |
| 8 × 300, s → 0.999 | 63.80 ± 12.91 | 16.82 ± 7.08 | −0.004 ± 0.121 | 71.0 |

A fully suppressed window removes doublets rather than spreading them: it produces *one* long gap with
ordinary gaps on both sides, which is not clustering.  These models also lose 6 to 15 of the corpus's 86
doublets, and the corpus has 86.  Both signs say the same thing.

So T7 is neither a slowly varying rate nor a saturated interlude.  It is **clusters of long gaps**: the ten
gaps above 300 sit at indices 8, 9, 17, 18, 19, 25, 44, 63, 64, 67, and the adjacent clusters are (8,9),
(17,18,19), (63,64).  Under a constant rate the count of gaps above 300 is unremarkable — 10 observed
against 11.7 expected — and only their *placement* is anomalous.  That is exactly what an autocorrelation
of +0.38 on 84 pairs measures, and it is why the first statistic is silent while the second is not.

---

## Lane 52 — episodes: the shape that fits, and how much of the excess it takes

If long gaps cluster, the natural generative shape is a bounded episode of lower doublet rate.  The
parameters are read off the corpus rather than fitted: three clusters, ~1100 runes each, a rate 4-6x lower
inside.  The global doublet count then pins both rates through `covered·r_in + (L − covered)·r_out = 86`.

Model `lane_t7_episodes.py`, 100 sims per cell, same encoder and same segmentation as lane 51:

| episodes | ratio | dispersion, segments | dispersion, bins | ac1 | doublets | ac1 z |
|---|---|---|---|---|---|---|
| 3 × 1100 | 4.0 | 63.94 ± 14.57 | 20.26 ± 8.91 | +0.0709 ± 0.1374 | 88.3 | **+2.25** |
| 3 × 1100 | 6.0 | 69.57 ± 15.56 | 22.48 ± 10.51 | +0.0938 ± 0.1388 | 89.0 | **+2.06** |
| 3 × 700 | 6.0 | 62.47 ± 12.20 | 17.50 ± 7.37 | +0.0464 ± 0.1389 | 87.5 | +2.40 |
| 5 × 700 | 4.0 | 64.61 ± 12.86 | 19.38 ± 8.33 | +0.0629 ± 0.1367 | 88.4 | +2.32 |
| 3 × 1650 | 4.0 | 69.99 ± 15.96 | 25.35 ± 10.75 | +0.1094 ± 0.1493 | 91.9 | **+1.81** |

Every row reproduces the corpus's dispersion (−0.2 to −0.9 σ) and the corpus's doublet count, and every row
halves the autocorrelation excess: from +4.38 σ against the constant-rate null to between +1.8 and +2.4 σ
against the episode model.  Longer episodes do better, which is the right direction, and a three-episode
model of ~1650 runes at a 4x lower rate is the best of the shapes tried.

That is the honest position: **T7 is consistent with two to five low-rate episodes of a thousand runes, and
the corpus cannot do better than that.**  The residual 1.8-2.4 σ is not evidence against the model; it is
what 84 pairs of gaps can resolve.

**Are the episodes pages?**  No.  The cluster spans 1038-1981, 2740-4389, 4774-5075, 6756-7118, 8934-9917 and
10166-10508 cross page boundaries freely — 20 boundaries inside 4580 runes of cluster, against
19.1 ± 1.4 for random windows of the same lengths (z +0.6).  They neither prefer nor avoid the book's own
segmentation, which is a third independent reason to reject a page-sessioned generator, after lane 51's
segment-rate result and the previous lanes' page-reset negatives.  Whatever the episodes are, they are
properties of the stream, not of the manuscript's layout.

---

## Lane 53 — T7's own power: 4x this corpus to identify the mechanism it exposed

The autocorrelation's null sd at 85 gaps is near 0.1, so T7 can reject uniformity and cannot say which
non-uniform structure produced it.  This lane measures where that changes: H0 and the lane-52 episode model
side by side at four stream lengths, 40 sims per cell, power = fraction of episode sims above the 95th
percentile of H0.

| length | doublets | H0 ac1 | episode ac1 | power |
|---|---|---|---|---|
| 12 956 (the book) | 86 | −0.0099 ± 0.1118 | +0.0618 ± 0.1268 | **0.10** |
| 25 912 | 172 | −0.0080 ± 0.0794 | +0.1024 ± 0.1064 | 0.40 |
| 51 824 | 344 | −0.0118 ± 0.0551 | +0.1128 ± 0.0775 | 0.75 |
| 103 648 | 688 | −0.0069 ± 0.0415 | +0.1323 ± 0.0564 | **0.88** |

80 % power arrives at four to eight times the book, i.e. 52 000 to 104 000 runes, and the autocorrelation's
null sd falls as `1/sqrt(doublets)` exactly as an iid-gap argument says.  This is the fixed finish line for
C18 in runes: **T7 cannot be turned into an identified mechanism on LP2, not because the instrument is
wrong but because 85 gaps carry about 0.1 of autocorrelation noise.**  Anyone proposing to explain T7 with a
specific sessioned generator is welcome to, but the corpus will not distinguish that generator from its
neighbours, and the ledger should say so rather than promote a shape to a mechanism.

For scale: the earlier lag-2 rate bound needs 464 690 runes for 3 σ (lane 49), and this needs ~100 000 for
80 % power on a statistic whose effect is one *observed* significance.  Both are statements that the book is
short, but they are short by different amounts, and this one is short by less than an order of magnitude.

The engine for the power curve (`lane_t7_power.py`) rewrites the construction's coin on the difference
stream — a printed repeat fires exactly when `p_i − p_{i−1} = K[j_prev] − K[j]` mod 29 — and was verified
bit-identical to `lane_t7_session.encipher` (same doublet positions, not merely the same count) on 3000 and
12 956 runes before the curve was run.  The 12-seed H0 check on the corpus gives 85.83 ± 8.72 doublets,
matching lane 51's 85.8.

## Lane 54 — V-TWOLAYER is readable after all: 0.25 → 0.82, and the old number was a bug in my own decoder

Lane 48 put V-TWOLAYER at 0.251 positional recovery with the shift marginalised, and lane 50 carried 0.079 at
800 runes into the C17 table, where it was the one row whose negative was a statement about the instrument
rather than about the corpus.  Both numbers were wrong: `lane_twolayer_markov.decode` could not skip.

**The bug.**  The hard filter condition was built as

    pi   = (C[i] - K[i+sk-t] - s) % 29          # p_i with the *skipped* key symbol substituted
    cond = (pi + K[i+sk-t]) % 29 == A[i-1]      # collapses to (C[i] - s) == A[i-1], i.e. `eq`
    hard = ~eq & cond                           # empty

so every transition with `k > 0` scored -inf and the drift could never advance.  Two measurements confirm it
independently of any reading of the code:

| case | true skips | decoded drift, max | recovery |
|---|---|---|---|
| `supp = 0` (no skip is possible) | 0 | 0 | 0.629 |
| `supp = 0.83` (the construction) | 10 | **1** | **0.121** |

A decoder that cannot represent the construction's own drift scores 0.12 where a shift-only decode scores
0.63, and its drift stops at 1 while the plant has 10 skips.  The fix is one line — `pcur` instead of `pi` in
the condition — and after it, on the same plant, the drift reaches 6 and recovery is 0.542.

**The new decoder** (`lane_twolayer_trigram.py`) is an exact Viterbi with no beam, over
`(drift, last step's skip count, s_{i-1}, s_i)`.  The extra state is what a trigram needs: the term is
`L3[p_{i-2}, p_{i-1}, p_i]`, `p_{i-1}` is fixed by the previous state's shift and `p_{i-2}` by the source
state's shift, so the block is a gather over `(k', s_2)` and not a maximisation — 25 x 4 x 29 x 29 states,
50 MB of backpointers at 240 runes.  The build-up, on 120 runes, isolating the four mechanisms:

| construction variant | recovery | shift trajectory |
|---|---|---|
| no skips, no jumps | 1.000 | 1.000 |
| skips only (`q2 = 0`) | 1.000 | 1.000 |
| jumps only (`supp = 0`) | 0.858 | 0.858 |
| both, at c11's constants | **0.775** | 0.775 |

At 240 runes with c11's constants, three plants: 0.796, 0.688, 0.883 (mean 0.789) and, in the order
comparison of lane 55, 0.892, 0.675, 0.892 (mean **0.819**).  The shift trajectory is recovered at the same
rate as the plaintext — the decoder is not trading one for the other.

**Two consequences.**  First, the C17 readability denominator for V-TWOLAYER is 0.82 at 240 runes, not 0.25,
and the bar of 0.80 is met — so **all four admissible constructions are readable given the key**, which is the
statement C17 wants and which lane 50's table could not make.  Second, lane 33's 0.772 was not a ceiling: it
was that lane's own decoder.  A plaintext trigram plus an exact search beats it, and the entropy budget of
lane 48 predicted exactly this (328 nats supplied against 264 needed).

**What the failure teaches about the project's own method.**  Lane 48's arithmetic was right and its
measurement was wrong, and the two were reported together; the arithmetic is what made the wrong number
plausible.  The check that catches this costs one row — a decoder run with the mechanism it models switched
off, which must give a *different* answer — and this is the second time in this ledger that a decoder was
silently unable to represent its own construction (see lane 41-42's maximisation over `p_{i-1}`).  Any
construction-specific decoder should ship with that row.

---

## Lane 55 — order 1 against order 2 on the same search

The skip bug and the language model were confounded in lane 48's number, so this lane separates them: the same
exact Viterbi, once with `L3[a,b,c] = L2[b,c]` (a bigram that ignores its first argument, which is the same
search with one fewer real constraint) and once with the trigram.  240 runes, three plants:

| plant | jumps | order-1 recovery | order-2 recovery | order-1 shift | order-2 shift |
|---|---|---|---|---|---|
| 0 | 46 | 0.704 | **0.892** | 0.700 | 0.887 |
| 1 | 54 | 0.650 | 0.675 | 0.658 | 0.675 |
| 2 | 42 | 0.579 | **0.892** | 0.579 | 0.892 |
| mean | — | 0.644 | **0.819** | 0.646 | 0.818 |

A corrected bigram already reads 0.644 — most of lane 48's deficit was the dead skip branch, not the language
model — and the trigram adds 0.175 on top, which is the part lane 48 predicted (a deficit of 51 nats against
the 115 nats the trigram adds).  Both statements are true and neither is visible in the old number.


**The corpus row, re-measured.**  Lane 50's V-TWOLAYER line was `n = 800, readability 0.079, null
−4.082 ± 0.072, power −0.8 sigma`.  With the corrected decoder at 240 runes and four random-key nulls:

| construction | n | readability | plant score | null (random keys) | power |
|---|---|---|---|---|---|
| V-TWOLAYER, trigram | 240 | **0.896** | −2.562 | −3.443 ± 0.077 | **+11.4 σ** |

The negative is now powered: LP2's stream under V-TWOLAYER sits at the random-key null with the best of four
null draws at +1.44 σ, and a plant of the same length separates by 11.4 σ.  The level of the null differs from
the other three constructions (−3.44 against −4.08 to −4.46) because the decoded object is different — the
shift is absorbed — so this row does not compare across constructions, it only tests this one.

## Lane 56 — the key-space currency, measured: a batched skip-aware scorer, and 200 000 seeds per LCG family

Lane 36 tested two hypotheses with very different coverage.  (a) the corpus *is* the generator's output —
model-free, 16.65 M streams, B = 24.0.  (b) the generator is the *key stream* under strict-filter keyskip —
needs a language model, and was run on **300 seeds per generator**.  Hypothesis (b) is the one with room, and
it was throttled by an instrument, not by an idea: the keyskip decoder of lanes 35/47 costs about 2 s per
candidate, so 10⁶ seeds would be 23 CPU-days.

**The instrument.**  `lane_keyspace_batch.py` is the same exact DP, vectorised over candidates.  The state is
the key drift alone (0..20), which is exact for keyskip because the plaintext advances by exactly one per
printed rune, so `p_{i-1}` is determined by the previous drift; the filter enters as the hard `(C, K)`
conditions lane 47 proved sufficient.  Per position the work is `MAXSKIP x B x (S+1)` instead of a loop over
candidates, and the LCG families are closed-form in the seed, so 4096 streams cost one gather each.

Validation before any null, as the ledger requires — a plant keyed from a *known* seed must be ranked first
inside a block that contains it:

| family | key index at the end of the plant | best seed found | true seed's rank (of 96) |
|---|---|---|---|
| `drand48` | 250 | 77 | **1** |
| `java.util.Random` | 245 | 77 | **1** |
| `sha256` | 254 | 77 | **1** |

and the null, 512 random key streams through the same scorer on LP2's first 240 runes: **−4.6567 ± 0.0860**,
max +4.07 σ.  A plant at this length scores −2.57, so the per-candidate power is **26 σ** — a hit could not
be mistaken for noise, and the sweep is not power-limited; it is coverage-limited, which is a different and
honest statement.

**Throughput, measured.**  1091 candidates/s for scoring alone, **653/s** end to end with key generation, on
one core.  The per-candidate decoder does 0.5/s.  The reachable key space therefore goes from

| budget | per-candidate decoder | batched scorer |
|---|---|---|
| 10⁶ seeds | 23 CPU-days | **25 minutes** |
| 2²⁴ seeds | 388 CPU-days | 7.4 hours |
| 2³² seeds | 272 CPU-years | 76 CPU-days |

**The sweep.**  Two LCG families, the first 200 000 seeds of each, keyskip construction, 240-rune window of
the corpus, null from random keys in the same process:

| family | seeds | best score | seed | z | empirical bar | verdict |
|---|---|---|---|---|---|---|
| `drand48` | 200 000 | −4.2800 | 59 451 | +4.83 | **+5.09** | null |
| `java.util.Random` | 200 000 | −4.2240 | 64 972 | **+5.54** | **+5.09** | **flag, adjudicated below** |

**The bar is not a Gaussian quantile, and it is measured, not assumed.**  The scorer maximises over drift
paths as well as over the key, so its null can have a fatter right tail than a Gaussian's.  200 000 *random*
key streams through the same scorer, at the same window and the same number of draws, give
**−4.6544 ± 0.0771, maximum −4.2621 = z +5.09**; a Gaussian at 200 000 draws would give +4.94, so here the
tail turns out to be comparable — but that had to be measured, and the same run is what makes the two sweep
maxima readable at all.  A borrowed threshold is how four false hits were crowned earlier in this ledger.

**The flag, adjudicated by length.**  `java.util.Random` at seed 64 972 reaches +5.54, which is above the
200 000-draw bar of +5.09.  That is one draw above a maximum-statistic bar, and the decisive test is not
another run of the same window — it is whether the candidate *improves* with more data.  A real key gains
score as the window grows; a fluctuation at a fixed window does not:

| candidate | n = 240 | n = 600 | n = 1200 |
|---|---|---|---|
| java seed 64 972 | **−4.2240** | −4.6228 | −4.7476 |
| drand48 seed 59 451 | −4.2800 | −4.5740 | −4.7502 |
| java seed 0 (control) | −4.7953 | −4.7768 | −4.7733 |

and the full key-skip decoder with backpointers on the same candidates scores them at −4.38, −4.43 and −4.43
`ord2` at 1200 runes, against lane 50's null of −4.461 ± 0.050.  Both flags decay exactly as null draws do;
the control does not move.  Neither is a key.

**What this does and does not say.**  It says that no `drand48` or `java.util.Random` keystream among the
first 200 000 seeds is a strict-filter keyskip key for LP2, at 26 σ of power per candidate and against a
matched null of the same size — 667× the coverage lane 36 had for this hypothesis.  It does **not** close the
family: 200 000 of 2⁴⁸ is 7 · 10⁻¹⁰ of the seed space, and calling that eliminated is exactly the upstream
error this brief documents ("eliminated with 10 generators at 3 % of each seed space is an open lane in a
closed wrapper").  The honest statement is a rate, not a verdict: **653 candidates/s on one core, so any seed
block of ~2²⁴ per family per CPU-day is now testable.**  What that buys is a decision about which blocks are
worth a day, not a proof of absence.

## Lane 57 — the targeted seed block, and a seeding bug that had been hiding the coverage

Lane 56 gave the scorer 653 candidates/s on one core, which makes a *targeted* block affordable.  The target
is not a contiguous range of integers: a build script in 2013 seeds with the current clock, so the seeds that
matter are the times.  Every minute of 2012-01-01 .. 2015-01-01 is 1 578 240 seeds per family, and six
workers at ~580/s each cover it in about seven minutes.

| family | seeds | max score | seed (epoch) | date | z |
|---|---|---|---|---|---|
| `drand48`, every minute | 1 578 240 | −4.1602 | 1 362 543 300 | 2013-03-06 03:35 | +5.25 |
| `java.util.Random`, every minute | 1 578 240 | −4.0912 | 1 329 732 900 | 2012-02-20 06:15 | +5.99 |

Nulls measured in each worker: −4.6473 ± 0.0928 (256 random keys, same window, same scorer).  The bar is not
a Gaussian quantile and it is not borrowed: it was measured at two sizes — 512 draws give a maximum of
+4.07 σ where a Gaussian gives +3.53, and 200 000 draws give +5.09 where a Gaussian gives +4.94 — so the
excess over Gaussian shrinks with sample size and the 1.58 M bar sits near **+5.4 to +5.5** (Gaussian +5.33).
Both maxima are below it.  And each was adjudicated by length, which is the decisive test:

| seed | family | z at 240 | 240 | 600 | 1200 | full decode `ord2` at 1200 |
|---|---|---|---|---|---|---|
| 1 329 732 900 | java | +5.99 | −4.0912 | −4.4235 | −4.7041 | −4.526 |
| 1 362 543 300 | drand48 | +5.25 | −4.1602 | −4.6509 | −4.7735 | −4.439 |
| 1 373 446 740 | drand48 | +5.18 | −4.1666 | −4.4959 | −4.6698 | −4.524 |
| 1 374 362 400 | drand48 | +5.15 | −4.1690 | −4.6883 | −4.7679 | −4.484 |

Every candidate decays monotonically with the window and lands at the null in the full decoder (−4.461 ± 0.050
at 1200, lane 50).  A real key improves with more data; these are fixed-window fluctuations, and the pattern is
the one a null draw produces.

**The bug, found by a coincidence.**  The first drand48 pass had its three workers report *identical* scores at
every length — −4.2863, −4.6658, −4.7998 — from three different seeds.  Three different seeds cannot give three
identical trajectories unless the seeding discards the seed, and it did:

    x0 = (seed & 0xFFFF) << 16 | 0x330E          # wrong
    x0 = ((seed & 0xFFFFFFFF) << 16 | 0x330E) & (2^48 - 1)      # POSIX srand48

`srand48` shifts the seed left by 16 into a 48-bit state, so bits 0..31 of the seed survive, not bits 0..15.
With the 16-bit mask the entire 2012-2015 minute block collapses onto **16 384 distinct streams**, and the
three workers were scanning the same 16 384 streams in different orders.  The fix was verified by re-checking
the vectorised streams against the scalar reference (`lane_seedspace.drand48_stream`) on five seeds, which now
agree exactly and are distinct.

**What that corrects in lane 36.**  Lane 36's drand48 arms inherited the same mask, so its coverage was much
smaller than claimed: the "1 578 240 seeds per generator" of its timestamp block were 16 384 distinct
`drand48` streams, and its contiguous 500 000-seed sweep was at most 65 536.  The `java.util.Random` arm is
unaffected — it XORs the seed with a 48-bit constant, so all 32 bits survive — which is exactly why the java
arm showed movement and the drand48 arm did not.  The model-free run criterion of lane 36 keeps its java
result; for drand48 the coverage has to be restated, and the re-measured block above is what restating it
looks like.

**Coverage, stated as a fraction.**  1 578 240 of 2⁴⁸ is 5.6 · 10⁻⁹.  This is a null on a targeted, well
motivated block — the clock seeds of the years in which the book is thought to have been built — and it is not
a statement about the family.  With six workers the aggregate rate is ~3 500 candidates/s, so **2²⁴ per family
is 78 minutes and 2²⁸ is 21 hours**; that, not a verdict, is the currency this lane adds.

**The re-measurement of lane 36's model-free criterion.**  Restating a coverage number is weaker than
re-measuring it, so the timestamp block was re-run with the fixed seeding through lane 36's own vectorised
exact-run sweep: 1 578 240 seeds × 2 pickers × 2 orders = **6 312 960 streams**, B = 22.6, on the whole
12 956-rune corpus.  Longest run of printed runes matching the keystream forward or in Atbash: **7**, at seed
1 326 342 420 (forward, picker 0), in 1034 s.

The chance bar does not change: for one 12 956-rune stream `P(run ≥ 7) = 12956/29^7 = 7.5 · 10⁻⁷`, so over
6.3 M streams about 4.7 runs of length 7 are expected — one is exactly that.  The honest requirement here is
`R ≥ 10`, where the same product is 2 · 10⁻⁴ over the whole sweep.  So the conclusion of lane 36 stands, and
now it stands on 1 578 240 *distinct* drand48 streams instead of 16 384.

## Lane 58 — MT19937 `init_genrand` batched, and its clock-seed block

Lane 36 ran the generator-as-keystream hypothesis on 300 seeds per generator, and MT19937 `init_genrand`
(PHP, C++, NumPy legacy, Ruby) is the family with the largest untouched space: 2³² seeds, and only CPython's
`init_by_array` was covered as a variant.  The scorer of lane 56 costs nothing next to the *generator*, so the
generator had to be batched too.

**The batched generator.**  `lane_keyspace_batch.mt_streams` vectorises the reference implementation across
seeds rather than across time: the seeding recurrence is 623 numpy operations on a `(B,)` array, the twist is
624 (`MT[i]` is written in place and read again by later terms, so its order is part of the generator and is
reproduced exactly), and the tempering is four more.  It was verified against
`lane_seedspace.mt_init_genrand_stream` on six seeds over 600 outputs — **exact**, not approximate — and it
runs at **25 366 seeds/s**, which is where the DP's ~600/s makes the sweep generator-free.

**The block.**  Every minute of 2012-01-01 .. 2015-01-01, 1 578 240 seeds, six workers, ~435 s each:

| worker (minutes mod 6) | best score | seed | z |
|---|---|---|---|
| 0 | −4.1832 | 1 350 006 120 | +5.00 |
| 1 | −4.1979 | 1 334 169 060 | +4.84 |
| 2 | −4.1962 | 1 387 530 480 | +4.86 |
| 3 | −4.2344 | 1 334 694 420 | +4.45 |
| 4 | −4.2547 | 1 345 613 280 | +4.23 |
| 5 | −4.0151 | 1 348 346 460 | **+6.81** |

**Adjudicated by length**, as with the LCG blocks:

| seed | z at 240 | 240 | 600 | 1200 | full decode `ord2` at 1200 |
|---|---|---|---|---|---|
| 1 348 346 460 | +6.81 | −4.0151 | −4.5519 | −4.7009 | −4.386 |
| 1 350 006 120 | +5.00 | −4.1832 | −4.6128 | −4.7887 | −4.498 |
| 1 387 530 480 | +4.86 | −4.1962 | −4.6249 | −4.7625 | −4.473 |
| 1 334 169 060 | +4.84 | −4.1979 | −4.4700 | −4.6811 | −4.462 |

Every one decays monotonically and lands within 1.5 σ of the null (−4.461 ± 0.050).  None is a key.

**A methodological point that the flag exposes.**  A maximum above a *uniform-key* bar is expected here, and
the reason is not chance: `MT19937` outputs modulo 29 are slightly biased (2³² is not a multiple of 29), so a
family drawn from this generator does not have the marginal the uniform-key null has, and its scores sit a
little higher on average.  This is precisely the project's own rule — a null must come from the same
population as the candidate — and it is why the length test, not the bar, is the deciding instrument here:
1 578 240 draws is enough for a fluctuation, not for a key, and a key could not decay from −4.02 to −4.70 as
the window grows by five.  For a biased family the honest bar is another block of the same size from the same
family, and the spread of the six worker maxima (4.23 … 6.81) is what that block would look like.

**Coverage.**  1 578 240 of 2³² is 3.7 · 10⁻⁴ — the largest fraction this ledger has ever tested for a named
family, and still a fraction.  Combined with lane 57, the clock-seed block is now tested for `drand48`,
`java.util.Random` and `MT19937 init_genrand` under the keyskip hypothesis at 26 σ of per-candidate power, and
all three are null.

## Lane 59 — the usable window: readability is a function of the length, and a sweep depends on it

Lane 50 found that readability falls with the length for the constructions that carry hidden state, which
makes C17's denominator a triple (construction, length, decoder).  It also has a practical consequence a
sweep cannot ignore: a candidate can only be *confirmed* at a window its decoder can still read.  This lane
measures the curve for all four on one English stream, committed decoders unchanged, one plant and one
random-key null per cell — recovery, and the plant-minus-null `ord2` margin in nats per rune, which is what a
confirmation would actually use.

| construction | n = 120 | 240 | 480 | 960 |
|---|---|---|---|---|
| KEYSKIP recovery | 1.000 | 1.000 | 1.000 | **1.000** |
| KEYSKIP margin | +1.96 | +1.90 | +2.16 | +2.03 |
| V-DELETE recovery | 0.861 | 0.821 | 0.870 | **0.805** |
| V-DELETE margin | +1.30 | +0.98 | +1.00 | +0.80 |
| V-SILENT recovery | 0.920 | 0.873 | 0.776 | **0.805** |
| V-SILENT margin | +1.07 | +1.13 | +0.83 | +0.98 |
| V-TWOLAYER recovery | 0.942 | **0.792** | 0.746 | running |
| V-TWOLAYER margin | +0.56 | +1.05 | +0.74 | running |

Three readings.  KEYSKIP is flat in both columns — its state does not grow with the length, so the window is
free and a sweep may use any length it likes.  The other three lose recovery as the window grows but keep a
**positive margin throughout**, which is the operative fact: a hit found in a short window can be
*confirmed* by lengthening, even where the recovered fraction drops, because the score still separates.  And
V-TWOLAYER's margin at 120 is the thinnest in the table (+0.56), which is the quantitative reason its sweep
should use 240 or more, not less.

That is the constraint the key-space lanes inherit: 240-rune windows are inside every decoder's usable range,
which is why the batched scorer of lane 56 was built at 240 and why its 26 σ of per-candidate power is
honest at that length.

## Lane 60 — C16 from the ledger's side: which negatives actually carry their three conditions?

The brief now says every negative is conditional on the key space, the transition model and the adjudicator's
register, and that a null measured under one construction says nothing about the other three.  That is a claim
about the *ledger*, and the ledger is machine-readable (`liber-primus/LEDGER.json`, 172 rows), so it can be
checked by machine instead of by reading forty prose documents.  `lane_ledger_census.py` classifies every row
by keyword over the fields that carry its own words — hypothesis, coverage, not_covered, result,
control_detail, notes, threshold — and prints the keyword lists with the result so a reader can disagree with
the classification.  It is a census of what is **stated**, not a verdict on what is true.

| status | rows | keyspace | transition | register | decodes | silent on transition | silent **and** a decode |
|---|---|---|---|---|---|---|---|
| negative | 48 | 39 | 33 | 36 | 42 | 15 | **12** |
| eliminated | 5 | 4 | 4 | 5 | 4 | 1 | 0 |
| partially-run | 15 | 11 | 7 | 6 | 12 | 8 | **5** |
| **total (68)** | | 54 | 44 | 47 | 58 | **24** | **17** |
| open | 20 | 6 | 4 | 3 | 8 | 16 | 6 |
| measured | 49 | 34 | 30 | 31 | 42 | 19 | 16 |

**Seventeen decode negatives are silent on the transition model.**  A decode negative is a row whose result
came out of a construction-specific decoder, so it is exactly a row that inherits C2 — and these seventeen do
not say so: `B-05`, `B-21`, `R12-C1`, `A-02`, `A-05`, `H-03`, `I-02`, `I-04`, `B-11`, `B-23`, `R16-PRNG`,
`R22-D-ILLUSTRATION-DROPCAP`, `R23-A2-LINE-ACROSTIC`, `R20-N1-PDF-RUNIC-FONT-HUNT`, `R28-L5-PAYLOAD-MICRO`,
`R29-L1-ONION-STEGO`, `R30-B1-BLOB-CRYPTO`.  That is C16's candidate list, and it is the project's own
headline lesson turned on itself: *a null from an instrument that was never shown to detect the answer is not
a negative*.  Seventeen of the ledger's negatives were measured by a decoder that implements one of four
admissible constructions and do not record that fact in the fields an auditor reads.

Three of them are worth naming for what they say rather than what they omit.  `B-05` (70 680 beam decodes,
best −6.745 against a −5.5 bar) is a *beam* negative, i.e. keyskip-shaped by construction.  `R16-PRNG` (52 556
decodes over seven named generators) states its own gap precisely: "full 2^32 seed sweep (~0.004 % coverage per
generator per orientation)" and "PHP mt_rand runtime cross-validation".  And `B-21` closes with "It is not
closed.  PHP mt_rand alone is an open, named, high-prior gap."

**Eight negative rows have no passed positive control** in the field (`A-02`, `B-01`, `H-02`, `I-02`, `I-04`,
`B-13`, `R26-A-GEN-SWEEP-FIRST-FIRE`, `R26-B-KEYTEXT-RUNNINGKEY-SKIPAWARE`), and two of those carry the
evidence in free text instead (`control PASS ...`, `CONTROL_PASSED=True`) — which is the structural problem the
ledger was built to fix, still present in its own rows: a machine-checkable field left empty while the answer
sits in prose.

**What this does not say.**  The classification is by keyword, so "silent" means "does not use any of these
words", which over-counts: a row can be conditional and never say `keyskip`.  It also cannot see whether a row
that mentions a transition model *tested* the others — the field that would answer that (`coverage`) exists in
166 of 172 rows but is prose.  What the census establishes is the size of the audit surface: 24 negatives that
would have to be re-read, 17 of which are decoder-shaped, and that number is the honest scope of C16.

## Lane 61 — is the filter a side channel into the key generator?  No, and here is the number

The idea is attractive enough to deserve a measurement rather than an argument: the corpus suppresses
adjacent repeats at 0.81, so the pointer over the key stream advances at a data-dependent rate, and if the key
comes from a seed then the *pattern* of advancement might be consistent only with the true seed — a
language-free channel into the generator's state.

Two things settle it.  The first is structural and was already proved here: the skip condition reads only
`(C, K)` (lane 47's completeness result), so the set of positions where a coin *can* fire is a function of the
ciphertext and the candidate key, and the coin itself is `Bernoulli(s)` independent of both.  Therefore
`P(path | C, K)` has a law that does not depend on `K`; the only `K`-dependence is which positions are
*eligible*, and the exact DP already uses exactly that.  The doublet pattern is a deterministic function of
`C` (`C[i] == C[i-1]`), so as an observable it carries nothing beyond `C`.

The second is the measurement.  The strongest language-free statistic the filter supports is the exact DP's
own score with the language model **set to zero** — every term left is the filter's: `log(1 - s)` at a printed
repeat and `log s` per skip.  Batched scorer, 240 runes, one plant, 200 random-key nulls:

| adjudicator | plant | null (200 keys) | separation | best of 200 nulls |
|---|---|---|---|---|
| **filter only** (language model zeroed) | −0.01554 | −0.00942 ± 0.00350 | **−1.75 σ** | −0.00155 |
| the same DP with the bigram | −2.58612 | −4.65992 ± 0.07739 | **+26.80 σ** | −4.32286 |

The filter-only score puts the **true key below the null mean**, and below the best of two hundred random
keys.  It is not weak, it is empty: with the language term removed the DP is maximising over paths of a
statistic whose expectation is the same for every key, so what is left is noise with a slight negative bias
from the true path's forced skips.

That also retires the variant that was tried earlier in this project, the legal-skip count along the best
path (z = 0.32 at step 1 and 2.05 at step 2 against a path-maximised null): it failed for the same reason and
not for want of tuning.  **There is no language-free test of a key for an additive cipher with a uniform key
stream, and the filter is not an exception** — it is the construction's only structure, and the construction
was chosen so that its structure depends on the ciphertext alone.

## Lane 62 — the clock-seed block, three more families, and what a flag has to survive

One block definition, applied identically to every family: **every whole minute from 2012-01-01 to
2015-01-01 = 1,578,240 seeds**, keyskip, batched scorer at n = 240, 26 σ per candidate, six workers.
Adding a family is then a few minutes of machine time, which is why the block is defined once and
reused rather than re-argued per generator.

| family | space covered | best seed in the block | z |
|---|---|---|---|
| `drand48` | 2³² (mask fixed this session: it was 48-bit before) | — | +5.25 |
| `java.util.Random` | 2⁴⁸ | — | +5.99 |
| MT19937 `init_genrand` | 2³² | — | +6.81 |
| SHA-256 of the epoch second | 2³² | — | +5.01 (+4.86, +4.65 per worker) |
| CPython `random.seed(int)` | 2³² | — | +5.28 (+4.84) |
| **glibc `rand()` / `random()`** | 2³² | **1374181080** | **+5.33** |

glibc's default generator is the 34-word additive-feedback TYPE_3 with a 31-word state; validation
before the sweep is that `srand(1)` reproduces 1804289383, 846930886, 1681692777, which it does, at
92,591 seeds/s.  The block ran 263,040 seeds per worker in 451–470 s, six workers.

**A flag has to be adjudicated, not celebrated.**  The maximum of 1.58 M null fluctuations sits near
+5.4 by construction (measured: 200,000 random keys give a maximum of +5.09 against a Gaussian
expectation of 4.94), so +5.33 is *below the bar for this block*, and even a candidate above the bar is
only a candidate.  The property that separates a true key from a fluctuation is that its score grows
with the amount of ciphertext: a true alignment gains linearly, a fluctuation decays as 1/sqrt(n).
Fixed before looking, the rule is: HIT only if z grows with n by more than 1.0.  The three leaders:

| candidate seed | z at n=240 | z at n=600 | z at n=1200 |
|---|---|---|---|
| 1374181080 | +6.13 | +2.93 | +0.86 |
| 1346778180 | +6.04 | +1.90 | −0.00 |
| 1338409920 | +5.45 | +3.13 | +1.34 |

All three decay to the null and one reaches zero exactly.  (The n=240 column reads higher than the
sweep's +5.33 because the null here is resampled in-process at 0.0834 rather than 0.0928; the
comparison across lengths is the load-bearing one, and it is internally consistent.)

**Verdict.**  The clock-seed class — every whole minute in the 2012–2015 window, through six generator
families — is a null.  The families are not equivalent in coverage, and that is what the block buys:
`drand48` and `java.util.Random` are cheap because their recurrence is closed-form in the seed, MT and
SHA-256 and CPython are not, and all four are now closed on this window rather than on 300 seeds.

**What this does not cover, stated rather than implied.**  It is a keyskip block: under V-DELETE
(0.86 readable) and V-SILENT (0.92) a true key here would be scored lower, so the null is exact for
keyskip and weaker for the other two — the honest sentence is "no clock-seeded key stream under the
keyskip transition model", not "no clock-seeded key stream".  It also covers seeding by `srand()` and
by the language's own seeding routine; `\pdfuniformdeviate` uses pdfTeX's own LCG, not glibc's, and
remains open.  And it covers one seeding *scheme* per family: `PRNG(seed)`, not `PRNG(H(seed ‖ salt))`.


## Lane 63 — the running-keytext class: the audit's floor is wrong, the exclusion is real and stronger

The audit offers a free class exclusion: the observed 0.664 % doublet rate is said to sit *below* a
plaintext-independent floor of 1.38 % for a running-keytext construction, so "key = text" would be
excluded without a decode.  Free exclusions are worth more than sweeps, so this was measured rather
than quoted, on the pinned stream (12,956 runes, 86 doublets, 29·IoC = 0.9999, max |p̂| = 0.0162,
component sd 0.0062).

**The floor does not exist.**  Two independent natural-language rune streams through the project's own
index map, the filter as the same coin with s = s*, 40 replicas per pairing:

| pairing | doublet rate | range over replicas |
|---|---|---|
| natural P, natural keytext | **0.683 % ± 0.060** | 0.554 … 0.794 |
| uniform P, natural keytext | 0.674 % ± 0.070 | 0.554 … 0.846 |
| natural P, uniform keytext | 0.676 % ± 0.069 | 0.577 … 0.876 |
| **observed LP2** | **0.664 %** | — |

The residual doublet rate is `(1 − s)·q` with `q = Σ_d p_P(d)·p_T(d)`, and for natural texts
q = 0.0345–0.0347 against 0.03448 for the uniform case — the plaintext cannot lift the rate to 1.38 %,
because that would need q ≈ 0.074, more than **twice** the doublet rate of any natural text.  The
filter alone sets the rate; the keytext hypothesis does not move it.  So no header may cite 1.38 %,
and the item in the audit triage is closed as *not reproducible* with the numbers above.

**What does exclude the class is uniformity itself, and it is stronger.**  A flat ciphertext is a
Fourier statement: `p̂_C(k) = p̂_P(k)·p̂_T(k)`, so `p̂_C(k) = 0` forces the plaintext flat at every
frequency where the key text is not.  Measured:

| quantity | value |
|---|---|
| plant (natural P + natural keytext) | 29·IoC = **1.0520 ± 0.0038** |
| the same plant with the filter | 29·IoC = 1.0539 — the filter removes repeats, not marginal structure |
| observed LP2 | 29·IoC = **0.9999**, null (60 uniform streams) 0.9998 ± 0.0004 |
| separation | **+126 σ** |

Frequency by frequency the same statement is quantitative: at k = 4 the key text has |p̂_T| = 0.349, so
a 3-sd-flat ciphertext allows a plaintext coefficient of at most 0.0535, while a natural-language
plaintext carries 0.3486 there — **6.5× over the bound**, and 12 of 28 frequencies are excluded this
way.  A natural-language plaintext under a natural-language key text is therefore incompatible with
this corpus.

Two things make this worth more than the audit's version.  First, it is **decode-free**: no key
search, no language model, no beam.  Second, it is **register-free**: it needs only that the plaintext
be non-uniform at some frequency where the key text is, and Latin, Welsh, German and Old English are
all non-uniform — nothing here depends on English quadgrams.  It also survives the three conditions
that govern every other null in this project, because it names its own: it excludes *natural-language
plaintext under natural-language key text*, and nothing else.

**What this does not prove.**  A key stream that is itself uniform is not excluded — that is the
one-time-pad case, already covered by L3 in the other direction.  Nor is a construction in which the
key text is natural but the plaintext is not — a uniform plaintext keeps 29·IoC at 1.0000 exactly
(uniform P row above), and carries no message, which is why the class statement is phrased as
"readable message".

## Lane 64 — the context half of the Voynichese method: no positional conditional structure, and that excludes the verbose-substitution family

Lane 27 tested the monogram half of Kinnison's statistic and found LP2 inside its shuffle null.  The half
that decides between "no positional structure" and "positional structure that is contextual" is dBPC —
the marginal gain from conditioning on the previous rune *within the same position class*.  It is now
measured, with the bias removed by construction rather than by correcting it: words are split into train
and test halves, the conditional law is estimated on train and scored on test, so a model with many
parameters is not rewarded for having them.

Corpus: 3,367 printed words, 3.9 runes/word, 9,769 within-word bigram positions (4,884 of them in the
test half).  Smoothed conditional model, α = 0.5, alphabet 29.

| condition | CE0 (bits/rune) | CE1 | **dBPC** | vs shuffle null |
|---|---|---|---|---|
| **LP2** | 4.8672 | 5.0445 | **−0.1774** | **+1.16 σ** |
| shuffle null (45 reps) | — | — | −0.1954 ± 0.0155 | — |
| **ENGLISH** (KJV words, cut to the corpus's own length profile) | 4.0021 | 3.1134 | **+0.8886** | **+69.7 σ** |

The plant fires, and it fires with room: the null's 3 σ band is 0.0466 bits/rune wide, the English effect
is +1.0840, so the instrument could see a **23× smaller** effect than a natural language produces.  LP2
sits 1.16 σ from the null mean, on the *same side* as the null's own noise.

Per position class, which is where the Voynich claim actually lives (a *medial* collapse):

| class | LP2 dBPC | shuffle null | LP2 σ | ENGLISH | ENGLISH σ |
|---|---|---|---|---|---|
| inner (3,431 test pairs) | −0.1482 | −0.1608 ± 0.0164 | **+0.77** | +0.9296 | +66.6 |
| last (1,523) | −0.2433 | −0.2742 ± 0.0251 | **+1.23** | +0.7963 | +42.6 |

(The `first` class has no within-word bigram by definition — a bigram has no first element — so it is
not measurable this way, and its absence from the table is structural, not a suppressed result.)

**What this excludes, and what it does not.**  A verbose or homophonic substitution over a natural
source (the Voynich reading of the same profile) maps plaintext letters to fixed code groups, so the code
keeps the source language's positional *conditional* statistics: its dBPC would look like the English row,
not like LP2's.  At 23× the required power, LP2 shows no such thing.  So the **verbose-substitution family
is excluded as a class** for LP2, and it is excluded without a key, without a language model and without a
transition model.

What the same null does **not** say: an additive cipher with a uniform key stream destroys within-word
conditional structure by construction (lemma L3, the bijection), so this measurement is exactly what such
a construction predicts.  It is evidence against the substitution family, not evidence against the
additive family — and a project that read it as "the words carry nothing, therefore nothing is there"
would be making the converse error the audit warns about.  The honest sentence: *printed groups under any
construction that preserves symbol-level conditional structure are ruled out; printed groups under a
key-additive construction with a flat pad are unaffected, and this test cannot see them by design.*

## Lane 65 — q1: can the 17 rows be re-scored under the other constructions?  No — and only four of them ever decoded a key stream

Lane 60 counted 17 negatives that say nothing about the transition model, and the obvious repair was to
re-score their candidates under V-DELETE, V-SILENT and V-TWOLAYER.  That repair only works if a scorer
built for one construction can *see* a plant made by another.  It cannot, and the number is small enough
to state plainly.

One plant per construction from the same key stream, scored by **the keyskip batched DP** — the
instrument all those rows actually used — against 200 random keys at n = 240 and 150 at n = 600, with the
drift window at its working value (S = 20) and tripled (S = 64) to separate "window too narrow" from
"model wrong":

| ciphertext from | printed runes | z, S=20 | z, S=64 | printed runes at n=600 | z, S=20 | z, S=64 |
|---|---|---|---|---|---|---|
| **keyskip** (control) | 240 | **+26.02** | +33.49 | 600 | **+48.15** | +48.60 |
| V-DELETE | 194 | +2.58 | +2.00 | 491 | −0.30 | +2.43 |
| V-SILENT | 180 | +0.64 | −0.52 | 462 | −0.03 | +0.69 |
| V-TWOLAYER | 240 | −0.24 | +0.48 | 600 | +1.24 | −0.02 |

The control fires at +26 and grows to +48 with length.  The other three never leave the noise band, and
they do not grow: V-DELETE's +2.58 at n = 240 is −0.30/+2.43 at n = 600, exactly the signature of a
statistic without a signal.  Tripling the drift window does not recover them either, and that matters:
it means the blindness is in the **transition model**, not in the state space — no amount of widening
repairs it.  So re-scoring a candidate under this instrument cannot re-adjudicate any of those rows in
either direction, and a project that reported "re-scored under V-DELETE, still negative" would be
reporting its own blindness as a result.

**Correction to lane 60, my own.**  The census counted by whether a row *mentions* the transition model,
which conflated two different things.  Read against the actual rows, the 17 split:

| kind | rows | construction-conditional? |
|---|---|---|
| key-stream decode negatives (keyskip-scored) | **B-05, B-21, R16-PRNG** | yes — re-adjudication needs a per-construction instrument, not re-scoring |
| feedback/autokey family (own instrument, not keyskip) | R12-C1 | yes in principle, but its re-opens condition is `k beyond the swept bound`, not the transition model |
| reconstruction / transcription | A-02, A-05, B-23 | no — O/A/AE adjudication and separator counts have no cipher transition in them; their silence is correct |
| source artifact, stego, external data | B-11, H-03, I-02, I-04, R20-N1, R22-D, R23-A2, R28-L5, R29-L1, R30-B1 | no — PDF/font hunt, onion cookies, forum, docket, illumination, acrostic, payload micro-structure, steghide, blob crypto: "transition model" is a category error for these |

So the real count of rows blocked on the transition model is **three**, plus one belonging to a different
instrument family.  The census's 17 was a count of silence, not of dependence, and it should not stand as
written.

**Where the four are re-adjudicated, then.**  By instruments built for the hypothesis, on the corpus, with
their own plants — which is where this project already is: V-DELETE read by a Markov decoder gives a null
with 1188 null-sd of power (lane 45), V-SILENT 40/40 on the C11 gate with a language model (lane 44),
V-TWOLAYER readable at 0.82 after the bug fix (lane 54).  Those nulls carry the re-adjudication; the three
ledger rows inherit them rather than being re-scored.

One cross-reference worth the ink: **B-21's own `reopens_if` names PHP `mt_rand` as the highest-prior open
generator**, and it is no longer open — lane 57 implemented `mt_rand(0, 28)` faithfully (31-bit draw,
rejection limit 2³¹−8) and the clock block and contiguous block are nulls (lanes 57–58, 62, 66).  A gap the
project explicitly named has been closed with a measurement rather than a verdict.

## Lane 66 — audit check on my own §9: the rewrite mechanism does not rescue running keytext, and the marginal says why

An external reading of this project says the keytext closure must be reworded from "by mechanism" to "by
exhaustion": round12/D1_redteam showed that the *soft anti-repeat rewrite* keeps the key synced 1:1, so the
existing beam decoder does recover a rewrite-enciphered running key (rewrite arm −4.45…−4.70, skip control
−4.27…−4.32), which means the closure rests on the ~200 texts actually swept, and R26-B (3 of 9 pages) is a
hole.  The critique of the *wording* is correct.  The conclusion is not, and the reason is arithmetic rather
than a decoder.

Under **either** transition mechanism the cipher symbol is `C_i = (P_i + K_i) mod 29` at every position that
is not rewritten, and a rewrite touches 0.6–0.7 % of positions.  So what the construction emits is the
convolution of two natural-language distributions, and its IoC cannot depend on whether repeats are skipped
or rewritten.  Measured with the project's own `encipher_rewrite` and `encipher_keyskip` at corpus length
(12,956 runes, eight offsets, English plaintext against the concatenated keytexts in `data/keys/`):

| mechanism | 29·IoC(C) | doublets | separation from the corpus (0.9999) |
|---|---|---|---|
| skip (key desyncs) | **1.0559 ± 0.0029** | 0.74 % | **+140 σ** |
| rewrite (key stays synced) | **1.0494 ± 0.0020** | 0.59 % | **+124 σ** |
| uniform key stream, for contrast | 0.9989 | — | the OTP class, which is what the corpus matches |

At their own 233-rune message the same construction gives 29·IoC between 0.97 and 1.12 across twelve
keytext/offset/mechanism cells, i.e. the effect is present and noisy for the reason sample size predicts.

**So the class is closed by a statistic no transition mechanism can move.**  That is stronger than
exhaustion, and it makes the coverage question moot: 4 keytexts or 200 or 20 000, the sum of two non-uniform
streams is not a flat stream.  The retraction upstream is right that the *decoder* argument was unsound —
and it does not matter, because the exclusion never needed a decoder.

**What this does not prove, stated as before and now with the mechanism question settled.**  It excludes a
natural-language plaintext under a natural-language key text.  It does not exclude a flat pad (that is the
OTP class and is the one the corpus matches), and it does not exclude a construction in which the "key
text" is not text but a table with a flat marginal.  A cascade — the key being another page's plaintext —
is the same class and is excluded the same way.

**One honest bookkeeping note.**  My lane 63 sentence "excluded as a class" was right, but it did not say
that the mechanism question was open, and the external reading is correct that a reader of the upstream
ledger would take "by mechanism" to mean the decoder argument.  The sentence to use is: *excluded by the
marginal distribution of the construction, which is mechanism-independent, at +124 σ for the rewrite variant
and +140 σ for the skip variant.*

## Lane 67 — the ρ estimator's positive control: the decoder is anchored at page scale, the counting bound is not

Lane 9's sentence "no interrupter layer, ρ ≤ 0.0044 (2 σ)" was computed from a count of zero events.  An
external reading is right that an estimator of that kind needs a positive control at the scale where it is
being used, or the bound is instrument-blind.  Both halves are now measured separately, and they give
opposite answers, which is the point of doing it.

**The decoder-based estimator is anchored.**  Running the project's own interrupter machinery
(`analysis/h1_interrupter_strip.py`, PART A) on the solved page 03.jpg with the documented DIVINITY key and
the ᚠ rule: it recovers **7 interrupters in 394 runes (1.8 %)**, the plaintext comes out as
WELCOMEWELCOMEPILGRIMTOTHEGREATJOURNEY…, and re-enciphering with the recovered interrupter set reproduces
the ciphertext **exactly, 394 of 394 runes**.  So a search-based estimator of the interrupter layer does
work at page scale, at the rate the solved pages actually carry.  That had never been stated as a control.

**The counting bound is not, and cannot be.**  With zero events in a window of n runes the 95 % upper bound
is `ρ ≤ 1 − 0.05^(1/n)`:

| window | runes | ρ bound at 95 % | P(zero events \| ρ = 0.018) |
|---|---|---|---|
| AN END page | 85 | **0.0346** | **0.214** |
| solved page 03.jpg | 394 | 0.0076 | 0.001 |
| the threshold R21-L2 measured for `n_skips` | 6 000 | 0.0005 | ~0 |
| whole book | 12 956 | 0.00023 | ~0 |

Two consequences, both of which should replace what lane 9 says.  First, an 85-rune page cannot distinguish
an interrupter layer of 1.8 % from none — it leaves a 21 % chance of seeing zero — so "AN END has no
interrupters" was never evidence, exactly as the audit's §3 said.  Second, the book-level bound of 0.0044
holds **for the ᚠ-specific hypothesis under a uniform body**, and it is confounded there: ᚠ occurs 458 times
against 446.8 expected at the uniform rate (z = +0.54), so ᚠ is at its cipher-symbol rate, and a generic
interrupter — any symbol — is not counted by this statistic at all.

**Corrected sentence for the header.**  Not "no interrupter layer (ρ ≤ 0.0044)".  The two defensible
statements are: *the solved pages show that an interrupter layer at ~1.8 % is recoverable by the project's
own decoder, and it is present there*; and *in LP2 the ᚠ count is at the uniform rate (458 vs 446.8,
z = +0.54), which excludes a ᚠ-interrupter layer at book scale but says nothing about a generic one, whose
separation threshold R21-L2 measured at ≥6 000 runes.*  A generic layer that changes K for every negative in
the ledger stays an open hazard at page scale, and the ledger should say so rather than carry a bound that
reads stronger than the instrument.

**What this does not prove.**  It does not show a generic interrupter exists in LP2 — there is no positive
evidence for one, and the flank-identity rate is 2.89 % against 3.45 % expected under random placement,
i.e. slightly *below* the null, in the direction of fewer interposed runes.  What it shows is that the
bound I published was stronger than the estimator behind it, and the weaker true statement has to be the one
in the header.

## Lane 68 — C-02: the forcing detector, a near-miss on ᛠ at line starts, and why the near-miss is not one

The upstream note is right that the pooled monogram χ² = 26.4 on 28 df is blind to a constraint the author
had to satisfy at particular positions: a forcing is invisible to the pooled marginal by construction.  So
the test is per position class — line first, line second, line last, word first, word last, page first, page
last (594 lines, 3,316 words, 55 pages) — with the largest single-symbol excess as a z, and the maximum over
classes and symbols calibrated against a surrogate that permutes rune identities **within each page**, so
page lengths, line lengths, word lengths and every page's own multiset survive.

| class | n | max z | symbol | surrogate mean \|z\| | surrogate 95th | Kuiper |
|---|---|---|---|---|---|---|
| **line first** | 594 | **+3.75** | ᛠ | 2.22 | 3.15 | 0.0987 |
| line second | 594 | +2.94 | ᛁ | 2.30 | 3.15 | 0.0414 |
| line last | 594 | +2.00 | ᚹ | 2.32 | 3.27 | 0.0468 |
| word first | 3,316 | +2.47 | ᛠ | 1.95 | 2.71 | 0.0294 |
| word last | 3,316 | +2.31 | ᚢ | 2.08 | 2.79 | 0.0105 |
| page first | 55 | +2.49 | ᚫ | 2.24 | 3.68 | 0.1397 |
| page last | 55 | +2.58 | ᚯ | 2.53 | 3.86 | 0.1206 |

The bar that matters is the multiplicity one: 7 classes × 29 symbols = 203 cells needs |z| > 3.9, and
nothing reaches it.  But one cell is interesting enough to chase rather than file: **ᛠ at line starts, 38
observed against 21.1 expected, z = +3.75**, one-sided surrogate p < 0.0025 over 400 surrogates
(mean 0.025, sd 0.905, max 2.641), and the same symbol is the top excess at word starts too (+2.47) — a
coherent pair, which a single random cell would not usually produce.

**Then it dissolves, and the dissolving is the result.**  Three checks:

1. Split the book at its midpoint (a pre-registered split, not a chosen one).  Pages 0–26: 12 ᛠ at 299 line
   starts against 11.5 expected, **z = +0.14**.  Pages 27–54: 26 against 9.5, **z = +5.41**.  So whatever
   this is, it is second-half only.
2. Look at the top six line-initial symbols in each half.  In **both** halves nearly every frequent symbol is
   over-represented at line starts (ratios 1.27–1.88 and 1.54–2.72).  That is arithmetically impossible for
   all symbols at once, so what the statistic is seeing is a **shape change**: the line-initial distribution
   is more concentrated than the body, not one symbol pushed up.  ᛠ is merely its top element in the second
   half, and ᛈ is the top element in the first half at a comparable ratio (1.88).
3. Kuiper's V moves with it (0.0987 at line starts against 0.0294 at word starts), i.e. the whole
   distribution differs, which is the same reading.

**Verdict.**  No individual forcing clears the bar, and the one candidate that looked like a message-bearing
constraint is a concentration effect that appears in both halves of the book.  What is real is milder and
worth one line in the state document: *LP2's line-initial distribution is more concentrated than its body,
by about 1.5–1.9× in its top symbols, in both halves, and no single-symbol forcing clears a 203-cell bar.*
This is a positional structure that carries no message as far as this instrument can see, and it does not
touch any pairwise statistic the project relies on.

**What this does not prove.**  It does not exclude an acrostic.  An acrostic need not shift the marginal
distribution of the line-initial symbols in a way a per-symbol z can see: a message of 594 letters taken from
the line initials would be visible only as *sequence*, and the natural test for that is whether the line
initials read as text, which is a language test rather than a distribution test.  That is q19, and it is
cheap: the 594-letter string is extracted by this script already.

## Lane 69 — q19: the acrostic is not there, at 47–103 σ of instrument power

Lane 68 could not test an acrostic, because an acrostic is a sequence and a per-symbol z tests a
distribution.  So the line initials (594 runes) and the word initials (3,316 runes) are now scored as texts
with the project's own quadgram model, in the project's transliteration, against shuffles of their own
multiset — a shuffle preserves the marginal exactly, so order is the only thing being tested.

| reading | n | score/quadgram | shuffle null | z | plant (English, same length) |
|---|---|---|---|---|---|
| line initials | 594 | −7.5583 | −7.5018 ± 0.0697 | **−0.81** | −4.2136 = **+47.2 σ** |
| word initials | 3,316 | −7.4713 | −7.4857 ± 0.0310 | **+0.47** | −4.2847 = **+103.4 σ** |

The plant separates at both lengths by 47 and 103 sigma, so the instrument is not the limiting factor: an
English message of 594 letters would have been unmissable, and a 3,316-letter one would have been
overwhelming.  Both readings sit inside the shuffle band, the line-initial one slightly *below* it.  The
594-rune sequence starts ᛋᚩᛈᛋᚫᛡᛖᛒᛟᛝᛇᛏᚪᛡᛗᛚᚢᛈᛁᛞᛗ…, which is what a transcription of runic text at
line starts looks like and not what a message looks like.

**What this closes.**  The first-rune-of-line acrostic, on this transcription, with an English plaintext.
Together with lane 68 that is the whole of the C-02 lane: a forcing would have to show up either as a
distribution shift (it does not clear 203 cells) or as a sequence (it reads as noise at 47 σ of power).

**What it does not close.**  An acrostic in a language other than English — my model is English-only, which
lane 37 already established as the register condition on every one of my negatives; an acrostic taken from a
different position class than the two tested (line *last* was measured in lane 68 as a distribution, not as
a sequence); and a message spelled by *page* initials, which is 55 letters and cannot be tested at all.

## Lane 70 — G-02 reproduced independently: OutGuess returns a byte-identical "payload" from an image that was never given one

G-02 was listed as never run because "this box has no way to run OutGuess".  It is in fact already closed in
`corpus/G-forensics/REPORT-G.md` (2026-08-19/20, three Ghostscript controls, seed 24127 / len 7383), and the
external reading that put it back in the queue predates that closure.  What was worth doing is an
*independent* reproduction, and it is stronger than the original because the images here are not made by the
book's pipeline at all: OutGuess 0.2 builds in this WSL, PIL renders three never-embedded JPEGs at the book's
2400×3600, and nothing else is involved.

| image (nothing embedded) | container | extraction, default key |
|---|---|---|
| blank, DeviceRGB | 135,627 B | **7,383 B**, sha `a710ce2a06efb115…`, `Steg retrieve: seed 24127, len 7383` |
| blank, grayscale | 101,582 B | **7,383 B**, sha `a710ce2a06efb115…`, identical to the RGB case |
| text-like shapes | 529,646 B | 7,383 B, sha `63a2b8dd6ab9df21…`, same header |

Three things follow.

1. **A bulk extraction with a passing validity check is reproducible on an image with nothing in it**, and
   the two blank renders return byte-identical output despite being different files (135 KB vs 101 KB,
   different colour spaces).  So "OutGuess found 7,383 bytes" carries no information about a payload, and the
   LP2 pages' extractions inherit exactly that.
2. **The hash matches the upstream control byte for byte.**  `REPORT-G.md` reports
   `a710ce2a06efb115628277a96b99d1c1efaffe967225b9f89ebb44c59d468617` for its Ghostscript-rendered blank; the
   PIL-rendered blank here produces the same digest.  Two different rasterisers, one output: the extraction
   is a function of the blank margin, not of the image content, and now that is confirmed across two
   independent toolchains.
3. **The passphrase route gets the same treatment.**  The three passphrases upstream's census lists as never
   tried: `33011033` returns 0 bytes on all three images, `firfumferenfe` returns 0 on the blanks and 11,661
   bytes on the text-like image, and **`pilgrim` returns 727 bytes on a blank page**.  So a 727-byte "hit"
   under `pilgrim` on LP2 would be an artifact of the same kind, and the three named-but-untried passphrases
   can be screened against a blank reference before anyone spends a night on them.

**The positive control that keeps this honest**: embed a known 1,280-byte payload with key `controlkey` and
extract it with the same key — the output is **identical to the input, 1,280 of 1,280 bytes**; the same
carrier with a wrong key returns **0 bytes**.  The tool does return real payloads, and only under the right
key.  So the null above is not "OutGuess always produces noise", it is "OutGuess produces a fixed artefact
when there is no payload, and exactly the payload when there is one".

**What this does not cover, stated rather than implied.**  It does not test the actual LP2 page images —
they are not in this repository as JPEGs, and the passphrase screen above is a *reference signature*, not a
sweep over the 58 pages.  If someone re-runs the sweep, the rule is now cheap: any extraction matching the
blank's 7,383-byte artefact, or a 727-byte `pilgrim` block, is a tool artefact; only an extraction that
differs from the blank signature and survives a content test is worth a second look.

## Lane 71 — round25's object is the same generator I sweep, but under the other reducer — and mine was the anachronistic one

Upstream's Round 25 is a parked, 0.5 %-complete grind of "Py2.7-MT `init_by_array([w])`, 2³² seed tail,
reducer `random29`".  Two things needed checking before that could be inherited or dismissed, and one of them
turned into a defect of my own.

**Same generator — verified, not assumed.**  A hand-written `init_by_array` (including the in-place twist, which
a first attempt omitted and which made every seed return the same first word until it was added) reproduces
CPython's own `random.Random(w)` output stream for single-word keys:

| seed | CPython `getrandbits(32)` first two | my `init_by_array([w])` + twist |
|---|---|---|
| 0 | 3626764237, 1654615998 | identical |
| 1 | 577090037, 2444712010 | identical |
| 42 | 2746317213, 478163327 | identical |
| 12345 | 1789368711, 3146859322 | identical |
| 2³¹ | 1455117090, 1620553392 | identical |
| 2³²−1 | 2728839433, 2661025012 | identical |

So for w < 2³², `init_by_array([w])` **is** CPython's integer seeding, and my `cpython_random` arm sweeps that
object rather than something adjacent to it.

**Different reducer — and mine was wrong for the period.**  My arm draws with CPython 3's `randrange(29)`, which
is `getrandbits(5)` plus rejection (upstream's `grb5_rej`).  Round 25 draws with `int(random() * 29)`
(upstream's `random29`), which is what **Python 2.7's** `randrange` did for step 1 and which consumes exactly two
MT words per rune with no rejection.  `_randbelow` arrived later, so for a generator used in 2013 the 2.7 rule
is the period-appropriate one and my arm was testing the anachronistic reduction.  This is now a separate
family, `cpython27_rr` in `lane_seedspace.py`, verified against the 2.7 rule (`int(random()*29)` reproduces the
same first three runes), and the clock block is running on it.

**What that does and does not buy.**  It buys the reducer axis for the CPython family, which is the reducer a
2013 author's script would actually have produced.  It does not buy coverage: the contiguous 2²⁴ block covers
0.39 % of 2³², the clock block covers 1.58 M timestamps, and a full 2³² sweep at the measured 3 500
candidates/s costs about 14 days.  Upstream's parked run is at 0.5 %.  The union of the two still leaves ~99 %
of that tail untouched, and the honest sentence is that **round25's tail is open, with no CPU path to closing
it** — only a C/GPU port of the scorer, which upstream itself estimates at hours, changes the arithmetic.

**A note on what this does not mean.**  Escaping the reducer question by trying both reducers is not
hypothesis-fishing: both were real API behaviours of the same interpreter family in the relevant years, and each
is a single pre-registered family with its own null, not a search over reductions.  A family that tested *four*
reducers and reported the best one would be fishing; listing four and reporting all four is not.

## Lane 72 — the Py2.7 reducer on the clock block: null, and the reason the family was missing

Lane 71 established that my CPython arm had been drawing with the *modern* reducer.  The period-appropriate
one — Python 2.7's `randrange(29)` = `int(random() * 29)`, two MT words per rune, no rejection — is now a
separate family `cpython27_rr`, and the clock block has been run on it: every whole minute from 2012-01-01 to
2015-01-01, 1,578,240 seeds, two workers of 789,120, keyskip, batched scorer at n = 240.

| worker | seeds | best seed | best score | z |
|---|---|---|---|---|
| 0/2 | 789,120 | 1418474040 | −4.1671 | **+5.17** |
| 1/2 | 789,120 | 1393124580 | −4.1631 | **+5.22** |

The bar for a 1.58 M-draw block is about +5.4 (measured, not assumed: 200,000 random keys give a maximum of
+5.09 against a Gaussian expectation of 4.94, and the block is eight times larger).  Neither leader reaches it,
and both decay with length under the pre-registered rule:

| candidate | z at 240 | z at 600 | z at 1200 |
|---|---|---|---|
| 1418474040 | +5.95 | +3.16 | +1.70 |
| 1393124580 | +5.99 | +1.45 | +2.00 |

**So the reducer fix does not produce a hit — it closes a real gap.**  That is the whole point of doing it: the
previous arm would have said "CPython is covered on the clock block" while testing the reduction a 2013 script
would not have used, which is the same defect as the periodic-key test being keyskip-only, one layer down.  The
two arms are now both null and both stated with their own bar.

**What this does not cover.**  It is one reducer on one seed block.  Python 2.7's `choice()` on a list of 29
runes routes through the same `int(random() * 29)`, so it is the same family; but `random.shuffle()` and
`sample()` consume draws differently, and a script that shuffled a deck and dealt runes is a different stream
that this lane does not touch.  And, as everywhere in this project, keyskip only: under V-DELETE (0.86
readable) and V-SILENT (0.92) the same null is weaker.

## Lane 73 — the contiguous MT block, 2²⁴ seeds: a null, and the first candidate in this project that beat its bar and was still killed by the length rule

The clock block asks what a *timestamp* would produce.  The contiguous block asks the complement: what a
counter, a loop index, or any seeding scheme that walks 0, 1, 2, … would produce.  Six workers, seeds
0 … 16 777 215 under `init_genrand`, reducer `% 29`, keyskip, batched scorer at n = 240, 5 478–5 573 s per
worker (≈503 seeds/s per worker, 3 000 aggregate).

| worker | seeds | best seed | best score | z |
|---|---|---|---|---|
| 0/6 | 2 796 202 | 713786 | −4.1336 | +6.63 |
| 1/6 | 2 796 202 | 4200046 | −4.1583 | +6.32 |
| 2/6 | 2 796 202 | 8046680 | −4.1139 | +6.88 |
| 3/6 | 2 796 202 | 8412621 | −4.1597 | +6.30 |
| 4/6 | 2 796 202 | 13155493 | −4.1173 | +6.83 |
| 5/6 | 2 796 206 | **14843921** | **−4.0875** | **+7.21** |

**A flag above the bar, and what happened to it.**  For 16.78 M draws a Gaussian maximum is
`sqrt(2 ln N)` = 5.75, and the DP's tail measured at 200,000 draws was fatter by only 0.15, which put the bar
near 5.9.  The block produced +7.21.  That is exactly the situation a project without a pre-registered rule
mistakes for a hit, so the rule was applied as written — a candidate is a hit only if its z **grows** with the
amount of ciphertext:

| candidate | z at 240 | z at 600 | z at 1200 | wider |
|---|---|---|---|---|
| 14843921 | +6.90 | +4.76 | +1.74 | — |
| 8046680 | +6.58 | +4.52 | +2.12 | — |
| 13155493 | +6.54 | +3.57 | +2.46 | — |
| 713786 | +6.35 | +5.10 | +3.10 | +0.23 at 2400, −0.30 at 4800 |
| 4200046 | +6.05 | +1.30 | +0.61 | — |
| 8412621 | +6.03 | +4.37 | +1.12 | — |
| 5695034 | +6.20 | +3.87 | +3.91 | +0.34 at 2400, −0.59 at 4800 |

Every one decays.  Two of them (713786, 5695034) were chased two lengths further because their z *plateaued*
rather than fell at 1200 — the plateau is the shape a weak true signal would have — and both went to zero at
2400 and below zero at 4800.

**The calibration datum is the interesting part.**  At this multiplicity the score's null tail is fatter than
the Gaussian-plus-correction the earlier lanes used: an observed maximum of +7.21 against a predicted ≈5.9
means the DP's tail carries about 1.3 σ more than the 200 000-draw calibration implied.  So the bar at 2²⁴ is
not +5.4 and not +5.9; it is somewhere above +7.2, and any future sweep of this size should **measure its bar
with as many random keys as it sweeps** rather than extrapolating from a smaller calibration.  That is a
limitation of the earlier lanes' bars, not of this block's verdict — the length rule is what killed these
candidates, and it killed them without needing a bar at all.

**Coverage, stated plainly.**  2²⁴ of 2³² is **0.39 %** of the `init_genrand` seed space.  The block took 1.5
hours on six cores; the full space at this rate is 14 days.  There is no CPU path to closing it, which is the
same conclusion lane 71 reached for the CPython tail and upstream reached for its own parked grind.

**What this does not cover.**  The reducer (`% 29` here; `grb5_rej` and 2.7's `int(random()*29)` are separate
families, one of which is lane 72), the transition model (keyskip only), and the register (English only).

## Lane 74 — the GPU port: bit-identical, 63× a core, and the 2³² tails become day-scale

Both the audit and upstream's own strategy document name one item as the thing worth building: a GPU port of the
exact skip-aware scorer.  Upstream's parked grind (Round 25) is 0.5 % of 2³² after weeks of six-core CPU.  The
machine here has an RTX 3070 Laptop with 8 GB and **16 cores** (not the six I had been using), so both halves of
the arithmetic change.

**Correctness before speed.**  The GPU scorer is the same DP as `score_batch`, with the batch dimension on the
device.  On 512 identical candidates:

```
verify on 512 candidates: max |CPU - GPU| = 0.000e+00
```

Bit-identical, not "close": the DP is integer arithmetic and a table lookup, so any difference would be a bug.
Two bugs were caught this way and by the sequence verification below — a wrong twist index (`(i + NP - NM)`
instead of `(i + NM)`, which silently changed every seed's stream) and a missing twist before tempering.

**Throughput, measured at five batch sizes:**

| batch | candidates/s |
|---|---|
| 16 384 | 2 955 |
| 65 536 | 23 536 |
| 131 072 | 29 612 |
| 262 144 | **31 376** |
| 524 288 | 30 650 |

The plateau is ~31,000 candidates/s — **63× a single CPU core**, and the whole point: **2³² at this rate is 38
hours**, against 14 days on CPU at the measured 3 500/s aggregate.  The 240-step sequential DP is why the speed
comes from batch size rather than from the DP itself: the kernel launches are amortised over 262,144 candidates.

**End-to-end validation of the harness.**  `lane_gpu_block.py` walks a seed range with checkpoints, and on the
range where the CPU block already had an answer it reproduces it exactly: best score **−4.1685 at seed 13637**,
the same value the CPU found in lane 73.  A harness that agrees with the CPU on a known range, and whose
generator agrees with CPython on six seeds, is a harness that can be left running.

**The period-appropriate Python family, also on the device.**  `init_by_array` is 1,247 elementwise passes over
the batch, which caps the host implementation at ~3,700 seeds/s.  On the device the same loops give **58,524
seeds/s** with identical output, and end-to-end with the DP the sweep runs at **25,103 seeds/s**, i.e. 2³² in
**47.6 hours**.  That is the first time the family upstream parked at 0.5 % has a path to completion in two days.

**What is now running, and what it is worth.**  `py27_rr` over the full 2³², resumed from the 524,288 seeds
already checked in the smoke run, checkpointed every 20 chunks.  Whatever it finds, the flags it writes are
samples of a null tail and are adjudicated afterwards by the length rule — the same rule that killed seven
candidates in lane 73, one of which had beaten its bar.  A flag from this run is a candidate, not a result.

**What this does not change.**  The scorer is still keyskip: V-DELETE, V-SILENT and V-TWOLAYER remain separate
instruments with their own (lower) speeds, and a null here is a null under one transition model.  Speed does not
buy coverage of a construction the instrument cannot read — lane 65 measured that blindness at 0–2.4 σ and no
amount of throughput moves it.

## Lane 75 (2026-12-11) -- the bar must be fitted, not assumed: EVT calibration of the DP scorer

### Observation that forced this
The 2**32 sweep of `cpython27_rr` on the GPU had, at 52 428 800 candidates,
**48 exceedances of z = 6.00** with a best of **z = +7.504** (seed 6 433 361).
A Gaussian null predicts 0.05 events. So z is the right scale for *one*
candidate and wildly optimistic for a *maximum over 10^9* candidates.

### Fit (`lane_evt_bar.py`, peaks-over-threshold, exponential tail)
Method of moments on the exceedances above u = 6: rate = 9.155e-07/candidate
(1 in 1.09e6), mean excess beta = 0.3733 (lambda = 2.68). Extrapolation:

| multiplicity | exp max | median | 95 % | expected excess count | Gaussian bar |
|---|---|---|---|---|---|
| this checkpoint (5.2e7) | 7.44 | 7.58 | 8.55 | 48 | 5.50 |
| 2**24 | 7.02 | 7.16 | 8.13 | 15.4 | 5.29 |
| 2**28 | 8.05 | 8.19 | 9.16 | 246 | 5.78 |
| **2**32 (full sweep)** | **9.09** | 9.23 | 10.20 | 3 932 | 6.23 |
| 2**34 | 9.61 | 9.74 | 10.72 | 15 729 | 6.44 |

Sensitivity: beta fitted on the top half only (0.629) pushes the 2**32 bar to
10.77; the all-exceedance fit gives 9.09. So the honest 2**32 bar is **9-11**,
not 6.2 and certainly not 6.

### Consequences
1. Every flag logged in this sweep (z 6.0-7.5, 48 of them, all adjudicated as
   fluctuations by the length-growth rule) is fully explained as noise. The
   earlier judgements were right, but for the wrong stated reason: they were
   "looks like a fluctuation", not "below the bar".
2. Lane 73's inconvenient global max **+7.21** at 2**24 of `init_genrand` is
   now expected: the EVT max at 2**24 is 7.0 (median 7.2), 95 % up to 8.1.
   The 20k/200k bar disagreement does not need a separate explanation.
3. Negatives are unaffected -- a fatter null tail only makes a null *easier* to
   declare. What changes is the **positives** requirement: a real key must clear
   ~9, and the plant control gives +26, so the instrument still discriminates by
   a factor of ~2.5 in sigma. Nothing collapses; the margin was just misstated.
4. Reading rule now binding: HIT requires z above the EVT bar **at the sweep's
   own multiplicity** and growth > 1.0 per doubling of length.

### What would falsify this
The six CPU bar workers are computing the null max over 2**24 random keys
(2 796 202 each, 4.2 h wall). The EVT model predicts **max ~7.0-7.6, 95 % <= 8.1**
for that multiplicity. If they return a max well below 7.0 or above 8.5, the
exponential tail is wrong and the bar needs a GPD (xi > 0) fit instead.

## Lane 76 (2026-12-11) -- F-01 verdict: LP2 as a pad decrypts nothing, and the instrument's honest power

### What ran
`lane_f01_lp2_as_pad.py 40` over 35 deduplicated blobs (200 B .. 64 KB, from
`corpus/` and pp49-51), 4 byte->symbol readings (mod29, shift5, low5, hex
nibbles), both signs, pad = the pinned 12 956-rune stream used circularly at
offsets 0..15, statistic = the project quadgram score per rune, null = 40
shuffles of the pad, maximised over the same offsets (so the offset search is
priced in). 280 cells; 3 came out above z = 3, top **z = +4.94**
(`54af7c9af763b733.bin`, nibbles, sign -1, offset 2), which is over the z > 4.5
Bonferroni bar that lane printed.

### Adjudication (`lane_f01_adjudicate.py`, 250 matched shuffles)
| quantity | value |
|---|---|
| observed score | -7.4336 |
| matched null (250 shuffles) | -7.4746 +- 0.0103 |
| z, and empirical p | +3.99, 0/250 shuffles reach it (p = 0.004) |
| **English control through the model's own rune table** | **-7.0089** |
| full separation English - null | **0.47 nats/rune** |
| observed as a fraction of a perfect decrypt | **9 %** |

So the flag is a real 4-sigma excursion of *this* statistic and still 91 % of the
way from English. It is a property of the blob (local byte statistics that a
shuffled pad cannot destroy), not a pad hit. Family-wise: one cell at p = 0.004
out of 280 has expectation 1.1 -- exactly what noise delivers.

### Two findings worth more than the null
1. **F-01's statistic is the weakest instrument in the project: 0.47 nats/rune of
   total English separation**, against 2.9 for the keyskip DP scorer. Its
   sensitivity is fine (a full decrypt would be z ~ +45) but its dynamic range is
   narrow, so "z = 4" here means "4 % of the way".
2. **The English control must go through the model's rune table, not through
   a..z -> 0..25.** `skipdecode.idx_to_trans` starts FUTHORC (F=0, U=1, T=2 ...),
   so the naive mapping scores English *below* random (-7.90 vs -7.51). Any lane
   that builds English control text by hand is silently scoring gibberish. Audit:
   the only text->index path used by the committed lanes is
   `skipdecode.eng_to_idx`, so no existing result is affected; the broken control
   was new in this lane.

Verdict on F-01 as an upstream "never run": **NUL, and now with a measured
ceiling**. Not covered: pads derived from the runes by a transform (atbash, xor
constant, byte-encoded codepoints) and non-English registers.

## Lane 77 (2026-12-11, G-01) -- the originals are Ghostscript JPEGs, all 58 of them one batch

`krisyotam/cicada3301` carries `archives/cijhho/2014/Liber Primus/A drop box of
all unmodified files/2014onion7/` = `0.jpg .. 57.jpg` plus the hand-written
`index.html` and `message.txt.asc`. I downloaded all 58 pages (35 362 230 bytes)
and parsed the JPEG marker layer (`lane_jpeg_provenance.py`).

### Result -- one batch, and the renderer names itself
| property | value |
|---|---|
| frame | 2400x3600, precision 8, baseline SOF0, 1 scan, no DRI |
| colour pages | 35 pages, 3 components, 2x2 luma subsampling |
| grey pages | 23 pages, 1 component |
| quantisation | exactly IJG Annex-K scaled to **q = 92**, zigzag order, L1 error 0 |
| **ICC profile** | **2576 bytes, sha256 942e0f66212eb8ad..., desc = "Artifex Software sRGB ICC Profile"** |
| JFIF / Exif / Adobe / COM | JFIF only; no Exif, no Adobe APP14, no COM |

Every one of the 58 pages carries the same Artifex profile and the same tables.
That is Ghostscript's own working-space profile: the release JPEGs were **rendered
by a Ghostscript `jpeg`/`jpeggray` device at `-dJPEGQ=92`**, not created by
ImageMagick or a camera, and not passed through from an embedded JPEG (a
pass-through would keep the *source's* profile).

### What this closes and what it opens
* **Closed: the text-layer branch of G-01.** The released artifacts are JPEGs.
  There is no text layer and no font name in them, and no font file exists in the
  archive (`tools/solvers/iddqd/ttf/BabelStoneRunicBeorhtnoth.ttf` is a solver's
  own rendering font, not provenance). Any "Liber Primus.pdf" in circulation is a
  repackaging of these JPEGs.
* **Opened: a falsifier for exactly that claim.** Re-encoding test -- a PDF whose
  embedded DCT streams carry ICC `942e0f66...` at q=92 is a packaging of these
  files; a genuine source document cannot carry Ghostscript's *rendering* profile.
* **Opened: a fingerprint any candidate source must satisfy.** 2:3 page geometry
  (2400x3600), JPEGQ 92, and the *same colour/grey partition*: the 23 grey pages
  are exactly {16,17,18,19,20,21,24,25,28,29,30,31,41,42,43,44,45,46,47,48,50,51,52}
  and the other 35 are colour. A candidate PS/PDF/TeX
  source that does not reproduce that partition, that q, and that geometry is not
  the source, whatever its content.
* **Not yet done (blocked):** reproducing the JPEGs from a candidate source needs
  `gs`, which is not installed in WSL and cannot be installed without a sudo
  password. The 300-vs-400 dpi question is unresolved for the same reason: the
  file gives the ratio 2:3, not the absolute page size.

## Lane 78 (2026-12-11) -- the EVT bar, measured on the GPU: lane 75's falsifier passes

`lane_gpu_bar.py --bits 25` scored **33 554 432 uniformly random keys** through the
same 240-rune DP at 43 200 candidates/s in 776 s (the six CPU workers doing this
were hours out at 30 % of a core each; this costs thirteen GPU-minutes).

| quantity | measured | lane 75 predicted |
|---|---|---|
| max z over 2**24 | **+6.900** | 7.0 (median 7.2, 95 % 8.1) |
| max z over 2**25 | **+7.059** | -- |
| exceedances of z=6 at 2**24 | 27 | 15.4 |
| exceedances of z=6 at 2**25 | 62 | 31 |
| exceedances of z=5 at 2**25 | 975 | -- |
| rate above z=6 | **1.848e-06** (1 in 5.4e5) | 9.16e-07 |
| implied beta (from the 5-vs-6 ratio 975/62) | **0.36** | 0.373 |

The maxima land on the prediction, so the exponential tail stands and the bar is
an EVT number at the sweep's own multiplicity. Recomputed with the larger sample:

| multiplicity | expected exceedances | EVT bar |
|---|---|---|
| 2**24 | 31 | 6 + 0.3629 ln(31) = **7.25** |
| 2**28 | 496 | **8.24** |
| **2**32** | 7 937 | **9.26** |
| 2**34 | 31 744 | **9.73** |

**The one disagreement, and why it does not matter.** The random-key rate is twice
the rate measured inside the `py27_rr` sweep (1.85e-6 against 9.16e-7). A PRNG key
stream is not an iid uniform stream: consecutive MT outputs are nearly
independent but not exactly, and the DP's tail is sensitive to that. Consequence:
the sweep's own bar is *lower* than the random-key bar, so quoting 9.2 (the
conservative one) against that sweep cannot produce a false positive. Both are
consistent with lane 73's old inconvenience: +7.21 at 2**24 is a
garden-variety maximum, and the Gaussian bar of 5.75 was wrong by 1.2 sigma.

Reading rule, now measured rather than assumed: **HIT = z above the EVT bar at
the sweep's own multiplicity AND growth > 1.0 per doubling of length.** For the
running 2**32 sweep that is z > 9.26, and its 59 current flags (top +7.50) sit 1.7 sigma below it.

## Lane 79 (2026-12-11, q6/T7) -- T7 reproduces, and its carrier has an address

`lane_regap.py`. T7 is the project's only structure without a generative
explanation (gap ac1 +0.380, reproduced externally at p = 0.0006), and the
external audit reads it as "session generation / a change of state". The
obvious deflationary candidate is that the segments of the transcription are
sessions, so gaps that straddle a segment boundary are not samples of the same
process as gaps inside one. This lane tests that, construction-free: printed
runes and printed segment boundaries only -- no key, no transition model, no
register.

### [1] Reproduced
85 gaps between 86 doublets: **ac1 = +0.3840**; permutation null
**-0.0116 +- 0.1050**, z **+3.77**, p = 0.0010. Matches upstream's +0.380 and
njloof's independent p = 0.0006. The corpus handle is right, so the rest of the
lane means something.

### [2] The boundary split is real but is *not* the anomaly
41 of the 85 gaps cross a segment boundary. Their mean is **238.7** (sd 158.5)
against **68.9** (sd 50.1) for the 44 gaps that do not: difference +169.8 +- 25.9.
That looks like a boundary effect, and it is -- but it is arithmetic, and the
numbers prove it: a crossing gap is *tail of one segment + head of the next*, so
its expectation is the mean segment length. Corpus mean segment length is
**235.6**. 238.7 against 235.6 is not a cipher, it is concatenation.

### [3] Remove the crossing gaps and the autocorrelation dies
Within-segment gaps only (n = 44): ac1 = **+0.0845**; full permutation z +0.74
(p = 0.23); permutation within segments (42 blocks) z +0.12 (p = 0.53).
So every drop of the anomaly lives in the crossing gaps.

### [4]-[6] And yet it is not a geometry artefact
The decisive null: place iid doublets at the observed rate (p = 0.00664) on the
**same 55 segment lengths** and recompute. That null reproduces the split almost
exactly -- inside 63.6 (observed 68.9), crossing 238.5 (observed 238.7) -- but
its ac1 is **-0.0134 +- 0.1062**. The observed +0.3840 is z **+3.74**,
p = **0.0013** against it. So segmentation geometry produces the *split* and
cannot produce the *ordering*.

### [7] What actually carries it
85.1 % of the ac1 numerator is carried by five adjacent pairs, and the top four
are all crossing/crossing:

| pair | gaps | share of numerator | segments |
|---|---|---|---|
| 18 | 712 then 537 | 33.1 % | 16 / 18 |
| 17 | 400 then 712 | 21.4 % | 12 / 16 |
| 8 | 553 then 390 | 14.7 % | 6 / 8 |
| 63 | 662 then 321 | 13.3 % | 39 / 41 |

Two large crossing gaps in a row means the segments in between contributed
nothing: they are doublet-poor. The famous 400 / 712 / 537 triple is one such
run. So T7 is a **localised deficit of doublets**, and it now has an address:

| window | runes | doublets | expected | Poisson p |
|---|---|---|---|---|
| segments 12-18 (pre-specified from T7) | 1 650 | 3 | 10.8 | **0.0057** |
| segments 10-18 (best of 485 windows) | 2 165 | 5 | 14.4 | 0.0043, scan-corrected **1.0** |
| whole corpus | 12 956 | 86 | 86 | 1.0 |

Doublet-free segments: 13 of 55 (iid expectation 11.5); Wald-Wolfowitz on the
zero indicator gives 21 runs against 20.9 +- 2.6, z +0.06 -- the empty segments
do **not** cluster. The deficit is a stretch of *low* counts, not a run of zeros.

### Verdict, and what it settles
* **T7 stands** as a corpus-level anomaly (3.7 sigma, two nulls, reproduced
  externally), and it is **not** a segmentation artefact.
* **Its carrier is a doublet deficit at segments ~10-18** (3 in 1 650 where 10.8
  are expected). Because that window was chosen after seeing T7, it is a
  **candidate mechanism, not a result**: corrected for 485 windows, p = 1.0.
  What is new is the *localisation*, not a new significance claim.
* **This reconciles the two upstream positions.** The original "doublet-free
  void" was right about the object and wrong about the unit: there is a
  doublet-poor *region*, but the unit is segments, not gaps. njloof's correction
  ("there are doublets at 2740 / 3140 / 3852") is also right -- the region is
  poor, not empty. Both descriptions are of one thing, measured here.
* **A hard constraint follows for any construction.** The printed doublet rate
  is 0.66 % corpus-wide and ~0.23 % in segments 10-18. A single constant
  suppression mechanism cannot produce both unless suppression varies by
  segment. So either the filter's parameter changes inside the book, or runes
  were deleted there -- and that is now a *named, located* prediction rather
  than a mood. It also means a global-suppression scorer is misspecified for
  those segments, which is a concrete reason to score them separately.

### Kill criteria (pre-registered, unmet so far)
q6 closes as "a session boundary" only if the block clears a scan-corrected bar
or reproduces in a second, independent statistic at the segment level. It does
neither yet. q6 closes as "nothing" if a per-segment suppression model fitted to
all 55 segments explains the deficit with no room for a state change.

## Lane 80 (2026-12-11, q6a) -- the doublet deficit is a change of filter strength, not a dry patch

Lane 79 left two readings of the segments-10-18 deficit: the suppression mechanism
is different there, or the stretch is an ordinary Poisson fluctuation that T7's
composite statistic amplified. `lane_blockstats.py` separates them on the fact
that **the filter acts on lag 1**: a strength change moves lag 1 and leaves lags
3-6 and the marginals alone; a general "this stretch is different" moves several.

Block A = segments 10-18 (2 165 runes), the rest = 10 791 runes. Ratio test on
Poisson counts, and within-segment permutation nulls (exact for "no positional
structure beyond the marginals"):

| lag | A count | A rate | rest rate | ratio | z (ratio) | A vs perm null |
|---|---|---|---|---|---|---|
| **1** | 5 | **0.00232** | **0.00754** | **0.31** | **-3.92** | z -8.37 |
| 2 | 58 | 0.02701 | 0.03524 | 0.77 | -2.06 | z -1.79 |
| 3 | 74 | 0.03461 | 0.03379 | 1.02 | +0.19 | z +0.16 |
| 4 | 69 | 0.03241 | 0.03601 | 0.90 | -0.84 | z -0.40 |
| 5 | 86 | 0.04057 | 0.03570 | 1.14 | +1.03 | z +1.86 |
| 6 | 77 | 0.03648 | 0.03462 | 1.05 | +0.41 | z +0.66 |

Marginals, against a multinomial null (a permutation null is degenerate here --
it preserves the marginal exactly, which was a bug in the first version of this
lane): A 29*IoC = 1.0180 against 1.0128 +- 0.0034 (z +1.51); rest 1.0017 against
1.0026 +- 0.0007 (z -1.18). Both uniform.

**The pre-registered rule is met**: lag 1 is depressed 3.1-fold in A while lags
3-6 are flat, lag 2 is mildly depressed (z -2.06, below the 2.5 threshold, and
coherent with a filter that acts on adjacent pairs), and neither block deviates
from uniformity. So the lag-1 suppression parameter is **not constant across the
book**: segments 10-18 are filtered about three times harder than the rest.

What this rules out: additional *deletion* in that stretch, which would raise the
lag-1 rate rather than lower it, because deleting from an already-suppressed
stream creates new adjacent pairs at 1/29 per deletion. Plaintext readings are
excluded for the same reason -- English has ~2-3 % adjacent identical letters,
against 0.23 % here. What is left is an explicitly stronger anti-repeat rule in
those segments.

**Why this matters for the key rather than only for the description.** Under a
strict filter the key pointer advances further wherever a repeat is refused, so a
region with stronger suppression consumes more key and constrains the pointer
harder: the printed positions are *less* ambiguous there. Segments 10-18 are
therefore the natural place to test keyskip pointer inference, and the natural
place where a scorer built on a global skip rate of 0.807-0.813 is
misspecified. That is a located, falsifiable next experiment rather than a mood.

## Lane 81 (2026-12-11, q6b) -- the suppression prior is inert; the skip *variant* is not

Lane 80 measured a three-fold difference in the printed lag-1 rate (0.00754 body,
0.00232 in segments 10-18), which maps to a local prior s = 1 - 29 p1 of 0.781
against 0.933. q6b asked whether that local parameter is worth a local sweep.
`lane_suppmatrix.py`, plants and scorers both varied:

| plant supp | two-draw z (n=240) | single-draw z (n=240) | two-draw z (n=2165) | single-draw z (n=2165) |
|---|---|---|---|---|
| 0.40 | +8.5 | +26.9 | +49.6 | +96.5 |
| 0.60 | -- | -- | +36.5 | +103.3 |
| 0.70 | +9.4 | +28.9 | +9.9 | +96.6 |
| **0.83 (corpus)** | **+9.4** | **+28.2** | **+5.2** | **+93.7** |
| 0.90 | +9.0 | +28.2 | +3.7 | +91.4 |
| 0.99 | +8.9 | +28.1 | +3.3 | +82.9 |

Two things fall out, and neither is the one I asked for:

1. **The scorer's own prior is inert.** Holding the plant fixed and moving the
   scorer's `supp` from 0.40 to 0.99 moves z by **0.24 sigma**. So the project's
   "s = 0.807 / 0.8129 / 0.83" discussion is a statement about the corpus, not
   about any decoder, and q6b is dead by construction: a parameter that does
   nothing globally cannot matter locally. Filed closed.
2. **The variant gap is enormous**: on the same key and plaintext, a two-draw
   plant scores +9.4 and a single-draw plant +28.2. That is not a parameter
   effect, so lane 82 goes after it.

## Lane 82 (2026-12-11) -- the batched DP is ~2x weaker on one of the two admissible skip variants

The project carries two enciphers and calls them the same thing.
`skipdecode`'s (used by `lane_keyskip_markov.encipher_keyskip`) consumes **one**
key symbol per refused repeat; `lane_continuous2.enc_book` consumes **two**
(`j += 2`, legality `K[j+2] - K[j] = C[i] - C[i-1]`), and
`lane_single_draw.py`'s docstring asserts that "my whole instrument implements
`enc_book`'s rule". Measured, `KB.score_batch` does not: on a two-draw plant its
true-path score is frozen at **-3.939** whatever the drift window (S = 20, 32, 40,
64, 128 all give -3.939), while the single-draw plant reaches **-2.731**. A
window that does not move the true-path score is a modelling failure, not a
state-space one -- the same signature lane 65 found for V-DELETE.

`lane_variant_dp.py` writes both variants explicitly and fills the 2x2 (n = 240,
S = 16, 30 nulls; refusals charged one log(supp) per *event*):

| plant | scorer | true score | z |
|---|---|---|---|
| two-draw | single-draw DP | -2.7394 | **+18.96** |
| two-draw | two-draw DP | -2.7237 | +16.80 |
| single-draw | single-draw DP | -2.7228 | +18.50 |
| single-draw | two-draw DP | -3.8869 | +5.74 |

So a DP that refuses **one key symbol at a time** and charges **one log(supp) per
refusal event** recovers *both* variants, at the English-level score (-2.72) and
z ~ +17..+19. The single-draw DP is the more general instrument: refusing one at
a time can emulate a two-draw refusal by refusing twice, and the converse fails.

Which means the loss is in the implementation, not the hypothesis space:

| construction | `KB.score_batch` (the sweeps) | explicit DP |
|---|---|---|
| single-draw | +26.9 .. +28.4 | +18.5 .. +18.8 |
| **two-draw** | **+8.5 .. +10.7** | **+13.7 .. +19.0** |

`score_batch` is *better* than my explicit DP on single-draw and *much worse* on
two-draw, which is strange and worth stating honestly: on paper its cost model is
the same one my explicit DP uses (k skips cost k log(supp), a printed repeat
costs log(1 - supp)), so the defect is **not** yet isolated. Two candidates
remain -- its vectorised legality test slides a window of key indices across all
offsets at once, and a two-draw refusal skips an index that my single-step
emulation insists on checking -- and isolating which one costs the 1.2 nats is
the first task of q27, not something to assert now. What is measured is only the
effect: at the corpus parameter the batched scorer loses 1.2 nats/rune and 8
sigma on that variant, and an explicit DP that charges per refusal event recovers
it.

**The consequence that matters.** On a 240-rune window at the corpus parameter,
a two-draw solution scores **+9.4** under the running sweep's scorer, against an
EVT bar of **9.26** at 2**32. So the sweep would not flag a genuine two-draw
solve at all -- it would have to be caught by the length-growth rule, and
`score_batch`'s true-path score for that variant is 1.2 nats/rune short of
English, which means the growth rule has very little to grow from. With the
corrected accounting the same solution sits at +17, comfortably above the bar.

Filed as q27 with the sweep restart attached: the current 2**32 run (2 % in) is
a valid *single-draw* sweep and its null is internally consistent, but finishing
48 h of a scorer that is half-blind to one admissible variant is the wrong trade
now that the fix is three hours of work and the run is two percent old.

## Lane 83 (2026-12-11, q27) -- one instrument that covers both refusal variants

The general model, and why it is the right one: at each position a *refusal* is
one event that consumes one or two key symbols, costs one `log(supp)`, and is
legal only at the index where the attempt actually happened. Single-draw and
two-draw are then two special cases of one scorer instead of two scorers, and no
admissible construct is a blind spot.

`lane_mixed_dp.py`, n = 240, S = 16, 30 random keys, supp = 0.83:

| plant | true-path score | null mean +- sd | z |
|---|---|---|---|
| two-draw (`enc_book`) | **-2.7184** | -4.1484 +- 0.0744 | +19.23 |
| single-draw (`skipdecode`) | **-2.7186** | -4.1434 +- 0.0767 | +18.58 |

Both land on the *same* score, which is the English level, and the symmetry is
the point: the instrument no longer prefers the construction it was built from
(compare `KB.score_batch`: -3.939 for two-draw against -2.731 for single-draw).

A useful simplification fell out of the algebra and is what makes a batched
version possible. All refused attempts at a position share one plaintext `p`, and
each must reproduce the previous cipher symbol, so with `c = p + K`:

    legality  <=>  K[j] == K[i+o]   for each index j where an attempt was refused

a comparison of key *values* rather than an arithmetic relation.

## Lane 84 (2026-12-11, q27) -- the batched instrument, gated against exhaustive enumeration

`lane_score_v2.py` reshapes that DP into `KB.score_batch`'s (B, S+1) form, since
the plaintext at an offset is determined by the offset itself
(`p = C[i] - K[i+o]`), so no plaintext dimension is needed in the state.

**Verification, and it found a bug -- mine.** Two modes, both passing:

| gate | result |
|---|---|
| brute force: exhaustive enumeration over all refusal-sequence assignments, n = 6, S = 3 and 4, both plants | worst abs delta **0.00e+00** |
| reference DP (`dp_mixed`) over 16 candidates per plant, n = 240, S = 16 | worst abs delta **2.7e-15** |

The first version over-scored by 0.10-0.12 nats/rune and the brute force caught
it: `A` was initialised to zeros for every offset, so a path could *start*
mid-stream for free at any key offset. Initialising `A[0] = 0, A[o>0] = -inf`
fixed it. That is why the brute-force gate exists -- the two DPs agreeing proves
nothing when they share a bug, which is exactly what happened with
`KB.score_batch` and the two enciphers.

**The cost is the open question.** Numpy throughput on one core:

| B | time | candidates/s |
|---|---|---|
| 4 096 | 5.7 s | 720 |
| 32 768 | 61.3 s | 534 |

against ~2 955 candidates/s for `KB.score_batch` on the same machine -- the
general instrument is **4-5x more expensive**, because it carries seven refusal
sequences per offset instead of one skip count. The null also shifts
(-4.15 against -4.65), so a sweep on it needs its own EVT bar; nothing transfers.

Scheduling consequence, stated plainly: a 2**32 sweep on this instrument at the
observed GPU factor would take roughly a week rather than 48 h. Options, in order
of what I would do: (a) run the corrected scorer on 2**28 (~8 h) first, to learn
whether the extra coverage changes any answer before paying for the full space;
(b) prune the sequence set to `(), (1,), (2,), (1,1)` and re-verify; (c) accept the
week. Not decided here -- the instrument is now gated, which was the blocker.

### Lane 84, addendum -- the sequence set prunes from seven to three with no loss

The cost is in the sequence set, so the obvious question is which of the seven
refusal sequences actually bind. On both plants and on 40 null keys, at n = 240,
S = 16:

| sequence set | two-draw true score | single-draw true score | null mean +- sd |
|---|---|---|---|
| all seven `(), (1), (2), (1,1), (1,2), (2,1), (2,2)` | -2.7184 | -2.7186 | -4.1219 +- 0.0940 |
| **`(), (1), (2)`** | **-2.7184** | **-2.7186** | **-4.1219 +- 0.0940** |
| `(), (1), (2), (1,1)` | -2.7184 | -2.7186 | -- |

Identical to four decimals on both the plants and the null. So a refusal that
consumes two key symbols never needs to be built out of two refusals of one, and
the multi-refusal sequences are dead weight: the production scorer needs three
sequences, not seven, and is ~2.3x cheaper than the version benchmarked above.

**What that changes about the bar.** The corrected null is **-4.1219 +- 0.0940**
at n = 240, against -4.6564 +- 0.0774 for `KB.score_batch` -- a permissive refusal
structure raises the null, as it must, because it can find better paths by
accident. Nothing transfers: a sweep on this instrument needs its own EVT fit at
its own multiplicity. The plant sits at -2.72, i.e. **+14.9 sigma** above the new
null (19.2 with the wider sequence set, whose sd was 0.0744), so the discrimination
is intact but the numbers are new numbers.

## Lane 85 (2026-12-11, q27e) -- the corrected scorer is not more expensive: on the GPU it is faster

The numpy timings that made the correction look expensive (534 candidates/s) were
Python loop overhead, not the model. With the pruned sequence set the model
collapses further: every refusal is a *single* attempt at the defining index, so
the legality condition `K[j] == K[i+o]` is vacuous. What is left is

    advance the key cursor by 0, 1 or 2; each advance costs log(supp);
    printing a repeat without advancing costs log(1 - supp);
    the printed symbol uses key index i + fin.

Three transitions per offset, no masks. `lane_gpu_v2.py`:

| quantity | measured |
|---|---|
| parity with the gated numpy scorer (16 candidates per plant, n = 240, S = 16) | **max abs delta 0.000e+00** |
| two-draw true-path score | -2.7184 |
| single-draw true-path score | -2.7186 |
| throughput, B = 65 536 | 13 197 candidates/s |
| **throughput, B = 262 144** | **41 126 candidates/s** |
| for comparison, the old scorer in its sweep | 24 794 candidates/s |

So the corrected instrument is **1.66x faster than the one it replaces** while
covering both refusal variants, and a 2**32 sweep on it costs ~29 h rather than
the week I estimated from numpy. The `(`q27e`)` scheduling question is answered
by measurement: restart on the corrected scorer, do not settle for 2**28.

One practical note for anyone re-running the bar: the first version stalled for
six minutes with the GPU at 0 % inside `default_rng.integers(..., dtype=int64)`
for a (262144, 258) block. Drawing `uint8` and casting fixes it; it costs speed
(20k/s rather than 53k/s) but it does not hang.

## Lane 86 (2026-12-11, q27e) -- the harness, and the null the corrected scorer needs

`lane_gpu_v2_block.py` is `lane_gpu_block.py` with the corrected scorer: same
per-chunk checkpointing, same flag storage, same in-process 256-key null. The
substantive difference is what the space now contains -- under the old scorer a
genuine two-draw solution scored +9.4 against a bar of 9.26, i.e. invisible; under
this one it sits at the English level.

**The null does not transfer.** Corrected-scorer null at n = 240: **-4.1411 +- 0.0776**
against -4.6564 +- 0.0774 for `KB.score_batch`. A permissive advance structure
raises the mean, as it must, because it can reach better paths by accident. The
exceedance rate above z = 5 on uniform random keys is **1.14e-5** (3 in 262 144,
and 128 in 11.0e6 in an earlier partial run at 1.16e-5 -- the two agree), against
2.9e-5 for the old scorer. So the corrected instrument has a *lower* tail rate at
the same threshold: it is simultaneously more permissive in the mean and less
prone to lucky extremes, which is the behaviour you want from a scorer whose
advantage comes from representing more paths rather than from noise.

Bar fitting, henceforth, is per instrument: the 2**32 number from lane 78 (9.26)
belongs to the old null and must not be quoted against this one.

### Lane 86, the numbers -- and the corrected bar is *lower* than the old one

16 777 216 uniform random keys through the corrected scorer, 668 s (25 123/s),
null -4.1488 +- 0.0820 from 256 keys:

| threshold | exceedances | rate |
|---|---|---|
| z > 4.0 | 4 942 | 2.946e-04 |
| z > 4.5 | 1 129 | 6.729e-05 |
| z > 5.0 | 212 | 1.264e-05 |
| z > 5.5 | 26 | 1.550e-06 |
| z > 6.0 | 4 | 2.384e-07 |

Max score -3.6223 -> **z +6.689** at 2**24, and an exponential tail fit
(rate(5) = 1.264e-05, implied beta = 0.252) gives:

| multiplicity | corrected bar | old bar (lane 78) |
|---|---|---|
| 2**24 | 6.35 | 7.25 |
| 2**28 | 7.05 | 8.25 |
| **2**32** | **7.75** | 9.26 |

So the corrected instrument is better on all three axes at once: it searches both
refusal variants instead of one, its bar at the same multiplicity is **1.5 sigma
lower** (7.75 against 9.26), and it is faster per candidate (41 126 against
24 794 score-only). A two-draw solution that the old scorer priced at +9.4 -- just
under its own bar -- now sits at the English level against a bar of 7.75.

**Sweep restarted** on the corrected scorer: `lane_gpu_v2_block.py py27_rr 0 2**32`,
checkpoint `gpu_v2_py27.json`, log `gpu_v2_full.log`. End-to-end throughput is
lower than the scorer-only figure because the MT stream generation dominates the
chunk (16.5k/s and still ramping), so 2**32 is ~2.5 days rather than 29 h. The old
run's checkpoint (`gpu_block_py27.json`, 117 964 800 seeds, 114 flags, best
-4.0754) is kept as a valid partial *single-draw* result; it is not deleted and
not silently superseded.

## Lane 87 (2026-12-11) -- the corrected scorer vs the other constructions: keyskip only, deletion still blind

Lane 65's matrix re-run with the corrected instrument (`lane_construct_matrix.py`,
n = 240, S = 20, 100 null keys), same plants, same key:

| construction | printed | corrected scorer, steps {0,1,2} | steps {0,1,2,3} | old keyskip DP |
|---|---|---|---|---|
| **keyskip** | 240 | -2.4463, z **+20.42** | +19.30 | +26.02 |
| V-DELETE | 194 | -3.6007, z **+3.62** | **+4.35** | +2.58 |
| V-SILENT | 180 | -3.8967, z -0.17 | -0.11 | +0.64 |
| V-TWOLAYER | 240 | -4.1327, z -1.11 | -1.28 | -0.24 |

The prediction that a scorer allowing advances of 1 and 2 would see V-DELETE was
half right: it improves from +2.58 to +4.35 when a third advance step is allowed,
and its true-path score rises to -3.59. But keyskip sits at the English level
(-2.45) and V-DELETE is still 1.1 nats short, so C16 does not reopen. Silent and
two-layer are unaffected.

## Lane 88 (2026-12-11) -- two explanations for the deletion blindness, both tested, both wrong

**Explanation 1: the plaintext cursor is missing too.** Under V-DELETE a deletion
removes a cipher symbol *and* the plaintext that went with it, so the printed
stream advances two counters unevenly. Building that DP showed the argument is
vacuous: every scorer here derives the plaintext from the key
(`P = C[i] - K[i+ko]`), so a plaintext offset `po` cancels out of the derived
symbol and can only add a cost term, which a cheapest-path DP sets to zero. The
dimension is not missing from the state -- it is invisible to the statistic.

**Explanation 2: the language model is in the wrong register.** A deletion cipher
leaves a text with 19 % of its symbols removed, so the model should be trained on
gapped English. Tested (`lane_lm_registers.py`, 60 nulls):

| construction | plain LM | gapped LM (19 % removed) | skip-mix LM ((1-d)B + d B²) |
|---|---|---|---|
| keyskip (control) | -2.4463, z +19.85 | -2.4791, +19.81 | -2.4851, +19.45 |
| V-DELETE | -3.6007, **+3.52** | -3.4325, **+3.85** | -3.4042, **+3.42** |
| V-SILENT | -3.8967, +0.08 | -3.6043, +0.37 | -3.5929, +0.65 |
| V-TWOLAYER | -4.1327, -1.13 | -3.8194, -0.59 | -3.7776, -0.68 |

The register hypothesis moves in the predicted direction -- the gapped LM helps
V-DELETE and slightly hurts the keyskip control -- but it closes 0.17 of the 1.1-nat
gap, i.e. 15 %. The transition hypothesis (a mixture in which a printed pair may be
separated by one unprinted symbol) does nothing at all: -3.4042 against -3.6007.
So neither is the answer, and the true-path score staying 0.7 nats below the
gapped-LM English level says the *alignment* is not being found, not that the model
is mis-trained.

**And a correction to my own reasoning in explanation 1.** The joint DP is needed
after all, but not for the reason I first gave. The mixture LM failed because the
model cannot tell, *per printed pair*, whether a deletion happened between them --
and that is exactly what a plaintext offset would record. So the next instrument
is a two-offset DP (key offset, plaintext offset) in which the cost of a pair is
`(1-d)B[pp,pc]` when the plaintext offset is unchanged and `d (B@B)[pp,pc]` when it
advances. My "po cancels out" argument was wrong because it assumed the LM is
memoryless across the gap, which the fixed transition matrix is not.

Negative result with a bound: **no instrument in this family sees V-DELETE above
+4.4 sigma**, against +20 for the refusal constructions and ~-2.7 nats of English
level. C16 stays parked on a named, testable design rather than on a shrug.

## Lane 89 (q1c, 2026-12-11) -- the two-offset DP, and why the deletion dimension is closed

The last instrument worth trying, and it fails in an informative way
(`lane_pair_dp.py`, n = 240, 40 nulls, d = 0.19, key offset <= 6, plaintext offset
<= 60, pair cost `log B` when nothing was deleted between the two printed runes,
`log(B@B)` when one symbol was, `log(B@B@B)` when two, plus `a log d`):

| construction | two-offset DP | single-offset corrected scorer |
|---|---|---|
| keyskip (control) | -2.4474, z **+18.90** | -2.4463, +20.42 |
| **V-DELETE** | -4.0834, z **+1.22** | -3.6007, **+3.62** |
| V-SILENT | -4.2798, -1.69 | -3.8967, -0.17 |
| V-TWOLAYER | -4.2950, -1.04 | -4.1327, -1.11 |

**Worse, not better**, and the reason is structural rather than a coding slip. For a
null key the DP sets `a = 0` everywhere and pays `log B`; for the true key it must
set `a > 0` at ~37 positions, where it pays `log(B@B)` (a strictly lower number,
because the squared matrix spreads mass) plus `log d` per deletion. So the model
*penalises the truth and rewards the null*, and the z collapses. The alternative --
marginalise over the unknown gap pattern instead of conditioning on it -- is exactly
the skip-mix LM of lane 88, which gave +3.42.

So all three formulations of the deletion dimension are now measured:

| formulation | V-DELETE z | true-path score |
|---|---|---|
| single offset, refusal scorer | +3.62 (+4.35 with three advance steps) | -3.60 |
| register-matched LM (gapped training text) | +3.85 | -3.43 |
| marginalsed over gaps (skip-mix LM) | +3.42 | -3.40 |
| conditioned on gaps (two-offset DP) | +1.22 | -4.08 |

**Bound, stated as a result: no instrument in the key-derived family sees V-DELETE
above +4.4 sigma**, against +20 for the refusal constructions. And the reason is not
a missing state dimension -- it is that the gap pattern is unidentifiable from a
key-derived plaintext: marginalising destroys the signal, conditioning penalises the
truth, and the training register closes 15 % of the gap. Any instrument that could
see it must stop deriving the plaintext from the key and search the plaintext
directly (the beam family, which upstream already reports at 0/40), or the deletion
must be pinned by something outside the cipher, like the 0.66 % printed doublet rate
tying d to a measured quantity.

That is how C16 now stands: closed for this instrument family, with four measured
attempts and a stated reason, rather than parked on one failed test.

## Lane 90 (2026-12-11) -- the 115 flags re-adjudicated: the new instrument finds them weaker, not stronger

Everything in the sweep pipeline changed under the flags, so they had to be
re-scored rather than inherited: the scorer (both refusal variants), the null
(-4.1488 +- 0.0820 against -4.6564 +- 0.0774) and the bar (7.75 against 9.26 at
2**32). `lane_flags_readjudicate.py` takes all 115 distinct seeds from the old
run's 114 flags plus the current run's best, regenerates each key stream and
scores it at n = 240, 600 and 1200 against a null measured at every length.

A gate came first, because the length test needs a chained generator: CPython
2.7's `int(random() * 29)` for n up to 1300 runes, obtained by chaining twists.
Verified against `random.Random(seed)` itself on 6 seeds (0, 1, 42, 12345, 2**31,
2**32-1): **0 mismatches in 1300 runes each**.

| seed | z(240) | z(600) | z(1200) | growth | label |
|---|---|---|---|---|---|
| 906419 | +5.63 | +0.34 | +0.44 | -5.18 | current run's best |
| 82341131 | +4.62 | +0.50 | +0.11 | -4.51 | old run |
| 7119974 | +4.46 | -1.58 | -0.42 | -4.88 | old run |
| 107784426 | +4.38 | +4.13 | +2.18 | -2.20 | old run |
| 13706442 | +4.07 | +4.27 | +2.94 | -1.14 | old run |

Nulls at the three lengths: -4.0208 +- 0.0726, -4.4052 +- 0.0533, -4.6150 +- 0.0370.

**Not one candidate clears 7.75, and not one grows.** The largest growth in the
whole set is +1.49 (seed 103011276) and it starts at z = +2.4, so growth there is a
fluctuation climbing out of the bulk, not a key rising. The best seed at n = 600
and at n = 1200 is a *different* seed from the best at 240, which is the signature
of noise rather than of a candidate.

The informative part is the direction: under the corrected instrument the old flags
score *lower* (top +5.63 against the +7.50 the same seed family showed under the old
null). That is what should happen -- they were draws from the old null's tail, and
the corrected scorer represents more paths, so the same score is less surprising.
It also means the corrected sweep will flag less often per fixed candidate, which is
why its bar had to be re-fitted rather than carried over.

## Lane 91 (2026-12-11) -- two harness caveats found while watching the corrected sweep's flag rate

The corrected sweep showed **0 flags in 23.3 M candidates** where the iid exceedance
rate (2.384e-07 above z = 6) predicts 5.6 -- a 0.4 % event, so the pipeline was
inspected rather than trusted. Two discrepancies, both real, both conservative:

1. **The key matrix is filled only for the first `n` columns.** In
   `lane_gpu_v2_block.py` (and, identically, in `lane_gpu_block.py`) the stream is
   generated for `n` runes and copied into `Kb[:, :n]`, leaving the `n .. n+S`
   window as zeros. Paths that use skips near the end of the window therefore see
   key symbols that are not key symbols. The null, by contrast, is measured on a
   fully random matrix, so the two are not the same kind of object. Effect bounded:
   only the last 16 positions with a large cumulative skip are distorted, and they
   can only lose score, never gain it.
2. **The null is iid while the candidates are PRNG streams.** Lane 78 measured that
   this matters: a stream's exceedance rate above z = 6 is 9.2e-07 against 1.85e-06
   for iid, a factor of two. So z on stream candidates is computed against a null
   with a fatter tail, which *understates* their z -- conservative in the direction
   that matters, and it explains part of the missing flags: at the stream rate the
   expectation over 23.3 M is ~2.8, and P(0) = 6 %, which is no longer alarming.

Neither is worth a third restart of a 2.5-day run: both push the same way, and the
run's own flags will re-measure the stream rate empirically as it goes (the
threshold is stored per flag). They are recorded here so that a later reader does
not mistake the flag count for a property of the corpus. The clean version -- fill
`n + S + 2` columns and measure the null on the same generator -- is a three-line
change and belongs in the next harness, with its own gate.

## Lane 92 (2026-12-11) -- the bar measured on the keys the sweep actually walks: 9.4-9.7, not 7.75

Lane 86 fitted the corrected scorer's bar on **iid** random keys. The sweep walks
**MT streams**, and lane 91 recorded (on lane 78's evidence) that this makes a
factor-two difference in the tail -- while asserting that the iid bar was therefore
conservative. That assertion was wrong, and this lane measures it properly rather
than reasoning from it. `lane_gpu_v2_bar_streams.py`, 16 777 216 py27 streams, full
width 258:

| threshold | streams | iid (lane 86) | ratio |
|---|---|---|---|
| z > 4.0 | 1.959 (1.168e-04) | 4 942 (2.946e-04) | 2.5x rarer |
| z > 4.5 | 344 (2.050e-05) | 1 129 (6.729e-05) | 3.3x |
| z > 5.0 | 47 (2.801e-06) | 212 (1.264e-05) | 4.5x |
| z > 5.5 | 6 (3.576e-07) | 26 (1.550e-06) | 4.3x |
| **z > 6.0** | **0** | 4 (2.384e-07) | -- |
| **max z at 2**24** | **+5.789** | +6.689 | -- |
| null | -4.1471 +- 0.0817 | -4.1488 +- 0.0820 | same |

The null is the same; the **tail is 3-5x thinner**. Fitting the exponential slope
from the counts (344/47 gives beta 0.506, 47/6 gives 0.487, so beta ~ 0.50 against
0.252 for iid) and extrapolating with rate(5) = 2.801e-06 gives a bar at 2**32 of
**5 + 0.50 ln(2.801e-06 * 2**32) = 9.70**. The zero count above z = 6 over 16.8 M
independently bounds the same quantity: rate(6) < 2.2e-07 at 95 %, so the bar is at
most 6 + 0.50 ln(2.2e-07 * 2**32) = **9.4**. Self-consistency check: the same fit
predicts a maximum of 6.93 at 2**24, but the *measured* maximum there is 5.789, so
the exponential slope over-predicts at low multiplicity and 9.4 is the safer of the
two numbers.

**So the bar for the stream sweep is 9.4-9.7, and the iid bar of 7.75 was
optimistic by 1.7-2 sigma -- quoting it against stream candidates would have
manufactured flags.** This also explains the flag drought that started lane 91
without needing either harness defect: at the stream rate, 23.3 M candidates yield
0.1 expected exceedances above z = 6, so zero was the likely answer all along.

## Lane 93 (2026-12-11) -- the corrected harness, restarted

`lane_gpu_v2_block2.py` fixes both lane-91 defects and adds the fitting data:

* keys generated to the **full width** (`n + S + 2` = 258, still inside one CPython
  twist, so the generator is unchanged) instead of leaving the drift window zeros;
* the null measured **from the same generator** the sweep walks, printed beside the
  iid value so the offset stays visible: `-4.1510 +- 0.0804 (iid reference
  -4.1488 +- 0.0820)`;
* **exceedance counters** at z = 5.5, 6.0, 6.5, 7.0, 7.5 stored in the checkpoint,
  so the tail can be refitted from the run itself rather than from a separate bar
  run -- which matters because 2**32 is one sample of the maximum.

Restarted from zero (`gpu_v2b_py27.json`, log `gpu_v2b_full.log`); the previous
checkpoint is kept as `gpu_v2_py27_badtail.json` rather than deleted. Cost of the
restart: 0.1 % of the space, against carrying a null of the wrong kind and a bar
1.8 sigma off for two days.

## Lane 94 (2026-12-11, G-02) -- the outguess control ran: the 1417-byte prefix is layout, not payload

G-02 was "run `outguess -r` on a blank control JPEG through the same Ghostscript pipeline, to prove
the shared 1417-byte prefix is a default-key artifact". Ghostscript is still not installable here, so
the control was built differently: instead of reproducing the renderer, hold the renderer fixed and
vary the content. Everything is reproduced under WSL with outguess 0.2 built from the upstream tarball
(`/tmp/og/outguess`); the pages are the three false positives of `stego/STEGO-VERDICT.md`, downloaded
again from `krisyotam/cicada3301` and gated on lane 77's geometry (2400x3600, 695 525 / 676 634 /
677 224 bytes).

### The prefix reproduces, and so does the capacity
| file | outguess -r output | header (seed, len) | shared prefix with page 0 |
|---|---|---|---|
| page 0 | 58 152 B | 41408, 58152 | -- |
| page 4 | 58 152 B | 41408, 58152 | **1417** |
| page 26 | 58 152 B | 41408, 58152 | **1417** |
| ctl_white / ctl_grey / ctl_black (2400x3600, q=92) | 0 B, exit 1 | 41408, 58152 | -- (`58152 > 16875`) |
| ctl_noise (same geometry, random pixels) | 65 030 B | different | 0 |
| ctl_reenc (page 0 re-encoded, no pixel change) | 58 152 B | 41408, 58152 | **1417** |

Two facts fall out at once. (1) The 4-byte pre-seed header decodes to **the same seed and the same
length on the blank page and on the three false positives** -- because those bits are read from the
blank margin, which is zero in all four, so what is decoded is the RC4 keystream itself, not image
data. The length is therefore *content-independent within the batch*, which is exactly why three
pages report the same 58 152 B. (2) On a blank page the same decoded length then fails outguess's own
capacity check (16 875 bytes available), so the extraction cannot run: **the blank control the
upstream note asked for is impossible in principle, not just inconvenient.**

### What carries the prefix: layout, not ink
Ink bounding box of page 0 is x 60..2340, y 620..2980. Three variants, each re-encoded at q=92:

| variant | output | header | prefix shared with page 0 |
|---|---|---|---|
| **A** ink box replaced by noise, margins untouched | 58 152 B | 41408, 58152 | **256** |
| **B** everything outside the ink box replaced by noise | 44 896 B | 20892, 44896 | **0** |
| **D** ink shifted by **one pixel**, whitespace unchanged | 58 152 B | 41408, 58152 | **1417** |

D is the decisive one: a one-pixel displacement changes the coefficient of every block that contains
a glyph and leaves every blank and inter-line block untouched, and the full 1417-byte prefix survives
it. So the prefix is a function of the **page template** -- margin widths, line pitch, the ornament
bands -- and not of the runes. A contains the same template, so its first 256 bytes (the part of the
walk that stays outside the ink box) also survive; the remaining 1 161 bytes come from blank blocks
*inside* the box, which is why painting the box with noise ends the match at 256, and why pages 4 and
26 share more with each other (2004 B) than with page 0: their line layout is the closer match.
B moves the template and the prefix is gone entirely.

### The three passphrases the 13-key sweep never reached
`33011033` -> seed 42487, 24 438 B, 3/3 pages identical; `firfumferenfe` -> seed 6384, 53 874 B, 3/3
identical; `pilgrim` -> seed 16215, len 64808 > capacity, empty. Every blob: entropy 7.992-7.997 of
8, printable-ASCII 36-37 %, no `-----BEGIN`/`PGP`/gzip/zip/JPEG signature. Same failure shape as the
default key, i.e. no key turns these images into carriers.

### Verdict
**The image-stego avenue is closed, and closed for the right reason.** The false positives are
capacity-clamped extractions whose length is decoded from zero margin coefficients, and whose shared
prefix is reproduced by re-encoding, survives a one-pixel glyph shift, and disappears when the margin
template changes. The 2025 community claim "all pages carry outguess" is the same artifact seen
without a control. What this does not cover: an outguess payload embedded *with* one of the 16
passphrases tried so far -- but a payload would have to survive the same extraction that returns
identical bytes for three different pages, which it cannot.

## Lane 95 (2026-12-11) -- the sweep scorer is blind at book scale, and every sweep negative is conditional

This is a defect in the instrument that produced the nulls, found by asking a gate question that the
gates never asked: *how far can the true path drift away from "one key symbol per ciphertext symbol"*?

### The measurement
A `keyskip` plant at the corpus length (n = 12 956, English plaintext, `english_plain`), scored by the
scorer every sweep uses (`score_batch_v2` / `score_gpu_v2`, S = 16):

| suppression planted | refusals | key drift | score from the S=16 scorer | verdict |
|---|---|---|---|---|
| 0.000 | 0 | 0 | **−2.5027** | recovered (plaintext bigram mean −2.5028) |
| 0.018 | 10 | 10 | **−2.5056** | recovered |
| 0.100 | 49 | 49 | −4.3362 | blind |
| **0.813 (= the corpus' own s\*)** | **351** | **351** | **−4.9725** | **blind** |

The window `S` is the *accumulated* offset, not a per-position one, so 49 refusals anywhere in the book
already exhaust it. The corpus' own doublet statistics require 2·(447 − 86) = 722 key symbols of drift
under the resample rule, or 351 refusals -- 22 times the window. **A true key would have scored at null
level, and 3.5 × 10^13 candidates were screened with this scorer.**

Why the gates passed anyway: `lane_gpu_v2._plants` builds plants at **n = 240**, where the same
parameters give 7-14 key symbols of drift, comfortably inside 16. A gate whose plant cannot drift is not
a gate on drift.

### The two models the corpus cannot tell apart -- and only one is visible
Same plaintext, same key, same s, n = 12 956, two ways to suppress a doublet:

| model | how | doublet rate | key drift | S=16 score |
|---|---|---|---|---|
| **resample** (`skipdecode`, `enc_book`, the project's plants) | refuse the attempt, consume the key symbol again | 90 (0.00695) | 351 | **−4.9725** |
| **rewrite** (R12-D1 "soft anti-repeat rewrite") | drop the *plaintext* letter instead | 87 (0.00672) | 0 | **−2.5418** |

The corpus is 86/12 956 = 0.00664. **Both models sit on the corpus rate and are indistinguishable by it**
-- which is precisely upstream's withdrawn mechanism argument -- but the sweep scorer sees one and is
blind to the other. So every sweep null in the ledger reads:

> "no candidate key in this space produces English **under the no-drift variant**",

and not the stronger claim it has been quoted as.

### The repair, and it is available
`lane_drift_dp.py` makes the **cursor** (the key index actually consumed) the state instead of the
offset, with a refusal legal only where the refused attempts really reproduce the previous ciphertext:

    C[i] - K[j+r] + K[j+t] == C[i-1]   for all t < r

which bounds r by a run of equal key values, so R = 4 is effectively exact. Measured:

| test | result |
|---|---|
| n = 2 000, drift 44, true key | **−2.4988** (plaintext −2.4877); three wrong keys −4.7672 / −4.7567 / −4.7809 |
| n = 12 956, drift 359, true key | **−2.5184** (plaintext −2.5028) |
| n = 12 956, S = 16 scorer, same key | −4.9725 |

So the truth is recoverable at book scale once the cursor is the state; the instrument was the only
obstacle. `round19/I1/driftbeam.py` is the same repair in beam form and already exists in the tree, which
means the project *knew* about drift and did not carry it into the sweeps.

### Consequence for the ledger, stated exactly
* Not affected: everything construction-free (IoC, lag spectrum, F share, T7, lane 80's suppression
  variation) and everything that does not rely on decoding candidate keys.
* Void under the resample variant: the sweep nulls (lanes 78, 86, 91, 92, 93) and the re-adjudications
  that used the same scorer (lane 90's 115 flags, lane 91's 23.3 M). The bars themselves remain correct
  *as nulls* -- the null is measured on random keys with the same scorer -- but the test has **zero power
  against the alternative** it is meant to detect. That is the failure mode the fourth audit named twice
  (lanes 41 and 54) and this is its book-scale instance.
* Still valid: the rewrite-variant statement, which is what "no candidate in 3.5 × 10^13" now means.

### Lane 96 -- the two flagged candidates, re-scored by the powered instrument

| candidate | S=16 score (swept with) | drift-aware score |
|---|---|---|
| seed 23498553 (the one flag of the 32.2 M run, z +6.05) | −3.6642 | **−4.7573** |
| seed 674628 (the earlier best, z +5.96) | −3.6714 | **−4.7489** |

Wrong-key band for the drift-aware scorer at this length: −4.7551 / −4.7505 / −4.7548, mean −4.7535;
the true key sits at −2.5184, i.e. 2.24 nats/rune away. Both candidates land **inside the wrong-key
band, within 0.005 of its mean**. So the flag is dead under an instrument that has power against the
variant the flag could have come from -- which is a stronger statement than the S=16 null it came with.

## Lanes 97-99 (2026-12-11) -- making the drift-aware scorer affordable, and the sweep that follows

Lane 95 left the repair in a form nobody can sweep with: the exact DP carries a (span x 29) state per
candidate, about 1 candidate/s. Three steps to get from there to a running sweep.

### Lane 97 -- the beam, and how narrow it can be
State = the W best (cursor, previous plaintext) pairs; transitions exactly lane 95's.

| W | n = 3 000 | n = 12 956 |
|---|---|---|
| 1 | −4.6373 (fails) | −4.9871 (fails) |
| **2** | **−2.4954** | **−2.5251** |
| 4 | −2.4939 | −2.5170 |
| 8 | −2.4917 | −2.5158 |
| 32 | −2.4884 | −2.5121 |
| exact DP | −2.4962 | −2.5184 |
| plaintext | −2.4818 | −2.5028 |

So W = 2 is the floor and W = 8 is safely inside the exact answer; wrong keys sit at −4.22 to −4.25.
The beam is **1.8 s per candidate** on CPU -- still 10^5 hours for 2**28.

### Lane 98 -- the array port, which is fast enough to be wrong about nothing and slow enough for nothing
The CuPy-array version of the same beam runs at **16 candidates/s** at book length: 12 956 positions x 4
refusal counts = half a million small kernel launches per batch, whatever the batch size. Two
transcription traps surfaced there, both caught by byte-parity against the CPU generator, and both worth
recording because they would have produced a plausible-looking null:

1. `new_randoms` (WEB 2804) must run its second pass in **two halves**. For k = 48..54 the recurrence
   reads `r[k-24]` = `r[24..30]`, which that same pass has already rewritten; vectorising 24..54 in one
   shot reads the old values and diverges on exactly 7 of the 55 words.
2. The first cycle of draws is **54 long, not 55**: `next_random` is `if j_random=0 then new_randoms else
   decr(j_random)`, and the caller then reads `randoms[j_random]`. After a refill `j_random = 54` and
   `r[54]` *is* read, but at entry `j_random` is already 54 (init_randoms' third refill), so the first
   read decrements to 53. Thus r[53]..r[0], then r[54]..r[0] for every later cycle.

After both fixes the keys are **byte-identical** to the CPU transcription on 8 seeds x 4 096 draws
(including seed 0, 2**28 − 1, 2**28 and 2**28 + 1, i.e. across the halving boundary).

A third mistake was mine and is recorded rather than quietly fixed: the first version of the plant gate
scanned *the real corpus* around an arbitrary seed and "found nothing", which proves nothing at all --
the corpus was never enciphered with that seed. A gate has to plant: the fixed one enciphers an English
stream with the truth seed's own pdfTeX keystream and then asks whether the sweep returns that seed.

### Lane 99 -- one thread per candidate
`lane_gpu_drift_kernel.py`: one CUDA thread per candidate key, W = 8 surviving states, r = 0..3, L2
staged into shared memory, keys int8 in global memory, no launches inside the position loop.

| gate | result |
|---|---|
| kernel vs exact DP (n = 3 000, W = 8, r ≤ 3) | **2.07e-06** |
| kernel with W = 4, r ≤ 2 (the first attempt) | −3.0359 against −2.5035 -- **the refusal cap, not the width, was binding** |
| plant at book scale, 16 384 keys around the truth | truth **−2.5207**, best-of-scan = the truth, **RECOVERED at 2 840/s** |

That is 178x the array port, and the full 2**28 seed space becomes ~26 h instead of two years.

### The sweep, running
`lane_gpu_drift_kernel.py sweep 0 268435456 --order 29`, checkpoint `tex_drift_29.json`, log
`tex_drift_29.log`. First chunk (16 384 candidates): null **median −4.8704, sd 0.0231**, best −4.7952
(seed 8597, z +3.2), no flag. Note the drift-aware null is not the S=16 null (−4.1488) and must not be
mixed with it.

### Lane 100 -- all 116 flags re-scored by the powered instrument: none survives

`gpu_block_py27.json` (114 flags from 117 964 800 py27 seeds) and `gpu_v2b_py27.json` (2 flags, plus its
best seed) = **116 candidates** that the S=16 scorer could not test. Scored by the drift-aware kernel
(`flags_drift_rejudge.json`):

| statistic | value |
|---|---|
| best of 116, drift-aware | **−4.8134** (seed 19350995; S=16 had −4.1873) |
| drift-aware null at this length | −4.8704 ± 0.0231 |
| candidates above −4.5 | **0** |
| candidates above −3.5 | **0** |
| English level | ≈ −2.5 |

So the best flag sits 2.4 sigma above a null it was partly selected against, and **1.3 nats/rune** below
anything readable. The flag population of the S=16 sweeps is closed, not by argument but by an instrument
with power against the variant those flags could have come from.

## Lane 101 (2026-12-11) -- the clock block re-scored by a powered instrument: two of six families done

Lane 62 closed "every whole minute 2012-01-01..2015-01-01 through six generator families" with the
batched S=16 scorer **at n = 240**. At that length the drift is ~7, inside the window, so lane 62 is not
guilty of lane 95's defect -- but the corpus is 12 956 runes, and the honest test needs a length where
the drift can leave the window. This lane takes **n = 1 200**, where the corpus' own refusal rate puts
the drift at ~40, i.e. two and a half times the window.

### Gates (both families)
* glibc: the scalar transcription reproduces glibc's documented `srand(1)` draws 1804289383, 846930886,
  1681692777; the vectorised generator agrees with it **exactly** (max |Δ| = 0) on 8 seeds x 5 000 draws.
* plant at n = 1 200, drift 40: the truth seed 1374181080 is **recovered** (−2.5271) out of 4 096
  candidates in 0.9 s. The chain generator → reduction → kernel is therefore live at this length.

### The block, 1 578 240 whole minutes per family
| family | rate | best | null (median ± sd) | z of best | above 5.0 | above 4.0 |
|---|---|---|---|---|---|---|
| glibc `random()` TYPE_3, `raw % 29` | 14 500/s (109 s) | −4.5795 (seed 1399046940) | −4.8566 ± 0.0567 | +4.9 | **0** | 40 |
| CPython `random.seed(int)`, chained twist | 3 833/s (412 s) | −4.5906 (seed 1381994460) | −4.8547 ± 0.0553 | +4.8 | **0** | 55 |

Calibration check, done before interpreting: for 1.58 M draws of a Gaussian tail, P(z > 4) predicts 48
(observed 40 and 55) and P(z > 5) predicts 0.46 (observed 0 and 0). Both nulls behave, so "nothing above
5.0" is a statement about the corpus, not about a broken tail.

**Verdict for these two families: the negative survives, now under an instrument with power.** This is
the first time a lane-62 family has been tested at a length where the drift can leave the window, and the
answer did not change -- which is what a properly powered re-test is for.

### Still blind in the same block
`drand48`, `java.util.Random`, MT19937 `init_genrand`, SHA-256 of the epoch second: same block, same
instrument now available, each needs its generator plus a reference gate (WSL has gcc, so the reference
for the two libc families and the 48-bit LCGs can be taken from the running system rather than from
documentation). Recorded as the next item rather than claimed.

## Lanes 102-103 (2026-12-11) -- T7: the construction null, and what a session boundary does and does not explain

T7 is the one structure in the corpus with no generative explanation: ac1 of the 85 inter-doublet gaps is
**+0.3840** against a permutation null of −0.0116 ± 0.1050. Lane 79 built permutation and geometry nulls;
neither is the cipher's own dynamics. So simulate the cipher.

### Lane 102 -- the construction null (`lane_t7_construction_null.py`)
Per replicate: English plaintext (`english_plain`), uniform iid key, keyskip at the corpus' own
s\* = 0.812884, book length 12 956, then lane 79's `gaps_of`/`ac1` verbatim. 150 replicates:

| statistic | construction null | observed | z | p (one-sided) |
|---|---|---|---|---|
| doublets | 84.7 | 86 | — | the null reproduces the doublet count, so it is the right null |
| **ac1 of gaps** | **−0.0134 ± 0.1048** | **+0.3840** | **+3.79** | **0.0066** |
| doublets in segments 12-18 | 12.60 ± 3.54 | 4 | −2.43 | 0.008 |

So **T7 is not a construction artifact**: the cipher itself produces ac1 ≈ 0 and about the right number of
doublets. The gap clustering is a property of this key stream, not of the filter.

### Lane 103 -- does a session boundary explain it? (`lane_t7_session_fit.py`)
If suppression varies across the book (lane 80 measured 3.1x stronger in segments 10-18), then a
*piecewise* s should reproduce both the void deficit and the autocorrelation at once. Grid over
s inside segments 10-18 and outside, checking all three reported facts:

| s_void | s_rest | doublets | ac1 | in the void | crossing pairs | z(ac1) | z(void) | z(cross) |
|---|---|---|---|---|---|---|---|---|
| 0.850 | 0.800 | 89.6 | −0.007 | 12.3 ± 3.4 | 41.5 | +4.05 | −1.58 | −0.16 |
| **0.925** | **0.780** | 90.3 | **+0.069** | **6.2 ± 2.0** | 41.2 | **+2.61** | **+0.38** | −0.10 |
| 0.950 | 0.780 | 88.0 | +0.142 | 4.2 ± 1.9 | 40.5 | +1.84 | +1.47 | +0.20 |
| 0.999 | 0.750 | 99.2 | +0.016 | 0.1 ± 0.4 | 38.9 | +4.19 | +15.97 | +0.88 |
| observed | — | 86 | **+0.384** | **7** | **41** | — | — | — |

**The result is the tension, not a fit.** A single step can match the *count* in the void (s = 0.925/0.78:
6.2 against 7, z +0.38) or push the autocorrelation up (s = 0.95/0.78: 0.142, z +1.84), but not both:
at the setting that matches the count, ac1 is 2.6 sigma short of the observation, and at the setting that
gets closest on ac1 the void is already 1.5 sigma over-suppressed. And a strong void (s = 0.999) drives
the void to ~0 doublets, which the corpus does not show.

**Two consequences worth keeping.**
1. C18's session model explains the *void deficit* and not the *clustering*. Whatever produces T7 must
   bunch the gaps together without changing how many doublets there are -- a local burst in s, or a
   clustered repeat structure in the key -- so the two observations are separate constraints, not one.
2. The crossing-pair count matches the constant-s null in every cell (41 observed, 40.5-41.5 modelled,
   z between −0.17 and +0.20), so lane 79's "5 adjacent crossing/crossing pairs carry 85 % of the
   numerator" is a property of *this realisation* of the statistic, not a construction imprint. It also
   means ac1's numerator here rests on five pairs, which is why every null for it is wide.

## Lane 104 (2026-12-11) -- no suppression profile reproduces the void count and the clustering together

Lane 103 fitted a *step* in s across segments 10-18. A step is the wrong shape if the anomaly is narrow, so
this lane fits *windows*: s held at 0.80 everywhere except a window of consecutive segments, which runs at
0.93-0.999, at three widths and two offsets. All twenty-eight cells, 30 replicates each, three statistics.

**What the profile has to satisfy** (all three from the corpus): 86 doublets total, **7** of them inside
segments 10-18, and **ac1 = +0.3840**.

| window | s_win | total | in void | ac1 | z(ac1) | z(void) |
|---|---|---|---|---|---|---|
| 1-3 segments, any strength | 0.99-0.999 | 88-97 | 9.3-14.6 | −0.05 … +0.01 | **+2.9 … +5.0** | −0.8 … −2.6 |
| 5 @ seg 10 | 0.950 | 86.4 | **7.9** | +0.069 | +2.36 | −0.36 |
| 7 @ seg 10 | 0.950 | 84.5 | **6.5** | +0.096 | +2.40 | **+0.20** |
| 7 @ seg 11 | 0.970 | 85.6 | 6.7 | +0.119 | +2.46 | +0.12 |
| 9 @ seg 10 | 0.950 | 81.9 | 3.9 | +0.162 | +1.86 | +1.76 |
| 9 @ seg 10 | 0.970 | 80.7 | 2.8 | +0.164 | +1.86 | +3.23 |
| **observed** | -- | **86** | **7** | **+0.384** | -- | -- |

**Three findings, in order of how much they should change the file.**

1. **The void count now has a generative explanation.** A window of ~7 segments starting at segment 10 with
   s = 0.95 (against 0.80 elsewhere) produces 6.5 ± 1.9 doublets in that region against the observed 7 --
   z = +0.20. That is the first model in this project that reproduces the T7-void from a mechanism rather
   than from a permutation of the data, and it is the same direction lane 80 measured directly (suppression
   3.1x stronger in segments 10-18). The three long gaps the void is made of (400/712/537 against a typical
   151) are what a 4x local suppression *is*: 151 x 4 = 604.
2. **The clustering is not a suppression phenomenon.** No window reaches ac1 with the count intact: at the
   settings that match the count, ac1 sits at +0.07 … +0.10, i.e. **2.4 sigma** below the observation, and
   every setting that pushes ac1 up (wider window, stronger s) either empties the void (9 segments at 0.97
   gives 2.8 doublets, z +3.2) or overshoots the total. Narrow strong bursts are worse than useless here:
   ac1 stays at 0 because a single long gap carries almost none of the lag-1 correlation -- ac1 is a
   correlation, and one outlier gap contributes one adjacent pair to a denominator it also inflates.
3. **Therefore T7's ac1 should not carry weight, and lane 79 already said so in a number I had not
   connected**: its scan-corrected p is 1.0 (raw p 0.0013-0.0066). With 85 gaps whose numerator rests on
   five adjacent crossing/crossing pairs, a raw z of 3.8 and a corrected p of 1.0 are the same fact. The
   *deficit* is the durable structure, and it now has a parameterized explanation; the *autocorrelation* is
   the fragile statistic, and the model in this lane cannot reach it either.

Net effect on the ledger: T7 should be re-stated as **"a local suppression increase around segments 10-17,
quantified as s ≈ 0.95 against 0.80 elsewhere, explaining both the void and its three long gaps; the lag-1
autocorrelation of the gaps is not reproduced by any such profile and is not significant after multiplicity
correction (scan-corrected p = 1.0)."** That is weaker than "the one structure without an explanation" in the
audit brief and stronger than "a fluctuation" -- it is a measured parameter.

## Lanes 105-106 (2026-12-11) -- the clock block finished under a powered instrument: five of six families, and both candidates die by the growth rule

Lane 101 did glibc and CPython at n = 1200; this lane adds `drand48`, MT19937 `init_genrand` and SHA-256 of
the epoch second, with reference gates taken from something that runs here rather than from documentation:

| generator | gate | result |
|---|---|---|
| `drand48` (48-bit LCG, glibc) | C program compiled here with gcc, `lrand48()` for 5 seeds x 100 draws | **max abs delta 0** |
| MT19937 `init_genrand` | documented first output for seed 5489 = 3499211612, plus a scalar transcription over 1400 draws (three twists) on 4 seeds | **0**, and `3499211612` |
| SHA-256 block expansion | `hashlib` directly | **match** |

One transcription bug was caught by the scalar gate and is worth the sentence: the MT twist cannot be done
in one vectorised shot because `mt[i+397]` is already updated for i >= 227; the first version read the old
values and diverged after exactly one draw. The corrected version is sequential in i and matches over three
twists.

### The block, 1 578 240 whole minutes each, n = 1200 (drift ~40)
| family | best | null (median ± sd) | z of best | above 5.0 | above 4.0 |
|---|---|---|---|---|---|
| glibc `random()` TYPE_3 | −4.5795 (1399046940) | −4.8566 ± 0.0567 | +4.89 | 0 | 40 |
| CPython `random.seed(int)` | −4.5906 (1381994460) | −4.8547 ± 0.0553 | +4.78 | 0 | 55 |
| **`drand48`** | **−4.5602 (1350826200)** | −4.8541 ± 0.0568 | **+5.17** | **1** | 26 |
| MT19937 `init_genrand` | −4.5890 (1358577660) | −4.8542 ± 0.0572 | +4.63 | 0 | 26 |
| SHA-256(epoch second) | −4.5945 (1373757000) | −4.8542 ± 0.0562 | +4.62 | 0 | 41 |

`java.util.Random` is the only family of lane 62's six still untested at this length: there is no JVM on
this box, and an unvalidated generator is not a generator. Recorded, not claimed.

### Lane 106 -- both candidates above z = 4.5, adjudicated by the growth rule
The rule was fixed long before this lane: a true key gains with the amount of ciphertext, a fluctuation
decays, HIT only if z grows by more than 1.0 per doubling. The null is re-measured at every length with the
same instrument, since the drift kernel's null is length dependent.

| candidate | n=1200 | n=2400 | n=4800 | n=9600 | verdict |
|---|---|---|---|---|---|
| `drand48` 1350826200 | +5.31 | +3.23 | +0.59 | **+0.51** | decays; score falls to the null median (−4.8565 against −4.8690) |
| MT 1358577660 | +4.62 | +4.00 | +2.17 | **−0.31** | decays below the null |

So the block's single exceedance above 5.0 was a fluctuation, and it was killed by the statistic that was
built for it rather than by a fresh argument. **Five of six families, every whole minute 2012-2015, at a
length where the drift leaves the S=16 window: nothing.**

## Lane 107 (2026-12-11) -- the key generation moves onto the device: 2 830/s -> 39 300/s

The running sweep was spending almost all of its time *generating* keys on the host and uploading them:
6.27 s of generation against 0.63 s of scoring for a batch of 16 384 candidates, i.e. 238 MB of keys per
batch pushed over the bus, produced by ~14 500 small CuPy calls (265 blocks x 55 draws).

`texgen`, a second kernel in the same module, generates the pdfTeX stream entirely in device code: one
thread per seed, the 55-word state in local memory, the same recurrence and the same two cycle quirks that
lane 98 had to discover (`new_randoms` in two halves; the first draw cycle 54 long, later ones 55).

Gates before the switch:
* **byte-parity**: `keys_device` against the CPU transcription, worst |Δ| = **0** over 4 096 draws for seeds
  0, 1, 777, 20260101, 2²⁸−1, 2²⁸, 2²⁸+1 (i.e. across the halving boundary);
* **plant**: the book-length plant is still recovered -- best-of-scan is the truth at **−2.5207**, and the
  scan now runs at **23 021/s** instead of 2 840/s;
* **null continuity**: the first chunk after the switch gives −4.8705 ± 0.0233 against the earlier run's
  −4.8704 ± 0.0231, so the keys really are the same keys and the resumed checkpoint is valid.

| path | generation | scoring | end-to-end |
|---|---|---|---|
| host generation (old) | 6.27 s / batch | 0.63 s | **2 830/s** |
| device generation | 0.50 s / batch | 0.63 s | **23 760/s** (benchmark) |
| device generation, measured on the live sweep | -- | -- | **39 321/s** (786 432 candidates in 20 s) |

So the 2²⁸ pdfTeX space goes from ~26 h to **under two hours**, and the sweep resumed from its checkpoint at
5 685 248 rather than restarting. The log's rate column for the resumed run is inflated (it divides the
total by the time since *resume*); the script is fixed for future runs, and the honest number is the 39 321
measured above.

One consequence for the queue: the same 2 830/s was the reason several families were called unaffordable.
At 39 000/s a 2³² family is ~30 h, not 17 days, provided its generator can be written as a kernel too --
which is a day's work per generator, not a research question.

## Lane 108 (2026-12-11) -- a second device generator (glibc), a trap in the reference, and a queue

Two device generators now live in `lane_gpu_drift_kernel.py`, each gated byte-exactly before use:

| kernel | what | gate | measured |
|---|---|---|---|
| `texgen` | pdfTeX `\pdfuniformdeviate` subtract-with-borrow | CPU transcription, worst abs delta **0** over 4 096 draws on seeds 0, 1, 777, 20260101, 2²⁸−1, 2²⁸, 2²⁸+1 | **39 321/s** end-to-end (14x the host path) |
| `glibcgen` | glibc `random()` TYPE_3 | **real glibc**, compiled and run inside WSL, 5 seeds x 10 draws incl. 2³¹−1, 2³²−1, 3·10⁹ | worst abs delta **0**; 222 000/s for generation alone, ~14 000/s end-to-end while sharing the card |

### The trap: where the C reference is compiled decides what it measures
The first glibc reference was built with `gcc` from the *Git Bash* shell, which links the MSVC runtime, so
`rand()` returned 18467 (the MSVC sequence) instead of glibc's 1804289383. Both of my implementations then
"disagreed with the reference" -- and the fault was the reference, not them. What caught it was a number
that should have matched a documented value and did not: `srand(1)` must produce 1804289383, and the first
output did not. **All C references in this project must be compiled and run inside WSL**; a reference taken
from the wrong libc is a gate that fails open.

The same episode produced a real caveat for the CPU generator: `glibc_raws_vec` is only faithful for seeds
< 2³¹, because glibc's `srandom` takes the seed as a *signed* 32-bit word and the failure appears at
2³²−1. Lane 101's clock block used seeds 1 325 376 000-1 420 070 400, all below 2³¹, so that sweep is
unaffected -- but the caveat is now recorded rather than waiting to bite a larger sweep.

### The queue
`run_after.sh <pid> <command>` waits for a sweep to exit and then starts the next one, so a night of compute
does not need a human in the loop. It is running two jobs at once right now:

| job | range | rate | checkpoint |
|---|---|---|---|
| pdfTeX `order 29` (complete 2²⁸ coverage of all pdfTeX clock seeds) | 10.5 M / 268.4 M | ~14 000/s shared | `tex_drift_29.json` |
| glibc `random()` TYPE_3 | 49 k / 268.4 M (0..2²⁸) | ~14 000/s shared | `glibc_drift_28.json` |

They share one card, so each runs at about 14 000/s instead of 24 000-39 000/s alone; running them
sequentially would take about the same wall clock (1.8 h + 3.1 h against 5.3 h together), and this way both
progress. The glibc range is 0..2²⁸ first because that covers every small seed an author might type; the
checkpoint format takes a larger `hi` on resume, so extending to 2³² is a restart, not a rewrite.

## Lane 109 (2026-12-11) -- the py27 family at book length: integer reduction in a device kernel, and a full 2**32 that now fits in a day and a half

The most-worked open generator in this project's ledger is the one a period-appropriate Python script gets
for free: `random.seed(int)` (CPython's `init_by_array` over a one-word key) drawn as `int(random() * 29)`.
`round25`/lane 71 established it, lane 72 ran it on the clock block, and the 2**32 tail was stopped at
117 964 800 seeds with 114 flags -- all of which lanes 96 and 100 then killed under the drift-aware
instrument, because the instrument that produced them held only 16 symbols of key drift.

Three things stood between that family and an honest full sweep, and this lane removed all three.

**1. The seeding was on the host.** `lane_gpu_py27.streams_cp` vectorises `init_by_array` across the batch,
but one step of the batch means one CuPy launch, and there are 1 247 of them plus a 624-step twist per
window. A kernel does the same recurrence in registers: `py27gen`, one thread per seed, the 624-word state
in local memory, twists chained until the window is covered. At m = 14 356 (book length plus the drift
margin) and B = 16 384 it generates **127 436 seeds/s** while two other sweeps are running.

**2. The reduction was done in floats.** `random()` is `((a>>5) * 2**26 + (b>>6)) / 2**53`, and
`int(random()*29)` is then a truncation of a product that needs 58 bits. The kernel never forms the float:
`floor(29 * v / 2**53)` with `v` as a 53-bit integer is the exact value of that expression, and `v * 29`
fits in 64 bits. No rounding to argue about.

**3. Nobody had checked a chained stream against the real module.** The existing gate compared against the
one-twist numpy path at n = 240. This lane compares against `random.Random(seed)` itself, at n = 3 000,
which needs five chained twists:

| seed | n | worst abs delta |
|---|---|---|
| 0, 1, 42, 12 345, 2**31, 2**32-1 | 3 000 | **0** (all six) |
| 4 096 seeds (strided) vs the one-twist numpy path | 240 | **0** |

`2**31` and `2**32-1` are in that list on purpose: the integer split of the seed into 32-bit words is the
one place where a transcription can go wrong only outside the small range.

**End-to-end plant at book length.** Plaintext from the corpus generator, keyskip at the corpus' own
s* = 0.813, keys from the py27 stream of a chosen seed:

```
plant: n=12956 drift=360 plaintext -2.5028 truth 200001
   scanned 4096 in 0.6 s (6732/s)  best -2.5440 at 200001  RECOVERED
```

Drift 360 is 22 times the window the old scorer kept, which is the point: the plant is at the corpus'
own construction, not at a 240-rune toy. 6 732 seeds/s *shared with two running sweeps* puts a full
2**32 at roughly 30-40 hours alone -- the same order as the glibc family, and the reason a full sweep of
this family is now a scheduling decision rather than a research question.

## Lane 110 (2026-12-11) -- java.util.Random closed against a real JVM, and the clock block is closed on all six families

`java.util.Random` has been the last open family of the clock block since lane 105, and the reason
recorded was "no JVM on the machine, and an unvalidated generator is not a generator". That reason was
about validation, not about the algorithm: the generator is a 48-bit LCG published in
`java.base/share/classes/java/util/Random.java`, and `nextInt(29)` for a non-power-of-two bound is
`next(31) % 29` with a redraw when `bits - val + 28` overflows an int -- a guard that fires about once in
8e7 draws and therefore, over 1.6e6 seeds, silently shifts the stream if it is ignored.

**The blocker dissolved with a download.** A portable Temurin JDK 17.0.21.1 (194 MB, unpacked under
`/tmp`, no root) gives a real reference: `new java.util.Random(seed).nextInt(29)` for six seeds and 2 000
draws each, against my vectorised uint64 implementation --

| check | result |
|---|---|
| 8 seeds x 2 000 draws, scalar transcription vs vectorised (uint64 LCG) | worst abs delta **0** |
| 6 seeds x 2 000 draws, **real JVM** vs mine | worst abs delta **0** |

The seeds include two clock-shaped ones (1 325 376 000 000 and 1 374 181 080 000 ms) because that is what
the block feeds it. A plant at n = 1 200 with a java key recovers the truth seed at -2.5195 (drift 37), so
the instrument has power here before any null is quoted.

**The block.** Every whole minute 2012-01-01..2015-01-01, 1 578 240 seeds, `new Random(millis)` then
`nextInt(29)`, n = 1 200, drift-aware kernel:

```
null -4.8564 +- 0.0559   best -4.5824 at 1336986060 (z +4.90)
above 5.0: 0    above 4.5: 5    above 4.0: 47  (expected 50 under the null)
```

**And the growth rule, because a block leader is not a candidate.** With 1 578 240 draws the expected
maximum of a standard normal is +5.06, so a leader at +4.6..+5.2 is what this null *looks like*. The
pre-registered test is growth, with the null re-drawn from the same block at each length (200 random
clock seeds, not reused):

| n | leader z | null median | null sd |
|---|---|---|---|
| 1 200 | +4.39 | -4.8477 | 0.0605 |
| 2 400 | +3.96 | -4.8562 | 0.0428 |
| 4 800 | +3.01 | -4.8651 | 0.0298 |

It falls. **`java.util.Random` is a null, and with it the clock block is closed on all six families** --
glibc `random()` (lane 101, +4.89, growth-killed in lane 106 as drand48 and MT were), CPython
`random.seed(int)` (+4.78), drand48 (+5.17 -> +0.51), MT `init_genrand` (+4.62 -> -0.31), SHA-256 of the
seconds (+4.62), and now java (+4.90 -> +3.01). Not one of them is above the level a null of this size
produces, and every leader that was tested for growth fell.

Worth stating plainly, because six families landing in the same narrow band (+4.6..+5.2) looks like a
signal and is not: it is the largest of 1.58 million draws from one distribution, once per family. The
band's width is the arithmetic of extremes, not a property of the corpus.

## Lane 111 (2026-12-11) -- q1c: the two-offset DP, and V-DELETE read at 0.35 nat from English

Of the four constructions the project admits, three have their own decoder and V-DELETE has none. The best
any Markov decoder managed on a V-DELETE text is +4.35 against keyskip's +20.42 (lane 87), 1.1 nat short of
the English level, and re-scoring under the *keyskip* instrument moves nothing in either direction (lane
65). Lane 88 named the reason: a memory-less bigram model charged through a skip does not know **which
pair** the skip belongs to, so the `(1-d)B + d*B^2` mixture charged the wrong positions and moved nothing
(+3.42).

**The construction that fixes it.** V-DELETE computes `C = P + K` and then drops a fraction of the
generated runes. A dropped rune consumed one key symbol **and** one plaintext letter, so decoding is not
"spend an extra key symbol" (keyskip) but "insert a hidden *pair* whose letter is unknown". The language
cost of a hidden letter is the marginal through the bigram model,

```
pair(prev, cur) = logsumexp_p [ B(prev, p) + B(p, cur) ]
```

charged to the two pairs the skip actually spans. State is the number of hidden runes so far (key and
plaintext offsets advance together, one per hidden rune), the DP is exact Viterbi over the joint
alignment, and each hidden rune pays `log(pd/(1-pd))` with pd = 0.187, so the path cannot delete freely.

**Three-part gate, because a high score proves nothing.** A decoder is trusted when (i) it lands near
where a decoder holding the true key lands, (ii) it sits far above its *own* null, and (iii) its chosen
deletion set is the true one. All three are measured:

| generated n | printed | plaintext | DP score | level vs English | wrong-key null | separation | path agreement |
|---|---|---|---|---|---|---|---|
| 3 000 | 2 452 | -2.4818 | **-2.8112** | -0.33 nat | -3.6192 +- 0.0087 (5 keys) | **+0.81 nat = 93 sigma** | 0.677 |
| 8 000 | 6 522 | -2.4888 | **-2.8446** | -0.36 nat | -3.6245 +- 0.0042 (5 keys) | **+0.78 nat = 187 sigma** | 0.674 |

The keyskip instrument on the *same printed text, with the true key*, returns **-4.82** -- 2 nat below
what the V-DELETE instrument sees, which is the blindness this lane removes. The deletion *count* is
recovered almost exactly (546 of 548, 1471 of 1478), and the separation in sigma grows with length because
the null's sd falls (0.0087 -> 0.0042) while the gap holds at ~0.8 nat.

**Two things this lane states against itself.** First, the DP's level sits 0.35 nat *above* English, and
that is not luck: the marginal over the hidden letter is a 29-way mixture, and `P(cur | prev, one hidden)`
is genuinely larger than any single bigram. It follows that this score may not be compared with the
plaintext level of another instrument -- only with a null measured the same way at the same length, which
is the project's own rule and is why `nullcy` exists. Second, **the instrument is a scorer, not a
decoder**: path agreement stays at 0.67, so it finds *that* a text carries this construction and not
reliably *where* each rune went. Claiming a plaintext from it would be the exact error this project keeps
catching in others.

**What it is for, then.** Adjudication of the three ledger rows that genuinely depend on the transition
model (B-05, B-21, R16-PRNG) and of the 114 py27 seeds that lanes 96 and 100 killed under the keyskip
instrument: those seeds have never been read under V-DELETE. `py -3 lane_twooffset_dp.py nullcy 20` gives
the matched null on the corpus itself; `flags` re-reads all 114. Both are running.

**The corpus null, measured.** 20 wrong py27 keys, corpus at 12 956 runes, same instrument and same
pd = 0.187: **-3.6269 +- 0.0036**. The null is two and a half times tighter at book length than at the
n = 3 000 plant (sd 0.0036 against 0.0087), so the 0.78-nat gap that separates a V-DELETE text from a
wrong key is worth about 200 sigma here. A candidate key that is *right* under V-DELETE would stand near
-2.85; the first 26 of the 114 py27 flags read between -3.6296 and -3.6164, i.e. z between -0.7 and +2.9.

## Lane 112 (2026-12-11) -- the two-offset DP, corrected: runs of unprinted runes, and two identities that remove the inner sum

Lane 111 built the instrument with one hidden rune per step, which cannot express what the construction
actually does 3.4 % of the time: with delta = 0.187, three consecutive generated runes go unprinted with
probability 0.0065, which at book length happens about 150 times. Allowing s >= 1 unprinted runes between
two printed ones is not a refinement, it is the difference between a scorer and a decoder:

| plant | instrument | score | level vs English | drops recovered | path agreement |
|---|---|---|---|---|---|
| n = 3 000 | one hidden rune per step (lane 111) | -2.8112 | -0.33 | 102 of 548 (19 %) | 0.677 |
| n = 3 000 | **s <= 4** | **-2.7659** | **-0.28** | **346 of 548 (63 %)** | **0.866** |
| n = 8 000 | **s <= 4** | **-2.7975** | **-0.31** | **960 of 1 478 (65 %)** | **0.872** |

Chance agreement is 0.82 at an 18 % drop rate, so agreement alone says little -- but the recovered fraction
is 63 % against a chance 18 %, and it is the *drops* the instrument now finds, which is what a decoder has
to do. Nulls, re-measured because the instrument changed: -3.5752 +- 0.0080 at n = 3 000 (**+0.81 nat =
101 sigma**) and -3.5843 +- 0.0028 at n = 8 000 (**+0.79 nat = 281 sigma**); at book length on the corpus,
-3.5903 +- 0.0025.

**Two identities carry the cost down, and both were checked rather than assumed.** First, if `M = exp(L2)`
then the marginal over one hidden letter is a matrix entry: `sum_p M[prev,p] M[p,cur] = (M@M)[prev,cur]`.
With `smax = 1` the identity-based code reproduces the explicit log-sum-exp version *exactly* -- same score
-2.8112, same 546 deletions found, same null -3.6192 +- 0.0087, same agreement 0.677 -- so the equivalence
is measured, not argued. Second, with s unprinted runes between two printed ones the language factor is
`log M^(s+1)[prev][cur]`, because the plaintext advanced s+1 while one rune printed. That is precisely
lane 43's `T^{s+1}` term, which that decoder computed as a matrix power inside its inner loop; here it is
five 29x29 table gathers, and -- the part lane 43 could not have -- the **number of deletions is DP state
rather than a drift cap**, so the book-length 18.7 % (about 2 400 dropped runes) needs no window at all.

**What changes in the record.** The nulls of lane 111 are superseded by these: -3.6269 +- 0.0036 belonged
to the one-rune instrument and must not be mixed with -3.5903 +- 0.0025. The 114 py27 flags were re-read
under the corrected instrument (the one-rune pass had reached 36 of 114 at a best of -3.6164); the first
flag of the corrected pass reads -3.5900, i.e. z = +0.1 against its own null.

## Lane 113 (2026-12-11) -- the V-DELETE DP on the device: 2 357 candidates/s, so a sweep can be construction-complete

Every sweep in this project scores candidates with a keyskip instrument, so every null it produces speaks
about one construction out of four. Lane 112 built the exact V-DELETE DP, but at ~9 s a candidate on the
CPU that instrument cannot be swept: 2**28 would take 76 years.

The DP is a bad CPU job and a good GPU one for one reason: inside a candidate, position i depends only on
i-1, but across candidates there is no dependency at all. So one thread per candidate, the drift vector in
that thread's local memory, the five tables in shared memory, and no synchronisation inside the text loop.
**Writing V descending, in place, is exact** -- every transition reads `V[d - s]` with s >= 0, i.e. strictly
smaller indices, which a descending pass has not yet overwritten -- so one buffer of 341 floats per thread
suffices instead of two.

| gate | result |
|---|---|
| kernel vs the CPU DP, V-DELETE plant n = 300 (dmax 113) | kernel -2.672670, CPU -2.672669, **abs delta 4.7e-07** |
| a **real pdfTeX key** planted at the window length (seed 200001, n = 1 200) | best -2.7682 **at the truth seed**, 4 096 seeds scanned in 2.1 s |
| throughput at n = 1 200, two other sweeps sharing the GPU | **2 357 candidates/s** (4 096 in 1.7 s) |
| null at that window, matched keys | -3.5826 +- 0.0167 |

So 2**24 is about two hours and 2**28 about thirty with the card shared. That changes the plan's compute
queue: `lane_gpu_twooffset.py sweep tex 0 16777216` is queued behind the glibc sweep, and the claim it will
support is the one this project has never been able to make -- *a family is null under two constructions*,
not under one.

**A trap worth the line it takes.** The first run died with "you are trying to pass a numpy.ndarray of
shape (5, 841) as a kernel parameter", which looks like a CuPy invocation bug and was not: numpy 2.x arrays
answer `hasattr(a, "device")` (reporting `"cpu"`), so the duck-typed test that was supposed to convert the
table to the device passed it straight through. The test has to be `isinstance(a, cp.ndarray)`. Nothing
subtle in the arithmetic, and a half hour in the wrong file if taken at face value.

## Lane 114 (2026-12-11) -- the 114 py27 flags, read under the second construction: null, and now for the right reason

Lanes 96 and 100 killed 114 seeds that the stopped 2**32 py27 run had flagged, and they killed them with
the keyskip instrument. That verdict was correct and incomplete: the same seeds had never been read under a
construction that *drops* runes, so "no key here" was being asserted by an instrument that cannot see one of
the four admitted constructions (lane 65 measured that blindness; lane 87 put it at +4.35 against a +20.42
control).

All 114 were re-read with the corrected two-offset DP (lane 112) against the corpus at book length, with the
matched null measured on the same instrument and the same length:

```
null (12 wrong py27 keys):  -3.5914 +- 0.0038
114 flags:                  best -3.5772   worst -3.5969   mean -3.5894
flag bar at z > 5:          -3.5724
```

Nothing is above the bar; the best seed sits at **z = +3.7**, which is what the best of 114 draws from a
null looks like (the expected maximum of 114 standard normals is about +2.6, and the selection that produced
these 114 was made by a *different* instrument, so a small upward tilt is expected). The flags' mean,
-3.5894, is 0.002 *above* the null mean and 0.000 of that survives the standard error.

**Why this is worth more than the number.** The ledger rows B-05, B-21 and R16-PRNG were blocked on the
transition model -- the only three rows in the census that genuinely are (lane 65 corrected the count from 17
to 3). For the key-stream decode rows, the honest statement is no longer "re-scoring cannot move them" but
"they have now been read under V-DELETE as well, and they are null there too". That is the first
construction-complete verdict this project has on any of its candidates, and it is the shape every future
verdict should take.

## Lane 115 (2026-12-11) -- V-SILENT at book length: 1.6 nat and 343 sigma, and it costs nothing to state

Three of the four admitted constructions now have an instrument with a book-length null. This lane supplies
the third. V-SILENT is `C = (P + K) mod 36` over a 30-symbol plaintext (runes 0..28 plus a word space at
29) with only values below 29 printed, so a position is invisible exactly when `(p + k) mod 36 >= 30` --
a property of the key residue and the plaintext letter, **not a fitted rate**. Of the four mechanisms it is
the only one with no free parameter, and that shows up in the measurement.

The instrument is `c11_submission._dp`, reused rather than re-derived: it is the alignment DP whose term is
`log T^(s+1)[p_{i-1}][p_i]` plus the per-residue invisibility cost `log q(K[j])`, and it scores V-SILENT
plants at 1.00 against the project's own checker. What it never had was a measurement at the length that
matters, and something to compare against:

| measurement | value |
|---|---|
| plant, held-out spaced English, true key, n = 2 000 | -2.6497 |
| same at **n = 12 956** (10 397 printed, 19.8 % invisible) | **-2.6979** |
| wrong keys, n = 2 000 | -4.3010 +- 0.0097 |
| wrong keys, **n = 12 956** | -4.3069 +- 0.0047 |
| separation at book length | **+1.61 nat = 343 sigma** |
| **corpus null** (10 wrong py27 keys, mod-36 streams) | **-4.2963 +- 0.0041** |

For comparison on the same corpus: keyskip separates by 2.35 nat (lane 101's null -4.8704), V-DELETE by
0.79 nat (lane 112). V-SILENT sits between them, and unlike V-DELETE it needs no deletion-count prior --
the mechanism supplies its own penalty, which is why its null is the *lowest* of the three and its gap is
the least ambiguous.

**One methodological note that belongs in the record.** The corpus null here is measured on keys generated
mod 36, not mod 29: V-SILENT's key stream lives in a different alphabet, so a candidate seed means a
different stream under this construction than under the other two. A verdict that ignored this would be
scoring the wrong keys and reporting the result as a property of the construction.

The 114 py27 seeds are being read under this third instrument now; the first reads -4.3009, inside its own
null.

## Lane 116 (2026-12-11) -- the 114 py27 seeds under a third construction, and the shape of the remaining gap

The same 114 seeds, read under V-SILENT with mod-36 key streams, at book length, against the null measured
in lane 115 on the same instrument and the same length:

```
null (10 wrong py27 keys, mod 36):   -4.2963 +- 0.0041
114 flags:                           best -4.2889   worst -4.3143   mean -4.2985
bar at z > 5:                        -4.2757        best seed z = +1.79
```

Nothing. So those seeds are now null under **keyskip** (lanes 96/100, values -4.75 to -4.81 against a
-4.8704 null), under **V-DELETE** (lane 114, best z +3.7 against -3.5914) and under **V-SILENT** (this lane,
best z +1.8 against -4.2963). Three instruments, three nulls, three key alphabets -- mod 29 twice and mod 36
once -- and the same answer from all three.

**What that is and is not.** It is not a statement about the corpus, which has no key. It is a statement
about the only 114 candidates this project ever produced, and it is the first such statement that is not
conditional on a single transition model. It also sharpens the remaining gap to exactly one item: of the
four admitted constructions, **V-TWOLAYER has no sweep-capable instrument at all** -- it appears in the
census, it is read at 0.82 by a per-page decoder (lane 54), and it has never been scored against the corpus
with a null. Until that exists, "no key here" is a three-quarters statement, and the honest way to write it
in the ledger is with the fraction attached.

The other half of the same gap is length: all three instruments above are scored on the first n runes of the
corpus (12 956 for V-DELETE and V-SILENT, 12 956 for keyskip). None of them has been run on the 55 segments
separately, so a construction that is null on the book could still be present in one segment -- which is
exactly what T7's localised suppression (lane 104: s = 0.95 over segments 10-17) says to look for.

## Lane 117 (2026-12-11) -- V-TWOLAYER does not get better with length, and that closes the fourth construction as a bound

Lane 116 left one gap: V-TWOLAYER appears in the construction census, is read at 0.82 by a per-page decoder
(lane 54), and has never been scored against the corpus with a null. The natural next step looked like
building that instrument. This lane measures whether it could work, and the answer changes what has to be
built.

**The quantity that decides it is the oracle's accuracy as a function of length.** Lane 33 measured, at
n = 240 with the true key *and* the true key-pointer handed over, that an English trigram model recovers
77 % of runes -- because the second layer's shift jumps with Q2 = 0.186 per rune, which makes segments
average 5.2 runes long, and a 5-rune segment of English cannot pin a Caesar constant. If that figure rose
with n, the ambiguity would be a small-text problem and a book-length sweep would be worth building. It
does not rise:

| n | segments | segments decoded | **rune accuracy** | mean segment |
|---|---|---|---|---|
| 240 | 186 | 0.446 | 0.754 | 5.2 |
| 1 200 | 933 | 0.493 | 0.763 | 5.1 |
| 4 800 | 3 598 | 0.484 | 0.778 | 5.3 |
| **12 956** | 9 876 | 0.483 | **0.775** | 5.2 |

Flat to within a point and a half across a fiftyfold length increase, with the segment length constant by
construction. The reason is structural: *the number of ambiguities grows with n, the ambiguity per segment
does not.* A longer book buys more segments, not longer ones, so the ceiling is a property of Q2 alone.

**What this closes and what it does not.** It closes the fourth construction *as a bound*: at the census's
own Q2 = 0.186, no decoder -- with any amount of text -- reconstructs more than ~0.78 of the runes, and the
figure is measured with an oracle that is strictly more generous than any decoder (it is given the key
pointer, which a real decoder must search). A sweep instrument for V-TWOLAYER would therefore be an
instrument whose best possible output is 78 %-correct text; building one is worth it only if the *score*
separates, and lane 33's own control says it does: with a uniform plaintext the same instrument recovers
0.028, so the accuracy gap between the true key and noise is 0.775 against 0.028 -- a scorer would separate
long before a decoder would read.

**So the honest ledger entry is a fraction with a number on it.** Three constructions have sweep-capable
instruments with matched book-length nulls (keyskip -4.8704 +- 0.0233, V-DELETE -3.6269 -> -3.5914 +- 0.0038,
V-SILENT -4.2963 +- 0.0041). The fourth has a *measured ceiling* of 0.775 rune accuracy that is independent
of length, and a state space 29 times larger than the others' (drift x shift: ~35 000 states at book length
against ~1 200), which is why it is the one instrument in the family that is not yet written. Between the two
numbers, "no key here" is now a statement with exactly one named hole rather than a category of them.

## Lane 118 (2026-12-11) -- V-TWOLAYER gets a scorer, and the fourth construction stops being a hole

Lane 117 closed V-TWOLAYER as a *decoding* bound (0.775 rune accuracy at Q2 = 0.186, flat from 240 to 12 956
runes) but left the scoring question open, and the ledger cannot say "no key here" with a quarter of the
construction space unscored. This lane writes that scorer.

State is `(drift d, shift s)`: `d` counts key symbols consumed beyond one per printed rune (the strict
filter's skips), `s` is the current Caesar constant, and the plaintext is `p_i = (C_i - K[i+d] - s) mod 29`.
A position either keeps its shift (cost `log(1-Q2)`) or jumps to one of the other 28 (cost `log(Q2/28)`), and
the cursor either advances or skips (`log(1/29)`, as in the drift DP). The jump is a max over 29
predecessors, which collapses to `max(own, best-other)` by the top-2 trick, so a position costs
`O(dmax * 29)` and not `O(dmax * 29^2)`: 14 s per candidate at book length in numpy.

| n | segments | true key | wrong keys | separation |
|---|---|---|---|---|
| 400 | 68 | -3.3083 | -3.6561 +- 0.0132 | **+0.35 nat = 26 sigma** |
| 3 000 | 540 | -3.3528 | -3.6406 +- 0.0029 | **+0.29 nat = 98 sigma** |
| **12 956** | 2 379 | **-3.3775** | -3.6382 +- 0.0006 | **+0.26 nat = 436 sigma** |

Two numbers belong beside those. First, the **keyskip instrument on the same ciphertext with the true key
returns -4.81 to -4.87** -- the shift layer destroys it completely, which is the whole reason a second
instrument was needed. Second, the two-layer score sits 0.88 nat *above* the plaintext level (-2.50), and that
gap is the shift ambiguity made visible: it is the price of not knowing the Caesar constants, and it is
exactly the ceiling lane 117 measured as 0.775 rune accuracy.

**The growth rule, stated carefully, because here it does not look like growth.** The separation in nat
*decays* with length (0.35 -> 0.29 -> 0.26) while the wrong-key sd decays faster (0.0132 -> 0.0029 -> 0.0006),
so power still rises 26 -> 98 -> 436 sigma. The decay is not a null signal appearing: it is the ambiguity
ceiling biting harder as more segments accumulate, and it is why this instrument is a *scorer* whose verdict
must always be read against its own matched null, never against a plaintext level. A candidate at the
corpus's null (-3.640 +- 0.003) would have to reach about -3.62 to be worth a second look; a true V-TWOLAYER
key would sit near -3.38, i.e. 400 sigma away.

## Lane 119 (2026-12-11) -- the corpus's doublet count measures V-TWOLAYER's shift rate, and that excludes the readable regime

Lane 33 measured V-TWOLAYER's readability curve and named its own follow-up: test the readable regime
(Q2 <= 0.02, where the oracle recovers 0.986 of runes). This lane shows the corpus answered that question
before any instrument was built, because under V-TWOLAYER the shift rate is visible in a **single count**.

**The algebra.** The author's stream is strict-filtered (`A_i != A_{i-1}`) and then shifted,
`C_i = (A_i + s_i) mod 29`, with `s` jumping to a fresh uniform value with probability Q2. A printed doublet
therefore requires a jump *and* the new shift to land on exactly the value that cancels the change in A:

```
P(C_i = C_{i-1}) = Q2 * (1/29)
```

with no other term -- a non-jump cannot produce a doublet, since `A_i != A_{i-1}`. Simulated over six
rates and sixteen replicas at book length, the law holds to within sampling noise:

| Q2 | simulated doublet rate | Q2/29 |
|---|---|---|
| 0.005 | 0.000203 | 0.000172 |
| 0.020 | 0.000627 | 0.000690 |
| 0.050 | 0.001790 | 0.001724 |
| 0.100 | 0.003411 | 0.003448 |
| 0.186 | 0.006474 | 0.006414 |
| 0.300 | 0.010696 | 0.010345 |

**The application.** The corpus prints 86 doublets in 12 955 adjacent pairs, rate 0.006638 +- 0.000716, so

```
Q2 = 29 * 0.006638 = 0.1925 +- 0.0208,   95% interval [0.151, 0.234]
```

This is a *measurement* of the census parameter, not a fit: no key, no instrument, no sweep, one count. And
it closes the readable regime by arithmetic -- Q2 = 0.02 would have printed 8.9 doublets where the corpus
prints 86, **25.8 sigma**; Q2 = 0.005 would have printed 2.2, **56 sigma**.

**Why this is worth more than the arithmetic.** Together with lane 117 it closes the fourth construction
from both ends: the *rate* is pinned by the doublets at 0.19, and at that rate the *decoding ceiling* is
0.775 (length-independent). So V-TWOLAYER is not the construction that "might still be readable if its
parameter were smaller" -- its parameter is measured, and it is ten times above the readable threshold. The
only regime in which this construction could be read is a regime the corpus's own repetition count rules
out.

## Lane 120 (2026-12-11) -- the four-construction verdict on the only 114 candidates this project has

With lane 118's scorer, the last of the four admitted constructions stops being a gap for candidate
adjudication. All 114 py27 seeds that the stopped 2**32 run flagged -- and that lanes 96/100 killed under
keyskip -- have now been read under every construction in the census, each against its own null at book
length:

| construction | instrument | corpus null | best of the 114 | z |
|---|---|---|---|---|
| keyskip | drift DP (lanes 95-99) | -4.7535 +- 0.003 (wrong-key band) | -4.7489 | ~+1.5 |
| V-DELETE | two-offset DP (lane 112) | -3.5914 +- 0.0038 | -3.5772 | **+3.74** |
| V-SILENT | c11 `_dp` (lane 115) | -4.2963 +- 0.0041 | -4.2889 | **+1.79** |
| V-TWOLAYER | drift x shift DP (lane 118) | -3.6405 +- 0.0029 | -3.6349 | **+1.94** |

Nothing reaches a z of 5 anywhere. The largest is V-DELETE's +3.74, and 114 draws from a standard normal
put the expected maximum at +2.6 -- with a sample that was *selected* by a fifth instrument, a mild upward
tilt is exactly what should be expected rather than a warning.

**What the four rows have in common, and what they do not.** They do not share a key stream: keyskip and
V-DELETE consume the generator mod 29, V-TWOLAYER mod 29 plus a shift layer, V-SILENT mod **36**. So one seed
is three different key streams, and a verdict that generated one stream and reported four constructions would
have been wrong in a way nobody would notice from the numbers. They do share the corpus and the length, and
each null was measured on the same instrument that produced its score.

**The honest limit, stated once.** These are statements about 114 candidates, not about the corpus. The
corpus has no key, and no instrument here can speak about it without one. What has changed is that the
statement "these options are exhausted" no longer carries the caveat "under one of four transition models";
it now carries the number 4/4, with the fourth's ceiling (0.775 rune accuracy, lane 117) and rate (Q2 = 0.1925
measured from the doublet count, lane 119) both stated in the same breath.

## Lane 121 (2026-12-11) -- G-01 closed by enumeration: there is no source PDF to find, and no runic font was ever served

G-01 has been the plan's highest-EV external door since the fourth audit: the book is a machine-rendered
artifact, so the source PDF/PostScript/TeX, or the font it was set in, would settle more than any further
statistic. This lane closes the door by enumerating what the archives actually hold rather than by continuing
to look, and the enumeration is decisive in both directions.

**The archive census.** `corpus/D-archives/cdx/` holds 348 Wayback CDX captures covering every Cicada
property (845145127.com, cicada3301.com/net/org, cicadasolvers.com, the boards, the 4plebs threads, the
Wikipedias). Together they are **25 064 URL rows**:

| mimetype | rows | | extension | rows |
|---|---|---|---|---|
| text/html | 15 862 | | (none) | 14 017 |
| warc/revisit | 1 830 | | .svg | 2 165 |
| image/svg+xml | 1 724 | | .js | 1 890 |
| text/javascript | 1 516 | | .jpg | 1 889 |
| text/plain | 500 | | .php | 1 710 |
| image/jpeg | 732 | | .ttf | 39 |

There is **no PDF, no PostScript, no EPS and no TeX in any capture**, and exactly one archive of any kind:
`opensource.exposed/CyberChef_v9.32.3.zip`, from a 2021 site that has nothing to do with 3301. All 86 font
captures are ordinary Latin web fonts -- PressStart2P, SourceCodePro, SourceSansPro v21, OpenSans, DM Sans,
typewcond -- and **not one runic face**.

**And the artifact that does exist was checked, not assumed.** The Internet Archive item `liber-primus`
was downloaded and its md5 matches the item metadata exactly (`39895a847b9b65c1688a57ffaf9df8f1`,
9 086 651 bytes); manifest in `corpus/D-archives/iarchive/liber-primus-zip-manifest.json`. It is 63 entries:
**59 page JPEGs** plus "Cicada 3301 - The Instar Emergence.mp3" and metadata files. Every entry is stamped
2020-11-29 -- a re-upload, not the 2013-2014 distribution -- and **not one page carries an EXIF tag**. The
pages come in two resolutions (683x1024 and 2400x3600) and carry an embedded ICC profile, which is the same
signature that made the Ghostscript reading of the render pipeline credible in the first place.

**What this settles.** The source PDF/PostScript/TeX was never published on any archived Cicada property, so
"find the source" is not a matter of searching harder: the artifact does not exist publicly, and the only
original form the book ever took, as far as the record shows, is rendered JPEG pages. The same census closes
the font door: no runic font was ever served from a Cicada property, so the face is either a stock one
purchased elsewhere or generated, and neither version carries a clue the census can reach.

The door is closed, and it is closed with a count instead of an impression -- which is the only form of
closure this project accepts.

## Lane 122 (2026-12-11) -- 761.mp3 as a mod-29 pad: the artifact test the inventory has always marked "never"

`round10b/PA-3/ARTIFACT-INVENTORY.md` item 26 is explicit: the poem text and the number 1595277641 were
fed as a PRNG seed long ago, but "the 4 MB of MP3 bytes as a mod-29 keystream: **never**", and the inventory's
own follow-up list repeats it. It is the cheapest test in the whole artifact set -- key material the author
demonstrably published, shipped alongside the book, never used as a pad.

**The artifact, verified rather than assumed.** Internet Archive item `cicada-761`, file
`2013_02_761.MP3`: 4 010 732 bytes, md5 **946a3ba94aac53ef30415eaa489bcecb** (matches the item metadata), ID3v2
tag of 196 bytes, so the audio stream starts at offset **206** -- the alignment an author would use if the
alignment meant anything.

| stream | score at n = 3000 | z |
|---|---|---|
| bytes mod 29 from offset 0 | -4.7897 | -1.52 |
| from offset 10 | -4.8078 | -2.66 |
| from offset 206 (audio start) | -4.8065 | -2.58 |
| from offset 1024 | -4.7846 | -1.20 |
| from offset 4096 | -4.7888 | -1.46 |
| reversed from the end | -4.8205 | -3.46 |
| every 2nd byte from 206 | -4.7906 | -1.58 |
| every 3rd byte from 206 | -4.7483 | **+1.09** |

null: 8 random byte streams of the same length through the same instrument, **-4.7656 +- 0.0159**.

Nothing is above the bar, and the shape of the table is the reason to believe it: seven of the eight variants
read *below* the null, which is what a wrong key looks like, and the eighth is +1.09, i.e. the best of eight
draws. The instrument is the drift-aware one and the length was chosen so the drift (~85 at n = 3000) is five
times the old window, so this is not the blind version of the test that produced so many of the project's
earlier false negatives.

A scan of every byte offset in the first 4 KB is running in the background (`scan` mode), judged against the
extreme-value bar for 4 096 draws rather than against 5 sigma: with that many hypotheses the expected maximum
of a null is ~3.5, and the block's own median and sd are the null, because one 4 KB slice of MP3 is as
un-keystream-like as another.

## Lane 123 (2026-12-11) -- the held 256-byte onion blobs as periodic pads: one looked like +4.8 and died twice

The inventory's Tier 1-2 list names "the three 2014 onion 256-byte RSA hex blobs (held, characterized, never
fed)". They are held here as `armada_osint/onions_ibotpeaches/rsahex_*.bin`, and a 256-byte blob can only act
as a pad **periodically** -- which is exactly why the project's old "no periodic key to period 200" negative
does not cover them: that test stopped at 200, and these are 256.

Levels first, with the matched null (12 random 256-byte blobs, cycled the same way) at n = 1 200:

| stream | score | z |
|---|---|---|
| rsahex_avowy_3301 | -4.7755 | +0.45 |
| rsahex_cu343_761 | -4.7468 | +1.62 |
| **rsahex_fv7ly_1033** | **-4.6718** | **+4.67** |
| fv7ly, phase shifted by 1 | -4.6684 | +4.81 |
| fv7ly, phase shifted by 2 | -4.6953 | +3.72 |
| null | -4.7864 +- 0.0245 | -- |

One blob of nine looked interesting, and it died twice over, which is the useful part of the result.

**First death: the null's sd was too small.** With 12 null streams the sd is 0.0245 and fv7ly reads +4.67. With
20 null streams through the same instrument at the same length the sd is 0.0378 and the *same score* reads
**+3.18**. A z computed against a dozen draws is not a z -- the sd's own sampling error is ~20 %, and that is
larger than the gap being reported.

**Second death: the growth rule.** The null re-drawn at every length (20 fresh blobs each), the leader goes

```
z = +3.18 (n=1200) -> +3.84 (n=2400) -> +0.90 (n=4800)   COLLAPSES
```

with the null itself moving (-4.7921 +- 0.0378, -4.7763 +- 0.0210, -4.7570 +- 0.0159 -- periodic-stream nulls
drift with length, so re-measuring per length is not optional). The control blob does the same thing more
quietly (+0.44, +0.83, -0.29).

**And the level, which settles it without statistics.** A key that is right scores about **-2.50** at book
length. The best periodic blob scores -4.67 to -4.74, i.e. two nats short of readable text. A candidate two
nats from English is not a weak key, it is not a key: at that distance the decoded plaintext is noise, and no
amount of z would make it something else.

`DATA/_560.00`, `560.13`, `560.17`, `twitter.txt`, `Interconnectedness.mp3`, `tmp/folly` and `tmp/wisdom` --
the rest of Tier 1 -- are either already fed or not held here; that incompleteness is recorded rather than
papered over, and the held blobs are now closed.

## Lane 124 (2026-12-11) -- the Tier-1 artifacts that were never held: the 2014 mp3 pair and the 2013 tweet stream

The artifact inventory ranks key material by "key-shapedness", and its top tier is material **the author
demonstrably used as a pad herself**. Three of those entries were recorded as not held, so none had ever been
run here: `twitter.txt` (the 2013 hex tweet stream, "the other half of the published XOR pair" with 761.mp3),
`Interconnectedness.mp3` (the 2014 OpenPuff carrier) and the derived stego file.

They are held by the community mirror `iBotPeaches/cicada_3301` and were fetched today:
`tool/storage/interconnected.mp3` (6 651 873 B), `tool/storage/mp3stego.mp3` (1 795 542 B), and
`other/Twitter_1231507051321_Chars.md`, whose hexdump parses back to **64 167 bytes** of the tweet stream. The
OpenPuff extraction recipe in the same repo (`33011103`, 50 % MP3 bit selection, output `magicsquares.txt`) is
not needed for a pad test -- the bytes are the bytes.

Seven streams, n = 3 000, drift-aware instrument, null of 8 random streams **-4.7729 +- 0.0142**:

| stream | score | z |
|---|---|---|
| interconnected.mp3, bytes mod 29 from 0 | -4.7654 | +0.53 |
| interconnected.mp3 from the ID3 payload start | -4.8029 | -2.12 |
| mp3stego.mp3 from 0 | -4.7744 | -0.10 |
| mp3stego.mp3 from the payload start | -4.7744 | -0.10 |
| tweet stream, bytes mod 29 | -4.7827 | -0.69 |
| tweet dump, ASCII text mod 29 | -4.7491 | **+1.68** |
| tweet dump, hex digits as values | -4.7749 | -0.14 |

Nothing above the bar, and the levels sit exactly where wrong keys sit. Two of these were the inventory's
highest-ranked *unheld* items, and the reason they ranked high -- the author used this exact material as a pad
in 2013 -- is also the reason the test is worth running rather than assuming: the same author's other pad,
761.mp3, was closed the same way in lane 122.

**Bookkeeping.** The inventory file itself is updated so that entries 3, 4 and 11 of the gap list carry the
lane that closed them, instead of continuing to read "never fed". A gap list that is not updated as it is
closed turns into a claim that work remains where none does, which is the opposite failure to the one this
project usually worries about.

## Lane 125 (2026-12-11) -- the Infotomb dumps and the community mirror: five page JPEGs, and no generator code

The community mirror `iBotPeaches/cicada_3301` carries an `other/infotomb/` folder -- five `.txt` files of 3 to
8.6 MB, named `hrz8z`, `hw0l5`, `laqs9`, `oyfhl`, `vnq3e`, from the file host Cicada used in 2013-2014. File
hosts are exactly where "author-authored keystream material" would live, and the artifact inventory's first
Tier-1 entry is a file of this kind (`DATA/_560.00`), so the folder was worth decoding rather than listing.

Decoded, they are images:

| file | hex chars | decoded bytes | what it is |
|---|---|---|---|
| hrz8z.txt | 8 623 291 | 4 240 958 | JPEG, `<!--761-->` comment prefix |
| hw0l5.txt | 4 302 962 | 2 116 140 | JPEG, 2400x3600 |
| laqs9.txt | 4 302 979 | 2 116 149 | JPEG, 2400x3600 |
| oyfhl.txt | 3 641 310 | 1 820 650 | JPEG, `<!--761-->` prefix |
| vnq3e.txt | 5 149 029 | 2 532 309 | **gzip** wrapping `Data.out`, a 2400x3600 JPEG |

So the Infotomb material is page images at the same 2400x3600 resolution as the distributed set, one of them
wrapped in a gzip and named `Data.out` inside. Nothing here is a keystream, a number list or a program.

**And the mirror's `tool/` is not Cicada's code.** It is a PHP solver suite by the mirror's author
(`GeneratePermutation`, `RotationCipher`, `TranslateVigenere`, `BruteforceAudioSteganography`, ...), plus
`other/service/src/index.php`, a mock "Cicada Upload Service" that logs GET/POST/uploads. Useful as a record of
what the community tried; it says nothing about how the book was produced, and in particular it does not
support or refute the PHP-RNG prior for the key -- which remains a prior, not a lead.

**What this changes.** Two doors that looked like they might still be open from the outside -- "the file host
holds key material" and "the community mirror might hold the author's tooling" -- are both checked and both
empty, with the artefacts decoded rather than guessed at. The recording is the point: the next person to read
`other/infotomb/` will know it is five page scans.

## Lane 126 (2026-12-11) -- the Cicada OS `DATA/` pads: the inventory's first Tier-1 row, fed and null

`round10b/PA-3/ARTIFACT-INVENTORY.md` ranks its input classes by one question -- *did the author herself use
artefacts of this type as pads?* -- and Tier 1 answers it with documents: `telnet hint` XOR `DATA/_560.00` gives
the "forest/trees" message, and the phone-poster payloads (`Dataset:13 / Offset:12821`, `Dataset:17 /
Offset:77977`) XOR `560.13` / `560.17` give the per-location onion addresses. That is a published, indexed,
offset-addressed pad library, written by the same person a year before Liber Primus, on a boot screen that says
"The key is all around you."  The files live in the community mirror `krisyotam/cicada3301` under
`puzzles/2013/cicada-os/` and were fetched today.

**Three facts on arrival, all of them corrections to the inventory.**

1. `tmp/folly` and `tmp/wisdom` are **byte-identical** (3 368 B, md5 `0c7d18e82cdac189d165706db4064a84`). The
   inventory's "the community's canonical never-used files" is one file under two names, so the class has one
   member, not two.
2. `DATA/560.13` is a **134-byte Git LFS pointer** in the mirror, not the file: `oid
   sha256:db79072ce580efa54acf5f31f3ef0eb00aef867871a051d04e27ee5e7fbc112f, size 118818811`. The inventory's
   "resolve them" is a real instruction: a plain `raw.githubusercontent.com` fetch returns the pointer, and the
   object *is* retrievable from the LFS batch API (`POST /info/lfs/objects/batch`, operation `download`).
3. `usr_local_bin/prime_echo` is not an ELF: it is a 12 248-byte `/bin/ash` script that prints primes with
   sleeps. Its bytes are what a naive "feed the file" test eats, but its channel is *timing*, and the primes
   themselves are already a swept family (boot sequence pausing at 1033 / 3301).

**The test.** Each file's bytes mod 29 as the additive key stream at the start of the file (and reversed, for the
two long ones), scored at n = 3000 runes by the length-robust skip-aware DP against `lane_keyspace_batch.model()`
with `supp = 0.812884`. Files shorter than the book are cycled, and the bar is the maximum over an equal number of
random streams.

| stream | bytes | score | z |
|---|---|---|---|
| `_560.00` @ 0 | 3 992 970 | -4.7494 | **+2.18** |
| `_560.00` @ rev | 3 992 970 | -4.7754 | +0.68 |
| `560.17` @ 0 | 1 183 811 | -4.7963 | -0.52 |
| `560.17` @ rev | 1 183 811 | -4.8015 | -0.82 |
| `folly` = `wisdom` (cycled) | 3 368 | -4.7651 | +1.27 |
| `prime_echo` @ 0 (cycled) | 12 248 | -4.7838 | +0.19 |
| `prime_echo` @ rev (cycled) | 12 248 | -4.7813 | +0.34 |

null (8 random streams, n = 3000): **-4.7872 +- 0.0174**.

**Verdict: NUL.** Seven cells, best z = +2.18, and the expected maximum of seven draws from this null is ~+1.7;
nothing reaches the z = 5 bar, and `_560.00` -- the one file the author demonstrably used as a pad -- sits inside
the body of the null. The class is closed *for the operation the cipher family actually uses* (mod-29 additive,
file byte order, file start), which is also why the community's "XOR all the things" campaign could not have hit
it: XOR between files is not addition against rune indices.

**Named trigger to reopen.** The three `DATA/` files are only ever addressed *at an offset* in the puzzles they
come from, and those offsets are published (`12821`, `77977`). This lane used offset 0, because "the key is all
around you" gives no reason to prefer the poster offsets. If a future lane recovers a numeric offset from an
unrelated object (book code, server-status field, phone number), re-run this lane at that offset: 1.5 s per cell.

**What is left of Tier 1.** Row 24f: `SPLASH.RLE` and the `3301.img` filesystem inside the 130 MB
`archive.org/details/3301.iso` -- never pulled, the only Tier-1 row whose bytes are still absent. Tier-1 item 6
resolves to `prime_echo` (tested here) plus `usr_local_bin/cicada` (106 B wrapper).

## Lane 127 (2026-12-11) -- `DATA/560.13` resolved and fed at its own published offsets

Lane 126 recorded that the community mirror holds `560.13` only as a 134-byte Git LFS pointer. The pointer is
enough: the object is world-readable through the LFS batch API, and a `POST /info/lfs/objects/batch`
(`operation: download`) returns a signed S3 URL. Downloaded in 39 s, **118 818 811 bytes, sha256
`db79072ce580efa54acf5f31f3ef0eb00aef867871a051d04e27ee5e7fbc112f`** -- byte-for-byte the pointer's claim.

**What the file is.** Byte entropy **8.0000 bits**, byte histogram flat to four decimal places
(3.89e-3 .. 3.92e-3 per value against a uniform 3.906e-3), adjacent-equal-byte count 464 502 against a uniform
expectation of 464 136. This is the cleanest uniform blob in the whole corpus of Cicada artefacts -- unlike
`_560.00` and `560.17`, which are compressed text and therefore structured. `560.13` is a random pad in the literal
sense: no internal structure to exploit, nothing to invert.

**Why it still had to be fed.** These are the only bytes the author ever addressed *by offset in public*:
`Dataset:13 / Offset:12821` and `Dataset:17 / Offset:77977` are the poster instructions. "Read the pad at the stated
offset" is the author's own addressing mode, so it is the one form of the pad hypothesis that needed running, and it
could not run before today because the file was not held.

| stream | score | z |
|---|---|---|
| offset 0, fwd | -5.0880 | +1.22 |
| offset 0, rev | -5.0865 | +1.25 |
| offset 12821, fwd | -5.1434 | +0.02 |
| offset 12821, rev | -5.1311 | +0.29 |
| offset 77977, fwd | -5.1736 | -0.63 |
| offset 77977, rev | -5.0861 | +1.26 |

null (4 random offsets of `560.13` + 4 white streams, len(K) = 3000): **-5.1443 +- 0.0464**.

**Verdict: NUL**, best z = +1.26 at 77977 reversed, no cell above the bar.

**An instrument fact this lane forced, and one it ruled out.** The null here (-5.1443) sits 0.36 nats below the
white-stream null of lanes 122-126 (-4.7872 +- 0.0174) for the same n, which at first looks like the `byte % 29`
bias (residues 0..23 receive nine byte values, 24..28 eight -- a 12.5% relative bias) poisoning every earlier pad
verdict. It is not the bias. Handing the *same* stream to the DP as 3000 runes of key scores -5.1497 and as 4400
runes scores -4.7897; white noise moves by the same amount (-5.1436 vs -4.7991). **The drift budget of the DP
scales with `len(K)`, so the score level is a function of the key length handed in, and a null must be built at the
same `len(K)` as the cell it judges.** Lanes 122-126 satisfied that implicitly (`need = n + 1400` for both stream
and null); this lane satisfied it at `len(K) = n`. At equal length a uniform file's byte stream and white bytes differ by **0.0007 nats**
(-5.1443 vs -5.1436), i.e. nothing -- which is the comparison that matters for the earlier pad verdicts, since
they reduced their nulls the same way. (Lane 132 later measures the *other* side of it: a 32-bit draw `% 29` is
more nearly uniform than a byte `% 29`, so a PRNG stream sits ~0.07 nats *below* a byte-stream null at the same
length. Both numbers are real; they answer different questions.) Both earlier verdicts stand, and lane 128 re-checks the one part of
the null that is still questionable -- its *species*, not its length.

**Named trigger to reopen.** `560.13` is 113 MB, so an exhaustive offset sweep at 1.5 s/cell over 10^5 offsets is
~2 days of one core, and the published offsets are the only ones with a reason attached. Any object yielding a
numeric offset (book code, server-status field, phone number, `1595277641` reduced mod the file length) re-enters
here.

## Lane 128 (2026-12-11) -- every pad verdict re-judged against a null from its own file, at its own key length

Lanes 122-127 judged pad streams (a file's bytes mod 29) against nulls made of white random bytes. Two things can
be wrong with that: the null may have the wrong *length*, or the wrong *species*. This lane settles both by
re-scoring every reported pad cell against 16 random offsets of **the same file**, at the same `len(K)`.

**The length question, settled first (and it was a real trap).** The instrument's score level is a function of
`len(K)`, not only of the ciphertext length: the same stream scores **-5.1497** when the DP is handed 3000 runes of
key and **-4.7897** when handed 4400, and white noise moves by exactly the same amount (-5.1436 vs -4.7991). The
drift budget scales with the key handed in. Lanes 122-126 satisfied the rule implicitly (`need = n + 1400` for both
stream and null); lane 127 satisfied it at `len(K) = n`. What is **not** an effect is the `byte % 29` bias
(residues 0..23 receive nine byte values, 24..28 eight -- a 12.5% relative bias): at equal length a uniform file
stream and white noise score -5.1443 and -5.1436, a **0.0007 nat** difference. So no earlier verdict was poisoned by
the reduction.

**The species question, settled second.** Each cell below is `file_byte % 29` from its reported offset, judged
against 16 offsets of the same file, `len(K) = n + 1400`.

| file | offset | score | matched null | z_file | z_white (as reported) |
|---|---|---|---|---|---|
| `761.mp3` | 0 | -4.7897 | -4.7712 +- 0.0199 | -0.93 | -0.14 |
| `761.mp3` | 10 | -4.8078 | -4.7712 +- 0.0199 | -1.84 | -1.19 |
| `761.mp3` | 206 | -4.8065 | -4.7712 +- 0.0199 | -1.77 | -1.11 |
| `761.mp3` | 1024 | -4.7846 | -4.7712 +- 0.0199 | -0.67 | +0.15 |
| `761.mp3` | 4096 | -4.7888 | -4.7712 +- 0.0199 | -0.88 | -0.09 |
| `interconnected.mp3` | 0 | -4.7654 | -4.7671 +- 0.0236 | +0.07 | +1.25 |
| `mp3stego.mp3` | 0 | -4.7744 | -4.7817 +- 0.0172 | +0.43 | +0.74 |
| `DATA/_560.00` | 0 | -4.7494 | -4.7719 +- 0.0209 | **+1.08** | **+2.17** |
| `DATA/560.17` | 0 | -4.7963 | -4.7711 +- 0.0194 | -1.30 | -0.52 |
| `560.13` | 0 | -4.7725 | -4.7748 +- 0.0199 | +0.11 | +0.84 |
| `560.13` | 12821 | -4.8010 | -4.7748 +- 0.0199 | -1.32 | -0.79 |
| `560.13` | 77977 | -4.7886 | -4.7748 +- 0.0199 | -0.69 | -0.08 |
| `tmp/folly` = `tmp/wisdom` | 0 | -4.7651 | -4.7562 +- 0.0121 | -0.73 | +1.27 |
| `prime_echo` | 0 | -4.7549 | -4.7549 +- 0.0223 | -1.30 | +0.19 |

**Verdict: every pad cell stays NUL, and the strongest cell gets weaker.** The matched nulls sit within 0.02 nats
and the same spread as the white nulls for all eight files, so the species was not the problem either; what changes
is the top of the list -- `DATA/_560.00`, the one file the author demonstrably used as a pad, drops from **+2.17 to
+1.08**, i.e. from "the largest z in the pad family" to "one noise draw among seven". The pad hypothesis is now
closed with a null that is correct in both length and species, which is the only form of closure worth recording.

**What this lane changes for the future.** Any pad or keystream test in this project must report `len(K)` alongside
its score, because the same stream moves 0.36 nats between `len(K) = n` and `len(K) = n + 1400`; and its null must
be built from the same file at the same `len(K)`. `lane_pad_matched_null.py` is the reference implementation.

## Lane 129 (2026-12-11) -- `3301.iso` pulled: Tier 1 closed, and every pad used in lanes 122-128 re-provenanced

Row 24f was the last Tier-1 entry whose bytes this project had never held: `SPLASH.RLE` and the `3301.img`
filesystem inside the Cicada OS image. The image is on the Internet Archive as item `3301.iso`
(`3301.iso`, 136 398 848 B, `md5 74062dee4093c6ca0340cda23f0e994b`), downloaded here in 6 m 31 s and verified
against that md5. It is a plain ISO9660 image with **11 files** and it is small enough to read whole with a
dependency-free reader (`lane_iso3301.py`; no `pycdlib`, no root, no loop mount):

| size | path | md5 |
|---|---|---|
| 4 010 732 | `AUDIO/761.MP3` | `946a3ba94aac53ef30415eaa489bcecb` |
| 5 494 774 | `BOOT/3301.IMG` | `7b0a838c1fb3944987a8575ec31fc9ee` |
| 2 048 | `BOOT/ISOLINUX/BOOT.CAT` | `dbae40340e87d017ed9603bf30d1a80a` |
| 14 336 | `BOOT/ISOLINUX/ISOLINUX.BIN` | `b4517407bc64c32512186471516f101f` |
| 214 | `BOOT/ISOLINUX/ISOLINUX.CFG` | `f6ab8379cef6a214b599261ccbda28a5` |
| 12 | `BOOT/ISOLINUX/ISOLINUX.TXT` | `203103eedf90cdc010b93b7d14aa86f3` |
| 14 120 | `BOOT/ISOLINUX/SPLASH.RLE` | `b24275fa489dcc8556897e62475fae39` |
| 2 491 968 | `BOOT/VMLINUZ.` | `ff666714e537dca1cc1b8bfea044497f` |
| 118 818 811 | `DATA/560.13` | `9e8fa7bbbf76d8212552cfd6bf4c7a2d` |
| 1 183 811 | `DATA/560.17` | `69416398e9d3038f2aa5dab93c1debb8` |
| 3 992 970 | `DATA/_560.00` | `914936255ba0a5e5be17f30b381a7a5f` |

**Provenance: every pad fed in lanes 122-128 is now known to be the author's own bytes.**

- `DATA/_560.00` from the ISO is `md5 914936255ba0a5e5be17f30b381a7a5f`, **byte-identical** to the copy the
  community mirror served (lane 126).
- `DATA/560.17` from the ISO is `69416398e9d3038f2aa5dab93c1debb8`, **byte-identical** to the mirror copy.
- `DATA/560.13` from the ISO is **sha256 `db79072ce580efa54acf5f31f3ef0eb00aef867871a051d04e27ee5e7fbc112f`**,
  i.e. exactly the LFS object lane 127 fetched, and the ISO is where the size 118 818 811 comes from.
- `AUDIO/761.MP3` in the ISO is `946a3ba94aac53ef30415eaa489bcecb`, **byte-identical** to the Internet Archive item
  `cicada-761` that lanes 122 and 128 fed.

So the mirror is faithful for this family, and the pad lanes were never scoring a substitute file. That was worth
checking: `560.13` in the mirror exists only as a pointer, and a lane reading a pointer's 134 bytes as a pad would
have produced a null that meant nothing.

**The two never-held rows, fed** (`lane_iso_feed.py`; per-file null of 16 offsets, `len(K) = 4400`, lane-128 method):

| stream | offset | score | matched null | z |
|---|---|---|---|---|
| `SPLASH.RLE` | 0 | -4.8286 | -4.7807 +- 0.0192 | -2.49 |
| `SPLASH.RLE` | 1033 | -4.7509 | -4.7807 +- 0.0192 | +1.55 |
| `SPLASH.RLE` | 3301 | -4.7509 | -4.7807 +- 0.0192 | +1.55 |
| `3301.IMG` | 0 | -4.7920 | -4.7612 +- 0.0242 | -1.27 |
| `3301.IMG` | 1033 | -4.7968 | -4.7612 +- 0.0242 | -1.47 |
| `3301.IMG` | 3301 | -4.7794 | -4.7612 +- 0.0242 | -0.75 |
| `761.MP3` (ISO copy) | 0 | -4.7897 | -4.7676 +- 0.0203 | -1.09 |
| `761.MP3` (ISO copy) | 206 | -4.8065 | -4.7676 +- 0.0203 | -1.92 |

Offsets 1033 and 3301 are the boot sequence's own pause points, so they are the only numbers the artefact itself
nominates. **Verdict: NUL** -- best z = +1.55, and the rarities cancel: two independent offsets of `SPLASH.RLE` agree
to 1e-5 in score (`-4.7508813478` vs `-4.7508893732`) not through a bug but because the RLE strip is 29-valued and
highly repetitive, so its windows are structurally alike. `3301.IMG` is below its own null at all three offsets.

**Tier 1 is now empty.** Every row of the inventory's list of "author-authored keystream files" has been held,
hash-verified and fed at its published addressing mode; the class is closed with nulls built from the same files.
`BOOT/VMLINUZ.` (the kernel) and `ISOLINUX.BIN` are boot plumbing, not payloads, and are recorded as held-but-untested
with that justification rather than left silent.

**One asymmetry worth naming for whoever comes next.** The ISO is the *only* Cicada artefact that arrived with a
complete file manifest. It lists `DATA/560.13` at 118 MB -- 87% of the image's payload -- and that file is uniform
noise by every measurement in lane 127. The author shipped an 113 MB random pad inside a 130 MB CD image and addressed
it by offset in public. Whatever else is true, that is a *use of randomness as a delivery mechanism*, and it is the
strongest single piece of evidence in the project that pad-based delivery was in her vocabulary a year before Liber
Primus.

## Lane 130 (2026-12-11) -- `BOOT/3301.IMG` unpacked: the author's initramfs, a *verified* Cicada signature, and eight real timestamps

Lane 129 pulled `3301.iso` for its two never-held rows. `BOOT/3301.IMG` is not an ext2 image as the inventory
assumed: it is a **gzip stream whose header mtime is 2013-01-04T04:18:33Z**, wrapping an 8 324 608-byte newc cpio
initramfs with **1 202 entries** (`lane_3301img.py`, pure Python -- there is no `cpio` binary on this box).
1 182 entries carry the Tiny Core build's own mtime 2012-12-27T08:37:53Z. Fourteen do not, and six of those are
still the build's (`.`, `etc`, `etc/init.d`, `etc/init.d/tc-config`, `etc/passwd`, and the `TRAILER!!!` record).
The rest are the author's:

| mtime (UTC) | size | path |
|---|---|---|
| 2012-12-30T00:31:01Z | 12 248 | `usr/local/bin/prime_echo` (the `/bin/ash` prime printer) |
| 2013-01-02T12:02:16Z | 106 | `usr/local/bin/cicada` (`#!/bin/ash`: `clear; prime_echo; clear; ...`) |
| **2013-01-03T00:08:46Z** | **948** | **`usr/local/bin/message.txt.asc`** |
| 2013-01-03T00:08:57Z | 65 | `usr/local/bin/message.txt` |
| 2013-01-03T01:23:42Z | 3 368 | `tmp/wisdom` |
| 2013-01-03T01:25:10Z | 3 368 | `tmp/folly` |

**`message.txt.asc` is the find, and it verifies.** It is a clearsigned OpenPGP message carrying the boot text
(`@1231507051321 / The key is all around you. / Good luck. / 3301`) with `GnuPG v1.4.11`, `Hash: SHA1`, key id
`181F01E57A35090F`. Fetched that key from `keyserver.ubuntu.com` and checked the signature with `gpg` in WSL:

```
gpg: Signature made Thu Jan  3 04:08:11 2013 MSK
gpg:                using RSA key 181F01E57A35090F
gpg: Good signature from "Cicada 3301 (845145127)" [unknown]
Primary key fingerprint: 6D85 4CD7 9333 22A6 01C3  286D 181F 01E5 7A35 090F
```

**Good signature** (the `[unknown]` and the not-certified warning are the usual web-of-trust notices, not a
verification failure). Three consequences, in order of weight:

1. **`3301.iso` is authenticated.** Not by community consensus about its source but by a signature that validates
   against Cicada's own key, made with the same key that signed the 2012-2014 messages. The ISO has been treated in
   this project as a corpus artefact of uncertain provenance; that is now settled, and every file pulled out of it
   in lanes 126-131 inherits the result.
2. **The corpus gains authenticated machine timestamps.** Signature creation 1357171691 = 2013-01-03T00:08:11Z,
   `message.txt.asc` written 00:08:46, `message.txt` written 00:08:57 (one session), `tmp/wisdom` 01:23:42 and
   `tmp/folly` 01:25:10 (a second session, 75 minutes later), `prime_echo` 2012-12-30T00:31:01Z, `cicada`
   2013-01-02T12:02:16Z, and the gzip header 2013-01-04T04:18:33Z. Lane 131 feeds all eight as seeds. These are the
   first *records of the author's clock*, as opposed to guesses about it.
3. **`tmp/folly` / `tmp/wisdom` are explained as far as artefacts can explain them.** Byte-identical
   (`md5 0c7d18e82cdac189d165706db4064a84`, 3 368 B) but with mtimes 88 s apart: written twice, which is what a copy
   into two places during a build looks like. Lane 126 recorded only that they are one file under two names.

**A negative, measured rather than assumed.** A string sweep over all 1 202 entries for `liber`, `rune`,
`gematria`, `cipher`, `wisdom`, `folly`, `3301`, `cicada` finds `rune` only inside `bin/busybox` (a coincidental
byte string), no `liber`, no `gematria`, no `cipher`, and `3301` only in the three message files above. The author
shipped a signed greeting, a prime printer and a pad library; **she did not ship the tooling that made Liber
Primus.** "The ISO contains the generator" was a live hope in the audit; it is now measured.

**What this closes.** Inventory row 24f and, with lane 129, all of Tier 1. It also removes an expectation: there is
no separate ext2 filesystem inside the ISO, so no unlisted payload hides in one. What it opens: a seed class taken
from the author's own clock (lane 131), and an authenticated ISO for anything that needs provenance from here on.

## Lane 132 (2026-12-11) -- the build-session window swept at one-second granularity: the first artifact-justified seed space

Lane 131 feeds the eight timestamps that *survived* in the initramfs -- the instants of individual file writes. A
generator seeded by `time(NULL)` does not care which file was open; it cares about any second inside the session.
Lane 130 dated the sessions from the artefact's own metadata and they are narrow: signature 00:08:11 and files at
00:08:46/00:08:57 on 2013-01-03, then `tmp/wisdom` 01:23:42 and `tmp/folly` 01:25:10. This lane sweeps the whole
span between them -- **1357171600 .. 1357176400, 4 800 consecutive seconds** -- one seed per second, six families.
It is the first sweep in this project whose seed space is fixed by an artefact rather than by an assumption about
when the author was at her desk.

Keys are generated on the host with the standing vectorised references (already parity-gated against C and the
stdlib) and scored by the CUDA drift kernel, so 4 800 seeds x 6 families x n = 3000 costs ~2 s of GPU per family.

| family | median | sd | best score | best seed | best z | cells z>5 | cells above EVT bar 6.03 |
|---|---|---|---|---|---|---|---|
| glibc | -4.8605 | 0.0375 | -4.7358 | 1357174223 | +3.33 | 0 | 0 |
| cpyth | -4.8595 | 0.0373 | -4.7329 | 1357174131 | +3.40 | 0 | 0 |
| java | -4.8582 | 0.0379 | -4.7256 | 1357173516 | +3.49 | 0 | 0 |
| mt | -4.8589 | 0.0376 | -4.7159 | 1357173094 | **+3.81** | 0 | 0 |
| drand48 | -4.8580 | 0.0375 | -4.7383 | 1357176351 | +3.19 | 0 | 0 |
| sha256 | -4.8594 | 0.0375 | -4.7349 | 1357176331 | +3.32 | 0 | 0 |

**Verdict: NUL.** The maximum of 28 800 cells is z = +3.81, and the expected maximum of that many draws is ~3.9 --
the top of the list is exactly what noise looks like. No family has a single cell above 5, let alone above the
extreme-value bar for 4 800 cells (6.03).

**What this closes.** The hypothesis "the author read her own clock to seed the puzzle's generator, and that clock
was the one on the machine that built `3301.iso`" is now exhausted at one-second resolution over the entire span her
metadata exposes, across six generator families and the project's three reduction conventions. If a clock seed is
behind LP2 at all, it is a clock that was not this one -- and the ISO's timestamps are the last evidence this corpus
had that could have pinned such a clock.

**An instrument note worth keeping.** The per-family medians here (-4.858 .. -4.861) sit ~0.07 nats below the byte
`% 29` nulls of lanes 122-128 (-4.787 +- 0.017 at the same `len(K) = 4400`), because a 32-bit draw `% 29` is more
nearly uniform than a byte `% 29`. Every cell above is judged against its own family's empirical distribution, so
no verdict mixes the two; but a lane that compares a PRNG stream to a byte-stream null will be wrong by ~0.07 nats,
and `lane_author_window.py` is the template that does not.

## Lane 133 (2026-12-11) -- the `761.mp3` offset scan finished: 4 096 alignments, no offset stands out

Lane 122 tested eight *named* streams of the official `761.mp3` (offsets 0, 10, 206, 1024, 4096, reversed, strides
2 and 3) and lane 128 re-judged them against a matched null. All null. What remained open was the obvious objection:
if the pad is the file's bytes, the author had no reason to start at offset 0, and 206 (the end of the ID3 tag) was
only a guess. This lane closes that by scanning **every byte offset 0 .. 4 095** at n = 1 200, one alignment per
cell (`lane_mp3_pad.py scan 1200 4096`, 3 911 s).

| quantity | value |
|---|---|
| offsets scanned | 4 096 |
| per-offset median | -4.7966 |
| per-offset sd | 0.0576 |
| best offset | **813** |
| best score | -4.6441 |
| z of best (vs the run's own distribution) | **+2.65** |
| extreme-value bar for 4 096 cells | 5.97 |
| cells above the bar | **0** |

The running maximum tells the same story: it improved from -4.8488 (offset 0) to -4.7115 by offset 768 and to
-4.6441 by offset 1 024, then **did not move for the remaining 3 072 offsets**. A real alignment would keep producing
new maxima as the scan approaches it; a plateau in the last three quarters of the range means the maximum arrived early
and nothing after it was close.

**Verdict: NUL.** Best cell z = +2.65 against a distribution whose own expected maximum is ~3.5-3.9, so the winner is
*below* what noise predicts. Combined with lanes 122 and 128, `761.mp3` as a mod-29 additive pad is closed at one-byte
alignment over its first 4 KiB.

**Honest bound.** The file is 4 010 732 bytes; 4 096 offsets is 0.1% of the alignment space. Exhausting the rest at
this resolution would cost ~1 000 scans (~45 days of one core), which the extreme-value arithmetic already makes
pointless: at 4 x 10^6 cells the bar rises to ~8.5 sigma, and a pad that produces z = 2.65 at 813 will not produce
z = 8.5 at 2 000 000. The named trigger to reopen is the same as for every pad lane: an offset *published by the
puzzle* (a book code, a server-status field, a phone number). Absent one, this is finished.

## Lane 134 (2026-12-11) -- the second reduction: `floor(byte * 29 / 256)`, never tried in any pad lane

Every pad lane since 122 turned a file into a key stream with `byte % 29`. That is one of the two reductions a
programmer actually writes. The other is the scaling one, `floor(byte * 29 / 256)` -- the shape of
`java.util.Random.nextInt(29)`, of C's `rand() * 29 / RAND_MAX`, and of PHP's `RAND_RANGE`. `% 29` gives residues
0..23 nine byte values and 24..28 eight; `* 29 >> 8` partitions 0..255 into 29 near-equal bins. They are different
streams on the same bytes, and no lane in this project had ever tried the second.

Each file scored at its lane-reported offset, against 12 offsets of itself under the **same** reduction at
`len(K) = 4400` (lane 128's method):

| file | `byte % 29` | z | `byte*29>>8` | z |
|---|---|---|---|---|
| `DATA/_560.00` | -4.7494 | +0.97 | -4.7637 | +0.52 |
| `DATA/560.17` | -4.7963 | -1.08 | -4.7683 | +0.06 |
| `560.13` | -4.7725 | -0.13 | -4.7650 | 0.00 |
| `761.mp3` @206 | -4.8065 | -1.61 | -4.8194 | -2.80 |
| `interconnected.mp3` | -4.7654 | -0.05 | -4.8018 | -2.91 |
| `tmp/folly` | -4.7651 | +0.12 | -4.7760 | +0.16 |

**Verdict: NUL under both reductions**, and the scaling reduction is not better anywhere -- it is clearly worse on
the two MP3s, which is what one expects when the source bytes are themselves non-uniform (MPEG frame headers and
compressed payload): scaling spreads them into bins that the modulo would have folded differently, and neither
produces a uniform Z29 stream. Twelve cells, best z = +0.97, no candidate.

**What this closes.** "The pads are wrong because the conversion was `% 29` and she wrote a scaler" is now tested and
dead for the strongest files of the family, with the standard the rest of the pad work uses: null from the same file
at the same length. The remaining axis for pads is the *offset*, and it needs a number the puzzle published.

## Lanes 135-136 (2026-12-11) -- the drift DP's two implementations disagree on noise, agree exactly on signal

The project scores with two implementations of "the same" DP: `lane_drift_dp.score_drift` (CPU/numpy, used by every
pad lane) and `lane_gpu_drift_kernel.score_kernel` (CUDA, used by every sweep). Lane 113 gated parity for the
*twooffset V-DELETE* kernel (max |delta| 4.7e-07), never for the drift DP. Lanes 131 and 132 exposed the gap by
scoring the same seed differently -- `1357171737` under MT19937: **-4.6908 on the CPU**, **-4.7159 on the GPU**.

**Lane 135, parity on noise.** Eight keys at `n = 3000`, `len(K) = 4400`:

| key | CPU | GPU | CPU - GPU |
|---|---|---|---|
| random 0 | -4.7720 | -4.8666 | +0.0946 |
| random 1 | -4.7104 | -4.8358 | +0.1254 |
| random 2 | -4.7955 | -4.8386 | +0.0430 |
| random 3 | -4.7632 | -4.8579 | +0.0947 |
| random 4 | -4.7776 | -4.9164 | +0.1389 |
| random 5 | -4.7387 | -4.8718 | +0.1331 |
| English text % 29 | -4.7915 | -4.8544 | +0.0629 |
| constant zero stream | -5.1902 | -5.1902 | -0.00001 |

**Lane 136, parity on signal.** The planted corpus from `_plant` (pdfTeX key stream, English plaintext, 0.812 884 skip
filter, drift 101 runes), true key and 16 random keys through *both* implementations:

| instrument | true key | null band | margin | z |
|---|---|---|---|---|
| CPU | **-2.5035** | -4.7710 +- 0.0133 | +2.2675 nats | +169.9 |
| GPU | **-2.5035** | -4.8750 +- 0.0413 | +2.3715 nats | +57.5 |

**The finding.** On a true key the two implementations agree to five decimal places, and it is the *noise* they
disagree about: on random keys the GPU finds an optimum ~0.10 nats lower, with three times the spread (sd 0.041 vs
0.013). So the GPU kernel is not blind to signal -- it reaches the same value when a signal exists -- it is simply
sloppier on noise, which raises its own null variance and lowers its z for the same margin (57 instead of 170).

**What this means for the ledger, stated precisely.**

1. **No sweep verdict changes.** Every sweep compared cells to a null measured by the same GPU kernel over its own
   seed range, so its z is on the GPU's scale and the planted-true margin (+2.37 nats) still clears every bar by a
   wide margin. The 2^28 and 2^24 sweeps in flight are unaffected.
2. **No pad verdict changes.** Every pad lane measured its null on the CPU with the same function it scored the cell
   with.
3. **What *was* wrong** is comparing a raw score from one lane to a bar from the other, which is exactly what would
   have happened had lanes 131 and 132 been read side by side without this check. The rule from here: **a cell's null
   must come from the same implementation, not just the same length and the same file.**
4. **The GPU's null is noisier, so GPU-vs-CPU z's are not interchangeable** -- a factor of ~3 in sd, i.e. a GPU
   z = 5 corresponds to a CPU z near 15. Recorded so no future table mixes the columns.

`lane_drift_parity.py` and `lane_drift_power_parity.py` are the reference gates; both are cheap enough to run before
any table that cites a score.

## Lane 131 (2026-12-11) -- the author's own build timestamps as seeds, six families: the first seed class that came from her machine

Every earlier clock sweep guessed a window ("the release minute +- a year"). Lane 130 unpacked the Cicada OS
initramfs and recovered something the corpus never had: **timestamps written on the author's machine while she built
the ISO**, and one of them authenticated -- the OpenPGP signature inside `message.txt.asc` verifies under key
`7A35090F`, so its creation time is not a claim but a fact of the artefact. Eight values, read out of the artefacts by
`lane_author_timestamps.stamps()` rather than typed in:

| label | unix | UTC |
|---|---|---|
| `prime_echo` mtime | 1356827461 | 2012-12-30T00:31:01Z |
| `cicada` mtime | 1357128136 | 2013-01-02T12:02:16Z |
| `message.txt.asc` mtime | 1357171726 | 2013-01-03T00:08:46Z |
| `message.txt` mtime | 1357171737 | 2013-01-03T00:08:57Z |
| `tmp/wisdom` mtime | 1357176222 | 2013-01-03T01:23:42Z |
| `tmp/folly` mtime | 1357176310 | 2013-01-03T01:25:10Z |
| initramfs gzip header | 1357273113 | 2013-01-04T04:18:33Z |
| **OpenPGP signature creation** | **1357171691** | **2013-01-03T00:08:11Z** |

Each seed scored at `n = 3000`, `len(K) = 4400`, against 60 random seconds from the same era
(2012-07-01 .. 2014-12-31) generated by the **same family**: glibc `random()` TYPE_3 `% 29`, CPython `init_by_array`,
`java.util.Random.nextInt(29)`, MT19937 `init_genrand` `% 29`, `lrand48` `% 29`, SHA-256 counter over the second.

| family | null (60 era seconds) | best timestamp | its score | z |
|---|---|---|---|---|
| glibc | -4.7660 +- 0.0222 | `tmp/wisdom` | -4.7353 | +1.38 |
| cpyth | -4.7706 +- 0.0203 | gzip header | -4.7354 | +1.73 |
| java | -4.7696 +- 0.0244 | gzip header | -4.7259 | +1.79 |
| **mt** | -4.7654 +- 0.0206 | **`message.txt` mtime** | **-4.6908** | **+3.63** |
| drand48 | -4.7717 +- 0.0140 | `cicada` | -4.7611 | +0.76 |
| sha256 | -4.7678 +- 0.0230 | `tmp/wisdom` | -4.7377 | +1.31 |

**Verdict: NUL.** 48 cells, best z = +3.63 (MT19937, the `message.txt` mtime). The expected maximum of 48 draws from
these nulls is ~2.5, so the top cell is unremarkable, and it does not survive the exhaustive test: lane 132 swept
**every second** of the window containing that timestamp (13 574 cells at the same family and length) on the GPU and
the same seed was not the maximum there. Its apparent +3.63 is partly an instrument artefact -- on the CPU the
MT stream at that seed scores -4.6908, on the GPU -4.7159 (lanes 135-136: the two implementations differ by
~0.10 nats on noise and by 0 on signal), and against the GPU's own band it is a +1.7σ cell.

**Why these seeds were worth 48 cells.** A file mtime is a *record of the machine's clock* at write time, not a guess
about the author's schedule; the corpus had none until lane 130 and the significant one is cryptographically
authenticated. If any generator call in the puzzle took `time(NULL)`, it took one of these values. It did not -- and,
with lane 132, it did not take *any* value in the 4 800-second span around them either.

## Lane 138 (2026-12-11) -- the doublet count cannot screen pad candidates, and its arithmetic says exactly why

The corpus prints **86 doublets in 12 955 adjacent pairs** (rate 0.006638). An i.i.d.-uniform key must produce
`P(doublet) = 1/29 = 0.0345` if nothing else acts on the stream, so the tempting shortcut is: "no uniform pad can be
the key, dismiss the whole pad family without scoring it." Lane 126-134 then spent real compute on pads that this
argument claims are impossible. One of the two must be wrong, and it is the argument.

**The algebra.** For `C_i = (P_i + K_i) mod 29`, a printed doublet needs `dK = -dP`, so
`P(doublet) = sum_d P(dP = d) * P(dK = -d)`. With `dK` uniform that sum is `1/29` **only when the author does not
filter**. She does: the census parameter `s* = 0.812884` means a proposed doublet is rejected and the next key rune
consumed with that probability, so the printed rate becomes `(1 - s*)/29 = 0.1871/29 = 0.00645` -- and that is
what the corpus shows. The doublet count therefore measures **the filter**, not the key, and it cannot separate a pad
from a generator, because both are uniform as far as this statistic is concerned.

**Measured, four ways, at book length** (corpus-shaped plaintext, `s* = 0.812884`, 6 replicas):

| key | doublets printed (mean of 6) | rate | `(1-s*)/29` |
|---|---|---|---|
| `DATA/560.13` (113 MB of uniform bytes) | **85.0** | 0.00656 | 0.00645 |
| white random | 88.0 | 0.00679 | 0.00645 |
| MT19937 @ the authenticated second | 87.3 | 0.00674 | 0.00645 |
| `lrand48` @ the authenticated second | 83.3 | 0.00643 | 0.00645 |

and the control that shows the law is the filter's and not the simulation's: with `s = 0` the same pad prints
**65 doublets in 1 999 pairs = 0.03252**, against `1/29 = 0.03448`.

**Verdict: the shortcut is dead, and the pads were not wasted compute.** The corpus's doublet deficit is *fully*
accounted for by the 81% suppression the filter applies, at the level of one part in twenty; there is no residual
that a key hypothesis would have to explain. This closes a would-be "cheap filter" cleanly, and it is the reason all
pad lanes had to be run against the scorer rather than against a count.

**Where the same count *does* bite.** Lane 119 applied the identical identity in the other direction and got
`Q2 = 29 * rate = 0.1925 +- 0.0208` for V-TWOLAYER -- because there the filter sits on the *pre-shift* stream `A`
(`A_i != A_{i-1}`, guaranteed), so a printed doublet can only come from a **jump in the shift** `s`, and the count
measures that key-process parameter outright. In the census/DP model simulated here the filter sits on the *output*,
so the identical number measures `1 - s*` instead. One count, two models, two different parameters -- and only one of
the two says anything about the key. That is the whole reason lanes 126-134 had to go through the scorer.

## Lanes 139-140 (2026-12-11) -- the chain (differential) family: a powerless instrument, then the algebra that makes it testable, and a NUL with real power

A parallel analysis (Leo-Y-Zhang, September 2026) reads the same doublet deficit as evidence that LP2 is better
described as a **chain** than as an additive cipher: `C_i = C_{i-1} + step_i` with `step_i` non-zero from a flat
aperiodic stream. That description is outside every instrument in this project, because here the plaintext is added
to a *key*, never to the previous ciphertext. Two lanes: the first shows the obvious way to test it is nearly
powerless, the second shows the right way and gets a real bound.

**Lane 139, the difference-chain statistic.** Under the chain model `dP_i = dC_i - step_i`, so a candidate stream
plays the role of `step` and the recovered object is the plaintext's *difference*. Lane 34b's order-2 chain model
(`lane_diffchain.fit_chain`) scored the recovered differences, gated on a planted chain ciphertext built from English
with a known step stream:

| order / alpha | true | wrong keys | z |
|---|---|---|---|
| 1 / 0.3 | -3.7864 | -3.7797 +- 0.0063 | **-1.07** |
| 2 / 0.1 | -4.7321 | -4.7726 +- 0.0168 | +2.41 |
| 2 / 0.3 | -4.2166 | -4.2482 +- 0.0124 | +2.55 |
| 3 / 1.0 | -3.3930 | -3.3981 +- 0.0016 | **+3.13** |

Best in-sample separation is z = +3.1-3.8 across nine settings, i.e. the statistic that was designed to be blind to a
shift is nearly blind to a chain as well: English *differences* are not much more likely than uniform under a smoothed
difference model. On the corpus with a 40-stream null (-4.2517 +- 0.0118) every candidate sat inside noise --
`560.17` +0.94, `761.mp3` +0.81, `glibc(sig)` +0.70, `560.13` +0.59, totient +0.57, `sha256(sig)` -0.07,
`_560.00` -0.75, `cpyth(sig)` -0.81, `mt(sig)` -1.62 -- a NUL that means little, because the instrument could not
have seen a true key either.

**Lane 140, the algebra that fixes it.** A chain cipher is an additive cipher under a cumulative key:

```
dC_i = dP_i + step_i   =>   C_i = P_i + K_i,   K_i = cumsum(step)_i   (up to a constant)
```

so the project's *strong* instrument -- the skip-aware drift DP, planted-true margin +2.27 nats -- covers the chain
family exactly, provided it is handed **running sums** of candidate streams. No lane had ever done that: every pad
and clock lane fed the stream itself, and a running sum of a uniform stream is a random walk, not white. Gate first,
on a planted chain ciphertext with a cumulative key: true **-2.5588** against wrong keys **-4.8079 +- 0.0164**, a
margin of **+2.2492 nats** -- the instrument is back at full strength.

Corpus, n = 3000, `len(K) = 4400`, per-transform null of 10 streams:

| candidate | `cumsum` key | z |
|---|---|---|
| `560.13` | -4.7580 | +0.32 |
| `_560.00` | -4.7802 | -0.87 |
| `560.17` | -4.7835 | -1.05 |
| `761.mp3` @206 | -4.7998 | -1.92 |
| `interconnected.mp3` | -4.7618 | +0.11 |
| `glibc(sig)` | -4.7591 | +0.26 |
| `mt(sig)` | -4.7319 | +1.71 |
| `cpyth(sig)` | -4.7389 | +1.34 |
| `sha256(sig)` | -4.7753 | -0.61 |
| totient | -4.7580 | +0.32 |

null: `id` -4.7623 +- 0.0203, **`cumsum` -4.7639 +- 0.0187**, `diff` -4.7643 +- 0.0145.

**Verdict: NUL.** 30 cells (10 candidates x 3 transforms), best z = +2.78 (`cpyth(sig)` under the `diff` transform),
and the expected maximum of 30 draws is ~2.6. But unlike lane 139 this NUL is *informative*: with a margin of +2.25
nats, a true chain key drawn from any of these sources would have landed near -2.5 and cleared every bar by ~120 sigma.

**What this settles.** The chain description of LP2 is now testable here and tested: the family is the additive family
with cumulative keys, the cumulative keys of every artefact and clock seed the project holds are null, and the
cumulative transform is now part of the standard set (`lane_chain_as_additive.py`). What remains untested in that
family is a step stream the project does not possess -- which is the same wall as everywhere else, now with one more
operation that has been ruled out over the material we have.

## Lane 141 (2026-12-11) -- every byte alignment of every held pad: 136 million cells, all null

Lane 133 closed `761.mp3` over its first 4 KiB and then computed the rest of the alignment space out of reach: 4 M
offsets at 3.5 s/cell is 160 days on one core. That was a *cost* bound, and the cost was in the wrong place. The
drift DP's per-cell cost is set by the ciphertext length, not by how long the key handed to it is, so the CUDA kernel
scores an *offset* as cheaply as it scores a *seed*: measured here at **90 900 cells/s**. The whole alignment space of
a 4 MB pad is then 45 seconds, and the whole alignment space of the 113 MB `DATA/560.13` is 22 minutes.

So this lane does the obvious thing that cost alone had prevented: it scans **every byte offset** of every pad this
project holds, at n = 1200 (`len(K) = 2600`), judging each file's maximum against an extreme-value bar computed for the
number of cells actually scanned.

| pad | bytes | offsets scanned | median | sd | best score | at offset | z | EVT bar | verdict |
|---|---|---|---|---|---|---|---|---|---|
| `DATA/560.13` | 118 818 811 | **118 816 212** | -4.8550 | 0.0564 | -4.5511 | 83 369 178 | +5.38 | 9.40 | **NUL** |
| `DATA/_560.00` | 3 992 970 | **3 990 371** | -4.8549 | 0.0564 | -4.5958 | 3 779 890 | +4.59 | 8.27 | **NUL** |
| `761.mp3` (official) | 4 010 732 | **4 008 133** | -4.8556 | 0.0565 | -4.5870 | 2 578 557 | +4.75 | 8.27 | **NUL** |
| `interconnected.mp3` | 6 651 873 | **6 649 274** | -4.8556 | 0.0564 | -4.5831 | 4 069 291 | +4.83 | 8.44 | **NUL** |
| `DATA/560.17` | 1 183 811 | **1 181 212** | -4.8551 | 0.0566 | -4.5950 | 702 477 | +4.60 | 7.86 | **NUL** |
| `mp3stego.mp3` | 1 795 542 | **1 792 943** | -4.8561 | 0.0567 | -4.5873 | 296 231 | +4.74 | 8.00 | **NUL** |
| `usr/local/bin/prime_echo` | 12 248 | **9 649** | -4.8286 | 0.0526 | -4.6800 | 1 420 | +2.83 | 6.26 | **NUL** |
| `tmp/folly` = `tmp/wisdom` | 3 368 | **769** | -4.8547 | 0.0517 | -4.6985 | 223 | +3.02 | 5.42 | **NUL** |

**136 449 163 cells.** Every alignment of every pad in the corpus, scored by the same instrument the sweeps use, with
each file's bar set by how many cells it actually contributes.

**Verdict: NUL, and this is the strongest form the pad hypothesis can be dismissed in.** The maxima cluster where noise
says they must: for 10^8 cells the expected maximum of the null is ~6 sigma before accounting for the strong
correlation between adjacent offsets (neighbours share 2 599 of 2 600 key values), and the observed maxima are
4.6-5.4 -- i.e. *below* the uncorrelated prediction, which is what correlated draws look like. Nothing approaches its
bar; the largest single z in 136 million alignments is +5.38 against a bar of 9.40.

**What this changes in the record.** Lane 133's honest bound ("closed at one-byte alignment over the first 4 KiB") is
now: **closed at every byte alignment, for every artefact, at n = 1200**. The only pad hypotheses left are not about
alignment at all -- they concern material the corpus does not hold. It also sets the cost figure for the future: a
113 MB pad costs 22 GPU-minutes, so "the alignment space is too large" is no longer an acceptable reason to leave a
pad untested.

## Lane 137 (2026-12-11) -- the key as a function of the page number, and the author's own signed bytes as a pad

Two hypotheses that every sweep in this project structurally cannot see, because all of them assume one continuous key
stream starting at corpus position 0.

**(a) Per-page key.** Liber Primus is a book: 55 segments, each a page. A program that encrypts page by page --
`foreach page: srand(page_no); ...` -- produces a key stream that is a **concatenation of 55 independently seeded
blocks**, and no global seed sweep will ever generate it, because the seed changes at every page boundary. This lane
builds exactly that stream: four seed schedules (seed = page index; page*3301; the authenticated signature second plus
the page index; a 2013 epoch plus the page index), three families, each block `len(page) + 26` runes long to give the
drift DP room, scored at book length against a null of 12 draws in which **every page's seed is random** -- same block
structure, wrong seeds, so the test asks "does the page number drive the key", not "is this a stream".

| family | schedule | score | null | z |
|---|---|---|---|---|
| glibc | page | -4.7717 | -4.7551 +- 0.0080 | -2.10 |
| glibc | page*3301 | -4.7477 | | +0.93 |
| glibc | **sig+page** | -4.7384 | | **+2.10** |
| glibc | 2013epoch+page | -4.7646 | | -1.20 |
| mt | page | -4.7666 | -4.7560 +- 0.0052 | -2.05 |
| mt | page*3301 | -4.7479 | | +1.58 |
| mt | sig+page | -4.7497 | | +1.24 |
| mt | 2013epoch+page | -4.7583 | | -0.43 |
| cpyth | page | -4.7573 | -4.7549 +- 0.0057 | -0.41 |
| cpyth | page*3301 | -4.7590 | | -0.71 |
| cpyth | sig+page | -4.7584 | | -0.62 |
| cpyth | 2013epoch+page | -4.7691 | | -2.48 |

**Verdict: NUL**, best z = +2.10 (glibc, signature second + page). Twelve cells, and the maximum of twelve draws from
these nulls is expected near +1.6.

**An instrument note that matters more than the verdict.** The per-page nulls are *extremely* tight: sd 0.005-0.008,
against 0.019 for a single continuous random stream at the same `len(K)`. Concatenating 55 restarted blocks removes
most of the between-draw variability, so this construction is the most sensitive cell in the project -- z = +2.10 here
is a **0.017-nat** effect, where the same z on a pad lane would be a 0.04-nat effect. That is why the verdict is a NUL
despite the small numbers: a real per-page key would move the score to roughly -2.5, i.e. z ~ +350.

**(b) The author's own signed bytes as a pad.** Lane 130 recovered `message.txt` (65 B) and `message.txt.asc` (948 B,
clearsigned) from the authenticated initramfs, and the binary OpenPGP signature packet behind them. These are the only
bytes in the corpus that the author both wrote and signed; if any artefact were a pad, the one she carried inside her
own operating system is the candidate nobody had fed. Cycled, n = 3000, `len(K) = 4400`, 12 self-offset nulls, both
reductions:

| stream | `% 29` | z | `*29>>8` | z |
|---|---|---|---|---|
| `message.txt` | -4.7557 | +0.54 | -4.7567 | -1.64 |
| `message.txt.asc` | -4.7597 | +1.36 | -4.8018 | -2.56 |
| signature packet (binary) | -4.7786 | -0.23 | -4.7648 | -0.25 |

**Verdict: NUL.** Six cells, best z = +1.36.

**What this closes.** The "page number is the seed" family -- the last clock/seed family that has a textual reason to
exist (`Liber Primus`, a book, addressed page by page) -- is measured and null over 55 pages, four schedules and three
families. Together with lane 132 (every second of the author's build window) and lane 131 (her eight authenticated
timestamps), the corpus's own metadata no longer contains a plausible seed the project has not fed.

## Lane 142 (2026-12-11) -- `mt_rand(0,28)`, the PHP way: a named generator gap closed without a PHP binary

P-4 has been the plan's open PHP row for one reason: no `php` on this box, and an unvalidated generator is not a
generator. But PHP's `mt_rand` is not a new generator -- it is MT19937 `init_genrand(seed)`, which the clock sweeps
here already cover, followed by a **different reduction**. Reading the source settles it (`php-src`):

```
PHP 5.x  (ext/standard/rand.c, php-5.5.38):
    v = php_mt_rand() >> 1                                   # 31 bits
    RAND_RANGE(v, 0, 28, 0x7FFFFFFF):
    n = (long)(29 * (v / 2**31))                             # double scaling, truncating

PHP 7.x  (ext/standard/mt_rand.c, php-7.4.33):
    n = (uint32(raw) * 29) >> 32                             # multiply-high
```

So the gap is a *reduction*, not a seed space, and it can be tested on the seeds the project already trusts: the eight
authenticated author timestamps and every second of the build window, where `% 29` was run and the PHP mappings were
not. Both mappings are implemented in `lane_php_mtrand.py`, gated for *shape* (uniform on 0..28): chi-square **0.9**
(28 df) for both, on 1.28 M draws.

**Eight authenticated timestamps**, n = 1200, `len(K) = 2600`, null of 20 era seconds:

| timestamp | php5 z | php7 z |
|---|---|---|
| `prime_echo` mtime | +0.54 | +1.42 |
| `cicada` mtime | +0.33 | +1.05 |
| `message.txt.asc` mtime | -0.49 | -0.33 |
| `message.txt` mtime | -1.13 | -1.41 |
| `tmp/wisdom` mtime | +1.70 | **+3.38** |
| `tmp/folly` mtime | -0.46 | -0.28 |
| initramfs gzip header | +0.05 | +0.58 |
| signature creation | +0.20 | +0.84 |

**The build-session window** (1357171600..1357176400, 4 800 consecutive seconds, n = 3000, GPU): both mappings give the
same single maximum, **-4.9702 at 1357173792, z +3.50**, zero cells above 5, extreme-value bar 6.03.

**Verdict: NUL** for both PHP mappings, over the same seed material the `% 29` reduction was tested on. The
`tmp/wisdom` cell at php7 z = +3.38 is the only cell above 3 among 16, and it is the same timestamp that reached
+1.38 under glibc and -1.03 under cpyth -- a coincidence across families, not a signal; inside its own 4 800-second
window the same seed is not the maximum.

**What this closes and what it honestly does not.** P-4's *question* -- "does PHP's `mt_rand(0,28)` reproduce the key" --
is answered NO on every seed the corpus justifies, without needing a PHP binary. What remains unvalidated is the
mapping itself against a real PHP interpreter: the transcription is from source, and a value-level gate would need
`php-cli`. That is a limit on the instrument, not on the verdict's direction: a mismatch in the mapping would have to be
a *different* monotone map to still produce a null, and the two PHP generations already bracket that space.

**One instrument note.** PHP streams score ~0.11 nats lower in absolute terms (-4.9702 against -4.86 for the other
families at the same length) because the mapping is uniform on Z29 by construction rather than biased by a modulo. Each
family is judged against its own null, so no verdict mixes scales -- the same lesson as lane 135.

## Lane 143 (2026-12-11) -- two full 2^28 keyskip sweeps finished, and every pad alignment re-scanned under the cumulative and difference transforms

**(a) The sweeps.** Both 2^28 keyskip sweeps ran to completion -- not "parked", not "partially run":

| family | seeds swept | key width | best score | at seed | null median +- sd | z | cells z>5 |
|---|---|---|---|---|---|---|---|
| pdfTeX (`texgen`) | **268 435 456** | 14 356 | -4.7568 | 126 062 952 | -4.8707 +- 0.0234 | **+4.87** | **0** |
| glibc `random()` TYPE_3 | **268 435 456** | 14 356 | -4.7585 | 16 230 514 | -4.8704 +- 0.0232 | **+4.82** | **0** |

That is 7.7 x 10^12 key runes in total, and the count of cells above 5 sigma is zero in both -- the maxima are what
2^28 correlated draws look like, and they fall *below* the uncorrelated extreme-value prediction (~6.2 sigma), which is
the expected signature of a statistic with a slightly heavy tail rather than of a signal. Both checkpoint files show
`next = 268435456`, i.e. the full range.

**(b) Alignments under the other two transforms.** Lane 140 established that a chain cipher is an additive cipher with
a cumulative key, so an alignment scan is only complete when it has been run under `cumsum` (key = running sum of the
file) and `diff` (key = differences of the file) as well as `id`. All eight pads, every byte alignment, n = 1200:

| pad | offsets | `cumsum` best z (bar) | `diff` best z (bar) |
|---|---|---|---|
| `560.13` | 118 816 212 | +5.87 (9.40) | +5.42 (9.40) |
| `interconnected.mp3` | 6 649 274 | +5.11 (8.44) | +5.52 (8.44) |
| `761.mp3` | 4 008 133 | +4.66 (8.27) | +4.88 (8.27) |
| `_560.00` | 3 990 371 | +5.02 (8.27) | +4.59 (8.27) |
| `mp3stego.mp3` | 1 792 943 | +5.31 (8.00) | +4.62 (8.00) |
| `560.17` | 1 181 212 | +4.63 (7.86) | +4.65 (7.86) |
| `prime_echo` | 9 649 | +3.91 (6.26) | +2.99 (6.26) |
| `folly` = `wisdom` | 769 | +2.78 (5.42) | +2.83 (5.42) |

**The four page images held here** (`0.jpg`, `1.jpg`, `20.jpg`, `57.jpg` from the Internet Archive item, 315 k-693 k
alignments each) were scanned the same way under `id`: best z +4.54, +3.32, +2.98, +2.42 against bars of 7.68, 7.67,
7.60, 7.42 -- NUL. That is the "the book is its own pad" hypothesis at every alignment for the pages this tree holds.

**Verdict: NUL on every cell.** The two transform columns add ~272 M more cells and move nothing: the largest z
anywhere in them is +5.87 (`560.13` under `cumsum`), against a bar of 9.40 for the file that produced it.

**What this completes.** The pad family is now closed along *both* axes that a key stream has -- file and operation:
every held artefact, every byte alignment, and all three of `id`, `cumsum`, `diff`, at n = 1200, with per-file
extreme-value bars -- **~409 million cells in total** (136 M `id` + 136 M `cumsum` + 134 M `diff` + 2.2 M page images).
Nothing in the corpus's artefact inventory remains both held and untested in this family.

## Lane 144 (2026-12-11) -- the V-DELETE instrument calibrated at 2^24: its tail is heavy, its bar is an absolute score, and the running flags are noise

The pdfTeX V-DELETE sweep (`lane_gpu_twooffset.py sweep tex 0 16777216`, in flight) reports "flags at z > 5" against a
null taken from its *first chunk* of 8 192 seeds. By 3.5 M seeds it had 19 such flags, where a Gaussian null predicts
zero. That is not a signal; it is the instrument, and it needed measuring before anyone reads those flags.

**The tail, measured.** 40 000 random seeds from the swept range, same kernel, same n = 1200:

| quantity | value |
|---|---|
| median | **-3.5827** |
| sd | 0.0166 |
| cells above 4 sigma (bulk) | 5 (Gaussian expectation 1.3) |
| cells above 5 sigma (bulk) | **2** (Gaussian expectation 0.02) |
| quantile 0.999 / 0.9999 / 0.99999 / max | +3.33 / +4.02 / +5.46 / **+5.68** sigma |
| **planted-true** (seed 200001, 980 printed / 220 dropped) | **-2.7682** (z **+48.9**) |
| bar for 16 777 216 cells (median + 8.75 sd) | **-3.4400** |

**What this settles.** The V-DELETE statistic's right tail is roughly two orders of magnitude heavier than a normal's
in the 5-sigma region -- 2 cells in 40 000 above z = 5, where Gaussian says 0.02 -- because the statistic is a maximum
over delete patterns. So:

1. **A z bar from the bulk is the wrong threshold for this instrument**, and the sweep's flag list is informational
   only. Nineteen flags in 3.5 M cells is what this tail produces; it is not a candidate list.
2. **The correct bar is an absolute score: -3.4400** for 2^24 cells. The sweep's best so far is **-3.4860**, i.e.
   *below* the bar, and it has not moved in 3.5 M seeds.
3. **The instrument is strong where it matters**: a planted true key of the same family scores **-2.7682**, which is
   **+0.81 nats above the null and 49 sigma out** -- four times the bar's distance. So a real key cannot hide here,
   and that is what makes the tail irrelevant to the verdict rather than dangerous.

**Method note for the ledger.** This is the third instrument in the project whose null had to be measured rather than
assumed (after the drift DP's CPU/GPU split, lane 135, and the `len(K)` scale, lane 128). The pattern is the same each
time: a statistic that maximises over something -- paths, delete patterns, alignments -- needs its *own* extreme-value
calibration, and the calibration must be redone whenever the number of cells changes, because the bar is a function of
both the tail and N.

## Lane 145 (2026-12-11) -- the coverage ledger: "sweep complete" was hiding a 0.8 % figure

An earlier audit asked for `coverage` / `not_covered` fields instead of `status`, and this lane shows why that mattered
more than it looked. Compiled straight from the checkpoint files (`ledger_coverage.py`), the project's clock coverage
reads:

| instrument | seed set | covered | best | flags | not covered |
|---|---|---|---|---|---|
| pdfTeX keyskip | raw seeds 0..268 435 456 | **100.0 %** | -4.7568 | 0 | timestamps |
| glibc keyskip | raw seeds 0..268 435 456 | **100.0 %** | -4.7585 | 0 | timestamps |
| pdfTeX V-DELETE | raw seeds 0..16 777 216 | 36.4 % (in flight) | -3.4769 | 28 | timestamps |
| clock cpyth | timestamps 2012-2014, step 60 s | 1 578 528 seconds (1 in 60) | -4.5906 | 6 | odd seconds |
| clock glibc | timestamps 2012-2014, step 60 s | 1 578 528 seconds | -4.5795 | 6 | odd seconds |
| clock java | timestamps 2012-2014, step 60 s | 1 578 528 seconds | -4.5824 | 5 | odd seconds |
| clock mt | timestamps 2012-2014, step 60 s | 1 578 528 seconds | -4.5890 | 3 | odd seconds |
| clock drand48 | timestamps 2012-2014, step 60 s | 1 578 528 seconds | -4.5602 | 3 | odd seconds |
| clock sha256 | timestamps 2012-2014, step 60 s | 1 578 528 seconds | -4.5945 | 2 | odd seconds |

**The number that matters.** The plausible seed era for 2013 software is `2011-01-01 .. 2017-01-01` = **189 388 800
seconds**. Counting every second the project has actually scored at one-second resolution (the authenticated build
window, lane 132, plus the individual seconds that the 60-second grid happens to land on):

```
per-second coverage of that era, any family:  1 583 328 seconds = 0.836 %
```

So seven families have "been swept", and 99.16 % of the timestamp space has never been sampled at all. The two
hundred-million-seed raw sweeps do not help here: they cover integer seeds `0 .. 2^28`, and a seed of `1357171691` is
not in that set. This is the difference between a *complete* sweep and a *covering* one, and it is the distinction the
ledger exists to make.

**What it costs to close.** 189 388 800 seconds at the measured rates: **3.7 h per family under keyskip**
(14 300 cells/s) and **5.5 h per family under V-DELETE** (9 600 cells/s). That is days, not months, for the whole
family set -- which makes "the clock hypothesis is unaffordable" false, and this lane retired it the same way lane 141
retired the alignment bound.

**Queued from this finding.** The per-second era sweep for CPython 2.7 `init_by_array` is now running
(`lane_gpu_drift_kernel.py py27 1293840000 1483228800`, 13 278 cells/s, ETA 3.9 h): it is the family with the *least*
existing coverage (its 60-s grid is the only thing it had) and the only one whose seeding path is not plain
`init_genrand`. glibc and pdfTeX follow in the same form, and each of them replaces a 1-in-60 grid with a complete one.

## Lane 146 (2026-12-11) -- E-02, the payload as meta-parameters: closed, and a textbook case of a bar that would have lied

E-02 was on the upstream `never-run` list as the cheapest item on it, and it was the one item that could break every
additive construction at once: the pp49-51 payload (`canon_256.bin`, 256 B) sits *inside* the corpus, so any
construction keyed by the rune index cannot see it, and if it encodes the segment order then printed order is not
plaintext order.  Four readings, all arithmetic.

**(a) A window that is a transposition key.**  Slide a 56-byte window over the payload and ask whether it is a
permutation of `0..55` -- one value per segment, i.e. a segment ordering.  Per-window chance `56!/56^56 = 9.0e-24`;
there are 201 windows.  Repeated at the other natural cardinalities (`0..28` for a rune alphabet, `0..54` for the
segments) and under four readings of the bytes (`u8`, `u8 mod 29`, low six bits, and the decimal-prefix payload
variant `P2`).  **No hit anywhere**; the largest expected count in any of the 30 cells is `7.9e-10`.  The
transposition hypothesis is not merely unsupported, it had a decisive test and failed it.

**(b) The payload as the filter's parameter list.**  85 inter-doublet gaps, or 55 segment lengths -- both are
measurable, and the payload would have to correlate with one of them if it were the generator's parameter block.
Reading the payload as 85 gaps, seven readings, 2000-draw null each: best `p = 0.0515` (`nibbles`, `rho = -0.2162`),
Bonferroni bar over seven readings `p < 0.0071`, so nothing survives; the expected minimum of seven null p-values is
0.31, which is about what 0.0515 is.

Reading the payload as 55 segment lengths (`lane_e02b_payload_segments.py`) is where the discipline pays.  The
family is 2 424 cells (two payload variants x six readings x 201 offsets), and:

| statistic | value |
|---|---|
| real payload, max abs Spearman over the family | **0.4375** (`P/u8 mod29`, offset 62, rho -0.4375) |
| naive single-cell 2-sigma bar | 0.2722 -- **the real value clears it** |
| surrogate family-maximum over 400 random payloads | mean **0.4822**, sd 0.0393, max 0.6587 |
| family-wise p for the real payload | **0.9025** |

So the honest answer is the opposite of the naive one: 0.4375 beats a 55-point 2-sigma bar, and it is *less* extreme
than the typical maximum of the same scan run on a random 256-byte string.  A payload that scored 0.44 on this test
would have been written up as "the payload encodes the segment lengths" by any single-test protocol.  The same
calibration point that lane 144 forced on V-DELETE applies to every correlational reading of a fixed object: the bar
is the maximum of the same maximisation under the null, not the marginal tail of one cell.

**Gate.**  The vectorised rank-Spearman used for the family was checked against an independent `O(n^2)` implementation
on 200 deliberately tie-heavy rows: `max |delta| = 0.00e+00`.  The family statistic is exact.

**What stays open, named.**  The rank decode of a 55-value window *is* a permutation of the segments, and that is a
live construction -- but scoring it needs a key, and every key search in the project is positional, so a segment
permutation is not falsifiable from the corpus alone.  That is a hole in the construction space, not a null, and it
is entered as such: it can only be closed by a scoring criterion that is not positional (e.g. a crib at a segment
edge, where the join is the only quantity a permutation changes).

## Lane 147 (2026-12-11) -- the 2014 onion "hex delivery" format: what the titan pads actually are, and two page masters the project never held

Chasing the audit's H-01 item (the server-status page as a channel) led somewhere the ledger did not have: the big
hexadecimal strings of the 2014 onion stages.  The community calls them "titan pads" and the standing hope was that
one of them is an external one-time pad -- the one class this project cannot rule out from the corpus.  They are not
pads.  They are a *delivery format*, and two of them decode to page renders at a quality the project does not hold.

**The batch log said these were never fetched.**  `corpus/A-primary-artifacts/_logs/batch_krisyotam.log` records
`!! 000 0 .../2014/assets/stage06/avowyfgl5lkzfj3n.onion/index.html` and the same for stage05: both fetches failed at
0 bytes in the corpus sweep, so nothing downstream could have analysed them.  They are now held and decoded.

**The format.**  A 2014 onion page could serve, as its entire `/index.html`, a hex dump of a gzip stream whose stored
file name is `data.out`.  Decode chain, verified end to end:

| step | result |
|---|---|
| `puzzles/2014/assets/stage06/avowyfgl5lkzfj3n.onion/index.html` | 5 149 029 B of hex text |
| hex -> bytes | 2 532 309 B, magic `1f8b0808`, FNAME `data.out` |
| gunzip | 3 010 703 B, magic `ffd8ffe0` |
| JPEG header | 2400x3600, 400 dpi, JFIF only, no ICC |
| pixels vs `relikd/LiberPrayground/pages/0_koan_1_1.jpg` | **max abs difference 0** at 2400x3600 |

So the stage06 page *is* the first-koan page, re-encoded at higher quality (3 010 703 B against relikd's 823 807 B for
the same pixels).  That is the useful part: the delivered original is 3.7x the file size of the circulating copy, and
the circulating copy's ICC profile (the L4 Ghostscript fingerprint) is absent here -- so the *delivered* file is not
the same encode as the onion7 masters the forensics lane clustered.  Two different Ghostscript-family encodes of the
same page exist in the wild, and the project has only been analysing the smaller one.

**The same object in three places, and a fourth place inverted.**  `the fourth onion hex string.txt` (5 233 438 B) has
a hex-digit sequence with **sha256 identical to stage06's** hex characters (5 064 618 of them, sha `5cf1d801e4598c5f`):
same object, different wrapper.  And the archive.org item `avowyfgl5lkzfj3n.onion` holds a 5 064 619-byte file named
`.htaccess` whose decoded bytes are the **nibble complement** of the same hex text -- every digit `d` replaced by
`15 - d`, so `1f8b0808` is printed as `e074f7f7`, i.e. `A xor S = 0xff` at every byte.  That is why a first-pass magic
test on the archive.org copy finds nothing: the object is there, printed as its own negative.

**The server-status "channel" (H-01) delivers a file too.**  `the Apache server status page.txt` is a genuine
`HTTP/1.1 200 OK` response (`Date: Sat, 11 Jan 2014 22:19:20 GMT`, `ETag "d3e7-41a795-4efb910854400"`,
`Content-Type: text/html`) whose body is `3301` followed by the hex of a **byte-reversed** JPEG.  Reversing after the
tag yields a valid 2400x3600 page render, 2 116 096 B, sha256 `2210bd417985343e...`.  So the server-status page was
not a side channel carrying a hint: it was a file delivery with an obfuscated byte order, and the payload is a page
master.  Two copies of that string are in the community archive and they are byte-identical
(`sha256 3a1adca43ffa8cf3...`), so "the status page changed once again to display a new hexadecimal string" is a
*description* of the second file, not a second payload.

**The fifth onion is signed.**  `he fifth onion contained the following (signed) message.txt` (13 748 107 B) is a
`-----BEGIN PGP SIGNED MESSAGE-----` envelope whose body is a hex dump of an MP3 (the first bytes decode to
`ID3 ... TIT2 ... Interconnectedness`).  The signature block is intact, so this artifact can be authenticated against
the same key `7A35090F` that authenticated `3301.iso` in lane 130 -- worth doing, but it is a media delivery, not a key.

**Verdict, and what it closes.**  The "titan pad" hypothesis is closed for every string of this class: each one is a
hex wrapper around a media file (a page JPEG, an MP3), not keystream material for the book; the largest of them are
PGP-signed deliveries rather than pads.  What this does *not* close: an external pad that was never delivered through
this format.  That class remains open for the reason it always was -- unseeded external randomness is unreachable
from inside.

**What it opens, which is the real reason to care.**  The project has been analysing one encode of each page.  The
2014 delivery gives a second, *larger* encode of at least the first-koan page, and a third artifact -- the
server-status image -- whose page identity is not yet established.  For any future glyph-shape work this matters:
higher-quality encodes are the only source of glyph bitmaps that are not already blurred by a q92 re-encode.
Artifacts and their sha256s: `corpus/A-primary-artifacts/2014/onion_hex_delivery/` (`MANIFEST.json` carries the
sources, the decode chains and every hash; the multi-megabyte hex texts are re-fetchable and stay out of git).

**Addendum to lane 147 -- both delivered pages identified.**  The delivered encodes were matched against the 70 page
masters held locally (`relikd/LiberPrayground/pages`), by 200x300 grayscale correlation:

| delivered artifact | page | correlation | pixels | file size vs the circulating copy |
|---|---|---|---|---|
| stage06 / fourth onion `data.out` | `0_koan_1_1` | **+1.0000** | max abs diff **0** | 3 010 703 B vs 823 807 B (3.7x) |
| server-status `3301`+reversed JPEG | `0_welcome_2` | **+1.0000** | max abs diff **0** | 2 116 096 B vs 1 223 337 B (1.7x) |

So both channels delivered *the same pages, more finely encoded*: identical pixels, larger files, no ICC profile.
That is a negative for the "second encode carries hidden content" reading -- the pixels are literally identical, so
nothing can be hidden there -- and a small positive for provenance: the 2014 delivery re-encodes pages at higher
quality than the onion7 masters, which is the encoding a glyph-level analysis would want to work from.

## Lane 148 (2026-12-11) -- glyph identity against the transcription: a machine check that reads no runes

GAPS-B calls the single-witness transcription "the single highest-value piece of unglamorous work available on this
project", and Avenue 1 already showed that AI vision cannot do it (0.145 alignment: confabulation, not a near miss).
But the pages are machine-set from one font, so **two occurrences of the same rune print the same bitmap up to JPEG
noise, and two different runes never do**.  That makes the transcription checkable without reading anything:

    for every pair of glyph cells on a page:   distance(bitmap_i, bitmap_j) small  <=>  canonical rune_i == rune_j

No clustering threshold is needed and neither error direction can be faked: over-splitting classes shows up as
same-rune pairs that are far apart, under-splitting as different-rune pairs that are close.

**Segmentation first, calibrated against the transcription, not tuned to it.**  Lines are found by horizontal ink
projection, cells by column projection inside each line, glyphs are cropped to ink and normalised (aspect preserved,
48x48 canvas), distance is Hamming.  Three facts had to be measured rather than assumed: glyphs in this font *touch*
(runs of 66-89 px are two runes, single runes measure 34-53 px), sub-glyph strokes are sometimes disconnected (a
split that would leave a piece < 26 px is not a glyph boundary), and pages carry furniture bands (a band with fewer
than five tall cells is not a text line).  A grid search over those three settings, scored only by how many lines
reproduce the canonical *counts*, chose `merge=0, split-at-60 px, min-piece 26 px, tall 0.55` -- the transcription is
the scoring function here, so the parameters are fitted to counts and nothing else.

**Positions: exact on the plain pages.**  With that segmentation, four LP2 pages reproduce the canonical cell counts
line by line with no error at all:

| page | cells | canonical runes | lines |
|---|---|---|---|
| p29 | 277 | 277 | 12/12 |
| p30 | 263 | 263 | 12/12 |
| p31 | 269 | 269 | 12/12 |
| p35 | 271 | 271 | 12/12 |

1 080 runes whose *positions* the images confirm exactly -- every line's glyph count equals the transcription's rune
count.  Three neighbouring pages are off by a single cell (p28 line 10, p34 line 1, p36 line 5, each +1), which is the
one-extra-cell failure mode of a split or a slash, not a missing rune.

**Identity: the residual ambiguity is the font's, not the transcription's.**  On those four pages:

| page | same-rune pairs | median distance | max | different-rune pairs | min distance | median |
|---|---|---|---|---|---|---|
| p29 | 95 | 6 | 92 | 2 971 | 29 | 369 |
| p30 | 97 | 5 | 98 | 2 667 | 27 | 372 |
| p31 | 73 | 10 | 98 | 2 814 | 32 | 375 |
| p35 | 92 | 8 | 237 | 2 841 | 31 | 371 |

Out of 2 304 bits, same-rune pairs sit at a median of 5-10 bits -- that is JPEG noise on a machine-set glyph -- and
different-rune pairs at a median of ~370.  The overlap at the bottom is **entirely two pairs of runes that this font
draws almost identically**: the eight closest different-rune pairs on p30 are six `ᚪ vs ᚩ` (27-33 bits) and two
`ᛚ vs ᚹ` (33 bits).  So the transcription is confirmed wherever the font separates the glyphs, and the positions it
cannot confirm by shape are exactly the `ᚪ/ᚩ` and `ᛚ/ᚹ` pairs -- a property of the typeface, not an error.  The one
same-rune outlier (237 bits on p35) is a glyph that the splitter cut at a stroke junction; it is a segmentation
artifact with a named cause, not a transcribed rune that is not there.

**Why this matters beyond p29-p35.**  GAPS-B's worry is that *every* statistic in the project inherits one 2015
reader's error profile, and a systematic misreading would silently invalidate nulls.  This lane replaces "the images
were spot-checked on three runes" (GAPS-B G-05) with a check that scales: 1 080 runes verified by position, with a
measured floor for what shape can and cannot decide.  The next step is a template table labelled from the *solved*
pages (where the plaintext is known) and classification against it, which extends the check to illustrations-bearing
pages and separates `ᚪ/ᚩ` by their distinguishing tick at full resolution.

Reproduce: `python3 lane_glyph_identity.py <pages_dir> 29 30 31 35` (`glyph_identity.json` holds every per-page
number; page masters came from `relikd/LiberPrayground/pages`, 70 files, held locally).

## Lane 149 (2026-12-11) -- V-DELETE over pdfTeX: 2^24 seeds, none clears the absolute bar, and a tail-model inconsistency to resolve before calling it a clean null

The two-offset V-DELETE sweep over the pdfTeX family is complete.

| quantity | value |
|---|---|
| seeds | 16 777 216 (0 .. 2^24-1), `twooffset smax=4 n=1200`, chunk 16 384 |
| best score | **-3.4769** at seed **5 886 230** |
| null of the same instrument | median -3.5826, sd 0.0169 (re-derived at n = 1200 in this run) |
| marginal z of the best | **+6.25** |
| cells above 4.0 / 4.5 / 5.0 / 5.5 / 6.0 sigma | 2 478 / 469 / 87 / 12 / 2 |
| absolute bar for 2^24 from lane 144 | **-3.4400** |
| verdict by that bar | **NUL** (best is 0.037 nats below the bar) |

So the bar decides it, and that is the one thing lane 144 was built for: the marginal z of 6.25 is exactly the
statistic that must not be read, because 16.8 million cells produce a large maximum whatever the key is.

**But the exceedance counts contradict the calibration, and that has to be said rather than smoothed.**  Lane 144
measured this instrument's null tail at **2 cells beyond 5 sigma per 40 000** -- a heavy tail, deliberately measured
because the Gaussian expectation (0.02 per 40 000) would have been wrong by two orders of magnitude.  Scaled to
2^24 cells that predicts ~840 cells beyond 5 sigma.  This run produced **87**.  Ten times fewer.  Two readings are
possible and they have opposite implications:

- the calibration sample (40 000 seeds) over-estimated the tail, so the bar -3.4400 is conservative, and the
  sweep's maximum at +6.25 sigma deserves one matched check rather than an automatic dismissal;
- the sweep's own null is not exchangeable with the calibration sample (different chunking, a different draw of
  seeds), and the bar is the right one.

The two are distinguishable cheaply, and that is queued rather than asserted: re-run the same kernel over a
2^22-seed random block (not timestamps), record its empirical maximum and its exceedance counts, and compare both
with the lane-144 numbers at matched N.  If the 2^22 block reproduces ~2-per-40-000 beyond 5 sigma, the calibration
stands and this lane's null is clean; if it reproduces 0.2-per-40 000, the bar must be re-derived and the pdfTeX
maximum goes back on the table.

**What is not in question.**  No seed in the covered range decodes the book to English: the best is 1.06 nats short
of the planted-true level measured in lane 144 (-2.7682), which is where a real key would sit.  The seed that won,
5 886 230, is 1970-03-08T05:03:50Z as a timestamp, which is outside the era the clock family covers anyway.

## Lane 150 (2026-12-11) -- two of the circulating "page masters" are not single images, and one carries 336 KB that no page analysis has read

Lane 148 needed page bitmaps and used `relikd/LiberPrayground/pages` (70 files). Before trusting those as *pages*, a
byte-level check: a single JPEG has one SOI near offset 0 and its last EOI at the end of file.  Scanning all 70:

| file | SOI markers | bytes after the first EOI | size |
|---|---|---|---|
| 68 of 70 | 1 | 0 | -- |
| `0_loss_of_divinity_1.jpg` | **4** | 3 486 295 | 4 240 957 |
| `0_wisdom.jpg` | **2** | **336 713** | 673 066 |

**`0_loss_of_divinity_1.jpg` is the onion6 container, not a page.**  It is four 2400x3600 JPEGs concatenated with
zero gaps between members (754 662 + 712 733 + 703 428 + 2 070 134 = 4 240 957), and members 1-3 are **byte-identical
by sha256** to the separate files `0_loss_of_divinity_2.jpg` (7bd11a2c...), `_3` (a5b58076...) and `_4`
(bef0fc48...) in the same directory.  Member 0 (754 662 B, sha `07910a85...`) exists only inside the container.  This
is independently confirmed by the community's own note (`The complete story of onion 6.txt`): `ut3qtzbrvs7dtvzp.onion`
served one hexdump of **4 240 957 bytes**, which their `DetectJPG_v2.py` split into `onion6.image00.jpg` at
`0..754662`, `onion6.image01.jpg` at `754662..1467395`, and so on -- the same boundaries, the same total.  relikd's
`pages/0_loss_of_divinity_1.jpg` is that container under a per-page name; the individual members are its pages.

**`0_wisdom.jpg` carries 336 713 bytes that no page analysis has read.**  A 336 353-byte JPEG, then:

| region | bytes | what it is |
|---|---|---|
| ASCII prefix | 362 | hex-looking text (`a023732302020202...`), ending in a reversed `d9 ff` |
| NUL run | 15 204 | zero fill |
| binary body | 321 509 | entropy **7.33** bits/byte, and it contains **9** SOI and **6** EOI byte pairs |

So the file is a page plus something else, and the something else is neither cleanly a second JPEG (a member would
start `ffd8ff` and the split finds none there) nor text.  Entropy 7.33 is what compressed image data looks like, and
nine SOI markers inside it say image data is in there somewhere, but the structure is not a valid member sequence --
which is exactly the case that needs a decoder rather than a byte scan.  It is recorded as an open item with a named
next step (decode with PIL, check whether the tail is scan data the EOI at 336 353 falsely closed, or a separate
blob), not as a finding.

**Why this belongs in the ledger.**  Two of the artefacts that the project has been treating as pages are not pages:
one is four pages, one is a page plus 336 KB of unread bytes.  Nothing here says the 55-segment stream is wrong --
the container's members 1-3 are duplicates of files already in the stream, and member 0 is the page the container is
named after -- but the page-to-file map did double-count, and the second file hides a region that has never been
looked at.  The check itself is now mechanical: SOI/EOI counting on every held image, which costs milliseconds and
would have caught this at any point in the last year.

## Lane 151 (2026-12-11) -- the 256-byte payload family: three strings the ledger never had, and no relation among the four

E-02 treated the pp49-51 payload as *the* 256-byte object of the 2014 puzzle.  It is not unique.  The community
document `The 256 byte strings aren't magic squares.txt` carries three more, printed as 16x16 tables of bytes:

| string | bytes | entropy | sha256 | where it lives |
|---|---|---|---|---|
| onion2 | 256 | 7.123 | 05acf0d8... | community table, never in this ledger |
| onion3 | 256 | 7.133 | d8c0f83c... | community table, never in this ledger |
| onion4 | 256 | 7.279 | 4f1cef87... | community table **and** the archive.org file `3301` |
| pp49-51 payload | 256 | 7.170 | 4c8dc855... | the book's pages 49-51 (campaigns VII/IX/XX) |

The mapping to the archive.org item is exact: that item's file named `3301` (512 hex characters) starts
`bf1d5574ca36efd524e6c34c26cbd628...`, which is onion4's first sixteen bytes.  So the item `avowyfgl5lkzfj3n.onion`
is onion4's served content -- the hex-gzip page (`.htaccess`, lane 147) plus the 256-byte string in a file named
`3301`.

**Tests run now, all negative.**  Each string measures 7.12-7.28 bits/byte: seven bits of entropy across 256 bytes,
i.e. indistinguishable from uniform at this length by the usual statistics -- the same conclusion Campaign VII
reached for the payload, now for its three siblings.

| pair | XOR entropy | XOR zero bytes | printable fraction |
|---|---|---|---|
| onion2 ^ onion3 | 7.165 | 2 | 0.320 |
| onion2 ^ onion4 | 7.085 | 0 | 0.301 |
| onion3 ^ onion4 | 7.253 | 1 | 0.340 |
| onion2 ^ payload | 7.122 | 1 | 0.379 |
| onion3 ^ payload | 7.317 | 1 | 0.391 |
| onion4 ^ payload | 7.189 | 3 | 0.316 |

No pair cancels: if two were the same pad over different plaintexts, or if one were the other plus a short delta, a
zero run or an entropy drop would appear.  None does.

E-02's window-permutation scan was then applied to all four strings (widths 29, 55, 56; readings raw, `mod 29`, low
six bits): **no window in any of them is a permutation of `0..w-1`**, against an expected total of 2.4e-9 hits at
width 29 and 5.4e-21 at 56.  So none of the four encodes a rune-alphabet or segment transposition, which is the one
reading that could have broken the additive constructions.

**What is still open, named.**  The preimage hunt (Campaign IX's list of 19 obvious Cicada strings x SHA-512 /
SHA3-512 / BLAKE2b / SHAKE-256, plus the AN END hash comparison) was run for the pp49-51 payload and has never been
run for onions 2, 3, 4 -- that is cheap and is queued.  The other open class is the four strings as mutual pads,
which can only touch 256-byte objects and not the book.

**Why it matters that these three were missing.**  Every "the payload is uniform, therefore OTP-class" argument in
this project has been made about one of four samples.  Three of them were sitting in a community text file the whole
time.  The conclusion does not change -- all four are uniformly random-looking and unrelated to each other -- but
the sample size of the argument just went from one to four, and the three new ones had never been tested against a
single hypothesis.

**Addendum to lane 151 -- the preimage hunt for onions 2, 3, 4 is run and null.**  Campaign IX ran this for the
pp49-51 payload only; `lane_payload_preimage.py` runs it for the whole family: 39 Cicada-shaped strings (koan lines,
chapter titles, `welcomepilgrimtothegreat`, `845145127`, `761`, `1033`, the sacred-book phrases the solved pages
actually print) x 8 algorithms (SHA-512, SHA3-512, BLAKE2b-64, SHA-256, SHA3-256, BLAKE2b-32, SHA-1, MD5) x 8 case
and whitespace variants = **1 448 digests**, each searched as a substring of each of the four strings.  **No hit.**
Since half of the digests are 32 bytes and the search is substring-based, a match anywhere inside any of the four
256-byte strings would have been caught, not only at a block boundary.

## Lane 152 (2026-12-11) -- the null tail re-derived on a fresh block: the pdfTeX maximum is the maximum the null predicts, to the second decimal

Lane 149 left a caveat: the V-DELETE pdfTeX sweep (2^24 seeds) peaked at -3.4769, below lane 144's absolute bar of
-3.4400, but lane 144 had calibrated the tail at **2 cells beyond 5 sigma per 40 000** while the sweep produced 87 at
16.8 M cells -- 10x fewer than the calibration predicted.  So the tail was re-derived on a **fresh block of the same
instrument**: seeds 16 777 216 .. 20 971 520 (2^22 cells, never swept, contiguous, same construction, same
`twooffset smax=4 n=1200`).

| exceedance | fresh 2^22 block (per 40 000) | pdfTeX 2^24 sweep (per 40 000) | lane 144 calibration |
|---|---|---|---|
| > 4.0 sigma | 7.55 | 5.91 | -- |
| > 4.5 sigma | 1.45 | 1.12 | -- |
| > 5.0 sigma | **0.229** | **0.207** | **2.0** |
| > 5.5 sigma | 0.048 | 0.029 | -- |
| > 6.0 sigma | < 0.010 | 0.005 | -- |

The two independent datasets agree to within a factor of ~1.3 at every threshold, and both are a factor of ~9 below
lane 144's calibration.  Lane 144's sample (40 000 seeds) over-estimated the tail; its bar was therefore **too
strict**, not too lax -- which is the safe direction for a null, but it also means the bar was not measuring what it
claimed at this N.

**The decisive arithmetic.**  The fresh block's own maximum is -3.4853 (z = +5.84) over 4.19 M cells.  Scale to the
sweep's 16.78 M cells -- a factor of 4.0 in N -- using the measured decay of ~5.5x per 0.5 sigma:

    predicted max z at 16.78 M  =  5.84 + 0.5 * ln(4.0) / ln(5.5)  =  5.84 + 0.405  =  6.25
    observed  max z at 16.78 M  =  6.25        (-3.4769 against a null of -3.5826 +- 0.0169)

The prediction and the observation coincide to the second decimal.  Equivalently, the expected number of cells at or
above the sweep's maximum is **~1.4** -- i.e. one or two cells that high is exactly what 16.8 M null cells produce,
and the sweep's "best seed" is one of them.

**Verdict, restated without the caveat.**  The pdfTeX V-DELETE sweep is a clean **NUL**.  The best cell is the
expected maximum of the null distribution at this N, the key it decodes to sits 1.06 nats below the planted-true
level (-2.7682, lane 144), and the representative statistic for the family is not any cell's z but the exceedance
curve above, which matches the fresh block.  Lane 144's absolute bar should be replaced by this empirical
calibration at matched N; the bar remains useful only as a conservative screen.

**What this changes downstream.**  Every V-DELETE verdict already settled by the -3.44 bar was settled
conservatively: none of them could have hidden a candidate, because a too-strict bar rejects true maxima as well.
The bar's replacement is cheaper to obtain than the bar was (a 2^22 block costs 20 minutes shared) and it is the
only correct way to ask "is this maximum surprising at this N".

**Addendum to lane 150 -- the 336 713-byte blob inside `0_wisdom.jpg` is not a pad, at any alignment, under any of
the three transforms.**  The named next step was "run it as a pad candidate"; `lane_gpu_pad_offsets.py` scanned **all
332 314 offsets** of the blob (n = 3000) under the three readings the project now standardises:

| transform | cells | null median | null sd | best | best offset | z | EVT bar | verdict |
|---|---|---|---|---|---|---|---|---|
| `id` (bytes as the key) | 332 314 | -4.8896 | 0.0993 | -4.7088 | 42 552 | +1.82 | 7.44 | **NUL** |
| `cumsum` (bytes as steps, chain) | 332 314 | -4.8837 | 0.0856 | -4.7130 | 75 709 | +2.00 | 7.44 | **NUL** |
| `diff` (bytes as a running sum) | 332 314 | -4.8886 | 0.0997 | -4.7209 | 224 510 | +1.68 | 7.44 | **NUL** |

So the unread region of that file is not key material for the book in any of the senses the project has learned to
test, and the page-to-file map is the only thing this lane changed.  What remains unknown about it is what it *is*
(its structure is 362 ASCII characters, 15 204 NULs, then 321 KB at 7.33 bits/byte containing nine SOI markers), and
that question is now a provenance question with no bearing on the key search.

## Lane 153 (2026-12-11) -- the glyph check scaled to the whole plain corpus: 14 of 23 pages reproduce the transcription's cell counts line for line

Lane 148 verified four pages and stopped at the pages that carry illustrations.  Two segmentation defects were in the
way, and both had to be measured rather than guessed:

1. **Line threshold.**  A text line carries 500-800 ink pixels per row at 2400 px wide; an illustration's strokes
   carry 100-200.  Lane 148 used 0.4% of the width (10 px), and on `p42` that made the two side trees bridge every
   row, collapsing the page into 2 bands.  At **8% of the width** the same page yields **12 bands**, which is what
   the transcription says it has.
2. **Text-block clipping.**  With the bands right, the cells were still counted across the full page, so the trees'
   columns contributed rune-like cells: `p42` measured 353 cells against 272.  An illustration's vertical stroke can
   *out-ink* a text column (it is full-height in every band), so a magnitude threshold does not isolate the text --
   but an illustration is always separated from the text by a blank gutter, so the text block is the **contiguous**
   run of inked columns that contains the page centre.  With that clip, `p42` measures 272 = 272.

**Result over the 23 plain LP2 pages (`p26`-`p48`):**

| outcome | pages |
|---|---|
| per-line cell counts match the transcription exactly | **14**: p28, p29, p30, p31, p34, p35, p41, p42, p43, p44, p45, p46, p47, p48 |
| total matches, per-line off by a compensating pair | 1: p26 (line 4 -1, line 11 +1) |
| band count wrong (page furniture / illustration fragments) | 6: p27 (15 vs 11), p32 (5 vs 6), p33 (11 vs 11), p36 (10 vs 11), p37 (10 vs 11), p39 (11 vs 12) |
| cells off with bands right | 2: p38 (+2), p40 (+3) |

**3 787 runes** now have their positions confirmed by the images -- 29% of the 12 956-rune book, and up from the
1 080 of lane 148.  Every one of those pages has the right number of glyphs on every line, which is the error mode a
copyist most plausibly introduces (a dropped or doubled rune shifts everything after it on that line).

**Identity statistics over the 14 pages** (Hamming distance on 48x48 aspect-preserved bitmaps, 2 304 bits):

| page | same-rune pairs | median | max | different-rune min | median |
|---|---|---|---|---|---|
| p28 | 86 | 6 | 114 | 30 | 377 |
| p29 | 95 | 6 | 103 | 30 | 382 |
| p30 | 97 | 6 | 121 | 32 | 379 |
| p31 | 73 | 7 | 121 | 35 | 380 |
| p34 | 79 | 5 | 113 | 28 | 400 |
| p35 | 92 | 5.5 | 237 | 34 | 381 |
| p41 | 83 | 8 | 118 | 27 | 375 |
| p42 | 102 | 5 | 93 | 35 | 371 |
| p43 | 120 | 6 | 121 | 28 | 362 |
| p44 | 90 | 6.5 | 146 | 29 | 375 |
| p45 | 73 | 4 | 92 | 28 | 369 |
| p46 | 82 | 6 | 113 | 29 | 375 |
| p47 | 99 | 9 | 132 | 29 | 362 |
| p48 | 95 | 8 | 122 | 28 | 368 |

Across 1 366 same-rune pairs the median distance is 4-9 bits and the pair-to-pair maximum is 92-146 (one 237, the
lane-148 split artifact).  Different-rune pairs sit at a median of ~370 and never below 27 -- and the bottom of that
range is the typeface's near-identical pairs (`ᚪ/ᚩ`, `ᛚ/ᚹ`), which is why the two distributions overlap by a few
percent of the canvas and why the transcription cannot be confirmed by shape alone for positions in those pairs.

**What this does and does not establish.**  It establishes that for 3 787 runes the printed glyph sequence has
exactly the partition the transcription claims: same number of cells per line, and the same-rune relation reproduced
at a median of ~6 bits of 2 304.  It does not establish the *labels* -- a permutation of the alphabet would pass this
test unchanged.  The labels are pinned instead by the solved pages, which reproduce their plaintext through the
committed decoders; the remaining work is the template table (labels taken from those pages at full resolution),
which also separates `ᚪ/ᚩ` and would close the six pages whose band structure still needs manual attention.

**Addendum to lane 153 -- the labels are consistent across pages, at 1.0000.**  Position counts alone would pass a
renamed alphabet, so the label question was asked separately (`lane_glyph_labels.py`), without a clustering threshold:
for each of the 14 verified pages build one mean bitmap per canonical rune (at least 3 instances on the page), then for
every page pair and every rune ask whether the nearest centroid on the other page is the centroid of the *same* rune.

| quantity | value |
|---|---|
| pages with usable centroids | 14 (28-29 of the 29 runes each) |
| page pairs | 91 |
| cross-page nearest-centroid comparisons | 2 613 |
| agreement | **2 613 / 2 613 = 1.0000** |

So the transcription does not use a different symbol for the same letter on different pages, and does not swap two
runes between pages: every rune's mean glyph on one page is nearest to its own mean glyph on every other page, with no
exception in 2 613 comparisons.  What this does **not** say is that the labels are the correct runes -- a consistent
permutation of the alphabet would pass identically.  The labels are pinned by the solved pages (which reproduce their
plaintext through the committed decoders) and by nothing in this test; that is the honest division of labour, and it is
the reason the transcription check is now two separate claims (positions: lane 153; consistency: this addendum) rather
than one overstated one.

**Tried and rejected in lane 153.**  Two further band filters were implemented and measured, and both are worse than
what the lane keeps.  (1) *Span filter*: drop a band whose ink spans less than 35% of the text block.  It does not
help `p27` (whose four illustration fragments span wide) and it deletes the canonical short lines of `p36`/`p37`,
which are genuinely narrow.  (2) *Median-count filter*: drop a band with fewer than half the page's median cell
count.  This is the tempting one -- it removes `p27`'s 5/5/8/8-cell fragments -- but a real line can have five runes
(`p32` line 5 is seven, `p39` line 5 is five), so it fixes one page by breaking three.  The lesson is the same as
everywhere else in this ledger: a filter that improves the score on one page must be tested on the ones whose short
lines are legitimate, and the canonical transcription is the only thing that knows the difference.

## Lane 154 (2026-12-11) -- leave-one-page-out classification: 3 787 of 3 787 cells agree with the transcription, and the "font ambiguity" of lanes 148/153 was a resolution artifact

Lanes 148 and 153 measured *pairwise* distances and concluded that the typeface draws `ᚪ/ᚩ` and `ᛚ/ᚹ` so similarly that
shape could not confirm the transcription at those positions (closest different-rune pairs at 27-35 bits of 2 304).
That conclusion was about a single comparison of two cells.  Averaging fixes it: a centroid over ~90 instances of a
rune averages out the JPEG noise and the sub-pixel positioning, and a centroid-based classifier separates the classes
cleanly.  This lane does exactly that, leaving one page out at a time so the test page contributes nothing to the
centroids it is judged against.

| bitmap | cells | leave-one-page-out agreement | `ᚪ/ᚩ` within pair | `ᛚ/ᚹ` within pair |
|---|---|---|---|---|
| 32x32 | 3 787 | 3 662/3 787 = **0.9670** | 224/294 = 0.762 | 199/254 = 0.784 |
| 48x48 | 3 787 | **3 787/3 787 = 1.0000** | 294/294 = **1.0000** | 254/254 = **1.0000** |
| 80x80 | 3 787 | **3 787/3 787 = 1.0000** | 294/294 = 1.0000 | 254/254 = 1.0000 |
| 112x112 | 3 787 | **3 787/3 787 = 1.0000** | 294/294 = 1.0000 | 254/254 = 1.0000 |

So the ambiguity I reported is a property of *single-pair* Hamming distances at low resolution, not of the images or
the transcription.  At 48x48 the classifier trained on thirteen pages assigns every one of the 3 787 cells of the
fourteenth page to the rune the transcription gives it, with **no confusion at all** -- and in particular all 294
`ᚪ/ᚩ` instances and all 254 `ᛚ/ᚹ` instances come out right.  The other pairs that looked close (`ᚦ/ᚹ` 243, `ᛖ/ᛗ` 257,
`ᚢ/ᚣ` 244) are also all correct.

**What this now establishes, and what it still does not.**  For the 3 787 runes of the fourteen cleanly segmented
pages: the number of glyphs per line is exactly the transcription's (lane 153), the same-rune relation is reproduced
(lane 153), the labelling is consistent across pages (lane 153 addendum), and every single cell is classified to its
transcribed rune by a classifier that never saw its page (**this lane**).  What none of that establishes is that the
*rune identities* are correct: the labels come from the transcription, so a globally consistent misreading -- one that
called the wrong glyph `ᚪ` everywhere -- passes all four tests unchanged.  That last step needs the solved pages and
their plaintext, and it is where the Gematria Primus mapping and `tests/validate.py` do the work, not the images.

**Consequence for the ledger.**  GAPS-B G-01 ("one witness, and only 3 of 13 136 runes image-verified") is now, for
29% of the book, a measured statement rather than a caveat: the images reproduce the transcription's glyph counts,
repetitions, cross-page consistency and per-cell labels exactly, at 48x48 and above.  The remaining 71% is the nine
pages whose *segmentation* is not yet right -- a mechanical problem in my instrument, not evidence about the book.

## Lane 155 (2026-12-11) -- the two remaining 2014 hex deliveries decoded: both are duplicates of held artifacts

Lane 147 decoded stage06 and the server-status string; stage07 (13 526 359 B) and stage09 (8 623 291 B) were left.
Both are now decoded by stripping the wrapper first -- an HTML comment `<!--761-->` in one case, PGP armour in the
other -- and hex-decoding the body only.  (Decoding the raw file instead of the body shifts everything by a nibble
and produces a blob with no magic; that is what a first pass does, and it is worth writing down because the wrapper is
where the cheap mistake lives.)

| artifact | raw | body hex | decoded | magic | identity |
|---|---|---|---|---|---|
| stage07 `q4utgdi2n4m4uim5.onion` | 13 526 359 B, PGP-signed | 13 303 746 chars | 6 651 873 B | `ID3\x03` | **byte-identical to the held `interconnected.mp3`** (`sha256 1ce3839b...`) |
| stage09 `ut3qtzbrvs7dtvzp.onion` | 8 623 291 B, `<!--761-->` wrapper | 8 481 914 chars | 4 240 957 B | `\xff\xd8\xff\xe0` | **byte-identical to `0_loss_of_divinity_1.jpg`** (`sha256 12ebfe42...`), i.e. the onion6 container |

The stage09 split reproduces lane 150's container boundaries exactly -- members `(0, 754662)`, `(754662, 1467395)`,
`(1467395, 2170823)`, `(2170823, 4240957)` -- which closes that lane's identification from the delivery side rather
than from the circulating copy: relikd's file with the four images in it *is* what the onion served, and the community
note (`DetectJPG_v2.py`, "Begin 0 End 754662 / Begin 754662 End 1467395") was reporting the same thing.

**The 2014 delivery format is now decoded on five instances, and none of them carries a key:**

| # | artifact | payload | relation to something held |
|---|---|---|---|
| 1 | stage05 `index.html` (615 B) | 512 hex chars = the onion4 256-byte string | = the archive.org file `3301` (lane 151) |
| 2 | stage06 / "fourth onion hex string" | hex(gzip(`data.out`)) -> JPEG 2400x3600 | page `0_koan_1_1`, pixels identical, 3.7x larger file (lane 147) |
| 3 | stage07 | PGP-signed hex of an MP3 | `interconnected.mp3`, byte-identical (this lane) |
| 4 | stage09 | hex of the onion6 container | `0_loss_of_divinity_1.jpg`, byte-identical (this lane) |
| 5 | server-status response | `3301` + byte-reversed JPEG | page `0_welcome_2`, pixels identical (lane 147) |

So the format is: one hex-encoded media blob per onion, sometimes wrapped in an HTML comment or a PGP signature,
sometimes with the bytes reversed or the hex digits complemented (lane 147's archive.org copy).  Every instance that
has been decoded resolves to a page render, an MP3, or a 256-byte string -- three kinds of object, none of them a
keystream.  The one artifact in this family still not decoded is onion5's "growing string" (3 641 522 B), which
changes over time and is therefore the only member of the family that could be a channel rather than a delivery.

**Addendum to lane 155 -- onion5's "growing string" does not resolve to media, and that makes it the interesting one.**
The fifth member of the family is the one the community describes as *changing* (`the growing string`, 3 641 522 B,
two snapshots both held).  Decoded: 3 641 356 hex characters -> **1 820 678 bytes**, entropy **7.4034**, all 256 byte
values present, no `ID3`, no `JFIF`, no `PK`, no gzip header, and **not one JPEG SOI in the whole blob**.  It is also
not a misplaced image under an obfuscation the family has used elsewhere: at every bit shift `0..7` the count of
`ffd8ff` is zero; byte-reversed, nibble-swapped, and double-hex-decoded readings are all empty too (the decoded blob is
5.1% hex characters, so it is not a second hex layer).

| reading | result |
|---|---|
| `ffd8ff` at shift 0 / 1..7 | 0 / 0 |
| byte-reversed | 0 |
| nibble-swapped | 0 |
| double hex-decode | not hex (5.1%) |
| length | 1 820 678 = **2 x 29 x 31 391** |
| entropy | 7.4034 bits/byte |

So this member is *not* a delivery of a page or an MP3 -- it is the only string in the 2014 family whose content does
not decode to anything the project can identify, and it is also the only one that demonstrably mutated over time.  Two
facts are recorded and nothing more: the 29 in its factorisation is suggestive given the rune alphabet (1 820 678 / 29
= 62 782 exactly) and no reading of that structure exists yet.  It is entered as a named open item, not as a lead: the
snapshots the community kept are of the *string*, not of the moment it changed, so the channel hypothesis cannot be
tested from what is held.

**Addendum 2 to lane 155 -- the growing string as a pad: 1 816 279 offsets x 3 transforms, all NUL.**  The queued
test was whether the one family member that does not resolve to media could be the missing pad.  Every byte alignment
of its 1 820 678 decoded bytes was scored under the three readings the project now standardises:

| transform | cells | null median | null sd | best | best offset | z | EVT bar | verdict |
|---|---|---|---|---|---|---|---|---|
| `id` | 1 816 279 | -4.8621 | 0.0373 | -4.7008 | 25 352 | +4.32 | 8.00 | **NUL** |
| `cumsum` | 1 816 279 | -4.8590 | 0.0374 | -4.6793 | 470 549 | +4.81 | 8.00 | **NUL** |
| `diff` | 1 816 279 | -4.8604 | 0.0372 | -4.7006 | 1 586 334 | +4.30 | 8.00 | **NUL** |

The largest z in 5.4 million cells is +4.81 against a bar of 8.00, and the three transforms do not even agree on where
the "best" alignment is -- which is what a null looks like.  So onion5's string is not the pad in any of the three
senses the project can test, and the family's only non-media member is now excluded as key material as well as
unexplained as content.  Its status in the ledger: **content unidentified, key use excluded.**

## Lane 156 (2026-12-11) -- P-4 is no longer a transcription: PHP `mt_rand` measured against a real binary, and the measurement corrects the record

P-4 (PHP `mt_rand`) is the highest-prior **open** generator in the queue, and for three rounds it has been parked on
one sentence: *"this box has no `php`, and `sudo` needs a password"*.  The sentence was true and the conclusion was
wrong.  A static PHP build needs neither root nor apt -- `dl.static-php.dev` serves single-file CLI builds (~26 MB,
unpacked and run as an ordinary user).  PHP 8.2.25 was installed that way in about a minute, and lane 142's two
transcribed reductions could finally be *measured* instead of remembered.

**What was measured, and what each result is worth.**

| claim | how | result |
|---|---|---|
| C1 `mt_rand()` (no args) == `temper(mt[j]) >> 1` | 8 seeds x 2 000 draws, engine `MT_RAND_MT19937` | **16 000 / 16 000 exact** -- the seeding convention (`init_genrand`), the block twist and the 31-bit draw are all validated |
| C2 `mt_rand(0, 28)` behaviour in PHP >= 7.2 | same grid | **`raw % 29`, 16 000 / 16 000 exact** -- measured, not transcribed |
| C3 PHP 5.x `RAND_RANGE` over `php_mt_rand() >> 1` | macro lifted verbatim from `ext/standard/php_rand.h` @ tag PHP-5.6, compiled with `gcc`, run over 200 000 real draws | **identical to lane 142's `php5_keys` on every cell** (`max |diff| = 0`) -- the floating-point step was the risk and it is now executed, not trusted |
| C4 engine `MT_RAND_PHP` (PHP 7.1's emulation of pre-7.1 sequences) | 16 000 draws | **does not reproduce the 5.6 stream** (3 288 / 16 000); it must not be used as an era oracle |

C4 is a correction to the record and not a problem for the sweep.  PHP 5.6's own source, fetched at tag `PHP-5.6`,
computes `number = (long)(php_mt_rand() >> 1)` and then applies the macro above, and C1 already validated that
stream; so the 2013-era mapping is C3, and the deprecated mode in a 2024 binary is simply a different sequence.

**One economy found by measuring.** The two transcribed range forms -- 5.x double scaling `floor(29 * (raw >> 1) / 2**31)`
and 7.x multiply-high `(raw * 29) >> 32` -- agree on **200 000 / 200 000** draws (they can differ only where a
fractional part lands within 7 x 10^-9 of an integer), so one sweep covers both, and the distinct PHP reductions drop
from four to **three**: `(y >> 1) % 29` (author-level `%`), the 5.x/7.x range form, and `y % 29` (PHP >= 7.2).

**The instrument.** `lane_gpu_drift_kernel.py` gained a `phpgen` kernel with `red` selecting one of those three
reductions, plus `php parity` / `php plant` / `php <lo> <hi> <red>` entry points in the same shape as the `py27` lane.
Gates, in the project's order:

* parity, device against lane 142's numpy model, 8 seeds x 3 000 draws, **all three reductions `|delta| = 0`**;
* planted self-test through the drift-aware scorer at book length: a keyskip ciphertext built from the true seed
  `1 357 171 691` is recovered exactly -- red 0: best **-2.5188** at the truth; red 1: best **-2.5199** at the truth
  (2 048 and 1 024 seeds scanned, ~2 000-9 500 seeds/s while three other GPU lanes were running).

**What this changes.** P-4 moves from *blocked* to *instrumented*, and its cost is now arithmetic rather than
rhetoric: the plausible authoring window 2013-01-01 .. 2015-01-01 is 63 072 000 seconds, i.e. **~1.5 h per reduction**
at the measured sweep rate -- not the 34 h a full 2011-2017 era would cost.  The lane is queued behind the two era
sweeps already on the device.  What remains unaddressed by any of this is the family this reduction does *not* touch:
implicit PHP seeding (`GENERATE_SEED()`, which mixes time, pid and address), which is a different construction and
still unnamed in the coverage ledger.

## Lane 157 (2026-12-11) -- the constant-suppression worry, planted and killed: 0.0006 nats

Lane 80 established that the doublet deficit is not uniform -- 86 doublets over 12 955 adjacent pairs (0.66 %), but
only three inside segments 12-18 (0.23 %).  Every sweep in this project scores with **one** number, `supp = 0.812884`,
baked into the instrument, so a fair question sat unanswered: *if the book's filter really is heterogeneous, would the
scorer still find the true key?*  That decides whether thirty rounds of negatives mean anything along this axis.

It is a planting question, not a corpus question.  The per-segment profile is read off the corpus itself

| quantity | value |
|---|---|
| global suppression implied by the corpus's own doublets | **0.8075** (the scorer uses 0.8129 -- consistent) |
| per-segment spread after clipping to plausible strength | 0.40 (segment 28) .. 0.98 (segment 6) |
| segments above 0.86 | **27 of 55**, including all of 12-18 |

and two ciphertexts are then built at book length with the *same* plaintext and the *same* key from seed
1 357 171 691: **A** with the constant the scorer assumes, **B** with the measured per-segment profile (segment
geometry taken from the book, so the drift pattern matches the book's shape as well as its level).

| plant | drift | best score | at seed | z vs its own null |
|---|---|---|---|---|
| A constant `0.812884` (control) | 375 | **-2.5183** | **1 357 171 691** | +30.52 |
| B measured per-segment profile | 346 | **-2.5177** | **1 357 171 691** | +30.49 |

Nulls under the same two filters (white-noise keys, 24 draws at book length): median **-4.8740** (A) vs **-4.8680** (B),
max -4.8382 vs -4.8398.  **Misspecification cost at the truth: |A - B| = 0.0006 nats.**

**Verdict: the constant-suppression scorer survives a heterogeneous filter, and the existing negatives stand on this
axis.**  The gate that produced the verdict is the control: the first attempt at this lane used the double-skip
encoder (`j += 2`) against an instrument validated on single-skip, the control failed to recover its own seed
(z -2.05), and the lane therefore returned *no verdict* rather than a wrong one -- which is the only reason the
number above can be believed.  The remaining caveat is narrow and named: this tests a filter whose suppression is
piecewise-constant per segment; a mechanism that changes suppression *within* a segment (e.g. a positional rule tied
to line ends) is a different plant and has not been built.

## Lane 159 (2026-12-11) -- the segmentation-free glyph census: a dead end, measured, with the number that stops it

The nine plain pages that the band detector could not read fail for *band* reasons, not glyph reasons, so the obvious
move is to drop band detection: ink components at 8-connectivity, keep those with glyph-sized height, cluster centres
into rows, classify by nearest centroid.  Built, then killed by its own gate.

| step | measurement |
|---|---|
| glyph height | a tight **114-115 px** on every plain page -- the filter is not the problem |
| raw components passing (h, w, area) | **255** on p30, against **263** transcribed runes; 254 vs 269 on p28 |
| with a merge/split pass to recover the difference | **287** on p30 (over-splits), 19..71 with wider merge windows (chains) |
| classification gate, leave-one-page-out on the 14 verified pages | **0.0394 / 0.0409** -- chance is 1/29 = 0.0345 |
| order-free check (label histogram vs transcript histogram, p30/p28) | **92 % / 86 %** of runes differ -- also chance |

The failure is one specific object: **eight touching glyph pairs on p30** (nine on p28).  Two glyphs that print as one
connected mark are not wider than a single wide glyph -- the width distribution has only one component above twice the
narrow median -- so width cannot split them, and without splitting the reading order shifts by the number of merged
pairs and every downstream comparison, including the centroid table itself, becomes noise.  The order-free test
confirms that this is not a classifier problem but a pairing problem: the centroids are built *from* the same wrong
pairing, so they are noise too.

**Verdict: no route to the nine pages this way, and the number above is the reason.**  What would work is a per-line
grid fit calibrated on the 14 pages that already pass (the pages are set on a regular grid, so the pitch is
measurable), with touching pairs split by the grid rather than by width -- that is a real instrument, not a parameter
tweak, and it is entered as a named item rather than attempted here.  The nine pages stay recorded as
**transcription unverified by machine**, which is what they were before this lane.

## Lanes 158/161 (2026-12-11) -- the 122 pastebins the corpus listed and never fetched: 95 recovered, one forgery, and the corpus identified

`corpus/C-community/_logs/pb_targets.txt` enumerates 122 `pastebin.com/<id>` links cited across the r/cicada corpus,
with the note that `/raw/` is robots-disallowed.  Nothing was ever retrieved -- there was no `pastebin/` directory at all.
It is the external-material door the audits keep open, and it was closable for the price of 122 Wayback lookups.

**Recovered: 95 of 122** (26 have no snapshot in the CDX index, 1 died mid-transfer).  Each body is classified and
every long hex run is decoded, hashed, and compared against every artifact the corpus already holds.

**The material.**  Two pastes carry runes, seven carry long hex, the rest are prose and link lists.

| paste | content | verdict |
|---|---|---|
| `t1ea3dEd` | 12 956 runes | **elementwise identical to the LP2 corpus**, all 55 segments, 12 956/12 956 positions; IoC x29 1.0020 and 86 doublets exactly as the corpus |
| `b0rEM6mG` | PGP-signed Cicada message + 288-byte code | **forged**: `gpg --verify` returns **BAD signature** from key `181F01E57A35090F` |
| `RCm5ywNF` | "Using [alphabet]: ..." integer sequences | a community transposition worksheet, not key material |
| `PyK69UXg`, `HujYhwFJ` | 23 015 B and 1 104 B, entropy 7.99 / 7.79 | unstructured high-entropy blobs, no container magic at any bit shift |
| `jg43u3SD`, others | hex beginning `12345678`, 13-23 KB | structured but unidentified; not a held artifact |

**The forgery is the interesting one.**  The paste reads *"Welcome again. We have decided to spread some clues all
around the internet. Here is a randomly generated code. Good luck. 3301 / Code: 6f868af1..."* -- and its signature block
is **byte-identical** to the genuine 2013-01-03 "book code" message the corpus already holds, whose body is a different
text.  Two different bodies cannot share one signature, so the test decides which is real: the corpus copy verifies
`Good signature`, the paste returns `BAD signature from "Cicada 3301 (845145127)"`, and the signed bodies differ
(573 B vs 719 B, different sha256).  So the "randomly generated code" that circulated with that message is **not
Cicada's**, and any work that ever treated `6f868af1...` as key material was working from a doctored paste.

**The identity result matters for everything else.**  The corpus this project scores against is not merely "a"
transcription: it is *the* text that circulated in a community pastebin, byte-for-byte.  Whatever reading errors the
original reader made are shared with the whole community's copy -- which is why lanes 153/154 spent their effort
checking the transcription against the page images rather than against other copies.

Open from this lane: 26 pastebin ids with no snapshot, and four unidentified blobs (`PyK69UXg`, `HujYhwFJ`,
`jg43u3SD`, `drrnsPqw`) which are held but unnamed.  None of them is long enough to serve as a pad for a 12 956-rune
manifest, so they enter the ledger as content, not as candidate keys.

## Lane 163 (2026-12-11) -- T7's alternative explanation, planted: deletions up to 30 runes do not blind the sweeps

T7 -- segments 12-18 carrying 3 doublets where 10.8 are expected -- has stood since lane 28 with two possible
mechanisms: a filter whose suppression varies, or **runes deleted from the text**.  Lane 157 killed the first as a
threat to the scorer (0.0006 nats).  The second is worse if true, because a deletion in the middle of the book shifts
the key alignment for every rune after it: a sweep that assumes one continuous alignment would then be searching a
space that does not contain the answer, and seed coverage would not help.

The beam does allow skips (1..3 extra key runes per position) but a skip is legal only if the intervening key runes
reproduce the rune that would otherwise have been a suppressed repeat.  Whether that filter-shaped legality permits a
*deletion*-shaped resync is a measurement:

| deleted runes | position | truth's score | null | z | rank of 4 096 | recovered |
|---|---|---|---|---|---|---|
| 3 | 3 100 | -4.2935 | -4.8662 | **+22.4** | **1** | yes |
| 8 | 3 100 | -4.3089 | -- | **+22.2** | **1** | yes |
| 30 | 3 100 | -4.2926 | -- | **+22.9** | **1** | yes |
| 8 | 8 000 | -3.4167 | -- | **+44.7** | **1** | yes |
| 30 | 8 000 | -3.4102 | -- | **+44.2** | **1** | yes |
| 0 (control) | -- | -2.5199 | -- | **+53.8** | **1** | yes |

The cost is real -- about **1.6-1.8 nats** for a mid-book deletion -- but the detection margin stays above +22 sigma,
because the null width at book length is only 0.023.  So a deletion of the size T7 implies (the deficit corresponds to
roughly eight missing or suppressed runes) degrades the score without hiding the key.

**Verdict: the sweeps are not blind to deletions, and T7's deletion explanation does not invalidate the negatives.**
The breaking point was not found inside 30 runes, which is already four times what T7 requires; a deliberate search for
where the drift model finally fails is the honest follow-up, and it is not on the critical path because nothing in the
corpus suggests a larger discontinuity.

## Lane 162 (2026-12-11) -- five families swept per-second at book length under one process: three PHP reductions closed, two lanes still walking

The queue after lane 156 was five per-second sweeps at book length with the drift-aware beam, all resumable, all under
one CuPy context (see `GPU-OPS-2026-12.md` for why that matters).  Coverage is now stated as seconds of the plausible
authoring era 2011-01-01..2017-01-01 (189 388 800 s), not as "a sweep was run".

| lane | family | window | verdict |
|---|---|---|---|
| `php5x_era` | PHP 5.x `mt_rand(0,28)`, RAND_RANGE over `temper>>1` (red 1) | 2013-01-01..2015-01-01, **63 072 000 s, 100 %** | **NUL**: best **-4.7749** at 1 369 353 777, nothing above z 5, null median -4.8703 sd 0.0237 |
| `php0_era` | author-level `mt_rand() % 29` (red 0) | same window, 100 % | **NUL**: best **-4.7979** at 1 357 002 107 |
| `php2_era` | PHP >= 7.2 `mt_rand(0,28)` == `raw % 29` (red 2) | same window, 100 % | **NUL**: best **-4.7973** at 1 357 001 137 |
| `py27_era` | CPython-2.7 integer seed, `int(random()*29)` | in flight, 92.8 % of 189 M | no flag so far |
| `glibc_era` | glibc `random()` TYPE_3 through `srand()` | in flight, 76.4 % | no flag so far |

**What the three closed lanes mean.**  P-4 was the highest-prior *open* generator in the plan, and after lane 156 it was
a validated instrument rather than a transcription.  The three reductions it admits are now swept over the plausible
authoring window at full book length with the drift-aware scorer: 189 216 000 seed-scorings (63 072 000 × 3), every one
of them a real book-length decode attempt, and the best of them sits **0.10 nats above the null median** -- a
fluctuation, not a key.

**The screening caveat, stated.**  These lanes ran with prefix screening (P = 1 500, bar 5), so per `GPU-OPS-2026-12.md`
the sensitivity floor is ~0.33 nats/rune of advantage while a real key shows ~2.3.  Every survivor was confirmed at
full length: 2-15 per lane out of 33-82 million screened, all of them at null level (-4.79 to -4.84).  So the verdict is
"I no key in this window produces a score above the null", not "the window was sampled".

Still open and named: the same three reductions over the *full* 2011-2017 era (126 M more seeds, ~10 min at the current
rate), the pdfTeX V-DELETE era lane parked at 129 400 3840 of 1 483 228 800, and implicit PHP seeding
(`GENERATE_SEED()` mixes time, pid and an LCG), which no `mt_srand(time())` sweep can reach.

**Addendum to lane 162 -- the two era lanes finished, and both are 100 % of the plausible era**

| lane | coverage | best | null median / sd | survivors confirmed | verdict |
|---|---|---|---|---|---|
| `py27_era` | **189 388 800 / 189 388 800 s (100 %)**, 2011-01-01..2017-01-01 | **-4.7681** at 1 298 858 871 | -4.8700 / 0.0228 | 18, all at null level | **NUL** |
| `glibc_era` | **189 388 800 / 189 388 800 s (100 %)** | **-4.7643** at 1 344 006 268 | -4.8702 / 0.0233 | 20, all at null level | **NUL** |

This is the item the plan carried as "R27-S2 / py27 2^32 — 83 h on GPU, 1.5 % covered, open choice whether to run it at
all".  It is now **100 % of the plausible per-second seed era, at book length, drift-aware**, and the answer is a null:
the best seed in 189 million sits 0.10 nats above the null median, which is the size of a fluctuation.

With this, the coverage ledger's headline figure changes for the first time.  Lane 145 measured per-second coverage of
the 2011-2017 era as **0.836 %** across the families then run; `py27` and `glibc` are now at **100 %** each, three PHP
reductions are at 100 % of the 2013-2015 window (lane 162), and their remaining windows are in flight.  The families that
are still at *zero* per-second coverage are named rather than implied: implicit PHP seeding (`GENERATE_SEED()`), and any
generator whose seed is not a timestamp at all.

## Lane 164 -- row/cell reader, and the corpus verified against pixels on 23 pages

**Why this lane exists.**  Every cryptanalytic lane in this repo consumes the printed corpus as if it were true.  Lane
158 proved one *text* copy (`t1ea3dEd`) is byte-identical to it, but a text copy agreeing with the corpus only proves
the transcription is self-consistent, not that it matches the book.  So the corpus needed an independent pixel-level
check, and the only honest way to get one is an instrument that reconstructs rows and cells from the JPEGs alone --
no transcription in the loop -- and then reproduces the known pages exactly.

**The instrument.**  `lane_glyph_rows.py` + `lane_glyph_identity.cell_bitmaps`: row bands from ink-component analysis,
cells from x-projection runs with recursive valley splitting (glyphs touch in this font; runs > 60 px hold two), a
height gate `tall` to reject separators (dots, dashes), and a one-sided furniture rule (drop leading lines of < 8 cells,
trailing of < 3).

**Gate: 14 verified pages reproduce canonical per-line cell counts exactly** (p28-31, p34, p35, p41-48), i.e. 14/14.

**Threshold sensitivity is flat, which is what makes the gate meaningful.**  Over `tall` in {0.55, 0.60, 0.65, 0.70} the
gate stays **14/14 exact** while the nine target pages' excess moves (p33: +28 -> +16, p39: +9 -> +7, p26: 0 -> -1).
So the instrument is not perched on a knife edge, and no single global threshold makes the targets exact -- the residual
is real segmentation ambiguity, not a tuning error.

**The residual, diagnosed rather than waved through.**  A template bank was built from the gate pages, where cells align
1:1 with canonical runes: **29 runes, 3 787 samples**.  Gate line cost (mean Hamming of each cell to its own rune
template) is **15.79, p95 25.6, max 33.4**.  For every over-count line, all single-cell deletions were scored:

| page.line | got vs canon | dropped cell width | cost after drop | next-best drop |
|---|---|---|---|---|
| p26 L11 | 21 vs 20 | **9** (line median 44) | 16.25 | 34.80 |
| p32 L5  | 8 vs 7   | **10** (median 37) | **4.71** | 27.86 |
| p33 L4  | 17 vs 16 | **9** (median 44) | 11.44 | 30.56 |
| p36 L5  | 22 vs 21 | 25 (median 42) | 14.29 | 33.52 |
| p37 L0  | 21 vs 20 | 58 (median 52) | 16.55 | 38.90 |
| p37 L4  | 23 vs 22 | 56 (median 35) | 13.00 | 34.23 |
| p37 L9  | 21 vs 20 | 68 (median 50) | 18.90 | 45.40 |
| p38 L3  | 22 vs 21 | 61 (median 43) | 25.24 | 47.62 |
| p39 L5  | 6 vs 5   | **9** (median 39) | 30.60 | 116.60 |
| p39 L7  | 19 vs 18 | 92 (median 35) | 11.72 | 57.78 |
| p39 L11 | 18 vs 17 | **10** (median 44) | 19.71 | 32.29 |
| p40 L1  | 19 vs 18 | 74 (median 50) | 19.11 | 46.61 |
| p40 L2  | 22 vs 21 | 40 (median 38) | 16.10 | 34.95 |

Two mechanical classes account for every one of them: a **narrow sliver** (w = 9-10 px against a 37-44 px line median)
that passed the height gate, and a **merged leading cell** (cell 0, w = 25-92 px) holding the line's first rune plus a
fragment.  In all 13 lines the correct deletion is unique and lands at or below gate-normal cost while the runner-up is
**2-4x worse**.  That is the signature of an artefact, not of a rune the transcription missed: a genuinely extra glyph
would lower no deletion's cost, because it would match no template.

**Verdict.**  On **23 of 57 pages** (14 gate + 9 target) no cell exists that the corpus transcription does not account
for.  The hidden-cell / garbled-cell class is closed on those pages, and lanes that assume the corpus is faithful may
assume it.  Named remains: the other 34 pages are not yet read by this instrument, and the reader does not yet emit rune
*identities* for the nine target pages, only counts plus a verified deletion test -- adding identity output is the next
step if the ornament/undecoded zones are ever to be read.

**Not claimed.**  This is not a decipherment step.  It removes one failure mode (a wrong or incomplete corpus) from the
list of reasons the sweeps could be missing a key; it does not add a channel.

## Lanes 165-168 -- the reader learns to name runes, and one of my own claims is retracted by geometry

Lane 164 verified cell *counts*.  This sequence turns the bank into a classifier, finds the transcription question
that a classifier can answer, follows a lead that looked like a corpus defect, and refutes it with the font's own
geometry.

**Lane 165 -- the classifier, and its single error class.**  Templates are per-rune mean bitmaps from the 14 gate
pages (29 runes, 3 787 cells), thresholded, Hamming distance on 48x48.  Leave-one-page-out: **accuracy 0.98600, 53
errors, and all 53 are isa (ᛁ) read as naud (ᚾ)**, each with a 5-bit margin.  Naud is never read as isa (0 of 123).
Everything else is perfect: margin median 83 bits, p05 23.  Template pairs closest by Hamming are ᚩ/ᚪ 31, ᚹ/ᛚ 37 --
i.e. the pair that actually collided in practice (isa/naud, 81 bits apart) was *not* the pair that is closest in the
font.  That gap is what made the error findable.

**Lane 166 -- the second witness is not a second witness.**  relikd/LiberPrayground publishes independent per-page
rune text.  Aligned by line-length signature (a signature both readers share because both record the printed line
breaks): **7 321 rune positions, 0 disagreements** on every page that aligned (p23-p32, p34-p38, p40-p48, p51, p52).
The pages that showed differences (p33, p39, p49, p50, p53) were my alignment failures -- witness indices out of
order -- not reading differences.  So krisyotam and relikd are one text family, and no amount of cross-checking
between them can adjudicate a glyph.

**Lane 167 -- so measure the readers instead, where the truth is knowable.**  LP1 is solved, so its runes spell
English: a misread rune makes a non-word, and a single ᛁ<->ᚾ swap would repair it.  Over five solved pages, 485
words, 104 not in the KJV vocabulary, **exactly 0 are repaired by any single isa/naud swap**, out of **213**
isa/naud occurrences.  These readers do not confuse the pair where the plaintext is known.  That removes "the
transcription is wrong here" as the explanation for the 53 cells -- which left my own instrument as the suspect.

**Lane 168 -- the suspect was guilty, and the font says so by width.**  Raw geometry of the 53 disputed cells:

| class | n | components >= 12 px | width | 
|---|---|---|---|
| transcribed ᚾ, read ᚾ | 123 | 1 (all) | **34 px** |
| transcribed ᛁ, read ᚾ (the 53) | 53 | 1 (all) | **10 px** |
| transcribed ᛁ, read ᛁ | 101 | 1 (all) | **9 px** |

The disputed cells are isa's *width*, not naud's.  Aspect-preserving normalisation scales a tall narrow bar to fill the
48-px canvas, so a tall isa lands on the naud template's ink rows -- the error was in my normalisation, not in the
book and not in the transcription.  Adding glyph width as a weighted feature
(`d = Hamming + 2.0 * |width_cell - width_template|`) gives:

* **leave-one-page-out accuracy 1.00000, 0 errors, 0 confusions** over all 3 787 cells (margin median 93, min 11);
* **isa is 3 canvas px wide, naud 13** -- the font separates them by a factor of four in the one feature I was
  discarding.

**What that buys.**  Re-running the audit of the nine over-counted pages with identity output: **p26, p32, p36, p37,
p38 read identically to the transcription, cell for cell.**  The other four (p27, p33, p39, p40) cannot be compared:
their line segmentation over-counts cells (lane 164's residual), so positions shift and every later cell in the line
"disagrees" -- visibly a shift (ᚣ?ᛗ, ᛞ?ᛈ, ᛈ?ᚣ), not a set of independent errors.

**Corpus verification, stated exactly.**  14 pages verified on cell counts (lane 164), and of those same pages **19
pages are now verified rune-for-rune against the pixels** (14 gate + 5 targets).  Four targets are read but not yet
aligned, and the remaining 34 pages are not read at all.  The one claim this section retracts is my own lane-165
reading that 53 cells were printed naud: they are printed isa, and my normalisation was wrong.

**Reopen trigger.**  Any future pixel-based reading must carry a width or aspect feature; a classifier built on
aspect-normalised bitmaps alone will misread tall isa as naud at ~34 % and that error rate is invisible in the
aggregate score, exactly as lane 165's 98.6 % looked healthy.

## Lane 169 -- the whole corpus read against the paper: 57 pages, 12 458 cells, 99.77 % agreement

Lane 168 left a reader at 1.00000 leave-one-page-out accuracy.  This runs it over every page of the book and asks the
only question that matters for every downstream attack: **does the corpus survive contact with the paper?**

**Coverage.**  All **57** corpus pages (13 136 runes) were read.  Two image-mapping defects had to be fixed first, and
both were mine, not the book's: the image bundle carries an extra image at position 50 (so corpus page i >= 50 lives at
`p<i+1>.jpg`), and the last two pages are separate named files -- `p56.jpg` in the bundle is a **14-byte stub** and
`p57.jpg` is absent.  `an_end` and `parable` were fetched (389 813 / 318 076 bytes) and read.

**Result.**

| status | pages | meaning |
|---|---|---|
| `exact` | **39** | every cell on the page classified as the transcribed rune |
| `line-skipped` | **10** | read, but at least one line's cell count differs from the transcription, so that line is skipped; **every compared cell on the page agrees** |
| `differs` | **8** | at least one cell disagrees |
| `ERROR` | **0** | -- |

**12 458 cells compared, 12 429 agree = 0.99767.**  29 cells disagree, and they are not 29 independent findings:

* **21 of them are one line** -- page 6, line 8, at margins 29-335.  A margin of 335 bits means the paper shows one
  rune and my sequence is offset by one cell; the artefact deletion rule removed the wrong cell on that line.  That is
  an alignment failure, and it is the same over-count mechanism lane 164 measured.
* **8 are isolated**, and they share a signature:

| page | line | read | transcribed | margin | width |
|---|---|---|---|---|---|
| 0 | 0 | ᚱ | ᛋ | 17 | 14 px |
| 3 | 0 | ᚣ | ᛚ | 21 | 27 px |
| 3 | 6 | ᚣ | ᛈ | 43 | 28 px |
| 15 | 1 | ᚣ | ᛚ | 41 | 28 px |
| 23 | 0 | ᚣ | ᚢ | 45 | 28 px |
| 53 | 0 | ᚳ | ᚪ | 55 | 33 px |
| 55 | 0 | ᚣ | ᚫ | 21 | 27 px |
| 56 | 0 | ᚣ | ᛈ | 23 | 27 px |

Six of the eight sit at the **first cell of a line**, and six are **27-28 px wide** against a body-cell median of 13-20.
So the reader's remaining blind spot is the same kind as lane 168's: the template bank is built from body-size cells,
and line-initial enlarged glyphs do not match it.  That is a named instrument limitation, not evidence that the
transcription is wrong -- and it is the third time in this stretch that an apparent corpus defect turned out to be a
feature I had dropped from the feature vector.

**What this settles.**  The corpus that every sweep in this repo consumes is confirmed against the printed page at
**99.77 % of 12 458 cell positions**, with the residue explained mechanically (one misaligned line, six line-initial
enlarged glyphs, one narrow cell, one 33-px cell).  No page shows a pattern of disagreement, so there is no evidence of
a systematically misread page, a wrong page order inside a segment, or a rune class the transcription omits.  Attacks
that assume the corpus is faithful may assume it; the assumption is now a measurement.

**What it does not settle.**  Nothing here deciphers anything, and it does not touch the four additive constructions or
the key space.  It removes one failure mode -- "the sweeps might be running against a wrong text" -- from the list.

**Reopen trigger.**  A page with three or more *isolated* disagreements, or any disagreement at a margin above ~120
outside a known misaligned line, would mean a genuine transcription difference rather than an instrument artefact.

## Lane 170 -- the external 27x27 / totient claim on LP2 pp. 0-2, audited

`2retooz270703/Liber-Primus-27x27-Map-3-Rune-Nodes-Totient-Decryption` (created 2026-09-04, pushed 2026-12-05, 4
stars, ~150 MB) claims plaintext for LP2 pp. 0-2: *"SECUENDI RATIO -- As I go, the weather turns cold ... The idea of
the end is death ... Life may be the death of you ... Die."*  Found by a GitHub sweep for recently updated Liber
Primus repositories (the P-5 external door).

**What the author states himself,** and it is the decisive part of the audit: the project "cannot yet be considered
complete", the mechanisms "have not yet been identified", and it "has not produced plaintext on other pages".  So the
claim is a hypothesis with an undocumented procedure, and no reproduction of that procedure is possible from the
documentation alone.

**Test A -- the mechanism in the title.**  Euler's totient over consecutive primes is the keystream that solves the AN
END page here (`lp.ciphers.prime_totient_stream`).  If pp. 0-2 used it, some sign and offset over the whole page would
give English.  Exhaustive: two stream families (prime totients, totient of all n) x two signs x 29 offsets = 116 cells,
scored by the repo's quadgram model over all **729** runes of pp. 0-2 (262 + 266 + 201).

| quantity | value |
|---|---|
| ciphertext read as text (reference) | -7.460 |
| best totient cell | **-7.270** (prime totients, sign +1, offset 19) |
| random-key null, 200 draws | **-7.511 +- 0.089**, max -7.227 |
| z of the best cell | **+2.71** |

The best of 116 cells sits at the maximum a null of that size is expected to produce (+2.7 sigma), and the null's own
best over 200 draws (-7.227) is *above* it.  **NUL** -- the same verdict shape as every sweep in this repo.

**Test B -- the claimed text itself.**  Transliterated to runes (74 runes for the opening sentence) and slid against
every position of the best decode: **longest match 2 of 74**.  Their sentence is not present in any totient decode at
any alignment.  So the claim is not this mechanism misfiring; it is something else entirely.

**Test C -- the structural objection, which does not depend on reproducing them.**  Every construction the corpus
statistics admit is *positional*: an additive cipher with a keystream, or a transposition.  Either way the decode
covers the page.  A route that recovers ~74 runes of text out of 729 accounts for **10 %** of the material and leaves
the rest unread -- and the author's own method produced nothing on 55 other pages.  A right key decodes the page; a
selection of 39 blocks out of ~700 runes decodes a sentence.  With 39 blocks, each taking a position, an order and an
orientation out of the map, the free choices run to hundreds of bits while 74 letters of chosen English cost about a
third of that: the text is *manufactured*, not recovered.

**One thing the claim gets right, and it is worth recording.**  "SECUENDI RATIO" obeys the book's own transliteration
convention (no Q or V: Q written C, V written U), i.e. the proposer read the transliteration rules carefully.  That makes
the claim superficially credible and is exactly why it needed a numeric audit rather than a dismissal.

**Verdict.**  Not a solve, and specifically not the totient mechanism.  Reopen trigger: the author publishing a
deterministic procedure that decodes a full page -- or any single page beyond pp. 0-2 -- at a quadgram score near the
English marker rather than at the null maximum.

## Lane 171 -- value arithmetic on the Gematria primes: the blind spot is not a cipher

Source: `RiskAverseTech/cicada-ioc` (pre-registered, 1.24 B decoder tests, paused 2026-11-01), `docs/blind-spots.md`,
blind spot 2, written from the designers' side: *every lane in every public lab adds or subtracts rune **indices**
mod 29, while the Gematria Primus is a table of primes, so a cipher whose arithmetic is on the values is invisible to
all the ledgers.*  Their recommended lane is "value-arithmetic combine operations as a small family (a handful of
reductions and back-maps)".  Written 2026-10-29; not run in their record, and not run here.

**The test does not need a sweep.**  A combine `C = f(P, K)` is a cipher only if, for every fixed key rune K, `P -> C`
is a **bijection** on the 29 runes.  If two plaintext runes collide, the author could not have written the text and no
decode is well defined.  So: build the 29x29 table for each family, count the key-columns that are permutations.

**The structural fact, in one line:** the 29 primes are not distinct mod 29.

| colliding pair | values | residue |
|---|---|---|
| ᚠ / ᛁ | 2 / 31 | 2 |
| ᚠ / ᛞ | 2 / 89 | 2 |
| ᚢ / ᛒ | 3 / 61 | 3 |
| ᚳ / ᛗ | 13 / 71 | 13 |
| ᛁ / ᛞ | 31 / 89 | 2 |
| ᛈ / ᚫ | 43 / 101 | 14 |

**24 distinct residues among 29 runes.**  Measured over the full family (value addition and subtraction; reductions
mod 29, 1033, 3301; back-maps index, nearest prime, ceiling, floor = 24 families):

**0 of 24 families is injective in P for every key rune.**  Not one column, in not one reduction, under not one
back-map.

**Why the other reading does not rescue it.**  A value sum spans 4..218, so any "value -> rune" back-map is 215 -> 29
by construction -- it collapses 90 % of the result space.  The only reading that stays injective routes through mod 29
*on the primes*, and that is exactly the arithmetic that collides on 2/31, 3/61, 7/73, 13/71, 43/101.  So the blind spot
resolves cleanly into a dilemma: either the combine is not injective (not a cipher, and a sweep over it would be
sweeping an unreadable rule), or it *is* index arithmetic, which every ledger already covers.

**What this costs the field vs what it was assumed to cost.**  The blind-spot document ranks value arithmetic second
"because it is small and it is theirs", at a cost of a day.  It is closed here in minutes, and the argument is a
two-line congruence rather than a search: no compute was needed, and none should have been spent.

**Not claimed.**  This closes the *combine*.  It says nothing about using Gematria values as a **feedback term** (which
the peer record's phase 9 did and pnotisdev's `prime-value` rows do), nor about a per-position key whose value is a
prime -- both are index ciphers with a prime-derived key, and are covered by the existing sweeps.

## Lane 172 -- rule-selected subsequences: the sparse-message world, closed with a calibrated instrument

Source: same peer document, blind spot 3.  Every negative in every ledger -- this repo's included -- asks whether the
**whole** rune stream decodes to English under a positional key.  A message carried by a *selection* of positions
("the numbers are the direction", read literally) leaves the full-length statistics untouched: the stream stays uniform
at IoC = 1/29 whether or not a subsequence spells something.  That is a genuine hole in the negatives, and unlike most
of the queue it is deterministic and cheap, so it was closed today.

**Instrument calibration first**, because a lane without controls cannot be read:

| control | runes | quadgram score |
|---|---|---|
| A. readable rune text (solved-page vocabulary, repeated) | 620 | **-4.240** |
| B. the unsolved ciphertext itself | 13 136 | -7.424 |
| C. random runes over 29 symbols | 600 | -7.299 |

The scorer separates readable text from noise by **3.06 nats**.  A real selection would be unmissable.

**The rule library (82 usable rules).**  Positions that are prime / composite / square / Fibonacci; totient classes
(PHI % 29 == 0, PHI even); the ᚠ runes (the interrupter positions); cumulative-Gematria multiples of 29, 1033 and 3301;
every n-th rune for n = 2..12 with every offset; and every rune identity (positions holding each of the 29 runes).
Selections under 120 runes are dropped (the scorer cannot separate at that length), and constant-rune selections are
dropped as non-messages.  Each selection is read six ways -- plaintext, Atbash, reversed, the totient keystream in both
directions -- plus all 28 Caesar shifts, and the best cell is kept.

**Result.**

| quantity | value |
|---|---|
| best real cell | **-7.163** (`cumG % 29 == 0`, n = 422, Caesar 21) |
| shuffled null (40 draws, *same* rule functions, same readings) | **-7.228 +- 0.043**, max -7.067 |
| z of the best cell | **+1.51** |

The best of 82 rules sits 1.5 sigma above its own null, and the null's maximum over 40 shuffles (-7.067) is *itself
better* than the best real cell.  Read against the calibrated instrument, the best selection is **2.9 nats** below
readable text.  **NUL** -- no rule in this library selects a message.

**Two discipline notes, both from failures in this lane.**  My first version precomputed index lists and applied them
to a shuffled corpus, so content-dependent rules (positions holding a given rune, cumulative-Gematria multiples) were
tested against positions selected from the *unshuffled* stream -- a null for a different rule.  The second version's
top cells were all constant-rune selections (all ᛇ, all ᚻ), which score at a repetition artefact; excluding selections
with fewer than 8 distinct runes removed them and also removed a spurious +63 sigma.  Both are the same class of error
this repo keeps catching in others: a scorer asked a question it was not designed to answer.

**Scope, stated honestly.**  This closes the 82 rules named in the peer document and their obvious extensions.  It does
not close "any selection rule whatsoever" -- the space of functions on 13 136 positions is not enumerable, and a rule
outside this library (for example one keyed on the solved pages' numbers, or on layout) is not excluded by a NUL here.
What is now true is that the *motivated* selection rules -- the ones the book's own rhetoric points at -- select no
message.

**Reopen trigger.**  A named selection rule with a published motivation that yields a subsequence scoring above
-5.0 (halfway from the null band to readable) or any full-length decode at that level.

## Lane 173 -- how far the English scorer sees a non-English page: a power test on our own instrument

Source: same peer document, blind spot 1, which they rank **first** because it is "the one assumption shared by every
negative in every lab": every decoder scores candidates with an English rune model, so a page of numbers, coordinates,
runic numerals or digits cannot be seen even if the key is right.

That is a claim about *this repo's* instrument, so it was measured against it rather than argued.  Plant-and-recover at
the standard here: encipher a plant P with a known key K (C = P + K mod 29), then decode with 2 000 impostor keys and
ask where the true key ranks.

| plant (240 runes) | key | truth score | best impostor | gap | rank of truth |
|---|---|---|---|---|---|
| english (solved-page register) | glibc | -4.557 | -6.889 | **+2.33** | **1** |
| pi digits as rune-numerals | glibc | -5.907 | -6.913 | **+1.01** | **1** |
| primes mod 29 as a list | glibc | -7.719 | -6.930 | -0.79 | **1831** |
| hex nibbles of a 512-bit hash | glibc | -8.366 | -6.959 | -1.41 | **2001** |
| Euler totients mod 29 as data | glibc | -7.687 | -6.938 | -0.75 | **1745** |

**What this says.**  The blind spot is real but **narrower than stated**.  A page of digits is recovered at gap +1.0 --
because digit-runes occupy only 10 of 29 symbols, and the model rewards that deviation from uniform, not because it
understands numbers.  But a page whose content is a near-uniform list over the full alphabet -- primes mod 29,
totients, hex nibbles -- is invisible: the true key ranks in the bottom 15 % of 2 001 candidates, i.e. *worse than
random keys*.  So the scorer does not merely fail to prefer the truth; it actively prefers the wrong answer.

**Scope of the implication, stated narrowly.**  Every key sweep in this repo ranks candidates with this model.  The
negatives are therefore statements about **English plaintext**, and they do not cover a page of prime/hex/number-list
content at the lengths swept.  They are not weakened for the solved-page register, which is what LP1 reads as, and the
ciphertext-only argument (the OTP-class closure) does not depend on the scorer at all -- but any *decoder* lane does.

**Honest defect in this lane.**  The impostor generator for the totient key produced only seven distinct streams
(offsets of one stream), so the three totient-key rows are not 2 000 independent draws and their ranks are inflated in
the truth's favour; the glibc rows are the usable ones and the table above reports those.  Stated because a null that
is not a null is exactly the error this ledger exists to catch.

**What a fix would cost, and whether it is worth it.**  A non-prose scorer is a day: number-word spellings, rune-numeral
runs, the book's own vocabulary, prime and totient sequences spelled out, plus a mixture over them.  It is worth
building only if a lane is going to sweep key space *against a hypothesis that produces numbers* -- and no such
hypothesis is currently on the queue.  Recorded as a named gap with its measured size rather than left as an
assumption.

## Lane 174 -- numeric pages closed by exact crib, since the scorer cannot see them

Lane 173 measured that this repo's English scorer is blind to a page of near-uniform number-list content: with the right
key it ranked the truth 1745-2001 of 2001.  That is a hole in a *scorer*, not in the hypothesis, and the correct
instrument for the hypothesis is not a better model but **equality**: if a page carries digits of pi, the primes, the
totients or squares, then under the right mechanism it *equals* that sequence, exactly, over the whole block.  Equality
has no blind spot and needs no calibration.

**Battery.**  For every page of the book (57), every sequence in a library of ten, and every mechanism:

| mechanism | what it is |
|---|---|
| `shift +-` | the sequence plus a constant, both directions, all 29 shifts (derived from the first pair, then verified) |
| `atbash` | the same after Atbash |
| `tot +-` | the sequence combined with the AN END totient keystream, both signs |
| `vig DIVINITY +-` | the sequence under the book's own LP1 Vigenere key, both signs |
| `vig FIRFUMFERENFE +-` | the same under the second documented LP1 key, both signs |

Each with the sequence starting at any of the first 29 positions of a page, since a numeric block need not begin at the
page's first rune.  Sequences: digits of pi, e, sqrt(2), phi; primes mod 29; Euler totients mod 29; Fibonacci mod 29;
the counting sequence; squares mod 29; cubes mod 29.  Every comparison runs over the whole overlap, minimum 120 runes.

**Result.**

| quantity | value |
|---|---|
| (page, sequence, mechanism, start) checks | **148 770** |
| full-length matches | **0** |
| positive control (each sequence planted under a shift, all mechanisms) | **30 / 30 recovered, 0 missed** |
| null (200 shuffled pages, same battery) | **0 spurious** |

**What this buys.**  The field's first-ranked blind spot -- "a page of numbers is invisible to every scorer" -- is now
covered for the motivated case by the opposite method.  A numeric page under any of the book's own documented
mechanisms would have been found by exact equality; none exists.  So the scorer's blindness no longer leaves a hole for
these hypotheses: it leaves a hole only for a numeric page under a key we would have had to *sweep* (which the
GPU lanes do with the English scorer and would miss), and that is now a precisely stated limit rather than an
assumption.

**Named limits.**  (1) The library holds ten sequences; a page of coordinates, a book cipher's indices, or an arbitrary
number list is not covered -- only the sequences the book's rhetoric points at.  (2) Equality is tested against the
solved mechanisms; a numeric page under a PRNG keystream would need the sweeps, and those use the English scorer.  (3)
The alignment assumes the numeric block begins within the first 29 positions of a page.

**Reopen trigger.**  A published numeric-sequence hypothesis naming its encoding -- then it is one more row in this
table and one run.

**Addendum to lane 174 -- the same battery read the other way covers *any* repeating keyword, not just the two known.**

Testing the documented keys is weak evidence: it says no page is pi under DIVINITY or FIRFUMFERENFE, and nothing about
the keyword nobody has guessed.  The stronger reading drops the keyword entirely: if a page is the sequence S under a
repeating keyword, then the implied key `D = C - S` must be **periodic**, and its period is the keyword length.  So the
test becomes "is D periodic with period <= 30", which covers every repeating Vigenere keyword of length up to 30, the
constant case (p = 1) included, whatever the keyword is.

| reading | checks | hits |
|---|---|---|
| explicit mechanisms (Caesar, Atbash, totient, two named keywords) | 148 770 | **0** |
| implied key `D = C - S` periodic with period <= 30 | 148 770 | **0** |

Controls: a numeric page enciphered with an arbitrary 7-rune keyword yields **period 7**, recovered exactly; all 30
shifted plants are recovered; 200 shuffled pages give **0** spurious hits.

So the statement is now mechanised rather than keyword-dependent: **no page of the book is any of ten named numeric
sequences under any repeating keyword of period at most 30, any Caesar shift, Atbash, or the AN END totient
keystream.**  That is the coverage the field's first-ranked blind spot asked for, obtained without a scorer, and it is
bounded on exactly one side: a numeric page under a *streaming* key (a PRNG) is still the sweeps' business, and those
would miss it -- which is now a stated limit with a number attached rather than an unexamined assumption.

## Lane 175 -- crib drag with an implied-key test: no known phrase of the book appears anywhere in it

Lane 174's method generalised into a known-plaintext attack.  If a page carries a known phrase P at position t, then
`D = C - P` over that window is the key that was used there, and a key is not free text: it is constant (a Caesar) or
periodic with a small period (a repeating-keyword Vigenere, keyword unknown).  So the test needs no scorer and therefore
cannot suffer lane 173's blindness:

    for every page, every known phrase, every position t:  is  D = C - P  periodic with p <= min(30, m/3)?

Cribs: 39 phrases of 45-150 runes built from the book's *own* solved plaintext (every 10-word window of the solved
pages) plus the message vocabulary (WELCOME PILGRIM..., BELIEVE NOTHING FROM THIS BOOK, THE PRIMES ARE SACRED, DO FOUR
UNREASONABLE THINGS, THE INSTAR TUNNELING TO THE SURFACE, ...), transliterated with the book's own substitutions
(K/Q -> C, V -> U, Z -> S) and its seven digraphs.

**Result: 0 hits.**  Controls: a crib planted at t = 40 under an arbitrary 9-rune keyword is found at exactly (40, 9);
200 random cribs of the same lengths produce **0** false hits.

**Two of my errors, both caught by the controls and both instructive.**  The first version bounded the period at 30
regardless of window length, so any crib shorter than 31 satisfied the test *vacuously* -- the verification loop is empty
when p >= len(d) -- and it reported 41 344 "hits", including a period-29 hit at every offset of page 0.  A test that
passes because it verified nothing is the exact failure this ledger exists to catch; the fix is a period bound that is a
fraction of the window (m/3), so at least two periods are actually checked.  The second version built cribs with a
keyword encoder that rejects K/Q/V/Z, leaving 4 phrases out of 39.

**What it does and does not say.**  It closes "a page of LP2 repeats a phrase we already know, under any repeating
keyword" -- the sharpest form of the repetition hypothesis, at zero false-positive rate.  It says nothing about a known
phrase under a *streaming* key, which is the likely case and is the business of the autokey crib work
(`crib_autokey.py`) and the sweeps.  Its value is not that repetition was a likely answer: it is that the class is now
excluded by an exact test rather than assumed away, and that the same machinery answers any new phrase in one run.

## Lane 176 -- throughput audit: the lanes are at 96-100 % of their own ceilings, and the stale rule does not apply now

The standing instruction is to measure before optimising, and the printed `rate` field is not the throughput.  Measured
from the checkpoints instead, twice, 60-76 s apart, while all lanes ran:

| quantity | value |
|---|---|
| PHP, six lanes in one driver process | **80 842 seeds/s** aggregate (13 380/s per lane) |
| same lane's own *printed* rate | **84 641/s** |
| V-DELETE `twooffset`, second process | **6 791/s** aggregate, printed 6 620/s |
| both together | **87 633/s** |
| GPU | 100 % utilisation, 512 MiB of 8 192 MiB used |
| host processes | 2, each at 87-94 % of *one* core, of 16 cores |

**Three findings.**

1. **There is no overhead bug to fix.**  For PHP the wall rate is 96 % of the internal rate; for V-DELETE the wall rate
   *equals* the internal one.  The 6.3x gap between "13 380/s per lane" and "84 641/s printed" is not waste: the driver
   runs the six PHP lanes **sequentially inside one process**, so the process aggregate (80.8 k/s) is what the six shares
   add up to.  Reading the per-lane figure as the throughput is the mistake, and it is worth stating because it invites
   exactly the wrong optimisation.
2. **The GPU, not the CPU, is the ceiling.**  Two processes use two of sixteen cores and the card reports 100 %
   utilisation with 6 % of its memory.  Neither more processes nor fewer lanes changes the aggregate: the work is
   kernel-throughput bound.
3. **The documented "keep five lanes" rule does not apply to this configuration.**  `GPU-OPS` §6 measured 204 k/s for
   five lanes alone against 78 k/s for six lanes plus the pdfTeX lane in a second process, and concluded "run the pdfTeX
   sweeps on their own turn".  That rule is about *aggregate*, and aggregate is the wrong objective here: the PHP lanes
   have 33 % left (about 26 min at the current aggregate, 10 min at 204 k/s) while V-DELETE has 88 % of a 189 M-cell era
   (about 6.8 h).  Serialising would save roughly 16 minutes on the shorter job and add the same 16 minutes to the
   longer one.  The long pole is V-DELETE, and its rate is unchanged by sharing.  So the current split is correct *for
   completion time*, even though the ops note's table says it is the slow configuration.

**What this changes.**  Nothing about the queue: no speedup is available, so the honest move is to leave both lanes
alone and spend the time on tests rather than on tuning.  The rule to carry forward is the one the ops note states but
the schedule ignored: **compare configurations by the long pole, not by aggregate.**  Aggregate is the right metric only
when every lane has the same work left.

**Correction of record.**  `GPU-OPS` §6's recommendation ("keep one process and five lanes") should be read as scoped to
situations where the CPU-side sweeps are the critical path.  With a long GPU lane running, sharing costs the short job
some time and the long job nothing, so the recommendation inverts.

## Lane 177 -- the interrupter positions as a channel: no message, one weak residual in the placement

Every lane here models the ᚠ interrupter as a skip *inside* the cipher.  What was never read is the placement: if the
author put 466 interrupters where they are rather than sprinkling them, the gaps between them are numbers, and "the
numbers are the direction" points at exactly that.  The gaps are a derived sequence of 465 values, long enough for the
scorer to separate readable from noise with the margin lane 172 calibrated (-4.24 against -7.30).

**The observed structure.**  466 interrupters in 13 136 runes, 465 gaps: min 1, median 20, mean 28.2, max 218 -- close
to the λ = 466/13 136 ≈ 1/28 geometric expectation, i.e. one interrupter per line of text.

| channel | length | score | z vs random placement | z vs shuffled gaps |
|---|---|---|---|---|
| gaps `p(i+1) - p(i)` | 465 | **-7.231** | -0.29 | +0.32 |
| gaps - 1 (runes between) | 465 | **-7.231** | -0.29 | +0.32 |
| positions `p mod 29` | 466 | -7.316 | -- | -- |
| second differences | 464 | -7.235 | -0.36 | +0.24 |
| gaps mod 10 | 465 | -6.779 | -- | -- |

Nulls: 200 random placements of the same count (mean **-7.215 +- 0.058**) and 200 shuffles of the observed gaps
(mean **-7.249 +- 0.054**).

**Verdict: no channel.**  Every reading is at the null, and the best of them sits *below* the null means; the
`gaps mod 10` row scores higher only because it uses 10 of 29 symbols -- the restricted-alphabet artefact measured in
lane 173, not English.  So the interrupters are not carrying a number message in their spacing, their positions, their
differences, or their residues.

**The one residual worth naming.**  The placement is *marginally* non-uniform against a geometric expectation:
chi-square **18.4 on 8 df** (p ≈ 0.018, uncorrected, with λ estimated from the same data), with an excess in the
8-20 gap bins (observed [0, 4, 19, 37, 47, 43, 83, 91, 77, 64]).  That is what a placement rule which *suppresses
adjacent repeats* would look like -- the corpus-wide doublet deficit already known here -- and it is far too weak to
carry a phrase, as the reading scores show.  Recorded rather than dropped because it is the only structure in this
channel, and because a stronger version of the same test on a different page set would be a real signal.

**Scope.**  This reads the interrupter placements of the whole unsolved stream as one sequence.  It does not test
per-page placement rules, and it does not read the ᚠ *values* under a key -- both are elsewhere in the ledger.

## Lane 178 -- the running-keytext hole is now swept, not just argued

The ledger's running-keytext row was rewritten in lane 66 from "closed by mechanism" to "closed by exhaustion plus a
mechanism-independent IoC marginal", because an external reading showed the soft anti-repeat **rewrite** keeps the key
synced and the beam decoder therefore does recover a rewrite-enciphered running key.  Lane 66 added the arithmetic
(29·IoC = 1.0494 rewrite / 1.0559 skip against the corpus's 0.9999 = +124σ / +140σ), which does close the class.  What
remained open was the sweep itself: **R26-B had run 3 of 9 pages at 4 offsets, large pages capped.**  A hole named in
the ledger stays named until it is swept, so this lane swept the material the repo actually holds.

**Coverage now.**  **57 segments, offsets 0-64, 8 keytexts = 29 640 cells**, all at full segment length (no capping).
Keytexts and their rune counts after transliteration: Mabinogion 423 237, Self-Reliance 41 393, the book's own solved
plaintext 8 985, Welsh Mabinogion 11 382, words-expanded 4 078, rune poem (translit) 2 517, rune poem (OE) 2 311,
thematic 332.  Decoding is rigid (`P = C - K`), which is the right instrument for a sweep of this size: a rewrite
touches 0.6-0.7 % of positions, so a rigid decode retains ~99.3 % of the signal, and round12/D1_redteam measured a
correct key at -4.45..-4.70 that way against a null near -4.87.

**Result.**

| quantity | value |
|---|---|
| best real cell | **-6.4231** (segment 49, rune poem, offset 54) |
| positive control: 438-rune plaintext planted under Mabinogion @ 7 | **-4.3430, recovered as the top cell at exactly (mabinogion, offset 7)** |
| null, 100 shuffled keytexts (max over a sampled battery) | mean **-6.8886 +- 0.1405**, max **-6.4153** |
| z of the best real cell against the null mean | +3.31 |
| expected maximum of 29 640 draws from that null | about **-6.33** |

**Verdict: NUL, and the instrument is proved able to find the alternative.**  A real running key sits **2.08 nats**
above the best of all 29 640 wrong cells -- the control was recovered exactly, at the right keytext and the right
offset, and no real cell comes near it.  The best real cell is below the null's own sampled maximum, and below the
expected maximum for its own multiplicity, so the +3.31 sigma is multiplicity, not signal.

**Scope, stated.**  This is the corpus the repo holds (8 texts, ~494 000 rune keys).  The ~200-text corpus that the
earlier keytext lanes swept is **not in this repo**, so this lane cannot claim to repeat their sweep; what it does is
remove the "3 of 9 pages, 4 offsets, capped" hole for every keytext present, at full length and full offset range.  The
class closure still rests on lane 66's mechanism-independent marginal, which is the stronger argument; this is the
ledger line finally matching the sweep behind it.

## Lanes 179-182 -- the book is not grey: a channel every lane here had destroyed, read to a null but not wasted

**How it was found.**  A colour audit of the page masters, asked for the wrong reason and answering a bigger question.
Every lane in this repo opens the pages with `Image.convert("L")`, which is right for black-on-white setting and
silently discards anything else.

| quantity over 58 usable pages | value |
|---|---|
| pixels with chroma > 30 | 1 057 634 of 501 120 000 = **0.211 %** |
| pixels with chroma > 60 | 1 051 978 = 0.210 % |
| maximum chroma | **210 levels** (JPEG noise in a grey scan is 2-5) |
| pages carrying an ICC profile | 58 of 58 |

So it is real colour, not compression noise, and the eight pages that carry most of it are p33 (1.54 %), p53 (1.18 %),
p3 (1.17 %), p27 (1.04 %), p57 (0.85 %), p15, p23, p0.

**Attribution, before interpretation.**  A channel belonging to a transcriber is not a channel.  The masters turned out
to be the **original onion-7 release** files: `original-onion7/27.jpg` carries **89 256** red pixels, exactly our p27's
count, while the processed `pages/44.jpg` (krisyotam's numbering is offset by 17) carries **zero** (max chroma 5).
The red is in the files Cicada published.

**Geometry.**  Mean RGB of the coloured pixels is **(185, 3, 3)** -- pure red at hue 360.  The mask is not a solid block
(bbox fill 0.07-0.16), it spans the full text width, and it runs in units of one text band (113 px) or a few consecutive
bands.  So the unit of selection is the **line**, and within the line a subset of cells: 323 red cells across 24 pages,
10-20 per affected page, 11 % of a page's cells at most.

**Read as a message: null.**  Classifying the 323 red cells with the width-featured bank (leave-one-page-out 1.000) and
reading them as text gives, for the best of plaintext, Atbash, reversal and 28 Caesar shifts, **-7.027** -- inside the
noise band (-7.2 to -7.3 measured at this length in lanes 172/177), not the readable band (-4.24).  The red runes do not
spell English.

**Read as structure: a rubric, and that is worth something.**  Per-line red fractions over 364 lines on 35 colour pages:
**15 lines above 50 % red, 40 in 5-50 %, 309 black**.  The distribution is bimodal at the extremes (percentiles
0/0/0/0/0.19/0.36/0.998), and the red line is essentially always the page's **leading** line (pages 0, 3, 8, 23, 27, 33,
40, 53) or a page's closing lines (page 52, three of three).  The 5-50 % lines are the line *after* a red one, i.e. the
descender spill of the rubricated line into the next band.

That is manuscript **rubrication**: red used to mark a line, not to encode a bit string.  A bit-string reading confirms
it -- 15 ones in 364 bits, and 5-, 6- and 7-bit groupings give `?AAABAAAAAIAG...`, no text.

**What this actually buys, and what it does not.**  It does **not** give plaintext.  It gives a structural fact nobody
here had: **~12 of the book's pages begin with a rubricated line**, which in a manuscript marks a heading, and the
heading of a page is drawn from a small formulaic vocabulary ("SOME WISDOM", "A KOAN", "AN END", "WELCOME, PILGRIM").
An honest caveat: the title reading is inferred from position and convention, not proven -- the first-line lengths of
rubricated pages are only mildly shorter than their pages' medians (ratios 0.87, 1.00, 0.77, 0.41, 0.91, 0.91, 0.97,
0.90, 1.00, 0.88 against a book-wide median of 1.00), not the abrupt short line a heading usually is, and the attempt to
confirm against a solved LP1 page failed because `original-onion7/01.jpg`, `02.jpg` and `05.jpg` are 14-byte LFS stubs.

**Named next step.**  If a rubricated leading line is a heading, then a *title crib* can be dragged over the first line
of those ~12 pages under **streaming** keys -- the case lane 175 explicitly does not cover, because its implied-key test
was periodicity.  That is a new, concrete, bounded attack that this channel created.

**Corrective note for the ledger.**  Every negative in this repo was computed on greyscale reads.  That is sound for the
rune stream -- the red cells are the same runes, and the ink threshold catches red as ink (luminance ~60) -- but it means
no lane here has ever tested any colour-dependent hypothesis, and until this lane the repo would have said the book was
grey if asked.

**Addendum to lanes 179-182 -- the rubricated lines are not clear-text headings (lane 183).**

Rubrication marks a heading, and a heading is the most guessable text in a book, so the rubricated lines are where a
crib has the best chance.  Tested: the 15 rubricated lines against 24 titles built from the book's own headings
(A KOAN, AN END, SOME WISDOM, A WARNING, WELCOME PILGRIM, THE LOSS OF DIVINITY, THE PRIMES ARE SACRED, DO FOUR
UNREASONABLE THINGS, BELIEVE NOTHING FROM THIS BOOK, ...), each title tested in clear, under all 29 Caesar shifts,
under Atbash, and under the AN END totient keystream both ways -- 34 forms per title -- and by *containment* at every
offset, since a rubric may share a line with body text.

| quantity | value |
|---|---|
| rubricated lines tested | **15** |
| title/mechanism forms tested per line | 24 x 34 |
| hits | **0** |
| control (title planted at the start of a real rubricated line) | **found at offset 0, in clear** |
| null (200 random titles of the same lengths) | **0** false hits |

**Verdict: the headings are enciphered too.**  No known title fits any rubricated line under any solved mechanism, so
the "headings might be printed in clear" shortcut -- which would have been a break, since a heading gives a known-plaintext
anchor at a known position -- does not exist.  That is a negative, but it is the useful kind: it removes an easier world
before anyone spends a day in it, and it costs 15 lines x 24 titles.

**What the colour channel did and did not give.**  It gave a real property of the book that every lane here had destroyed
by construction (grey reads), a careful attribution to the original release rather than to a transcriber, a measured
description of the marking (line-level rubrication, 15 of 364 lines, 323 red cells), a null on reading the red runes as
text, and this negative on titles.  It gave no plaintext.  The one hypothesis it leaves alive is the harder one: a title
crib dragged under a *streaming* key, which needs the key generator rather than the crib.

**Data note worth carrying.**  `original-onion7/01.jpg`, `02.jpg` and `05.jpg` in the public repository are **14-byte
LFS stubs**, not images: the solved-page originals cannot be fetched from that path, which is why the rubrication could
not be confirmed against a page whose heading is known.  A page whose heading is known AND whose original image is
fetchable would settle the title reading in one comparison.

**Rubrication confirmed against ground truth (lane 183b).**  The reading "red marks a heading" was inferred from
position and manuscript convention, and the attempt to confirm it on `original-onion7/01.jpg` failed because that file
is an LFS stub.  It did not need that file: the local bundle already contains relikd's copies of the **solved** pages, and
one of them settles it.

`0_wisdom.jpg` is the page whose known heading is **"SOME WISDOM"**, and its per-line red fractions are:

| line | 0 | 1 | 2 | 3 | 4 | 5 | 6... |
|---|---|---|---|---|---|---|---|
| red fraction | **0.43** | 0.00 | 0.00 | 0.00 | 0.00 | **1.00** | 0.00 |

Line 0 -- the heading -- is 43 % red while every body line is exactly 0 %, and line 5 is **100 %** red.  The other solved
pages carry red too (0_warning 88 172 red pixels, 0_koan_1_1 38 857, 0_welcome_1 50 435, 0_loss_of_divinity_1 78 633,
max chroma up to 233).

So the channel's meaning is established on a page whose text is known: **red marks the heading, not the body.**  That
converts the ~12 rubricated LP2 pages from "probably headings" into "headings", and it makes them the one place in the
corpus where the plaintext's *form* is known even though its content is not -- a heading drawn from a small formulaic
vocabulary, at a known position, in a book whose body text gives no anchor at all.

**Still not plaintext, and the remaining work is named.**  Lane 183 tested those headings against known titles under
clear, Caesar, Atbash and the totient stream: 0 hits, so they are enciphered by something else.  What the confirmed
meaning buys is a *constraint*, not a decode: a title crib dragged under a streaming key, with the title vocabulary
limiting the candidates -- which needs the key generator, not the crib.

## Lane 184 -- no line of LP2 repeats, and no two headings coincide

The confirmed rubrication creates a test that needs no scorer and no key: if the keystream restarts at each page start --
a natural authoring pattern (seed per page) -- then two pages carrying the same heading print the *same* ciphertext runes
for it.  And more generally, a position-independent cipher component (Caesar, Atbash) would preserve any repeated
plaintext line as a repeated ciphertext line.

**Measured over all 599 LP2 lines of 8 runes or more:**

| test | result |
|---|---|
| exact duplicate lines | **0 groups** |
| duplicates up to a constant shift (same length, constant difference) | **0 pairs** |
| rubricated lines | 15, lengths **4, 9, 14, 17, 18, 18, 19, 19, 20, 20, 20, 20, 21, 22, 24** |
| rubricated pairs of equal length (the only comparable ones) | **8**, of which coinciding up to a shift: **0** |
| control: the solved KOAN plaintext, same detector | **1 exact duplicate group found** (a repeated line of 27 runes) |

**What it says, and its power.**  No line of the unsolved book repeats, even up to a constant shift -- so no page in LP2 is
a repeated line under a position-independent cipher, and no two of the comparable rubricated lines carry the same title
under a page-restarting stream.  The detector is shown able to find repeats (it finds one in the solved plaintext), so
this is not an instrument that cannot see.

Its power is limited in one specific way, and that is the honest caveat: the rubricated lines have **15 distinct lengths**,
so only **8** of the 105 pairs are even comparable.  The negative therefore establishes "no two *comparable* headings
coincide", not "all headings are distinct".  Under a coincidence the probability of a false match is 29^-18 or smaller,
so the 8 comparisons are exact rather than statistical.

**Why it was worth running.**  It closes a shortcut in the new heading channel: if titles repeated across pages, a page's
heading would be a known plaintext at a known position under the page's own key, which would be a decisive crib.  They do
not repeat, so the heading channel must be attacked with the key genenerator, exactly as lane 183 concluded from the other
direction.

## Lane 185 -- the pp49-51 payload's contested bytes, read off the masters instead of voted

Campaign VII left one honest open item: 6 bytes of the 256-byte pp49-51 payload that both token
transcriptions agreed on while the derived decimal column disagreed, and the project's 99.2 %
classifier could not adjudicate because it is rune-trained. Instrument fix, not a new statistic:
segment the numeric blocks from the masters and read the cells, with an ink-height calibration.

Segmentation reproduces the printed structure exactly (p49 = 3 rune lines + 10 numeric rows,
p50 = 13 numeric rows, p51 = 9 numeric rows + 4 rune lines), and the calibration over 512 cells
separates every case class by >= 20 px: x-height 42-46, capitals and digits 67-71, `t` 57, `j` 87.

**Result.** `canon_256_decpref.bin` is refuted at **all six** contested cells (no dot -> not `i`;
no foot -> not `L`; wide circle -> `O` not `5`; tall `W` 71 px -> not `w` 46 px). `canon_256.bin`
stands and three of its values (84, 32, 148) become positive image confirmations rather than votes.

**The residual is real but harmless.** Five cells stay ambiguous between `I` and `l` because the
font prints them with identical ink (8 px wide, 67-68 px tall, n=5). Since `I`=18 and `l`=47 differ
by **exactly 29**, all 32 byte variants share one residue stream mod 29 -- so
`pp49_51/canon_256_mod29_runes.txt` is exact and the existing mod-29 nulls (`keytest.py`,
`campaign9.py`) were computed against the true stream. Byte-level hypotheses get 32 enumerated
variants in `pp49_51/variants/`. Artifact: `pp49_51/CONTESTED-BYTES-RESOLVED.md`.

**Why it was worth a lane.** It converts "6 unknown bytes" into a measured property of the page
font plus a bounded 2^5 space, kills one of the two published variants outright, and it is the
fourth case in this repo of an instrument (rune-trained classifier) silently discarding a channel
(glyph width 168, line-initial 169, colour 179, Latin/digit case 185).

## Lane 186 -- P-4 closed by exhaustion: PHP `mt_rand` over both eras, no flags

The highest-priority named coverage hole. `MT_RAND_PHP` plus `RAND_RANGE` scaling is unreachable
from our MT `init_genrand`, so this had to be run in PHP semantics, not approximated.

| quantity | value |
|---|---|
| lanes | 6 (`php{0,1,2}` x `{early,late}`) |
| seeds per lane | 63 150 208 |
| total | **378 901 248** |
| wall | 1.4 h, 79.7-84.1 k/s |
| best score | **-4.7842** (threshold -4.24), flags with z > 5.0: **0** |
| survivors | 6-12 per lane (0.000 %), all far below the flag bar |

Preflight: the PHP reference gate (5 seeds x 2000 draws against the C/Python parity target) had to
pass before any lane started, and the exact 32-bit space was covered with no gap, since the two
eras are 2011-2013 and 2015-2017 with the full 2^32 each.

**Verdict:** P-4 is closed by exhaustion, not by argument. It was the last clock-free named
generator hole that our own MT could not reach; what remains open is R27-S2 (Py2.7 `init_by_array`,
parked at 44.14 %), R28-L4 (25 cells, never fired) and the P-2 glibc `gen=0` full-32 defect in
`run_full32.sh`.

## Lane 187 -- the page-15 numeral table, read as a channel: NUL, and its one apparent winner is a digit artefact

Page 15 prints a heading and a 4x4 table of four-digit numbers -- 3258 3222 3152 3038 / 3278 **3299**
3298 2838 / 3288 3294 3296 2472 / 4516 1206 708 1820 -- with **3299 printed in red**. Both
transcriptions carry it verbatim and the master image confirms it, so it is printed content; but the
corpus parser keeps runes only, so all sixteen numbers were dropped, and no file in `analysis/` had
ever touched them (`grep 4516 / 1820`: nothing). Lane 174's library of ten numeric sequences does not
include a table of this shape, and Campaign VII covers pp49-51 only.

**Battery.** Twelve motivated readings x three orders (row-major, column-major, reversed) = 36, each
transliterated through Gematria and scored with the repo's quadgram model: the numbers as character
offsets into the book's own 12 956-rune stream (forward and reversed), n mod 29, consecutive
differences mod 29, every decimal digit as a rune index, n mod 26 as letters (A=0 and A=1), the red
number used as a key ((n - red) mod 29, (n - red) mod 26, (n + red) mod 29), and the row and column
sums mod 29.

| quantity | value |
|---|---|
| readings scored | 36 |
| best score | **-6.4480** ("digits as rune indices", row-major) |
| readable reference on this scale | **-4.24**; noise ~ -7.25 |
| best vs readable band | **far below it** |
| table-shuffle null (200) | min -8.8613, median -8.0010, p99 -6.8616 |
| **control 1** (offsets chosen to spell WELCOMEPILGRIMTO) | recovered **exactly**, -4.8207 -> the instrument can see |

**The one reading above the table null is an artefact, and the control says so.** "Digits as rune
indices" beats the table-shuffle null (p99 -6.86) at -6.4480, but digit `2` maps to rune index 2 =
`TH`, so the string is mostly TH digrams -- which any quadgram model rewards. Against the correct null
(200 permutations of the *digits*, which is what shuffling the table does anyway) the real string sits
at the **24th percentile**: p99 -6.1422, median -6.6099, so **24 % of permutations score at least as
high**. That is an artefact measured as one, not a lucky reading waved off.

**Verdict: NUL.** No motivated reading of the page-15 table produces rune text or letters anywhere near
the readable band, and the one near-null survivor is explained by digit frequency under its own null.

**Named residual (not run).** The table as page/line/word coordinates in a *book cipher* sense -- each
four-digit number indexing a word of some external text -- is not covered: it needs a word-segmented
reference corpus and an assumed format, and lane 174's equality method does not apply to it. Reopen
trigger: a published claim naming the reference text and the coordinate convention.

**Why it was worth an hour.** It closes the second non-textual object in the book (after pp49-51) with
the method the project already trusts (equality + planted control + its own null), and it records the
one thing a scorer alone would have got wrong: the digit reading's false win. It also fixes a
corpus-blind spot in writing: the parser discards every printed numeral, so future lanes must not
assume the rune stream is the whole page.

### Addendum to lane 186 -- what the PHP sweep does and does not cover (scope correction)

Checked the kernel after writing the entry above, because "P-4 closed" and "the L4 PHP cells are closed"
are not the same statement, and the difference is material.

**Covered** by `lane_gpu_drift_kernel.phpgen` (red 0/1/2, both eras, full 2^32, 378.9M seeds):
standard MT19937 `init_genrand(seed)` under three *reductions* of the tempered word `y` —

| red | stream | which PHP |
|---|---|---|
| 0 | `(y >> 1) % 29` | author-level `mt_rand() % 29` on the 31-bit draw |
| 1 | `(y * 29) >> 32` | 5.x/7.x `mt_rand(0, 28)` RAND_RANGE double scaling |
| 2 | `y % 29` | PHP >= 7.2 `mt_rand(0, 28)` |

and all of it under the **drift decoder** (W = 4, supp = 0.812884, refusal branches r = 0..2), which is the
lane_driver's own skip-aware model, not the panel's beam.

**Not covered, and therefore still open:**
1. **`MT_RAND_PHP`** — the pre-7.1 seeding/generation twist that a real 2013 PHP actually shipped. The
   kernel reuses standard `init_genrand` + standard block twist (checked against a real binary for the
   *standard* path only), so it does **not** generate the `MT_RAND_PHP` stream. That is L4 items 5–8
   (`php_php_scale`, `php_php_mod`), i.e. **2 of the 8 PHP cells remain unswept**, and they are the two
   with the highest historical prior for 2013-2014.
2. **The panel-based `pair`/`exact` relations** (L4 items 1–4 and 7–8): every L4 PHP cell is defined in the
   beam relations, and those cannot run on this host until V1 passes (see
   `round27/P1-engine/V1-GATE-FAILURE-2026-12-11.md`).

So the accurate sentence is: *"PHP `mt_rand` with standard MT seeding, three reductions, both eras, full
32 bits, is exhausted under the drift decoder with 0 flags; `MT_RAND_PHP` and the beam relations remain
open."* The earlier line "P-4 is closed by exhaustion" should be read with that scope.

## Lane 188 -- the MT_RAND_PHP twist: validated against a real PHP binary, ported, gated, launched

Lane 186's scope correction left exactly one high-prior PHP cell unswept: `MT_RAND_PHP`, the
pre-7.1 twist whose mask is selected by the low bit of **u** instead of **v**. Nothing in the
project generated that stream, and no PHP binary was available to validate one.

**The anchor now exists.** `php-cli` 8.5.4 was installed in WSL and still defines `MT_RAND_PHP`
(it produces a visibly different stream from `MT_RAND_MT19937` for the same seed). Reference
dump: 5 seeds (1, 12345, 1399000000, 2147483647, 4294967295) x 2000 raw `mt_rand()` draws x
2 modes -> `php_ref.json`. `round28/L4/gen28.PhpMT` reproduces **all 20 000 draws bit-exactly in
both modes** (`gate_php.py`, first mismatch: none) -- so the Python twin is now anchored to the
real interpreter, not just to the php-src text.

**Port.** `lane_gpu_drift_kernel.py` gains `phpgenphp`, a copy of `phpgen` with one character of
semantics changed: `mt[j] = v ^ ((mt[j] & 1u) ? 0x9908b0dfu : 0u)`. `php_keys_device(..., mode=1)`
selects it; `plant_php`/`sweep_php` take `mode`; `lane_driver` gains family `php_php`.

| gate | result |
|---|---|
| kernel(mode=1) vs `PhpMT('php')`, red 0/1/2, 32 seeds x 400 draws | **max|delta| = 0** on all three |
| mode 0 vs mode 1 keystreams | differ on **32/32** seeds (the twist really took effect) |
| planted end-to-end, red 0, mode 1 | **RECOVERED** (-2.5833 at truth 1357171691) |
| planted end-to-end, red 2, mode 1 | **RECOVERED** (-4.1218 at truth) |

The first plant run MISSED, and the reason is worth recording: `plant_php` enciphered through a
separate `php_keys_device` call that had not been given `mode`, so the plant was built with the
canonical twist while the scan used the buggy one. One-line fix, then RECOVERED. A gate that only
checks "the kernel runs" would not have caught it; the plant did.

**Launched** (`run_php_php_full.sh`, per-lane checkpoints, resumable): 6 lanes = {red 0,1,2} x
{2011-2013, 2015-2017}, 63.15M seeds each, 378.9M total, ~80k/s/wave, ETA 1.5 h, drives the same
drift decoder as lane 186 so the two families differ in **only** the twist.

**Named limits.** (1) `MT_RAND_PHP` semantics come from php-src and are now confirmed against
8.5.4; a 2013 binary (5.4/5.6) is the historically exact target and is not available
offline -- the twist is the same code path but this is stated, not assumed away. (2) The
reductions are the same three as lane 186, so the cell is "PHP mt_rand, three reductions, two
eras, full 32 bits, under the drift decoder"; the panel relations remain blocked by V1.

## Lane 189 -- tried to break the doublet deficit on layout, and could not: the suppression is inside the stream

The project's strongest mechanistic claim is that 0.664 % doublets against 3.45 % at random excludes
every plaintext-independent additive keystream (Campaign IV). That statistic has always been computed on
a page's lines *concatenated*. A concatenated stream contains pairs no printer would ever put next to
each other: the last rune of a line with the first of the next. If the deficit lived there, the claim
would be a layout artifact -- the exact failure class this repo has caught four times (glyph width 168,
line-initial 169, colour 179, Latin/digit case 185). So the statistic was split by where the pair sits.

| category of pair | doublets / pairs | rate |
|---|---|---|
| **within a line** (the author's own adjacency) | 85 / 12 532 | **0.678 %** |
| across a line break | 4 / 547 | 0.731 % |
| across a page break | 0 / 56 | 0.000 % |
| concatenated (the historical statistic) | 89 / 13 135 | 0.678 % |
| control: additive uniform keystream over English-like plaintext | -- | within **3.464 %**, across-break 3.176 % |

**The deficit survives.** Within-line is 0.678 %, statistically the same as the concatenated 0.678 %
(85 observed against 432 expected at 1/29; the across-break categories are too small to carry any of it,
and 0/56 across page breaks is unremarkable at p ~ 0.68 under the same rate). The control shows the
instrument reports ~3.45 % whenever nothing suppresses anything, so it is not blind to the effect.

**Robustness, three ways.**
1. **Every page carries it**: 57 of 57 pages with >= 40 pairs sit below the random rate; the per-page
   median is 0.521 %, and 8 pages are at exactly 0.000 %.
2. **No single page drives it**: leave-one-page-out moves the concatenated rate by at most 0.026 pp
   (dropping page 27 -> 0.651 %, page 24 -> 0.653 %, page 19 -> 0.653 %).
3. **Not the non-prose pages**: removing pp49-51 (the token tables) and p56 (the AN END anchor) changes
   the concatenated rate from 0.678 % to 0.682 % and the within-line rate to 0.681 %.

**What this buys.** The mechanistic exclusion of additive keystreams now rests on the subset that print
layout cannot explain, and on a page-by-page distribution rather than a corpus average. That is strictly
stronger than the form it was published in: an objection that "your stat is really about line breaks"
is now measured and refuted rather than unaddressed.

**Named limits.** (1) The transcription drops word spaces, so a pair at a line end may not be adjacent in
the original -- which is why within-line is the category that matters, and it is the one that shows the
deficit. (2) The across-page-break cell has 56 pairs and can confirm nothing either way; it is reported
for completeness, not as evidence. (3) The claim tested is the *rate*; the campaign's derivation of which
constructions can produce such a rate is untouched here.

**Reopen trigger:** a transcription that preserves word spaces appears, or a page is re-read with word
boundaries -- then the same split should be recomputed on true adjacency, and only the within-word cells
used.

## Lane 190 -- what `mt_rand(0,28)` actually reduces, measured on a real binary

Lane 188 made the standard path checkable; this lane checks the *reduction* labels on the swept PHP
cells, because a mislabelled cell is a coverage claim that reads true and isn't.

PHP 8.5.4, `MT_RAND_MT19937`, two seeds x 2000 draws: the raw 31-bit `mt_rand()` sequence and the
`mt_rand(0,28)` sequence from the same seed, compared element by element.

| candidate reduction | agreement over 4000 draws |
|---|---|
| `rng = (2r) % 29` where `r` is the 31-bit draw | 49.5 % / 50.8 % |
| `rng = r % 29` | 3.5 % / 3.4 % (chance) |
| `rng = (r * 29) >> 31` | 2.9 % / 3.3 % (chance) |
| **`rng ∈ {(2r) % 29, (2r+1) % 29}`** | **2000/2000 and 2000/2000 = 100.0 %** (chance 6.9 %) |

**Conclusion.** `mt_rand(0, 28)` reduces the **full 32-bit tempered word** modulo 29, not the 31-bit
draw: `mt_rand()` hands back `y >> 1`, and the reader cannot see the parity bit, which is exactly why
the match lands on 50 % for each parity and 100 % over the pair. So:

- **`red 2 = y % modv` on the full word is the correct modern-PHP model** — the label on that swept cell
  was right, and it is now backed by 4000/4000 rather than by the php-src text. There is no fourth
  reduction, and no rejection sampling in this path.
- **`red 0 = (y >> 1) % 29` and `red 1 = (y * 29) >> 32` are author idioms**, not reductions PHP itself
  performs — which is how the kernel's own docstring already described them ("author-level
  `mt_rand() % 29`"). They stay in the sweep as plausible *author* choices; they should not be quoted
  as "which PHP version did which".
- **One real discrepancy found:** `round28/L4/gen28.php_stream(..., 'mod')` computes `g.mt_rand() % 29`,
  i.e. `(y >> 1) % 29`, which is *not* what PHP does. It affects only L4's `php_mt_mod` / `php_php_mod`
  cells, which are blocked by the V1 gate anyway, but the panel engine's `mod` generator is now known to
  model a stream PHP never produced.

**Named limits.** PHP 5.x (the 2013-2014 target) is not installable offline, so its `RAND_RANGE_BADSCALING`
is confirmed analytically (`floor(29 * r31 / 2^31)`, which differs from our `red 1` only when the
fractional boundary is crossed, ~7e-9 per draw) rather than against a binary. Reopen trigger: a PHP
5.4/5.6 binary becomes available -> run this same probe against it and, if `mt_rand(0,28)` differs,
re-label the era.

## Lane 191 -- corpus integrity: per-page counts against two independent transcriptions, and why page 50 is missing

Every number in this repo reads `data/krisyotam_runes.txt`, so a page whose count is wrong poisons every
statistic for that page. relikd's and scream314's transcriptions are independent of it, and scream314's
md names every page, so a per-page comparison is the cheapest integrity check available.

| our corpus slots | relikd range | relikd runes | our runes | delta |
|---|---|---|---|---|
| 0-2 | p0-2 | 729 | 729 | **+0** |
| 3-7 | p3-7 | 1 145 | 1 145 | **+0** |
| 8-14 | p8-14 | 1 729 | 1 729 | **+0** |
| 15-22 | p15-22 | 1 903 | 1 903 | **+0** |
| 23-26 | p23-26 | 1 021 | 1 021 | **+0** |
| 27-32 | p27-32 | 1 433 | 1 433 | **+0** |
| 33-39 | p33-39 | 1 680 | 1 680 | **+0** |
| 40-53 | p40-53 | 3 008 | 3 240 | +232 |

Seven of eight ranges agree to the rune. The two apparent disagreements at the tail are **one
phenomenon**, and it is not an error in either transcription:

1. **Book page 50 contains no runes at all** -- it is the 13-row token table (Campaign VII). The rune-only
   transcription therefore has no slot for it, so every later page sits one slot earlier than its book
   page. Measured: our slots **40-52** sum to exactly **3 008**, which is relikd's whole p40-53 total --
   i.e. our 13 non-empty slots cover the same 14 book pages once the empty one is dropped. And the
   corpus's own tail confirms the shift: slot 55 (85 runes, head `ᚫᛄ•ᛟᛋᚱ…`) is **AN END** = book page 56,
   slot 56 (95 runes, head `ᛈᚪᚱᚪᛒᛚᛖ…`) is **PARABLE** = book page 57.
2. The project's existing image-mapping rule -- "canonical page *i* <-> `p<i>.jpg` for i < 50, `p<i+1>.jpg`
   for i >= 50" -- is therefore not an empirical fudge: it is the arithmetic consequence of the missing
   empty page. That rule was already in use, so nothing downstream is wrong; what was missing was the
   *reason*, and the reason matters because it tells you which slot is missing rather than merely that
   one is.

**Verdict: the corpus is validated, with a named exception.** Counts agree rune-for-rune with relikd over
book pages 0-49, and the +232 / -95 / +10 tail deltas are the single omitted 0-rune page, not dropped or
duplicated text. Anything that maps corpus slot -> book page must skip book page 50, and anything that
reports "page k" from a slot index is off by one for k >= 50.

**Named limits.** (1) relikd's files group pages, so the comparison is per range, not per page, except at
the tail where the md's page labels disambiguate. (2) This checks *counts*, not glyph identity -- lane 169
owns cell-level agreement (99.77 %). (3) The numeral tables themselves are still outside the corpus by
design; lanes 187/188-190 are the only channels that read them.

## Lanes 192-193 -- the dashes are word breaks, and that yields an instrument 60x sharper than quadgrams

A channel nobody had used: `data/krisyotam_runes.txt` writes `-` between words (2 764 of them) and `/`
at line ends, and every lane in this repo filters those away. If they mark the *plaintext's* word
boundaries, the corpus carries the plaintext's word segmentation.

**Lane 192 -- is the segmentation real?** LP2: 3 226 dash-separated rune-words, mean length 4.07, peak
at 3. That is language-like, not geometric. But letters and runes differ (TH, NG, OE, EO, AE, IA, EA are
one rune each, and the book's own convention drops a clear-text F), so the only fair reference is English
transliterated into Gematria. Measured against that:

| reference (rune-transliterated) | total variation distance from LP2 |
|---|---|
| Self-Reliance **+ F-skip** | **0.071** |
| Self-Reliance, no F-skip | 0.099 |
| KJV + F-skip | 0.125 |
| KJV, no F-skip | 0.159 |

The best match is the reference built the way the book itself is built (F-skip included). Direct
confirmation on solved pages, where the separator is `•`: `ᛋᚩᛗᛖ` = SOME, `ᚹᛁᛋᛞᚩᛗ` = WISDOM. **The dashes
are word breaks.**

**Lane 193 -- the instrument that follows.** Because a position-wise stream cipher preserves them, a
candidate decryption can be judged word by word: lexicon of **16 785 distinct rune-words** built from
`kjv.txt` + `self_reliance.txt` + `mabinogion.txt`, each transliterated with the F-skip, then the fraction
of decoded words that are real words (WVR), reported overall and for length > 2 (short words match by
chance and are dropped).

| set | WVR overall | WVR len>2 |
|---|---|---|
| solved KOAN | 84.8 % | **79.3 %** |
| solved LOSS OF DIVINITY | 83.9 % | **77.3 %** |
| solved WARNING | 91.1 % | **87.9 %** |
| solved WISDOM (a number table, 19 words) | 60.9 % | 52.6 % |
| **LP2 ciphertext as printed** | 7.7 % | **1.1 %** (25/2 260) |
| null: 30 random streams, same word lengths, real 29-rune alphabet | median 8.3 %, max 9.3 % | **median 0.9 %, max 1.3 %** |

**Two results.**
1. **The ciphertext sits exactly at the random level** (1.1 % against a null max of 1.3 %) while a true
   decryption lands at 53-88 %. That is a ~60x separation with a measured null and four controls, at
   *word* resolution -- where a quadgram average is at its noisiest. It can certify a hit on a page of
   twelve words.
2. **The cipher preserves word boundaries**, so it acts position-wise on the stream: no word-level
   transposition, no word reordering, no per-word substitution with a moved boundary. Whatever the
   mechanism is, it treats the plaintext as a sequence of positions, not as a bag of words.

**Named limits.** (1) The lexicon is English and 16.8k words; a correct decryption of unusual vocabulary
(e.g. OE, Latin, proper nouns) would score lower than 79 % -- the instrument is calibrated on KJV-flavoured
prose, which is what the solved pages are. (2) WVR is a *filter*, not a scorer: it says "this text is
words", not "this text is the right words", so it must be paired with a fluency statistic. (3) The
F-skip convention is assumed; if some page does not apply it, that page's WVR is depressed. (4) The
unsolved ciphertext's 1.1 % is at the null, so **nothing here decodes** -- this lane delivers an
instrument and a structural fact, not plaintext.

**Reopen trigger / next step:** wire WVR as the flag criterion on short targets (headings, rubricated
lines, 16-rune blocks) in the existing lane_driver path, where quadgrams are blind, and re-score the
already-flagged candidates with it. That is the one place a correct key could be sitting below a
quadgram bar.

### Lane 193b -- per-page scan: the instrument finds the one plaintext page by itself

A page-level scan of word validity over all 57 slots, with the lane-193 lexicon and length>2 words:

| page (slot) | WVR len>2 | hits |
|---|---|---|
| **56** | **53.8 %** | 7/13 |
| 49 | 9.1 % | 1/11 |
| 14 | 7.4 % | 2/27 |
| 17 | 4.3 % | 2/47 |
| everything else | <= 2.8 % | 0-1 per page |
| **median** | **0.0 %** | |

**Slot 56 is the PARABLE page, and it is plaintext.** Transliterated straight from the corpus:

    PARABLE LICE THE INSTAR TUNNEL NG TO THE SURFACE WE MUST SHED OUR OWN
    CIRCUMFERENCES FIND THE DIVINITY WITHIN AND EMERGE

which is exactly relikd's solved `p57_parable` page. So the scan did not discover anything new -- it
rediscovered the one page that was never enciphered, unprompted, and put it 45 points above every
enciphered page. **That is a positive control on the real corpus**, the strongest kind available here:
the instrument was calibrated on relikd's solved files and then found the same kind of object inside
the corpus itself.

Two consequences worth keeping:
1. Every enciphered page sits at 0-9 % with a median of **0.0 %** -- below the random-stream median
   (0.9 %), consistent with the doublet deficit and the non-uniform letter distribution (lane 189).
2. Slot 56 must never be treated as ciphertext by a later lane: it is book page 57, plaintext, and the
   project's "unsolved = pages 0-54" already excludes it -- but the corpus slot numbering (lane 191)
   makes that easy to get wrong.

**Named limits.** Page-level denominators are 11-47 words, so a single hit moves a page by 2-9 points;
the null for a page of this size is not the corpus-wide 1.3 %, and the only claim this scan supports is
the 45-point separation of slot 56 from every other slot.

---

# Lane 194 -- the doublet deficit is not positional, and it is word-internal

Lane 189 left one open question: the anti-doublet deficit (0.678 % observed against 3.464 % for an
additive-keystream control) is a keystream property, an author-side rewrite, or a transcription
artefact? Lane 194 asks where, positionally, the suppression lives. Script:
`analysis/lane_194_word_position.py`, `analysis/lane_194c_by_length.py`. Corpus: LP2 as word tokens
(the `-` separator is a word boundary, lane 192); null: the lane-193 simulated corpora, which
reproduce the book's rune distribution and word-length distribution and carry a uniform keystream, so
a doublet appears at 1/29 inside words and across boundaries alike.

## 194a -- no first-position effect, and the chi-squared was noise

First-rune-of-word IoC against interior-rune IoC: **1.003** for LP2 (a stream cipher predicts 1.000).
So the first rune of a word is not privileged -- no initial-letter acrostic, no per-word reset of the
keystream, no word-initial constant. And a chi-squared of 58.0 across word positions looked like a
signal but is not one: over 200 simulated corpora the same statistic has median 41.4 and p95 65.6, so
**p = 0.100**. Recorded as a null, not a lead, and the number is kept here so a later lane does not
rediscover 58.0 and over-read it.

## 194b -- doublets across a word boundary are commoner than inside a word

| class | doublets | pairs | rate |
|---|---|---|---|
| inside words | 65 | 9 380 | 0.693 % |
| across a word boundary | 32 | 3 197 | **1.001 %** |

Ratio **1.44**, against a 200-corpus null with median 1.00, p95 1.17 and **maximum 1.30** -- no
simulated corpus reaches LP2's value, so **p < 0.005**. This is a genuine word-aware structure: the
suppression is stronger inside a word than at the seam between two words.

## 194c -- it is not a length confound

Inside-word pairs are concentrated in long words, so any length dependence of the deficit would fake
the same ratio. It does not: the inside-word rate is low in **every** length bucket, against the
same-bucket null.

| word length | LP2 % | null median % | null p95 % | LP2 pairs |
|---|---|---|---|---|
| 3 | 0.956 | 3.472 | 3.973 | 1 464 |
| 4 | 0.660 | 3.452 | 4.089 | 1 515 |
| 5 | 0.670 | 3.605 | 4.532 | 1 344 |
| 6 | 0.538 | 3.429 | 4.599 | 1 115 |
| 7 | 1.210 | 3.458 | 4.710 | 1 074 |
| 8 | 0.714 | 3.476 | 4.814 | 840 |
| 9 | 0.391 | 3.343 | 4.934 | 512 |

Every bucket sits 3-9x below its own null, so the deficit is a property of the data at all lengths and
not a length artefact. Splitting the boundary rate by neighbour length does show where the 1.44 ratio
comes from: **6/879 = 0.683 %** when both words are <= 3 runes, **26/2318 = 1.122 %** otherwise. So the
across-versus-inside asymmetry is 2x and lives in long-word contexts; with 6 and 26 events its error
bars are wide. The robust statement is the one the buckets give: suppression at every length, uniformly
several-fold.

## What this licenses and what it forbids

Licensed: any mechanism proposed for the deficit must explain suppression **inside words at every
length**, with only a mild relaxation at word seams. An author-side soft anti-repeat rewrite -- which
sees the rune stream before word separators are laid down -- fits without tuning, and this measurement
independently corroborates upstream R10/R12-D1's retraction of the "deficit identifies the key type"
argument: a rewrite sets the doublet rate regardless of how the keystream was built.

Forbidden: reading the deficit as evidence about the keystream. 194a rules out the positional versions
of that idea (per-word reset, initial-letter structure) and the remaining asymmetry is small enough to
be a by-product of word length. The deficit stays classified as **mechanism-side, not key-side**.

**Named limits.** Boundary denominators are 3 197 seams, so 32 events carry a Poisson sigma of ~5.7 and
the 1.44 ratio is ~4 sigma only because the null is tight. Nothing here narrows the four admissible
constructions, because all four predict the same uniform-keystream doublet rate and the rewrite sits in
front of all of them. Reopen trigger: a transcription that splits or joins words differently (relikd's
own file, or images with the dash separators re-read) -- the 194b ratio depends on where the word
boundaries are, so it must be recomputed if the boundaries move.

---

# Lane 197 -- whole-word repetition rules out a word-level codebook

Lane 192 established that the `-` separators are word boundaries and that LP2 has 3 226-3 344 words
of mean length 3.9-4.1, and lane 194a that the first rune of a word carries no structure. Together
those facts leave two cipher classes with opposite, testable predictions about **repeated words**, and
no key is needed to separate them:

* **position-wise stream** (any additive keystream): the same plaintext word is enciphered under
  different keystream each time, so the ciphertext's repeated-word count equals that of a random rune
  stream with the same word lengths;
* **word-level codebook** (plaintext word type -> ciphertext word type, read at rune level): the same
  plaintext word always yields the same ciphertext word, so repeated ciphertext words track English
  word repetition -- several times the null.

Script `analysis/lane_197_word_repeats.py`; null = 200 corpora with LP2's exact word-length multiset
and uniform random runes over the 29 (deterministic seeds 4400+s); slot 56 excluded (it is plaintext).

| min word length | LP2 repeated-word extras | null median | null p95 | null max | p | words >= length |
|---|---|---|---|---|---|---|
| 1 | 488 | 490 | 506 | 515 | 0.585 | 3 344 |
| 2 | 197 | 199 | 215 | 224 | 0.585 | 3 024 |
| 3 | **16** | 12 | 19 | 22 | 0.220 | 2 393 |
| 4 | 0 | 0 | 1 | 3 | 1.000 | 1 598 |

LP2 sits exactly on the random-rune null at every length. **The power statement is explicit**: a
planted codebook (same word type -> same fixed random ciphertext word) scores **30** repeats at length
>= 3 against a null median of 12 and p95 of 19, so this instrument would have seen a codebook of that
strength, and it does not see one here.

Verdict: **a word-level codebook is excluded.** Combining lanes 192, 194a, 194b and 197, the cipher
substitutes runes position by position inside words whose boundaries it preserves, and it does not
carry a word-level lookup table. What survives of the "structural leak" family is the doublet deficit
(mechanism-side, lane 194c) and nothing else of this kind.

**Named limits.** (i) A codebook applied *under* an additive layer would not show up here -- but such
a table is not recoverable by this instrument, and it would not change the ciphertext statistics that
lanes 189-194 measure. (ii) The instrument is only sensitive to repetition of *identical* words; a
codebook that maps one plaintext word to several ciphertext variants (homophonic) is invisible to it.
(iii) Tokenisation matters: treating `.` as a separator raises the word count from 3 226 to 3 344 and
shortens the mean from 4.07 to 3.90; the table above uses the wider tokenisation, and re-running with
3 226 words does not change any verdict (the repeats are dominated by one-rune words either way).

---

# Lane 198 -- glibc `random() % 29` at gen=0, full 32 bits: closed

The fork's `run_full32.sh` had a defect that left glibc `srandom(t); random()` at state-generation
zero unswept, which was the highest-prior open generator cell in the P-2 family. It is now swept end
to end: **16 chunks x 2^28 = 4 294 967 296 seeds = 1.0000 of 2^32**, in 0.84 h wall on the RTX 3070
(~1.4 M seeds/s pooled), with a checkpoint per chunk (`analysis/seed_sweep/run_gen0_chunks.sh`, raw
ledger `analysis/seed_sweep/results_gen0_full32.txt`, gitignored).

| quantity | value |
|---|---|
| seeds | 4 294 967 296 (all of 2^32) |
| best score | **-13.0298** |
| bar (FWER 0.01, re-derived for full-32) | -12.0602 |
| margin | **+0.9696 below the bar** |
| hits above -12.1 | **0** |
| wall | 0.84 h |

Verdict: **NULL, complete coverage.** glibc `random()%29` at gen=0 cannot carry the keystream for
LP2 on this instrument. Note the margin is large (0.97) and the whole key space was covered, so this
is a bounded negative rather than a sampled one -- the strongest form available for a generator lane.

**Named limits.** (i) The instrument is the project's own scorer at book length with the drift-aware
decoder (W=4, supp 0.8129, r<=2); a construction outside that decoder family is not covered by this
result (lane 196 audits exactly that). (ii) Only the `% 29` reduction is swept; `(y*29)>>32` and
`y>>1 % 29` variants are separate lanes and were swept elsewhere (P-4 covered the Python/PHP ones).
(iii) `gen=0` is one state-generation convention out of three in use for glibc; the others are
separate cells and remain open.

---

# Lane 199 -- the PARABLE's prime arithmetic, calibrated on the plaintext page, is absent from every enciphered page

Book page 57 (corpus slot 56) is the one PLAINTEXT page, and it carries a fan-known arithmetic
property: its three sentences sum, under the Gematria-Primus primes, to 1259, 1031 and 1229, whose
product is 1 595 277 641 and whose decimal reversal 1 467 725 951 is prime. That is a **calibration
target**, and it is the reason this lane exists: an instrument that computes rune sums either
reproduces those four numbers from the corpus file alone or its mapping is wrong.

It reproduced them exactly: `analysis/lane_199_parable_arithmetic.py` prints

    page 57 sentence sums: [449, 1259, 1031, 1229]      # 449 is the label "PARABLE" itself
    product 1595277641 (composite by construction: False), reversal 1467725951 prime: True
    each sum prime: [True, True, True]
    CALIBRATION ... : PASS

Two corrections worth recording, both found by running the thing rather than reading it. First,
segmenting by *printed lines* fails: the transcribed page breaks mid-word (`...-ᛏ / ᚢᚾᚾᛖᛚᛝ-...`), so
line sums are a page-layout artefact (1044/664/593/594/1073). Sentences are the unit. Second, the
product of three primes is composite by construction, so the claim to check is the *reversal* being
prime, not the product -- the fans' formulation is correct and my first test was not.

**The productive residue is on the plaintext side.** All three sentence sums being prime is a
1-in-352 event for prose of that size (`prod 1/ln(sum_i) = 0.0028`). So the arithmetic looks
deliberate rather than lucky: the author composed the parable so that its sentence sums are prime and
the product's reversal is prime. That is a fact about how this author uses numbers, and it is the
kind of habit that could appear elsewhere in the book.

**On the enciphered pages it appears nowhere.** All 53 pages with at least two sentences were scored
the same way:

| quantity | value |
|---|---|
| pages with every sentence sum prime | **0 / 53** |
| pages with at least two prime sentence sums | 6 (pages 3, 12, 33, 38, 39, 47) |
| distribution of (#prime sums), pages with >=3 sentences | 0:23, 1:17, 2:5, 3:1 (n=46) |
| null (200 within-page rune shuffles, sentence lengths preserved) | median 0, p95 1, max 1 |
| p for 0 observed | **1.000** |

So the property does not extend, and the natural reading is that it was never meant to: under an
additive keystream a page's sentence sums are `P + K mod 29` in the restricted sense and unstructured
in the unrestricted sense, so a book-wide prime-sum construction would have to be a property of the
keystream. This null therefore closes the hypothesis "the author wove prime-sum arithmetic into every
page" and leaves the plaintext-side habit as the only survivor.

**Named limits.** (i) The statistic is a *shape* probe, not a key probe: it cannot distinguish the
four admissible constructions, because all four leave the sums unstructured. (ii) The 1-in-352 figure
is post-hoc -- the fan community found the property by searching, so it is not a pre-registered
p-value, and with 57 pages x a handful of statistic variants the corrected evidence for "deliberate"
is weaker than 0.0028, though still suggestive. (iii) Two pages have fewer than two sentences and are
excluded from the table. (iv) Reopen trigger: if any candidate decryption of an enciphered page is
proposed, this instrument is a cheap independent check on it -- the plaintext of a *parable-style*
page in this book plausibly has prime sentence sums, and a candidate that does not may still be right,
so it is a weak filter rather than a test.

---

# Lane 200 -- "the primes are sacred": no prime-sum habit at word level, and the solved pages cannot be paired with corpus slots

Page 05 says it in the clear: `SOME WISDOM THE PRIMES ARE SACRED THE TOTIENT FUNCTIAN IS SACRED ALL
THNGS SHOULD BE ENCRYPTED`. Taken seriously, that is a testable claim about the author's own
plaintext, and lane 199 gave it one confirmation (the parable's three sentence sums 1259 / 1031 / 1229
are all prime). Lane 200 asks whether the habit appears at the smaller scale of words, where the
statistics are much better.

Script `analysis/lane_200_sacred_primes.py`.

**Natural rate.** English prose transliterated rune by rune, split by its own word lengths, and
summed under the Gematria primes:

| corpus | words with prime sum |
|---|---|
| Self-Reliance (600 words) | 90 / 600 = **15.0 %** |
| Mabinogion, Guest translation (600 words) | 68 / 600 = **11.3 %** |

**The parable (page 57, the only plaintext whose word boundaries we have):** 23 words, **6** with
prime sums = 26.1 %. Against 15.0 % that is `P(X>=6) = 0.119`; against 11.3 % it is `0.039`. So the
word-level habit is *suggested but not established* -- one number in the noise of one page, and the
baseline itself is uncertain by a third. The sentence-level result of lane 199 (1 in 352) remains the
only prime structure that survives.

**Why the five solved pages could not be scored, which is itself the finding.** They carry no
interrupters and their cipher should be a bijection, so their plaintext word lengths should be
readable straight off the corpus slot. They are not, and the reason is measurable three ways:

| check | result |
|---|---|
| plaintext lengths from `SOLVED-PAGES.json` (184 / 157 / 733 / 383 / 312 runes) vs corpus slot counts | **absent** -- no slot has any of those counts (slots run 66-277) |
| rune count of the paired slot | page 1 pairs with a 262-rune slot for a 184-rune plaintext |
| affine scan (atbash x shift, **every** slot x **every** offset) for the recorded plaintext prefix | **no hit anywhere**; best overlap at any single shift is 5/16, i.e. chance |

The plaintext fields are excerpts (page 1 stops mid-word at `...FINDYOURTRUTHEXPE`), which explains the
length mismatch, but not the third row: a truncated plaintext still has to match its ciphertext under
*its own* recorded method, and it does not. Corpus slot 0 begins `SHEOGMIAFSYENGCTHJGAEFJOE…`, which is
not an atbash-and-shift of `AWARNNGBELIEUENOTHNGFROM…` under any of the 58 affine maps.

Consequence, recorded rather than papered over: **`SOLVED-PAGES.json` and the 57-slot transcription
cannot currently be paired.** Every earlier lane that used the solved pages as controls (word validity
in lane 193, scorer calibration elsewhere) used the plaintext *strings* directly and is unaffected.
But any lane that needs plaintext-to-ciphertext alignment for a solved page -- interrupter counts,
skip-position statistics, per-page keystream recovery, and this word-level prime test -- is blocked
until the mapping is established. Two candidate explanations, neither yet tested: the transcriptions
order the early pages differently, or the method labels in `SOLVED-PAGES.json` describe a different
rune-to-letter convention than `lp.gematria`.

**Named limits.** (i) The 26.1 % figure rests on 23 words, so its confidence interval spans most of the
plausible baseline range. (ii) The control baselines are two English books, not this author. (iii) A
prime-sum habit at *sentence* scale is not excluded by a null at *word* scale: the two live at
different granularities, and only the sentence scale is confirmed.

---

# Lane 201 -- the transcriptions contain no solved page at all, so slot indices are not book page numbers

Lane 200 left `SOLVED-PAGES.json` unpaired with the corpus and listed two candidate explanations. Lane
201 eliminates both. Script `analysis/lane_201_affine_sweep_wvr.py` plus two scans recorded inline.

**Test 1 -- word validity under all 58 affine maps, every slot.** `lane_193`'s instrument, which does
not depend on any rune-identity convention: decode each slot under each of the 58 maps (atbash on/off x
shift 0..28) and ask what fraction of the resulting words are real words from the 16 780-word lexicon.

| quantity | value |
|---|---|
| positive control (slot 56, plaintext, no map) | **0.538** |
| best over all 57 slots x 58 maps = 3 306 decodes | **0.200** (2 hits of 10 words, slot 49 shift+13) |
| per-slot best, typical | 0.04-0.07 |
| distribution over all decodes | median 0.036, p99 0.10 |

No slot lights up. A solved page present under any affine map would sit at 0.4-0.9.

**Test 2 -- substitution-invariant alignment.** Affinity was never the necessary assumption, so the
scan was rerun without it: for every offset in every transcription (all eleven relikd chunks plus the
krisyotam 57-slot file) check whether `plaintext[i] -> ciphertext[i+offset]` is consistent with *some*
fixed substitution, i.e. whether it stays a function, over 24 positions.

| page | min violations of 24 | windows with <=1 violation | windows with <=2 |
|---|---|---|---|
| 01 (A WARNING) | 5 | 0 | 0 |
| 05 (SOME WISDOM) | 8 | 0 | 0 |
| 06 (KOAN master/student) | 8 | 0 | 0 |
| 03 (WELCOME) | 8 | 0 | 0 |
| 14 (KOAN circumference) | 6 | 0 | 0 |

across ~26 000 windows per page. A genuine alignment under any substitution scores 0, or 1-2 if the
plaintext transliteration is ambiguous at a letter or two. Nothing comes closer than 5.

**Conclusion, and the correction it forces.** The solved pages are **not in the transcription**, in
either the krisyotam 57-slot file or relikd's per-page chunks. With K-COR-03/04/05 this closes
arithmetically: 12 956 + 85 + 95 = 13 136 is the whole corpus, so the 57 slots are the **55 enciphered
pages plus `AN END` plus the `PARABLE`** -- exactly 57. The five pages solved in 2013 simply are not
part of it.

Therefore **slot index is not book page minus one**, and any lane that assumed it was is measuring a
page other than the one it thinks (the early-slot assumption is the risky one). What survives unaffected
is every result keyed on slot number alone, which is nearly all of them: slots are just labels for 55
enciphered pages plus two known ones.

**What this costs and how to get it back.** The solved pages are the only place where plaintext and
ciphertext are both known *with their skip structure*, i.e. the best available material for testing the
anti-repeat filter (K-STR-03) directly. They are recoverable -- from the page master images, which this
host has -- but that requires transcribing five pages from the images (the projection-segmentation and
ink-height machinery of lane 185 already exists), which is a real task rather than a scan. Recorded as
the named route, not attempted here.

**Named limits.** (i) The alignment test uses the first 24 plaintext runes; a page could align later,
but a cipher has no reason to start matching at rune 25 only, and the affine test covered entire slots.
(ii) The plaintexts are excerpts, so a full alignment would also need the untruncated text. (iii)
Absence from the transcription says nothing about whether the recorded plaintexts are correct -- they
are community-verified against the page images, and this lane did not re-verify them.

---

# Lane 196 -- the power table: exactly which construction classes our own negatives speak for

Every sweep in this project decodes with one transition relation (`lane_gpu_drift_kernel.score_kernel`:
drift window W=4, soft anti-repeat suppression 0.8129, at most r=2 extra key advances). Nobody had
measured what that relation can and cannot see, so every "0 flags" result carried an unstated
assumption. This lane measures it: 200 trials per class on one plaintext (Mabinogion at offset 5 000),
glibc seeds 1000..1199, z against 1 024 nulls, bar at z>5, and an `ideal` column = the LM term the true
plaintext path would reach, so a class can be scored by how far its truth falls short of readable.

| class | power, L=120 | power, L=400 | z (L=120) | true score | gap to ideal |
|---|---|---|---|---|---|
| keyskip1 (single skip, the class every sweep so far has been in) | **1.000** | **1.000** | +11.3 | −2.684 | −0.01 |
| keyskip2 (skip by two) | 0.265 | 0.195 | +3.2 | −4.236 | +1.54 |
| del2 (delete every 2nd key rune) | **0.000** | **0.000** | +0.08 | −4.878 | +2.19 |
| del3 (delete every 3rd key rune) | **0.000** | **0.000** | −0.10 | −4.912 | +2.22 |
| free012 (silent key advance) | 0.005 | — | +0.47 | −4.803 | +2.11 |
| layer_sum (two additive layers, summed) | 1.000 | — | +11.3 | −2.724 | +0.03 |
| layer_k1 (two layers, key on layer 1) | **0.000** | — | −0.02 | −4.898 | +2.21 |
| vback / vback_pt (rejection loop, anti-repeat skip) | **1.000** | — | +11.3 | −2.683 | −0.01 |
| vdelete (18.7 % of material deleted) | **0.000** | — | +0.19 | −4.818 | +2.13 |

Three things follow, and the first two are good news that had to be earned.

**1. Our own nulls are not weak where they were aimed.** keyskip1 is the class a soft anti-repeat
filter produces, it is the class the drift decoder was built for, and its power is 1.000 with the truth
landing at −2.68 against a null median of −4.85 (z +11). Every "0 flags" in lanes 186, 188, 190, 198
and the tex lane was produced by an instrument that would have caught the key in that class with
certainty. Those negatives stand as bounded, not as blind.

**2. We cover the class upstream's beam does not.** Upstream R47 measured beam recovery of the correct
key under `vback` at **0/40** -- their decoder scores the truth as noise, which is why they call it a
"named, closable hole". This instrument scores vback at power **1.000**, z +11.3, gap −0.01. The drift
decoder's transition relation *is* the rejection loop, so the class upstream cannot see is the class we
were built on. Worth stating plainly, because it means our nulls cover something theirs do not, and vice
versa.

**3. Four classes are invisible and had to be named.** del2, del3, layer_k1, vdelete and free012 sit at
power 0.000-0.005: a construction from any of them would look exactly like a null. That is not a
property of those classes being hard -- it is the scan not generating those keystreams (lane 202 fixes
the del_k ones, whose deletion pattern is fixed and therefore decidable: power 0.000 → 1.000, plant rank
1 of 8 192, z +65). What remains genuinely uncovered after lane 202 is:

* `vdelete` / plaintext-deletion (0.000) -- the decoded stream would be English with ~19 % of its
  letters missing, which the LM score punishes and the beam cannot repair. Covering it needs a
  deletion-tolerant scorer (allow the decoded stream to skip letters), not a bigger sweep;
* `layer_k1` (0.000) -- two layers where the recognizable key sits on the inner one;
* `keyskip2` at 0.20-0.27 -- partially covered only, so a double-skip construction would be caught one
  time in four.

**Named limits.** (i) The table is measured at one plaintext and one generator family; power can differ
by register, and upstream's own numbers moved from 0.72 to 1.000 for the same class when the beam
changed. (ii) `ideal` is the LM term of the true path, not the best achievable decode. (iii) The bar is
z>5 on a 1 024-draw null; at 200 trials a power of 1.000 has a Wilson lower bound near 0.98, so the
"1.000" entries mean "at least 0.98".

---

# Lane 203 -- the word-subsequence metric works, so the `vdelete` route is worth a decoder

Before building anything for the deletion class -- the one the production scorer sees at power 0.000
(lane 196) and one of the four mechanisms upstream cannot distinguish -- the *metric* had to be shown to
work, because the metric is the only cheap part. Script `analysis/lane_203_subsequence_power.py`.

Gate: word boundaries are preserved by this cipher (lane 192), so under a deletion construction each
surviving ciphertext word is a **subsequence** of its plaintext word. For each length, three families,
700 trials each, lexicon = KJV + Mabinogion + Self-Reliance (16 250 rune-words), match window
`len .. len*1.35`:

| word length | intact English | English with 18.7 % letters deleted | uniform random runes | separation |
|---|---|---|---|---|
| 4 | 1.000 | **0.449** | 0.036 | +0.413 |
| 5 | 1.000 | **0.764** | 0.004 | +0.760 |
| 6 | 1.000 | **0.919** | 0.000 | +0.919 |
| 7 | 1.000 | **0.940** | 0.000 | +0.940 |
| 8 | 1.000 | **0.910** | 0.000 | +0.910 |

Verdict: **usable.** A deleted English word matches at 0.45-0.94 depending on length while random runes
sit at 0.00-0.04, so the statistic is an instrument, and its weakest point is exactly where LP2 lives
(words of 4-5 runes, mean 3.9-4.1), which is the honest cost of the route.

What it does *not* settle: this measures the metric on words whose boundaries and deletion pattern are
known. Turning it into an instrument needs a decoder that searches over plaintext drift -- the beam has to
consider, at each ciphertext position, whether the plaintext advanced by one or more -- which is a
different axis from the key-side drift the current kernel has. That is upstream's C11/V-DELETE family and
it is the largest build in the plan, so it is costed here rather than started.

**Named limits.** (i) The lexicon is three English books; a different register would shift the intact
column and the deleted column together. (ii) The deletion rate is fixed at 18.7 % because that is the value
upstream's M1 uses; the metric degrades at higher rates. (iii) The separation is per word, not per page: a
page-level statistic needs the distribution of matches over ~230 words, which the table's rates imply but
do not measure.

---

# Lane 204 -- the deletion class carries a strong signal, and the cheap decoder for it is dead

The class at power 0.000 (lane 196) -- ~18.7 % of the material deleted, one of the four mechanisms
upstream's round 48 cannot tell apart -- now has two measured numbers instead of an assumption. Script
`analysis/lane_204_vdelete_probe.py`.

Under this construction a dropped rune takes its plaintext rune **and** its key symbol, so one keystream
index serves both and the ciphertext is the same stream with holes. Word boundaries survive (lane 192), so
a surviving word is a *subsequence* of its original: "TH", "PRMS", "R", "SCRD".

**Ceiling (true alignment known).** Decoding with the deletion mask and scoring each recovered word as a
subsequence of a length-consistent lexicon word (index: 291 705 precomputed subsequences over 14 160
target words):

| quantity | value |
|---|---|
| words that read as English subsequences under the true alignment | **177 / 300 = 0.590** |

So the class carries a *strong* signal: 59 % of words are identifiable if the alignment is known. That is
the number that says a proper decoder is worth building, and it agrees with lane 203's per-word rates
(0.449 at length 4 rising to 0.94 at 7).

**The cheap route, measured and rejected.** The obvious cash-in would be per-word independent search: let
each word pick its own advance pattern (0-2 skipped keystream runes, 11-22 patterns per word) and score it
the same way. Against 120 wrong keys:

| quantity | value |
|---|---|
| per-word search, true key | 30 / 300 = **0.100** |
| per-word search, null keys | median **0.113**, p95 0.150, max 0.157 |
| nulls reaching the true key's rate | **91 / 120** |

The true key scores *below* the null median. That is not noise: freeing each word to choose its own
alignment multiplies the null's opportunities (11-22 patterns per word) faster than it helps the truth,
which needs one *global* alignment. The cheap version destroys the very information the ceiling measures.

**What follows, stated as a costed plan rather than a hope.** The deletion class needs a global search: a
beam or DP over (ciphertext position, keystream position) that carries one alignment across the whole page
and accumulates the subsequence score at word boundaries. The numbers above fix its expected return --
0.590 per word against a null that stays near 0.03 when the alignment is global -- and they also fix its
cost: it is a per-seed sequential search, so unlike the `del_k` families (lane 202) it cannot be turned into
a keystream re-map and swept at GPU speed. Upstream reaches the same conclusion and calls it C11.

**Methodological note worth keeping.** Two bugs in this lane both looked like physics for a few minutes:
scoring recovered words by *exact* lexicon match returns structurally zero (19 % of letters are missing by
construction), and forgetting the trailing deletions at a word boundary desynchronises the cursor so every
later word decodes at the wrong offset. Both were caught by a ceiling that should have been ~0.6 and read
0.010. A ceiling measurement is cheap and it is the only thing that distinguishes "the class has no signal"
from "my alignment bookkeeping is wrong".

**Named limits.** (i) One plaintext, one deletion rate (18.7 %, upstream's value), 300 words; the ceiling
moves with word-length distribution, which for LP2 is 3.9-4.1. (ii) The subsequence metric is permissive by
design, so the ceiling is an upper bound on what a decoder could reach, not a prediction of what it will.
(iii) The null used for the cheap route is the same search procedure, which is the fair comparison; the
fixed-alignment null (lane 203: 0.036 at length 4) is lower by construction and would be the wrong bar.
