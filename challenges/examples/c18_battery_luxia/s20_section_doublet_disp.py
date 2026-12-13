"""C18 null-audit battery (s20): Per-section (8 canonical LP2 sections) doublet dispersion chi-squared (conditioned on K).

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
NAME = 's20_section_doublet_disp'
CLAIM = 'Doublet suppression strength differs across the 8 canonical LP2 sections'
DIRECTION = 1


def _coin_increments(rng, n):
    u = rng.integers(1, N, n)
    u[rng.random(n) < P0] = 0
    u[0] = rng.integers(0, N)
    return u
_SEC_EDGES = np.array([3, 8, 15, 23, 27, 33, 40], dtype=np.int64)


def statistic(x, page):
    a = np.asarray(x, dtype=np.int64)
    pg = np.asarray(page, dtype=np.int64)
    sec = np.searchsorted(_SEC_EDGES, pg, side="right")
    dp = np.flatnonzero(a[1:] == a[:-1])
    k = len(dp)
    if k == 0:
        return 0.0
    sec_lens = np.bincount(sec[1:], minlength=8).astype(np.float64)
    w = sec_lens / sec_lens.sum()
    obs = np.bincount(sec[dp + 1], minlength=8).astype(np.float64)
    exp = np.maximum(k * w, 1e-9)
    return float(np.sum((obs - exp) ** 2 / exp))


def plant(seed, page):
    rng = np.random.default_rng([int(seed), 120])
    pg = np.asarray(page, dtype=np.int64)
    n = len(pg)
    sec = np.searchsorted(_SEC_EDGES, pg, side="right")
    mult = np.where((sec % 2) == 0, 2.5, 0.25)
    p0_vec = P0 * mult / np.mean(mult)
    u = rng.integers(1, N, n)
    u[rng.random(n) < p0_vec] = 0
    u[0] = rng.integers(0, N)
    return (np.cumsum(u) % N).tolist()
