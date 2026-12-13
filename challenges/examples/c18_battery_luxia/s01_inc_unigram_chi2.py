"""C18 null-audit battery (s01): Non-zero increment unigram chi-squared.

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
NAME = 's01_inc_unigram_chi2'
CLAIM = 'Non-zero increments (x[t]-x[t-1]) mod 29 deviate from Uniform({1..28})'
DIRECTION = 1


def _coin_increments(rng, n):
    u = rng.integers(1, N, n)
    u[rng.random(n) < P0] = 0
    u[0] = rng.integers(0, N)
    return u
def statistic(x, page):
    a = np.asarray(x, dtype=np.int64)
    d = (a[1:] - a[:-1]) % N
    nz = d[d > 0] - 1
    c = np.bincount(nz, minlength=28).astype(np.float64)
    exp = len(nz) / 28.0
    return float(np.sum((c - exp) ** 2) / exp)


def plant(seed, page):
    rng = np.random.default_rng([int(seed), 101])
    n = len(page)
    u = _coin_increments(rng, n)
    nz_pos = np.flatnonzero(u[1:] > 0) + 1
    hit = nz_pos[rng.random(len(nz_pos)) < 0.045]
    u[hit] = rng.integers(1, 4, size=len(hit))
    return (np.cumsum(u) % N).tolist()
