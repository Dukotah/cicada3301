#!/usr/bin/env python3
"""Lane 104 -- a *burst* in the suppression parameter, instead of a step.

Lane 103 left a tension: a single step in s across segments 10-18 can match the doublet deficit there
(s = 0.925/0.78 gives 6.2 against the observed 7, z +0.38) but leaves ac1 at +0.069, 2.6 sigma short of
the observed +0.384; settings that lift ac1 over-suppress the void; a hard void (s = 0.999) empties it,
which the corpus does not show.

A burst is the obvious alternative and it is a different shape of explanation: keep s at its corpus-wide
value almost everywhere, and make it very strong over a *narrow* window. That changes the doublet count
by only a few (a narrow window contains few opportunities) while creating one or two very long gaps in the
middle of the gap sequence -- which is exactly what raises ac1 without moving the count.

So: does a narrow strong window reproduce (ac1 = +0.384, void count = 7, total 86) at once? If yes, T7 has
a generative explanation that C18's single-boundary model does not give. If no -- if no window width and
strength reach ac1 -- then the clustering is not a suppression phenomenon at all and must come from the
key.

Windows: 1, 2 or 3 consecutive segments starting at each of several places inside 10-18 and at its edges.
Everything else exactly as lane 102: English plaintext, uniform key, lane 79's gaps_of/ac1.

Usage: py -3 lane_t7_burst.py [reps]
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
from lane_t7_session_fit import VOID, encipher, stats_of   # noqa: E402

N = 29
BASE = 0.812884


def main():
    reps = int(sys.argv[1]) if len(sys.argv) > 1 else 40
    import lane_t7_session_fit as F
    pages = lc.pages_unsolved()
    F.lens = [len(p) for p in pages]
    lens = F.lens
    n = sum(lens)
    obs = stats_of([r for pg in pages for r in pg], lens)
    print("observed: ac1 %+0.4f, %d doublets, %d in segments 10-18" % (obs[0], obs[1], obs[2]))
    P = VD.english_plain(n, random.Random(3301))
    print("\n%-10s %-8s %-9s %-8s %-8s %-18s %-14s %s"
          % ("window", "s_win", "s_rest", "dblts", "in_void", "ac1", "crossing", "z(ac1) z(void)"))
    for width in (5, 7, 9):
        for start in (9, 10):
            win = range(start, min(start + width, 18))
            for s_win in (0.93, 0.95, 0.97):
                for s_rest in (0.80,):
                    supp = [s_rest] * len(lens)
                    for s in win:
                        supp[s] = s_win
                    A, D, V, X = [], [], [], []
                    for r in range(reps):
                        rng = random.Random(7000 + r)
                        K = [rng.randrange(N) for _ in range(3 * n)]
                        C = encipher(P, K, supp, rng)
                        st = stats_of(C, lens)
                        if st is None:
                            continue
                        A.append(st[0]); D.append(st[1]); V.append(st[2]); X.append(st[3])
                    if not A:
                        continue
                    za = (obs[0] - statistics.fmean(A)) / max(statistics.pstdev(A), 1e-9)
                    zv = (obs[2] - statistics.fmean(V)) / max(statistics.pstdev(V), 1e-9)
                    print("%-10s %-8.3f %-9.2f %-8.1f %-8.1f %+0.3f +- %.3f  %-14.1f %+5.2f %+5.2f"
                          % ("%d@%d" % (width, start + 1), s_win, s_rest, statistics.fmean(D),
                             statistics.fmean(V), statistics.fmean(A), statistics.pstdev(A),
                             statistics.fmean(X), za, zv))
                    sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
