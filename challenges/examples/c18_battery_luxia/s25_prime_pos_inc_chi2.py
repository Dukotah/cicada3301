"""C18 null-audit battery (s25): Prime-index vs composite-index non-zero increment homogeneity chi-squared.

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
NAME = 's25_prime_pos_inc_chi2'
CLAIM = 'Non-zero increments at prime rune indices differ in distribution from composite indices'
DIRECTION = 1


def _coin_increments(rng, n):
    u = rng.integers(1, N, n)
    u[rng.random(n) < P0] = 0
    u[0] = rng.integers(0, N)
    return u
def _prime_mask(limit):
    is_p = np.ones(limit, dtype=bool)
    is_p[:2] = False
    for i in range(2, int(limit ** 0.5) + 1):
        if is_p[i]:
            is_p[i * i::i] = False
    return is_p


_PMASK = _prime_mask(15000)


def statistic(x, page):
    a = np.asarray(x, dtype=np.int64)
    d = (a[1:] - a[:-1]) % N
    pos = np.flatnonzero(d > 0) + 1
    nz = d[d > 0] - 1
    pm = _PMASK[pos]
    c_p = np.bincount(nz[pm], minlength=28).astype(np.float64)
    c_c = np.bincount(nz[~pm], minlength=28).astype(np.float64)
    tot = c_p + c_c
    n_p, n_c = c_p.sum(), c_c.sum()
    p_all = np.maximum(tot / (n_p + n_c), 1e-12)
    e_p = n_p * p_all
    e_c = n_c * p_all
    return float(np.sum((c_p - e_p) ** 2 / e_p + (c_c - e_c) ** 2 / e_c))


def plant(seed, page):
    rng = np.random.default_rng([int(seed), 125])
    n = len(page)
    u = _coin_increments(rng, n)
    p_nz = np.flatnonzero((u > 0) & _PMASK[:n])
    p_nz = p_nz[p_nz >= 1]
    hit = p_nz[rng.random(len(p_nz)) < 0.16]
    u[hit] = rng.integers(1, 4, size=len(hit))
    return (np.cumsum(u) % N).tolist()
