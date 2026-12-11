#!/usr/bin/env python3
"""Lane 129b -- the two rows of Tier 1 that were never held, fed against a null built from themselves.

From `3301.iso` (lane 129): `BOOT/ISOLINUX/SPLASH.RLE` (14 120 B, the boot splash, RLE-compressed) and
`BOOT/3301.IMG` (5 494 774 B, the filesystem the leaked phone data was said to live on).  Neither was ever held, so
neither was ever fed.  Both are tested as mod-29 additive key streams at offsets 0 and, for the image, at offsets
derived from the numbers the puzzle itself published (3301, 1033, the boot pause points); the null for each file is
16 offsets of the same file at the same len(K) (lane 128's method).

Usage: python3 lane_iso_feed.py [n]
"""
from __future__ import annotations

import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

N = 29
SUPP = 0.812884
FILES = [
    ("SPLASH.RLE", "/tmp/iso3301/BOOT__ISOLINUX__SPLASH.RLE", [0, 1033, 3301]),
    ("3301.IMG", "/tmp/iso3301/BOOT__3301.IMG", [0, 1033, 3301]),
    ("761.MP3 (ISO copy)", "/tmp/iso3301/AUDIO__761.MP3", [0, 206]),
]


def stream(a, off, need):
    seg = a[off % max(1, len(a)):] if off else a
    if len(seg) < need:
        seg = np.tile(seg, int(np.ceil(need / float(len(seg)))))
    return seg[:need]


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
    need = n + 1400
    nnul = 16
    from lane_drift_dp import score_drift
    import lane_keyspace_batch as KB
    import lane_continuous2 as lc
    L2 = KB.model()
    C = [r for pg in lc.pages_unsolved() for r in pg][:n]
    rng = np.random.default_rng(3301)
    print("n=%d len(K)=%d  per-file null of %d offsets" % (n, need, nnul))
    print("%-20s %8s %8s %8s %7s %6s" % ("file", "off", "score", "nullmu", "nullsd", "z"))
    for label, path, offs in FILES:
        if not os.path.exists(path):
            print("%-20s MISSING %s" % (label, path))
            continue
        a = (np.frombuffer(open(path, "rb").read(), dtype=np.uint8).astype(np.int64)) % N
        hi = max(1, min(len(a) - need - 1, 10 ** 9)) if len(a) > need + 2 else len(a)
        base = rng.integers(0, hi, size=nnul)
        ns = [score_drift(C, stream(a, int(o), need), L2, supp=SUPP) for o in base]
        mu, sd = float(np.mean(ns)), float(np.std(ns))
        for o in offs:
            sc = score_drift(C, stream(a, o, need), L2, supp=SUPP)
            z = (sc - mu) / max(sd, 1e-9)
            print("%-20s %8d %8.4f %8.4f %7.4f %+6.2f  %s"
                  % (label, o, sc, mu, sd, z, "FLAG" if z > 5 else "NUL"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
