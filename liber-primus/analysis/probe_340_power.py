"""Probe lane 340's gate cheaply: where does a known six-rune key rank under the screen actually in use?

The control run in lane 340 enumerates the whole space before it can answer that, which costs half an hour.
This probe answers the same question in about a minute: it scores the true key, then a few million random keys,
and turns the fraction that beat it into a projected rank in the full space.  If the projection is worse than
KEEP = 300, the corpus half has no power and the shards should be restarted with a stronger screen rather than
left to produce a negative that means nothing.
"""
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_340_six_keys as m340  # noqa: E402

N = 29


def main():
    TAB = m264.bigram_table()
    LOG = TAB.reshape(N, N).astype(np.float64)
    plain = m340.ref_seq()[:252]
    key_true = [3, 11, 20, 7, 25, 2]
    cq = m340.encode_periodic(plain, key_true, m340.Q, np.random.RandomState(3301))
    ext_true = m340.tile(np.array([key_true], dtype=np.int16), m340.PREFIX + max(m340.SHIFTS) + 2)
    s_true = float(m340.screen(cq, ext_true, LOG)[0])
    print("true key score on the control page: %.4f  (page %d runes)" % (s_true, len(cq)), flush=True)

    rng = np.random.RandomState(3301)
    total = 0
    beat = 0
    best_rand = -1e18
    scores = []
    t0 = time.time()
    while total < 6_000_000:
        keys = rng.randint(0, N, size=(300_000, m340.L)).astype(np.int16)
        sc = m340.screen(cq, m340.tile(keys, m340.PREFIX + max(m340.SHIFTS) + 2), LOG)
        total += keys.shape[0]
        beat += int((sc >= s_true).sum())
        best_rand = max(best_rand, float(sc.max()))
        scores.append(sc)
    rate = total / (time.time() - t0)
    frac = beat / total
    proj = frac * N ** m340.L
    allsc = np.concatenate(scores)
    print("random keys: mean %.4f sd %.4f max %.4f" % (float(allsc.mean()), float(allsc.std()), best_rand), flush=True)
    print("margin: true key beats the best of %d random keys by %.4f" % (total, s_true - best_rand), flush=True)
    print("sampled %d random keys at %.0f keys/s: %d beat the true key (frac %.3e)"
          % (total, rate, beat, frac), flush=True)
    print("projected rank of the true key in 594 823 381: %.0f  -> %s (KEEP = %d)"
          % (proj, "POWERED" if proj <= m340.KEEP else "NOT POWERED", m340.KEEP), flush=True)
    print("upper bound on the fraction that could beat it (95%%, rule of three): %.2e -> rank < %.0f"
          % (3.0 / total, 3.0 / total * N ** m340.L), flush=True)
    print("prefix %d, shifts %s" % (m340.PREFIX, m340.SHIFTS), flush=True)


if __name__ == "__main__":
    main()
