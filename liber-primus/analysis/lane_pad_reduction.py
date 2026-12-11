#!/usr/bin/env python3
"""Lane 134 -- the reduction from bytes to Z29 was an assumption in every pad lane. Test the other one.

Every pad lane since 122 turned a file into a key stream with `byte % 29`.  That is one of two reductions a
programmer actually writes.  The other is the *scaling* one, `floor(byte * 29 / 256)` -- the same shape as
`java.util.Random.nextInt(29)`, as C's `rand() * 29 / RAND_MAX`, and as PHP's `RAND_RANGE`; it is what you write
when what you want is a uniform draw in 0..28 rather than "the byte, folded".

The two are not equivalent, and they are not even close: `% 29` gives residues 0..23 nine byte values and 24..28
eight, while `* 29 >> 8` partitions 0..255 into 29 nearly equal bins of 8 or 9.  A key stream produced by one
reduction is a *different stream* from the other on the same bytes. If the author wrote a converter, this is the
line she wrote, and no lane in this project has ever tried it.

Files: the strongest pads of the family (the two `DATA/` pads the author addressed by offset, the official 761.mp3
at its audio start, its 2014 sibling, and `tmp/folly`), each judged against 12 offsets of itself at the same
`len(K)` (lane 128's method) under both reductions.

Usage: python3 lane_pad_reduction.py [n] [nnull]
"""
from __future__ import annotations

import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

N = 29
SUPP = 0.812884
TMP = "/mnt/c/Users/Admin/AppData/Local/Temp"
FILES = [
    ("DATA/_560.00", os.path.join(TMP, "DATA__560.00"), 0),
    ("DATA/560.17", os.path.join(TMP, "DATA_560.17"), 0),
    ("560.13", "/tmp/560.13", 0),
    ("761.mp3", os.path.join(TMP, "761.mp3"), 206),
    ("interconnected.mp3", os.path.join(TMP, "interconnected.mp3"), 0),
    ("tmp/folly", os.path.join(TMP, "tmp_folly"), 0),
]
RED = {
    "mod29": lambda b: (b % N).astype(np.int8),
    "scale29": lambda b: ((b * N) >> 8).astype(np.int8),
}


def stream(b, off, need, kind):
    seg = b[off:]
    if len(seg) < need:
        seg = np.tile(seg, int(np.ceil(need / float(len(seg)))))
    return RED[kind](seg[:need])


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
    nnul = int(sys.argv[2]) if len(sys.argv) > 2 else 12
    need = n + 1400
    from lane_drift_dp import score_drift
    import lane_keyspace_batch as KB
    import lane_continuous2 as lc
    L2 = KB.model()
    C = [r for pg in lc.pages_unsolved() for r in pg][:n]
    rng = np.random.default_rng(134)
    print("n=%d len(K)=%d  per-file null of %d offsets, both reductions" % (n, need, nnul))
    print("%-20s %-8s %8s %8s %7s %6s" % ("file", "reduction", "score", "nullmu", "nullsd", "z"))
    for label, path, off in FILES:
        if not os.path.exists(path):
            print("%-20s MISSING %s" % (label, path))
            continue
        b = np.frombuffer(open(path, "rb").read(), dtype=np.uint8).astype(np.int64)
        hi = max(1, min(len(b) - need - 1, 10 ** 9)) if len(b) > need + 2 else len(b)
        base = rng.integers(0, hi, size=nnul)
        for kind in RED:
            ns = [score_drift(C, stream(b, int(o), need, kind), L2, supp=SUPP) for o in base]
            mu, sd = float(np.mean(ns)), float(np.std(ns))
            sc = score_drift(C, stream(b, off, need, kind), L2, supp=SUPP)
            z = (sc - mu) / max(sd, 1e-9)
            print("%-20s %-8s %8.4f %8.4f %7.4f %+6.2f  %s"
                  % (label, kind, sc, mu, sd, z, "FLAG" if z > 5 else "NUL"))
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
