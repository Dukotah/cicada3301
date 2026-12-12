"""How much of the six-rune screen's margin comes from the two shifts it allows, and how far is the true key above it?

Two questions about the gate in K-INST-17, both answerable in seconds:

  * lane 340's screen allows a window's key phase to be off by at most one rune (SHIFTS = (0, 1)), while a
    hundred-rune prefix at the block's own repair rate carries about two or three repairs, so later windows are
    misaligned by more than one.  What does the true key score if the screen may shift by up to three instead?
  * the rule-of-three bound quoted in EXP-341 says only rank < 297.  The empirical distribution says something
    sharper: how many random keys in the full 594 823 381 would beat a score that sits this far out?
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_340_six_keys as m340  # noqa: E402

N = 29


def screen_with(c, ext, LOG, shifts):
    n = min(len(c), m340.PREFIX)
    total = np.zeros(ext.shape[0])
    for start in range(0, n - m340.W, m340.W):
        seg = c[start:start + m340.W]
        best = np.full(ext.shape[0], -1e18)
        for sh in shifts:
            a = start + sh
            if a + m340.W > ext.shape[1]:
                continue
            p = (seg[None, :] - ext[:, a:a + m340.W]).astype(np.int16) % N
            best = np.maximum(best, LOG[p[:, :-1], p[:, 1:]].mean(axis=1))
        total += best
    return total


def main():
    TAB = m264.bigram_table()
    LOG = TAB.reshape(N, N).astype(np.float64)
    plain = m340.ref_seq()[:252]
    key_true = [3, 11, 20, 7, 25, 2]
    c = m340.encode_periodic(plain, key_true, m340.Q, np.random.RandomState(3301))
    ext = m340.tile(np.array([key_true], dtype=np.int16), m340.PREFIX + 6)

    rng = np.random.RandomState(99)
    rand = rng.randint(0, N, size=(400_000, m340.L)).astype(np.int16)
    rext = m340.tile(rand, m340.PREFIX + 6)
    for shifts in ((0, 1), (0, 1, 2, 3)):
        st = float(screen_with(c, ext, LOG, shifts)[0])
        rs = screen_with(c, rext, LOG, shifts)
        mu, sd = float(rs.mean()), float(rs.std())
        z = (st - mu) / sd
        print("shifts %-12s true %.4f  random mean %.4f sd %.4f max %.4f  z %.2f"
              % (str(shifts), st, mu, sd, float(rs.max()), z), flush=True)
        # what the full space looks like if the tail is Gaussian: how many of 594 823 381 beat the true key?
        from math import erfc, sqrt
        p = 0.5 * erfc(z / sqrt(2))
        print("    expected beaters in the full space: %.3g ; empirical max over this sample sits at z %.2f"
              % (p * N ** m340.L, (float(rs.max()) - mu) / sd), flush=True)


if __name__ == "__main__":
    main()
