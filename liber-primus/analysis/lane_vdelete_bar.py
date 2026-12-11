#!/usr/bin/env python3
"""Lane 144 -- the V-DELETE instrument's bar at 2^24: its right tail is not Gaussian, so 5 sigma is not a threshold.

The pdfTeX V-DELETE sweep (`lane_gpu_twooffset.py sweep tex 0 16777216`) reports flags at z > 5 and, in its first
1.2 M seeds, had already produced nine of them -- where a Gaussian null would give about 0.7. That is not a signal,
it is the instrument: the V-DELETE statistic is a maximum over delete patterns, so its right tail is heavier than a
normal's, and a z bar taken from the *bulk* (median +- sd) is the wrong threshold for it. This lane measures the tail
directly and derives the bar the sweep should be judged by.

Method: score `mm` random 2^24-range seeds (uniform over the swept range) with the same kernel, at the same n, then
  * report median, sd and the empirical quantiles at 4, 5, 6, 7 sigma,
  * fit the bar as `median + sd * z_N` where `z_N` is the EVT approximation for N correlated cells,
  * and place a planted-true cell on the same scale, so the margin is in the instrument's own units.

Usage: python3 lane_vdelete_bar.py [nsample] [n]
"""
from __future__ import annotations

import json
import math
import os
import sys
import time

import numpy as np

N = 29
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def main():
    ns = int(sys.argv[1]) if len(sys.argv) > 1 else 200000
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 1200
    import cupy as cp
    import lane_continuous2 as lc
    import lane_keyspace_batch as KB
    from lane_gpu_twooffset import tables, score_gpu, _keys_for, plant
    L2 = KB.model()
    C = [r for pg in lc.pages_unsolved() for r in pg][:n]
    TAB = tables(L2)
    logit = math.log(0.187 / 0.813)
    m = n + 1400
    rng = np.random.default_rng(144)
    seeds = rng.integers(0, 16777216, size=ns, dtype=np.int64)
    t0 = time.time()
    sc = np.empty(ns)
    for i in range(0, ns, 8192):
        s = seeds[i:i + 8192]
        sc[i:i + len(s)] = score_gpu(C, _keys_for("tex", s, m), TAB, logit)
        cp.get_default_memory_pool().free_all_blocks()
    med, sd = float(np.median(sc)), float(np.std(sc))
    print("sampled %d seeds in %.0f s: median %.4f sd %.4f  max %.4f" % (ns, time.time() - t0, med, sd, sc.max()))
    for k in (4, 5, 6, 7):
        z = (sc - med) / sd
        print("  cells above %d sigma (bulk): %d   (Gaussian expectation %.1f)"
              % (k, int((z > k).sum()), ns * 0.5 * math.erfc(k / math.sqrt(2))))
    # empirical quantile at the tail the sweep actually uses
    for q in (0.999, 0.9999, 0.99999, 1.0):
        v = float(np.quantile(sc, q))
        print("  quantile %.5f -> score %.4f  (z %+.2f)" % (q, v, (v - med) / sd))
    # planted-true on the same scale (same construction as `lane_gpu_twooffset.plant`)
    import random
    import lane_vdelete_markov as VD
    from lane_gpu_twooffset import DMAX
    rng2 = random.Random(1)
    P = VD.english_plain(n, rng2)
    truth = 200001
    Kg = _keys_for("tex", np.array([truth], dtype=np.int64), 3 * n)
    K = [int(x) for x in Kg.get()[0]]
    del Kg
    Cg, dropped = [], 0
    for i, p_ in enumerate(P):
        drop = rng2.random() < 0.187
        dropped += 1 if drop else 0
        if not drop:
            Cg.append((p_ + K[i]) % N)
    m2 = len(Cg) + DMAX + 8
    psc = score_gpu(Cg, _keys_for("tex", np.array([truth], dtype=np.int64), m2), TAB, logit)
    zt = (float(psc[0]) - med) / sd
    print("planted-true (seed %d, %d printed, %d dropped): %.4f  z %+.2f  (bar %.2f = median + %.2f sd)"
          % (truth, len(Cg), dropped, float(psc[0]), zt, med + sd * (3.2 + math.log(16777216) / 3.0),
             3.2 + math.log(16777216) / 3.0))
    json.dump({"sample": ns, "n": n, "median": med, "sd": sd, "max": float(sc.max())},
              open("vdelete_bar.json", "w", encoding="utf-8"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
