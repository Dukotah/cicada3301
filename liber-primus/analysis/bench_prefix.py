#!/usr/bin/env python3
"""Lane 160c -- does prefix screening keep the truth, and what does it buy?

The measured cost model is that the full-length beam is ~88 % of a lane (key generation is 12 %), and that neither a
different kernel nor a bigger batch improves it -- one seed costs a 12 956-position dependent chain over its own key
row, and that is the floor for full scoring.  The only way left to move the number is to *not* full-score every seed:

  screen   score the first P runes of every seed        (cost ~ P/n of a full pass)
  keep     seeds whose prefix score clears `prebar` sd  (bar measured on the prefix null of the same chunk)
  confirm  full-score only those, and let the ledger record the survivors

This is only legitimate if the truth cannot be screened out.  The test is the project's usual one: a plant whose seed is
known, inside a batch of ordinary seeds, and the question is (a) where the truth ranks on the prefix, (b) whether the
full score still finds it, (c) how many seeds have to be full-scored.

Usage: python3 bench_prefix.py [batch] [seeds_around_truth] [P...]
"""
from __future__ import annotations

import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lane_continuous2 as lc            # noqa: E402
import lane_keyspace_batch as KB         # noqa: E402
import lane_vdelete_markov as VD         # noqa: E402
from lane_gpu_drift_kernel import php_keys_device, score_kernel   # noqa: E402

N = 29
SUPP = 0.812884
TRUTH = 1357171691


def main():
    import cupy as cp
    B = int(sys.argv[1]) if len(sys.argv) > 1 else 8192
    half = int(sys.argv[2]) if len(sys.argv) > 2 else 4096
    prefixes = [int(x) for x in sys.argv[3:]] or [1000, 2000, 3000, 4000]

    L2 = KB.model()
    C = [r for pg in lc.pages_unsolved() for r in pg]
    n = len(C)
    m = n + 1400

    # a real plant through the encoder, so the ciphertext is one the instrument is known to read
    import random
    K = php_keys_device([TRUTH], 3 * n, red=1).get()[0].astype(np.int64).tolist()
    rng = random.Random(1)
    P = VD.english_plain(n, rng)
    Cplant, j, prev = [], 0, None
    for p in P:
        while True:
            c = (p + K[j]) % N
            if prev is not None and c == prev and rng.random() < SUPP:
                j += 1
                continue
            break
        Cplant.append(c)
        j += 1
        prev = c
    print("plant: n=%d drift=%d truth seed %d" % (n, j - n, TRUTH))

    seeds = np.arange(TRUTH - half, TRUTH - half + B, dtype=np.uint32)
    Kg = php_keys_device(seeds, m, red=1)
    t0 = time.time()
    full = np.asarray(score_kernel(Cplant, Kg, L2))
    cp.cuda.Stream.null.synchronize()
    t_full = time.time() - t0
    it = int(np.argmax(full))
    print("full pass: %.2f s (%.0f seeds/s)  best %.4f at seed %d  truth ranks %d"
          % (t_full, B / t_full, full[it], int(seeds[it]),
             int(np.sum(full > full[int(TRUTH - seeds[0])])) + 1))

    for Pn in prefixes:
        t0 = time.time()
        pre = np.asarray(score_kernel(Cplant[:Pn], Kg, L2))
        cp.cuda.Stream.null.synchronize()
        t_pre = time.time() - t0
        med, sd = float(np.median(pre)), float(np.std(pre))
        z = (pre - med) / max(sd, 1e-9)
        zt = float(z[int(TRUTH - seeds[0])])
        line = "P=%5d  %.2f s (%.1f%% of full)  truth prefix z %+6.2f" % (Pn, t_pre, 100 * t_pre / t_full, zt)
        for bar in (4.0, 8.0, 12.0):
            keep = np.flatnonzero(z > bar)
            t0 = time.time()
            if keep.size:
                sc = np.asarray(score_kernel(Cplant, Kg[keep], L2))
                cp.cuda.Stream.null.synchronize()
                found = int(seeds[keep[int(np.argmax(sc))]]) == TRUTH
            else:
                found = False
            t_conf = time.time() - t0
            sp = B / (t_pre + t_conf)
            line += " | bar %.0f: keep %5d (%.2f%%), truth kept %s, recovered %s, %.0f seeds/s (%.2fx)" % (
                bar, keep.size, 100.0 * keep.size / B, bool(zt > bar), found, sp, sp / (B / t_full))
        print(line)
        sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
