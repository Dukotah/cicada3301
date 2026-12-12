"""cscreen: pscreen.coarse compiled.

The coarse screen is the sweep's cost centre: 528 quadgram gathers a key, run 5.9e8 times a page.  In numpy that is 20 k
keys/s per core and six hours a page; the same statistic in a C loop is two orders faster, which is what makes a full-space
sweep of the body affordable at all.

    import cscreen
    QLOG = pscreen.mixture()
    sc = cscreen.scores(ct, keys, QLOG, windows=4, spans=((0, 2), (2, 4)))

The arrays are the same ones pscreen.coarse takes and the statistic is identical - analysis/bench_coarse3.py checks the two
agree key for key, and reports the speedup.
"""
import ctypes
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "coarse_kernel.c")
SO = os.path.join(HERE, "coarse_kernel.so")
N = 29
W = 25
_LIB = None


def build(force=False):
    """compile the kernel if the shared object is missing or older than its source"""
    if os.path.exists(SO) and not force and os.path.getmtime(SO) >= os.path.getmtime(SRC):
        return SO
    cmd = ["gcc", "-O3", "-march=native", "-fopenmp", "-shared", "-fPIC", "-o", SO, SRC]
    subprocess.run(cmd, check=True)
    return SO


def lib():
    global _LIB
    if _LIB is None:
        build()
        _LIB = ctypes.CDLL(SO)
        i, f, p = ctypes.c_int, ctypes.c_float, ctypes.POINTER(ctypes.c_int)
        _LIB.coarse_scores.argtypes = [p, i, i,
                                       p, p, p, i,
                                       ctypes.POINTER(ctypes.c_float), f, f,
                                       p, p, i,
                                       ctypes.POINTER(ctypes.c_float)]
        _LIB.coarse_scores.restype = None
    return _LIB


def _i32(a):
    return np.ascontiguousarray(a, dtype=np.int32)


def segments(ct, window=W, windows=4):
    """the windows pscreen.coarse scores: consecutive chunks of `window` runes, at most `windows` of them"""
    out = []
    c = np.asarray(ct, dtype=np.int64)
    for start in range(0, max(1, len(c) - window + 1), window):
        seg = c[start:start + window]
        if len(seg) < 4:
            break
        out.append(seg)
        if len(out) >= windows:
            break
    return out


def scores(ct, keys, QLOG, windows=4, spans=((0, 2), (2, 4)), window=W):
    import qscreen
    qm, qs = qscreen.QUAD_NULL
    segs = segments(ct, window, windows)
    keys = _i32(keys)
    n, L = keys.shape
    flat = np.concatenate(segs) if segs else np.zeros(0, np.int64)
    seg_off = np.cumsum([0] + [len(s) for s in segs[:-1]]).astype(np.int32)
    seg_len = np.array([len(s) for s in segs], dtype=np.int32)
    sspan_off, sspan_len = [], []
    if spans:
        for a, b in spans:
            if a < len(segs):
                sspan_off.append(a)
                sspan_len.append(min(b, len(segs)) - a)
    else:                                   # pscreen's default: sum over every window, i.e. here their mean
        sspan_off.append(0)
        sspan_len.append(len(segs))
    out = np.empty(n, dtype=np.float32)
    lib().coarse_scores(_i32(keys).ctypes.data_as(ctypes.POINTER(ctypes.c_int)), n, L,
                        _i32(flat).ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
                        _i32(seg_off).ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
                        _i32(seg_len).ctypes.data_as(ctypes.POINTER(ctypes.c_int)), len(segs),
                        np.ascontiguousarray(QLOG, dtype=np.float32).ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
                        float(qm), float(qs),
                        _i32(sspan_off).ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
                        _i32(sspan_len).ctypes.data_as(ctypes.POINTER(ctypes.c_int)), len(sspan_off),
                        out.ctypes.data_as(ctypes.POINTER(ctypes.c_float)))
    return out


def scores_min(ct, keys, QLOG, windows=4, window=W):
    """the same per-window scores, aggregated by the worst window a key touches

    K-INST-55 showed the mean-aggregated maximum is set by keys that fit part of a window; requiring every window to read
    well removes that class, so the maximum over a key space should fall much further than a real key's score does.
    """
    import qscreen
    qm, qs = qscreen.QUAD_NULL
    segs = segments(ct, window, windows)
    keys = _i32(keys)
    n, L = keys.shape
    flat = np.concatenate(segs) if segs else np.zeros(0, np.int64)
    seg_off = np.cumsum([0] + [len(s) for s in segs[:-1]]).astype(np.int32)
    seg_len = np.array([len(s) for s in segs], dtype=np.int32)
    out = np.empty(n, dtype=np.float32)
    f = lib().coarse_scores_min
    i, fp = ctypes.c_int, ctypes.POINTER(ctypes.c_float)
    ip = ctypes.POINTER(ctypes.c_int)
    f.argtypes = [ip, i, i, ip, ip, ip, i, fp, ctypes.c_float, ctypes.c_float, fp]
    f(keys.ctypes.data_as(ip), n, L,
      _i32(flat).ctypes.data_as(ip), _i32(seg_off).ctypes.data_as(ip), _i32(seg_len).ctypes.data_as(ip), len(segs),
      np.ascontiguousarray(QLOG, dtype=np.float32).ctypes.data_as(fp), float(qm), float(qs),
      out.ctypes.data_as(fp))
    return out


def scores_path(ct, keys, QLOG, windows=4, window=W, slack=1, dlo=None, dhi=None):
    """score a key by the best path of window phases that drifts at most one step a window

    The faults the body has each move the key one step, so a page's phases form a path, not a free choice per window; this
    keeps only the explanations a real page could produce (lane 430).
    """
    import qscreen
    qm, qs = qscreen.QUAD_NULL
    segs = segments(ct, window, windows)
    keys = _i32(keys)
    n, L = keys.shape
    flat = np.concatenate(segs) if segs else np.zeros(0, np.int64)
    seg_off = np.cumsum([0] + [len(s) for s in segs[:-1]]).astype(np.int32)
    seg_len = np.array([len(s) for s in segs], dtype=np.int32)
    out = np.empty(n, dtype=np.float32)
    f = lib().coarse_scores_path
    i, fp = ctypes.c_int, ctypes.POINTER(ctypes.c_float)
    ip = ctypes.POINTER(ctypes.c_int)
    lo = -slack if dlo is None else int(dlo)
    hi = slack if dhi is None else int(dhi)
    f.argtypes = [ip, i, i, ip, ip, ip, i, fp, ctypes.c_float, ctypes.c_float, i, i, fp]
    f(keys.ctypes.data_as(ip), n, L,
      _i32(flat).ctypes.data_as(ip), _i32(seg_off).ctypes.data_as(ip), _i32(seg_len).ctypes.data_as(ip), len(segs),
      np.ascontiguousarray(QLOG, dtype=np.float32).ctypes.data_as(fp), float(qm), float(qs), lo, hi,
      out.ctypes.data_as(fp))
    return out


def threads():
    return os.environ.get("OMP_NUM_THREADS", str(os.cpu_count()))


if __name__ == "__main__":
    sys.exit(0)
