#!/usr/bin/env python3
"""Lane 92 -- the bar measured on the same kind of key the sweep searches.

Lane 91 recorded two conservative defects in the running harness: the key matrix
was filled only for the first `n` columns (so the `n .. n+S` drift window was
zeros while the null matrix was fully random), and the null was iid while the
candidates are MT streams -- and lane 78 measured that a stream's exceedance rate
above z = 6 is half the iid rate. Fixing the harness needs a null and a bar of the
right kind, so this lane measures them on **py27 streams** rather than on iid keys.

What it produces:
  * the stream null (mean +- sd at n = 240), to be used inside the harness;
  * exceedance rates above z = 4, 4.5, 5, 5.5, 6 on streams;
  * an exponential-tail fit and the implied bar at 2**24, 2**28 and 2**32,
    for direct comparison with the iid numbers from lane 86 (max z at 2**24 =
    +6.689, rate above 5 = 1.264e-05, bar at 2**32 = 7.75).

Usage (WSL, GPU free): python3 lane_gpu_v2_bar_streams.py [--bits 24]
"""
from __future__ import annotations

import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lane_keyspace_batch as KB          # noqa: E402
import lane_gpu_py27 as PY27              # noqa: E402
from lane_gpu_v2 import score_gpu_v2      # noqa: E402

N = KB.N
S = 16
LEVELS = (4.0, 4.5, 5.0, 5.5, 6.0)


def main():
    bits, chunk = 24, 131072
    if "--bits" in sys.argv:
        bits = int(sys.argv[sys.argv.index("--bits") + 1])
    if "--chunk" in sys.argv:
        chunk = int(sys.argv[sys.argv.index("--chunk") + 1])
    import cupy as cp

    L2 = KB.model()
    seq = [r for pg in KB.lc.pages_unsolved() for r in pg][:240]
    width = 240 + S + 2

    rng = np.random.default_rng(7)
    # null from 256 random SEEDS -- the same generator the sweep walks
    seed0 = rng.integers(0, 2 ** 32, size=256, dtype=np.int64).astype(np.uint32)
    Kb0 = cp.asnumpy(PY27.streams_cp(seed0, width, cp)).astype(np.int64)
    sc0 = score_gpu_v2(seq, Kb0, L2, S=S, cp=cp)
    mu, sd = float(sc0.mean()), float(sc0.std())
    print("stream null (256 seeds, full width %d): %+.4f +- %.4f" % (width, mu, sd), flush=True)

    total = 1 << bits
    done = 0
    best = -1e9
    above = {l: 0 for l in LEVELS}
    t0 = time.time()
    while done < total:
        take = min(chunk, total - done)
        seeds = rng.integers(0, 2 ** 32, size=take, dtype=np.int64).astype(np.uint32)
        Kb = cp.asnumpy(PY27.streams_cp(seeds, width, cp)).astype(np.int64)
        sc = score_gpu_v2(seq, Kb, L2, S=S, cp=cp)
        z = (sc - mu) / sd
        best = max(best, float(sc.max()))
        for l in LEVELS:
            above[l] += int(np.sum(z > l))
        done += take
        if done % (chunk * 16) == 0 or done == total:
            print("  %9d/%d  %.0f/s  max z %+.3f  above5 %d  (%.0f s)"
                  % (done, total, done / (time.time() - t0), (best - mu) / sd,
                     above[5.0], time.time() - t0), flush=True)

    print("\nscanned %d py27 streams in %.0f s; max score %+.4f -> z %+.3f"
          % (total, time.time() - t0, best, (best - mu) / sd))
    for l in LEVELS:
        print("  exceedances z > %.1f: %7d  (rate %.3e)" % (l, above[l], above[l] / total))
    if above[5.0] and above[6.0]:
        beta = 1.0 / math.log(above[5.0] / above[6.0])
        rate5 = above[5.0] / total
        print("\n  exponential tail: rate(5) = %.3e, beta = %.3f" % (rate5, beta))
        print("  %-6s %10s %14s" % ("bits", "bar", "expected>5"))
        for b in (24, 28, 32):
            exp_n = rate5 * (1 << b)
            print("  2**%-3d %10.2f %14.0f" % (b, 5.0 + beta * math.log(exp_n), exp_n))
        print("\n  iid reference (lane 86): max z at 2**24 = +6.689, rate(5) = 1.264e-05,")
        print("  beta 0.252, bar at 2**32 = 7.75.")
    else:
        print("\n  too few exceedances above 6 to fit a tail at this multiplicity --")
        print("  the harness should then use a Gaussian bar as a placeholder and refit later.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
