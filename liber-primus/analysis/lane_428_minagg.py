"""Lane 428: aggregate the windows by the worst one, so a key has to read well everywhere.

K-INST-55 showed the sweep's maximum is structure-driven: the best key in the space is not an independent draw, it is a key
that fixes part of a window and buys most of that window's score.  The mean aggregation invites exactly that, because one
good window can carry an average of four.  The alternative is to score a key by the *worst* window it touches: a partial fit
cannot pass every window, while a real key reads everywhere and loses nothing.

Measured side by side on the same pages: the plant's true key and the best of millions of random keys, mean-aggregated and
min-aggregated, at four and eight windows.  What matters is the gap, because that is the sweep's power.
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


def build_plant(pages, nint=4):
    src = []
    for n in (9, 10, 11, 12):
        src += [IDX[c] for c in pages[n - 1] if c in IDX]
    src = src[:300]
    pos = tuple(range(3, len(src) - 3, max(1, len(src) // max(1, nint))))[:nint]
    ct = l409.encipher(src, KEY, np.random.default_rng(408), repair=0.02, interrupters=pos)
    return np.asarray(ct, dtype=np.int64)


def best_random(ct, QLOG, w, agg, rng, keys_total):
    best = -1e18
    for _ in range(keys_total // CHUNK):
        ks = rng.integers(0, N, size=(CHUNK, L)).astype(np.int32)
        if agg == "mean":
            sc = cscreen.scores(ct, ks, QLOG, windows=w, spans=((0, w // 2), (w // 2, w)))
        else:
            sc = cscreen.scores_min(ct, ks, QLOG, windows=w)
        best = max(best, float(sc.max()))
    return best


def main():
    QLOG = pscreen.mixture()
    pages = l384.m277.parse_master()
    ct = build_plant(pages)
    body = np.asarray([IDX[c] for c in pages[15] if c in IDX], dtype=np.int64)
    rng = np.random.default_rng(428)
    total = int(os.environ.get("RANDOM_KEYS", 8_000_000))
    key = np.array([KEY], dtype=np.int32)
    print("plant %d runes, key %s; body page 16 %d runes; %d random keys a cell"
          % (len(ct), KEY, len(body), total), flush=True)
    out = {"keys": KEY, "random_keys": total, "cells": []}
    for w in (4, 8):
        for agg in ("mean", "min"):
            if agg == "mean":
                true_sc = float(cscreen.scores(ct, key, QLOG, windows=w, spans=((0, w // 2), (w // 2, w)))[0])
                body_sc = float(cscreen.scores(body, key, QLOG, windows=w, spans=((0, w // 2), (w // 2, w)))[0])
            else:
                true_sc = float(cscreen.scores_min(ct, key, QLOG, windows=w)[0])
                body_sc = float(cscreen.scores_min(body, key, QLOG, windows=w)[0])
            br_plant = best_random(ct, QLOG, w, agg, rng, total)
            br_body = best_random(body, QLOG, w, agg, rng, total)
            cell = {"windows": w, "agg": agg, "plant_true": round(true_sc, 3), "plant_random_max": round(br_plant, 3),
                    "plant_gap": round(true_sc - br_plant, 3), "body_random_max": round(br_body, 3),
                    "body_under_key": round(body_sc, 3)}
            out["cells"].append(cell)
            print("w %-2d %-4s  plant true %8.3f  plant random max %8.3f  gap %6.3f | body max %8.3f"
                  % (w, agg, true_sc, br_plant, true_sc - br_plant, br_body), flush=True)
    json.dump(out, open(os.path.join(HERE, "lane_428_minagg.json"), "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
