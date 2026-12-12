"""Time five million six-rune keys through lane 340's screen, so the full run is costed, not guessed."""
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402
import lane_340_six_keys as m340  # noqa: E402

TAB = m264.bigram_table()
LOG = TAB.reshape(29, 29).astype(np.float64)
pages = m277.parse_master()
IDX = m277.IDX
n = next(i for i, t in enumerate(pages, start=1) if i not in m340.CLEARTEXT and len(t) >= 40)
c = np.array([IDX[ch] for ch in pages[n - 1]], dtype=np.int16)
print("page", n, "len", len(c), "prefix", m340.PREFIX, "shifts", m340.SHIFTS, flush=True)

t0 = time.time()
count = 0
for start, keys in m340.batches():
    sc = m340.screen(c, m340.tile(keys, m340.PREFIX + max(m340.SHIFTS) + 2), LOG)
    count += keys.shape[0]
    if start >= 5 * m340.BATCH_PREFIX * m340.L:
        break
dt = time.time() - t0
per_key = dt / count
print("%d keys in %.2f s -> %.0f keys/s; full 594 823 381 keys on one page = %.1f min"
      % (count, dt, count / dt, per_key * 29 ** 6 / 60.0), flush=True)
print("58 pages single core = %.1f h; at 6 shards = %.1f h"
      % (per_key * 29 ** 6 * 58 / 3600.0, per_key * 29 ** 6 * 58 / 3600.0 / 6.0), flush=True)
