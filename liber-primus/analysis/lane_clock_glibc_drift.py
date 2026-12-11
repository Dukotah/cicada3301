#!/usr/bin/env python3
"""Lane 101 -- the clock block, re-scored by the drift-aware instrument (glibc first).

Lane 62 closed the clock-seed class -- every whole minute 2012-01-01..2015-01-01, six generator
families, 1 578 240 seeds -- with the batched S=16 scorer at n = 240.  Lane 95 showed what that scorer
cannot see: an accumulated key drift beyond 16 symbols.  At n = 240 the drift is ~7, so lane 62's test
was inside the window and is *not* the thing being criticised here; but the corpus is 12 956 runes, and
the honest test is at a length where the drift can exceed the window.  n = 1200 gives a drift of ~33 at
the corpus' own refusal rate, i.e. twice the window, and still takes 10x less key generation than the
full book.

This lane redoes the highest-prior family of the block -- glibc `random()` TYPE_3, the generator a 2012
Linux C program gets for free, and the family round18/L1 ranked first -- through the drift-aware kernel.

Gates before any null:
  * `srand(1)` must reproduce 1804289383, 846930886, 1681692777 (glibc's documented first three);
  * the vectorised generator must agree with a scalar transcription on 8 seeds x 5 000 draws;
  * a plant: a corpus-length plant whose key is this generator's stream at a chosen clock seed must be
    recovered by the kernel over a window of nearby seeds.

Usage: py -3 lane_clock_glibc_drift.py check | plant | sweep [n]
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

import lane_continuous2 as lc        # noqa: E402
import lane_keyspace_batch as KB     # noqa: E402
from lane_gpu_drift_kernel import score_kernel   # noqa: E402

N = 29
M32 = (1 << 32) - 1
INT32_MAX = 0x7FFFFFFF
DEG = 31          # TYPE_3 degree
SEP = 3           # separation


def glibc_raws_scalar(seed, n):
    """Reference: glibc's random_r TYPE_3, transcribed from stdlib/random_r.c."""
    st = [0] * DEG
    if seed == 0:
        seed = 1
    st[0] = seed & 0xFFFFFFFF
    if st[0] > INT32_MAX:
        st[0] -= 1 << 32
    for i in range(1, DEG):
        hi = int(st[i - 1] / 127773)
        lo = st[i - 1] % 127773
        word = 16807 * lo - 2836 * hi
        if word < 0:
            word += 2147483647
        st[i] = word
    # state[31..33] = state[0..2] -- handled by the ring below
    hist = st + st[:3]
    f, r = SEP, 0
    out = []
    for _ in range(n + 310):
        hist[f] = (hist[f] + hist[r]) & M32
        val = (hist[f] >> 1) & INT32_MAX
        f = (f + 1) % DEG
        r = (r + 1) % DEG
        if _ >= 310:
            out.append(val)
    return out


def glibc_raws_vec(seeds, n):
    """Vectorised across seeds: (B, n) of 31-bit draws, same recurrence."""
    seeds = np.asarray(seeds, dtype=np.int64).copy()
    seeds[seeds == 0] = 1
    st = np.empty((seeds.size, DEG), dtype=np.int64)
    st[:, 0] = seeds
    for i in range(1, DEG):
        prev = st[:, i - 1]
        hi = prev // 127773
        lo = prev % 127773
        word = 16807 * lo - 2836 * hi
        word = np.where(word < 0, word + 2147483647, word)
        st[:, i] = word
    hist = st.copy()                                   # 31 words; f cycles 3..30 then 0..2
    out = np.empty((seeds.size, n), dtype=np.int64)
    for t in range(n + 310):
        f = (t + SEP) % DEG
        r = t % DEG
        hist[:, f] = (hist[:, f] + hist[:, r]) & M32
        if t >= 310:
            out[:, t - 310] = (hist[:, f] >> 1) & INT32_MAX
    return out


def check():
    print("== 1. reference draws for srand(1)")
    ref = glibc_raws_scalar(1, 3)
    print("   scalar: %s" % ref)
    ok1 = ref == [1804289383, 846930886, 1681692777]
    print("   matches glibc documentation: %s" % ok1)
    print("== 2. vectorised against scalar, 8 seeds x 5000 draws")
    seeds = [1, 2, 3301, 1374181080, 1346778180, 1338409920, 2 ** 31 - 1, 12345]
    V = glibc_raws_vec(seeds, 5000)
    worst = 0
    for b, sd in enumerate(seeds):
        s = glibc_raws_scalar(sd, 5000)
        d = int(np.max(np.abs(V[b] - np.array(s))))
        worst = max(worst, d)
        print("   seed %-12d max |delta| %d" % (sd, d))
    print("   vectorised parity: %s" % ("PASS" if worst == 0 else "FAIL"))
    return 0 if (ok1 and worst == 0) else 1


FAMILY = "glibc"


def _keys(seeds, n):
    """Keys for a batch of clock seeds.  glibc: raw % 29 (lane 62's _mod29)."""
    if FAMILY == "glibc":
        return (glibc_raws_vec(seeds, n) % N).astype(np.int8)
    if FAMILY == "cpyth":
        # CPython `random.seed(int)`: the int is split into 32-bit words and fed to init_by_array.
        from lane_flags_readjudicate import streams_chain
        return streams_chain(np.asarray(seeds, dtype=np.uint32), n).astype(np.int8)
    raise SystemExit("unknown family %r" % FAMILY)


def plant(n=1200, half=1 << 11):
    import cupy as cp
    L2 = KB.model()
    truth = 1374181080
    m = n + 400
    K = glibc_raws_scalar(truth, 3 * n)
    import lane_vdelete_markov as VD
    rng = random.Random(1)
    P = VD.english_plain(n, rng)
    Kn = [x % N for x in K]
    supp = 0.812884
    C, j, prev = [], 0, None
    for p in P:
        while True:
            c = (p + Kn[j]) % N
            if prev is not None and c == prev and rng.random() < supp:
                j += 1
                continue
            break
        C.append(c)
        j += 1
        prev = c
    print("plant n=%d drift=%d truth=%d" % (n, j - n, truth))
    t0 = time.time()
    best, best_seed = -1e18, None
    ch = 2048
    for lo in range(truth - half, truth + half, ch):
        seeds = np.arange(lo, min(lo + ch, truth + half), dtype=np.int64)
        Kg = cp.asarray(_keys(seeds, m))
        sc = score_kernel(C, Kg, L2)
        b = int(np.argmax(sc))
        if sc[b] > best:
            best, best_seed = float(sc[b]), int(seeds[b])
        del Kg
        cp.get_default_memory_pool().free_all_blocks()
    print("scanned %d in %.1f s; best %.4f at %s -> %s" % (2 * half, time.time() - t0, best, best_seed,
          "RECOVERED" if best_seed == truth else "MISSED"))
    return 0 if best_seed == truth else 1


def sweep(n=1200, chunk=4096):
    global FAMILY
    import cupy as cp
    L2 = KB.model()
    lo_min, hi_min = 1325376000, 1420070400     # 2012-01-01 .. 2015-01-01, UTC seconds
    seeds_all = np.arange(lo_min, hi_min, 60, dtype=np.int64)
    m = n + 400
    Cc = [r for pg in lc.pages_unsolved() for r in pg][:n]
    print("clock block: %d whole minutes, n=%d, key width %d" % (len(seeds_all), n, m))
    t0 = time.time()
    med = sd = None
    flags = []
    counts = {}
    best, best_seed = -1e18, None
    done = 0
    for lo in range(0, len(seeds_all), chunk):
        seeds = seeds_all[lo:lo + chunk]
        Kg = cp.asarray(_keys(seeds, m))
        sc = score_kernel(Cc, Kg, L2)
        if med is None:
            med, sd = float(np.median(sc)), float(np.std(sc))
            print("   null from first chunk: median %.4f sd %.4f" % (med, sd))
        b = int(np.argmax(sc))
        if float(sc[b]) > best:
            best, best_seed = float(sc[b]), int(seeds[b])
        z = (sc - med) / max(sd, 1e-9)
        for t in (4.0, 4.5, 5.0, 5.5, 6.0):
            counts["%.1f" % t] = counts.get("%.1f" % t, 0) + int((z > t).sum())
        if z.max() > 4.5:
            i = int(np.argmax(z))
            flags.append({"seed": int(seeds[i]), "score": float(sc[i]), "z": float(z[i])})
        done += len(seeds)
        del Kg
        cp.get_default_memory_pool().free_all_blocks()
        if done % (chunk * 20) == 0 or done == len(seeds_all):
            print("   %8d/%d  %.0f/s  best %.4f (%s)  flags %d  %s"
                  % (done, len(seeds_all), done / max(time.time() - t0, 1e-9), best, best_seed,
                     len(flags), counts))
            sys.stdout.flush()
    print("done %d candidates in %.1f s; best %.4f at %s; flags %d"
          % (done, time.time() - t0, best, best_seed, len(flags)))
    import json
    json.dump({"family": FAMILY, "n": n, "best": best, "best_seed": best_seed,
               "null_median": med, "null_sd": sd, "counts": counts, "flags": flags},
              open("clock_%s_drift.json" % FAMILY, "w", encoding="utf-8"), indent=1)
    return 0


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "check"
    if mode == "check":
        return check()
    if mode == "plant":
        return plant()
    if mode == "sweep":
        global FAMILY
        n = int(sys.argv[2]) if len(sys.argv) > 2 else 1200
        if len(sys.argv) > 3:
            FAMILY = sys.argv[3]
        return sweep(n)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
