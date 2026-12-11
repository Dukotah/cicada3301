#!/usr/bin/env python3
"""Lane 89 (q1c) -- the two-offset DP: a pair costs different things depending on whether a gap separates it.

Lane 88 left one instrument untested, and it is the only one that can work. The
mixture LM failed because a fixed transition matrix cannot say, per printed pair,
whether a deletion happened between the two symbols; the plaintext offset can.
So the state is (key offset, plaintext offset) and the pair cost is chosen by
whether the plaintext offset moved:

    a = 0  (nothing deleted between them)   LM term = log B[pp, pc]
    a = 1  (one symbol deleted)             LM term = log (B@B)[pp, pc]
    a = 2  (two deleted)                    LM term = log (B@B@B)[pp, pc]

plus a log d per deleted symbol, and the refusal cost of the key cursor as in the
corrected scorer. The plaintext offset is cumulative -- over 194 printed runes at
d = 0.19 it reaches ~37 -- so it is not a small window: the state is (ko, po) with
ko up to S and po up to P_MAX.

The derived plaintext at printed position i is `C[i] - K[i + ko]`, which is what
makes the LM term computable without knowing the plaintext: the two offsets decide
*which* pair of derived symbols is scored and *how far apart* they were.

Reading rule, fixed before the run: q1c succeeds if V-DELETE climbs from its
current -3.60 / +3.5 to within ~0.3 nats of the keyskip control's level, without
the control moving. Anything less and the deletion dimension is closed as
unreachable by this family of instruments.

Usage: py -3 lane_pair_dp.py [--nnull 60]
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

import lane_c16_blindness as C16          # noqa: E402
import lane_keyspace_batch as KB          # noqa: E402
import lane_vdelete_markov as VD          # noqa: E402

N = 29
BIG = -1e9


def transition_matrices(plain, d, max_a=2):
    B = VD.bigram(plain)
    B = np.maximum(B, 1e-12)
    B = B / B.sum(axis=1, keepdims=True)
    mats = [np.log(B)]
    cur = B
    for _ in range(max_a):
        cur = cur @ B
        mats.append(np.log(np.maximum(cur, 1e-12)))
    return mats


def score_pair(C, Kb, mats, d, S=6, P_MAX=60, supp=0.83, max_a=2, max_b=2):
    """Batched over candidates: best path score per printed rune."""
    logs_d = math.log(d)
    logs_s = math.log(supp)
    lognf = math.log(max(1e-12, 1.0 - supp))
    Bn = Kb.shape[0]
    m = len(C)
    Ca = np.asarray(C, dtype=np.int64)
    states = {(0, 0): np.zeros(Bn)}
    words = {(0, 0): None}          # derived plaintext of the previous print, per state
    for i in range(1, m):
        new, neww = {}, {}
        same = Ca[i] == Ca[i - 1]
        for (ko, po), val in states.items():
            for a in range(max_a + 1):
                po2 = po + a
                if po2 > P_MAX:
                    continue
                for b in range(max_b + 1):
                    ko2 = ko + b
                    if ko2 > S:
                        continue
                    ki = i + ko2
                    if ki >= Kb.shape[1]:
                        continue
                    pc = (Ca[i] - Kb[:, ki]) % N
                    pp = words[(ko, po)]
                    if pp is None:
                        # first print: no pair, nothing to score
                        term = np.zeros(Bn)
                    else:
                        term = mats[a][pp, pc]
                    cand = val + term + a * logs_d + b * logs_s
                    if a == 0 and b == 0 and same:
                        cand = cand + lognf
                    k2 = (ko2, po2)
                    if k2 not in new:
                        new[k2] = cand
                        neww[k2] = pc
                    else:
                        better = cand > new[k2]
                        new[k2] = np.where(better, cand, new[k2])
                        neww[k2] = np.where(better, pc, neww[k2])
        states, words = new, neww
        if not states:
            return np.full(Bn, BIG)
    best = None
    for val in states.values():
        best = val if best is None else np.maximum(best, val)
    return best / (m - 1)


def z_for(C, K, mats, d, nnull, rng, **kw):
    m = len(C) + kw.get("S", 6) + 2
    Kb = np.zeros((nnull + 1, m), dtype=np.int64)
    Kb[0, :] = K[:m]
    for b in range(1, nnull + 1):
        Kb[b] = [rng.randrange(N) for _ in range(m)]
    sc = score_pair(C, Kb, mats, d, **kw)
    mu, sd = statistics.fmean(sc[1:]), statistics.pstdev(sc[1:])
    return float(sc[0]), mu, sd, (sc[0] - mu) / sd if sd else 0.0


def main():
    nnull, d = 60, 0.19
    if "--nnull" in sys.argv:
        nnull = int(sys.argv[sys.argv.index("--nnull") + 1])
    if "--d" in sys.argv:
        d = float(sys.argv[sys.argv.index("--d") + 1])
    rng = random.Random(3301)
    n = 240
    K, plants = C16.plants(n, rng)
    plain = VD.english_plain(200000, random.Random(7))
    mats = transition_matrices(plain, d)
    print("n = %d, %d nulls, d = %.2f, two-offset DP (ko <= 6, po <= 60)" % (n, nnull, d))
    print("\n  construction      printed    true      null +- sd        z")
    for name in ("keyskip", "V-DELETE", "V-SILENT", "V-TWOLAYER"):
        C = plants[name]
        tru, mu, sd, z = z_for(C, K, mats, d, nnull, rng)
        print("  %-16s %7d  %8.4f  %8.4f +- %.4f  %+7.2f" % (name, len(C), tru, mu, sd, z))
    print("\n  reference: single-offset corrected scorer gives keyskip -2.45 / +20.4 and")
    print("  V-DELETE -3.60 / +3.5.  The registration-free English level is ~ -2.7.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
