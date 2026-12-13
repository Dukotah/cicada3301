"""C18 null-audit battery (s02): Lag-1 equality of consecutive non-zero increments.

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
NAME = 's02_inc_lag1_eq'
CLAIM = 'Consecutive non-zero increments repeat (affine/linear key progression) more often than 1/28'
DIRECTION = 1


def _coin_increments(rng, n):
    u = rng.integers(1, N, n)
    u[rng.random(n) < P0] = 0
    u[0] = rng.integers(0, N)
    return u
def statistic(x, page):
    a = np.asarray(x, dtype=np.int64)
    d = (a[1:] - a[:-1]) % N
    nz = d[d > 0]
    m = len(nz) - 1
    hits = float(np.sum(nz[1:] == nz[:-1]))
    p = 1.0 / 28.0
    return (hits - m * p) / math.sqrt(m * p * (1.0 - p))


def plant(seed, page):
    rng = np.random.default_rng([int(seed), 102])
    n = len(page)
    u = _coin_increments(rng, n)
    nz_pos = np.flatnonzero(u[1:] > 0) + 1
    vals = u[nz_pos].copy()
    flips = rng.random(len(vals)) < 0.020
    for i in range(1, len(vals)):
        if flips[i]:
            vals[i] = vals[i - 1]
    u[nz_pos] = vals
    return (np.cumsum(u) % N).tolist()
