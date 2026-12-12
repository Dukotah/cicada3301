"""Lane 414: is the cheapest fix for the straddle simply to screen several spans of the block and take the best?

K-INST-45 leaves the campaign blind to a block whose page boundary falls inside the fifty runes it scores, and lane 413 showed
no order statistic over windows fixes it.  But the whole block is about 250 runes and a boundary comes every ~180, so some pair
of adjacent windows inside the block is likely clean: score three spans - runes 0-50, 50-100 and 100-150 - each as a two-window
sum, and take the best of the three, with the null built by the same rule so the cost of choosing is paid in the comparison.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
import lane_409_deletions as m409  # noqa: E402
import lane_412_straddle as m412  # noqa: E402
import lane_413_orderstats as m413  # noqa: E402
import pscreen  # noqa: E402

N = 29
IDX = l384.IDX


def best_span(mat, spans=((0, 2), (2, 4), (4, 6))):
    """mat is (n_windows, n_keys); score each span by its mean and take the best"""
    vals = [mat[a:b].mean(axis=0) for a, b in spans if a < mat.shape[0]]
    return np.max(np.stack(vals), axis=0)


def main():
    QLOG = pscreen.mixture()
    pages = l384.m277.parse_master()
    rng = np.random.default_rng(414)
    pl = [IDX[c] for c in pages[8] if c in IDX][:240]
    out = {"null": 60000, "cells": {}}
    for tag, brk in (("clean", None), ("break 25", 25), ("break 40", 40), ("break 60", 60), ("break 90", 90)):
        accs = {"first two": [], "best of three spans": [], "best of six spans": []}
        for trial in range(3):
            k1 = rng.integers(0, N, size=6)
            k2 = rng.integers(0, N, size=6)
            ct = (m409.encipher(pl, list(k1), rng, repair=0.02, interrupters=(3, 12, 26, 40))
                  if brk is None else m412.straddle(pl, k1, k2, brk, rng))
            keys = np.concatenate([k1[None, :], rng.integers(0, N, size=(60000, 6))], axis=0).astype(int)
            mat = m413.window_scores(ct, keys, QLOG)
            spans3 = ((0, 2), (2, 4), (4, 6))
            spans6 = ((0, 2), (1, 3), (2, 4), (3, 5), (4, 6), (5, 7))
            for name, sc in (("first two", mat[:2].mean(axis=0)), ("best of three spans", best_span(mat, spans3)),
                             ("best of six spans", best_span(mat, spans6))):
                t, null = float(sc[0]), sc[1:]
                accs[name].append((t - null.mean()) / null.std())
        print("%-9s  " % tag + "  ".join("%-19s %5.1f" % (k, float(np.mean(v))) for k, v in accs.items()), flush=True)
        out["cells"][tag] = {k: round(float(np.mean(v)), 2) for k, v in accs.items()}
    json.dump(out, open(os.path.join(HERE, "lane_414_spans.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
