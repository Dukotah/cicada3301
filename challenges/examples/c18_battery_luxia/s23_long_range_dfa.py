"""C18 null-audit battery (s23): Multiscale long-range variance-ratio of non-zero increment polarity (B=64, 256, 1024).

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
NAME = 's23_long_range_dfa'
CLAIM = 'Non-zero increment polarity (nz < 14) carries slow long-range drift across scales 64..1024'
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
    b = (nz < 14).astype(np.float64) - 0.5
    tot = 0.0
    for bs in (64, 256, 1024):
        nb = len(b) // bs
        blocks = b[:nb * bs].reshape(nb, bs).mean(axis=1)
        tot += float(bs * np.var(blocks, ddof=1) / 0.25)
    return tot


def plant(seed, page):
    rng = np.random.default_rng([int(seed), 123])
    n = len(page)
    u = _coin_increments(rng, n)
    nz_pos = np.flatnonzero(u[1:] > 0) + 1
    t = np.arange(len(nz_pos), dtype=np.float64)
    drift = 0.14 * np.sin(2.0 * math.pi * t / 3200.0)
    p_low = 0.5 + drift
    is_low = rng.random(len(nz_pos)) < p_low
    low_vals = rng.integers(1, 15, size=len(nz_pos))
    hi_vals = rng.integers(15, N, size=len(nz_pos))
    u[nz_pos] = np.where(is_low, low_vals, hi_vals)
    return (np.cumsum(u) % N).tolist()
