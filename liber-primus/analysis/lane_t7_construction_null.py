#!/usr/bin/env python3
"""Lane 102 -- does the keyskip construction itself produce T7's ac1? A construction null.

T7 is the one structure in the corpus the project has no generative explanation for: lag-1
autocorrelation of the 85 inter-doublet gaps is **+0.384** against a permutation null of
-0.0116 +- 0.1050 (z +3.77), reproduced independently, carrier identified (5 adjacent
crossing/crossing pairs), boundary split explained by geometry.  Lane 79 tested a *permutation* null
(shuffles of the observed gaps) and a *geometry* null (page-length reshuffles).  Neither is the
construction's own dynamics.

The null that has not been built: simulate the cipher itself.  English plaintext, uniform key,
keyskip with the corpus' own suppression s* = 0.812884, book length 12 956 -- then compute the same
statistic on the doublet gaps the simulation produces.  If the construction generates ac1 near +0.38,
T7 dissolves into a property of the cipher and needs no mechanism.  If it generates ac1 near 0, T7 is a
property of *this key stream*: refusals are legal only where the key repeats, so a clustered gap pattern
would be evidence that the key's repeat opportunities cluster in the same region -- a real, new
constraint on the key, and one that is plaintext-free.

Two sub-questions, both asked of every replicate:
  1. ac1 of the gap sequence (lane 79's definition, verbatim).
  2. the doublet count inside segments 12-18 (observed 3 against 10.8 expected, p = 0.0057 in lane 79).

Usage: py -3 lane_t7_construction_null.py [reps]
"""
from __future__ import annotations

import os
import random
import statistics
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lane_continuous2 as lc                 # noqa: E402
import lane_keyspace_batch as KB              # noqa: E402
import lane_vdelete_markov as VD              # noqa: E402
from lane_regap import ac1, gaps_of           # noqa: E402

N = 29
SUPP = 0.812884


def encipher_keyskip(P, K, supp, rng):
    """The project's single-draw keyskip: a refusal consumes one key symbol, then the attempt repeats."""
    C, j, prev = [], 0, None
    for p in P:
        while True:
            c = (p + K[j]) % N
            if prev is not None and c == prev and rng.random() < supp:
                j += 1
                continue
            break
        C.append(c)
        j += 1
        prev = c
    return C


def observed():
    pages = lc.pages_unsolved()
    pos, gaps, seg, _crosses = gaps_of(pages)
    return ac1(gaps), len(pos), gaps, pos, seg, pages


def main():
    reps = int(sys.argv[1]) if len(sys.argv) > 1 else 400
    obs_ac1, obs_nd, obs_gaps, obs_pos, obs_seg, pages = observed()
    n = sum(len(p) for p in pages)
    lens = [len(p) for p in pages]
    lo_seg, hi_seg = 11, 18            # segments 12-18, 0-indexed
    obs_in = sum(1 for s in obs_seg if lo_seg <= s <= hi_seg)
    exp_in = obs_nd * sum(lens[lo_seg:hi_seg + 1]) / float(n)
    print("observed: %d doublets, %d gaps, ac1 %+0.4f; segments 12-18 hold %d of them (expected %.2f)"
          % (obs_nd, len(obs_gaps), obs_ac1, obs_in, exp_in))

    rng0 = random.Random(3301)
    P = VD.english_plain(n, rng0)
    acs, ins, nds = [], [], []
    for r in range(reps):
        rng = random.Random(1000 + r)
        K = [rng.randrange(N) for _ in range(3 * n)]
        C = encipher_keyskip(P, K, SUPP, rng)
        # rebuild page structure so gaps_of can attribute gaps to segments
        pg, off = [], 0
        for L in lens:
            pg.append(C[off:off + L])
            off += L
        pos, gaps, seg, _crosses = gaps_of(pg)
        if len(gaps) < 3:
            continue
        acs.append(ac1(gaps))
        ins.append(sum(1 for s in seg if lo_seg <= s <= hi_seg))
        nds.append(len(pos))

    mu, sd = statistics.fmean(acs), statistics.pstdev(acs)
    z = (obs_ac1 - mu) / sd if sd else 0.0
    above = sum(1 for a in acs if a >= obs_ac1)
    print("\nconstruction null, %d replicates (English plaintext, uniform key, s* = 0.813):" % len(acs))
    print("  ac1      mean %+0.4f  sd %.4f   -> observed z = %+0.2f   p_one-sided = %.4f"
          % (mu, sd, z, (above + 1) / (len(acs) + 1)))
    print("  doublets mean %.1f (observed %d)" % (statistics.fmean(nds), obs_nd))
    print("  segments 12-18: mean %.2f  sd %.2f  (observed %d)"
          % (statistics.fmean(ins), statistics.pstdev(ins), obs_in))
    q = sorted(acs)
    print("  ac1 quantiles: 1%% %+0.3f  50%% %+0.3f  99%% %+0.3f  max %+0.3f"
          % (q[len(q) // 100], q[len(q) // 2], q[99 * len(q) // 100], q[-1]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
