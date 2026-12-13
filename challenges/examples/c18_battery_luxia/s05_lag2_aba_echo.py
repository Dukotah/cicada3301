"""C18 null-audit battery (s05): Conditioned lag-2 A-B-A cipher return rate.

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
NAME = 's05_lag2_aba_echo'
CLAIM = 'Non-doublet cipher pairs return to x[t-2] (d[t]+d[t-1]==0 mod 29, A-B-A echo) more often than 1/28'
DIRECTION = 1


def _coin_increments(rng, n):
    u = rng.integers(1, N, n)
    u[rng.random(n) < P0] = 0
    u[0] = rng.integers(0, N)
    return u
def statistic(x, page):
    a = np.asarray(x, dtype=np.int64)
    d = (a[1:] - a[:-1]) % N
    ok = (d[:-1] > 0) & (d[1:] > 0)
    m = int(np.sum(ok))
    hits = float(np.sum(((d[:-1][ok] + d[1:][ok]) % N) == 0))
    p = 1.0 / 28.0
    return (hits - m * p) / math.sqrt(m * p * (1.0 - p))


def plant(seed, page):
    rng = np.random.default_rng([int(seed), 105])
    n = len(page)
    u = _coin_increments(rng, n)
    flips = rng.random(n) < 0.020
    for i in range(2, n):
        if flips[i] and u[i] > 0 and u[i - 1] > 0:
            u[i] = N - u[i - 1]
    return (np.cumsum(u) % N).tolist()
