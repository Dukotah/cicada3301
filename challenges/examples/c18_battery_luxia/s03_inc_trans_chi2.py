"""C18 null-audit battery (s03): 28x28 first-order Markov transition chi-squared of non-zero increments.

Contributor: Luxia (陆夏, zhangkaige1226@gmail.com), 2026-12-13; developed with Google Antigravity
under their direction. Pre-registered before evaluation on real LP2.

Standalone module (numpy + Python stdlib only, runs under `python -I`).
"""
import math
import zlib
import numpy as np

N = 29
P0 = 86.0 / 12955.0
DIGRAPHS = np.array([2, 12, 21, 22, 25, 27, 28], dtype=np.int64)
NAME = 's03_inc_trans_chi2'
CLAIM = 'Consecutive non-zero increments (nz[t-1], nz[t]) exhibit non-uniform 28x28 transition coupling'
DIRECTION = 1


def _coin_increments(rng, n):
    u = rng.integers(1, N, n)
    u[rng.random(n) < P0] = 0
    u[0] = rng.integers(0, N)
    return u
def statistic(x, page):
    a = np.asarray(x, dtype=np.int64)
    d = (a[1:] - a[:-1]) % N
    nz = d[d > 0] - 1
    idx = nz[:-1] * 28 + nz[1:]
    c = np.bincount(idx, minlength=784).astype(np.float64)
    exp = len(idx) / 784.0
    return float(np.sum((c - exp) ** 2) / exp)


def plant(seed, page):
    rng = np.random.default_rng([int(seed), 103])
    n = len(page)
    u = _coin_increments(rng, n)
    nz_pos = np.flatnonzero(u[1:] > 0) + 1
    vals = (u[nz_pos] - 1).copy()
    flips = rng.random(len(vals)) < 0.055
    for i in range(1, len(vals)):
        if flips[i]:
            vals[i] = (3 * vals[i - 1] + 5) % 28
    u[nz_pos] = vals + 1
    return (np.cumsum(u) % N).tolist()
