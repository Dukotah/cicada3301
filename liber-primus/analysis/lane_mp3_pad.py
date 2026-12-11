#!/usr/bin/env python3
"""Lane 122 -- the 761.mp3 as a mod-29 pad: the one artifact attack the inventory has always marked "never".

`round10b/PA-3/ARTIFACT-INVENTORY.md` item 26 lists "The Instar Emergence" with the note that the poem text
and the number 1595277641 were fed as a PRNG seed, but "the 4 MB of MP3 bytes as a mod-29 keystream: never",
and its follow-up list repeats it as a named open test. This lane runs it.

The file matters byte-for-byte, so the artifact is the official one: Internet Archive item `cicada-761`,
`2013_02_761.MP3`, 4 010 732 bytes, md5 `946a3ba94aac53ef30415eaa489bcecb` (verified on download). Its ID3v2
tag is 196 bytes, so the audio stream begins at offset 206 -- the one offset an author would align a pad to
if the alignment meant anything.

Streams tested: bytes mod 29 from offsets {0, 10, 206, 1024, 4096}, reversed from the end, and strides of 2
and 3 from the audio start. Each is scored at n = 3000 first (drift ~85, i.e. five times the old window, so
the drift-aware instrument is the one that can see it), against a null made of random bytes of the same
length through the same pipeline.

Usage:
  py -3 lane_mp3_pad.py screen [n]     # all variants at length n
  py -3 lane_mp3_pad.py full [n] [name]  # the same at book length for one named stream
"""
from __future__ import annotations

import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

N = 29
MP3 = next((p for p in ("/tmp/761.mp3",
                    "/mnt/c/Users/Admin/AppData/Local/Temp/761.mp3",
                    "/mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/761.mp3")
              if os.path.exists(p)), "/tmp/761.mp3")
SUPP = 0.812884


def load_bytes(path=MP3):
    b = open(path, "rb").read()
    if len(b) < 1 << 20:
        raise SystemExit("mp3 missing or truncated: %s" % path)
    return np.frombuffer(b, dtype=np.uint8)


def streams(byts, need):
    """Every named candidate stream of length >= need, as integers mod 29."""
    out = {}
    for start in (0, 10, 206, 1024, 4096):
        if start + need <= len(byts):
            out["fwd%05d" % start] = byts[start:start + need].astype(np.int64) % N
    if len(byts) >= need:
        out["rev"] = byts[::-1][:need].astype(np.int64) % N
    for stride in (2, 3):
        take = byts[206:206 + stride * need:stride]
        if len(take) >= need:
            out["stride%d" % stride] = take[:need].astype(np.int64) % N
    return out


def screen(n=3000, reps=8):
    from lane_drift_dp import score_drift
    import lane_keyspace_batch as KB
    import lane_continuous2 as lc
    L2 = KB.model()
    C = [r for pg in lc.pages_unsolved() for r in pg][:n]
    byts = load_bytes()
    need = n + 1400
    cands = streams(byts, need)
    rng = np.random.default_rng(3301)
    null = []
    for _ in range(reps):
        kb = rng.integers(0, 256, size=need, dtype=np.uint8)
        null.append(score_drift(C, kb.astype(np.int64) % N, L2, supp=SUPP))
    mu, sd = float(np.mean(null)), float(np.std(null))
    print("null (%d random byte streams, n=%d): %.4f +- %.4f" % (reps, n, mu, sd))
    print("%14s %10s %8s" % ("stream", "score", "z"))
    best = (-1e18, None)
    for name, K in cands.items():
        sc = score_drift(C, K, L2, supp=SUPP)
        z = (sc - mu) / max(sd, 1e-9)
        print("%14s %10.4f %8.2f" % (name, sc, z))
        if z > best[0]:
            best = (z, name)
    print("best: %s at z %+.2f -> %s" % (best[1], best[0],
                                         "CANDIDATE" if best[0] > 5 else "nothing above the bar"))
    return 0


def scan(n=1200, upto=4096):
    """Every byte offset in [0, upto) as a pad, judged against the block's own spread.

    A pad at an unknown offset is not one hypothesis but `upto` of them, so the bar is the extreme-value
    one: with 4 096 draws the expected maximum of a standard normal is ~3.5, and the block's own median and
    sd are the null because a 4 KB slice of MP3 data is as un-keystream-like as any other slice of it.
    """
    import json
    from lane_drift_dp import score_drift
    import lane_keyspace_batch as KB
    import lane_continuous2 as lc
    L2 = KB.model()
    C = [r for pg in lc.pages_unsolved() for r in pg][:n]
    byts = load_bytes()
    need = n + 1400
    if upto + need > len(byts):
        raise SystemExit("file too short for %d offsets at n=%d" % (upto, n))
    res, t0 = [], time.time()
    import time as _t
    for o in range(upto):
        K = byts[o:o + need].astype(np.int64) % N
        res.append(score_drift(C, K, L2, supp=SUPP))
        if o % 256 == 0:
            print("  offset %4d  best so far %.4f  (%.0f s)" % (o, max(res), _t.time() - t0))
            sys.stdout.flush()
    a = np.asarray(res)
    mu, sd = float(np.median(a)), float(np.std(a))
    z = (a - mu) / max(sd, 1e-9)
    j = int(np.argmax(z))
    print("scanned %d offsets at n=%d: median %.4f sd %.4f; best offset %d score %.4f z %+.2f"
          % (upto, n, mu, sd, j, float(a[j]), float(z[j])))
    print("expected max of %d standard normals ~ %.2f -> %s"
          % (upto, 3.2 + math.log(upto) / 3.0, "CANDIDATE" if z[j] > 5 else "nothing above the bar"))
    json.dump({"n": n, "upto": upto, "median": mu, "sd": sd, "scores": a.tolist()},
              open("mp3_pad_scan.json", "w", encoding="utf-8"))
    return 0


def full(n=12956, name=None):
    from lane_drift_dp import score_drift
    import lane_keyspace_batch as KB
    import lane_continuous2 as lc
    L2 = KB.model()
    C = [r for pg in lc.pages_unsolved() for r in pg][:n]
    byts = load_bytes()
    cands = streams(byts, n + 1400)
    pick = [name] if name else sorted(cands)
    for nm in pick:
        print("%14s %.4f" % (nm, score_drift(C, cands[nm], L2, supp=SUPP)))
        sys.stdout.flush()
    return 0


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "screen"
    if mode == "screen":
        return screen(int(sys.argv[2]) if len(sys.argv) > 2 else 3000)
    if mode == "scan":
        return scan(int(sys.argv[2]) if len(sys.argv) > 2 else 1200,
                    int(sys.argv[3]) if len(sys.argv) > 3 else 4096)
    if mode == "full":
        return full(int(sys.argv[2]) if len(sys.argv) > 2 else 12956,
                    sys.argv[3] if len(sys.argv) > 3 else None)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
