"""Sanity-check the re-based screen on the six-rune control before restarting the campaign.

The screen in lane 340 now scores rune quadgrams instead of KJV bigrams.  Before seven shards are pointed at it, check
it on the page whose six-rune key is known: the planted key must stand far above random six-rune keys and the batch rate
must still be usable.  If the planted key does not stand out here, the campaign must not be restarted.
"""
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_318_four_keys as l318  # noqa: E402
import lane_340_six_keys as l340  # noqa: E402

N = 29
SAMPLES = 200000
PLANT = [3, 11, 20, 7, 25, 2]


def main():
    LOG = m264.bigram_table().reshape(N, N).astype(np.float64)
    plain = np.array(l318.ref_seq()[:252], dtype=np.int32)
    ct = l318.encode_periodic(plain, PLANT, 0.775, np.random.RandomState(3301))
    rng = np.random.default_rng(7)
    keys = rng.integers(0, N, size=(SAMPLES, 6)).astype(np.int16)
    t0 = time.time()
    sc = l340.screen(ct, l340.tile(keys, l340.PREFIX + 3), LOG)
    dt = time.time() - t0
    plant = l340.screen(ct, l340.tile(np.array([PLANT], dtype=np.int16), l340.PREFIX + 3), LOG)[0]
    z = (plant - sc.mean()) / sc.std(ddof=1)
    print("planted %.3f  null mean %.3f sd %.3f  z %.2f  null max %.3f  rate %.0f keys/s"
          % (plant, sc.mean(), sc.std(ddof=1), z, sc.max(), SAMPLES / dt), flush=True)
    print("plant beats all %d sampled keys: %s" % (SAMPLES, bool(plant > sc.max())), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
