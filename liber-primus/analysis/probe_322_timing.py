"""Timing probe for lane 322's inner loop: how long does one page of the self-pad scan take?"""
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402
from lane_322_self_pad import (CLEARTEXT, KEEP, dp_key, screen_slices)  # noqa: E402

TAB = m264.bigram_table()
LOG = TAB.reshape(29, 29).astype(np.float64)
pages = m277.parse_master()
IDX = m277.IDX
master = np.array([IDX[ch] for ch in "".join(pages)], dtype=np.int32)
n = next(i for i, t in enumerate(pages, start=1) if i not in CLEARTEXT and len(t) >= 40)
c = np.array([IDX[ch] for ch in pages[n - 1]], dtype=np.int32)
print("page", n, "len", len(c), "pad", len(master), "KEEP", KEEP, flush=True)

t0 = time.time()
sc = screen_slices(c, master, LOG)
t1 = time.time()
order = np.argsort(-sc)[:KEEP]
for o in order[:10]:
    dp_key(c, [int(v) for v in master[o:o + len(c)]], LOG)
t2 = time.time()
per = (t1 - t0) + (t2 - t1) * (KEEP / 10.0)
print("screen %.2fs  ten decodes %.2fs  projected per page %.1fs  per variant %.1f min"
      % (t1 - t0, t2 - t1, per, per * 58 / 60.0), flush=True)
