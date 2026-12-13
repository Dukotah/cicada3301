"""Old search against the same solved page: is 03.jpg's key reachable by coordinate ascent at the same budget?"""
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import pscreen  # noqa: E402
from lane_473_path8_corpus import SCREENS  # noqa: E402
from lane_496_fbare_lengths import climb  # noqa: E402

QLOG = pscreen.mixture()
screen = lambda c, k: SCREENS["path8"](c, k, QLOG)

from lp import corpus, gematria as gp  # noqa: E402

for label, keyword in [("03.jpg", "DIVINITY"), ("14.jpg", "FIRFUMFERENFE")]:
    page = corpus.page_by_label(label)
    runes = [ch for ch in page["runes"] if ch in gp.RUNE_TO_IDX]
    ct = np.asarray([gp.RUNE_TO_IDX[ch] for ch in runes], dtype=np.int64)
    key = np.asarray([int(x) for x in gp.keyword_to_indices(keyword)])
    for restarts in (8, 32):
        t0 = time.time()
        val, guess = climb(ct, len(key), QLOG, screen, restarts=restarts, sweeps=3)
        hit = float(max(np.mean(np.roll(np.asarray(guess), s) == key) for s in range(len(key))))
        print("%s L=%d restarts=%3d: score %9.2f hit %.2f  %.1fs"
              % (label, len(key), restarts, val, hit, time.time() - t0), flush=True)
