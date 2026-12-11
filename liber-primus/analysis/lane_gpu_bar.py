#!/usr/bin/env python3
"""Lane 78 -- the null maximum of the DP scorer, measured on the GPU instead of six starved cores.

Lane 75 extrapolated the scorer's null tail from exceedances logged during a
2**32 sweep and predicted, for a null sweep of 2**24 random keys, a maximum of
7.0 (median 7.2, 95 % up to 8.1).  That prediction is the falsifier of the EVT
bar, and nothing else in the plan depends on it being right -- so it should be
measured, not argued.

Six CPU workers were computing exactly this and were hours out at ~30 % of a
core each.  The GPU port does the same DP at ~31 000 candidates/s, so the answer
costs about ten GPU-minutes.  This lane runs 2**25 random keys, reports the
running maximum at the 2**24 prefix (the multiplicity lane 75 and lane 73 use)
and at 2**25, plus the exceedance count above z = 6 so the tail fit can be
repeated with more data.

Reading rule: this lane produces a bar, not a verdict.  Agreement with lane 75's
7.0-8.1 means the exponential tail stands and every sweep's bar is the EVT
number at its own multiplicity; disagreement means the tail needs a GPD with
xi > 0.

Usage (WSL, GPU free):
  python3 lane_gpu_bar.py [--bits 25] [--seed 7] [--chunk 262144]
"""
from __future__ import annotations

import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_keyspace_batch as KB        # noqa: E402
import lane_gpu_scorer as G             # noqa: E402

N = KB.N
S = KB.S


def main():
    bits = 25
    seed = 7
    chunk = 262144
    if "--bits" in sys.argv:
        bits = int(sys.argv[sys.argv.index("--bits") + 1])
    if "--seed" in sys.argv:
        seed = int(sys.argv[sys.argv.index("--seed") + 1])
    if "--chunk" in sys.argv:
        chunk = int(sys.argv[sys.argv.index("--chunk") + 1])

    import cupy as cp

    L2 = KB.model()
    n = 240
    seq = [r for pg in KB.lc.pages_unsolved() for r in pg][:n]

    rng = np.random.default_rng(seed)
    Kb0 = rng.integers(0, N, size=(256, n + S + 2), dtype=np.int64)
    sc0 = G.score_gpu(seq, Kb0, L2, cp)
    mu, sd = float(np.mean(sc0)), float(np.std(sc0))
    print("null from 256 keys: %+.4f +- %.4f  (n=%d)" % (mu, sd, n), flush=True)

    total = 1 << bits
    best = (-1e9, 0.0)
    marks = {}
    above6 = 0
    zs = []
    t0 = time.time()
    done = 0
    while done < total:
        take = min(chunk, total - done)
        Kb = rng.integers(0, N, size=(take, n + S + 2), dtype=np.int64)
        sc = G.score_gpu(seq, Kb, L2, cp)
        scn = cp.asnumpy(sc)
        j = int(np.argmax(scn))
        if float(scn[j]) > best[0]:
            best = (float(scn[j]), (float(scn[j]) - mu) / sd)
        z = (scn - mu) / sd
        above6 += int(np.sum(z > 6.0))
        zs.extend(float(v) for v in z if v > 5.0)
        done += take
        for b in (24, bits):
            if done >= (1 << b) and b not in marks:
                marks[b] = (best[1], above6)
        if done % (chunk * 8) == 0 or done == total:
            el = time.time() - t0
            print("  %12d/%d  %.0f/s  max z %+.3f  above6 %d  (%.0f s)"
                  % (done, total, done / el, best[1], above6, el), flush=True)

    print()
    print("scanned %d random keys in %.0f s" % (total, time.time() - t0))
    for b in sorted(marks):
        mz, k = marks[b]
        print("  max over 2**%d: z %+.3f   exceedances z>6: %d" % (b, mz, k))
    zs.sort(reverse=True)
    print("  exceedances z>5: %d, largest: %s" % (len(zs), ", ".join("%.2f" % v for v in zs[:10])))
    if above6:
        rate = above6 / total
        print()
        print("tail fit at u=6: rate %.3e (1 in %.1e)" % (rate, 1.0 / rate))
        for b in (24, 28, 32):
            expected = rate * (1 << b)
            print("  predicted exceedances at 2**%d: %.1f" % (b, expected))
    # explicit comparison with the two models lane 75 wrote down
    gauss24 = 5.29
    print()
    print("lane 75 predicted max at 2**24: 7.0 (median 7.2, 95%% 8.1); Gaussian bar %.2f" % gauss24)
    if 24 in marks:
        mz = marks[24][0]
        verdict = "CONFIRMS" if 6.8 <= mz <= 8.6 else "REFUTES"
        print("measured at 2**24: %+.3f -> %s the exponential tail" % (mz, verdict))
        if verdict == "REFUTES":
            print("  a measured max above 8.6 means the tail is heavier than exponential (GPD xi>0);")
            print("  below 6.8 means the 48 flags in the py27 sweep were not tail samples at all.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
