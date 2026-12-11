#!/usr/bin/env python3
"""Lane 97 -- the drift-aware scorer in beam form, which is what a sweep can afford.

`lane_drift_dp.py` proved the truth is recoverable at book scale once the consumed key index is the
state (n = 12 956, drift 359 -> -2.5184).  But the exact DP carries a (span x 29) state per candidate,
and at book scale that is ~3e8 operations per candidate -- about 1 candidate per second.  A sweep is
impossible in that form.

The beam keeps only the W best (cursor, previous-plaintext) states.  The question this lane answers with
measurements, not hope: how small can W be before the true key stops being recovered, and how much does a
cheap W cost per candidate?

Transitions are the exact ones from lane 95: at position i with cursor j, a refusal count r >= 0 emits
p = C[i] - K[j+r], moves to cursor j+r+1, and r >= 1 is legal only where the refused attempts really did
reproduce the previous ciphertext:

    K[j+t] == C[i-1] - p      for t = 0..r-1

Usage: py -3 lane_beam_drift.py plant [n] [supp]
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

import lane_keyspace_batch as KB     # noqa: E402
import lane_vdelete_markov as VD     # noqa: E402

N = 29
NEG = -1e18
RMAX = 3


def score_beam(C, K, L2, supp=0.812884, W=8, rmax=RMAX):
    """Beam over (cursor, previous plaintext).  Returns the best score per rune."""
    K = np.asarray(K, dtype=np.int64)
    C = np.asarray(C, dtype=np.int64)
    n = len(C)
    logs = math.log(supp)
    lognf = math.log(max(1e-12, 1.0 - supp))
    L2T = np.ascontiguousarray(L2.T)
    cur = np.array([1], dtype=np.int64)          # K[0] consumed by position 0
    pp = np.array([(C[0] - K[0]) % N], dtype=np.int64)
    val = np.zeros(1)
    for i in range(1, n):
        same = (C[i] == C[i - 1])
        nc, np_, nv = [], [], []
        for r in range(rmax + 1):
            j = cur + r
            ok = j < len(K)
            if not ok.any():
                continue
            jj = np.clip(j, 0, len(K) - 1)
            p_new = (C[i] - K[jj]) % N
            legal = ok.copy()
            if r:
                target = (C[i - 1] - p_new) % N
                for t in range(r):
                    jt = np.clip(cur + t, 0, len(K) - 1)
                    legal &= (K[jt] == target)
            if not legal.any():
                continue
            gain = L2T[p_new][np.arange(len(cur)), pp] + r * logs + (lognf if (r == 0 and same) else 0.0)
            nc.append(jj + 1)
            np_.append(p_new)
            nv.append(val + gain)
        if not nc:
            return NEG / n
        c2 = np.concatenate(nc)
        p2 = np.concatenate(np_)
        v2 = np.concatenate(nv)
        # collapse duplicates by (cursor, plaintext), then keep the best W
        key = c2 * N + p2
        order = np.lexsort((-v2, key))
        k_s = key[order]
        first = np.ones(len(k_s), dtype=bool)
        first[1:] = k_s[1:] != k_s[:-1]
        idx = order[first]
        if len(idx) > W:
            idx = idx[np.argsort(-v2[idx])[:W]]
        cur, pp, val = c2[idx], p2[idx], v2[idx]
    return float(val.max()) / n


def plant(n=12956, supp=0.812884):
    import lane_tex_rng as T
    from lane_drift_dp import score_drift
    L2 = KB.model()
    rng = random.Random(1)
    P = VD.english_plain(n, rng)
    K = T.TeXStream(777).stream(3 * n)
    C, j, prev, ref = [], 0, None, 0
    for p in P:
        while True:
            c = (p + K[j]) % N
            if prev is not None and c == prev and rng.random() < supp:
                j += 1
                ref += 1
                continue
            break
        C.append(c)
        j += 1
        prev = c
    eng = float(np.mean([L2[P[i], P[i + 1]] for i in range(n - 1)]))
    print("plant n=%d supp=%.3f refusals=%d drift=%d plaintext=%.4f" % (n, supp, ref, j - n, eng))
    print("%-6s %-10s %-10s %s" % ("W", "score", "seconds", "candidates/s if this were the sweep"))
    for W in (1, 2, 4, 8, 16, 32):
        t0 = time.time()
        s = score_beam(C, K, L2, supp=supp, W=W)
        dt = time.time() - t0
        print("%-6d %-10.4f %-10.2f %d" % (W, s, dt, int(1.0 / max(dt, 1e-9))))
    t0 = time.time()
    ex = score_drift(C, K, L2, supp=supp)
    print("exact DP %.4f in %.1f s (reference)" % (ex, time.time() - t0))
    # wrong keys at the chosen W, to state the false-key band
    for W in (8,):
        scs = [score_beam(C, T.TeXStream(sd).stream(3 * n), L2, supp=supp, W=W) for sd in (1, 2)]
        print("wrong keys at W=%d: %s" % (W, ["%.4f" % x for x in scs]))
    return 0


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "plant"
    if mode == "plant":
        n = int(sys.argv[2]) if len(sys.argv) > 2 else 12956
        supp = float(sys.argv[3]) if len(sys.argv) > 3 else 0.812884
        return plant(n, supp)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
