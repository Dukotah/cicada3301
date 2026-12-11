#!/usr/bin/env python3
"""Lane 118 -- V-TWOLAYER as a *scorer*: the fourth construction gets an instrument, and its power is real.

Lane 117 measured the ceiling: at the census's Q2 = 0.186 the second layer's shift jumps every ~5.4 runes,
so even an oracle handed the true key pointer decodes only 0.775 of runes, flat from 240 to 12 956 runes.
That is a bound on *decoding*. It says nothing about *scoring*, and lane 33's own control -- uniform
plaintext, same instrument: 0.028 -- says the accuracy gap between a true key and noise is 27-fold. A scorer
only has to separate, so the instrument is worth writing even though its output can never be clean text.

The DP. State is `(drift d, shift s)`: `d` is the key symbol consumed beyond one per printed rune (the
strict filter's skips), `s` is the current Caesar constant, and the plaintext is

    p_i(d, s) = (C_i - K[i + d] - s) mod 29

Two moves per position: the shift either holds (cost `log(1-Q2)`) or jumps to another of the 28 others (cost
`log(Q2/28)`), and the key cursor either advances by one or skips (the strict filter, cost `log(q)` per skip,
q = 1/29 as in the drift DP). The shift jump is a max over 29 predecessors, which collapses to `max(own,
best-other)` -- the top-2 trick -- so a position costs O(dmax * 29) rather than O(dmax * 29^2).

Gates: a real V-TWOLAYER plant must score near the plaintext level with the true key, wrong keys must sit at
the null, and the number must be compared with the keyskip instrument on the *same* ciphertext, which cannot
see V-TWOLAYER at all (the shift destroys it).

Usage:
  py -3 lane_twolayer_dp.py plant [n]
"""
from __future__ import annotations

import math
import os
import random
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

N = 29
Q2 = 0.186
NEG = -1e18


def score_twolayer(C, K, L2, q2=Q2, dmax=700, ret_path=False):
    """Viterbi over (key drift, Caesar shift).  Returns score per printed rune."""
    C = np.asarray(C, dtype=np.int64)
    K = np.asarray(K, dtype=np.int64)
    L2 = np.asarray(L2, dtype=np.float64)
    n = len(C)
    stay = math.log(1.0 - q2)
    jump = math.log(q2 / 28.0)
    logq = math.log(1.0 / N)               # a strict-filter skip: the key symbol was one of 29
    D = dmax + 1
    A = np.full((D, N), NEG)               # A[d, s]
    # position 0: key index 0, any shift, uniform prior
    p0 = (C[0] - K[0] - np.arange(N)) % N
    A[0, :] = math.log(1.0 / N)
    back = []

    for i in range(1, n):
        # 1. shift move: max over the 29 predecessors with the top-2 trick
        arg = A.argmax(axis=1)                       # (D,)
        best = A.max(axis=1)                         # (D,)
        second = np.partition(A, -2, axis=1)[:, -2]  # (D,)
        which = np.where(arg[:, None] == np.arange(N)[None, :], second[:, None], best[:, None])
        S = np.maximum(A + stay, which + jump)       # (D, N)
        # 2. key move: stay at d, or skip one key symbol (d -> d+1)
        pprev = (C[i - 1] - K[i - 1] - np.arange(N)[None, :]) % N     # (1, N) for source d = 0
        Dsts = np.arange(D)
        jprev = np.clip(i - 1 + Dsts, 0, len(K) - 1)
        jcur = np.clip(i + Dsts, 0, len(K) - 1)
        pps = (C[i - 1] - K[jprev][:, None] - np.arange(N)[None, :]) % N   # (D, N) source prev
        pcs = (C[i] - K[jcur][:, None] - np.arange(N)[None, :]) % N        # (D, N) target cur
        del pprev, jprev, jcur
        # no skip: source d -> target d
        em0 = A + L2[pps, pcs]
        em0 = np.where(S > NEG / 2, S + L2[pps, pcs], NEG)
        # skip: source d-1 -> target d, and the *source* previous plaintext belongs to d-1
        em1 = np.full((D, N), NEG)
        if D > 1:
            pps1 = pps[:-1]
            em1[1:] = S[:-1] + L2[pps1, pcs[1:]] + logq
        A = np.maximum(em0, em1)
        A[A < NEG / 2] = NEG
        if not (A > NEG / 2).any():
            return NEG / n, None
        if ret_path:
            back.append(None)

    val = float(A.max()) / n
    return val, None


def plant(n=2000, q2=Q2, seed=777):
    import lane_keyspace_batch as KB
    import lane_vdelete_markov as VD
    import lane_tex_rng as T
    L2 = KB.model()
    rng = random.Random(1)
    P = VD.english_plain(n, rng)
    K = T.TeXStream(seed).stream(3 * n)
    C, A_prev, j, s, spath = [], None, 0, 0, []
    for p in P:
        while True:
            a = (p + K[j]) % N
            if a == A_prev:
                j += 1
                continue
            break
        if rng.random() < q2:
            s = rng.randrange(N)
        C.append((a + s) % N)
        spath.append(s)
        A_prev = a
        j += 1
    eng = float(np.mean([L2[P[i], P[i + 1]] for i in range(n - 1)]))
    print("V-TWOLAYER plant: n=%d drift=%d segments=%d plaintext %.4f"
          % (n, j - n, 1 + sum(1 for i in range(1, n) if spath[i] != spath[i - 1]), eng))
    t0 = time.time()
    sc, _ = score_twolayer(C, K, L2, q2=q2)
    print("two-layer DP, true key: %.4f  (%.0f s)" % (sc, time.time() - t0))
    from lane_drift_dp import score_drift
    print("keyskip instrument, true key: %.4f" % score_drift(C, K, L2, supp=1.0 / N))
    scs = []
    for sd in (101, 202, 303):
        Kb = T.TeXStream(sd).stream(3 * n)
        scs.append(score_twolayer(C, Kb, L2, q2=q2)[0])
    mu, sd_ = float(np.mean(scs)), float(np.std(scs))
    print("wrong keys: %s  mean %.4f sd %.4f" % (["%.4f" % x for x in scs], mu, sd_))
    print("separation %+.2f nat = %.0f sigma" % (sc - mu, (sc - mu) / max(sd_, 1e-9)))
    return 0


def nullcy(cnt=8):
    import lane_continuous2 as lc
    import lane_keyspace_batch as KB
    from lane_flags_readjudicate import streams_chain
    L2 = KB.model()
    C = [r for pg in lc.pages_unsolved() for r in pg]
    m = len(C) + 1500
    rs = np.random.default_rng(77)
    seeds = rs.integers(0, 2 ** 32, size=cnt, dtype=np.uint64).astype(np.uint32)
    print("corpus %d runes, key width %d, %d wrong keys" % (len(C), m, cnt))
    scs, t0 = [], time.time()
    for k, sd in enumerate(seeds):
        K = streams_chain(np.array([sd], dtype=np.uint32), m)[0].astype(np.int64)
        sc, _ = score_twolayer(C, K, L2)
        scs.append(sc)
        print("  %2d/%d seed %-11d %.4f   mean %.4f sd %.4f  (%.0f s)"
              % (k + 1, cnt, int(sd), sc, float(np.mean(scs)), float(np.std(scs)), time.time() - t0))
        sys.stdout.flush()
    import json
    json.dump({"count": cnt, "scores": scs, "mean": float(np.mean(scs)), "sd": float(np.std(scs)),
               "seeds": [int(x) for x in seeds]}, open("twolayer_corpus_null.json", "w", encoding="utf-8"),
              indent=1)
    print("saved twolayer_corpus_null.json")
    return 0


def flags(path="gpu_block_py27.json"):
    import json
    import lane_continuous2 as lc
    import lane_keyspace_batch as KB
    from lane_flags_readjudicate import streams_chain
    L2 = KB.model()
    C = [r for pg in lc.pages_unsolved() for r in pg]
    seeds = sorted({f["seed"] for f in json.load(open(path, encoding="utf-8"))["flags"]})
    m = len(C) + 1500
    print("corpus %d runes; %d seeds; key width %d" % (len(C), len(seeds), m))
    res, t0 = [], time.time()
    for k, sd in enumerate(seeds):
        K = streams_chain(np.array([sd], dtype=np.uint32), m)[0].astype(np.int64)
        sc, _ = score_twolayer(C, K, L2)
        res.append({"seed": int(sd), "score": float(sc)})
        if k % 5 == 0 or k == len(seeds) - 1:
            print("  %3d/%d  best %.4f  mean %.4f  (%.0f s)"
                  % (k + 1, len(seeds), max(r["score"] for r in res),
                     float(np.mean([r["score"] for r in res])), time.time() - t0))
            sys.stdout.flush()
    json.dump(res, open("twolayer_py27_flags.json", "w", encoding="utf-8"), indent=1)
    print("saved twolayer_py27_flags.json")
    return 0


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "plant"
    if mode == "plant":
        return plant(int(sys.argv[2]) if len(sys.argv) > 2 else 2000)
    if mode == "nullcy":
        return nullcy(int(sys.argv[2]) if len(sys.argv) > 2 else 8)
    if mode == "flags":
        return flags(sys.argv[2] if len(sys.argv) > 2 else "gpu_block_py27.json")
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
