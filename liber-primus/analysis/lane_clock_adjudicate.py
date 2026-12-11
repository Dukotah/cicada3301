#!/usr/bin/env python3
"""Lane 106 -- adjudicate the one candidate above z = 5.0 in the clock block.

`drand48` over the 2012-2015 minute block gives seed 1350826200 at -4.5602, z = +5.17 against a null of
-4.8541 +- 0.0568 -- the only exceedance above 5.0 in six families (expected 0.46 by a Gaussian tail, so
not surprising in itself), and `mt` gives -4.5890, z = +4.63.

The project's pre-registered rule for a candidate is that a true key **gains** with the amount of
ciphertext while a fluctuation decays as 1/sqrt(n): HIT only if z grows by more than 1.0 per doubling.
So the test is not the value at n = 1200, it is the slope.  The null is re-measured at every length with
the same instrument, because the drift kernel's null is length dependent and must not be borrowed across
lengths.

Usage: py -3 lane_clock_adjudicate.py [family:seed ...]
"""
from __future__ import annotations

import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lane_continuous2 as lc                              # noqa: E402
import lane_keyspace_batch as KB                           # noqa: E402
import lane_clock_families as CF                           # noqa: E402
from lane_clock_glibc_drift import _keys as glibc_keys     # noqa: E402
from lane_gpu_drift_kernel import score_kernel             # noqa: E402

N = 29
LO, HI = 1325376000, 1420070400


def keygen(fam):
    if fam == "glibc":
        return lambda seeds, n: glibc_keys(seeds, n)
    if fam == "cpyth":
        from lane_flags_readjudicate import streams_chain
        return lambda seeds, n: streams_chain(np.asarray(seeds, dtype=np.uint32), n).astype(np.int8)
    return CF.FAMILIES[fam]


def main():
    import cupy as cp
    L2 = KB.model()
    cases = sys.argv[1:] or ["drand48:1350826200", "mt:1358577660"]
    lens = (1200, 2400, 4800, 9600)
    rng = np.random.default_rng(3301)
    for case in cases:
        fam, seed = case.split(":")
        seed = int(seed)
        gen = keygen(fam)
        print("\n%s seed %d" % (fam, seed))
        print("   %-7s %-10s %-20s %-8s %s" % ("n", "score", "null (median +- sd)", "z", "growth"))
        prev = None
        for n in lens:
            C = [r for pg in lc.pages_unsolved() for r in pg][:n]
            m = n + 400
            nadj = 1500
            nullseeds = rng.integers(LO, HI, nadj)
            sc = []
            B = 500
            for lo in range(0, nadj, B):
                Kg = cp.asarray(gen(nullseeds[lo:lo + B], m))
                sc.extend(score_kernel(C, Kg, L2).tolist())
                del Kg
                cp.get_default_memory_pool().free_all_blocks()
            med, sd = float(np.median(sc)), float(np.std(sc))
            Kg = cp.asarray(gen(np.array([seed]), m))
            s0 = float(score_kernel(C, Kg, L2)[0])
            del Kg
            cp.get_default_memory_pool().free_all_blocks()
            z = (s0 - med) / max(sd, 1e-9)
            g = "" if prev is None else "%+0.2f" % (z - prev)
            print("   %-7d %-10.4f %-20s %+6.2f   %s" % (n, s0, "%.4f +- %.4f" % (med, sd), z, g))
            sys.stdout.flush()
            prev = z
    return 0


if __name__ == "__main__":
    sys.exit(main())
