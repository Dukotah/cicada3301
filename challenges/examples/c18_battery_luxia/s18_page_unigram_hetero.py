"""C18 null-audit battery (s18): Pooled per-page rune-frequency chi-squared across all 55 LP2 pages.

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
NAME = 's18_page_unigram_hetero'
CLAIM = 'Individual LP2 pages exhibit local rune-frequency skew even when global marginals appear flat'
DIRECTION = 1


def _coin_increments(rng, n):
    u = rng.integers(1, N, n)
    u[rng.random(n) < P0] = 0
    u[0] = rng.integers(0, N)
    return u
def statistic(x, page):
    a = np.asarray(x, dtype=np.int64)
    pg = np.asarray(page, dtype=np.int64)
    n_pg = int(pg.max()) + 1
    idx = pg * N + a
    mat = np.bincount(idx, minlength=n_pg * N).reshape(n_pg, N).astype(np.float64)
    lens = mat.sum(axis=1, keepdims=True)
    exp = np.maximum(lens / float(N), 1e-9)
    return float(np.sum((mat - exp) ** 2 / exp))


def plant(seed, page):
    rng = np.random.default_rng([int(seed), 118])
    pg = np.asarray(page, dtype=np.int64)
    n = len(pg)
    u = _coin_increments(rng, n)
    x = (np.cumsum(u) % N).copy()
    chosen_pages = set(rng.choice(int(pg.max()) + 1, size=18, replace=False).tolist())
    page_prefs = {p: rng.choice(N, size=4, replace=False) for p in chosen_pages}
    flips = rng.random(n) < 0.16
    for i in range(1, n - 1):
        p = int(pg[i])
        if p in chosen_pages and flips[i] and x[i] != x[i - 1] and x[i + 1] != x[i]:
            v = int(page_prefs[p][rng.integers(0, 4)])
            if v != x[i - 1] and v != x[i + 1]:
                x[i] = v
    return x.tolist()
