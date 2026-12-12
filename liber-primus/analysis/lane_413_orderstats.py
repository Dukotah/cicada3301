"""Lane 413: can an order statistic over windows survive a page boundary without knowing where it is?

K-INST-45 showed a boundary inside the screened runes halves the margin and that neither summing two windows nor taking the best
window over the block helps.  Both fail for a reason that suggests a third way: the sum is diluted by the broken window, and the
maximum is inflated because its null may pick the luckiest of eight windows.  An intermediate order statistic - the second best
window, or the median - keeps a clean window in view while not letting one lucky window carry a random key.

Test that on the same plants: a six-rune key in book English with a second key taking over at runes 25, 40 and 90, windows of
twenty-five runes each taking their own phase, and five ways of combining them, against 60 000 random keys.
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
import pscreen  # noqa: E402
import qscreen  # noqa: E402

N = 29
IDX = l384.IDX
W = 25


def window_scores(ct, keys, QLOG, window=W):
    """(n_windows, n_keys) matrix of best-phase standardised scores"""
    qm, qs = qscreen.QUAD_NULL
    c = np.asarray(ct, dtype=np.int64)
    L = keys.shape[1]
    rows = []
    for start in range(0, max(1, len(c) - window + 1), window):
        seg = c[start:start + window]
        if len(seg) < 4:
            break
        best = np.full(keys.shape[0], -1e18)
        for ph in range(L):
            pos = (ph + np.arange(len(seg))) % L
            p = (seg[None, :] - keys[:, pos]) % N
            q = QLOG[p[:, :-3] * N ** 3 + p[:, 1:-2] * N ** 2 + p[:, 2:-1] * N + p[:, 3:]].mean(axis=1)
            best = np.maximum(best, (q - qm) / qs)
        rows.append(best)
    return np.stack(rows)


def combine(mat, how):
    if how == "mean":
        return mat.mean(axis=0)
    if how == "first two":
        return mat[:2].mean(axis=0)
    if how == "max":
        return mat.max(axis=0)
    if how == "second best":
        return np.sort(mat, axis=0)[-2]
    if how == "median":
        return np.median(mat, axis=0)
    raise ValueError(how)


def main():
    QLOG = pscreen.mixture()
    pages = l384.m277.parse_master()
    rng = np.random.default_rng(413)
    pl = [IDX[c] for c in pages[8] if c in IDX][:240]
    hows = ["first two", "mean", "max", "second best", "median"]
    out = {"null": 60000, "cells": {}}
    for tag, brk in (("clean", None), ("break 25", 25), ("break 40", 40), ("break 90", 90)):
        acc = {h: [] for h in hows}
        for trial in range(3):
            k1 = rng.integers(0, N, size=6)
            k2 = rng.integers(0, N, size=6)
            ct = (m409.encipher(pl, list(k1), rng, repair=0.02, interrupters=(3, 12, 26, 40))
                  if brk is None else m412.straddle(pl, k1, k2, brk, rng))
            keys = np.concatenate([k1[None, :], rng.integers(0, N, size=(60000, 6))], axis=0).astype(int)
            mat = window_scores(ct, keys, QLOG)
            for h in hows:
                sc = combine(mat, h)
                t, null = float(sc[0]), sc[1:]
                acc[h].append((t - null.mean()) / null.std())
        print("%-9s  " % tag + "  ".join("%s %5.1f" % (h[:9], float(np.mean(acc[h]))) for h in hows), flush=True)
        out["cells"][tag] = {h: round(float(np.mean(v)), 2) for h, v in acc.items()}
    json.dump(out, open(os.path.join(HERE, "lane_413_orderstats.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
