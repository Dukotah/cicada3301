#!/usr/bin/env python3
"""Lane 128 -- every pad verdict re-judged against a null drawn from the same file, at the same key length.

Two instrument facts, one discovered while writing this lane and one that this lane exists to test.

(1) The score level is a function of **len(K)**, not only of the ciphertext length: the same stream scores -5.1497
when handed 3000 runes of key and -4.7897 when handed 4400, and white noise moves with it (-5.1436 / -4.7991). The
drift budget of the DP scales with the key it is given. So a null must be built at the same len(K) as the cell it
judges; lanes 122-126 did that implicitly (need = n + 1400, null of the same length), and lane 127 did it at
len(K) = n. What is *not* a real effect is the `byte % 29` bias (residues 0..23 get nine byte values, 24..28 get
eight): at equal length a uniform file stream and white noise score -5.1443 and -5.1436, a 0.0007 difference.

(2) What may still be wrong in lanes 122-127 is the *species* of null: they judge a structured file against white
noise, and a compressed file's byte stream is not white even after `% 29`. This lane re-scores every pad cell at
its reported offset against a 16-offset null of its own file, at the same len(K), and prints what the correction
does to each verdict (z_file vs the z_white the earlier lanes reported).

Usage: python3 lane_pad_matched_null.py [n] [nnull]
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
    ("761.mp3", os.path.join(TMP, "761.mp3"), [0, 10, 206, 1024, 4096]),
    ("interconnected.mp3", os.path.join(TMP, "interconnected.mp3"), [0]),
    ("mp3stego.mp3", os.path.join(TMP, "mp3stego.mp3"), [0]),
    ("DATA/_560.00", os.path.join(TMP, "DATA__560.00"), [0]),
    ("DATA/560.17", os.path.join(TMP, "DATA_560.17"), [0]),
    ("560.13", "/tmp/560.13", [0, 12821, 77977]),
    ("tmp/folly=wisdom", os.path.join(TMP, "tmp_folly"), [0]),
    ("usr_local_bin/prime_echo", os.path.join(TMP, "usr_local_bin_prime_echo"), [0]),
]


def stream(a, off, n):
    """file bytes mod 29 from `off`, cycled if the file is shorter than n."""
    seg = a[off:]
    if len(seg) < n:
        seg = np.tile(seg, int(np.ceil(n / float(len(seg)))))
    return seg[:n]


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
    nnul = int(sys.argv[2]) if len(sys.argv) > 2 else 16
    need = n + 1400  # same len(K) scale as lanes 122-126
    from lane_drift_dp import score_drift
    import lane_keyspace_batch as KB
    import lane_continuous2 as lc
    L2 = KB.model()
    C = [r for pg in lc.pages_unsolved() for r in pg][:n]
    rng = np.random.default_rng(1226)
    print("n=%d  per-file null of %d offsets" % (n, nnul))
    print("%-24s %8s %8s %8s %7s %7s %7s %6s" % ("file", "off", "score", "nullmu", "nullsd", "z_file", "z_white", "verdict"))
    white = -4.7872, 0.0174  # lane 126 white-stream null at n = 3000
    summary = []
    for label, path, offs in FILES:
        if not os.path.exists(path):
            print("%-24s MISSING %s" % (label, path))
            continue
        a = (np.frombuffer(open(path, "rb").read(), dtype=np.uint8).astype(np.int64)) % N
        base = rng.integers(0, max(1, min(len(a) - need - 1, 10 ** 9)), size=nnul) if len(a) > need + 2 \
            else rng.integers(0, len(a), size=nnul)
        ns = [score_drift(C, stream(a, int(o), need), L2, supp=SUPP) for o in base]
        mu, sd = float(np.mean(ns)), float(np.std(ns))
        for o in offs:
            sc = score_drift(C, stream(a, o, need), L2, supp=SUPP)
            zf = (sc - mu) / max(sd, 1e-9)
            zw = (sc - white[0]) / white[1]
            v = "FLAG" if zf > 5 else ("near" if zf > 3 else "NUL")
            print("%-24s %8d %8.4f %8.4f %7.4f %+7.2f %+7.2f %6s" % (label, o, sc, mu, sd, zf, zw, v))
            summary.append((label, o, zf, zw))
    if summary:
        b = max(summary, key=lambda r: r[2])
        print("strongest under its own null: %s @%d  z_file %+.2f (z_white %+.2f)" % (b[0], b[1], b[2], b[3]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
