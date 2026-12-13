"""C18 null-audit battery (s19): Pooled per-page non-zero increment chi-squared across all 55 LP2 pages.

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
NAME = 's19_page_inc_hetero'
CLAIM = 'Individual LP2 pages exhibit page-specific non-zero increment bias invisible in the global sum'
DIRECTION = 1


def _coin_increments(rng, n):
    u = rng.integers(1, N, n)
    u[rng.random(n) < P0] = 0
    u[0] = rng.integers(0, N)
    return u
def statistic(x, page):
    a = np.asarray(x, dtype=np.int64)
    pg = np.asarray(page, dtype=np.int64)
    d = (a[1:] - a[:-1]) % N
    mask = d > 0
    p_nz = pg[1:][mask]
    nz = d[mask] - 1
    n_pg = int(pg.max()) + 1
    mat = np.bincount(p_nz * 28 + nz, minlength=n_pg * 28).reshape(n_pg, 28).astype(np.float64)
    lens = mat.sum(axis=1, keepdims=True)
    exp = np.maximum(lens / 28.0, 1e-9)
    return float(np.sum((mat - exp) ** 2 / exp))


def plant(seed, page):
    rng = np.random.default_rng([int(seed), 119])
    pg = np.asarray(page, dtype=np.int64)
    n = len(pg)
    u = _coin_increments(rng, n)
    chosen_pages = set(rng.choice(int(pg.max()) + 1, size=18, replace=False).tolist())
    page_prefs = {p: rng.choice(np.arange(1, N), size=3, replace=False) for p in chosen_pages}
    flips = rng.random(n) < 0.16
    for i in range(1, n):
        p = int(pg[i])
        if p in chosen_pages and flips[i] and u[i] > 0:
            u[i] = int(page_prefs[p][rng.integers(0, 3)])
    return (np.cumsum(u) % N).tolist()
