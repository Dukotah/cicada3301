#!/usr/bin/env python3
"""Lane 228b -- the doublet census kills the block-linear (Hill) class at *every* key.

The argument has no key in it.  For a fixed 5x5 matrix over F_29 acting on
non-overlapping blocks, each output symbol is a linear combination of the five input
symbols, and two adjacent output symbols differ by a non-zero linear functional of the
same block (lane 228 checks that every row difference of the page-16 matrix has full
support 5, and a sparse row difference does not help either: a single-coordinate
functional is uniform too).  So P(c_i = c_i+1) is 1/29 for any plaintext whose 5-blocks
are not degenerate, i.e. about 446 doublets in 12 901 pairs.  K-STAT-24 measures 86.

The caveat that has to be measured rather than asserted is the plaintext: a real language
is not an iid 29-symbol source, so the expected count under Hill must be taken from the
rig's own readable reference, not from 1/29.  This lane encrypts KJV-in-runes (the same
readable baseline the scorer is calibrated on) at the corpus length with random
invertible matrices and counts the result, so the class is excluded by measurement.

Usage: python3 analysis/lane_228b_hill_doublets.py [--keys 200]
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

import lp.gematria as gp  # noqa: E402

N = gp.N
LP = os.path.dirname(HERE)


def kjv_runes(length):
    """KJV English transliterated into runes, the rig's readable baseline."""
    kjv = open(os.path.join(LP, "data", "kjv.txt"), encoding="utf-8",
               errors="ignore").read()
    trans = {t: k for k, (_i, _r, t, _p) in enumerate(gp.GEMATRIA)}
    idx, i = [], 0
    while i < len(kjv) and len(idx) < length:
        for L in (2, 1):
            piece = kjv[i:i + L].upper()
            if piece in trans:
                idx.append(trans[piece])
                i += L
                break
        else:
            i += 1
    return np.asarray(idx, dtype=np.int64)


def det_mod(m, p=N):
    a = [[int(x) % p for x in row] for row in m]
    n = len(a)
    det = 1
    for i in range(n):
        piv = next((r for r in range(i, n) if a[r][i]), None)
        if piv is None:
            return 0
        if piv != i:
            a[i], a[piv] = a[piv], a[i]
            det = (-det) % p
        det = det * a[i][i] % p
        inv = pow(a[i][i], p - 2, p)
        for r in range(i + 1, n):
            f = a[r][i] * inv % p
            if f:
                for c in range(i, n):
                    a[r][c] = (a[r][c] - f * a[i][c]) % p
    return det % p


def rand_invertible(rng):
    while True:
        k = rng.integers(0, N, size=(5, 5))
        if det_mod(k.tolist()):
            return k


def doublets(a):
    return int(np.count_nonzero(a[1:] == a[:-1]))


def encrypt(p, k):
    nb = p.size // 5
    blocks = p[:5 * nb].reshape(nb, 5)
    return ((blocks @ k) % N).ravel()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--keys", type=int, default=200)
    ap.add_argument("--length", type=int, default=12956)
    ap.add_argument("--json", default="analysis/lane_228b.json")
    args = ap.parse_args()

    p = kjv_runes(args.length)
    print("plaintext: KJV-in-runes, %d runes, %d doublets (%.3f%%)"
          % (p.size, doublets(p), 100.0 * doublets(p) / (p.size - 1)))

    rng = np.random.default_rng(228)
    counts = []
    for _ in range(args.keys):
        c = encrypt(p, rand_invertible(rng))
        counts.append(doublets(c))
    counts = np.array(counts)
    print("Hill ciphertext doublets over %d random invertible keys: mean %.1f sd %.1f "
          "min %d max %d" % (counts.size, counts.mean(), counts.std(ddof=1),
                             counts.min(), counts.max()))
    obs = 86
    z = (obs - counts.mean()) / counts.std(ddof=1)
    print("observed LP2 doublets %d -> z = %.1f against the Hill null" % (obs, z))
    print("probability a random Hill key lands at or below 86: %.3g"
          % float((counts <= obs).mean()))

    # the same census on the page-16 matrix itself, for the record
    sq = [[434, 1311, 312, 278, 966], [204, 812, 934, 280, 1071],
          [626, 620, 809, 620, 626], [1071, 280, 934, 812, 204],
          [966, 278, 312, 1311, 434]]
    m = np.array([[x % N for x in row] for row in sq])
    csq = encrypt(p, m)
    print("page-16 matrix on the same plaintext: %d doublets" % doublets(csq))

    out = {"plaintext_runes": int(p.size), "plaintext_doublets": doublets(p),
           "hill_keys": int(counts.size), "hill_doublets_mean": float(counts.mean()),
           "hill_doublets_sd": float(counts.std(ddof=1)),
           "hill_doublets_min": int(counts.min()), "hill_doublets_max": int(counts.max()),
           "observed_doublets": obs, "z": float(z),
           "p_hill_le_obs": float((counts <= obs).mean()),
           "page16_key_doublets": doublets(csq)}
    with open(args.json, "w") as f:
        json.dump(out, f, indent=1)
    print("wrote", args.json)


if __name__ == "__main__":
    main()
