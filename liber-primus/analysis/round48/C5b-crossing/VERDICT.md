# C5b sealed adjudication — Jben34 (issue #30), 2026-12-07

Submission: `c5b_normalized.py` — "Normalized alternating-session marginal likelihood"
Claim: power 0.855 avg / false-win 0.045 over 3 seed-matched replications.

## Sealed runs (maintainer seeds, revealed with the verdict)

| seed | sha256(seed) | size | power | Wilson 95% | sep sd | verdict |
|---|---|---|---|---|---|---|
| 17559429790464058818 | 5d30b4601289ae99bcf053ccdf094559d0da64b4179571a910c5890055f6e7ce | 0.045 | **0.840** | 0.783–0.884 | 2.98 | PASS |
| 1945530633613479919 | 7f5fe5c0708d1b6227bf1575f10f6ffe87103a87d6837d29fceb41098f9d238c | 0.045 | **0.870** | 0.816–0.910 | 3.26 | PASS |
| pooled (400/class) | — | 0.045 | **0.855** | 0.817–0.886 | — | PASS |

Pooled power equals their claimed 85.5% to three digits.

## Same streams, full calibration (seed 1945530633613479919, 200/class)

| statistic | size | power |
|---|---|---|
| T7 itself (the struck C5 gate's quantity) | 0.045 | 0.070 fail |
| a random statistic | 0.045 | 0.025 fail |
| free change-point scan (3 cuts, 24-pt grid) — state of the art | 0.045 | 0.595 fail |
| **the submission** | 0.045 | **0.870 PASS** |
| plant control: plug-in LR GIVEN the true boundaries | 0.045 | 0.920 PASS |
| ceiling: Neyman-Pearson GIVEN boundaries AND rates | 0.045 | 1.000 |

It beats the state of the art by 27.5 points and lands 5 points under the oracle that is
handed the true change points, without seeing them.

## Code review

- Imports: numpy, scipy.special, numba, functools only. No file, network, process or stack access.
- `statistic(x, page)` is a pure function of `x`; it never touches `page`, LP2, the seed or checker state.
- Reproducible: identical score (-2.908287994499971) under numpy 1.26.4 and 2.4.6, isolated and not.
- Uses the gate's PUBLISHED alternative (15 cuts, contrast 1.8, cut range n/10..9n/10). Legitimate:
  the gate's own docstring publishes N_BLOCKS/CONTRAST and defines its ceiling as the NP detector
  given boundaries and rates. Not seed tuning.
- Open caveat (not a disqualifier): the prior is hardcoded to the benchmark's. Robustness to
  misspecified session count / contrast is unmeasured, and that is what decides whether this is an
  instrument for session structure or a detector for this benchmark.

## Environment note for the repo

`challenges/_sandbox.py` runs `python -I`, which skips user site-packages. scipy/numba had to be
installed into the system site-packages for the submission to load. Worth a line in CHALLENGES.md:
submissions may import scipy/numba, and the sandbox only sees system site-packages.
