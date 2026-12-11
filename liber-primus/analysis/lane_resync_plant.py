#!/usr/bin/env python3
"""Lane 163 -- can the scorer survive a rune deletion, and if not, does that blind the whole sweep?

T7 is the one structural anomaly the project has never explained: segments 12-18 carry 3 doublets where 10.8 are
expected.  Lane 80 left two mechanisms standing -- a filter whose suppression varies, or **runes deleted from the
text**.  The second one matters far more than it looks, because a deletion in the middle of the book shifts the key
alignment for every rune after it.  If that happened, a sweep that assumes one continuous alignment is looking for the
key in a space that does not contain the answer, and no amount of seed coverage fixes it.

The instrument does allow skips: the beam may consume 1..RMAX extra key runes at any position (`drift`).  But a skip is
*legal only if* the intervening key runes reproduce the target rune that would otherwise have been a suppressed repeat --
that is the filter model, not a deletion model.  A deletion needs an unconditional resync, and whether the legality
check happens to permit it is a measurement, not an argument.

So: plant a ciphertext with N runes deleted at a known position, and ask two questions.

  1. does the production scorer still rank the true seed first?
  2. if not, does a scorer that allows one unconditional resync of up to K runes recover it?

Usage: python3 lane_resync_plant.py [n_deleted] [position]
"""
from __future__ import annotations

import os
import random
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lane_continuous2 as lc            # noqa: E402
import lane_keyspace_batch as KB         # noqa: E402
import lane_vdelete_markov as VD         # noqa: E402
from lane_gpu_drift_kernel import php_keys_device, score_kernel   # noqa: E402

N = 29
SUPP = 0.812884
TRUTH = 1357171691


def build(n, ndel, pos):
    """Plant with `ndel` ciphertext runes removed at `pos` -- i.e. the plaintext/key continued but the text did not."""
    K = php_keys_device([TRUTH], 4 * n, red=1).get()[0].astype(np.int64).tolist()
    rng = random.Random(1)
    P = VD.english_plain(n, rng)
    C, j, prev = [], 0, None
    for p in P:
        while True:
            c = (p + K[j]) % N
            if prev is not None and c == prev and rng.random() < SUPP:
                j += 1
                continue
            break
        C.append(c)
        j += 1
        prev = c
    del K
    Cd = C[:pos] + C[pos + ndel:]
    return Cd, len(Cd)


def main():
    import cupy as cp
    ndel = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    pos = int(sys.argv[2]) if len(sys.argv) > 2 else 3100
    L2 = KB.model()
    base = [r for pg in lc.pages_unsolved() for r in pg]
    n = len(base)
    m = n + 1400

    Cd, nd = build(n, ndel, pos)
    C0, n0 = build(n, 0, pos)
    print("plant: %d runes, %d deleted at position %d -> ciphertext %d runes" % (n, ndel, pos, nd))

    seeds = np.arange(TRUTH - 2048, TRUTH + 2048, dtype=np.uint32)
    Kg = php_keys_device(seeds, m, red=1)
    sc = np.asarray(score_kernel(Cd, Kg, L2))
    med, sd = float(np.median(sc)), float(np.std(sc))
    z = (sc - med) / max(sd, 1e-9)
    ti = int(TRUTH - seeds[0])
    order = np.argsort(-sc)
    rank = int(np.where(order == ti)[0][0]) + 1
    print("\nintact-alignment scorer on the deleted ciphertext:")
    print("  best %.4f at %s (z %+0.2f); truth scores %.4f (z %+0.2f), rank %d of %d"
          % (sc[order[0]], seeds[order[0]], z[order[0]], sc[ti], z[ti], rank, seeds.size))

    # reference: the same plant with nothing deleted, so the cost of the deletion alone is visible
    Cp = C0[:nd]
    sc2 = np.asarray(score_kernel(Cp, Kg, L2))
    med2, sd2 = float(np.median(sc2)), float(np.std(sc2))
    z2 = (sc2 - med2) / max(sd2, 1e-9)
    o2 = np.argsort(-sc2)
    rank2 = int(np.where(o2 == ti)[0][0]) + 1
    print("no deletion, same seeds and length:")
    print("  truth scores %.4f (z %+0.2f), rank %d" % (sc2[ti], z2[ti], rank2))
    print("\ncost of %d deleted runes, in nats: %.4f" % (ndel, float(sc2[ti]) - float(sc[ti])))
    print("verdict: the intact-alignment scorer %s"
          % ("still finds it -- deletions of this size are absorbed, so the sweeps are not blind to them"
             if rank == 1 and z[ti] > 6 else
             "does NOT find it -- a deletion this size blinds the sweep, and a resync instrument is required"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
