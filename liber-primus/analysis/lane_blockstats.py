#!/usr/bin/env python3
"""Lane 80 (q6a) -- is the segment-10-18 deficit a change of filter strength, or just a dry patch?

Lane 79 located T7's carrier: segments ~10-18 hold 3 doublets where 10.8 are
expected, and their crossing gaps supply 85 % of the autocorrelation.  Two
readings survive that: either the *suppression mechanism* is different there
(the filter is stronger, or runes were deleted), or the stretch is an ordinary
Poisson fluctuation of the same mechanism that T7's composite statistic happened
to amplify.

They are separable, because the filter acts on lag 1 specifically.  A change of
filter strength moves the lag-1 repeat rate and leaves lags 2..6 alone; a general
"this stretch is different" would move several lags, and a change of symbol
distribution would move 29*IoC as well.  So:

  * lag-1 repeat rate in block A (segments 10-18) against the rest, by a direct
    two-block Poisson ratio test -- no permutation needed, the counts are exact;
  * lags 2..6 in the same two blocks against within-segment permutation nulls
    (exact for "no positional structure beyond the marginals");
  * 29*IoC per block against the same nulls, which is the construction-free
    uniformity check the whole project leans on.

Reading rule, fixed before the run: the "filter strength" reading survives only
if lag 1 is depressed in A while lags 2..6 and IoC are indistinguishable.  If
several lags move together, the stretch differs for another reason; if nothing
but lag 1 moves and the ratio test is weak, it is a dry patch and q6a closes.

Usage: py -3 lane_blockstats.py [--nperm 4000]
"""
from __future__ import annotations

import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lane_continuous2 as lc  # noqa: E402

BLOCK = (10, 18)
LAGS = (1, 2, 3, 4, 5, 6)


def pair_counts(seq, lag):
    """Equal-symbol pairs at distance `lag`, counted across the whole stream."""
    return sum(1 for i in range(len(seq) - lag) if seq[i] == seq[i + lag])


def per_block(pages, lag):
    a = sum(pair_counts(p, lag) for p in pages[BLOCK[0]:BLOCK[1] + 1])
    b = sum(pair_counts(p, lag) for p in pages) - a
    na = sum(len(p) for p in pages[BLOCK[0]:BLOCK[1] + 1])
    nb = sum(len(p) for p in pages) - na
    return a, na, b, nb


def ioc(seq):
    n = len(seq)
    if n < 2:
        return 0.0
    counts = {}
    for x in seq:
        counts[x] = counts.get(x, 0) + 1
    return 29.0 * sum((c / n) ** 2 for c in counts.values())


def main():
    nperm = 4000
    if "--nperm" in sys.argv:
        nperm = int(sys.argv[sys.argv.index("--nperm") + 1])
    rng = random.Random(3301)

    pages = lc.pages_unsolved()
    A = pages[BLOCK[0]:BLOCK[1] + 1]
    flat_a = [x for p in A for x in p]
    flat_b = [x for p in pages if p not in A for x in p]
    print("block A = segments %d..%d: %d runes; rest %d runes"
          % (BLOCK[0], BLOCK[1], len(flat_a), len(flat_b)))

    print("\n[lags] equal-symbol pairs, block A vs the rest")
    print("  lag   A obs   A exp(iid)      A rate     rest rate   ratio      z(ratio)")
    for lag in LAGS:
        a, na, b, nb = per_block(pages, lag)
        exp_a = (na - len(A) * lag) / 29.0
        exp_b = (nb - (len(pages) - len(A)) * lag) / 29.0
        ra, rb = a / max(1, (na - len(A) * lag)), b / max(1, (nb - (len(pages) - len(A)) * lag))
        # two-block ratio test: Poisson counts, Var(rate) = count / N^2
        Na_ = max(1, (na - len(A) * lag))
        Nb_ = max(1, (nb - (len(pages) - len(A)) * lag))
        se = math.sqrt(a / Na_ ** 2 + b / Nb_ ** 2) if ra and rb else 0.0
        z = (ra - rb) / se if se else 0.0
        print("  %3d  %6d   %10.1f   %10.5f  %10.5f  %7.2f  %+9.2f"
              % (lag, a, exp_a, ra, rb, ra / rb if rb else 0.0, z))
    print("  (lag 1 is the one the strict filter suppresses: corpus rate 1/29 = 0.0345)")
    print("  (z here is a two-block ratio test on Poisson counts; |z| > 2.5 moves the reading)")

    print("\n[lags] permutation nulls inside each segment, block A vs the rest")
    print("  lag   A obs / null mean +- sd   z      |  rest obs / null mean +- sd   z")
    fields = []
    for lag in LAGS:
        a_obs = sum(pair_counts(p, lag) for p in A)
        b_obs = sum(pair_counts(p, lag) for p in pages) - a_obs
        a_null, b_null = [], []
        for _ in range(nperm):
            for store, block in ((a_null, A), (b_null, [p for p in pages if p not in A])):
                tot = 0
                for p in block:
                    q = p[:]
                    rng.shuffle(q)
                    tot += pair_counts(q, lag)
                store.append(tot)
        def stat(xs, obs):
            mu = sum(xs) / len(xs)
            sd = math.sqrt(sum((v - mu) ** 2 for v in xs) / (len(xs) - 1))
            return mu, sd, (obs - mu) / sd if sd else 0.0
        mu_a, sd_a, z_a = stat(a_null, a_obs)
        mu_b, sd_b, z_b = stat(b_null, b_obs)
        fields.append((lag, z_a, z_b))
        print("  %3d   %5d / %8.1f +- %5.2f  %+6.2f  |  %5d / %8.1f +- %5.2f  %+6.2f"
              % (lag, a_obs, mu_a, sd_a, z_a, b_obs, mu_b, sd_b, z_b))

    print("\n[IoC] 29*IoC per block, against within-segment permutation")
    for name, block in (("A", A), ("rest", [p for p in pages if p not in A])):
        flat = [x for p in block for x in p]
        obs = ioc(flat)
        null = []
        for _ in range(nperm):
            # multinomial null: same size, uniform symbols.  A permutation null is
            # degenerate here because it preserves the marginal exactly.
            flat2 = [rng.randrange(29) for _ in range(len(flat))]
            null.append(ioc(flat2))
        mu = sum(null) / len(null)
        sd = math.sqrt(sum((v - mu) ** 2 for v in null) / (len(null) - 1))
        z = (obs - mu) / sd if sd else 0.0
        print("  %-4s 29*IoC = %.4f, multinomial null %.4f +- %.4f -> z %+.2f  (1 = uniform)"
              % (name, obs, mu, sd, z))

    print("\nREADING RULE (fixed above): the filter-strength reading survives only if lag 1 is")
    print("depressed in A while lags 2..6 and IoC are indistinguishable from the rest.")
    lo = [f for f in fields if f[0] >= 2]
    moved = [f for f in lo if abs(f[1]) > 2.5 or abs(f[2]) > 2.5]
    print("lags 2..6 that move in either block (|z| > 2.5): %s"
          % ([f[0] for f in moved] if moved else "none"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
