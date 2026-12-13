"""C18 null-audit battery (s22): Maximum FFT spectral power peak of complex-mapped non-zero increments.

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
NAME = 's22_fft_inc_spectral_max'
CLAIM = 'Non-zero increments contain a hidden periodic or sinusoidal modulation at any frequency 1..M/2'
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
    z = np.exp((2j * math.pi / 28.0) * nz)
    spec = np.abs(np.fft.fft(z)) ** 2 / len(z)
    return float(np.max(spec[1:]))


def plant(seed, page):
    rng = np.random.default_rng([int(seed), 122])
    n = len(page)
    u = _coin_increments(rng, n)
    nz_pos = np.flatnonzero(u[1:] > 0) + 1
    per = float(rng.integers(25, 250))
    t = np.arange(len(nz_pos), dtype=np.float64)
    gate = (np.cos(2.0 * math.pi * t / per) > 0.5) & (rng.random(len(nz_pos)) < 0.22)
    vals = u[nz_pos].copy()
    vals[gate] = 1
    u[nz_pos] = vals
    return (np.cumsum(u) % N).tolist()
