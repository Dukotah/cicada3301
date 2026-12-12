# LANE-196 — POWER AUDIT: which construction classes our own scorer physically cannot see

**Branch** `vibe/lp-audit-2026-12` · **script** `analysis/lane_196_power_audit.py` ·
**artifact** `analysis/lane_196_power_audit.json` · **GPU** RTX 3070 Laptop 8 GB, CuPy 14.2.0

The question is not whether the cipher is broken. It is: for each class of construction, what is the
power of the test that produced our negative? A negative is worth exactly the power of the instrument
that produced it, and the production sweep has **one** transition relation.

---

## 1. What the GPU pipeline actually uses

**Chain.** `lane_driver.py --specs …` → per chunk of 8 192 seeds → `keys_for(family, seeds, m)` builds
the key rows **on the device** (`php`, `php_php`, `py27`, `glibc`, pdfTeX; `m = len(C) + 1400`) →
`lane_gpu_drift_kernel.score_kernel(C, Kg, L2)` → per-row score → screening → z → ledger.

**Decoder (the whole relation, one thread per candidate key):**

```
p_i   = (c_i − K[j+d]) mod 29                          d ∈ {0,1,2,3}          (RMAX = 3)
admit  ⇔  ∀ t < d :  K[j+t] == (c_{i−1} − p_i) mod 29   ("v(acc)", keyskip1)
score += L2[p_{i−1}, p_i] + d·log(0.812884)
                       + [d = 0 ∧ c_i = c_{i−1}]·log(0.187116)
beam: best 8 partial paths per key row;  score = best total / n
```

So it is `driftbeam` `mode="keyskip1", max_skip=3, max_free=0`, beam 8, with the census priors
(skip 0.8129 / doublet 0.1871 — round48/M1's fitted `delta`). **Eleven findings about it are named in
§6**; the two that matter for the audit are that `lam`/`max_free` do not exist as parameters, and that
the plaintext index advances by exactly 1 per printed rune, always.

**Null and bar, exactly as the driver builds them.** The first chunk of every lane is full-scored;
`null_median = median(scores)`, `null_sd = sd(scores)` over that all-wrong chunk; `z = (score −
median)/sd`; a flag is `z > 5.0`, and counts are kept at 5.0/5.5/6.0/6.5/7.0. With `--prefix 1500`
a seed must reach prefix `z > 5.0` to be queued, and queued survivors are confirmed at full length
against the same lane null.

**Classes it covers, as a formula.** The relation is the set of alignments where the key cursor
advances by 0–3 per printed rune **and every skipped key equals one fixed value determined by the next
accepted key**. Equivalently: *rejection loops that burn exactly one draw*, at any trigger rate and
any plaintext, plus the plain additive case. Nothing else.

---

## 2. Plants and protocol (one plaintext, one key family, 200 seeds)

* **Plaintext**: `data/keys/self_reliance.txt`, runes **[5000, 5000+L)**, `L ∈ {120, 400}`, unspaced —
  the same text for every class, so the achievable LM score is one number per `L`
  (`ideal` = −2.6909 at L=120, −2.7227 at L=400) and classes are compared on the same signal.
* **Keys**: the pipeline's own `glibc_keys_device` streams, **seeds 1000..1199, one seed per trial** —
  200 trials are 200 seeds of a family the driver really sweeps. (Seeds start at 1000 because
  `srandom(0) == srandom(1)`, see L9.)
* **Null**: 1024 further glibc seeds (100000..) scored **on the same ciphertext**, median/sd as above.
* **Power** = fraction of the 200 trials whose **true** key clears `z > 5.0`. This is the definition
  the register audits used (0/40, 0.72, 1.000) and the only one that is a property of the class
  rather than of one lucky plant. **Caveat on the bar:** `z > 5.0` is the driver's *screening* and
  marginal threshold; a fresh sweep is finally judged against an *absolute* score bar derived from
  its own null's extreme value (lane 144: −3.4400 for 2^24 cells), and lane 149 is the proof that the
  two differ (28 flags by z>5, none by the absolute bar). Power at the absolute bar is therefore a
  little lower than every number below — but it is lower for **all** classes comparably, so the
  comparison across classes, which is what this lane is for, is unaffected.
* **The instrument is not re-implemented**: phase A calls `score_kernel` verbatim; §7's variants come
  from an extended kernel whose `maxfree=0, lag=0, RMAX=3` case is asserted **bit-identical** to it.

**Gates — all PASS** (a lane that fails these measures nothing):

| gate | measurement | verdict |
|---|---|---|
| G1 control | `keyskip1` power **1.000 / 1.000** at L=120/400 | PASS |
| G2 driver shape | one C, 200 rows: true row ranks **1/200**, z = 24.8 | PASS |
| G3 null is null | max z of a fresh 4096-key null = **4.28** (< bar) | PASS |
| G4 parity | extended kernel vs `score_kernel`, worst \|Δ\| = **0.00e+00** | PASS |
| G5 dead argument | `W=1` and `W=64` give identical scores (the beam is 8) | confirmed |

---

## 3. The table

Power at the project bar `z > 5.0`, 200 trials each. `ideal` is the same for every row of a column;
the `score` column is the kernel's own mean-bigram scale (English ≈ −2.69, random keys ≈ −4.88 here).

| class | power L=120 | power L=400 | score 120 / 400 | takes it? | consequence |
|---|---|---|---|---|---|
| **A0 keyskip1** — additive + 1-draw rejection | **1.000** | **1.000** | −2.68 / −2.73 | **yes — exact** | the only class our negatives speak about |
| **A1 keyskip2 / `skip_by_two`** — rejection burns **2** draws | **0.265** | **0.195** | −4.24 / −4.58 | **partly, by luck** | a `skip_by_two` negative on this kernel is void |
| **B1 delete every 2nd key** (key-only) | **0.000** | **0.000** | −4.88 / −4.88 | **no** — but see §7c | fixed by *generating* the gap: **1.000** (lane 202) |
| **B2 delete every 3rd key** | **0.000** | **0.000** | −4.91 / −4.89 | **no** — but see §7c | same: **1.000** under `gap: k` |
| **C1 free-skip, q = 0.12** (silent advance) | **0.005** | **0.000** | −4.80 / −4.87 | **no** | V-SILENT key-only untested |
| **D1 two-layer, summed key** | **1.000** | **1.000** | −2.72 / −2.77 | **yes (the SUM)** | covered only if the sum is enumerated |
| **D2 two-layer, layer-1 only** | **0.000** | **0.000** | −4.90 / −4.89 | **no** | a product keyspace is not searchable |
| **E1 V-BACK, ct-doublet trigger, unbounded roll** | **1.000** | **1.000** | −2.68 / −2.73 | **yes — exact** | see §5, first bullet: this *is* keyskip1 |
| **E2 V-BACK, pt-doublet trigger, unbounded roll** | 1.000 | 0.975 | −2.75 / **−4.20** | **no** (signal lost) | the roll is geometric (mean 5.9 draws), unreachable |
| **F1 V-DELETE, δ = 0.187** (plaintext drift) | **0.000** | **0.000** | −4.82 / −4.81 | **no** | needs a different kernel; project has one, driver never dispatches to it |

Reading the `score` column against `ideal` gives the **mechanism**: rows at `ideal + 0.01` were fully
recovered; rows at `ideal + 2.1` are `null + 0.2`, i.e. the true key scored as noise — the signature
of a relation mismatch, not of a weak signal.

### 3b. Geometry — the caps each class *needs* (no beam, no GPU)

`reach` reads the required parameters straight off the plants
(`d = used[i] − used[i−1] − 1`; `expl` = skipped keys that satisfy `v(acc)`).

| class | needs RMAX | needs max_free | needs SMAX (plaintext lag) | positions violating production's relation | production can represent? |
|---|---|---|---|---|---|
| keyskip1 | 2 | **0** | 0 | 0 | **yes** |
| keyskip2 / skip_by_two | 4–6 | **2–3** | 0 | 121 / 432 | no |
| delete every 2nd key | 1 | **1** | 0 | 2279 / 7675 | **no — by one** |
| delete every 3rd key | 1 | **1** | 0 | 1515 / 5139 | no |
| free-skip q=0.12 | 4 | **4** | 0 | 533 / 1863 | no |
| two-layer, summed key | 0 | **0** | 0 | 0 | yes |
| two-layer, layer-1 only | 0 | 0 | 0 | 0 | geometry fine — *the key is wrong* |
| V-BACK ct | 2 | **0** | 0 | 0 | **yes** |
| V-BACK pt | 21–24 | **21–24** | 0 | 30 / 316 | no |
| V-DELETE δ=0.187 | 5–7 | **5–7** | **5** | 704 / 2282 | no |

Two things fall out. **Periodic key deletion needs `max_free = 1` — exactly one.** The instrument is
one unit of permissiveness short of the simplest non-trivial construction there is. And **V-DELETE
needs `SMAX = 5`** while the project's own V-DELETE GPU kernel (`lane_gpu_twooffset.py`) is compiled
with `SMAX = 4`.

---

## 4. Why the failures are failures (not just numbers)

* **B1/B2/C1** are the same axis: `max_free = 0` rejects the transition outright at the first
  unexplained key (`need − expl = 1 > 0`). The true path is not "unlikely" — it is **inadmissible**;
  the beam then reports the best *repaired* path, which is `null`. Raising the refusal cap does not
  help: the cap is not the binding constraint (B1 needs `RMAX = 1`).
* **A1** needs `RMAX = 4–6` *and* `max_free = 2–3`: a 2-draw burn skips two key positions, only the
  first of which `v(acc)` fixes. The 0.195–0.265 power is chance coincidence at 1/29 per burn, which
  is why it is a *low* number rather than zero. This reproduces the repo's own independent prior
  (`round18/L7-redteam`, `round24/C2`: 25.8 % rune recovery for `skip_by_two` on the beam, 100 % on
  the `pair` decoder) on a different plant, key family and length.
* **E1 is keyskip1.** A rejection loop whose trigger is the ciphertext doublet and which burns one
  draw per attempt *is* the `v(acc)` relation — the rejected draw is forced to `c_{i−1} − p_i` by
  construction. So our instrument is **exact** for it, at 1.000 power and 200/200 trials. The
  "rejection loop" class is therefore *not* a blind spot; §5 draws the consequence.
* **E2** fails for a different and diagnostic reason: because its acceptance test does not depend on
  the drawn key, nothing it draws can "succeed", so the loop burns a geometric number of draws (mean
  5.9) and needs an advance of 21–24. No alignment search with a sane cap can represent it. It is
  listed to mark the boundary, not as a plausible cipher.
* **D2** is not a decoder defect at all: `C = P + K1 + K2` is *one* additive layer under the summed
  key, so the class is covered exactly (D1) — but a sweep enumerates one factor at a time, and a
  2^32 × 2^32 product is not enumerable. Reopening the two-layer hypothesis needs a structural
  argument that fixes the sum, not a wider beam.
* **F1** is geometrically outside: the kernel's plaintext index always advances by 1, so a dropped
  rune shifts everything after it. `ideal − score = 2.09` = complete loss.

---

## 5. What this means for the negatives we already have

The four named negatives are all of the form **"generator × keyskip1"**. The class axis and the
generator axis are independent, and the class power measured here is **0.000 for three of the five
requested classes and 0.195–0.265 for a fourth**. So:

* **`php_php` / P-4** (`lane 186`: 6 lanes × 63 150 208 = **378 901 248** seeds, 1.4 h at 79.7–84.1 k/s,
  best −4.7842, **0 flags at z > 5**, 6–12 survivors per lane far below the bar).
  *Holds:* "PHP `MT_RAND_PHP` streams do not carry the keystream **under a 1-draw doublet-rejection
  key skip**." *Does not hold:* the same statement under `skip_by_two` (power 0.195), periodic key
  deletion (0.000), free-skip (0.005) or V-DELETE (0.000). The negative is **scoped, not wrong** — and
  the scope is *one class out of five*.
* **`tex`** (coverage ledger, lane 145, compiled from the checkpoints: pdfTeX keyskip covers
  **100.0 %** of raw seeds 0..268 435 456, best **−4.7568**, **0 flags**; glibc keyskip likewise 100 %,
  −4.7585, 0 flags). Same scope as above. **However** pdfTeX V-DELETE was *not* left to this kernel:
  `lane 149` swept 2^24 seeds (**36.4 %** of 2^28) with the dedicated two-offset DP, best **−3.4769**
  against the lane-144 absolute bar **−3.4400**, with 28 flags by the marginal z>5 count that the
  absolute bar then rejects. So for pdfTeX the V-DELETE class is *covered but power-limited by scale*
  (36.4 %) and by a null-tail inconsistency (`lane 149`: 87 exceedances above 5σ where the calibration
  predicted ~840). That is a different, better-documented limit than "the class is invisible".
* **`gen0`** (`lane 198`: glibc `random()%29` at gen=0, full 32 bits, ~1.4 M seeds/s pooled,
  "NULL, complete coverage"). Complete **for keyskip1**. The same 2^32 says nothing about gen=0 under
  any other class.
* **`P-4`** is the same family as `php_php` (PHP `mt_rand(0,28)`, both eras, `MT_RAND_PHP` scaling);
  same scope, and it was closed "by exhaustion, not by argument" — exhaustion of the *key space*, not
  of the *class space*.
* **The upstream `V-BACK` 0/40.** Given E1 = 1.000 (200/200, both lengths) and A1 = 0.195, a correct
  key under a 1-draw ciphertext-doublet rejection loop cannot score as noise on this kernel. A 0/40 on
  that class therefore points at the *lane's* setup — a 2-draw burn, a plaintext-side trigger, a
  mismatched `supp`, or a decoder different from `score_kernel` — and must be re-run against G1–G4
  before it is used as evidence. This is the single most actionable line in the report.

---

## 6. Named limits

| # | limit | evidence |
|---|---|---|
| **L1** | `max_free = 0`: any key advance not fixed by `v(acc)` is inadmissible. Periodic and silent key-drop classes are invisible (power 0.000) and need `max_free` = 1 (deletion) to 4 (q=0.12). | §3, §3b |
| **L2** | `RMAX = 3` caps the advance per printed rune; `skip_by_two` needs 4–6, free-skip 4, V-DELETE 5–7, pt-triggered roll 21–24. | §3b |
| **L3** | No plaintext-drift axis: the plaintext index always advances by 1. V-DELETE/V-SILENT-class constructions are outside the relation; V-DELETE needs `SMAX = 5` (the project's own GPU DP uses 4). | F1, §3b |
| **L4** | One key stream only: a two-layer construction is exact on the **sum** (1.000) and hopeless on a factor (0.000). A product keyspace is not searchable at 2^32 × 2^32. | D1, D2 |
| **L5** | Permissiveness without a class-matched prior is worse than useless: at `lam = 12` (the CPU round19/I1 optimum, tuned for the 1/29 doublet trigger) a periodic class returns **0.000**, while `lam` = its own rate (0.693) returns 0.150–0.450. `lam` is not a knob; it is a claim about the class. | §7 |
| **L6** | Beam 8 is enough only while the relation is tight. Admitting `max_free ≥ 1` needs 16 slots (del2 L=120: 0.150 → 0.450) and still decays with `n` (del2 L=400: 0.025/0.000) because a per-position choice over 400 positions is 2^400 paths. | §7 |
| **L7** | `score_kernel(..., W=4)` is a **dead argument**: `W=1` and `W=64` return identical scores (G5). The beam width is the compiled `WMAX = 8`. Anyone tuning W by editing that call changes nothing. | G5 |
| **L8** | The per-skip prior is `log(0.812884)` while the census deletion rate is 0.187 — the kernel is calibrated for the *doublet* trigger and carries no prior for a periodic one. | code |
| **L9** | `glibc srandom(0) == srandom(1)`: `glibc_keys_device` seeds 0 and 1 produce **one** stream (verified). Any "seeds 0..N" claim double-counts the origin; this lane starts at 1000. | measured |
| **L10** | Two score scales are in circulation: this kernel's mean bigram log-prob (English −2.69, null −4.88 on this text) and the ledger's `score_norm` quadgram (−4.24 readable / −7.25 noise). A kernel score compared against −4.24 is a scale error. | §3 |
| **L11** | A rejection loop whose acceptance does not depend on the draw burns a geometric number of draws; it is not representable by any capped alignment. Listed so that "unbounded rollback" is not mistaken for "one more skip". | E2 |

---

## 7. Minimal decoder edits, what they buy, what they cost

Two edits, both measured in this lane (`beamext`, gate G4 = 0.00e+00 against production), plus a third
option that is strictly better than either and that **lane 202 has since implemented** — see §7c.

**Edit 1 — `max_free` + `lam` (free/unexplained key advance).** Replace the hard `v(acc)` test with a
count and admit up to `max_free` inconsistent advances, charging `lam` each. Two kernel parameters,
~4 lines of CUDA; `max_free = 0` reproduces production exactly.

| class | baseline | + edit 1 (λ = class rate) | + edit 1 at W=16 |
|---|---|---|---|
| A0 keyskip1 (control) | 1.000 / 1.000 | **1.000 / 1.000** | 1.000 / 1.000 |
| C1 free-skip q=0.12 | 0.005 / 0.000 | **0.950 / 0.700** (λ=2.12, W=8) | 1.000 / 0.750 |
| B1 delete every 2nd key | 0.000 / 0.000 | 0.150 / 0.025 (λ=0.693) | 0.450 / 0.000 |
| A1 `skip_by_two` | 0.265 / 0.195 | — | 0.675 / 0.050 |
| (control, over-charged λ=12) | 1.000 / 1.000 | 0.000 / 0.000 on del2 | — |

**Edit 2 — plaintext-drift axis (`SMAX`, `T^(s+1)` tables).** Already written and GPU-validated in the
project as `lane_gpu_twooffset.py`; the minimal change is to let the driver dispatch V-DELETE lanes
there, with `SMAX = 5` (not 4) and `RMAX = 6`.

| class | baseline | + edit 2 (SMAX=5, RMAX=6, W=16) |
|---|---|---|
| F1 V-DELETE δ=0.187 | 0.000 / 0.000 | **0.875 / 0.875** (λ=12) — 0.625 / 0.550 (λ=1.90) |
| A0 keyskip1 (control) | 1.000 / 1.000 | 0.983 / 1.000 |

**Cost, measured at the real manifest length** (`n = 12 956`, `m = 14 356`, B = 1024, same kernel,
same card; production reference: **79.7–84.1 k seeds/s** with prefix screening, lane 186):

| configuration | seeds/s (B=1024) | vs baseline | GPU time for the 378.9 M-seed PHP sweep |
|---|---|---|---|
| production `score_kernel` | 1 802 | 1.00× | **1.3 h** (measured 1.4 h) |
| edit 1, `max_free=1`, λ=0.69, W=8 | 1 142 | 0.63× | **2.1 h** |
| edit 1, `max_free=2`, λ=2.12, W=8 | 808 | 0.45× | **2.9 h** |
| edit 1, `max_free=2`, W=16 | 251–287 | 0.16× | **8.2 h** |
| edit 1 + 2 as a *beam* (drift, SMAX=5, W=16) | 27.4 | 0.015× | 86 h — **the wrong vehicle** |
| **edit 2 as the DP** — `lane_gpu_twooffset.py`, n=1200, measured in this session | **2 072 candidates/s** | — | 2^24 in **2.3 h** · 2^28 in **36 h** |

The last row is why edit 2 is a *dispatch* change, not a kernel change: the project's own two-offset DP
runs the drift relation at 2 072 candidates/s — **76× faster** than the same relation expressed as a
16-wide beam with 672 candidates per position — and its null in this session reproduced `lane 149`'s
exactly (−3.5824 ± 0.0167 against −3.5826 ± 0.0169). The beam is the wrong vehicle for plaintext
drift; the DP already exists.

**The headline cost:** re-running *every* named generator lane under the widened relation costs
**2–3 GPU-hours** at beam 8 — i.e. the class-blindness of the entire PHP/pdfTeX/glibc negative base can
be repaired for less than a working day, and less than the 1.4 h already spent on one family.

**Minimal list (in order of value per hour):**

**7c. Edit 3 — generate the right keystream (better than both, and already done).** For a *periodic*
deletion the deletion pattern is fixed, so the consumed sequence is a fixed **gather** out of the
generated one: no decoder change at all, and no throughput cost. `lane 202` did exactly this
(`lane_driver.keys_with_gap`, spec field `gap: k`) off this lane's numbers and measured, on 8 192 seeds
containing the truth, `gap = 1/2/3` all **recovered at rank 1 of 8 192**, score −2.72 against null
median −4.92, z ≈ +65: the rows that were **0.000 are 1.000**. That is the correct answer for B1/B2 and
it supersedes edit 1 for them. Edit 1 remains the only option for the *stochastic* classes
(free-skip at unknown positions, `skip_by_two`), where no fixed gather exists — and L5/L6 are exactly
why the gather is preferred where it is available: permissiveness needs `lam` = the class rate and
still decays with `n`, while a gather costs nothing.

1. `max_free` + `lam` as kernel parameters (**~4 lines**) **for the stochastic classes only**.
   Re-validate G1 at the new settings — an over-charged `lam` silently returns 0.000 and *looks* like
   a clean null (L5).
2. Dispatch by class in the driver (`lane_gpu_twooffset` for V-DELETE, `SMAX = 5`) — **no new kernel**.
3. Periodic deletion: a **generator** change (`gap: k`), not a decoder change — done in lane 202.
4. Raise the beam to 16 **only** for `max_free ≥ 1` runs (4× cost), never as a substitute for a relation.
5. Record, in every ledger row, the **(class, RMAX, max_free, SMAX, beam, gap)** tuple it was produced
   under.

---

## 8. Reopen triggers

* **R1a** Periodic key deletion (B1/B2) — **already discharged by lane 202**: the keystream is now
  generated with the gap, `gap = 1/2/3` recover at rank 1/8 192, so those families are at power 1.000.
  What remains is the *sweep* (2^32 per family), not the instrument.
* **R1b** Any claim that the sampler burns **≥ 2 draws** per rejection, or drops key symbols at
  *unknown/random* positions → re-run `php_php`, `php`, `glibc gen=0`, pdfTeX under edit 1
  (`max_free = 1..2`, λ = class rate, W = 8, short windows). **2–3 GPU-h**, and A1 moves from 0.195
  to ~0.5–0.7 at L=120 (0.675 measured) but not at L=400 (0.050): a permissive decoder buys a short
  window, not a book.
* **R2** Any V-DELETE / V-SILENT hypothesis with δ ≥ 0.19 → `lane_gpu_twooffset` at `SMAX = 5`
  (not 4), and the lane-152 null tail re-derived at matched N first (lane 149's 87-vs-840
  discrepancy). Measured cost at 2 072 candidates/s: **2.3 h per 2^24**, **36 h per 2^28**.
* **R3** A two-layer hypothesis → not testable by enumeration. Reopen only with a structural
  constraint on `K1 + K2`.
* **R4** If beam width is ever cited as the reason a negative stands → run G1 at that width. This lane
  shows the control is 1.000 at W=8/16/32 and that width alone buys 0.150 → 0.450 at L=120 and
  nothing at L=400.
* **R5** Any upstream "correct key scores as noise" claim → check E1 first. If the construct is a
  1-draw ciphertext-doublet rejection loop, the instrument is exact and the lane is buggy.

---

## 9. Reproduce

```
python3 analysis/lane_196_power_audit.py baseline 200 1024   # gates + §3 table   (~110 s)
python3 analysis/lane_196_power_audit.py reach    40        # §3b geometry      (~6 s)
python3 analysis/lane_196_power_audit.py fix      40 1024   # §7 edits + §7 bench (~490 s)
```

Each stage merges into `analysis/lane_196_power_audit.json`; `all` runs them in order. Nothing outside
`analysis/lane_196_*` was modified, and no git write was performed.

## 10. What this audit does not say

* It does not say the ciphertext is any class. Every number here is about the **instrument**, on
  synthetic plants, at L = 120/400 — not at 12 956 runes. Power at full length is a different
  measurement (the `ideal`/null gap shrinks with `n`, and screening at 1 500 runes adds its own).
* It does not re-open `php_php`, `tex`, `gen0` or `P-4`. It **bounds** them: valid over the keyskip1
  class and over nothing else.
* The LM (`KB.model()`) is trained on KJV English and the plants are `self_reliance`, so the plants are
  out-of-sample and the control's 1.000 is not an in-sample artefact — but a bigram model with a beam
  of 8 is a *weak* decoder by project standards (`score_norm` quadgram), so absolute power on real
  data will be lower than here for every class, including the covered ones.
* No git write, no commit, no push; nothing outside `analysis/lane_196_*` was modified.
