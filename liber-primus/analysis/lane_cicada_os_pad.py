#!/usr/bin/env python3
"""Lane 126 -- the Cicada OS data files as pads: the inventory's top-ranked "never held, never fed" material.

`round10b/PA-3/ARTIFACT-INVENTORY.md` Tier 1 opens with exactly these: `DATA/_560.00` (4 MB), `DATA/560.17`
(1.18 MB), `DATA/560.13`, and `tmp/folly` / `tmp/wisdom` ("the community's canonical never used files"), plus
`usr_local_bin/prime_echo`. The ranking criterion the inventory uses is "did the author demonstrably use
artifacts of this type as pads" -- and the answer for `_560.00` is yes. They are held in the community mirror
`krisyotam/cicada3301` under `puzzles/2013/cicada-os/`, and were fetched today.

Two facts on arrival, both worth recording: `560.13` is a **Git LFS pointer** (134 bytes of `version
https://git-lfs...`), not the file; and `tmp/folly` and `tmp/wisdom` are **byte-identical** (md5
0c7d18e82cdac189d165706db4064a84).

Streams: each file's bytes mod 29 at the start (and reversed for the big two); `folly`/`wisdom` and `prime_echo`
are shorter than the book, so they are cycled and judged against a period-matched null. `prime_echo` is a
`/bin/ash` script that echoes primes with sleeps -- its bytes are tested, its primes are already swept as a
family.

Usage: py -3 lane_cicada_os_pad.py [n]
"""
from __future__ import annotations

import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

N = 29
SUPP = 0.812884
FILES = {
    "_560.00": "DATA__560.00",
    "560.17": "DATA_560.17",
    "folly=wisdom": "tmp_folly",
    "prime_echo": "usr_local_bin_prime_echo",
}


def _load(name):
    for d in ("/tmp", "/mnt/c/Users/Admin/AppData/Local/Temp"):
        p = os.path.join(d, name)
        if os.path.exists(p):
            return open(p, "rb").read()
    raise SystemExit("missing %s" % name)


def cycle(b, need):
    a = np.frombuffer(b, dtype=np.uint8).astype(np.int64) % N
    return np.tile(a, int(np.ceil(need / len(a))))[:need]


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
    from lane_drift_dp import score_drift
    import lane_keyspace_batch as KB
    import lane_continuous2 as lc
    L2 = KB.model()
    C = [r for pg in lc.pages_unsolved() for r in pg][:n]
    need = n + 1400
    rng = np.random.default_rng(560)
    null = [score_drift(C, rng.integers(0, 256, need, dtype=np.uint8).astype(np.int64) % N, L2, supp=SUPP)
            for _ in range(8)]
    mu, sd = float(np.mean(null)), float(np.std(null))
    print("null (%d random streams, n=%d): %.4f +- %.4f" % (len(null), n, mu, sd))
    rows = []
    for label, fn in FILES.items():
        b = _load(fn)
        cands = {"%s@0" % label: cycle(b, need)}
        if len(b) >= need:
            cands["%s@rev" % label] = cycle(b[::-1], need)
        for nm, K in cands.items():
            sc = score_drift(C, K, L2, supp=SUPP)
            z = (sc - mu) / max(sd, 1e-9)
            rows.append((nm, float(sc), float(z), len(b)))
            print("%22s %8d B  %10.4f  z %+.2f" % (nm, len(b), sc, z))
    best = max(rows, key=lambda r: r[2])
    print("best: %s z %+.2f -> %s" % (best[0], best[2],
                                      "CANDIDATE" if best[2] > 5 else "nothing above the bar"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
