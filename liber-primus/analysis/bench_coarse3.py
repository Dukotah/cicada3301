"""Bench 3: does the compiled kernel reproduce pscreen.coarse, and how much faster is it?

Agreement is the point: the sweep's pool has to stay the pool the numpy version would have kept.
"""
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import cscreen  # noqa: E402
import lane_384_phrase_keys as l384  # noqa: E402
import pscreen  # noqa: E402

N = 29
L = 6


def keys_of(idx):
    return np.stack(np.unravel_index(idx, (N,) * L), axis=1).astype(np.int16)


def main():
    pages = l384.m277.parse_master()
    ct = np.array([l384.IDX[ch] for ch in pages[15] if ch in l384.IDX], dtype=np.int64)
    QLOG = pscreen.mixture()
    print("page 16, %d runes" % len(ct), flush=True)
    n = 20000
    keys = keys_of(np.arange(0, n, dtype=np.int64))
    t0 = time.time()
    a = pscreen.coarse(ct, keys, QLOG, windows=4, spans=((0, 2), (2, 4)))
    t1 = time.time()
    b = cscreen.scores(ct, keys, QLOG, windows=4, spans=((0, 2), (2, 4)))
    t2 = time.time()
    print("numpy   %.2f s  %.0f keys/s" % (t1 - t0, n / (t1 - t0)), flush=True)
    print("cscreen %.2f s  %.0f keys/s  speedup %.1fx" % (t2 - t1, n / max(1e-9, t2 - t1),
                                                         (t1 - t0) / max(1e-9, t2 - t1)), flush=True)
    r = np.corrcoef(a, b)[0, 1]
    print("corr %.9f  maxdiff %.7f  top20 identical %s" % (r, np.abs(a - b).max(),
                                                           np.array_equal(np.argsort(-a)[:20], np.argsort(-b)[:20])),
          flush=True)
    # a wider batch, all threads
    n2 = 400000
    keys2 = keys_of(np.arange(0, n2, dtype=np.int64))
    t3 = time.time()
    c = cscreen.scores(ct, keys2, QLOG, windows=4, spans=((0, 2), (2, 4)))
    t4 = time.time()
    print("cscreen %d keys  %.2f s  %.0f keys/s  (OMP_NUM_THREADS=%s)"
          % (n2, t4 - t3, n2 / (t4 - t3), os.environ.get("OMP_NUM_THREADS", "unset")), flush=True)
    print("pool sanity: max %.3f  top key %s" % (c.max(), l384.translit(np.array(keys2[int(np.argmax(c))]))), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
