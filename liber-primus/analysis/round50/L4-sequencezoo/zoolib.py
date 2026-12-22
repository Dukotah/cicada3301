"""R50-L4 Python glue for zoo.so (run under WSL python3: numpy + ctypes only)."""
import ctypes as C
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "data")
N = 29
LMSZ = N ** 3 + N ** 2 + N
LMAXZ = 4096
NBINS = 600          # z histogram: bins of 0.05 from -10 to +20
_lib = None


def lib():
    global _lib
    if _lib is None:
        _lib = C.CDLL(os.path.join(HERE, "bin", "zoo.so"))
        _lib.decode.restype = C.c_double
        _lib.decode.argtypes = [C.c_void_p, C.c_int, C.c_int, C.c_void_p, C.c_int, C.c_int, C.c_int, C.c_int,
                                C.c_int, C.c_void_p, C.c_int, C.c_int, C.c_int, C.c_void_p, C.c_void_p, C.c_void_p]
        _lib.scan.restype = None
        _lib.scan.argtypes = [C.c_void_p, C.c_int, C.c_void_p, C.c_int, C.c_void_p, C.c_int, C.c_void_p, C.c_void_p,
                              C.c_int, C.c_int, C.c_int, C.c_int, C.c_int, C.c_int, C.c_int, C.c_int, C.c_void_p,
                              C.c_void_p, C.c_double, C.c_int, C.c_void_p, C.c_void_p, C.c_void_p, C.c_void_p, C.c_int]
    return _lib


def p(a):
    return a.ctypes.data


def load():
    ct = np.fromfile(os.path.join(D, "ct.bin"), np.int8)
    starts = np.fromfile(os.path.join(D, "starts.bin"), np.int32)
    lm = np.fromfile(os.path.join(D, "lm.bin"), np.float32)
    meta = json.load(open(os.path.join(D, "meta.json")))
    return ct, starts, lm, meta


def oeis_keys():
    return np.fromfile(os.path.join(D, "oeis_keys.bin"), np.int8), np.fromfile(os.path.join(D, "oeis_off.bin"),
                                                                                  np.int64)


def pack(keylist):
    off = np.zeros(len(keylist) + 1, np.int64)
    off[1:] = np.cumsum([len(k) for k in keylist])
    return np.ascontiguousarray(np.concatenate(keylist).astype(np.int8)), off


def decode(ct, start, key, j0, s, vm1, intr, lm, reg, lcap, W=8, counts=False):
    key = np.ascontiguousarray(key, np.int8)
    ct = np.ascontiguousarray(ct, np.int8)
    Lo = C.c_int(0)
    jo = C.c_int(0)
    cnt = np.zeros(N, np.int32)
    ll = lib().decode(p(ct), len(ct), int(start), p(key), len(key), int(j0), int(s), int(vm1), int(intr),
                      lm.ctypes.data + reg * LMSZ * 4, int(lcap), W, int(counts), C.byref(Lo), p(cnt), C.byref(jo))
    return ll, Lo.value, cnt, jo.value


def scan(ct, starts, lm, keys, off, k0, k1, offmax, lcap, lmin, W, intr_max, vm1_max, mu=None, sd=None,
         calib=False, nreg=2, abz=-1000.0):
    nk = k1 - k0
    best = np.full(nk * 8, -1e9, np.float32)
    arg = np.full(nk * 8, -1, np.int64)
    hist = np.zeros(2 * NBINS, np.int64)
    acc = np.zeros(nreg * 2 * LMAXZ * 3, np.float64)
    if mu is None:
        mu = np.zeros(nreg * 2 * LMAXZ)
        sd = np.ones(nreg * 2 * LMAXZ)
    mu = np.ascontiguousarray(mu, np.float64)
    sd = np.ascontiguousarray(sd, np.float64)
    lib().scan(p(ct), len(ct), p(starts), len(starts), p(lm), nreg, p(keys), p(off), k0, k1, offmax, lcap, lmin, W,
               intr_max, vm1_max, p(mu), p(sd), float(abz), int(calib), p(acc), p(best), p(arg), p(hist), NBINS)
    return best.reshape(nk, 8), arg.reshape(nk, 8), hist.reshape(2, NBINS), acc.reshape(nreg, 2, LMAXZ, 3)


def encrypt_keyskip(pt, key, s, prev, intr=False):
    """c = p + s*k (so p = c - s*k as decoded); output-side key-skip: redraw key when c == previous c.
    intr: plaintext F (0) is emitted raw without consuming key.  Stops when the key runs out."""
    out = []
    j = 0
    last = prev
    for x in pt:
        if intr and x == 0:
            out.append(0)
            last = 0
            continue
        while True:
            if j >= len(key):
                return np.array(out, np.int8), j
            v = (int(x) + s * int(key[j])) % N
            j += 1
            if v != last:
                break
        out.append(v)
        last = v
    return np.array(out, np.int8), j


def load_calib():
    z = np.load(os.path.join(D, "calib.npz"))
    return z["mu"], z["sd"]
