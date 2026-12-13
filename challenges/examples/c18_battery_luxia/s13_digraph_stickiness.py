"""C18 null-audit battery (s13): Conditional clustering of the 7 GP digraph runes on non-doublet transitions.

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
NAME = 's13_digraph_stickiness'
CLAIM = 'A GP digraph rune is followed by another digraph rune (non-doublet) more/less often than exact 6/28'
DIRECTION = 1


def _coin_increments(rng, n):
    u = rng.integers(1, N, n)
    u[rng.random(n) < P0] = 0
    u[0] = rng.integers(0, N)
    return u
def statistic(x, page):
    a = np.asarray(x, dtype=np.int64)
    g = np.isin(a, DIGRAPHS)
    ok = (a[1:] != a[:-1]) & g[:-1]
    m = int(np.sum(ok))
    hits = float(np.sum(g[1:][ok]))
    p = 6.0 / 28.0
    return abs(hits - m * p) / math.sqrt(m * p * (1.0 - p))


def plant(seed, page):
    rng = np.random.default_rng([int(seed), 113])
    n = len(page)
    u = _coin_increments(rng, n)
    x = (np.cumsum(u) % N).copy()
    dg_set = set(DIGRAPHS.tolist())
    flips = rng.random(n) < 0.14
    picks = DIGRAPHS[rng.integers(0, len(DIGRAPHS), size=n)]
    for i in range(1, n - 1):
        if flips[i] and int(x[i - 1]) in dg_set and x[i] != x[i - 1] and x[i + 1] != x[i]:
            v = picks[i]
            if v != x[i - 1] and v != x[i + 1]:
                x[i] = v
    return x.tolist()
