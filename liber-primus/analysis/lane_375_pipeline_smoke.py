"""Smoke-test the two-stage six-rune pipeline on a slice that contains the planted key.

The screen changed from bigrams to a bigram pool plus a quadgram re-rank, so the pipeline has to be shown to work before
seven shards are pointed at it: run search_page over a few batches of the control page's key space, chosen to include
the batch that holds the known six-rune key, and check that key comes back and that the module's own bookkeeping (pool
size, quadgram ranking, decode) runs end to end.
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
PLANT = [3, 11, 20, 7, 25, 2]


def index_of(key):
    v = 0
    for x in key:
        v = v * N + int(x)
    return v


def main():
    LOG = m264.bigram_table().reshape(N, N).astype(np.float64)
    plain = np.array(l318.ref_seq()[:252], dtype=np.int32)
    ct = l318.encode_periodic(plain, PLANT, 0.775, np.random.RandomState(3301))
    target = index_of(PLANT)
    batch = 20000
    orig = l340.batches

    def slice_batches(b=None):
        starts = sorted({0, max(0, target // batch * batch), 5 * 1000000})
        for s in starts:
            idx = np.arange(s, s + batch, dtype=np.int64)
            yield s, np.stack(np.unravel_index(idx, (N,) * l340.L), axis=1).astype(np.int16)

    l340.batches = slice_batches
    t0 = time.time()
    rows = l340.search_page(ct, LOG, keep=300)
    l340.batches = orig
    keys = [r["key"] for r in rows]
    out = {"planted_key": PLANT, "found_at_rank": next((i + 1 for i, k in enumerate(keys) if k == PLANT), None),
           "rows": len(rows), "top": rows[0], "matched_partial": sum(
               1 for a, b in zip(l340.dp_key(ct, PLANT, LOG)[1], l318.ref_seq()) if a == b),
           "seconds": round(time.time() - t0, 1)}
    print(out, flush=True)


if __name__ == "__main__":
    main()
