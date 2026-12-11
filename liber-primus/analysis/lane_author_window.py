#!/usr/bin/env python3
"""Lane 132 -- the build-session window, swept at one-second granularity: every seed the author's clock held.

Lane 131 fed the eight timestamps that survived in the artefacts -- the instants of individual file writes.  But a
generator seeded by `time(NULL)` does not care which file was being written; it cares about *any* second during the
session.  Lane 130 recovered the session boundaries from the artefact's own metadata, and they are narrow: the
signing session runs 00:08:11-00:08:57 UTC on 2013-01-03, the build session 01:23:42-01:25:10.  Between and around
them lies a window of at most a few thousand seconds -- the entire span in which the author's clock could have been
read while she assembled this ISO.

This lane sweeps that window **exhaustively, one seed per second**, across six generator families with the project's
standing conventions (glibc TYPE_3 % 29, CPython `int(random()*29)`, java `nextInt(29)`, MT19937 `init_genrand` % 29,
`lrand48` % 29, SHA-256 counter). It is the first sweep in this project whose seed space is *justified by an artefact*
rather than by an assumption about when the author was at her desk.

Keys are generated on the host with the existing vectorised reference kernels (they are already parity-gated against
C / the stdlib) and scored by the CUDA drift kernel, so the whole window costs minutes rather than hours. The null is
the run's own distribution: 4800 independent cells per family, so a "hit" has to clear the maximum of 4800 draws.

Usage: python3 lane_author_window.py [lo] [hi] [n] [chunk]
"""
from __future__ import annotations

import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

N = 29
SUPP = 0.812884
LO, HI = 1357171600, 1357176400   # 2013-01-03T00:06:40Z .. 01:26:40Z


def main():
    lo = int(sys.argv[1]) if len(sys.argv) > 1 else LO
    hi = int(sys.argv[2]) if len(sys.argv) > 2 else HI
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 3000
    chunk = int(sys.argv[4]) if len(sys.argv) > 4 else 2048
    need = n + 1400
    import cupy as cp
    import lane_keyspace_batch as KB
    import lane_continuous2 as lc
    from lane_gpu_drift_kernel import score_kernel
    from lane_clock_families import drand48_keys, mt_keys, sha256_keys
    from lane_clock_glibc_drift import glibc_raws_vec, java_raws_vec
    from lane_flags_readjudicate import streams_chain

    def glibc(s, m):
        return (glibc_raws_vec(s, m) % N).astype(np.int8)

    def java(s, m):
        return (java_raws_vec(s, m) % N).astype(np.int8)

    def cpyth(s, m):
        return streams_chain(np.asarray(s, dtype=np.uint32), m).astype(np.int8)

    fams = [("glibc", glibc), ("cpyth", cpyth), ("java", java), ("mt", mt_keys),
            ("drand48", drand48_keys), ("sha256", sha256_keys)]
    L2 = KB.model()
    C = [r for pg in lc.pages_unsolved() for r in pg][:n]
    seeds_all = np.arange(lo, hi, dtype=np.int64)
    print("window %d..%d  (%d seconds)  n=%d  key width %d" % (lo, hi, seeds_all.size, n, need))
    out = {}
    for fam, gen in fams:
        t0 = time.time()
        scs = np.empty(seeds_all.size, dtype=np.float64)
        for i in range(0, seeds_all.size, chunk):
            s = seeds_all[i:i + chunk]
            Kg = cp.asarray(gen(s, need))
            scs[i:i + len(s)] = score_kernel(C, Kg, L2, supp=SUPP)
            del Kg
            cp.get_default_memory_pool().free_all_blocks()
        med, sd = float(np.median(scs)), float(np.std(scs))
        j = int(np.argmax(scs))
        z = (scs - med) / max(sd, 1e-9)
        nflag = int((z > 5).sum())
        # extreme-value bar for 4800 correlated cells: the same rule the pad scans use
        bar = 3.2 + np.log(seeds_all.size) / 3.0
        print("%-8s median %8.4f sd %6.4f  best %.4f at %d (z %+5.2f, bar %.2f)  cells>5: %d  >%.1f: %d  (%.0f s)"
              % (fam, med, sd, scs[j], int(seeds_all[j]), z[j], bar, nflag, bar, int((z > bar).sum()),
                 time.time() - t0))
        sys.stdout.flush()
        out[fam] = {"median": med, "sd": sd, "best_score": float(scs[j]), "best_seed": int(seeds_all[j]),
                    "best_z": float(z[j]), "bar": float(bar), "cells_gt5": nflag,
                    "cells_gt_bar": int((z > bar).sum())}
    json.dump({"lo": lo, "hi": hi, "n": n, "need": need, "families": out},
              open("author_window.json", "w", encoding="utf-8"), indent=1)
    print("wrote author_window.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
