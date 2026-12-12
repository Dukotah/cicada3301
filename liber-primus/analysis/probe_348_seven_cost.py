"""What would a seven-rune enumeration cost, at the screen widths that would make it affordable?

The six-rune sweep runs at about 200 000 keys a second per shard over a hundred-rune prefix.  Seven runes is 29 times
the space, so the only way it is affordable is a shorter prefix, and a shorter prefix costs power.  This measures the
rate at prefix 60 (two windows) and at 100 (four windows), which is the whole of the trade, and prints the projected
time for one page and for the corpus at seven shards.
"""
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402

N = 29
W = 25
SHIFTS = (0, 1)
L6 = 29 ** 6
L7 = 29 ** 7
BATCH = 216_000


def screen(c, ext, LOG, prefix):
    n = min(len(c), prefix)
    total = np.zeros(ext.shape[0])
    for start in range(0, n - W, W):
        seg = c[start:start + W]
        best = np.full(ext.shape[0], -1e18)
        for sh in SHIFTS:
            a = start + sh
            p = (seg[None, :] - ext[:, a:a + W]).astype(np.int16) % N
            sc = LOG[p[:, :-1], p[:, 1:]].mean(axis=1)
            best = np.maximum(best, sc)
        total += best
    return total


def main():
    TAB = m264.bigram_table()
    LOG = TAB.reshape(N, N).astype(np.float64)
    pages = m277.parse_master()
    IDX = m277.IDX
    n = next(i for i, t in enumerate(pages, start=1) if len(t) >= 60 and i not in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 15, 73))
    c = np.array([IDX[ch] for ch in pages[n - 1]], dtype=np.int16)
    keys = np.random.RandomState(1).randint(0, N, size=(BATCH, 6)).astype(np.int16)
    for prefix in (60, 100):
        reps = (max(prefix, 2) + 2) // 6 + 2
        ext = np.tile(keys, (1, reps))
        t0 = time.time()
        screen(c, ext, LOG, prefix)
        dt = time.time() - t0
        rate = BATCH / dt
        print("prefix %3d: %d keys in %.2f s -> %.0f keys/s ; one page L7 = %.1f h ; corpus (60 pages, 7 shards) = %.1f h"
              % (prefix, BATCH, dt, rate, L7 / rate / 3600.0, L7 / rate / 3600.0 * 60 / 7), flush=True)
    print("for comparison, L6 at the same rate: one page %.1f min" % (L6 / (BATCH / dt) / 60.0), flush=True)


if __name__ == "__main__":
    main()
