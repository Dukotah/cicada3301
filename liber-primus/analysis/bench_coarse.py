"""Bench: can the coarse screen go faster than 20 k keys/s per core?

Compares pscreen.coarse (windows=4, spans) against a leaner implementation that keeps everything int32/float32 and folds the
window's quadgrams offset by offset instead of materialising an (n, 22) index matrix.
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
L = 6
W = 25


def keys_of(idx, L=L):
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


def coarse_fast(ct, keys, QLOG, spans=((0, 2), (2, 4)), windows=4, window=W):
    """same statistic as pscreen.coarse, int32 throughout, offset-at-a-time accumulation"""
    import qscreen
    qm, qs = qscreen.QUAD_NULL
    c = np.asarray(ct, dtype=np.int32)
    Lk = keys.shape[1]
    K = keys.astype(np.int32)
    segs = chunks_of(c, window, windows)
    mat = np.empty((len(segs), keys.shape[0]), dtype=np.float32)
    QL = QLOG.astype(np.float32)
    for wi, seg in enumerate(segs):
        best = np.full(keys.shape[0], -1e18, dtype=np.float32)
        idx = np.empty(keys.shape[0], dtype=np.int32)
        acc = np.zeros(keys.shape[0], dtype=np.float32)
        nq = len(seg) - 3
        for ph in range(Lk):
            pos = [(ph + i) % Lk for i in range(len(seg))]
            kv = [K[:, p] for p in pos]
            acc[:] = 0.0
            for j in range(nq):
                idx[:] = seg[j] - kv[j]
                idx %= N
                idx *= N
                idx += (seg[j + 1] - kv[j + 1]) % N
                idx *= N
                idx += (seg[j + 2] - kv[j + 2]) % N
                idx *= N
                idx += (seg[j + 3] - kv[j + 3]) % N
                acc += QL[idx]
            q = acc / nq
            np.maximum(best, (q - qm) / qs, out=best)
        mat[wi] = best
    vals = [mat[a:b].mean(axis=0) for a, b in spans if a < mat.shape[0]]
    return np.max(np.stack(vals), axis=0)


def main():
    pages = l384.m277.parse_master()
    ct = np.array([l384.IDX[ch] for ch in pages[15] if ch in l384.IDX], dtype=np.int64)
    QLOG = pscreen.mixture()
    print("page 16 len", len(ct), flush=True)
    n = 20000
    idx = np.arange(0, n, dtype=np.int64)
    keys = keys_of(idx)
    t0 = time.time()
    a = pscreen.coarse(ct, keys, QLOG, windows=4, spans=((0, 2), (2, 4)))
    t1 = time.time()
    b = coarse_fast(ct, keys, QLOG)
    t2 = time.time()
    print("pscreen   %.2f s  %.0f keys/s" % (t1 - t0, n / (t1 - t0)), flush=True)
    print("coarse_fast %.2f s  %.0f keys/s" % (t2 - t1, n / (t2 - t1)), flush=True)
    d = np.abs(a[:200] - b[:200])
    print("max abs diff on 200 keys: %.6f   corr %.6f" % (d.max(), np.corrcoef(a, b)[0, 1]), flush=True)
    print("top-5 agree:", np.array_equal(np.argsort(-a)[:5], np.argsort(-b)[:5]), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
