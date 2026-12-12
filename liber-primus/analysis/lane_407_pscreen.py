"""Lane 407: the corrected screen as a module - does it work end to end, and what does a corrected sweep cost?

pscreen.py is K-INST-41's configuration: two twenty-five-rune windows, each taking the best phase of the key, on a plaintext
model that is half KJV and half the book's own prose.  This lane smoke-tests it through the whole chain on a planted six-rune
key whose first interrupter falls in the opening - the case the rig's own screen cannot see - and measures its throughput so
the price of a corrected sweep is known rather than guessed.

Chain: screen 100 000 random keys plus the true one, keep the best 2 000, re-rank those with the same screen over the whole
page, then confirm the winner with qforward.  Throughput is reported per 10^6 screened keys.
"""
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
import lane_401_qforward_six as m401  # noqa: E402
import pscreen  # noqa: E402
import qforward  # noqa: E402

N = 29
IDX = l384.IDX


def main():
    QLOG = pscreen.mixture()
    pages = l384.m277.parse_master()
    rng = np.random.default_rng(407)
    pl = [IDX[c] for c in pages[8] if c in IDX][:240]
    out = {"null": 100_000, "cells": {}}
    for trial, first in enumerate((0, 4, 12, 40)):
        true = rng.integers(0, N, size=6)
        pos = sorted({first, first + 9, first + 21, first + 33} & set(range(len(pl))))
        ct = m401.encipher(pl, list(true), rng=rng, repair=0.02, interrupter_positions=tuple(pos))
        keys = np.concatenate([true[None, :], rng.integers(0, N, size=(100_000, 6))], axis=0).astype(int)
        t0 = time.time()
        sc = pscreen.coarse(ct, keys, QLOG)
        dt = time.time() - t0
        t, null = float(sc[0]), sc[1:]
        z = (t - null.mean()) / null.std()
        rank = int(1 + (null > t).sum())
        # re-rank the best 2 000 over the whole page, then confirm
        keep = np.argsort(-sc)[:2000]
        sc2 = pscreen.coarse(ct, keys[keep], QLOG, windows=8)
        win = int(keep[int(np.argmax(sc2))])
        conf = qforward.forward_marginal([int(x) for x in ct], [int(x) for x in keys[win]], QLOG)
        conf_true = qforward.forward_marginal([int(x) for x in ct], [int(x) for x in true], QLOG)
        print("first interrupter %2d  z %5.1f  rank %5d of 100001  |  whole-page winner is true: %s  |  %.0f ms/100k (%f s)"
              % (first, z, rank, keys[win].tolist() == true.tolist(), dt * 1e3, dt), flush=True)
        out["cells"]["%d" % first] = {"z": round(float(z), 2), "rank": rank, "winner_true": bool(keys[win].tolist() == true.tolist()),
                                      "qforward_true": round(conf_true, 3), "qforward_winner": round(conf, 3),
                                      "seconds_per_100k": round(dt, 3)}
    print("throughput: %.2f s per 10^6 keys = %.1f days for the 5.9e8 six-rune space, per page"
          % (np.mean([c["seconds_per_100k"] for c in out["cells"].values()]) * 10,
             np.mean([c["seconds_per_100k"] for c in out["cells"].values()]) * 10 * 594823381 / 1e6 / 86400), flush=True)
    json.dump(out, open(os.path.join(HERE, "lane_407_pscreen.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
