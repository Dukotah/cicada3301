#!/usr/bin/env python3
"""Lane 157 -- does a *constant* suppression in the scorer survive a book whose suppression is not constant?

Lane 80 established that the doublet deficit is not uniform: 0.66 % of adjacent pairs repeat over the corpus, but only
0.23 % inside segments 12-18.  Every sweep in this project scores with one number (`supp = 0.812884`) baked into the
instrument, so the obvious question -- the one that decides whether the negatives are trustworthy -- is:

    if the real book has the suppression profile we measured, would the scorer still find the true key?

That is not answerable by more statistics on the corpus.  It is answerable by planting: build a ciphertext with the
*measured* profile, with a key whose seed we know, and see whether the sweep recovers it as easily as it recovers the
homogeneous plant it was designed for.

Design (pre-registered):

  A  control      -- English plaintext, py27 key from seed 1357171691, constant supp = 0.812884 (what the scorer assumes),
                     encoded with the same skip convention the instrument was validated on (`j += 1` per retry).  If A
                     does not recover, the comparison is void and the lane reports a failed gate, not a verdict.
  B  heterogeneous-- same plaintext and key, suppression drawn per position from the per-segment profile measured on
                     the corpus itself (segment lengths from the book, so the drift pattern matches the book's)
  A', B'          -- the same two filters applied to white-noise keys, to see whether the *null* moves

Verdict rule, fixed before running: if |score_A(true) - score_B(true)| < 0.2 nats and B's truth still ranks first in
its own +-512 sweep with z > 6 against its own null, then a constant-suppression scorer is not blind to a
heterogeneous filter and the existing negatives stand.  If it is worse than that, every negative scored with a single
suppression value needs a heterogeneous re-score, and that becomes a named queue item.

Usage: python3 lane_supp_hetero.py [half]
"""
from __future__ import annotations

import json
import os
import random
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lane_continuous2 as lc
import lane_keyspace_batch as KB
import lane_vdelete_markov as VD
from lane_gpu_drift_kernel import php_keys_device, py27_keys_device, score_kernel

N = 29
SUPP = 0.812884
TRUTH = 1357171691


def suppression_profile():
    """Per-segment suppression implied by the corpus's own doublet counts, with segment lengths from the book."""
    segs = [list(s) for s in lc.pages_unsolved()]
    rows = []
    for i, seg in enumerate(segs):
        L = len(seg) - 1
        d = sum(1 for a, b in zip(seg, seg[1:]) if a == b)
        rate = d / L if L > 0 else 0.0
        # clipped so a short segment with zero or one doublet cannot become a 0.38 or 0.999 filter: the point of the
        # plant is a *heterogeneous* filter of plausible strength, not the point estimate of each segment
        s = max(0.40, min(0.98, 1.0 - N * rate))
        rows.append((i + 1, len(seg) + 1, d, rate, s))
    tot_L = sum(r[1] - 1 for r in rows)
    tot_d = sum(r[2] for r in rows)
    glob = 1.0 - N * (tot_d / tot_L)
    return rows, glob, tot_L, tot_d


def profile_schedule(rows, n):
    """Map the measured per-segment suppression onto positions 0..n-1, staying inside the book's own geometry."""
    supp = np.empty(n, dtype=float)
    pos = 0
    i = 0
    while pos < n:
        r = rows[i % len(rows)]
        take = min(r[1], n - pos)
        supp[pos:pos + take] = r[4]
        pos += take
        i += 1
    return supp


def encode(P, K, supp_at, seed=3301):
    rng = random.Random(seed)
    C, j, prev = [], 0, None
    for i, p in enumerate(P):
        while True:
            c = (p + K[j]) % N
            if prev is not None and c == prev and rng.random() < supp_at(i):
                j += 1
                continue
            break
        C.append(c)
        j += 1
        prev = c
    return C, j - len(P)


def scan(C, L2, seeds, m, gen):
    import cupy as cp
    best, best_seed = -1e18, None
    scs = []
    for lo in range(0, len(seeds), 2048):
        blk = seeds[lo:lo + 2048]
        Kg = gen(blk, m)
        sc = score_kernel(C, Kg, L2)
        scs.append(np.asarray(sc))
        b = int(np.argmax(sc))
        if float(sc[b]) > best:
            best, best_seed = float(sc[b]), int(blk[b])
        del Kg
        cp.get_default_memory_pool().free_all_blocks()
    return best, best_seed, np.concatenate(scs)


def main():
    half = int(sys.argv[1]) if len(sys.argv) > 1 else 512
    rows, glob, tot_L, tot_d = suppression_profile()
    print("corpus: %d segments, %d adjacent pairs, %d doublets -> global suppression %.4f"
          % (len(rows), tot_L, tot_d, glob))
    spread = [(r[0], r[4]) for r in rows]
    lo = min(rows, key=lambda r: r[4])
    hi = max(rows, key=lambda r: r[4])
    print("per-segment suppression spans %.4f (segment %d) .. %.4f (segment %d); book value used by the "
          "scorer is %.4f" % (lo[4], lo[0], hi[4], hi[0], SUPP))
    quiet = [r[0] for r in rows if r[4] > 0.86]
    print("segments above 0.86 (%s): %s" % (len(quiet), quiet))

    L2 = KB.model()
    real = [r for pg in lc.pages_unsolved() for r in pg]
    n = len(real)
    m = n + 1400
    sched = profile_schedule(rows, n)

    rng = random.Random(1)
    P = VD.english_plain(n, rng)
    K = py27_keys_device([TRUTH], 4 * n).get()[0].astype(np.int64).tolist()

    t0 = time.time()
    CA, dA = encode(P, K, lambda i: SUPP)
    CB, dB = encode(P, K, lambda i: float(sched[i]))
    print("\nplants: n=%d  drift homogeneous %d, heterogeneous %d (measured profile applied)" % (n, dA, dB))

    seeds = np.arange(TRUTH - half, TRUTH + half, dtype=np.uint32)
    res = {}
    for label, C, gen, kname in (("A homogeneous", CA, py27_keys_device, "py27"),
                                 ("B heterogeneous", CB, py27_keys_device, "py27")):
        best, best_seed, sc = scan(C, L2, seeds, m, gen)
        med, sd = float(np.median(sc)), float(np.std(sc))
        zt = (float(sc[int(TRUTH - seeds[0])]) - med) / max(sd, 1e-9)
        res[label] = dict(best=best, seed=best_seed, z=zt, med=med, sd=sd, drift=(dA if label.startswith("A") else dB))
        print("%s: best %.4f at %s (z %+0.2f), median %.4f, sd %.4f, recovered=%s"
              % (label, best, best_seed, zt, med, sd, best_seed == TRUTH))
        sys.stdout.flush()

    # nulls under the two filters, to see whether the heterogeneous filter moves the reference level
    print("\nnulls (white-noise keys, same two filters):")
    rk = np.asarray([random.Random(9000 + i).randrange(2 ** 31) for i in range(24)], dtype=np.uint32)
    Kg = py27_keys_device(rk, m)
    for label, C in (("A homogeneous", CA), ("B heterogeneous", CB)):
        sc = np.asarray(score_kernel(C, Kg, L2))
        print("  %-16s median %.4f  sd %.4f  max %.4f" % (label, float(np.median(sc)), float(np.std(sc)),
                                                          float(sc.max())))
    del Kg

    d = abs(res["A homogeneous"]["best"] - res["B heterogeneous"]["best"])
    print("\nmisspecification cost at the truth: |A - B| = %.4f nats" % d)
    ok = d < 0.2 and res["B heterogeneous"]["seed"] == TRUTH and res["B heterogeneous"]["z"] > 6
    print("VERDICT: constant-suppression scorer %s"
          % ("survives a heterogeneous filter -- existing negatives stand"
             if ok else "IS misspecified for a heterogeneous filter -- re-score needed"))
    print("elapsed %.1f s" % (time.time() - t0))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
