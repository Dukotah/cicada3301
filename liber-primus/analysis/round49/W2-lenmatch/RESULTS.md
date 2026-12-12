# R49-W2 RESULTS — LP2's printed word lengths are not copied in order from any library text

_2026-12-11. **Not pre-registered**; the statistic is exact and the bar is the chance expectation, stated below.
`results.json`, `control.json`; reproduce with `python control.py && python run.py` (~10 min, numpy)._

## Question

If Cicada took LP2's word lengths from an existing text (the real plaintext in order, or the key book), a run of
matching lengths identifies it. Round 8 SKELETON searched only *Pride and Prejudice* and *Moby-Dick* (R45-I1
not_covered).

## Method and control

Every 14-word window of LP2's 2,896 printed lengths (GP rule R-A, the rule that matches 739/739 solved printed
lengths) against every 14-word window of every library text, matches extended both ways. Chance: per-word match
probability q = Σ p_l² = 0.147, so a 14-run has probability 2.2e-12 per comparison.

**Positive control (`control.json`):** LP1's printed lengths searched against the known English of the solved page
*A WARNING* buried in unrelated filler: the whole 45-word page is found as one exact run. **Passed.**

## Result

106 texts (data/keys incl. armada18/19, data/*.txt, the book-cipher books, the Latin corpora), ~17.5 M words:
**0 runs of ≥ 14 matching lengths** (chance expectation 0.072). **Negative:** LP2's printed length sequence is not
the in-order word-length sequence of any text in the library, as plaintext or as borrowed key-text spacing.

## Not covered

Texts outside the library; non-English tokenisations (only GP rule R-A on Latin-script text); runs shorter than 14
words (permuted or decoy spacing would not show here at all, see W1).
