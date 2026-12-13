"""C18 null-audit battery (s12): Two-sided deviation of the 7 two-letter GP digraph runes.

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
NAME = 's12_digraph_frac_dev'
CLAIM = 'The 7 two-letter Gematria Primus digraph runes (TH,EO,NG,OE,AE,IA,EA) deviate from 7/29 share'
DIRECTION = 1


def _coin_increments(rng, n):
    u = rng.integers(1, N, n)
    u[rng.random(n) < P0] = 0
    u[0] = rng.integers(0, N)
    return u
def statistic(x, page):
    a = np.asarray(x, dtype=np.int64)
    frac = float(np.mean(np.isin(a, DIGRAPHS)))
    p = 7.0 / 29.0
    return abs(frac - p) / math.sqrt(p * (1.0 - p) / len(a))


def plant(seed, page):
    rng = np.random.default_rng([int(seed), 112])
    n = len(page)
    u = _coin_increments(rng, n)
    x = (np.cumsum(u) % N).copy()
    is_dg = np.isin(x, DIGRAPHS)
    flips = rng.random(n) < 0.040
    picks = DIGRAPHS[rng.integers(0, len(DIGRAPHS), size=n)]
    for i in range(1, n - 1):
        if flips[i] and not is_dg[i] and x[i] != x[i - 1] and x[i + 1] != x[i]:
            v = picks[i]
            if v != x[i - 1] and v != x[i + 1]:
                x[i] = v
    return x.tolist()
