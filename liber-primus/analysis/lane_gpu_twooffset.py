#!/usr/bin/env python3
"""Lane 113 -- the two-offset (V-DELETE) DP on the device, so a sweep can be construction-complete.

Why this is the one that matters.  Every sweep in this project scores candidates with a *keyskip*
instrument, so its nulls speak about one construction out of four.  Lane 112 built the exact V-DELETE DP
(five 29x29 tables from the matrix powers of the bigram, the deletion count as state) and it reads a
V-DELETE plant at 0.28-0.31 nat from English with 63 % of the true deletions recovered -- but on the CPU
at book length it costs ~9 s a candidate, which is 0.003 % of 2**28.

The DP is a poor CPU job and a good GPU one for a specific reason: within a candidate, position i depends
only on position i-1, but across candidates there is no dependency at all.  So one thread per candidate,
the drift state in that thread's local memory, the five tables in shared memory, and no synchronisation
inside the text loop.  Writing V descending in place is exact -- the transitions read V[d-s] with s >= 0,
i.e. strictly smaller indices, which have not been overwritten yet in a descending pass -- so one buffer
per thread suffices.

Gates before any sweep:
  * parity against the CPU DP (`lane_twooffset_dp.score_twooffset`) on a real V-DELETE plant: the two must
    agree to float precision, and the recovered score must be the CPU's;
  * the seed must be recovered by the kernel when it is planted at the window length;
  * the null must be measured on the keys actually swept, never borrowed from another instrument.

Usage:
  py -3 lane_gpu_twooffset.py parity [n]
  py -3 lane_gpu_twooffset.py plant  [half] [n]
  py -3 lane_gpu_twooffset.py bench  [n]
"""
from __future__ import annotations

import json
import math
import os
import random
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

N = 29
DMAX = 340              # drift states; 18.7 % of a 1 200-rune window is 276
SMAX = 4
NEG = -1e18

SRC = r"""
#define DMX 340
#define SMX 4

extern "C" __global__ void twooffset(
    const signed char* __restrict__ K,      /* B x m keys, generated order  */
    const signed char* __restrict__ C,      /* n printed symbols            */
    const float* __restrict__ TAB,          /* (SMX+1) x 841, TAB[s] = log M^(s+1) */
    int B, int n, int m, int dmax, int smax, float logit,
    float* __restrict__ out)
{
    __shared__ float T[(SMX + 1) * 841];
    for (int t = threadIdx.x; t < (SMX + 1) * 841; t += blockDim.x) T[t] = TAB[t];
    __syncthreads();

    int b = blockIdx.x * blockDim.x + threadIdx.x;
    if (b >= B) return;
    const signed char* Kb = K + (long long)b * m;
    float V[DMX];
    for (int d = 0; d <= dmax; d++) V[d] = -1e18f;
    V[0] = 0.0f;

    for (int i = 1; i < n; i++) {
        int ci = (int)C[i], cp = (int)C[i - 1];
        for (int d = dmax; d >= 0; d--) {
            int j = i + d;
            if (j >= m) { V[d] = -1e18f; continue; }
            int pc = (ci - (int)Kb[j]) % 29; if (pc < 0) pc += 29;
            int jp = (i - 1) + d;
            int pp = (cp - (int)Kb[jp]) % 29; if (pp < 0) pp += 29;
            float best = V[d] + T[pp * 29 + pc];
            for (int s = 1; s <= smax && s <= d; s++) {
                if (V[d - s] <= -1e17f) continue;
                int jps = (i - 1) + (d - s);
                int pps = (cp - (int)Kb[jps]) % 29; if (pps < 0) pps += 29;
                float v = V[d - s] + T[s * 841 + pps * 29 + pc] + (float)s * logit;
                if (v > best) best = v;
            }
            V[d] = best;
        }
    }
    float best = V[0];
    for (int d = 1; d <= dmax; d++) if (V[d] > best) best = V[d];
    out[b] = best / (float)n;
}
"""


def _kernel():
    import cupy as cp
    cache = _kernel.__dict__.setdefault("k", {})
    if "twooffset" not in cache:
        cache["twooffset"] = cp.RawKernel(SRC, "twooffset")
    return cache["twooffset"]


def tables(L2, smax=SMAX):
    """TAB[s] = log M^(s+1), flattened, 5 x 841."""
    M = np.exp(np.asarray(L2, dtype=np.float64))
    P = M.copy()
    out = [np.log(P).ravel()]
    for _ in range(smax):
        P = M @ P
        out.append(np.log(P).ravel())
    return np.ascontiguousarray(np.stack(out), dtype=np.float32)


def score_gpu(C, Kg, TAB, logit, dmax=DMAX, smax=SMAX, threads=64):
    """C: printed symbols; Kg: (B, m) int8 keys on the device.  Returns numpy (B,)."""
    import cupy as cp
    B, m = int(Kg.shape[0]), int(Kg.shape[1])
    Cg = cp.asarray(np.asarray(C, dtype=np.int8))
    # NB: numpy 2.x arrays answer `hasattr(a, "device")` (they report "cpu"), so the test has to be a
    # type check, not a duck-type one -- otherwise a numpy table reaches cuLaunchKernel and is rejected.
    TABg = TAB if isinstance(TAB, cp.ndarray) else cp.asarray(np.ascontiguousarray(TAB, dtype=np.float32))
    out = cp.empty(B, dtype=cp.float32)
    k = _kernel()
    k((int((B + threads - 1) // threads),), (threads,),
      (Kg, Cg, TABg, np.int32(B), np.int32(len(C)), np.int32(m), np.int32(dmax), np.int32(smax),
       np.float32(logit), out))
    return out.get()


def _plant(n=1200, frac=0.187, seed=777):
    import lane_vdelete_markov as VD
    import lane_tex_rng as T
    rng = random.Random(1)
    P = VD.english_plain(n, rng)
    K = T.TeXStream(seed).stream(3 * n)
    Cp, truth = [], []
    for i, p in enumerate(P):
        c = (p + K[i]) % N
        drop = rng.random() < frac
        truth.append(1 if drop else 0)
        if not drop:
            Cp.append(c)
    return Cp, K, P, truth


def parity(n=300, seeds=(777,)):
    import cupy as cp
    import lane_keyspace_batch as KB
    import lane_twooffset_dp as TO
    L2 = KB.model()
    Cp, K, P, truth = _plant(n)
    m = len(K)
    logit = math.log(0.187 / 0.813)
    TAB = tables(L2)
    dmax = min(DMAX - 1, int(0.187 / 0.813 * len(Cp)) + 6 * math.sqrt(0.187 * len(Cp)) + 16)
    Kg = cp.asarray(np.tile(np.asarray(K[:m], dtype=np.int8), (2, 1)))
    sc = score_gpu(Cp, Kg, TAB, logit, dmax=dmax)
    cpu = TO.score_twooffset(Cp, K, L2, pd=0.187, dmax=dmax, smax=SMAX)
    print("plant n=%d printed=%d dmax=%d" % (n, len(Cp), dmax))
    print("kernel: %.6f   cpu: %.6f   |delta| = %.2e -> %s"
          % (float(sc[0]), cpu, abs(float(sc[0]) - cpu),
             "PASS" if abs(float(sc[0]) - cpu) < 2e-3 else "FAIL"))
    return 0 if abs(float(sc[0]) - cpu) < 2e-3 else 1


def bench(n=1200, batch=4096):
    import cupy as cp
    import lane_keyspace_batch as KB
    L2 = KB.model()
    C = [r for pg in __import__("lane_continuous2").pages_unsolved() for r in pg][:n]
    TAB = tables(L2)
    logit = math.log(0.187 / 0.813)
    m = n + DMAX + 8
    sd = np.arange(batch, dtype=np.uint32)
    Kg = cp.asarray((np.random.default_rng(7).integers(0, N, size=(batch, m))).astype(np.int8))
    score_gpu(C, Kg, TAB, logit)          # warm
    cp.cuda.Stream.null.synchronize()
    t0 = time.time()
    sc = score_gpu(C, Kg, TAB, logit)
    cp.cuda.Stream.null.synchronize()
    dt = time.time() - t0
    print("batch %d at n=%d: %.1f s -> %.0f candidates/s (null %.4f +- %.4f)"
          % (batch, n, dt, batch / dt, float(np.mean(sc)), float(np.std(sc))))
    return 0


def _keys_for(family, seeds, m):
    import lane_gpu_drift_kernel as G
    if family == "tex":
        return G.keys_device(seeds, m)
    if family == "glibc":
        return G.glibc_keys_device(seeds, m)
    if family == "py27":
        return G.py27_keys_device(seeds, m)
    raise SystemExit("unknown family %r" % family)


def plant(family="tex", n=1200, half=1 << 11, seed=777):
    """The gate that matters for a sweep: a real key of a swept family, planted at the window length."""
    import cupy as cp
    import lane_continuous2 as lc
    import lane_keyspace_batch as KB
    import lane_vdelete_markov as VD
    import lane_tex_rng as T
    L2 = KB.model()
    rng = random.Random(1)
    P = VD.english_plain(n, rng)
    truth = 200001
    Kg = _keys_for(family, np.array([truth], dtype=np.int64 if family == "tex" else np.uint32), 3 * n)
    K = [int(x) for x in Kg.get()[0]]
    del Kg
    cp.get_default_memory_pool().free_all_blocks()
    C, truthp = [], []
    for i, p in enumerate(P):
        c = (p + K[i]) % N
        drop = rng.random() < 0.187
        truthp.append(1 if drop else 0)
        if not drop:
            C.append(c)
    print("plant: family %s, n=%d printed=%d dropped=%d truth seed %d"
          % (family, n, len(C), int(sum(truthp)), truth))
    m = len(C) + DMAX + 8
    TAB = tables(L2)
    logit = math.log(0.187 / 0.813)
    t0, best, bseed, ch = time.time(), -1e18, None, 2048
    for lo in range(truth - half, truth + half, ch):
        seeds = np.arange(lo, min(lo + ch, truth + half), dtype=np.int64 if family == "tex" else np.uint32)
        sc = score_gpu(C, _keys_for(family, seeds, m), TAB, logit)
        b = int(np.argmax(sc))
        if float(sc[b]) > best:
            best, bseed = float(sc[b]), int(seeds[b])
        cp.get_default_memory_pool().free_all_blocks()
    print("scanned %d in %.1f s; best %.4f at %s -> %s"
          % (2 * half, time.time() - t0, best, bseed, "RECOVERED" if bseed == truth else "MISSED"))
    return 0 if bseed == truth else 1


def sweep(family, lo, hi, n=1200, chunk=8192, ckpt=None):
    """A sweep whose nulls speak about V-DELETE, not about keyskip."""
    import cupy as cp
    import lane_continuous2 as lc
    import lane_keyspace_batch as KB
    L2 = KB.model()
    C = [r for pg in lc.pages_unsolved() for r in pg][:n]
    TAB = tables(L2)
    logit = math.log(0.187 / 0.813)
    m = n + DMAX + 8
    dt = np.int64 if family == "tex" else np.uint32
    st = {"family": family, "lo": lo, "hi": hi, "next": lo, "n": n, "best": -1e18, "best_seed": None,
          "flags": [], "counts": {}, "instrument": "twooffset smax=%d n=%d" % (SMAX, n)}
    if ckpt and os.path.exists(ckpt):
        st.update(json.load(open(ckpt, encoding="utf-8")))
        print("resuming at %d of %d, best %.4f" % (st["next"], hi, st["best"]))
    t0 = time.time()
    med = None
    thr = (4.0, 4.5, 5.0, 5.5, 6.0)
    allsc = []                     # every score of this session, for an empirical (not assumed) null
    while st["next"] < hi:
        # int64 then cast: a chunk whose stop value is 2**32 has no uint32 representation, which is
        # exactly the last chunk of a full-range sweep (the same bug lane_driver had).
        seeds = np.arange(st["next"], min(st["next"] + chunk, hi), dtype=np.int64).astype(dt)
        sc = score_gpu(C, _keys_for(family, seeds, m), TAB, logit)
        if med is None:
            med, sd = float(np.median(sc)), float(np.std(sc))
            st["null_median"], st["null_sd"] = med, sd
            print("null from first chunk: median %.4f sd %.4f" % (med, sd))
        b = int(np.argmax(sc))
        if float(sc[b]) > st["best"]:
            st["best"], st["best_seed"] = float(sc[b]), int(seeds[b])
        z = (sc - med) / max(sd, 1e-9)
        for t in thr:
            k = "%.1f" % t
            st["counts"][k] = st["counts"].get(k, 0) + int((z > t).sum())
        if z.max() > 5.0:
            j = int(np.argmax(z))
            st["flags"].append({"seed": int(seeds[j]), "score": float(sc[j]), "z": float(z[j])})
        st["next"] = int(seeds[-1]) + 1
        allsc.append(sc)
        arr = np.concatenate(allsc[-64:])
        gmed, gsd = float(np.median(arr)), float(np.std(arr))
        zN = 3.2 + math.log(max(2, st["next"] - lo)) / 3.0
        bar = gmed + gsd * zN           # absolute-score bar for this many cells (lane 144)
        st["null_median_all"], st["null_sd_all"], st["bar"] = gmed, gsd, bar
        if ckpt:
            json.dump(st, open(ckpt, "w", encoding="utf-8"))
        print("%12d/%d  %.0f/s  best %.4f (%s)  flags %d  %s   [all-cells null %.4f+-%.4f bar %.4f -> %s]"
              % (st["next"], hi, (st["next"] - lo) / max(time.time() - t0, 1e-9), st["best"],
                 st["best_seed"], len(st["flags"]), st["counts"], gmed, gsd, bar,
                 "ABOVE BAR" if st["best"] > bar else "below bar"))
        sys.stdout.flush()
        cp.get_default_memory_pool().free_all_blocks()
    arr = np.concatenate(allsc)
    gmed, gsd = float(np.median(arr)), float(np.std(arr))
    zN = 3.2 + math.log(len(arr)) / 3.0
    bar = gmed + gsd * zN
    print("FINAL %s %d..%d: cells %d, all-cell null %.4f +- %.4f, best %.4f at %s, bar %.4f (z_N %.2f) -> %s"
          % (family, lo, hi, len(arr), gmed, gsd, st["best"], st["best_seed"], bar, zN,
             "CANDIDATE" if st["best"] > bar else "NUL"))
    return 0 if st["best"] <= bar else 2


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "parity"
    if mode == "parity":
        return parity(int(sys.argv[2]) if len(sys.argv) > 2 else 300)
    if mode == "plant":
        return plant(sys.argv[2] if len(sys.argv) > 2 else "tex",
                     int(sys.argv[3]) if len(sys.argv) > 3 else 1200)
    if mode == "sweep":
        fam = sys.argv[2]
        lo, hi = int(sys.argv[3]), int(sys.argv[4])
        ck, ch, n = None, 8192, 1200
        a = sys.argv[5:]
        for i, x in enumerate(a):
            if x == "--ckpt":
                ck = a[i + 1]
            elif x == "--chunk":
                ch = int(a[i + 1])
            elif x == "--n":
                n = int(a[i + 1])
        return sweep(fam, lo, hi, n=n, chunk=ch, ckpt=ck)
    if mode == "bench":
        return bench(int(sys.argv[2]) if len(sys.argv) > 2 else 1200,
                     int(sys.argv[3]) if len(sys.argv) > 3 else 4096)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
