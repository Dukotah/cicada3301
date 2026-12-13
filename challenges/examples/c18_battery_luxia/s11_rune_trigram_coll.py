"""C18 null-audit battery (s11): Standardized non-doublet cipher trigram collision rate.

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
NAME = 's11_rune_trigram_coll'
CLAIM = 'Repeated 3-rune non-doublet motifs occur more often than uniform collision expectation'
DIRECTION = 1


def _coin_increments(rng, n):
    u = rng.integers(1, N, n)
    u[rng.random(n) < P0] = 0
    u[0] = rng.integers(0, N)
    return u
def statistic(x, page):
    a = np.asarray(x, dtype=np.int64)
    ok = (a[:-2] != a[1:-1]) & (a[1:-1] != a[2:])
    a0, a1, a2 = a[:-2][ok], a[1:-1][ok], a[2:][ok]
    idx = a0 * 841 + a1 * 29 + a2
    c = np.bincount(idx, minlength=24389).astype(np.float64)
    coll = float(np.sum(c * (c - 1.0) * 0.5))
    m = float(len(idx))
    exp = m * (m - 1.0) / (2.0 * 29.0 * 28.0 * 28.0)
    return (coll - exp) / math.sqrt(max(exp, 1.0))


def plant(seed, page):
    rng = np.random.default_rng([int(seed), 111])
    n = len(page)
    u = _coin_increments(rng, n)
    x = (np.cumsum(u) % N).copy()
    motifs = [(1, 7, 13), (4, 18, 2), (9, 24, 15), (20, 3, 27)]
    pos = rng.choice(np.arange(10, n - 10, 6), size=90, replace=False)
    for idx_p, p in enumerate(pos):
        m0, m1, m2 = motifs[idx_p % len(motifs)]
        if x[p - 1] != m0 and x[p + 3] != m2:
            x[p], x[p + 1], x[p + 2] = m0, m1, m2
    return x.tolist()
