#!/usr/bin/env python3
"""Lane 83 (q27) -- the general refusal instrument: steps of one OR two key symbols.

Lane 82 measured that `KB.score_batch` recovers a single-draw plant at z ~ +27 but
a two-draw plant at only +9.4, with the two-draw true-path score frozen at -3.939
against -2.731 for single-draw, and that no drift window fixes it. A DP that
refuses one key symbol at a time and charges one log(supp) per refusal *event*
recovers both at -2.72 and z +17..+19.

The difference has to be in how a refusal is represented. Under the single-draw
rule a refusal consumes one key symbol; under the two-draw rule it consumes two,
and the index in between is *skipped*, never attempted -- so it must not be
required to reproduce the previous cipher symbol. A scorer that checks every
intermediate index therefore rejects the two-draw path, which is exactly the
frozen-score signature.

This lane writes the *general* instrument: at each position, a refusal may
consume one or two key symbols; each refusal is one event (one log(supp)), and
legality is required only at the index where the attempt actually happened. Both
admissible constructs are then special cases of one scorer, and the test is
whether it recovers both plants.

Usage: py -3 lane_mixed_dp.py [--nnull 40] [--S 16] [--maxref 3]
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


def step_sequences(max_sum, maxref):
    """All refusal step-sequences of total length <= max_sum with <= maxref refusals."""
    out = [()]
    frontier = [()]
    for _ in range(maxref):
        nxt = []
        for seq in frontier:
            for step in (1, 2):
                s2 = seq + (step,)
                if sum(s2) <= max_sum:
                    nxt.append(s2)
        out.extend(nxt)
        frontier = nxt
    return out


def dp_mixed(C, K, L2, supp=SUPP, S=16, maxref=3):
    """Best score where a refusal consumes one or two key symbols, one log(supp) each."""
    n = len(C)
    logs = math.log(supp)
    lognf = math.log(max(1e-12, 1.0 - supp))
    seqs = step_sequences(S, maxref)
    state = {(0, (C[0] - K[0]) % N): 0.0}
    for i in range(1, n):
        tar = C[i - 1]
        nxt = {}
        for (o, pp), val in state.items():
            start = i + o
            if start >= len(K):
                continue
            # the plaintext is fixed by the first attempt, whichever way we go
            p = (tar - K[start]) % N
            for seq in seqs:
                fin = o + sum(seq)
                idx = i + fin
                if fin > S or idx >= len(K):
                    continue
                legal = True
                cum = 0
                for step in seq:
                    # legality at the index where this refused attempt happened
                    j2 = i + o + cum
                    if j2 >= len(K) or (p + K[j2]) % N != tar:
                        legal = False
                        break
                    cum += step
                if not legal:
                    continue
                pc = (C[i] - K[idx]) % N
                gain = L2[pp, pc] + len(seq) * logs
                if not seq and C[i] == C[i - 1]:
                    gain += lognf
                nv = val + gain
                key2 = (fin, pc)
                if nv > nxt.get(key2, BIG):
                    nxt[key2] = nv
        state = nxt
        if not state:
            return BIG
    return max(state.values()) / n


def main():
    nnull, S, maxref = 40, 16, 3
    for flag, cast in (("--nnull", int), ("--S", int), ("--maxref", int)):
        if flag in sys.argv:
            v = cast(sys.argv[sys.argv.index(flag) + 1])
            if flag == "--nnull":
                nnull = v
            elif flag == "--S":
                S = v
            else:
                maxref = v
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
    print("n = %d, S = %d, maxref = %d, %d nulls, supp = %.2f" % (n, S, maxref, nnull, SUPP))
    print("the general instrument: a refusal consumes 1 or 2 key symbols, one log(supp) each,")
    print("legality only at the index where the attempt happened\n")
    print("  plant                       true      null mean +- sd      z")
    for pname, C in plants.items():
        vals = [dp_mixed(C, Kn, L2, SUPP, S, maxref) for Kn in nulls]
        tru = dp_mixed(C, K, L2, SUPP, S, maxref)
        mu, sd = statistics.fmean(vals), statistics.pstdev(vals)
        print("  %-26s %8.4f  %8.4f +- %.4f  %+7.2f"
              % (pname, tru, mu, sd, (tru - mu) / sd if sd else 0.0))
    print("\n  reference: KB.score_batch gives two-draw +9.4 / single-draw +28.2 with true scores")
    print("  -3.939 / -2.731; the single-step explicit DP (lane 82) gives +19 / +18.5 at -2.72.")
    print("  The general instrument is right if BOTH plants land near -2.72 and z > +15.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
