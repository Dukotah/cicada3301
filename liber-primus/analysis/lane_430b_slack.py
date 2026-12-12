"""Lane 430b: how much may the phase path drift?  The plant says - and the answer decides whether the path screen is usable.

The constrained aggregation of lane 430 lost to the mean because a phase path that may move one step per window is too tight:
two faults can fall inside one twenty-five-rune window.  Loosening the allowance trades the noise back in, so the setting has
to be measured: slack one, two and three, at eight windows, on a clean plant and on one with five per cent dropped runes.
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


def build_plant(pages, nint=4, drop=0.0):
    src = []
    for n in (9, 10, 11, 12):
        src += [IDX[c] for c in pages[n - 1] if c in IDX]
    src = src[:300]
    pos = tuple(range(3, len(src) - 3, max(1, len(src) // max(1, nint))))[:nint]
    return np.asarray(l409.encipher(src, KEY, np.random.default_rng(408), repair=0.02, interrupters=pos,
                                    drop_rate=drop), dtype=np.int64)


def main():
    QLOG = pscreen.mixture()
    pages = l384.m277.parse_master()
    rng = np.random.default_rng(430)
    total = int(os.environ.get("RANDOM_KEYS", 2_000_000))
    key = np.array([KEY], dtype=np.int32)
    out = {"random_keys": total, "cells": []}
    for drop in (0.0, 0.05):
        ct = build_plant(pages, drop=drop)
        for w in (8,):
            mean_true = float(cscreen.scores(ct, key, QLOG, windows=w, spans=((0, w // 2), (w // 2, w)))[0])
            mean_best = -1e18
            for _ in range(total // CHUNK):
                ks = rng.integers(0, N, size=(CHUNK, L)).astype(np.int32)
                mean_best = max(mean_best, float(cscreen.scores(ct, ks, QLOG, windows=w,
                                                                spans=((0, w // 2), (w // 2, w))).max()))
            row = {"drop": drop, "windows": w,
                   "mean": {"true": round(mean_true, 3), "noise": round(mean_best, 3),
                            "gap": round(mean_true - mean_best, 3)}}
            for slack in (1, 2, 3):
                t = float(cscreen.scores_path(ct, key, QLOG, windows=w, slack=slack)[0])
                b = -1e18
                for _ in range(total // CHUNK):
                    ks = rng.integers(0, N, size=(CHUNK, L)).astype(np.int32)
                    b = max(b, float(cscreen.scores_path(ct, ks, QLOG, windows=w, slack=slack).max()))
                row["slack%d" % slack] = {"true": round(t, 3), "noise": round(b, 3), "gap": round(t - b, 3)}
            out["cells"].append(row)
            print("drop %.2f w %d  mean gap %6.3f | slack1 %6.3f  slack2 %6.3f  slack3 %6.3f"
                  % (drop, w, row["mean"]["gap"], row["slack1"]["gap"], row["slack2"]["gap"], row["slack3"]["gap"]),
                  flush=True)
            print("            noise  mean %8.3f | %8.3f  %8.3f  %8.3f"
                  % (row["mean"]["noise"], row["slack1"]["noise"], row["slack2"]["noise"], row["slack3"]["noise"]),
                  flush=True)
    json.dump(out, open(os.path.join(HERE, "lane_430b_slack.json"), "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
