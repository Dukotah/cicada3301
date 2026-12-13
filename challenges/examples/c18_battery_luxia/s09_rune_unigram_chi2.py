"""C18 null-audit battery (s09): 29-rune marginal frequency chi-squared.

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
NAME = 's09_rune_unigram_chi2'
CLAIM = 'Printed rune marginal frequencies depart from Uniform(0..28)'
DIRECTION = 1


def _coin_increments(rng, n):
    u = rng.integers(1, N, n)
    u[rng.random(n) < P0] = 0
    u[0] = rng.integers(0, N)
    return u
def statistic(x, page):
    a = np.asarray(x, dtype=np.int64)
    c = np.bincount(a, minlength=N).astype(np.float64)
    exp = len(a) / float(N)
    return float(np.sum((c - exp) ** 2) / exp)


def plant(seed, page):
    rng = np.random.default_rng([int(seed), 109])
    n = len(page)
    u = _coin_increments(rng, n)
    x = (np.cumsum(u) % N).copy()
    flips = rng.random(n) < 0.038
    targets = rng.integers(0, 3, size=n)
    for i in range(1, n - 1):
        if flips[i] and x[i] != x[i - 1] and x[i + 1] != x[i]:
            v = targets[i]
            if v != x[i - 1] and v != x[i + 1]:
                x[i] = v
    return x.tolist()
