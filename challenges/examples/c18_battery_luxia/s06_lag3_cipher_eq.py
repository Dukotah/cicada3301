"""C18 null-audit battery (s06): Conditioned lag-3 cipher return rate.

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
NAME = 's06_lag3_cipher_eq'
CLAIM = 'Three-step non-doublet spans return to x[t-3] more often than exact null 27/784'
DIRECTION = 1


def _coin_increments(rng, n):
    u = rng.integers(1, N, n)
    u[rng.random(n) < P0] = 0
    u[0] = rng.integers(0, N)
    return u
def statistic(x, page):
    a = np.asarray(x, dtype=np.int64)
    d = (a[1:] - a[:-1]) % N
    ok = (d[:-2] > 0) & (d[1:-1] > 0) & (d[2:] > 0)
    m = int(np.sum(ok))
    s3 = (d[:-2][ok] + d[1:-1][ok] + d[2:][ok]) % N
    hits = float(np.sum(s3 == 0))
    p = 27.0 / 784.0
    return (hits - m * p) / math.sqrt(m * p * (1.0 - p))


def plant(seed, page):
    rng = np.random.default_rng([int(seed), 106])
    n = len(page)
    u = _coin_increments(rng, n)
    flips = rng.random(n) < 0.020
    for i in range(3, n):
        if flips[i] and u[i] > 0 and u[i - 1] > 0 and u[i - 2] > 0:
            s2 = (u[i - 2] + u[i - 1]) % N
            if s2 != 0:
                u[i] = N - s2
    return (np.cumsum(u) % N).tolist()
