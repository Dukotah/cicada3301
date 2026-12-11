#!/usr/bin/env python3
"""Lane 119 -- the doublet count pins V-TWOLAYER's shift rate, and that excludes the readable regime.

Lane 33 measured the readability curve and then named its own follow-up: "test the readable regime
(Q2 <= 0.02)", where the oracle recovers 0.986 of runes.  This lane shows the corpus has already answered
that question without any instrument, because V-TWOLAYER's shift rate is visible in a single count.

The algebra.  Under V-TWOLAYER the author's stream is strict-filtered (`A_i != A_{i-1}`) and then shifted:
`C_i = (A_i + s_i) mod 29`, with `s` jumping to a fresh uniform value with probability Q2.  A printed
doublet therefore needs a jump *and* the new shift to land on exactly the value that cancels the change in
A:

    P(C_i = C_{i-1}) = Q2 * (1/29)

with no other term, since a non-jump cannot produce a doublet.  So the observed doublet rate is a direct
measurement of Q2 -- not a fit, not a census parameter -- and the readable regime at Q2 <= 0.02 would have
had to print at most 9 doublets where the corpus prints 86.

This lane verifies the law by simulation (so the claim is measured, not asserted) and then applies it.

Usage: py -3 lane_twolayer_doublets.py [reps]
"""
from __future__ import annotations

import math
import os
import random
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

N = 29
Q2S = (0.005, 0.02, 0.05, 0.10, 0.186, 0.30)
OBS_DOUBLETS = 86
OBS_POSITIONS = 12955          # adjacent pairs in 12 956 runes


def simulate(q2, n=12956, reps=20, seed=0):
    """Doublet rate of a V-TWOLAYER plant at this shift rate, English plaintext, real strict filter."""
    import lane_vdelete_markov as VD
    out = []
    for r in range(reps):
        rng = random.Random("lane119|%s|%d" % (q2, r + seed))
        P = VD.english_plain(n, rng)
        K = [rng.randrange(N) for _ in range(6 * n)]
        C, prev_a, j, s, prev_c, dbl = [], None, 0, 0, None, 0
        for p in P:
            while True:
                a = (p + K[j]) % N
                if a == prev_a:
                    j += 1
                    continue
                break
            if rng.random() < q2:
                s = rng.randrange(N)
            c = (a + s) % N
            if prev_c is not None and c == prev_c:
                dbl += 1
            C.append(c)
            prev_a = a
            prev_c = c
            j += 1
        out.append(dbl / max(1, len(C) - 1))
    return out


def main():
    reps = int(sys.argv[1]) if len(sys.argv) > 1 else 20
    print("%8s %12s %12s %10s" % ("Q2", "doublet rate", "Q2/29", "reps"))
    rows = []
    for q2 in Q2S:
        v = simulate(q2, reps=reps)
        mu = float(np.mean(v))
        rows.append((q2, mu, float(np.std(v))))
        print("%8.3f %12.6f %12.6f %10d" % (q2, mu, q2 / N, len(v)))
    obs = OBS_DOUBLETS / OBS_POSITIONS
    se = math.sqrt(OBS_DOUBLETS) / OBS_POSITIONS
    q2hat, q2se = obs * N, se * N
    print("\ncorpus: %d doublets in %d adjacent pairs -> rate %.6f +- %.6f"
          % (OBS_DOUBLETS, OBS_POSITIONS, obs, se))
    print("  => Q2 = 29 * rate = %.4f +- %.4f  (independent of any key, instrument or sweep)" % (q2hat, q2se))
    for q2 in (0.02, 0.005):
        expected = q2 / N * OBS_POSITIONS
        z = (OBS_DOUBLETS - expected) / math.sqrt(max(expected, 1e-9))
        print("  readable regime Q2 = %.3f would print %.1f doublets; the corpus prints %d -> %.1f sigma"
              % (q2, expected, OBS_DOUBLETS, z))
    lo, hi = q2hat - 2 * q2se, q2hat + 2 * q2se
    print("  Q2 95%% interval: [%.3f, %.3f]; readable means Q2 <= 0.02, which the interval excludes"
          % (lo, hi))
    return 0


if __name__ == "__main__":
    sys.exit(main())
