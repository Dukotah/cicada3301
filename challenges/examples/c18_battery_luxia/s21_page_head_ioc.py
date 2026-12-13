"""C18 null-audit battery (s21): Cross-page head-aligned Index of Coincidence (first 80 runes of all 55 pages).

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
NAME = 's21_page_head_ioc'
CLAIM = 'Multiple LP2 pages share a correlated or reused keystream aligned at page starts (depth test)'
DIRECTION = 1


def _coin_increments(rng, n):
    u = rng.integers(1, N, n)
    u[rng.random(n) < P0] = 0
    u[0] = rng.integers(0, N)
    return u
def statistic(x, page):
    a = np.asarray(x, dtype=np.int64)
    pg = np.asarray(page, dtype=np.int64)
    starts = np.flatnonzero(np.r_[True, pg[1:] != pg[:-1]])
    ends = np.r_[starts[1:], len(a)]
    L_head = 80
    rows = [a[s:s + L_head] for s, e in zip(starts, ends) if (e - s) >= L_head]
    mat = np.stack(rows, axis=0)
    m_rows = mat.shape[0]
    coinc = 0.0
    for col in range(L_head):
        c = np.bincount(mat[:, col], minlength=N).astype(np.float64)
        coinc += float(np.sum(c * (c - 1.0)))
    return coinc / (L_head * m_rows * (m_rows - 1.0))


def plant(seed, page):
    rng = np.random.default_rng([int(seed), 121])
    pg = np.asarray(page, dtype=np.int64)
    n = len(pg)
    u = _coin_increments(rng, n)
    x = (np.cumsum(u) % N).copy()
    starts = np.flatnonzero(np.r_[True, pg[1:] != pg[:-1]])
    ends = np.r_[starts[1:], n]
    valid = [k for k, (s, e) in enumerate(zip(starts, ends)) if (e - s) >= 85]
    chosen = rng.choice(valid, size=6, replace=False)
    ref_s = starts[chosen[0]]
    for k in chosen[1:]:
        s = starts[k]
        for t in range(1, 80):
            if rng.random() < 0.42:
                v = x[ref_s + t]
                if v != x[s + t - 1] and v != x[s + t + 1]:
                    x[s + t] = v
    return x.tolist()
