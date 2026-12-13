<!-- Draft for CHALLENGES.md. Not yet merged: paste the table row into "At a glance" after C18, the section after C18's,
     add C19 to the "Rules" list of re-run-at-a-sealed-seed challenges, and bump the "sixteen problems" count. -->

## Table row (after C18)

| **C19** | **Write a second implementation of a ledger negative** *([#NN](https://github.com/Dukotah/cicada3301/issues/NN))* | anyone who can read a spec and write 100 lines of Python | hours to days | `challenges/c19_second_impl.py` | >= 99.5 % agreement with our code on >= 2 targets at a sealed seed, **or** a disagreement that is our bug | none yet; our own reference reimplementation agrees on 6/6 targets |

## Section (after C18)

### C19 — Second implementation

A ledger negative is only as good as the code that produced it, and a lot of that code is shared. In
December an outside audit (PR [#39](https://github.com/Dukotah/cicada3301/pull/39), mak777uh) found three
real defects in our instrument: an escalation gate nothing could reach (`score >= 5.0` on a score that is
always negative), the King James Bible used as the key where the solved pages were meant, and trial-division
primes under a sweep. RETSAM3301 ([#20](https://github.com/Dukotah/cicada3301/issues/20)) found a cleaner that
silently dropped the first 5% of markerless sources. Each of those sat under negatives we had written down as
closed. We fixed them in c1be92b. The way to find the next one is not to read our code harder; it is to write the
same computation again, from the description, and see whether the two agree.

**Task:** pick a target row, read its spec in `challenges/c19/specs/<row_id>.md` (and `_COMMON.md`, which
defines the alphabet, the ciphertext and the score), and write `run(row_id, keys, ciphertext)`. It returns, for
each key, the decrypt the spec describes and its score. Do **not** read our code for that row; the point is that
you did not. Raise `NotImplementedError` for rows you skip.

Six targets, chosen because each has committed code, a cheap per-key computation and a key space big enough that a
fresh random draw means something:

| row | what it computes | key space |
|---|---|---|
| `R11-N1-NUMBER-CHANNEL` | cumulative-gematria feedback autokey over the 12,956-rune stream | 48 configs |
| `R11-N5-NUMBER-CHANNEL` | totient-ladder keystreams (phi, phi-phi, Carmichael, running sums), additive offset | 8 gens x 2 x 29 |
| `R26-C-SEMANTIC-SEED-ZOO` | the prime / totient / prime-totient generators, start up to 19,999 | 3 x 20,000 x 2 |
| `R44-W2C6-P49-CLASSICAL` | reverse, negate and periodic additive key (k = 1..3) on page 49 | 4 x 29^k |
| `R44-W2C2-PAGE-PAIRS` | one unsolved page as a running key over another | 55 x 54 pairs x 2 x 3 x 3 x offset |
| `R44-W2C2-CANON-AS-KEY` | the whole canon as a running key over one page | 55 x 3 x 3 x ~13,000 offsets |

```bash
python challenges/c19_second_impl.py --self-test                      # our reference, and what it must catch
python challenges/c19_second_impl.py --list                          # targets and their specs
python challenges/c19_second_impl.py my_impl.py                      # all six, 64 random keys each
python challenges/c19_second_impl.py my_impl.py --targets R11-N5-NUMBER-CHANNEL --keys 64 --seed <maintainer seed>
```

**Check:** each run draws a fresh random subset of each target's key space from `--seed` (64 random bits if you
give none; it is printed). The checker runs **our** committed code for those keys, runs your file in the
`python -I` sandbox, and compares: decrypts must match **exactly**, scores to **1e-6**. It prints the agreement
rate per target and lists every disagreement with the key and both outputs. Your source is refused if it
imports anything but the standard library, numpy, scipy, sympy, numba or gmpy2 (so no repo modules), uses
`importlib`, `exec`, `eval`, `compile` or `subprocess`, touches `sys.path`, or names a path into
`liber-primus/analysis`, the ledger or `challenges/`. It may read the public data files the specs name.

**Finish line:** either of

- **(a)** at least **99.5 %** agreement on **at least two** targets, with no disagreement on any target you
  attempted, at a seed we choose (we post `sha256(seed)` first). At the default 64 keys this means zero
  disagreements; one miss is 98.4 %. Result: the rows are marked *independently reproduced* in the ledger, with
  your name and the commit of your implementation.
- **(b)** any disagreement that, on our adjudication, is a bug in **our** code (or in the row's description). That
  is a crossing with credit, as for #39, whether or not you reach (a).

Exit codes: `0` for (a), `2` with "DISAGREEMENT - submit for adjudication" when any key disagrees, `1` for
everything else. Disagreeing is not a failure: it is the thing we are asking for. But check the spec first, and
say in your submission which of three it is: you misread the spec (not a finding), the spec is ambiguous or wrong
(a spec fix and a ledger note), or our code does something the spec does not say (a finding).

**Calibration (`--self-test`).** A reference implementation written from the specs alone,
`challenges/examples/c19_reference_all.py` (standard library only, no repo imports), must agree with our code on
all six targets. A copy of it with one deliberate off-by-one per target (the autokey's running sum fed from the
wrong rune, the prime index shifted by one, the totient start moved by one, the key column phase, the key offset,
the shift) must be caught on its own target. At the time of writing the reference agrees on 6 of 6 targets and
6 of 6 mutations are caught, so a bug of that size cannot hide in a 64-key draw. What the check does **not**
show: that our code is right where the spec and our code both inherit the same misreading of the ledger row. A
second implementation shares your assumptions with its author. That is why the specs are short and public:
disputing one is also a contribution.

**What it does not cover.** Each target compares the *decrypt and the score* for a key, not the adjudicator, the
null or the beam search that ran above them. The scorer is the plain quadgram mean, because that is specifiable;
the panel-R36 adjudicator used by the Round 44 lanes is not part of this target and is a candidate for a later
one. R26-C is the generator layer only (not the skip-aware decode, which the lane used).

**Before you start:** read `challenges/c19/specs/_COMMON.md` (ten minutes), then one row's spec. `--keys 8` is
enough to find most spec misreadings. Rough cost: 0.2-1 M agent tokens for a first target, a few seconds of CPU per
checker run, under 1 GB of memory.

**What a crossing changes:** the ledger rows it covers gain an `independent_reproduction` note naming the
implementer and seed. A disagreement that is our bug reopens every row that shares the code, and goes to C15.
