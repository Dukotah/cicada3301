"""C18 null-audit battery (s27): Two-sided Wald-Wolfowitz runs test on non-zero increment polarity (nz < 14).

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
NAME = 's27_inc_polarity_runs'
CLAIM = 'Consecutive non-zero increments cluster or alternate in magnitude (low <14 vs high >=14)'
DIRECTION = 1


def _coin_increments(rng, n):
    u = rng.integers(1, N, n)
    u[rng.random(n) < P0] = 0
    u[0] = rng.integers(0, N)
    return u
def statistic(x, page):
    a = np.asarray(x, dtype=np.int64)
    d = (a[1:] - a[:-1]) % N
    b = (d[d > 0] - 1) < 14
    m = len(b) - 1
    flips = float(np.sum(b[1:] != b[:-1]))
    return abs(flips - 0.5 * m) / math.sqrt(0.25 * m)


def plant(seed, page):
    rng = np.random.default_rng([int(seed), 127])
    n = len(page)
    u = _coin_increments(rng, n)
    nz_pos = np.flatnonzero(u[1:] > 0) + 1
    vals = (u[nz_pos] - 1).copy()
    stick = rng.random(len(vals)) < 0.10
    lo_r = rng.integers(0, 14, size=len(vals))
    hi_r = rng.integers(14, 28, size=len(vals))
    for i in range(1, len(vals)):
        if stick[i]:
            vals[i] = lo_r[i] if vals[i - 1] < 14 else hi_r[i]
    u[nz_pos] = vals + 1
    return (np.cumsum(u) % N).tolist()
