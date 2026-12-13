"""C18 null-audit battery (s15): Digraph-rune share among doublet site values (conditioned on K).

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
NAME = 's15_doublet_val_digraph'
CLAIM = 'Doublet sites disproportionately occur on the 7 two-letter GP digraph runes vs 7/29'
DIRECTION = 1


def _coin_increments(rng, n):
    u = rng.integers(1, N, n)
    u[rng.random(n) < P0] = 0
    u[0] = rng.integers(0, N)
    return u
def statistic(x, page):
    a = np.asarray(x, dtype=np.int64)
    dp = np.flatnonzero(a[1:] == a[:-1])
    k = len(dp)
    if k == 0:
        return 0.0
    frac = float(np.mean(np.isin(a[dp], DIGRAPHS)))
    p = 7.0 / 29.0
    return abs(frac - p) / math.sqrt(p * (1.0 - p) / k)


def plant(seed, page):
    rng = np.random.default_rng([int(seed), 115])
    n = len(page)
    u = _coin_increments(rng, n)
    x = (np.cumsum(u) % N).copy()
    dp = np.flatnonzero(x[1:] == x[:-1])
    for pos in dp:
        if 1 <= pos < n - 2 and rng.random() < 0.40:
            v = int(DIGRAPHS[rng.integers(0, len(DIGRAPHS))])
            if v != x[pos - 1] and v != x[pos + 2]:
                x[pos] = v
                x[pos + 1] = v
    return x.tolist()
