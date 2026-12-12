"""Bench v2: replace the modulo by a conditional add, keep everything int16/uint8 until the index.

The modulo is the cost centre: (seg - k) % 29 on an (n, 25) matrix is n * 25 integer divisions per phase, and a phase is run
528 times a key.  Here the subtraction stays in int16 and the wrap is a masked add, the index is built with in-place
operations, and the table gather is done with np.take whose out= buffer is reused.
"""
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
import pscreen  # noqa: E402

N = 29
W = 25


def keys_of(idx, L=6):
    return np.stack(np.unravel_index(idx, (N,) * L), axis=1).astype(np.int16)


def chunks_of(ct, window=W, windows=4):
    out = []
    for start in range(0, max(1, len(ct) - window + 1), window):
        seg = ct[start:start + window]
        if len(seg) < 4:
            break
        out.append(seg)
        if len(out) >= windows:
            break
    return out


def coarse_v2(ct, keys, QLOG, spans=((0, 2), (2, 4)), windows=4, window=W):
    import qscreen
    qm, qs = qscreen.QUAD_NULL
    c = np.asarray(ct, dtype=np.int16)
    Lk = keys.shape[1]
    K = keys.astype(np.int16)
    n = keys.shape[0]
    segs = chunks_of(c, window, windows)
    mat = np.empty((len(segs), n), dtype=np.float32)
    QL = QLOG.astype(np.float32)
    idx = np.empty((n, window - 3), dtype=np.int32)
    acc = np.empty((n, window - 3), dtype=np.float32)
    best = np.empty(n, dtype=np.float32)
    for wi, seg in enumerate(segs):
        best[:] = -1e18
        for ph in range(Lk):
            pos = [(ph + i) % Lk for i in range(len(seg))]
            P = seg[None, :] - K[:, pos]
            np.add(P, np.int16(N), out=P, where=(P < 0))
            idx[:] = P[:, 0:-3]
            idx *= N
            idx += P[:, 1:-2]
            idx *= N
            idx += P[:, 2:-1]
            idx *= N
            idx += P[:, 3:]
            np.take(QL, idx, out=acc)
            q = acc.mean(axis=1)
            np.maximum(best, (q - qm) / qs, out=best)
        mat[wi] = best
    vals = [mat[a:b].mean(axis=0) for a, b in spans if a < mat.shape[0]]
    return np.max(np.stack(vals), axis=0)


def main():
    pages = l384.m277.parse_master()
    ct = np.array([l384.IDX[ch] for ch in pages[15] if ch in l384.IDX], dtype=np.int64)
    QLOG = pscreen.mixture()
    n = 20000
    keys = keys_of(np.arange(0, n, dtype=np.int64))
    t0 = time.time()
    a = pscreen.coarse(ct, keys, QLOG, windows=4, spans=((0, 2), (2, 4)))
    t1 = time.time()
    b = coarse_v2(ct, keys, QLOG)
    t2 = time.time()
    print("pscreen  %.2f s  %.0f keys/s" % (t1 - t0, n / (t1 - t0)), flush=True)
    print("coarse_v2 %.2f s  %.0f keys/s  speedup %.2fx" % (t2 - t1, n / (t2 - t1), (t1 - t0) / (t2 - t1)), flush=True)
    print("corr %.8f  maxdiff %.6f" % (np.corrcoef(a, b)[0, 1], np.abs(a - b).max()), flush=True)
    print("top-20 identical:", np.array_equal(np.argsort(-a)[:20], np.argsort(-b)[:20]), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
