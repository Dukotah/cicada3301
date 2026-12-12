"""Lane 404: the campaign's screen is blind to a page whose first interrupter falls early, and a phase-free screen is not.

Lane 403 measured the prefix screen on planted six-rune keys: z about 29 honestly and about 28 with the body's repair channel,
which implies the true key is the best key of the whole 5.9e8 space, but z 0.29, 1.57 and 19.05 for the same key with four
interrupters inserted - and the spread is entirely a matter of where the first interrupter falls, since a fixed phase is wrong
from that position onward.

So test the instrument that tolerates it: score each twenty-five-rune window with whichever of the key's six phases reads best,
sum the windows (K-INST-33 measured this on the solved pages), and put the same planted ciphertexts through it. Six plantings
per channel so the interrupter positions vary, 100 000 random keys, both plaintext tables. What decides the campaign is whether
the interrupted cases come back to z near 20, which keeps the key inside a pool of 300.
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
import lane_401_qforward_six as m401  # noqa: E402
import lane_403_pool as m403  # noqa: E402
import qscreen  # noqa: E402

N = 29
IDX = l384.IDX
M_SPACE = 29 ** 6
W = 25


def rigid_prefix(ct, K, QLOG, prefix=100):
    return m403.rigid_prefix(ct, K, QLOG, prefix)


def phase_free(ct, K, QLOG, prefix=100, window=W):
    """sum over windows of the best standardised quadgram among the key's phases"""
    qm, qs = qscreen.QUAD_NULL
    c = ct[:prefix]
    L = K.shape[1]
    total = np.zeros(K.shape[0])
    for start in range(0, max(1, len(c) - W + 1), window):
        seg = c[start:start + window]
        best = np.full(K.shape[0], -1e18)
        for ph in range(L):
            pos = (ph + np.arange(len(seg))) % L
            p = (seg[None, :] - K[:, pos]) % N
            if p.shape[1] < 4:
                continue
            q = QLOG[p[:, :-3] * N ** 3 + p[:, 1:-2] * N ** 2 + p[:, 2:-1] * N + p[:, 3:]].mean(axis=1)
            best = np.maximum(best, (q - qm) / qs)
        total += best
    return total


def gauss_tail_rank(z, space=M_SPACE):
    return space * 0.5 * math.erfc(z / math.sqrt(2))


def main():
    pages = l384.m277.parse_master()
    rng = np.random.default_rng(404)
    tables = {"kjv": np.log(np.exp(qscreen.quad_table()) / np.exp(qscreen.quad_table()).sum()),
              "mix0.5": m403.book_mix(0.5)}
    pl = [IDX[c] for c in pages[8] if c in IDX][:240]
    NUL = 100_000
    out = {"cells": {}, "space": M_SPACE, "null_size": NUL}
    for trial in range(6):
        true = rng.integers(0, N, size=6)
        pos = sorted(rng.choice(len(pl), size=4, replace=False).tolist())
        ct = m401.encipher(pl, list(true), rng=rng, repair=0.02, interrupter_positions=tuple(pos))
        keys = np.concatenate([true[None, :], rng.integers(0, N, size=(NUL, 6))], axis=0).astype(int)
        for name, QLOG in tables.items():
            for scr, fn in (("rigid", rigid_prefix), ("phase-free", phase_free)):
                sc = fn(ct, keys, QLOG)
                t, null = float(sc[0]), sc[1:]
                z = (t - null.mean()) / null.std()
                print("trial %d first interrupter %3d  %-7s %-10s z %6.2f  implied keep %12.0f"
                      % (trial, pos[0], name, scr, z, gauss_tail_rank(z)), flush=True)
                out["cells"]["%d/%s/%s" % (trial, name, scr)] = {"z": round(float(z), 2), "first_interrupter": pos[0],
                                                                  "implied_keep": float("%.0f" % gauss_tail_rank(z))}
    for name in tables:
        for scr in ("rigid", "phase-free"):
            zs = [v["z"] for k, v in out["cells"].items() if k.endswith("%s/%s" % (name, scr))]
            print("%-7s %-10s z: min %6.2f  median %6.2f  max %6.2f" % (name, scr, min(zs), float(np.median(zs)), max(zs)),
                  flush=True)
    json.dump(out, open(os.path.join(HERE, "lane_404_phasescreen.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
