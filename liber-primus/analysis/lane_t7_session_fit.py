#!/usr/bin/env python3
"""Lane 103 -- can a session boundary in the suppression parameter *explain* T7?

Lane 102 built the null that was missing: simulate the cipher itself (English plaintext, uniform key,
keyskip at s* = 0.813) and it produces 84.7 doublets and ac1 = -0.0134 +- 0.1048, so T7's +0.384 is
z = +3.79 and is not a construction artifact.  The same simulation puts 12.60 +- 3.54 doublets in
segments 12-18 where the corpus has 4.

Both facts point at the same thing: suppression varies across the book (lane 80 measured it directly,
3.1x stronger in segments 10-18, z -3.92).  If that is true, then a construction with a *piecewise*
suppression parameter should reproduce **both** observations at once -- the doublet deficit in that
region and the positive lag-1 autocorrelation of the gaps, which the constant-s construction does not.

That is the generative explanation T7 has never had.  This lane fits it coarsely: sweep the suppression
inside and outside the void (segments 10-18, 0-indexed 9..17), keep the total doublet count near the
corpus' 86, and ask which parameter pairs land inside the observed (ac1, count, crossing-pairs) region.

Usage: py -3 lane_t7_construction_null.py  # lane 102
       py -3 lane_t7_session_fit.py [reps]
"""
from __future__ import annotations

import os
import random
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lane_continuous2 as lc                 # noqa: E402
import lane_vdelete_markov as VD              # noqa: E402
from lane_regap import ac1, gaps_of           # noqa: E402

N = 29
VOID = (9, 17)          # segments 10-18 inclusive, 0-indexed
SUPP_BASE = 0.812884


def encipher(P, K, supp_of, rng):
    """keyskip where the suppression probability is a function of the segment index."""
    C, j, prev, seg = [], 0, None, 0
    limit = lens[seg]
    for p in P:
        while True:
            c = (p + K[j]) % N
            if prev is not None and c == prev and rng.random() < supp_of[seg]:
                j += 1
                continue
            break
        C.append(c)
        j += 1
        prev = c
        if len(C) >= limit and seg + 1 < len(lens):
            seg += 1
            limit += lens[seg]
    return C


def stats_of(C, lens):
    pg, off = [], 0
    for L in lens:
        pg.append(C[off:off + L])
        off += L
    pos, gaps, seg, crosses = gaps_of(pg)
    if len(gaps) < 3:
        return None
    invoid = sum(1 for s in seg if VOID[0] <= s <= VOID[1])
    cross = sum(1 for c in crosses if c)
    return ac1(gaps), len(pos), invoid, cross


def main():
    reps = int(sys.argv[1]) if len(sys.argv) > 1 else 60
    global lens
    pages = lc.pages_unsolved()
    lens = [len(p) for p in pages]
    n = sum(lens)
    obs = stats_of([r for pg in pages for r in pg], lens)
    print("observed: ac1 %+0.4f, %d doublets, %d in the void, %d crossing pairs"
          % (obs[0], obs[1], obs[2], obs[3]))
    P = VD.english_plain(n, random.Random(3301))
    print("\n%-8s %-8s %-8s %-18s %-16s %s" % ("s_void", "s_rest", "dblts", "ac1", "in_void", "crossing"))
    best = None
    for s_void in (0.85, 0.875, 0.90, 0.925, 0.95):
        for s_rest in (0.75, 0.78, 0.80):
            supp_of = [s_rest] * len(lens)
            for s in range(VOID[0], VOID[1] + 1):
                supp_of[s] = s_void
            A, D, V, X = [], [], [], []
            for r in range(reps):
                rng = random.Random(7000 + r)
                K = [rng.randrange(N) for _ in range(3 * n)]
                C = encipher(P, K, supp_of, rng)
                st = stats_of(C, lens)
                if st is None:
                    continue
                A.append(st[0]); D.append(st[1]); V.append(st[2]); X.append(st[3])
            if not A:
                continue
            za = (obs[0] - statistics.fmean(A)) / max(statistics.pstdev(A), 1e-9)
            zv = (obs[2] - statistics.fmean(V)) / max(statistics.pstdev(V), 1e-9)
            zx = (obs[3] - statistics.fmean(X)) / max(statistics.pstdev(X), 1e-9)
            score = abs(za) + abs(zv) + abs(zx)
            print("%-8.3f %-8.3f %-8.1f %+0.3f +- %.3f  %4.1f +- %.1f  %4.1f  | z(ac1) %+5.2f z(void) %+5.2f z(cross) %+5.2f  sum|z| %.2f"
                  % (s_void, s_rest, statistics.fmean(D), statistics.fmean(A), statistics.pstdev(A),
                     statistics.fmean(V), statistics.pstdev(V), statistics.fmean(X), za, zv, zx, score))
            if best is None or score < best[0]:
                best = (score, s_void, s_rest, statistics.fmean(A), statistics.fmean(V), za, zv, zx)
            sys.stdout.flush()
    print("\nbest pair: s_void=%.3f s_rest=%.3f  ac1 %.3f (z %+0.2f)  void %.1f (z %+0.2f)  sum|z| %.2f"
          % (best[1], best[2], best[3], best[5], best[4], best[6], best[0]))
    print("observed: ac1 %+0.4f, void %d, crossing %d" % (obs[0], obs[2], obs[3]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
