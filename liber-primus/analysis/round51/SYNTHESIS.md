# Round 51 synthesis

The full write-up is in [PAPER.md](PAPER.md).

**LP2 is not solved.**

**Instruments.** The standing instruments still read letter-wise English. Two letter-wise registers were added,
giving panel-R51-14.

**Decoding.** The M3L-aware decoder adds almost no power, and its 14.67 M-trial re-adjudication was negative.

**Corrections to Round 50.**
- M3L is the leading model, not an identified one: rivals fit too once they use letter-wise spacing.
- The unshuffle side-channel is near-blind on LP1-style plaintext.
- The OEIS power is 0.69, not 0.75.

**Side-channel.** The exact PRNG test was extended to 1.32×10⁹ seeds across 9 generators, with 0 passes.

**T7.** Still unexplained. One weak, post-hoc lead is recorded as a prediction to check against any future
candidate key.

Ledger: 452 → 461.
