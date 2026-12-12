"""Lane 427: how many windows should the screen read?  The noise answers, not the faults.

K-INST-54 measured one side of the window question - more windows absorb dropped runes - and the extremal scale K-INST-55
showed the other side is where the sweep's power really lives: the maximum of the four-window score over the whole key space is
set by keys that fit *part* of a window, not by independent draws.  Reading more windows should therefore cut the noise faster
than it cuts the signal, and the ratio of the two is the sweep's power.

Measured directly: a plant that carries a key, scored at four, six, eight and ten windows, with the true key's score beside
the maximum reached by millions of random keys at each setting.
"""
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
RANDOM_KEYS = 8_000_000
CHUNK = 2_000_000


def build_plant(pages, nint=4, drop=0.0):
    src = []
    for n in (9, 10, 11, 12):
        src += [IDX[c] for c in pages[n - 1] if c in IDX]
    src = src[:300]
    pos = tuple(range(3, len(src) - 3, max(1, len(src) // max(1, nint))))[:nint]
    ct = l409.encipher(src, KEY, np.random.default_rng(408), repair=0.02, interrupters=pos, drop_rate=drop)
    return np.asarray(ct, dtype=np.int64), src


def main():
    import json
    QLOG = pscreen.mixture()
    pages = l384.m277.parse_master()
    ct, src = build_plant(pages)
    print("plant %d runes (cleartext %d), key %s, four interrupters, re-draws" % (len(ct), len(src), KEY), flush=True)
    rng = np.random.default_rng(427)
    key = np.array([KEY], dtype=np.int32)
    out = {"len": int(len(ct)), "random_keys": RANDOM_KEYS, "cells": []}
    for w in (2, 4, 6, 8, 10):
        if len(ct) < 25 * w:
            continue
        spans = ((0, w // 2), (w // 2, w))
        true_sc = float(cscreen.scores(ct, key, QLOG, windows=w, spans=spans)[0])
        best = -1e18
        for _ in range(RANDOM_KEYS // CHUNK):
            ks = rng.integers(0, N, size=(CHUNK, L)).astype(np.int32)
            sc = cscreen.scores(ct, ks, QLOG, windows=w, spans=spans)
            best = max(best, float(sc.max()))
        gap = true_sc - best
        out["cells"].append({"windows": w, "true_key": round(true_sc, 3), "best_random": round(best, 3),
                             "gap": round(gap, 3)})
        print("w %-2d  true key %8.3f  best of %d random %8.3f  gap %6.3f"
              % (w, true_sc, RANDOM_KEYS, best, gap), flush=True)
    json.dump(out, open(os.path.join(HERE, "lane_427_windowpower.json"), "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
