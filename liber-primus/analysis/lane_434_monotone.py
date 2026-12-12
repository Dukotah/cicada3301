"""Lane 434: the body's walk is monotone, and a screen that knows it should be stronger.

The map's two facts about the body's mechanism point the same way.  The re-draw on a collision consumes an extra keystream
symbol, so the phase moves *forward* by one each time it fires - about once in twenty-nine positions, nine times across a page.
An interrupter, by contrast, consumes no key step and moves the phase *backward*; and the map records that the body has no bare
F (K-COR-77), which is exactly the interrupter.  So a body page's phase path is not a random walk but a monotone one, and the
symmetric allowance of lane 430 was both too loose (it admits backward jumps that cannot happen) and, at one step a window, too
tight for a redrawn page.

This lane plants the body's own mechanism - re-draws only - and scores it three ways at four and eight windows: the free choice
per window, the symmetric path, and the monotone path, against the best of millions of random keys.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import cscreen  # noqa: E402
import lane_384_phrase_keys as l384  # noqa: E402
import lane_409_deletions as l409  # noqa: E402
import pscreen  # noqa: E402

N = 29
L = 6
IDX = l384.IDX
KEY = [3, 7, 11, 17, 23, 5]
CHUNK = 1_000_000


def plant(pages, nint=0, repair=0.02):
    src = []
    for n in (9, 10, 11, 12):
        src += [IDX[c] for c in pages[n - 1] if c in IDX]
    src = src[:300]
    pos = tuple(range(3, len(src) - 3, max(1, len(src) // max(1, nint))))[:nint] if nint else ()
    return np.asarray(l409.encipher(src, KEY, np.random.default_rng(408), repair=repair, interrupters=pos),
                      dtype=np.int64)


def score(ct, keys, QLOG, w, kind):
    if kind == "mean":
        return cscreen.scores(ct, keys, QLOG, windows=w, spans=((0, w // 2), (w // 2, w)))
    if kind == "sym":
        return cscreen.scores_path(ct, keys, QLOG, windows=w, dlo=-2, dhi=2)
    return cscreen.scores_path(ct, keys, QLOG, windows=w, dlo=0, dhi=2)


def main():
    QLOG = pscreen.mixture()
    pages = l384.m277.parse_master()
    rng = np.random.default_rng(434)
    total = int(os.environ.get("RANDOM_KEYS", 2_000_000))
    key = np.array([KEY], dtype=np.int32)
    out = {"random_keys": total, "cells": []}
    for tag, nint in (("redraws only", 0), ("redraws + 4 interrupters", 4)):
        ct = plant(pages, nint=nint)
        print("%s: %d runes" % (tag, len(ct)), flush=True)
        for w in (4, 8):
            row = {"plant": tag, "windows": w}
            for kind in ("mean", "sym", "mono"):
                t = float(score(ct, key, QLOG, w, kind)[0])
                b = -1e18
                for _ in range(total // CHUNK):
                    ks = rng.integers(0, N, size=(CHUNK, L)).astype(np.int32)
                    b = max(b, float(score(ct, ks, QLOG, w, kind).max()))
                row[kind] = {"true": round(t, 3), "noise": round(b, 3), "gap": round(t - b, 3)}
            out["cells"].append(row)
            print("  w %-2d  mean gap %6.3f (noise %8.3f) | sym %6.3f (%8.3f) | mono %6.3f (%8.3f)"
                  % (w, row["mean"]["gap"], row["mean"]["noise"], row["sym"]["gap"], row["sym"]["noise"],
                     row["mono"]["gap"], row["mono"]["noise"]), flush=True)
    json.dump(out, open(os.path.join(HERE, "lane_434_monotone.json"), "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
