"""C18 null-audit battery (s17): Sequential equality of rune values across consecutive doublet sites.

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
NAME = 's17_doublet_val_ac1'
CLAIM = 'Consecutive doublet sites share the same rune value more often than 1/29 (state persistence)'
DIRECTION = 1


def _coin_increments(rng, n):
    u = rng.integers(1, N, n)
    u[rng.random(n) < P0] = 0
    u[0] = rng.integers(0, N)
    return u
def statistic(x, page):
    a = np.asarray(x, dtype=np.int64)
    dp = np.flatnonzero(a[1:] == a[:-1])
    if len(dp) < 2:
        return 0.0
    vals = a[dp]
    m = len(vals) - 1
    hits = float(np.sum(vals[1:] == vals[:-1]))
    p = 1.0 / N
    return (hits - m * p) / math.sqrt(m * p * (1.0 - p))


def plant(seed, page):
    rng = np.random.default_rng([int(seed), 117])
    n = len(page)
    u = _coin_increments(rng, n)
    x = (np.cumsum(u) % N).copy()
    dp = np.flatnonzero(x[1:] == x[:-1])
    for j in range(1, len(dp)):
        pos = dp[j]
        if 1 <= pos < n - 2 and pos - dp[j - 1] > 2 and rng.random() < 0.26:
            v = int(x[dp[j - 1]])
            if v != x[pos - 1] and v != x[pos + 2]:
                x[pos] = v
                x[pos + 1] = v
    return x.tolist()
