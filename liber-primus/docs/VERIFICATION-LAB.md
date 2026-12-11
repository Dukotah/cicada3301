# Verification lab: what of the agent + tests + Lean proposal I would actually adopt, and in what order

_2026-12-11. Written after lanes 196, 201, 202 and 203, i.e. after measuring our own instruments. The
proposal it reacts to is "AI agents write the code, tests check it, Lean 4 + Mathlib formalise the
models, cryptanalysis runs on top"._

## The one-line position

The layered picture is right, but its leverage is inverted for *this* problem. The binding constraint on
LP2 has never been a missing proof: it has been **instrument validity** and **reproducible pins**. Both
are engineering, and Lean would not have caught either of the two most expensive failures in this repo.

Two concrete counter-examples from the last two days:

* **The panel gate.** V1 failed 8/64 not because a theorem was missing but because two gitignored
  corpora had silently drifted to substitutes, and because the Round 19 Welsh input no longer exists
  anywhere (`analysis/round27/P1-engine/PANEL-RECOVERY-2026-12-11.md`). No formalisation prevents a
  missing file; a hash-pinned input manifest does.
* **Five classes at power 0.000.** del2, del3, layer_k1, vdelete and free012 were invisible to a decoder
  that was being used to declare negatives. Nothing was proved wrong; nothing was even *asked*
  (`analysis/lane_196_power_audit.py`). The fix was a measurement, then a four-line change.

So the ordering that follows from evidence is: **power accounting → input pinning → executable
invariants → formal proofs**. The last one is real but it is the fourth, not the first.

## What I would adopt from the proposal, unchanged

1. **A fail-closed gate that refuses a negative without a power number.** This is the single highest-value
   item in the whole proposal and it needs no Lean. A lane may write "0 flags" only if its ledger entry
   also states the measured power of the instrument on that construction class, at that length, with that
   bar. Lane 196 is the first entry that satisfies it; lanes 186/188/190/198 now reference it.
2. **Plant + null + corrupted-plant triple per hypothesis.** Already the house style; keep it and make it
   mandatory. The corrupted-plant half is the one most often skipped and it is what catches a decoder that
   "works" for the wrong reason.
3. **A claims register with an explicit NOT-CLAIMED list.** `docs/LP2-KNOWN-MAP.md` is that register with
   stable ids; the status vocabulary (`settled` / `bounded` / `open` / `superseded` / `unverified`) is the
   part that stops a bounded result from being quoted as a settled one.
4. **Pre-registration of the statistic, the bar and the null before running.** We already pre-register
   bars; the audit found that post-hoc statistics (the 1-in-352 prime arithmetic, the T7 correlation) are
   exactly where the multiplicity problem bites.

## What I would adopt only in a narrow form

5. **Executable invariants of our own tools, before Lean.** The classes a decoder can express are a
   property of a finite transition relation, so they are enumerable *in Python* and checkable in seconds:
   generate one plant per class, run the production path, assert the plant is recovered. That is lane 202
   and it delivers the same safety Lean would, today, without a proof assistant. Lean should formalise
   the ones that keep mattering, not start from a blank page.
6. **Two Lean theorems, not a library.** Both are small, both are about *our* instruments rather than
   about an unknown cipher:
   * the drift decoder's transition relation is closed under the anti-repeat filter, i.e. a decoder that
     admits `d` extra key advances covers exactly the constructions in which a key symbol was consumed
     without printing a rune — the reason `keyskip1` measures at power 1.000 and `vdelete` at 0.000;
   * the two-layer construction multiplies the key space (2³² × 2³²), which is a theorem about
     non-enumerability, and therefore the correct statement of why `layer_k1` is out of reach for a sweep
     whereas `layer_sum` is not.
7. **A reachability table as the formal counterpart of the power table.** Power is empirical; reachability
   is exact. When the two disagree (`keyskip2` reachable but power 0.265) that disagreement is the
   interesting object, and it is worth stating in both registers.

## What I would not do

* **Do not formalise the cipher hypotheses.** We do not know the model of LP2; a Lean file that assumes
  one is a proof about nothing. The OTP bijection is worth having as a one-page statement of the no-go, but
  it is a five-line argument in prose and proving it changes no decision.
* **Do not formalise the statistics.** Every bar in this repo is empirical, sample-derived, and moves when
  the null moves (upstream's own bars went 7.63 → 9.34 → 17.4 as the corpus family changed). A proof about
  a number that will be re-derived next week is decoration.
* **Do not let machine learning near the key search.** The monogram is flat and the ciphertext is
  IoC-uniform (`K-STAT-01`), which is exactly the regime where a learned detector has nothing to fit; the
  ML proposals in circulation need a known cipher family or a known language pair. What ML *is* good for
  here is transcription from the page images, which is a real, bounded, verifiable task.

## Resource reality on this host

Lean 4 + Mathlib with 7 GB of RAM is tight: Mathlib needs the prebuilt cache (`lake exe cache get`) or the
build will thrash. A single-file development against a cached Mathlib is fine; a from-source build is not.
That is another reason to keep the formal layer to two theorems rather than a library.

## First three actions, in order

1. Make the power gate a rule in the results ledger and refuse entries without it. (Hours, zero
   dependencies, protects every future negative.)
2. Finish the reachability/power table over the construction classes we care about — one plant per class,
   executable, in CI-style form. (`lane_196` + `lane_202` are the template.)
3. Then, and only then, pick the two theorems above and write them in Lean against cached Mathlib, with the
   Python executor as the oracle so the formal and empirical statements cannot drift apart.
