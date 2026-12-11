#!/usr/bin/env python3
"""Lane 123 -- the held 256-byte onion blobs as periodic pads: the Tier-1/2 items the inventory marks "never fed".

`round10b/PA-3/ARTIFACT-INVENTORY.md` ranks key material by "key-shapedness" and its Tier 1-2 list names, among
others, the three 2014 onion 256-byte RSA hex blobs ("held, characterized, never fed"). They are held here as
`armada_osint/onions_ibotpeaches/rsahex_*.bin`, 256 bytes each, and they have never been run as a key stream.

A 256-byte blob can only be a pad if it cycles, so the hypothesis is a **periodic** key of period 256 -- and
that is precisely why the project's old "no periodic key to period 200" negative does not cover it: the test
stopped at 200. The null must be periodic too, or the comparison is between a periodic stream and a random
one; here it is 12 random 256-byte blobs cycling in the same way, which is the matched null.

Usage: py -3 lane_blob_pad.py [n] [nulls]
"""
from __future__ import annotations

import glob
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

N = 29
SUPP = 0.812884
BLOBS = sorted(glob.glob(os.path.join(HERE, "armada_osint", "onions_ibotpeaches", "rsahex_*.bin")))


def cycling(blob, need):
    b = np.frombuffer(blob, dtype=np.uint8).astype(np.int64) % N
    reps = int(np.ceil(need / len(b)))
    return np.tile(b, reps)[:need]


def growth(lengths=(1200, 2400, 4800), nnull=20):
    """The growth rule: a real periodic pad must climb with length, a fluke must not.

    The null is re-drawn at every length (random 256-byte blobs, cycled, same instrument), because the
    null's sd itself depends on length -- reusing one length's sd is how this project has been burned.
    """
    import time as _t
    from lane_drift_dp import score_drift
    import lane_keyspace_batch as KB
    import lane_continuous2 as lc
    L2 = KB.model()
    Cfull = [r for pg in lc.pages_unsolved() for r in pg]
    files = [p for p in BLOBS if "fv7ly" in p] + [p for p in BLOBS if "avowy" in p]
    table = {}
    for n in lengths:
        C = Cfull[:n]
        need = n + 1400
        rng = np.random.default_rng(9000 + n)
        t0 = _t.time()
        nulls = [score_drift(C, cycling(rng.integers(0, 256, 256, dtype=np.uint8).tobytes(), need), L2,
                             supp=SUPP) for _ in range(nnull)]
        mu, sd = float(np.mean(nulls)), float(np.std(nulls))
        row = {}
        for p in files:
            sc = score_drift(C, cycling(open(p, "rb").read(), need), L2, supp=SUPP)
            row[os.path.basename(p)] = float((sc - mu) / max(sd, 1e-9))
            print("n=%5d %28s score %.4f z %+.2f" % (n, os.path.basename(p), sc, row[os.path.basename(p)]))
        row["_null_mean"], row["_null_sd"] = mu, sd
        table[n] = row
        print("n=%5d null (%d blobs) %.4f +- %.4f   (%.0f s)" % (n, nnull, mu, sd, _t.time() - t0))
        sys.stdout.flush()
    for p in files:
        zs = [table[n][os.path.basename(p)] for n in lengths]
        grows = all(zs[i + 1] > zs[i] + 1.0 for i in range(len(zs) - 1))
        print("%28s z by length: %s -> %s" % (os.path.basename(p),
                                              " ".join("%+.2f" % z for z in zs),
                                              "GROWS" if grows else "COLLAPSES (fluke)"))
    json.dump({str(k): v for k, v in table.items()}, open("blob_growth.json", "w", encoding="utf-8"), indent=1)
    return 0


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "growth":
        return growth()
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 1200
    nnull = int(sys.argv[2]) if len(sys.argv) > 2 else 12
    from lane_drift_dp import score_drift
    import lane_keyspace_batch as KB
    import lane_continuous2 as lc
    L2 = KB.model()
    C = [r for pg in lc.pages_unsolved() for r in pg][:n]
    need = n + 1400
    rng = np.random.default_rng(3301)
    nulls = []
    for _ in range(nnull):
        nulls.append(score_drift(C, cycling(rng.integers(0, 256, 256, dtype=np.uint8).tobytes(), need),
                                 L2, supp=SUPP))
    mu, sd = float(np.mean(nulls)), float(np.std(nulls))
    print("period-256 null (%d random blobs, n=%d): %.4f +- %.4f" % (nnull, n, mu, sd))
    rows = []
    for p in BLOBS:
        blob = open(p, "rb").read()
        sc = score_drift(C, cycling(blob, need), L2, supp=SUPP)
        z = (sc - mu) / max(sd, 1e-9)
        rows.append({"file": os.path.basename(p), "bytes": len(blob), "score": float(sc), "z": float(z)})
        print("%28s %4d B  %.4f  z %+.2f" % (os.path.basename(p), len(blob), sc, z))
    # the same blobs as raw mod-29 only at the first 256 positions would be meaningless; instead also test
    # each blob's bytes shifted by one (a phase error is the likeliest way to miss a real periodic pad)
    for p in BLOBS:
        blob = np.frombuffer(open(p, "rb").read(), dtype=np.uint8)
        for shift in (1, 2):
            K = cycling(np.roll(blob, -shift).tobytes(), need)
            sc = score_drift(C, K, L2, supp=SUPP)
            z = (sc - mu) / max(sd, 1e-9)
            rows.append({"file": os.path.basename(p), "shift": shift, "score": float(sc), "z": float(z)})
            print("%28s shift %d  %.4f  z %+.2f" % (os.path.basename(p), shift, sc, z))
    best = max(rows, key=lambda r: r["z"])
    print("best: %s z %+.2f -> %s" % (best["file"], best["z"],
                                      "CANDIDATE" if best["z"] > 5 else "nothing above the bar"))
    json.dump({"n": n, "null_mean": mu, "null_sd": sd, "rows": rows},
              open("blob_pad.json", "w", encoding="utf-8"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
