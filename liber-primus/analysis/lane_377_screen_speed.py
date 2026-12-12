"""The screen costs about four microseconds per key; find out which part and how much can be taken off it.

Every key of the six- and seven-rune campaigns passes through the screen, so its cost is the campaign's cost: at
250 000 keys/s the L = 6 corpus takes hours and L = 7 takes three hours a page.  The inner loop decodes a window into
rune indices, combines four of them into a quadgram index, and gathers log-probabilities from a 707 281-entry table.
Three things are worth trying, and each is measured rather than assumed: replacing the modulo with a subtraction and a
where, keeping the decoded window in eight bits instead of thirty-two so the gathers move a quarter of the bytes, and
dropping the intermediate arrays that numpy allocates per window.
"""
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import qscreen  # noqa: E402

N = 29
W = 25
PREFIX = 100
SHIFTS = (0, 1)
KEYS = 262143


def tile(keys, n):
    k = keys.shape[1]
    reps = int(np.ceil(n / k)) + 1
    return np.tile(keys, (1, reps))[:, :n]


def screen_current(c, ext, QLOG):
    qm, qs = qscreen.QUAD_NULL
    n = min(len(c), PREFIX)
    total = np.zeros(ext.shape[0])
    for start in range(0, n - W, W):
        seg = c[start:start + W]
        best = np.full(ext.shape[0], -1e18)
        for sh in SHIFTS:
            a = start + sh
            p = (seg[None, :] - ext[:, a:a + W]).astype(np.int32) % N
            qg = QLOG[p[:, :-3] * N ** 3 + p[:, 1:-2] * N ** 2 + p[:, 2:-1] * N + p[:, 3:]].mean(axis=1)
            best = np.maximum(best, (qg - qm) / qs)
        total += best
    return total


def screen_nofloat(c, ext, QLOG):
    """sum the log-probabilities instead of averaging them, so no division per row is needed"""
    qm, qs = qscreen.QUAD_NULL
    n = min(len(c), PREFIX)
    total = np.zeros(ext.shape[0])
    scale = 1.0 / (qs * (W - 3))
    offset = qm * (W - 3)
    for start in range(0, n - W, W):
        seg = c[start:start + W]
        best = np.full(ext.shape[0], -1e18)
        for sh in SHIFTS:
            a = start + sh
            p = (seg[None, :] - ext[:, a:a + W]).astype(np.int16)
            p += (p < 0) * N
            qg = QLOG[p[:, :-3] * N ** 3 + p[:, 1:-2] * N ** 2 + p[:, 2:-1] * N + p[:, 3:]].sum(axis=1)
            best = np.maximum(best, qg)
        total += best
    return (total * scale - offset * scale * 3)


def screen_eight_bit(c, ext8, QLOG):
    """decode in eight bits: a 29x29 lookup for (ciphertext, key) -> plaintext keeps every gather small"""
    qm, qs = qscreen.QUAD_NULL
    lut = np.array([[(c - k) % N for k in range(N)] for c in range(N)], dtype=np.uint8)
    n = min(len(c), PREFIX)
    total = np.zeros(ext8.shape[0])
    scale = 1.0 / (qs * (W - 3))
    for start in range(0, n - W, W):
        seg = np.asarray(c[start:start + W], dtype=np.uint8)
        best = np.full(ext8.shape[0], -1e18)
        for sh in SHIFTS:
            a = start + sh
            p = lut[seg[None, :], ext8[:, a:a + W]]
            qg = QLOG[p[:, :-3].astype(np.int32) * N ** 3 + p[:, 1:-2].astype(np.int32) * N ** 2
                      + p[:, 2:-1].astype(np.int32) * N + p[:, 3:]].sum(axis=1)
            best = np.maximum(best, qg)
        total += best
    return total * scale


def main():
    QLOG = qscreen.quad_table()
    rng = np.random.default_rng(11)
    keys = rng.integers(0, N, size=(KEYS, 6)).astype(np.int16)
    ext = tile(keys, PREFIX + 3)
    ext8 = ext.astype(np.uint8)
    c = rng.integers(0, N, size=PREFIX + 3).astype(np.int16)
    out = {}
    for name, fn, arg in (("current", screen_current, ext), ("nofloat", screen_nofloat, ext),
                          ("eight_bit", screen_eight_bit, ext8)):
        t0 = time.time()
        sc = fn(c, arg, QLOG)
        dt = time.time() - t0
        out[name] = {"keys_per_s": int(KEYS / dt), "seconds": round(dt, 2), "first_scores": [round(float(x), 3) for x in sc[:3]]}
        print(name, out[name], flush=True)
    # the three must agree up to the standardisation, so compare their rankings and correlation
    a = screen_nofloat(c, ext, QLOG)
    b = screen_eight_bit(c, ext8, QLOG)
    out["agreement"] = {"corr_nofloat_eightbit": round(float(np.corrcoef(a, b)[0, 1]), 5),
                        "spearman_top1000_overlap": round(float(len(set(np.argsort(-a)[:1000]) &
                                                                    set(np.argsort(-b)[:1000])) / 1000), 3)}
    print(out["agreement"], flush=True)
    with open(os.path.join(m264.LP, "analysis", "lane_377_screen_speed.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
