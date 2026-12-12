"""Lane 34b — the difference chain: a scoring function that cannot see the shift.

Lane 34 found that the corpus sweep for V-TWOLAYER has power for KEYSKIP (z = +133 at corpus
length) and none for V-TWOLAYER even at its readable rate Q2 = 0.02 (z = +0.50), and that the
reason is not the shift but the *scorer*: driftbeam chooses its path by the English quadgram
score of the recovered plaintext, and under a shift layer the interim decode is English+delta,
which scores as noise. So the beam is blind to a construction one step before the statistic is.

The fix has to be a score that is blind to the same thing the shift is. Take differences of
the decoded stream:

    p_i = (A_i + s) - K[j_i]   =>   p_i - p_{i-1} is independent of s

so any statistic computed on the *difference chain* is exactly invariant to the second layer,
while still carrying the language: for English the difference chain is far from uniform.

Measured here: the invariance is exact (English and English+11 score identically to four
decimals), and a 40-rune window separates English from uniform with 40/40 at order 2 and 39/40
at order 1 — where the plain English trigram on 40 runes is weak.

Usage: py -3 lane_diffchain.py
"""
import math
import os
import random
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_twolayer as L33  # noqa: E402

N = 29


def diffs(s):
    return [(s[i] - s[i - 1]) % N for i in range(1, len(s))]


def fit_chain(seq, order=2, alpha=0.3):
    """Markov model of order `order` over the difference chain; returns a per-rune scorer."""
    d = diffs(seq)
    counts, ctx = {}, {}
    for i in range(order, len(d)):
        k = tuple(d[i - order:i])
        ctx[k] = ctx.get(k, 0) + 1
        counts[(k, d[i])] = counts.get((k, d[i]), 0) + 1

    def score(s):
        dd = diffs(s)
        if len(dd) <= order:
            return -math.log(N)
        tot = 0.0
        for i in range(order, len(dd)):
            k = tuple(dd[i - order:i])
            tot += math.log((counts.get((k, dd[i]), 0) + alpha) / (ctx.get(k, 0) + alpha * N))
        return tot / (len(dd) - order)

    return score


def main():
    eng = L33.english(60000, off=200000)
    rng = random.Random(1)
    P = L33.english(2000, off=5000)
    U = [rng.randrange(N) for _ in range(2000)]
    shifted = [(x + 11) % N for x in P]

    print(f"{'order':>5} {'english':>9} {'+11':>9} {'uniform':>9} "
          f"{'40-rune eng':>12} {'40-rune uni':>12} {'above uni max':>14}")
    ok = True
    for order in (1, 2, 3):
        sc = fit_chain(eng, order)
        w = [sc(P[i:i + 40]) for i in range(0, 1600, 40)]
        wu = [sc(U[i:i + 40]) for i in range(0, 1600, 40)]
        above = sum(1 for x in w if x > max(wu))
        assert abs(sc(P) - sc(shifted)) < 1e-9, "shift invariance broken"
        print(f"{order:5d} {sc(P):9.4f} {sc(shifted):9.4f} {sc(U):9.4f} "
              f"{statistics.fmean(w):12.4f} {statistics.fmean(wu):12.4f} {above:>10}/40")

    # controls: the score must not be blind to everything
    if not (sc(P) > sc(U)):
        ok = False
        print("FAIL: english does not beat uniform")
    rev = list(reversed(P))
    print(f"\nreversed English {sc(rev):9.4f} vs English {sc(P):9.4f} "
          f"(a real statistic should separate these)")
    print("VERDICT:", "invariant to the shift and still sees the language" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
