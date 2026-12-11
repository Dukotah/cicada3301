#!/usr/bin/env python3
"""Lane 82 -- which skip variant does the batched DP implement, and the 2x2 that shows it.

`lane_single_draw.py` states that "my whole instrument implements `enc_book`'s
rule -- a refusal advances the key cursor by TWO, legality K[j+2] - K[j] =
C[i] - C[i-1]".  Measured, that is not true of the batched DP (`KB.score_batch`)
used by every sweep here: a two-draw plant peaks at z = +10.7 even with the drift
window at 128, and its true-path score is frozen at -3.939, while a single-draw
plant reaches -2.731 and z = +28.4.  A window that does not move the true-path
score is a *legality* mismatch, not a state-space one -- the same signature lane
65 found for V-DELETE.

So this lane writes both variants as explicit DPs and fills the 2x2:

    single-draw:  a refusal consumes ONE key symbol; legality K[j+1] - K[j]
    two-draw:     a refusal consumes TWO key symbols; legality K[j+2] - K[j]

Each charges log(supp) per refusal *event*, which is the generative cost inside
`enc_book` (one refusal is one event, not two draws of probability).

Expected outcome: the diagonal is maximal, the off-diagonal collapses, and the
cell that matters is "two-draw plant, two-draw DP" -- if it recovers, the
construction is reachable and the current 2**32 sweep simply does not cover it.

Usage: py -3 lane_variant_dp.py [--nnull 40] [--S 16]
"""
from __future__ import annotations

import math
import os
import random
import statistics
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lane_continuous2 as lc      # noqa: E402
import lane_keyspace_batch as KB   # noqa: E402
import lane_keyskip_markov as KS   # noqa: E402

N = 29
SUPP = 0.83
BIG = -1e9


def dp_explicit(C, K, L2, step, supp=SUPP, S=16):
    """Best score over paths where a refusal consumes `step` key symbols.

    State carries (offset, previous plaintext) because the quadgram term needs the
    previous symbol; refusals are legal only when the refused attempt would have
    reproduced C[i-1], which is what makes the two variants distinguishable.
    """
    n = len(C)
    logs = math.log(supp)
    lognf = math.log(max(1e-12, 1.0 - supp))
    state = {(0, (C[0] - K[0]) % N): 0.0}
    for i in range(1, n):
        tar = C[i - 1]
        nxt = {}
        for (o, pp), val in state.items():
            r = 0
            while o + step * r <= S:
                idx = i + o + step * r
                if idx >= len(K):
                    break
                # the *refused* attempts are the first r, at offsets 0, step, .., (r-1)*step;
                # the printed attempt (offset r*step) is the one that must NOT reproduce tar.
                p = (tar - K[i + o]) % N
                legal = True
                for t in range(1, r):
                    j2 = i + o + step * t
                    if j2 >= len(K) or (p + K[j2]) % N != tar:
                        legal = False
                        break
                if not legal:
                    break
                pc = (C[i] - K[idx]) % N
                gain = L2[pp, pc] + (r * logs if r else 0.0)
                if r == 0 and C[i] == C[i - 1]:
                    gain += lognf
                nv = val + gain
                key2 = (o + step * r, pc)
                if nv > nxt.get(key2, BIG):
                    nxt[key2] = nv
                r += 1
        state = nxt
        if not state:
            return BIG
    return max(state.values()) / n


def main():
    nnull, S = 40, 16
    if "--nnull" in sys.argv:
        nnull = int(sys.argv[sys.argv.index("--nnull") + 1])
    if "--S" in sys.argv:
        S = int(sys.argv[sys.argv.index("--S") + 1])
    L2 = KB.model()
    rng = random.Random(3301)
    n = 240
    P = lc.english_stream(n)
    K = [rng.randrange(29) for _ in range(4 * n + 4096)]
    plants = {
        "two-draw (enc_book)": lc.enc_book(P, K, supp=SUPP),
        "single-draw (skipdecode)": KS.encipher_keyskip(P, K, supp=SUPP, seed=12345)[0],
    }
    nulls = [[rng.randrange(29) for _ in range(n + 4 * S + 8)] for _ in range(nnull)]
    print("n = %d, S = %d, %d random keys per null, supp = %.2f" % (n, S, nnull, SUPP))
    print("\n  plant                     scorer          true      null mean +- sd       z")
    for pname, C in plants.items():
        for sname, step in (("single-draw", 1), ("two-draw", 2)):
            vals = [dp_explicit(C, Kn, L2, step, SUPP, S) for Kn in nulls]
            tru = dp_explicit(C, K, L2, step, SUPP, S)
            mu, sd = statistics.fmean(vals), statistics.pstdev(vals)
            print("  %-24s %-14s %8.4f  %8.4f +- %.4f  %+7.2f"
                  % (pname, sname, tru, mu, sd, (tru - mu) / sd if sd else 0.0))
    print("\n  reference, same plants: the batched DP (KB.score_batch) gives two-draw +8.5..+10.7")
    print("  and single-draw +26.9..+28.4, with two-draw's true-path score frozen at -3.939")
    print("  whatever the window -- i.e. it searches one variant and cannot represent the other.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
