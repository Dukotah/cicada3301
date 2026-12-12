"""A two-channel screen for the periodic-key ladders: KJV bigrams plus rune quadgrams.

The ladders screen a hundred-rune prefix with bigrams alone, and at L = 6 that is not enough: with a keep of 300 out of
29^6 = 5.9e8 keys, the pool holds the true key only if its score beats the 300th largest of 5.9e8 chance draws, which is
about 5.4 standard deviations.  On the pages whose key is known a true key measures 4.4 sd under bigrams and 5.2 sd
under the four-register quadgram model the rig already uses, and the two scores are only 0.48-correlated, so their sum
scores about 5.6 sd.  A quadgram over runes rather than letters keeps the screen vectorised: the table is 29^4 cells
built from the same text the bigram table uses, so every window score stays a single numpy gather.

Constants below are the per-window null means and spread measured on the two solved pages (analysis/lane_371_quadgram_
screen.json); they normalise the channels so the sum is meaningful.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_264_lp2_prime_scan as m264  # noqa: E402

N = 29
BIGRAM_NULL = (-5.2087, 0.2977)     # per-window mean log prob, and its spread over random keys
QUAD_NULL = (-7.5098, 0.2510)
_TABLE = None


def rune_quadgrams(prefix=6_000_000):
    """29^4 rune-quadgram log probabilities from the KJV text the bigram table already uses"""
    txt = open(os.path.join(m264.LP, "data", "kjv.txt"), encoding="utf-8", errors="ignore").read(prefix)
    s = np.array(m264.to_idx(txt), dtype=np.int64)
    tab = np.zeros(N ** 4, dtype=np.float64)
    idx = (s[:-3] * N ** 3 + s[1:-2] * N ** 2 + s[2:-1] * N + s[3:])
    np.add.at(tab, idx, 1.0)
    tab += 1.0
    return np.log(tab / tab.sum())


def quad_table():
    global _TABLE
    if _TABLE is None:
        _TABLE = rune_quadgrams()
    return _TABLE


def screen_combined(c, ext, LOG, QLOG, window=25, prefix=100, shifts=(0, 1)):
    """sum over windows of the best shift's standardised bigram and quadgram scores"""
    n = min(len(c), prefix)
    total = np.zeros(ext.shape[0])
    bm, bs = BIGRAM_NULL
    qm, qs = QUAD_NULL
    for start in range(0, n - window, window):
        seg = c[start:start + window]
        best = np.full(ext.shape[0], -1e18)
        for sh in shifts:
            a = start + sh
            p = (seg[None, :] - ext[:, a:a + window]).astype(np.int32) % N
            bg = LOG[p[:, :-1] * N + p[:, 1:]].mean(axis=1)
            qg = QLOG[p[:, :-3] * N ** 3 + p[:, 1:-2] * N ** 2 + p[:, 2:-1] * N + p[:, 3:]].mean(axis=1)
            sc = (bg - bm) / bs + (qg - qm) / qs
            best = np.maximum(best, sc)
        total += best
    return total


def screen_quad_only(c, ext, QLOG, window=25, prefix=100, shifts=(0, 1)):
    n = min(len(c), prefix)
    total = np.zeros(ext.shape[0])
    qm, qs = QUAD_NULL
    for start in range(0, n - window, window):
        seg = c[start:start + window]
        best = np.full(ext.shape[0], -1e18)
        for sh in shifts:
            a = start + sh
            p = (seg[None, :] - ext[:, a:a + window]).astype(np.int32) % N
            qg = QLOG[p[:, :-3] * N ** 3 + p[:, 1:-2] * N ** 2 + p[:, 2:-1] * N + p[:, 3:]].mean(axis=1)
            best = np.maximum(best, (qg - qm) / qs)
        total += best
    return total
