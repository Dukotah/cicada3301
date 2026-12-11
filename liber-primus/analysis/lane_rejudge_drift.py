#!/usr/bin/env python3
"""Lane 96 -- re-adjudicate the sweeps' flagged candidates with the drift-aware scorer.

Lane 95 showed the S=16 scorer is blind at book scale under the resample variant, so every candidate
flag has to be re-scored with `lane_drift_dp.score_drift`, whose state is the consumed key index.  A
flag that was noise under S=16 and stays noise under drift is now a *much* stronger negative, because
the drift-aware scorer recovers the truth at -2.52 where S=16 gives -4.97.

Reading rule, as everywhere in this project: English sits at about -2.5, the null at -4.15.  A flag that
jumps by more than ~1 nat/rune is an event; anything that stays put is a candidate that has now been
tested by an instrument with power.

Usage: py -3 lane_rejudge_drift.py 23498553 674628 ...
"""
from __future__ import annotations

import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lane_continuous2 as lc                   # noqa: E402  (repo path setup)
import lane_keyspace_batch as KB                # noqa: E402
from lane_drift_dp import score_drift           # noqa: E402
from lane_flags_readjudicate import streams_chain   # noqa: E402

N = 29
SUPP = 0.812884


def main():
    seeds = [int(x) for x in sys.argv[1:]] or [23498553]
    L2 = KB.model()
    C = [r for pg in lc.pages_unsolved() for r in pg]
    n = len(C)
    print("corpus %d runes; drift-aware scorer; English ~ -2.5, null ~ -4.15" % n)
    Kb = streams_chain(np.array(seeds, dtype=np.uint32), 2 * n)
    for b, sd in enumerate(seeds):
        K = Kb[b]
        sc = score_drift(C, K, L2, supp=SUPP)
        print("  seed %-10d drift-aware score %+8.4f   (S=16 scorer was at null)" % (sd, sc))
        sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
