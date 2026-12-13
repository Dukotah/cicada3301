"""Self-test for lane 504: build each family from a known cleartext and check the decoder walks back to it."""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_477_drift_decode as l477  # noqa: E402
import pscreen  # noqa: E402
from lane_504_selfkey import dec_cipher_lag, dec_plain_lag, score_seq  # noqa: E402

N = 29
QLOG = pscreen.mixture()
pt = np.asarray(l477.cleartext(240), dtype=np.int64)
print("cleartext score %.4f" % score_seq(pt, QLOG))

for k in (1, 2, 3):
    for sign in (1, -1):
        ct = np.zeros_like(pt)
        ct[:k] = 7
        for i in range(k, len(pt)):
            ct[i] = int((pt[i] + sign * int(ct[i - k])) % N)
        got = dec_cipher_lag(ct, k, sign, False)
        ok = np.array_equal(got[k:], pt[k:])
        print("cipher lag%d sign%+d: recovered %s score %.4f" % (k, sign, ok, score_seq(got, QLOG)))

for lag in (1, 2):
    for sign in (1, -1):
        ct = np.zeros_like(pt)
        ct[:lag] = 7
        for i in range(lag, len(pt)):
            ct[i] = int((pt[i] + sign * int(pt[i - lag])) % N)
        got, sc = dec_plain_lag(ct, lag, sign, False, QLOG)
        print("plain  lag%d sign%+d: score %.4f  excess over cleartext %+7.4f"
              % (lag, sign, sc, sc - score_seq(pt, QLOG)))
