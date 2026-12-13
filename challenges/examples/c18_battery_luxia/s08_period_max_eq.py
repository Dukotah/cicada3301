"""C18 null-audit battery (s08): Maximum periodic cipher equality z-score across lags 3..120.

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
NAME = 's08_period_max_eq'
CLAIM = 'Cipher stream exhibits periodic symbol echo x[t]==x[t-L] at some period L in 3..120'
DIRECTION = 1


def _coin_increments(rng, n):
    u = rng.integers(1, N, n)
    u[rng.random(n) < P0] = 0
    u[0] = rng.integers(0, N)
    return u
def statistic(x, page):
    a = np.asarray(x, dtype=np.int64)
    n = len(a)
    p = 1.0 / N
    sd_f = math.sqrt(p * (1.0 - p))
    best = -1e9
    for lag in range(3, 121):
        m = n - lag
        z = (float(np.sum(a[lag:] == a[:-lag])) - m * p) / (math.sqrt(m) * sd_f)
        if z > best:
            best = z
    return best


def plant(seed, page):
    rng = np.random.default_rng([int(seed), 108])
    n = len(page)
    u = _coin_increments(rng, n)
    x = (np.cumsum(u) % N).copy()
    lag = int(rng.integers(10, 80))
    flips = rng.random(n) < 0.028
    for i in range(lag, n - 1):
        if flips[i] and x[i] != x[i - 1] and x[i + 1] != x[i]:
            cand = x[i - lag]
            if cand != x[i - 1] and cand != x[i + 1]:
                x[i] = cand
    return x.tolist()
