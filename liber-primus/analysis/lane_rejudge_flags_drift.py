#!/usr/bin/env python3
"""Lane 100 -- the 116 flags from the S=16 sweeps, re-scored by the drift-aware kernel.

`gpu_block_py27.json` holds 114 flags from 117 964 800 py27 seeds, `gpu_v2b_py27.json` holds 2 more from
the restarted run: 116 candidates that the blind instrument could not test.  Lane 96 tested two of them
with the exact drift DP (100 s each); the kernel does all 116 in seconds, so there is no reason to leave
the rest unadjudicated.

Reading rule as always: English at about -2.5, the drift-aware null at about -4.87 (lane 99's first
chunk; the S=16 null of -4.15 belongs to the other instrument and is not comparable).
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lane_continuous2 as lc                    # noqa: E402
import lane_keyspace_batch as KB                 # noqa: E402
from lane_flags_readjudicate import streams_chain  # noqa: E402
from lane_gpu_drift_kernel import score_kernel     # noqa: E402


def main():
    import cupy as cp
    L2 = KB.model()
    C = [r for pg in lc.pages_unsolved() for r in pg]
    n = len(C)
    seeds, scores16 = [], []
    for f in ("gpu_block_py27.json", "gpu_v2b_py27.json"):
        if not os.path.exists(f):
            continue
        d = json.load(open(f, encoding="utf-8"))
        for fl in d.get("flags", []):
            seeds.append(int(fl["seed"]))
            scores16.append(float(fl["score"]))
        b = d.get("best_seed")
        if b is not None and int(b) not in seeds:
            seeds.append(int(b))
            scores16.append(float(d.get("best_score", float("nan"))))
    order = np.argsort(scores16)[::-1]
    seeds = [seeds[i] for i in order]
    scores16 = [scores16[i] for i in order]
    print("%d candidates, best S=16 score %.4f" % (len(seeds), scores16[0]))

    m = n + 1400
    out = []
    B = 32
    for lo in range(0, len(seeds), B):
        chunk = seeds[lo:lo + B]
        Kb = streams_chain(np.array(chunk, dtype=np.uint32), m)
        Kg = cp.asarray(np.asarray(Kb, dtype=np.int8))
        sc = score_kernel(C, Kg, L2)
        for i, sd in enumerate(chunk):
            out.append((float(sc[i]), sd, scores16[lo + i]))
        del Kg
        cp.get_default_memory_pool().free_all_blocks()
        print("   %d/%d  best drift-aware so far %.4f" % (min(lo + B, len(seeds)), len(seeds),
                                                          max(o[0] for o in out)))
        sys.stdout.flush()
    out.sort(reverse=True)
    print("\ntop ten by the drift-aware scorer (English ~ -2.5, drift null ~ -4.87):")
    for s, sd, s16 in out[:10]:
        print("   seed %-10d drift-aware %+7.4f   (S=16 had %+7.4f)" % (sd, s, s16))
    print("\nany candidate above -4.5: %d ; above -3.5: %d"
          % (sum(1 for s, _, _ in out if s > -4.5), sum(1 for s, _, _ in out if s > -3.5)))
    json.dump([{"seed": sd, "drift": s, "s16": s16} for s, sd, s16 in out],
              open("flags_drift_rejudge.json", "w", encoding="utf-8"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
