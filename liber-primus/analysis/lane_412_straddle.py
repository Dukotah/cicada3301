"""Lane 412: what a page boundary inside the screened window costs, and whether a max-over-windows screen recovers it.

K-COR-71 established that the master transcription's page marks are not the book's pages: 52 of 73 marks fall inside an image
page and 10 blocks straddle two images.  A block of about 250 runes therefore contains one or two real page boundaries, and if
one falls inside the fifty runes pscreen scores, the key that decodes the block's opening is not the key of its second half -
so the screen is averaging two different key streams.

Test it directly: plant a key in book English up to a point, then continue the ciphertext under a *different* key, which is what
a straddling block looks like.  Compare pscreen's two-window sum against a variant that takes the best single window over the
whole block (which survives a straddle as long as one window lies inside a page), on both clean and straddled plantings, against
60 000 random keys.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
import lane_401_qforward_six as m401  # noqa: E402
import lane_409_deletions as m409  # noqa: E402
import pscreen  # noqa: E402
import qscreen  # noqa: E402

N = 29
IDX = l384.IDX
W = 25


def max_window(ct, keys, QLOG, window=W):
    """best single window over the whole block, each window taking its own phase"""
    qm, qs = qscreen.QUAD_NULL
    c = np.asarray(ct, dtype=np.int64)
    L = keys.shape[1]
    best_all = np.full(keys.shape[0], -1e18)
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
        best_all = np.maximum(best_all, best)
    return best_all


def straddle(pl, key, key2, break_at, rng):
    left = m409.encipher(pl[:break_at], list(key), rng, repair=0.02, interrupters=(3, 12))
    right = m409.encipher(pl[break_at:], list(key2), rng, repair=0.02, interrupters=(5, 19))
    return np.concatenate([left, right])


def main():
    QLOG = pscreen.mixture()
    pages = l384.m277.parse_master()
    rng = np.random.default_rng(412)
    pl = [IDX[c] for c in pages[8] if c in IDX][:240]
    out = {"null": 60000, "cells": {}}
    cases = [("clean", None), ("break at 25", 25), ("break at 40", 40), ("break at 90", 90)]
    for tag, brk in cases:
        zs = {"pscreen 2 win": [], "max window": []}
        for trial in range(3):
            k1 = rng.integers(0, N, size=6)
            k2 = rng.integers(0, N, size=6)
            ct = (m409.encipher(pl, list(k1), rng, repair=0.02, interrupters=(3, 12, 26, 40))
                  if brk is None else straddle(pl, k1, k2, brk, rng))
            keys = np.concatenate([k1[None, :], rng.integers(0, N, size=(60000, 6))], axis=0).astype(int)
            for name, fn in (("pscreen 2 win", lambda c, k: pscreen.coarse(c, k, QLOG, windows=2)),
                             ("max window", lambda c, k: max_window(c, k, QLOG))):
                sc = fn(ct, keys)
                t, null = float(sc[0]), sc[1:]
                zs[name].append((t - null.mean()) / null.std())
        print("%-13s len %3d  pscreen z %5.1f   max-window z %5.1f"
              % (tag, len(ct), float(np.mean(zs["pscreen 2 win"])), float(np.mean(zs["max window"]))), flush=True)
        out["cells"][tag] = {k: round(float(np.mean(v)), 2) for k, v in zs.items()}
    json.dump(out, open(os.path.join(HERE, "lane_412_straddle.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
