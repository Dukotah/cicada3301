#!/usr/bin/env python3
"""Lane 110 -- the growth rule, applied to the java clock block's leaders.

Lane 106 killed drand48 and MT `init_genrand` not by their headline z but by re-measuring the null at
each length and watching the leader fall: drand48 +5.31 -> +3.23 -> +0.59 -> +0.51, MT +4.62 -> +4.00 ->
+2.17 -> -0.31.  A clock-seed leader is worth exactly as much as its growth, because a candidate at the
block's extreme is what a null of this size produces anyway: 1 578 240 draws put the expected maximum of
a standard normal at ~5.06, and the java block's leader is +4.90.

This applies the same test to the java block's five flags, with the null re-drawn from the same block at
every length (200 random clock seeds, no reuse across lengths).

Usage: py -3 lane_clock_growth.py [family]
"""
from __future__ import annotations

import json
import os
import random
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lane_continuous2 as lc              # noqa: E402
import lane_keyspace_batch as KB           # noqa: E402
from lane_clock_glibc_drift import _keys   # noqa: E402
from lane_gpu_drift_kernel import score_kernel  # noqa: E402

LENGTHS = (1200, 2400, 4800)
NULL_N = 200


def main(family="java"):
    import cupy as cp
    import lane_clock_glibc_drift as C
    C.FAMILY = family
    globals_fn = C._keys
    d = json.load(open("clock_%s_drift.json" % family, encoding="utf-8"))
    seeds = [f["seed"] for f in d["flags"]][:5]
    print("%s block: null %.4f +- %.4f; leader z %+.2f; flags %d"
          % (family, d["null_median"], d["null_sd"],
             (d["best"] - d["null_median"]) / d["null_sd"], len(d["flags"])))
    L2 = KB.model()
    Cc_all = [r for pg in lc.pages_unsolved() for r in pg]
    lo_min, hi_min = 1325376000, 1420070400
    block = list(range(lo_min, hi_min, 60))
    rng = random.Random(99)
    print("%8s %10s %10s %10s" % ("n", "leader z", "null med", "null sd"))
    table = []
    for n in LENGTHS:
        Cc = Cc_all[:n]
        m = n + 400
        null = rng.sample(block, NULL_N)
        t0 = time.time()
        sc_n = score_kernel(Cc, cp.asarray(globals_fn(np.asarray(null, dtype=np.int64), m)), L2)
        med, sd = float(np.median(sc_n)), float(np.std(sc_n))
        row = []
        for ch in range(0, len(seeds), 5):
            sg = seeds[ch:ch + 5]
            sc = score_kernel(Cc, cp.asarray(globals_fn(np.asarray(sg, dtype=np.int64), m)), L2)
            row.extend([float((x - med) / max(sd, 1e-9)) for x in sc])
        table.append({"n": n, "z": row, "null_median": med, "null_sd": sd})
        print("%8d %10.2f %10.4f %10.4f   seeds %s  (%.0f s)"
              % (n, max(row), med, sd, seeds, time.time() - t0))
        for s, z in zip(seeds, row):
            print("      %-12d z %+6.2f" % (s, z))
        sys.stdout.flush()
        cp.get_default_memory_pool().free_all_blocks()
    json.dump({"family": family, "seeds": seeds, "table": table},
              open("clock_%s_growth.json" % family, "w", encoding="utf-8"), indent=1)
    zs = [max(t["z"]) for t in table]
    grows = all(zs[i + 1] > zs[i] + 1.0 for i in range(len(zs) - 1))
    print("leader z by length: %s -> %s" % (" ".join("%+.2f" % z for z in zs),
                                            "GROWS (a candidate)" if grows else "COLLAPSES (null)"))
    return 0 if not grows else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "java"))
