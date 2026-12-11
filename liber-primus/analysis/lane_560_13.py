#!/usr/bin/env python3
"""Lane 127 -- `DATA/560.13`, the one author pad the mirror only holds as a Git LFS pointer.

`560.13` is not a footnote.  In the 2013 phone puzzles the poster payloads are addressed as
`Dataset:13 / Offset:12821` and `Dataset:17 / Offset:77977`, i.e. the community was told to read these very bytes
at a *stated offset*.  That makes "feed the pad at its published offset" the author's own addressing mode, not a
guess -- the one form of the pad hypothesis that was never run, because the file itself was never held.

The mirror `krisyotam/cicada3301` stores a 134-byte pointer (`oid sha256:db79072c...fbc112f`, size 118 818 811);
the object is world-readable through the LFS batch API and was downloaded today (39 s, sha256 verified against the
pointer).  This lane characterises it and feeds it as a mod-29 additive stream at offsets 0, 12821 and 77977,
both directions, at n = 3000.

Usage: python3 lane_560_13.py [n]
"""
from __future__ import annotations

import hashlib
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

N = 29
SUPP = 0.812884
OFFSETS = (0, 12821, 77977)


def load():
    for d in ("/tmp", "/mnt/c/Users/Admin/AppData/Local/Temp"):
        p = os.path.join(d, "560.13")
        if os.path.exists(p):
            return open(p, "rb").read()
    raise SystemExit("missing 560.13")


def stream(b, off, n, rev=False):
    if rev:
        b = b[::-1]
        off = 0 if off == 0 else off  # offsets are addressed forward; rev keeps them literal
    a = np.frombuffer(b, dtype=np.uint8).astype(np.int64)[off:]
    return (a % N)[:n]


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
    b = load()
    print("560.13: %d bytes  sha256 %s" % (len(b), hashlib.sha256(b).hexdigest()))
    a = np.frombuffer(b, dtype=np.uint8)
    cnt = np.bincount(a, minlength=256) / float(len(a))
    ent = float(-(cnt[cnt > 0] * np.log2(cnt[cnt > 0])).sum())
    print("byte entropy %.4f bits  min %.5f max %.5f  first32 %s"
          % (ent, cnt.min(), cnt.max(), b[:32].hex()))
    runs = int((a[1:] == a[:-1]).sum())
    print("adjacent equal bytes %d (uniform expectation %.0f)" % (runs, (len(a) - 1) / 256.0))

    from lane_drift_dp import score_drift
    import lane_keyspace_batch as KB
    import lane_continuous2 as lc
    L2 = KB.model()
    C = [r for pg in lc.pages_unsolved() for r in pg][:n]
    rng = np.random.default_rng(561)
    off = rng.integers(0, len(b) - n - 8, size=4)
    null = [score_drift(C, (np.frombuffer(b, dtype=np.uint8).astype(np.int64)[o:o + n]) % N, L2, supp=SUPP)
            for o in off]
    null += [score_drift(C, rng.integers(0, 256, n, dtype=np.uint8).astype(np.int64) % N, L2, supp=SUPP)
             for _ in range(4)]
    mu, sd = float(np.mean(null)), float(np.std(null))
    print("null (4 random offsets of 560.13 + 4 white streams, n=%d): %.4f +- %.4f" % (n, mu, sd))
    rows = []
    for o in OFFSETS:
        for rev in (False, True):
            K = stream(b, o, n, rev)
            sc = score_drift(C, K, L2, supp=SUPP)
            z = (sc - mu) / max(sd, 1e-9)
            rows.append((o, rev, float(sc), float(z)))
            print("  offset %6d %s  %10.4f  z %+.2f" % (o, "rev" if rev else "fwd", sc, z))
    best = max(rows, key=lambda r: r[3])
    print("best: offset %d %s z %+.2f -> %s" % (best[0], "rev" if best[1] else "fwd", best[3],
                                                "CANDIDATE" if best[3] > 5 else "nothing above the bar"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
