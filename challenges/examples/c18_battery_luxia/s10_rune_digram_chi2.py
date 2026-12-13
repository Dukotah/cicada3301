"""C18 null-audit battery (s10): Off-diagonal 29x28 cipher digram transition chi-squared.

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
NAME = 's10_rune_digram_chi2'
CLAIM = 'Non-doublet cipher rune pairs (x[t-1], x[t]) deviate from uniform off-diagonal transitions'
DIRECTION = 1


def _coin_increments(rng, n):
    u = rng.integers(1, N, n)
    u[rng.random(n) < P0] = 0
    u[0] = rng.integers(0, N)
    return u
def statistic(x, page):
    a = np.asarray(x, dtype=np.int64)
    mask = a[1:] != a[:-1]
    u0 = a[:-1][mask]
    u1 = a[1:][mask]
    u1_adj = np.where(u1 > u0, u1 - 1, u1)
    idx = u0 * 28 + u1_adj
    c = np.bincount(idx, minlength=N * 28).astype(np.float64)
    exp = len(idx) / float(N * 28)
    return float(np.sum((c - exp) ** 2) / exp)


def plant(seed, page):
    rng = np.random.default_rng([int(seed), 110])
    n = len(page)
    u = _coin_increments(rng, n)
    x = (np.cumsum(u) % N).copy()
    flips = rng.random(n) < 0.060
    for i in range(1, n - 1):
        if flips[i] and x[i] != x[i - 1] and x[i + 1] != x[i]:
            v = (2 * x[i - 1] + 3) % N
            if v != x[i - 1] and v != x[i + 1]:
                x[i] = v
    return x.tolist()
