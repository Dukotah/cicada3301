"""C18 null-audit battery (s24): DEFLATE / LZ77 compression ratio of the non-zero increment stream.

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
NAME = 's24_lz_compress_ratio'
CLAIM = 'Non-zero increment stream is more algorithmically compressible than i.i.d. Uniform({0..27})'
DIRECTION = -1


def _coin_increments(rng, n):
    u = rng.integers(1, N, n)
    u[rng.random(n) < P0] = 0
    u[0] = rng.integers(0, N)
    return u
def statistic(x, page):
    a = np.asarray(x, dtype=np.int64)
    d = (a[1:] - a[:-1]) % N
    nz = (d[d > 0] - 1).astype(np.uint8)
    comp = zlib.compress(nz.tobytes(), 6)
    return float(len(comp)) / float(len(nz))


def plant(seed, page):
    rng = np.random.default_rng([int(seed), 124])
    n = len(page)
    u = _coin_increments(rng, n)
    nz_pos = np.flatnonzero(u[1:] > 0) + 1
    vals = u[nz_pos].copy()
    motif = rng.integers(1, N, size=14)
    starts = rng.choice(np.arange(0, len(vals) - 20, 20), size=45, replace=False)
    for st in starts:
        vals[st:st + 14] = motif
    u[nz_pos] = vals
    return (np.cumsum(u) % N).tolist()
