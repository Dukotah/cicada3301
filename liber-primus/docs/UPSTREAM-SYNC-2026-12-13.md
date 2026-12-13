# Upstream sync, 2026-12-13: three crossed challenges, and what they change here

Our fork's history has no common ancestor with `Dukotah/cicada3301` (`git merge-base` returns nothing), so this is not a
merge: the three artifacts that matter are vendored into this tree at upstream `d2d930e`, with the public head recorded
here, and their claims are re-measured against our own instruments rather than taken on trust.

## What upstream added since our last look (`f745f76..d2d930e`, 13 commits)

| commit | what |
|---|---|
| `d2d930e` | #40: rune 9877 D/M ambiguity resolved — **retain ᛞ D**. No change to our transcription. |
| `1247bac` | C2, C9, C13 **crossed** by Luxia (PRs #34/#37/#35), adjudicated on two fresh maintainer seeds (1337042, 88150231); LEDGER 436 → 439 entries |
| `0ee24e0` | C9: exact algebraic V-NULL filter + joint GP-rune word Viterbi decoder |
| `68997f0` | C13: jump-stratified Rate-Distortion collision bound for V-TWOLAYER |
| `06fdcc9` | C2: short-window plaintext recognizer via Neyman-Pearson LLR |
| `c1be92b` | the instrument fixes from our own PR #39 (dead escalation, KJV key, trial-division primes), merged upstream |
| `5dbdcbb`, `2e0e465`, `343c853` | Round 49 T1/T1c: library running keys at every offset (84 of 99 texts, 0 flags), PHP mt_rand full 2^32, bash orbit, keyskip2 variants — all 0 flags |

## Vendored here

    challenges/examples/c2_llr_luxia.py      320 lines   (upstream d2d930e)
    challenges/examples/c9_vnull_luxia.py    506 lines
    challenges/examples/c13_collide_luxia.py 175 lines
    liber-primus/data/panels/panel-r36.npz   643 204 B   (the panel the C2 submission loads)

Reproduce, from the repository root:

    python3 challenges/c2_short_recognizer.py challenges/examples/c2_llr_luxia.py --seed 1337042

## Re-measured here, not assumed

**C2 (short-window recognizer).** Our own run on seed 1337042 returns exactly the adjudicated number:

    L   vs uniform   vs shuffled   vs both
    6      0.637        0.354        0.439
    8      0.754        0.603        0.644
    10     0.768        0.653        0.693
    12     0.758        0.685        0.708
    headline (mean TPR vs both, L=6/8/10/12): 0.621

The comparator is the quadgram baseline at 0.408. This matters to us because **our own screens are the weaker
instrument**: the twelve-rune reads (K-INST-128's corpus row), the near-miss screen (K-INST-127) and the candidate
re-reads all ran on a quadgram score of that class. Those negatives are therefore *bounded* by the screen's power, not
void - the honest reading is "nothing in that space looks like plaintext to a 0.41-power screen", and the space is worth
re-screening at 0.62 before it is called empty.

**C13 (V-TWOLAYER non-identifiable at L=240, COLLIDE direction).** Upstream's adjudication: given (C, K) at 240 runes
under V-TWOLAYER (strict filter plus a second shift layer changing with probability ~0.186), a rival independent English
plaintext and a legal shift trajectory can be constructed that reproduce C rune for rune and score as English, at 0.88 and
0.95 of plants on fresh seeds, with the gate's own controls rejecting an echo of the true reading and an over-budget free
shift. The consequence for this map is a **limit on K-OPEN-08**: a two-layer read of a single page is not by itself
evidence of the two-layer construction, however well it scores. What would settle it is independent support - the same
shift trajectory reading a second page, or a jump-count distribution that matches the published rate. The RECOVER
direction stays open; the COLLIDE direction is closed at L=240 and only there.

**C9 (V-NULL rejection loop reader).** 0.88 and 0.95 of plants recovered on the two fresh seeds, wrong-key false-positive
0.00, C3 gates 7/7, with KEYSKIP as a 1.000 control and the C3 reference beam reading V-NULL 0/40. This is the first
reader of that construction, and it is the complementary case to ours: we have an exact decoder for the *repair* (the
encoder advancing on a would-be repeat, K-INST-147), theirs handles *null insertion* - the skip family our own
deterministic gates failed on (K-INST-131, K-INST-133, K-INST-136). Their V-NULL/V-BACK variants are the constructions
the stopped V-DELETE GPU sweep (K-INST-134) was circling, and they come with a wrong-key false-positive rate, which the
sweep did not have.

Nothing in the three results contradicts a claim of ours. One of them (C2) sets a floor under several of our negatives,
and one (C13) forbids a single-page reading from carrying a two-layer claim.
