"""Lane 430: make the screen respect the physics - a page's phases form a path, not a free choice per window.

Every fault the map has measured in the body moves the key exactly one step: an interrupter consumes no key step, a dropped
rune consumes one without being written, a re-draw consumes an extra one.  So over a page the phase is a slowly drifting
walk, and the screen's freedom to give each window whichever phase suits it best is freedom a real page never had.  K-INST-55
showed the noise uses that freedom: the maximum of the mean-aggregated score is set by keys that fit part of a window.

The kernel now has the constrained aggregation: over the windows, the phase path may drift by at most one step per window,
found by a dynamic programme in nseg * L * 3 additions a key, and the score is the best such path's mean.  The test is the
same one that judged the previous two aggregations: a plant that carries a key, its true key's score, and the best of
millions of random keys, at four, six and eight windows.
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
CHUNK = 2_000_000


def build_plant(pages, nint=4, drop=0.0):
    src = []
    for n in (9, 10, 11, 12):
        src += [IDX[c] for c in pages[n - 1] if c in IDX]
    src = src[:300]
    pos = tuple(range(3, len(src) - 3, max(1, len(src) // max(1, nint))))[:nint]
    ct = l409.encipher(src, KEY, np.random.default_rng(408), repair=0.02, interrupters=pos, drop_rate=drop)
    return np.asarray(ct, dtype=np.int64)


def score(ct, keys, QLOG, w, agg):
    if agg == "mean":
        return cscreen.scores(ct, keys, QLOG, windows=w, spans=((0, w // 2), (w // 2, w)))
    if agg == "min":
        return cscreen.scores_min(ct, keys, QLOG, windows=w)
    return cscreen.scores_path(ct, keys, QLOG, windows=w)


def main():
    QLOG = pscreen.mixture()
    pages = l384.m277.parse_master()
    rng = np.random.default_rng(430)
    total = int(os.environ.get("RANDOM_KEYS", 6_000_000))
    key = np.array([KEY], dtype=np.int32)
    out = {"keys": KEY, "random_keys": total, "cells": []}
    for drop in (0.0, 0.05):
        ct = build_plant(pages, drop=drop)
        print("plant %d runes, key %s, four interrupters, re-draws, %.0f%% dropped"
              % (len(ct), KEY, drop * 100), flush=True)
        for w in (4, 6, 8):
            if len(ct) < 25 * w:
                continue
            row = {}
            for agg in ("mean", "min", "path"):
                true_sc = float(score(ct, key, QLOG, w, agg)[0])
                best = -1e18
                for _ in range(total // CHUNK):
                    ks = rng.integers(0, N, size=(CHUNK, L)).astype(np.int32)
                    best = max(best, float(score(ct, ks, QLOG, w, agg).max()))
                row[agg] = {"true_key": round(true_sc, 3), "random_max": round(best, 3),
                            "gap": round(true_sc - best, 3)}
            out["cells"].append({"drop": drop, "windows": w, "aggregations": row})
            print("w %-2d drop %.2f  mean gap %6.3f (noise %8.3f)  min gap %6.3f (noise %8.3f)  path gap %6.3f (noise %8.3f)"
                  % (w, drop, row["mean"]["gap"], row["mean"]["random_max"], row["min"]["gap"],
                     row["min"]["random_max"], row["path"]["gap"], row["path"]["random_max"]), flush=True)
    json.dump(out, open(os.path.join(HERE, "lane_430_path.json"), "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
