"""Lane 406: how cheap can the phase-free screen be and still rescue an early interrupter?

K-INST-39 established that the phase-free screen holds a planted six-rune key at z 18 to 27 on pages whose interrupters sit in
the opening, and K-INST-40 that widening the rigid pool cannot rescue such a page.  But the phase-free screen as measured -
four twenty-five-rune windows, each trying all six phases - costs about five times the rig's rigid hundred-rune screen, and a
full sweep of 5.9e8 keys cannot pay that for forty-two pages.

So measure the variants against each other on the hard plantings: one window's worth (two windows, fifty runes) rather than
four, and each window carrying the standardised quadgram mean.  The question is whether two windows still clear a margin wide
enough that a true key survives a keep of a few hundred, and what each variant costs in quadgram lookups per key.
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
import lane_403_pool as m403  # noqa: E402
import qscreen  # noqa: E402

N = 29
IDX = l384.IDX
W = 25


def screen(ct, K, QLOG, windows=4, phases=None, prefix=100):
    """sum over windows of the best standardised quadgram among the allowed phases; cost = windows*phases*(W-3) lookups"""
    L = K.shape[1]
    phases = range(L) if phases is None else phases
    qm, qs = qscreen.QUAD_NULL
    c = ct[:prefix]
    total = np.zeros(K.shape[0])
    used = 0
    for start in range(0, max(1, len(c) - W + 1), W):
        seg = c[start:start + W]
        if len(seg) < 4:
            break
        best = np.full(K.shape[0], -1e18)
        for ph in phases:
            pos = (ph + np.arange(len(seg))) % L
            p = (seg[None, :] - K[:, pos]) % N
            q = QLOG[p[:, :-3] * N ** 3 + p[:, 1:-2] * N ** 2 + p[:, 2:-1] * N + p[:, 3:]].mean(axis=1)
            best = np.maximum(best, (q - qm) / qs)
        total += best
        used += 1
        if used >= windows:
            break
    return total


def main():
    pages = l384.m277.parse_master()
    rng = np.random.default_rng(406)
    mix = m403.book_mix(0.5)
    pl = [IDX[c] for c in pages[8] if c in IDX][:240]
    variants = [("rigid 1 window 1 phase", dict(windows=1, phases=[0])),
                ("2 windows, 2 phases", dict(windows=2, phases=[0, 1])),
                ("2 windows, all phases", dict(windows=2)),
                ("4 windows, all phases", dict(windows=4))]
    out = {"cells": {}, "null": 60000}
    for trial in range(6):
        true = rng.integers(0, N, size=6)
        pos = sorted(rng.choice(40, size=4, replace=False).tolist())
        ct = m401.encipher(pl, list(true), rng=rng, repair=0.02, interrupter_positions=tuple(pos))
        keys = np.concatenate([true[None, :], rng.integers(0, N, size=(60000, 6))], axis=0).astype(int)
        line = ["trial %d first %2d:" % (trial, pos[0])]
        for name, kw in variants:
            sc = screen(ct, keys, mix, **kw)
            t, null = float(sc[0]), sc[1:]
            z = (t - null.mean()) / null.std()
            cost = kw.get("windows", 4) * len(kw.get("phases", range(6))) * 22
            line.append("%s z %5.1f (%d)" % (name.split()[0][:6], z, cost))
            out["cells"]["%d/%s" % (trial, name)] = {"z": round(float(z), 2), "cost": cost,
                                                     "first_interrupter": pos[0]}
        print("  ".join(line), flush=True)
    for name, _ in variants:
        zs = [v["z"] for k, v in out["cells"].items() if k.endswith(name)]
        cost = [v["cost"] for k, v in out["cells"].items() if k.endswith(name)][0]
        print("%-26s cost %4d lookups  z: min %5.1f median %5.1f max %5.1f"
              % (name, cost, min(zs), float(np.median(zs)), max(zs)), flush=True)
    json.dump(out, open(os.path.join(HERE, "lane_406_screen_cost.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
