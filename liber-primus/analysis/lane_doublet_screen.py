#!/usr/bin/env python3
"""Lane 138 -- can the corpus's doublet count screen pad candidates?  No, and the arithmetic says why.

A tempting shortcut: an i.i.d.-uniform key must produce `P(doublet) = 1/29 = 0.0345`, the corpus prints
`86 / 12955 = 0.00664`, therefore no uniform pad can be the key and the whole pad family can be dismissed without
scoring it.  That inference is wrong, and this lane pins down why, because the wrong version is exactly the kind of
"cheap filter" a later audit would reach for.

For `C_i = (P_i + K_i) mod 29` with key increments `dK` and plaintext increments `dP`, a doublet needs
`dK = -dP`, so `P(doublet) = sum_d P(dP=d) P(dK=-d)`.  With `dK` uniform that sum is `1/29` **only if the author did
not filter**.  She did: the census's suppression parameter is `s* = 0.812884`, meaning a proposed doublet is rejected
and the next key rune consumed with that probability, so the printed rate becomes `(1 - s*)/29 = 0.187/29 = 0.00645`
-- which is what the corpus shows, for *any* uniform key, pad or PRNG.  The doublet count therefore measures the
filter, not the key, and carries no information that could separate a pad from a generator.

This lane demonstrates it directly: take a real pad (`DATA/560.13`, 113 MB of uniform bytes), take three PRNG
streams, encrypt a corpus-shaped plaintext under each, apply the strict filter at `s*`, and count doublets.

Usage: python3 lane_doublet_screen.py [reps]
"""
from __future__ import annotations

import sys

import numpy as np

HERE = __import__("os").path.dirname(__import__("os").path.abspath(__file__))
sys.path.insert(0, HERE)

N = 29
SUPP = 0.812884
PAIRS = 12955


def english_like(n, rng):
    """A plaintext stream with the corpus's own symbol distribution (from the solved pages' census)."""
    import lane_keyspace_batch as KB
    L2 = KB.model()                       # L2 gives P(next | prev); use the diagonal as a marginal proxy
    marg = np.asarray(L2, dtype=np.float64).sum(axis=0)
    marg = marg / marg.sum()
    return rng.choice(N, size=n, p=marg)


def encrypt(P, K, supp, rng):
    C, j, prev = [], 0, None
    for p in P:
        while True:
            c = int((p + K[j % len(K)]) % N)
            if prev is not None and c == prev and rng.random() < supp:
                j += 1
                continue
            break
        C.append(c)
        j += 1
        prev = c
    return np.array(C)


def count(C):
    return int((C[1:] == C[:-1]).sum())


def main():
    reps = int(sys.argv[1]) if len(sys.argv) > 1 else 8
    from lane_clock_families import mt_keys, drand48_keys
    rng = np.random.default_rng(138)
    pad = np.frombuffer(open("/tmp/560.13", "rb").read(400000), dtype=np.uint8).astype(np.int64) % N
    P = english_like(PAIRS + 1, rng)
    print("plaintext %d runes; corpus prints 86 doublets in %d pairs (rate 0.006638)" % (len(P), PAIRS))
    print("%-28s %8s %8s %10s" % ("key", "doublets", "rate", "expected"))
    out = {}
    for label, K in (("560.13 pad", pad),
                     ("white random", rng.integers(0, N, size=PAIRS + 400)),
                     ("mt(2013 second)", mt_keys(np.array([1357171691]), PAIRS + 400)[0]),
                     ("drand48(2013)", drand48_keys(np.array([1357171691]), PAIRS + 400)[0])):
        rates, dts = [], []
        for _ in range(reps):
            C = encrypt(P, K, SUPP, rng)
            d = count(C)
            dts.append(d)
            rates.append(d / float(len(C) - 1))
        print("%-28s %8.1f %8.5f %10.5f" % (label, float(np.mean(dts)), float(np.mean(rates)),
                                             (1 - SUPP) / N))
        out[label] = float(np.mean(dts))
    print("\nunfiltered (s=0) control, 560.13 pad:")
    C = encrypt(P[:2000], pad, 0.0, rng)
    print("  %d doublets in %d pairs = %.5f (1/29 = %.5f)" % (count(C), len(C) - 1,
                                                              count(C) / float(len(C) - 1), 1.0 / N))
    return 0


if __name__ == "__main__":
    sys.exit(main())
