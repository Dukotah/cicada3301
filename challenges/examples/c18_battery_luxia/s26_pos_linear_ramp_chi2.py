"""C18 null-audit battery (s26): Progressive linear-index residual (x[t] - t) mod 29 uniformity chi-squared.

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
NAME = 's26_pos_linear_ramp_chi2'
CLAIM = 'Printed runes exhibit progressive index-ramp coupling (x[t] - t) mod 29'
DIRECTION = 1


def _coin_increments(rng, n):
    u = rng.integers(1, N, n)
    u[rng.random(n) < P0] = 0
    u[0] = rng.integers(0, N)
    return u
def statistic(x, page):
    a = np.asarray(x, dtype=np.int64)
    idx = np.arange(len(a), dtype=np.int64)
    res = (a - idx) % N
    c = np.bincount(res, minlength=N).astype(np.float64)
    exp = len(a) / float(N)
    return float(np.sum((c - exp) ** 2) / exp)


def plant(seed, page):
    rng = np.random.default_rng([int(seed), 126])
    n = len(page)
    u = _coin_increments(rng, n)
    x = (np.cumsum(u) % N).copy()
    flips = rng.random(n) < 0.042
    offs = rng.integers(0, 3, size=n)
    for i in range(1, n - 1):
        if flips[i] and x[i] != x[i - 1] and x[i + 1] != x[i]:
            v = (i + int(offs[i])) % N
            if v != x[i - 1] and v != x[i + 1]:
                x[i] = v
    return x.tolist()
