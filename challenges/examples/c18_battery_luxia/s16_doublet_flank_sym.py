"""C18 null-audit battery (s16): Palindromic flanking rune equality around doublet sites (x[dp-1] == x[dp+2]).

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
NAME = 's16_doublet_flank_sym'
CLAIM = 'Left and right flanking runes around doublet sites match (A-B-B-A symmetry) more often than 1/28'
DIRECTION = 1


def _coin_increments(rng, n):
    u = rng.integers(1, N, n)
    u[rng.random(n) < P0] = 0
    u[0] = rng.integers(0, N)
    return u
def statistic(x, page):
    a = np.asarray(x, dtype=np.int64)
    dp = np.flatnonzero(a[1:] == a[:-1])
    dp = dp[(dp >= 1) & (dp < len(a) - 2)]
    k = len(dp)
    if k == 0:
        return 0.0
    hits = float(np.sum(a[dp - 1] == a[dp + 2]))
    p = 1.0 / 28.0
    return (hits - k * p) / math.sqrt(k * p * (1.0 - p))


def plant(seed, page):
    rng = np.random.default_rng([int(seed), 116])
    n = len(page)
    u = _coin_increments(rng, n)
    x = (np.cumsum(u) % N).copy()
    dp = np.flatnonzero(x[1:] == x[:-1])
    for pos in dp:
        if 1 <= pos < n - 3 and rng.random() < 0.25:
            v = int(x[pos - 1])
            if v != x[pos + 1] and v != x[pos + 3]:
                x[pos + 2] = v
    return x.tolist()
