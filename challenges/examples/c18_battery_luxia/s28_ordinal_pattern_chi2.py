"""C18 null-audit battery (s28): Bandt-Pompe order-3 ordinal pattern (permutation) chi-squared on non-zero increments.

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
NAME = 's28_ordinal_pattern_chi2'
CLAIM = 'Strict 3-step ordinal patterns of non-zero increments depart from uniform 1/6 permutation law'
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
    v0, v1, v2 = nz[:-2], nz[1:-1], nz[2:]
    ok = (v0 != v1) & (v1 != v2) & (v0 != v2)
    v0, v1, v2 = v0[ok], v1[ok], v2[ok]
    code = (v0 < v1).astype(np.int64) * 4 + (v1 < v2).astype(np.int64) * 2 + (v0 < v2).astype(np.int64)
    # Valid codes among 0..7 are {0, 1, 2, 5, 6, 7} (the 6 strict orderings)
    c = np.bincount(code, minlength=8)[[0, 1, 2, 5, 6, 7]].astype(np.float64)
    exp = float(len(v0)) / 6.0
    return float(np.sum((c - exp) ** 2) / exp)


def plant(seed, page):
    rng = np.random.default_rng([int(seed), 128])
    n = len(page)
    u = _coin_increments(rng, n)
    nz_pos = np.flatnonzero(u[1:] > 0) + 1
    vals = (u[nz_pos] - 1).copy()
    flips = rng.random(len(vals) // 3) < 0.18
    for blk in range(len(flips)):
        if flips[blk]:
            i = blk * 3
            trip = np.sort(vals[i:i + 3])
            vals[i:i + 3] = trip
    u[nz_pos] = vals + 1
    return (np.cumsum(u) % N).tolist()
