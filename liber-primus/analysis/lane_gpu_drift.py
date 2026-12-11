#!/usr/bin/env python3
"""Lane 98 -- the drift-aware sweep, on the GPU, over the one bounded-complete key family.

Three pieces, each gated before it is trusted:

1. `tex_streams_gpu` -- pdfTeX's `\\pdfuniformdeviate 29` stream for a batch of seeds, on device.
   Transcription and the exhaustive `take_frac` verification are in `lane_tex_rng.py`; here the same
   recurrence is vectorised across seeds.  Gate: byte-identical to the CPU generator on 8 seeds.
2. `score_beam_gpu` -- lane 97's drift-aware beam, vectorised across candidates.  Gate: agreement with
   the CPU beam and with the exact DP.
3. `sweep` -- seed range with a checkpoint, exceedance counters, and a plant run before the real one.

Why this family first: `init_randoms` halves the clock seed into [0, 2**28), so sweeping 0..2**28 covers
*every* pdfTeX clock seed that can ever have existed -- a complete coverage claim, which no other family
in the project has.  And the gains are cheap enough to do it with the drift-aware scorer that lane 95
proved is necessary.

Usage:
  py -3 lane_gpu_drift.py parity
  py -3 lane_gpu_drift.py plant
  py -3 lane_gpu_drift.py sweep <lo> <hi> [--chunk N] [--ckpt F] [--W 8] [--order 29]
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

import lane_keyspace_batch as KB       # noqa: E402
import lane_continuous2 as lc          # noqa: E402
import lane_tex_rng as tex             # noqa: E402

N = 29
F1 = 1 << 28
FH = 1 << 27
NEG = -1e18


def _cp():
    import cupy as cp
    return cp


def tex_streams_gpu(seeds, m, order=N):
    """(B, m) int32 key symbols, K[b] = pdfTeX \\pdfuniformdeviate <order> stream for seeds[b]."""
    cp = _cp()
    seeds = cp.asarray(seeds, dtype=cp.int64)
    B = int(seeds.size)
    j = cp.abs(seeds)
    # while j >= F1: j = j // 2  (vectorised, log2 iterations)
    for _ in range(40):
        over = j >= F1
        if not bool(over.any()):
            break
        j = cp.where(over, j // 2, j)
    k = cp.ones(B, dtype=cp.int64)
    st = cp.zeros((B, 55), dtype=cp.int64)
    idx = [(i * 21) % 55 for i in range(55)]
    for i in range(55):
        jj = k
        k = j - k
        j = jj
        k = cp.where(k < 0, k + F1, k)
        st[:, idx[i]] = j
    jr = cp.full(B, 54, dtype=cp.int64)

    def new_randoms(st):
        # WEB 2804, in the order the recurrence is written: k=0..23 uses r[k+31], which the second
        # pass has not touched yet; k=24..54 uses r[k-24], and for k=48..54 that index (24..30) is
        # itself updated by this pass, so the second pass must run in two halves.
        x = st[:, 0:24] - st[:, 31:55]
        st[:, 0:24] = cp.where(x < 0, x + F1, x)
        x = st[:, 24:48] - st[:, 0:24]
        st[:, 24:48] = cp.where(x < 0, x + F1, x)
        x = st[:, 48:55] - st[:, 24:31]
        st[:, 48:55] = cp.where(x < 0, x + F1, x)
        return st

    for _ in range(3):
        st = new_randoms(st)

    out = cp.empty((B, m), dtype=cp.int8)
    filled = 0
    first = True
    while filled < m:
        # `next_random` is `if j_random=0 then new_randoms else decr(j_random)`, and the caller then
        # reads randoms[j_random].  After a refill j_random = 54 and r[54] IS read; but at entry
        # j_random is already 54 (init_randoms' third refill), so the first read decrements to 53.
        # Hence: the first cycle is r[53]..r[0] (54 draws), every later cycle is r[54]..r[0] (55).
        top = 53 if first else 54
        take = min(top + 1, m - filled)
        for t in range(take):
            col = top - t
            f = st[:, col]
            p = (((f + F1) * order + FH) // F1) - order
            y = cp.where(p == order, 0, p)
            out[:, filled + t] = y.astype(cp.int8)
        filled += take
        first = False
        if filled < m:
            st = new_randoms(st)
    return out


def score_beam_gpu(C, Kg, L2, supp=0.812884, W=8, rmax=3):
    """Drift-aware beam over (cursor, previous plaintext) for a batch of keys.  Kg is (B, m)."""
    cp = _cp()
    B = int(Kg.shape[0])
    m = int(Kg.shape[1])
    C = cp.asarray(C, dtype=cp.int32)
    L2T = cp.asarray(np.ascontiguousarray(L2.T), dtype=cp.float32)
    logs = math.log(supp)
    lognf = math.log(max(1e-12, 1.0 - supp))
    n = len(C)
    cur = cp.full((B, 1), 1, dtype=cp.int32)
    pp = ((C[0] - Kg[:, 0]) % N).reshape(B, 1).astype(cp.int32)
    val = cp.zeros((B, 1), dtype=cp.float32)
    ar_b = cp.arange(B)
    for i in range(1, n):
        same = bool(C[i] == C[i - 1])
        cand_c, cand_p, cand_v = [], [], []
        for r in range(rmax + 1):
            j = cur + r
            ok = j < m
            jc = cp.clip(j, 0, m - 1)
            kj = Kg[ar_b[:, None], jc].astype(cp.int32)
            p_new = ((C[i] - kj) % N).astype(cp.int32)
            legal = ok
            if r:
                target = ((C[i - 1] - p_new) % N).astype(cp.int32)
                for t in range(r):
                    jt = cp.clip(cur + t, 0, m - 1)
                    legal = legal & (Kg[ar_b[:, None], jt].astype(cp.int32) == target)
            gain = L2T[p_new.astype(cp.int32), pp.astype(cp.int32)] + r * logs + (lognf if (r == 0 and same) else 0.0)
            v = cp.where(legal, val + gain, NEG)
            cand_c.append(cp.where(legal, jc + 1, 0))
            cand_p.append(cp.where(legal, p_new, 0))
            cand_v.append(v)
        Cc = cp.concatenate(cand_c, axis=1)
        Pp = cp.concatenate(cand_p, axis=1)
        Vv = cp.concatenate(cand_v, axis=1)
        # keep the best W per candidate
        if Vv.shape[1] > W:
            part = cp.argpartition(-Vv, W, axis=1)[:, :W]
            Cc = cp.take_along_axis(Cc, part, axis=1)
            Pp = cp.take_along_axis(Pp, part, axis=1)
            Vv = cp.take_along_axis(Vv, part, axis=1)
        cur, pp, val = Cc, Pp, Vv
    return (val.max(axis=1) / n).get()


def _plant_keys(n, supp, seed=777):
    rng = random.Random(1)
    import lane_vdelete_markov as VD
    P = VD.english_plain(n, rng)
    K = tex.TeXStream(seed, N).stream(3 * n)
    C, j, prev = [], 0, None
    for p in P:
        while True:
            c = (p + K[j]) % N
            if prev is not None and c == prev and rng.random() < supp:
                j += 1
                continue
            break
        C.append(c)
        j += 1
        prev = c
    return C, K, P, j - n


def parity():
    import cupy as cp
    cp.cuda.Device(0).use()
    print("== 1. key generation: GPU against the CPU transcription")
    seeds = [0, 1, 2, 777, 20260101, F1 - 1, F1, F1 + 1]
    Kg = tex_streams_gpu(seeds, 4096)
    worst = 0
    for b, sd in enumerate(seeds):
        ref = tex.TeXStream(sd, N).stream(4096)
        d = int(np.max(np.abs(np.asarray(Kg[b].get()) - np.array(ref))))
        worst = max(worst, d)
        print("   seed %-10d max |delta| %d" % (sd, d))
    print("   keys parity: %s" % ("PASS" if worst == 0 else "FAIL"))

    print("== 2. scorer: GPU beam against CPU beam and the exact DP")
    L2 = KB.model()
    C, K, P, drift = _plant_keys(2000, 0.812884)
    from lane_beam_drift import score_beam
    from lane_drift_dp import score_drift
    cpu = score_beam(C, K, L2, supp=0.812884, W=8)
    Kg3 = cp.asarray(np.array([K[:len(C) + 64], [(x * 7 + 3) % N for x in range(len(C) + 64)],
                               [(x * 11 + 5) % N for x in range(len(C) + 64)]]), dtype=cp.int32)
    gpu = score_beam_gpu(C, Kg3, L2, supp=0.812884, W=8)
    print("   cpu beam W=8 %.4f ; gpu beam W=8 %s ; delta on the true key %.2e"
          % (cpu, ["%.4f" % v for v in gpu], abs(float(gpu[0]) - cpu)))
    print("   exact DP %.4f" % score_drift(C, K, L2, supp=0.812884))
    print("   plaintext bigram %.4f ; drift %d" % (float(np.mean([L2[P[i], P[i + 1]] for i in range(len(P) - 1)])), drift))
    del Kg3
    cp.get_default_memory_pool().free_all_blocks()
    return 0


def plant_sweep(half=1 << 19):
    """Scan a range of seeds around a seed that really was used to encipher a plant.

    The first version of this scanned the real corpus around an arbitrary seed and "found" nothing,
    which proves nothing: the corpus is not enciphered with that seed.  A gate has to plant.
    """
    import cupy as cp
    L2 = KB.model()
    n = len([r for pg in lc.pages_unsolved() for r in pg])
    truth = 1234567
    m = n + 1600
    # the plant: English enciphered with the truth seed's own pdfTeX stream, keyskip + suppression
    Kg_truth = tex_streams_gpu([truth], 3 * n)
    K = [int(x) for x in Kg_truth[0].get()]
    del Kg_truth
    cp.get_default_memory_pool().free_all_blocks()
    rng = random.Random(1)
    import lane_vdelete_markov as VD
    P = VD.english_plain(n, rng)
    supp = 0.812884
    C, j, prev = [], 0, None
    for p in P:
        while True:
            c = (p + K[j]) % N
            if prev is not None and c == prev and rng.random() < supp:
                j += 1
                continue
            break
        C.append(c)
        j += 1
        prev = c
    eng = float(np.mean([L2[P[i], P[i + 1]] for i in range(n - 1)]))
    print("planted: n=%d, drift %d, plaintext bigram %.4f, truth seed %d" % (n, j - n, eng, truth))
    t0 = time.time()
    ch = 2048
    best, best_seed = NEG, None
    for lo in range(truth - half, truth + half, ch):
        seeds = np.arange(lo, lo + ch, dtype=np.int64)
        Kg = tex_streams_gpu(seeds, m)
        sc = score_beam_gpu(C, Kg, L2, W=8)
        b = int(np.argmax(sc))
        if sc[b] > best:
            best, best_seed = float(sc[b]), int(seeds[b])
        del Kg
        cp.get_default_memory_pool().free_all_blocks()
        el = time.time() - t0
        done = lo + ch - (truth - half)
        print("   %8d/%d  %.0f/s  best %.4f at %s" % (done, 2 * half, done / max(el, 1e-9), best, best_seed))
        sys.stdout.flush()
    dt = time.time() - t0
    print("scanned %d candidates in %.1f s (%.1f/s); best %.4f at %s; truth %d %s"
          % (2 * half, dt, (2 * half) / dt, best, best_seed, truth,
             "RECOVERED" if best_seed == truth else "MISSED"))
    return 0 if best_seed == truth else 1


def sweep(lo, hi, chunk=16384, ckpt=None, W=8, order=29):
    import cupy as cp
    L2 = KB.model()
    C = [r for pg in lc.pages_unsolved() for r in pg]
    n = len(C)
    m = n + 1600
    state = {"lo": lo, "hi": hi, "next": lo, "best": NEG, "best_seed": None,
             "width": m, "W": W, "order": order, "flags": [], "counts": {}}
    if ckpt and os.path.exists(ckpt):
        state.update(json.load(open(ckpt, encoding="utf-8")))
        print("resuming at %d of %d, best %.4f" % (state["next"], hi, state["best"]))
    thr = [5.0, 5.5, 6.0, 6.5, 7.0]
    null_mean = None
    t0 = time.time()
    done = state["next"] - lo
    while state["next"] < hi:
        seeds = np.arange(state["next"], min(state["next"] + chunk, hi), dtype=np.int64)
        Kg = tex_streams_gpu(seeds, m, order=order)
        sc = score_beam_gpu(C, Kg, L2, W=W)
        if null_mean is None:
            null_mean = float(np.median(sc))
            null_sd = float(np.std(sc))
            print("null from the first chunk: median %.4f sd %.4f" % (null_mean, null_sd))
            state["null_mean"] = null_mean
            state["null_sd"] = null_sd
        b = int(np.argmax(sc))
        if float(sc[b]) > state["best"]:
            state["best"] = float(sc[b])
            state["best_seed"] = int(seeds[b])
        z = (sc - null_mean) / max(null_sd, 1e-9)
        for t in thr:
            k = "%.1f" % t
            state["counts"][k] = state["counts"].get(k, 0) + int((z > t).sum())
        if z.max() > 5.0:
            j = int(np.argmax(z))
            state["flags"].append({"seed": int(seeds[j]), "score": float(sc[j]), "z": float(z[j])})
        state["next"] = int(seeds[-1]) + 1
        done += len(seeds)
        el = time.time() - t0
        if ckpt:
            json.dump(state, open(ckpt, "w", encoding="utf-8"))
        print("%12d/%d  %.0f/s  best %.4f (seed %s)  flags %d  counts %s"
              % (state["next"], hi, done / max(el, 1e-9), state["best"], state["best_seed"],
                 len(state["flags"]), state["counts"]))
        sys.stdout.flush()
        del Kg
        cp.get_default_memory_pool().free_all_blocks()
    return 0


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "parity"
    if mode == "parity":
        return parity()
    if mode == "plant":
        half = int(sys.argv[2]) if len(sys.argv) > 2 else (1 << 19)
        return plant_sweep(half)
    if mode == "sweep":
        lo, hi = int(sys.argv[2]), int(sys.argv[3])
        ck = None
        ch = 16384
        W = 8
        order = 29
        a = sys.argv[4:]
        for i, x in enumerate(a):
            if x == "--ckpt":
                ck = a[i + 1]
            elif x == "--chunk":
                ch = int(a[i + 1])
            elif x == "--W":
                W = int(a[i + 1])
            elif x == "--order":
                order = int(a[i + 1])
        return sweep(lo, hi, chunk=ch, ckpt=ck, W=W, order=order)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
