"""Lane 440: shorter windows for shorter pages - the one place the corpus negative is weakest.

K-INST-63 found the screen's noise floor depends on how much page it can read: a ninety-rune block fills only three of the four
twenty-five-rune windows, so its maximum climbs to -16.5 while a full page sits at -19.5.  Against the -14.0 a planted key
reaches, that leaves a short block two and a half units of margin instead of five.

The cure is arithmetic rather than cryptographic: read the same short page in more, shorter windows.  Six windows of twelve runes
or eight of eight fill a ninety-rune page where four of twenty-five cannot, so the score averages more evidence and its maximum
falls.  This lane measures, for the short blocks that stand out and for a long one as control, the climb's maximum and the
planted key's score under four settings, so the short pages can be given a bar as tight as the long ones'.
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
IDX = l384.IDX
KEY = [3, 7, 11, 17, 23, 5]
SETTINGS = [(25, 4), (16, 5), (12, 6), (8, 8)]
PAGES = [67, 71, 72, 38, 55, 16]


def score(ct, keys, QLOG, window, windows):
    halves = max(1, windows // 2)
    return cscreen.scores(ct, keys, QLOG, windows=windows, window=window,
                          spans=((0, halves), (halves, windows)))


def climb(ct, QLOG, window, windows, restarts=1024, sweeps=6, seed=440):
    rng = np.random.default_rng(seed)
    K = rng.integers(0, N, size=(restarts, 6)).astype(np.int32)
    best = float(score(ct, K, QLOG, window, windows).max())
    rows = np.repeat(np.arange(restarts), N)
    for _ in range(sweeps):
        for pos in range(6):
            cand = K[rows].copy()
            cand[np.arange(restarts * N), pos] = np.tile(np.arange(N), restarts)
            sc = score(ct, cand, QLOG, window, windows).reshape(restarts, N)
            K[:, pos] = np.argmax(sc, axis=1)
        sc = score(ct, K, QLOG, window, windows)
        best = max(best, float(sc.max()))
    return best


def plant(pages, nint=4):
    src = []
    for n in (9, 10, 11, 12):
        src += [IDX[c] for c in pages[n - 1] if c in IDX]
    pos = tuple(range(3, len(src) - 3, max(1, len(src) // max(1, nint))))[:nint]
    return np.asarray(l409.encipher(src[:300], KEY, np.random.default_rng(408), repair=0.02, interrupters=pos),
                      dtype=np.int64)


def main():
    QLOG = pscreen.mixture()
    pages = l384.m277.parse_master()
    out = {"settings": SETTINGS, "cells": []}
    pct = plant(pages)
    true_key = np.array([KEY], dtype=np.int32)
    print("plant %d runes" % len(pct), flush=True)
    for window, windows in SETTINGS:
        sig = float(score(pct, true_key, QLOG, window, windows)[0])
        print("setting window %2d x %d: plant's true key %.3f" % (window, windows, sig), flush=True)
        row = {"window": window, "windows": windows, "plant_signal": round(sig, 3), "pages": {}}
        for page in PAGES:
            ct = np.asarray([IDX[c] for c in pages[page - 1] if c in IDX], dtype=np.int64)
            val = climb(ct, QLOG, window, windows)
            ctl = climb(np.random.default_rng(4000 + page).permutation(ct), QLOG, window, windows)
            row["pages"][str(page)] = {"len": int(len(ct)), "climb": round(val, 3), "control": round(ctl, 3),
                                       "gap_to_signal": round(sig - val, 3)}
            print("   page %-3s len %-4d climb %8.3f  control %8.3f  gap to signal %6.3f"
                  % (page, len(ct), val, ctl, sig - val), flush=True)
        out["cells"].append(row)
    json.dump(out, open(os.path.join(HERE, "lane_440_windowlen.json"), "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
