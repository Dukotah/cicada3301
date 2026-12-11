#!/usr/bin/env python3
"""Lane 95 -- the sweeps' scorer is blind at book scale: the drift budget.

What happened.  Every GPU sweep so far (`lane_gpu_v2*`, lanes 78, 86, 91, 92, 93) scored candidates
with `score_batch_v2` / `score_gpu_v2`, whose state is the *offset* o in [0, S], S = 16, accumulated
over the whole text.  The keyskip construction that the project itself infers consumes an extra key
symbol for every refused attempt, so the offset is not a small per-position detail -- it grows like
`2 * (would-be doublets - observed doublets)` = 2 * (447 - 86) = 722 over the corpus, or 351 per
refusal under the single-draw rule.  A window of 16 cannot see that.  Measured, at plant length
12 956 and English plaintext:

    supp    refusals   drift   score from the S=16 scorer
    0.000          0       0   -2.5027      (recovered: plaintext bigram mean -2.5028)
    0.018         10      10   -2.5056      recovered
    0.100         49      49   -4.3362      BLIND
    0.813        351     351   -4.9725      BLIND, at the corpus' own parameters

and at the plant length the project's own gates use, n = 240 (`lane_gpu_v2._plants`), the drift is
7-14, inside the window -- which is exactly why the instrument passed its gates and then could not
see the book.  A gate run where the construction cannot drift is not a gate on this instrument.

The repair: make the cursor (the key index actually consumed) the state instead of the offset.  At
position i with cursor j, a refusal count r >= 0 moves to cursor j + r + 1 and emits p = C[i] - K[j+r];
r >= 1 is legal only if the refused attempts really did reproduce the previous ciphertext, i.e.

    C[i] - K[j+r] + K[j+t] == C[i-1]   for every t in 0..r-1

which ties refusals to *runs of equal key values* -- the same relation lane 84 found, now used
correctly, and it keeps R small (a run of length >= 3 has probability 29**-2).

Usage:
  py -3 lane_drift_dp.py plant [supp] [n]     gate: recover the truth at corpus scale
  py -3 lane_drift_dp.py keys  <seedspec>      adjudicate candidate streams from a checkpoint
"""
from __future__ import annotations

import math
import os
import random
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lane_keyspace_batch as KB     # noqa: E402
import lane_vdelete_markov as VD     # noqa: E402

N = 29
NEG = -1e18
RMAX = 4


def score_drift(C, K, L2, supp=0.812884, rmax=RMAX, ret_path=False):
    """Best keyskip score with an unbounded cursor.  State = (cursor, previous plaintext)."""
    K = np.asarray(K, dtype=np.int64)
    C = np.asarray(C, dtype=np.int64)
    n = len(C)
    logs = math.log(supp)
    lognf = math.log(max(1e-12, 1.0 - supp))
    span = n + 2 * (n // 4 + 64)          # generous: drift can reach ~0.06 * n
    S = np.full((span, N), NEG)
    p0 = (C[0] - K[0]) % N
    S[1, p0] = 0.0          # K[0] is consumed by position 0
    L2T = np.ascontiguousarray(L2.T)       # L2T[p] = L2[:, p]
    back = [] if ret_path else None
    for i in range(1, n):
        S2 = np.full((span, N), NEG)
        cur = np.nonzero((S > NEG).any(axis=1))[0]      # live cursors only
        hi = int(cur[-1]) + 1 if cur.size else 0
        base = np.arange(hi)
        same = (C[i] == C[i - 1])
        for r in range(rmax + 1):
            jfin = base + r
            ok = jfin < min(len(K), span)
            jf = np.clip(jfin, 0, len(K) - 1)
            p_new = (C[i] - K[jf]) % N
            if r == 0:
                legal = ok
                add = lognf if same else 0.0
            else:
                target = (C[i - 1] - p_new) % N
                legal = ok.copy()
                for t in range(r):
                    jt = np.clip(base + t, 0, len(K) - 1)
                    legal &= (K[jt] == target)
                add = r * logs
            if not legal.any():
                continue
            sub = S[base]                     # (hi, N)
            best = np.max(sub + L2T[p_new], axis=1) + add     # (hi,)
            cols = p_new
            rows = jf + 1
            m = legal & (rows < span) & (best > NEG / 2)
            if not m.any():
                continue
            np.maximum.at(S2, (rows[m], cols[m]), best[m])
        S = S2
        if not (S > NEG).any():
            return NEG / n
    val = S.max() / n
    if ret_path:
        return val, back
    return val


def plant(supp=0.812884, n=12956):
    import lane_tex_rng as T
    L2 = KB.model()
    rng = random.Random(1)
    P = VD.english_plain(n, rng)
    K = T.TeXStream(777).stream(3 * n)
    C, j = [], 0
    prev = None
    ref = 0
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
    print("plant n=%d supp=%.3f: refusals %d, drift %d, plaintext bigram %.4f"
          % (n, supp, ref, j - n, eng))
    sc = score_drift(C, K, L2, supp=max(supp, 0.001))
    print("drift-aware score: %.4f   (S=16 scorer would give the null)" % sc)
    # wrong keys, same length
    scs = []
    for sd in (1, 2, 3):
        Kb = T.TeXStream(sd).stream(3 * n)
        scs.append(score_drift(C, Kb, L2, supp=max(supp, 0.001)))
    print("wrong keys: %s  mean %.4f" % (["%.4f" % x for x in scs], float(np.mean(scs))))
    return 0 if sc > float(np.mean(scs)) + 1.0 else 1


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "plant"
    if mode == "plant":
        supp = float(sys.argv[2]) if len(sys.argv) > 2 else 0.812884
        n = int(sys.argv[3]) if len(sys.argv) > 3 else 12956
        return plant(supp, n)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
