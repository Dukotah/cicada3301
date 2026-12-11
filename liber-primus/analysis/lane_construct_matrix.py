#!/usr/bin/env python3
"""Lane 87 -- does the corrected scorer now see the deletion and silent constructions?

Lane 65 measured that the keyskip batched DP cannot see V-DELETE, V-SILENT or
V-TWOLAYER at all (+2.6, +0.6, -0.2 sigma against a +26 control), and that
widening the drift window does not help, so the blindness was in the transition
model rather than the state space.  C16 was parked on that result.

The corrected scorer changes the transition model. It advances the key cursor by
0, 1 or 2 per printed rune with a uniform cost per advance.  Under V-DELETE the
printed stream is a subsequence of the cipher stream: between two printed runes
there are `s` deleted positions, so the key advances by `s + 1`, and with the
project's fitted deletion rate d = 0.1925 the advance distribution is
P(s=0) = 0.81, P(s=1) = 0.15, P(s=2) = 0.03.  A scorer that allows advances of 1
and 2 represents the two most likely cases exactly, which is precisely what the
old scorer (fixed advance of 1, plus a legality check on the skipped index) could
not do.

So this is a prediction, not a fishing trip: if the corrected instrument sees
V-DELETE at high z, C16's keyboard reopens; if it does not, the blindness is one
layer deeper than the transition model.

Usage: py -3 lane_construct_matrix.py [--nnull 200]
"""
from __future__ import annotations

import os
import random
import statistics
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lane_c16_blindness as C16          # noqa: E402
import lane_keyspace_batch as KB          # noqa: E402
from lane_score_v2 import score_batch_v2  # noqa: E402

N = 29
S = 20
SEQ_PRUNED = ((), (1,), (2,))
SEQ_STEP3 = ((), (1,), (2,), (3,))


def z_for(C, K, L2, nnull, rng, seqs):
    """z of the true key against `nnull` random keys, scored by the corrected scorer."""
    m = len(C) + S + 2
    Kb = np.zeros((nnull + 1, m), dtype=np.int64)
    Kb[0, :] = K[:m]
    for b in range(1, nnull + 1):
        Kb[b] = [rng.randrange(N) for _ in range(m)]
    sc = score_batch_v2(C, Kb, L2, S=S, seqs=seqs)
    mu, sd = statistics.fmean(sc[1:]), statistics.pstdev(sc[1:])
    return float(sc[0]), mu, sd, (sc[0] - mu) / sd if sd else 0.0


def main():
    nnull = 200
    if "--nnull" in sys.argv:
        nnull = int(sys.argv[sys.argv.index("--nnull") + 1])
    L2 = KB.model()
    rng = random.Random(3301)
    n = 240
    K, plants = C16.plants(n, rng)
    print("n = %d, %d random keys per null; corrected scorer, S = %d" % (n, nnull, S))
    print("\n  construction      printed   steps {0,1,2}          steps {0,1,2,3}")
    print("                                true      z            true      z")
    for name, C in plants.items():
        row = []
        for seqs in (SEQ_PRUNED, SEQ_STEP3):
            tru, mu, sd, z = z_for(C, K, L2, nnull, rng, seqs)
            row.append((tru, z))
        print("  %-16s %7d   %8.4f  %+7.2f     %8.4f  %+7.2f"
              % (name, len(C), row[0][0], row[0][1], row[1][0], row[1][1]))
    print("\n  reference: the old keyskip DP gave keyskip +26.0, V-DELETE +2.6,")
    print("  V-SILENT +0.6, V-TWOLAYER -0.2 (lane 65, n = 240, S = 20/64).")
    print("  English level for reference is about -2.72 in this scorer's units.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
