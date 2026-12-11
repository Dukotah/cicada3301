#!/usr/bin/env python3
"""Lane 85 (q27e) -- GPU port of the corrected refusal scorer, and the bar it needs.

The pruned sequence set collapses the model. With `(), (1), (2)` every refusal is
a *single* attempt at the defining index, so the legality condition
`K[j] == K[i+o]` is vacuously true (it is the same index). What is left is:

    at each position, advance the key cursor by 0, 1 or 2;
    each advance costs log(supp);  printing a repeat without advancing
    costs log(1 - supp);  the printed symbol uses key index i + fin.

Compare `KB.score_batch`, which advances by 0..S with a legality check spanning
the whole window. So the corrected instrument is not more expensive than the old
one at all -- it is *cheaper* (three transitions per offset instead of S+1 with
masks), and the earlier numpy timing (534 candidates/s) was Python loop overhead,
not the model.

Two gates before any number is quoted:

  * parity with the numpy implementation from lane 84 (`score_batch_v2` with the
    pruned set), which is itself gated by exhaustive enumeration -- must be 0;
  * the plant check: both skip variants must land on the English-level score.

Then this lane measures what the corrected instrument needs and does not have: a
null and an EVT bar of its own. The old null (-4.6564 +- 0.0774) does not transfer,
because a permissive advance structure raises the null by construction.

Usage (WSL, GPU free):
  python3 lane_gpu_v2.py verify         # CPU vs GPU parity, then the plants
  python3 lane_gpu_v2.py bench          # candidates/second at several batch sizes
  python3 lane_gpu_v2.py bar --bits 24  # null, exceedance rate, EVT bar
"""
from __future__ import annotations

import math
import os
import random
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lane_continuous2 as lc      # noqa: E402
import lane_keyspace_batch as KB   # noqa: E402
import lane_keyskip_markov as KS   # noqa: E402
from lane_score_v2 import score_batch_v2, SEQS  # noqa: E402

N = 29
SUPP = 0.83
BIG = -1e9
STEPS = (0, 1, 2)


def score_gpu_v2(C, Kb, L2, S=16, supp=SUPP, cp=None):
    """GPU version: advance 0, 1 or 2 key symbols per position, one event each."""
    if cp is None:
        import cupy as cp
    B = Kb.shape[0]
    n = len(C)
    Ca = cp.asarray(np.asarray(C, dtype=np.int64))
    Kg = cp.asarray(np.asarray(Kb, dtype=np.int64))
    L2g = cp.asarray(np.asarray(L2))
    logs = math.log(supp)
    lognf = math.log(max(1e-12, 1.0 - supp))
    A = cp.full((B, S + 1), BIG, dtype=cp.float64)
    A[:, 0] = 0.0
    Pprev = (Ca[0] - Kg[:, :S + 1]) % N
    for i in range(1, n):
        new = cp.full((B, S + 1), BIG, dtype=cp.float64)
        same = int(Ca[i]) == int(Ca[i - 1])
        for o in range(S + 1):
            pc = (Ca[i] - Kg[:, i + o]) % N
            gain0 = L2g[Pprev[:, o], pc]
            if same:
                gain0 = gain0 + lognf
            new[:, o] = cp.maximum(new[:, o], A[:, o] + gain0)
            for step in (1, 2):
                fin = o + step
                if fin > S:
                    break
                pc2 = (Ca[i] - Kg[:, i + fin]) % N
                cand = A[:, o] + L2g[Pprev[:, o], pc2] + logs
                new[:, fin] = cp.maximum(new[:, fin], cand)
        A = new
        Pprev = (Ca[i] - Kg[:, i:i + S + 1]) % N
    return cp.asnumpy(A.max(axis=1)) / n


def _plants(n=240):
    rng = random.Random(3301)
    P = lc.english_stream(n)
    K = [rng.randrange(29) for _ in range(4 * n + 4096)]
    return K, {
        "two-draw": lc.enc_book(P, K, supp=SUPP),
        "single-draw": KS.encipher_keyskip(P, K, supp=SUPP, seed=12345)[0],
    }


def verify():
    import cupy as cp
    L2 = KB.model()
    S = 16
    K, plants = _plants()
    rng = random.Random(11)
    worst = 0.0
    for name, C in plants.items():
        cands = [K] + [[rng.randrange(29) for _ in range(len(C) + S + 2)] for _ in range(15)]
        Kb = np.zeros((len(cands), len(C) + S + 2), dtype=np.int64)
        for b, kk in enumerate(cands):
            Kb[b, :] = kk[:Kb.shape[1]]
        cpu = score_batch_v2(C, Kb, L2, S=S, seqs=((), (1,), (2,)))
        gpu = score_gpu_v2(C, Kb, L2, S=S, cp=cp)
        d = float(np.max(np.abs(cpu - gpu)))
        worst = max(worst, d)
        print("  %-12s true-key: cpu %+.4f  gpu %+.4f   max |delta| over %d = %.3e"
              % (name, cpu[0], gpu[0], len(cands), d))
    print("  parity: worst |delta| %.3e -> %s" % (worst, "PASS" if worst < 1e-9 else "FAIL"))
    # the property that decides whether the instrument is admissible
    for name, C in plants.items():
        Kb = np.asarray(K[:len(C) + S + 2], dtype=np.int64)[None, :]
        s = float(score_gpu_v2(C, Kb, L2, S=S, cp=cp)[0])
        print("  %-12s true-path score %+.4f (English level is -2.72)" % (name, s))
    return 0 if worst < 1e-9 else 1


def bench():
    import cupy as cp
    L2 = KB.model()
    S = 16
    rng = np.random.default_rng(7)
    C = [int(x) for x in rng.integers(0, N, size=240)]
    for B in (65536, 262144):
        Kb = rng.integers(0, N, size=(B, 240 + S + 2), dtype=np.int64)
        score_gpu_v2(C, Kb[:1024], L2, S=S, cp=cp)   # warm up
        t0 = time.time()
        score_gpu_v2(C, Kb, L2, S=S, cp=cp)
        dt = time.time() - t0
        print("  B = %7d: %.1f s -> %8.0f candidates/s" % (B, dt, B / dt))
    return 0


def bar(bits=24, chunk=262144):
    import cupy as cp
    L2 = KB.model()
    S = 16
    _, plants = _plants()
    K, _ = _plants()
    seq = plants["single-draw"]
    rng = np.random.default_rng(7)
    Kb0 = rng.integers(0, N, size=(256, 240 + S + 2), dtype=np.int64)
    sc0 = score_gpu_v2(seq, Kb0, L2, S=S, cp=cp)
    mu, sd = float(sc0.mean()), float(sc0.std())
    print("null from 256 keys: %+.4f +- %.4f" % (mu, sd), flush=True)
    total = 1 << bits
    done = 0
    best = -1e9
    above = {}
    zs = []
    t0 = time.time()
    while done < total:
        take = min(chunk, total - done)
        Kb = rng.integers(0, N, size=(take, 240 + S + 2), dtype=np.int64)
        sc = score_gpu_v2(seq, Kb, L2, S=S, cp=cp)
        z = (sc - mu) / sd
        if sc.max() > best:
            best = float(sc.max())
        for lvl in (4.0, 4.5, 5.0, 5.5, 6.0):
            above[lvl] = above.get(lvl, 0) + int(np.sum(z > lvl))
        zs.extend(float(v) for v in z if v > 4.5)
        done += take
        print("  %9d/%d  %.0f/s  max z %+.3f  above 5: %d  (%.0f s)"
              % (done, total, done / (time.time() - t0), (best - mu) / sd,
                 above.get(5.0, 0), time.time() - t0), flush=True)
    print()
    print("scanned %d keys in %.0f s; max score %+.4f -> z %+.3f"
          % (total, time.time() - t0, best, (best - mu) / sd))
    for lvl in sorted(above):
        rate = above[lvl] / total
        print("  exceedances z > %.1f: %6d  (rate %.3e)" % (lvl, above[lvl], rate))
    if above.get(5.0):
        rate = above[5.0] / total
        beta = None
        if above.get(6.0) and above.get(5.0):
            beta = 1.0 / math.log(above[5.0] / above[6.0])
            print("  exponential tail fit: rate(5) = %.3e, implied beta = %.3f" % (rate, beta))
            for nb in (24, 28, 32):
                exp_n = rate * (1 << nb)
                print("    bar at 2**%d: %6.2f  (expected %.0f exceedances above 5)"
                      % (nb, 5.0 + beta * math.log(exp_n), exp_n))
    return 0


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "verify"
    if mode == "bench":
        sys.exit(bench())
    if mode == "bar":
        bits = 24
        if "--bits" in sys.argv:
            bits = int(sys.argv[sys.argv.index("--bits") + 1])
        sys.exit(bar(bits))
    sys.exit(verify())
