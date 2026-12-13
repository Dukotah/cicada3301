"""C18 null-audit battery (s07): Maximum circular phase autocorrelation of non-zero increments (lags 1..12).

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
NAME = 's07_inc_circ_acf_max'
CLAIM = 'Non-zero increments carry circular phase autocorrelation at some lag in 1..12'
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
    z = np.exp((2j * math.pi / 28.0) * nz)
    m = len(z)
    best = 0.0
    for lag in range(1, 13):
        val = abs(np.vdot(z[:-lag], z[lag:])) / math.sqrt(m - lag)
        if val > best:
            best = float(val)
    return best


def plant(seed, page):
    rng = np.random.default_rng([int(seed), 107])
    n = len(page)
    u = _coin_increments(rng, n)
    nz_pos = np.flatnonzero(u[1:] > 0) + 1
    vals = (u[nz_pos] - 1).copy()
    flips = rng.random(len(vals)) < 0.065
    jit = rng.integers(-1, 2, size=len(vals))
    for i in range(5, len(vals)):
        if flips[i]:
            vals[i] = (vals[i - 5] + jit[i]) % 28
    u[nz_pos] = vals + 1
    return (np.cumsum(u) % N).tolist()
