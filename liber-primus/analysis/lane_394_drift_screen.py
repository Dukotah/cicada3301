"""Lane 394: does a screen that tolerates phase drift recover what the rigid one loses?

The screens the current sweeps use score a hundred-rune prefix of a block with the key tiled at a fixed phase, allowing at
most two shifts per window.  On 03.jpg that decode is right for the first 48 runes and wrong after, because the page's first
interrupter costs the key a step (K-COR-81).  So the instrument is measuring a page whose true key it can recognise only in
its opening - and if the drift destroys the margin, no key search of any length can succeed on such a page.

The test is direct, on the real page with its real key: score the true key against random keys of the same length under the
rigid screen and under a screen that lets each twenty-five-rune window pick its own phase from all eight of the key's
rotations, and compare the margin.  The lenient screen is not a search - it is the upper bound the drift-tolerant question
needs, since a per-window phase is exactly what the interrupters hand out.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
import qscreen  # noqa: E402
from lp import corpus  # noqa: E402

N = 29
IDX = l384.IDX
W = 25


def page_runes(label):
    p = corpus.page_by_label(label)
    return "".join(ch for ch in p["runes"] if ch in IDX)


def score_windows(ct, K, sign, QLOG, shifts, nwin):
    """sum over windows of the best standardised quadgram among the allowed phase shifts"""
    n = len(ct)
    qm, qs = qscreen.QUAD_NULL
    total = np.zeros(K.shape[0])
    used = 0
    for start in range(0, max(1, n - W + 1), W):
        seg = ct[start:start + W]
        best = np.full(K.shape[0], -1e18)
        for sh in shifts:
            a = start + sh
            pos = (a + np.arange(W)) % K.shape[1]
            tile = K[:, pos]
            p = (seg[None, :] - tile) % N if sign < 0 else (seg[None, :] + tile) % N
            q = QLOG[p[:, :-3] * N ** 3 + p[:, 1:-2] * N ** 2 + p[:, 2:-1] * N + p[:, 3:]].mean(axis=1)
            best = np.maximum(best, (q - qm) / qs)
        total += best
        used += 1
        if used >= nwin:
            break
    return total


def main():
    QLOG = qscreen.quad_table()
    rng = np.random.default_rng(505)
    out = {}
    for label, keyname, sign in (("03.jpg", "DIUINITY", -1), ("14.jpg", "FIRFUMFERENFE", -1)):
        ct = np.array([IDX[c] for c in page_runes(label)], dtype=np.int64)
        true = l384.names_to_idx(keyname)
        L = len(true)
        keys = np.concatenate([true[None, :], rng.integers(0, N, size=(2000, L))], axis=0)
        out[label] = {"len": int(len(ct)), "L": L, "keys": keyname}
        print("%s: %d runes, key %s (%d)" % (label, len(ct), keyname, L), flush=True)
        for nwin, tag in ((4, "prefix 100"), (99, "whole page")):
            rigid2 = score_windows(ct, keys, sign, QLOG, (0, 1), nwin)
            rigid1 = score_windows(ct, keys, sign, QLOG, (0,), nwin)
            drift = score_windows(ct, keys, sign, QLOG, tuple(range(L)), nwin)
            for name, sc in (("rigid shift 0", rigid1), ("rigid shifts 0-1", rigid2), ("phase free 0-%d" % (L - 1), drift)):
                t, null = float(sc[0]), sc[1:]
                z = (t - null.mean()) / null.std()
                rank = int(1 + (null > t).sum())
                print("   %-10s %-17s true %7.2f  null %6.2f +- %.2f  z %6.2f  rank %d of 2001"
                      % (tag, name, t, null.mean(), null.std(), z, rank), flush=True)
                out[label][tag + "|" + name] = {"true": round(t, 3), "null_mean": round(float(null.mean()), 3),
                                                "null_sd": round(float(null.std()), 3), "z": round(float(z), 2),
                                                "rank": rank}
    json.dump(out, open(os.path.join(HERE, "lane_394_drift_screen.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
