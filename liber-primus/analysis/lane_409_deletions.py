"""Lane 409: the other direction of the same fault - dropped runes.

An interrupter adds a rune that consumes no key step, so the key falls behind the text by one per interrupter (K-COR-81).  The
mirror case is a dropped rune: the key advances and nothing is written, so the key runs ahead by one.  K-OPEN-10 records that
a global alignment search for the deletion class was never done, and the screens assume no deletions at all.

A window that picks its own phase should absorb both, since each fault shifts the phase by one and a twenty-five-rune window
tolerates a small drift inside itself.  Test that on plantings: a six-rune key in book English with interrupters, with
deletions at three rates, and with both, scored by the rigid prefix screen and by pscreen's two windows against 60 000 random
keys.  What matters is where z falls below the point that keeps the key inside a pool.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
import pscreen  # noqa: E402

N = 29
IDX = l384.IDX


def encipher(pl, key, rng, repair=0.0, interrupters=(), drop_rate=0.0):
    L = len(key)
    out, kp, prev = [], 0, None
    for i, p in enumerate(pl):
        if i in interrupters:
            out.append(0)
            continue
        if p == prev and repair and rng.random() < repair * N:
            out.append(int(rng.integers(0, N)))
            kp += 1
            continue
        if drop_rate and rng.random() < drop_rate:
            kp += 1                      # the rune is written nowhere; the key still turns
            prev = p
            continue
        out.append(int((p + key[kp % L]) % N))
        kp += 1
        prev = p
    return np.array(out, dtype=np.int64)


def main():
    QLOG = pscreen.mixture()
    pages = l384.m277.parse_master()
    rng = np.random.default_rng(409)
    pl = [IDX[c] for c in pages[8] if c in IDX][:240]
    out = {"null": 60000, "cells": {}}
    cases = [("clean", dict()),
             ("4 interrupters early", dict(interrupters=(3, 12, 26, 40))),
             ("2% dropped", dict(drop_rate=0.02)),
             ("5% dropped", dict(drop_rate=0.05)),
             ("interrupters + 2% dropped", dict(interrupters=(3, 12, 26, 40), drop_rate=0.02))]
    for tag, kw in cases:
        zs_r, zs_p = [], []
        for trial in range(3):
            true = rng.integers(0, N, size=6)
            ct = encipher(pl, list(true), rng, repair=0.02, **kw)
            keys = np.concatenate([true[None, :], rng.integers(0, N, size=(60000, 6))], axis=0).astype(int)
            for name, sc in (("rigid", pscreen.coarse(ct, keys, QLOG, windows=1)),
                             ("pscreen", pscreen.coarse(ct, keys, QLOG, windows=2))):
                t, null = float(sc[0]), sc[1:]
                z = (t - null.mean()) / null.std()
                (zs_r if name == "rigid" else zs_p).append(z)
        print("%-28s len %3d  rigid z %5.1f  pscreen z %5.1f  (mean of 3)" % (tag, len(ct), float(np.mean(zs_r)),
                                                                            float(np.mean(zs_p))), flush=True)
        out["cells"][tag] = {"rigid_z": round(float(np.mean(zs_r)), 2), "pscreen_z": round(float(np.mean(zs_p)), 2),
                             "len": int(len(ct))}
    json.dump(out, open(os.path.join(HERE, "lane_409_deletions.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
