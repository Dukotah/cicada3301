"""Build a rune-quadgram screen and measure whether it finds a key the bigram screen misses at L = 6.

The ladders screen a hundred-rune prefix with a KJV bigram table and keep the best 300 keys per page.  Lane 371
measured what that screen's decision looks like: on a real page the true key stands 4.4 null standard deviations above
the random mean under bigrams and 5.2 under the four-register quadgram model the rig already uses, so the two
instruments differ by roughly a factor of sixty in expected false positives.  That difference is decisive at L = 6:
29^6 = 5.9e8 keys at a tail probability of 5e-6 puts about 3 200 chance keys above the true key's level under bigrams -
more than a keep of 300 can hold - and about 47 under quadgrams, which the pool does hold.  If that is right, the
six-rune sweep now running cannot succeed by construction, and a quadgram screen would repair it.  So: build a
29^4 rune-quadgram table from the same English the rig's model uses, plant a six-rune key in a page built the way
EXP-345's control was, screen a contiguous slice of the key space with both instruments, and count how many keys beat
the planted one under each.  Empirical, not extrapolated.
"""
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402
from lane_318_four_keys import encode_periodic, ref_seq  # noqa: E402

N = 29
L = 6
PREFIX = 100
W = 25
SLICE = 10 ** 7
BATCH = 200000
PLANT = [3, 11, 20, 7, 25, 2]
Q = 0.775


def rune_quadgrams(prefix=6_000_000):
    """29^4 table of rune-quadgram log probabilities from the same KJV text the bigram table uses"""
    txt = open(os.path.join(m264.LP, "data", "kjv.txt"), encoding="utf-8", errors="ignore").read(prefix)
    s = np.array(m264.to_idx(txt), dtype=np.int64)
    tab = np.zeros(N ** 4, dtype=np.float64)
    idx = (s[:-3] * N ** 3 + s[1:-2] * N ** 2 + s[2:-1] * N + s[3:])
    np.add.at(tab, idx, 1.0)
    tab += 1.0
    return np.log(tab / tab.sum())


def tile(key6, n):
    reps = int(np.ceil(n / L)) + 1
    return np.tile(key6, (1, reps))[:, :n]


def screen(c, ext, table, order):
    """piecewise window score, best of shifts 0/1 per window; order = 2 for bigrams, 4 for quadgrams"""
    n = min(len(c), PREFIX)
    total = np.zeros(ext.shape[0])
    for start in range(0, n - W, W):
        seg = c[start:start + W]
        best = np.full(ext.shape[0], -1e18)
        for sh in (0, 1):
            a = start + sh
            p = (seg[None, :] - ext[:, a:a + W]).astype(np.int32) % N
            if order == 2:
                sc = table[p[:, :-1] * N + p[:, 1:]].mean(axis=1)
            else:
                sc = table[p[:, :-3] * N ** 3 + p[:, 1:-2] * N ** 2 + p[:, 2:-1] * N + p[:, 3:]].mean(axis=1)
            best = np.maximum(best, sc)
        total += best
    return total


def main():
    LOG = m264.bigram_table().reshape(N, N).astype(np.float64).ravel()
    QLOG = rune_quadgrams()
    print("quadgram table %d cells, %d non-empty" % (QLOG.size, int(np.sum(QLOG > np.log(1e-12)))), flush=True)

    plain = np.array(ref_seq()[:252], dtype=np.int32)
    ct = encode_periodic(plain, PLANT, Q, np.random.RandomState(3301))
    print("control page %d runes from key %s" % (len(ct), PLANT), flush=True)

    plant = np.array([PLANT], dtype=np.int16)
    pb = float(screen(ct, tile(plant, PREFIX + 3), LOG, 2)[0])
    pq = float(screen(ct, tile(plant, PREFIX + 3), QLOG, 4)[0])
    print("planted scores: bigram %.4f quadgram %.4f" % (pb, pq), flush=True)

    above_b = above_q = 0
    best_b = best_q = -1e18
    t0 = time.time()
    for start in range(0, SLICE, BATCH):
        idx = np.arange(start, min(start + BATCH, SLICE), dtype=np.int64)
        keys = np.stack(np.unravel_index(idx, (N,) * L), axis=1).astype(np.int16)
        ext = tile(keys, PREFIX + 3)
        sb = screen(ct, ext, LOG, 2)
        sq = screen(ct, ext, QLOG, 4)
        above_b += int(np.sum(sb > pb))
        above_q += int(np.sum(sq > pq))
        best_b = max(best_b, float(sb.max()))
        best_q = max(best_q, float(sq.max()))
        if start % (BATCH * 5) == 0:
            done = min(start + BATCH, SLICE)
            print("  %d keys  %.0f keys/s  above planted: bigram %d, quadgram %d"
                  % (done, done / (time.time() - t0), above_b, above_q), flush=True)

    out = {"slice": SLICE, "share_of_space": round(SLICE / N ** L, 4), "key": PLANT,
           "ciphertext_runes": int(len(ct)), "planted_bigram": round(pb, 4), "planted_quadgram": round(pq, 4),
           "keys_above_planted": {"bigram": above_b, "quadgram": above_q},
           "extrapolated_full_space": {"bigram": int(above_b * N ** L / SLICE),
                                       "quadgram": int(above_q * N ** L / SLICE)},
           "best_competitor": {"bigram": round(best_b, 4), "quadgram": round(best_q, 4)},
           "seconds": round(time.time() - t0, 1)}
    print(json.dumps(out, ensure_ascii=False, indent=1), flush=True)
    with open(os.path.join(m264.LP, "analysis", "lane_372_quad_screen_power.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
