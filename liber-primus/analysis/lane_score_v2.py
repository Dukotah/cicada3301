#!/usr/bin/env python3
"""Lane 84 (q27) -- the corrected batched scorer, verified against the reference and timed.

Lane 83 established the general instrument (a refusal consumes one or two key
symbols, one log(supp) per refusal event, legality only where the attempt
happened) and it recovers both skip variants at the same English-level score.
This lane turns it into a batched scorer shaped like `KB.score_batch`, proves it
agrees with the reference DP exactly, and measures what it costs -- because the
2**32 sweep has to be restarted on it, and the price decides how that restart is
scheduled.

One simplification makes the vectorisation cheap. All refused attempts at a
position share the same plaintext `p`, and each must reproduce the previous
cipher symbol, so with `c = p + K`:

    legality  <=>  K[j] == K[i+o]   for every index j where an attempt was refused

so the check is a comparison of key *values*, not an arithmetic relation. That is
what makes a (B, S+1) formulation possible: the plaintext at an offset is
determined by the offset itself, p = C[i+s] - K[i+s+o], so no plaintext
dimension is needed in the state.

Usage:
  py -3 lane_score_v2.py verify     # agreement with lane_mixed_dp.dp_mixed, must be 0
  py -3 lane_score_v2.py bench      # candidates/second at several batch sizes
"""
from __future__ import annotations

import itertools
import math
import os
import random
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lane_continuous2 as lc              # noqa: E402
import lane_keyspace_batch as KB           # noqa: E402
import lane_keyskip_markov as KS           # noqa: E402
from lane_mixed_dp import dp_mixed         # noqa: E402

N = 29
SUPP = 0.83
BIG = -1e9
SEQS = ((), (1,), (2,), (1, 1), (1, 2), (2, 1), (2, 2))


def score_batch_v2(C, Kb, L2, S=16, supp=SUPP, seqs=SEQS):
    """Batched best score.  Kb is (B, len(C) + S + 2).  Returns (B,)."""
    B = Kb.shape[0]
    n = len(C)
    Ca = np.asarray(C, dtype=np.int64)
    logs = math.log(supp)
    lognf = math.log(max(1e-12, 1.0 - supp))
    # only offset 0 is a legal start: every other one would let a path begin mid-stream
    A = np.full((B, S + 1), BIG)
    A[:, 0] = 0.0
    Pprev = (Ca[0] - Kb[:, :S + 1]) % N
    for i in range(1, n):
        new = np.full((B, S + 1), BIG)
        same = Ca[i] == Ca[i - 1]
        for o in range(S + 1):
            k0 = Kb[:, i + o]
            p_first = k0                                    # key value of the first attempt
            pc_fin = (Ca[i] - Kb[:, i + o:i + o + 1]) % N     # offset o == no refusal
            gain0 = L2[Pprev[:, o], pc_fin[:, 0]]
            if same:
                gain0 = gain0 + lognf
            np.maximum(new[:, o], A[:, o] + gain0, out=new[:, o])
            for seq in seqs:
                if not seq:
                    continue
                fin = o + sum(seq)
                if fin > S:
                    break
                legal = np.ones(B, dtype=bool)
                cum = 0
                for step in seq:
                    legal &= (Kb[:, i + o + cum] == p_first)
                    cum += step
                if not legal.any():
                    continue
                pc = (Ca[i] - Kb[:, i + fin]) % N
                cand = A[:, o] + L2[Pprev[:, o], pc] + len(seq) * logs
                np.maximum(new[:, fin], np.where(legal, cand, BIG), out=new[:, fin])
        A = new
        Pprev = (Ca[i] - Kb[:, i:i + S + 1]) % N
    return A.max(axis=1) / n


def brute_force(C, K, L2, S, seqs=SEQS, supp=SUPP):
    """Exhaustive max over all refusal-sequence assignments -- the ground truth."""
    logs = math.log(supp)
    lognf = math.log(max(1e-12, 1.0 - supp))
    best = BIG
    m = len(C)
    for combo in itertools.product(seqs, repeat=m - 1):
        o = 0
        val = 0.0
        ok = True
        p_prev = (C[0] - K[0]) % N
        for i, seq in enumerate(combo, start=1):
            fin = o + sum(seq)
            idx = i + fin
            if fin > S or idx >= len(K):
                ok = False
                break
            tar = C[i - 1]
            p = (tar - K[i + o]) % N
            cum = 0
            for step in seq:
                j = i + o + cum
                if j >= len(K) or (p + K[j]) % N != tar:
                    ok = False
                    break
                cum += step
            if not ok:
                break
            pc = (C[i] - K[idx]) % N
            val += L2[p_prev, pc] + len(seq) * logs
            if not seq and C[i] == C[i - 1]:
                val += lognf
            p_prev = pc
            o = fin
        if ok and val > best:
            best = val
    return best / m


def brute_gate():
    """The gate that matters: the fast scorer must equal exhaustive enumeration."""
    L2 = KB.model()
    rng = random.Random(3301)
    n = 240
    P = lc.english_stream(n)
    K = [rng.randrange(29) for _ in range(4 * n + 4096)]
    worst = 0.0
    for name, C in (("two-draw", lc.enc_book(P[:6], K, supp=SUPP)),
                    ("single-draw", KS.encipher_keyskip(P[:6], K, supp=SUPP, seed=12345)[0])):
        for S in (3, 4):
            bf = brute_force(C, K, L2, S)
            Kb = np.asarray(K[:len(C) + S + 2], dtype=np.int64)[None, :]
            fast = float(np.ravel(score_batch_v2(C, Kb, L2, S=S))[0])
            d = abs(fast - bf)
            worst = max(worst, d)
            print("  %-12s S=%d: brute %+.6f  fast %+.6f  |delta| %.2e" % (name, S, bf, fast, d))
    print("  brute-force gate: worst |delta| %.2e -> %s" % (worst, "PASS" if worst < 1e-9 else "FAIL"))
    return 0 if worst < 1e-9 else 1


def verify():
    L2 = KB.model()
    rng = random.Random(3301)
    n, S = 240, 16
    P = lc.english_stream(n)
    K = [rng.randrange(29) for _ in range(4 * n + 4096)]
    plants = {
        "two-draw": lc.enc_book(P, K, supp=SUPP),
        "single-draw": KS.encipher_keyskip(P, K, supp=SUPP, seed=12345)[0],
    }
    worst = 0.0
    for name, C in plants.items():
        cands = [K] + [[rng.randrange(29) for _ in range(len(C) + S + 2)]
                       for _ in range(15)]
        Kb = np.zeros((len(cands), len(C) + S + 2), dtype=np.int64)
        for b, kk in enumerate(cands):
            Kb[b, :] = kk[:Kb.shape[1]]
        fast = score_batch_v2(C, Kb, L2, S=S)
        # compare at equal capability: SEQS allows at most two refusals per position
        slow = np.array([dp_mixed(C, list(kk), L2, SUPP, S, maxref=2) for kk in cands])
        d = float(np.max(np.abs(fast - slow)))
        worst = max(worst, d)
        print("  %-12s true-key score: fast %+.4f  reference %+.4f   max |delta| over %d candidates = %.3e"
              % (name, fast[0], slow[0], len(cands), d))
        # the property that decides whether the instrument is right
        print("               (the true-path score must sit at the English level, ~ -2.72)")
    print("  worst |delta| = %.3e -> %s" % (worst, "IDENTICAL" if worst < 1e-9 else "MISMATCH"))
    return 0 if worst < 1e-9 else 1


def bench():
    L2 = KB.model()
    rng = np.random.default_rng(7)
    n, S = 240, 16
    C = [int(x) for x in rng.integers(0, N, size=n)]
    for B in (4096, 32768, 131072):
        Kb = rng.integers(0, N, size=(B, n + S + 2), dtype=np.int64)
        t0 = time.time()
        score_batch_v2(C, Kb, L2, S=S)
        dt = time.time() - t0
        print("  B = %7d: %.1f s -> %8.0f candidates/s" % (B, dt, B / dt))
    print("  (KB.score_batch was measured at ~2 955 candidates/s per core; the 2**32 run")
    print("   on the GPU at 24 794/s finishes in 48 h.  Divide that by the ratio here.)")
    return 0


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "verify"
    if mode == "brute":
        sys.exit(brute_gate())
    sys.exit(verify() if mode == "verify" else bench())
