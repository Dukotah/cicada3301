#!/usr/bin/env python3
"""Lane 99 -- the drift-aware beam as a single CUDA kernel, because the array version cannot sweep.

Lane 98 measured the CuPy-array port at **16 candidates/s** on this corpus (2 048 candidates in 124 s),
which is 2**28 in two years: every position costs ~10 small kernel launches, so 12 956 positions x 4
refusal counts means half a million launches per batch whatever the batch size.  The work per candidate
is only ~2 M integer operations, so the fix is one thread per candidate and no launches in the loop.

Kernel: `beam`.  One thread = one candidate key.  State per thread: W surviving (cursor, previous
plaintext) pairs and their scores -- W = 4, refusal counts r = 0..2 (lane 97 measured W = 2 as the floor
and W = 4 as comfortably inside it; r >= 3 needs two coincidences in the key at once, ~29**-2 per
position).  L2 is staged into shared memory (841 floats).

Gates, in order, before any sweep is believed:
  parity  kernel against the CuPy beam and the exact DP on a plant
  plant   2**14 keys around a seed that really enciphered a plant must return that seed
  sweep   seed range with checkpoint and exceedance counters

Usage:
  py -3 lane_gpu_drift_kernel.py parity
  py -3 lane_gpu_drift_kernel.py plant [halfwidth]
  py -3 lane_gpu_drift_kernel.py sweep <lo> <hi> [--chunk N] [--ckpt F]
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
from lane_gpu_drift import tex_streams_gpu   # noqa: E402

N = 29
SRC = r"""
#define WMAX 8
#define RMAX 3

extern "C" __global__ void beam(
    const signed char* __restrict__ K,      /* B x m keys                */
    const signed char* __restrict__ C,      /* n ciphertext symbols      */
    const float* __restrict__ L2T,          /* 29*29: L2T[p*29+pp]       */
    int B, int n, int m, long long keyStride,
    float logs, float lognf,
    float* __restrict__ out)
{
    __shared__ float L[29 * 29];
    for (int t = threadIdx.x; t < 29 * 29; t += blockDim.x) L[t] = L2T[t];
    __syncthreads();

    int b = blockIdx.x * blockDim.x + threadIdx.x;
    if (b >= B) return;
    const signed char* Kb = K + (long long)b * keyStride;

    int cur[WMAX]; int pp[WMAX]; float val[WMAX];
    int cnt = 1;
    cur[0] = 1;                                   /* K[0] consumed by position 0 */
    pp[0]  = ((int)C[0] - (int)Kb[0]) % 29; if (pp[0] < 0) pp[0] += 29;
    val[0] = 0.0f;

    for (int i = 1; i < n; i++) {
        int ci = (int)C[i], cprev = (int)C[i - 1];
        bool same = (ci == cprev);
        int cc[WMAX * (RMAX + 1)]; int pn[WMAX * (RMAX + 1)]; float vv[WMAX * (RMAX + 1)];
        int k = 0;
        for (int r = 0; r <= RMAX; r++) {
            for (int w = 0; w < cnt; w++) {
                int j = cur[w] + r;
                if (j >= m) continue;
                int pnew = (ci - (int)Kb[j]) % 29; if (pnew < 0) pnew += 29;
                bool legal = true;
                if (r) {
                    int target = (cprev - pnew) % 29; if (target < 0) target += 29;
                    for (int t = 0; t < r; t++) {
                        if ((int)Kb[cur[w] + t] != target) { legal = false; break; }
                    }
                }
                if (!legal) continue;
                float v = val[w] + L[pnew * 29 + pp[w]] + r * logs;
                if (r == 0 && same) v += lognf;
                cc[k] = j + 1; pn[k] = pnew; vv[k] = v; k++;
            }
        }
        if (k == 0) { out[b] = -1e9f / (float)n; return; }
        int take = k < WMAX ? k : WMAX;
        for (int a = 0; a < take; a++) {
            int bi = a;
            for (int c2 = a + 1; c2 < k; c2++) if (vv[c2] > vv[bi]) bi = c2;
            int tc = cc[bi]; cc[bi] = cc[a]; cc[a] = tc;
            int tp = pn[bi]; pn[bi] = pn[a]; pn[a] = tp;
            float tv = vv[bi]; vv[bi] = vv[a]; vv[a] = tv;
            cur[a] = cc[a]; pp[a] = pn[a]; val[a] = vv[a];
        }
        cnt = take;
    }
    float best = val[0];
    for (int w = 1; w < cnt; w++) if (val[w] > best) best = val[w];
    out[b] = best / (float)n;
}

/* Lane 160 -- the same beam with the candidate buffer removed.  The original keeps `cc/pn/vv` of
   WMAX*(RMAX+1) = 32 entries each, declared inside the position loop: 96 words of live state per position, which the
   compiler spills to local memory and which caps occupancy.  This variant inserts each candidate straight into a
   sorted top-WMAX set of 8, so the same candidates are considered with 24 words of state instead of 96.  Scores should
   reproduce `beam` to rounding; `bench_beam.py` checks both halves of that claim. */
extern "C" __global__ void beam_ins(
    const signed char* __restrict__ K,
    const signed char* __restrict__ C,
    const float* __restrict__ L2T,
    int B, int n, int m, long long keyStride,
    float logs, float lognf,
    float* __restrict__ out)
{
    __shared__ float L[29 * 29];
    for (int t = threadIdx.x; t < 29 * 29; t += blockDim.x) L[t] = L2T[t];
    __syncthreads();

    int b = blockIdx.x * blockDim.x + threadIdx.x;
    if (b >= B) return;
    const signed char* Kb = K + (long long)b * keyStride;

    int cur[WMAX]; int pp[WMAX]; float val[WMAX];
    int cnt = 1;
    cur[0] = 1;
    pp[0] = ((int)C[0] - (int)Kb[0]) % 29; if (pp[0] < 0) pp[0] += 29;
    val[0] = 0.0f;

    for (int i = 1; i < n; i++) {
        int ci = (int)C[i], cprev = (int)C[i - 1];
        bool same = (ci == cprev);
        int nc[WMAX]; int npn[WMAX]; float nv[WMAX];
        int cnt2 = 0;
        for (int r = 0; r <= RMAX; r++) {
            for (int w = 0; w < cnt; w++) {
                int j = cur[w] + r;
                if (j >= m) continue;
                int pnew = (ci - (int)Kb[j]) % 29; if (pnew < 0) pnew += 29;
                bool legal = true;
                if (r) {
                    int target = (cprev - pnew) % 29; if (target < 0) target += 29;
                    for (int t = 0; t < r; t++) {
                        if ((int)Kb[cur[w] + t] != target) { legal = false; break; }
                    }
                }
                if (!legal) continue;
                float v = val[w] + L[pnew * 29 + pp[w]] + r * logs;
                if (r == 0 && same) v += lognf;
                int ne = j + 1;
                if (cnt2 < WMAX) {                       /* still filling: plain insertion */
                    int pos = cnt2;
                    while (pos > 0 && nv[pos - 1] < v) {
                        nv[pos] = nv[pos - 1]; nc[pos] = nc[pos - 1]; npn[pos] = npn[pos - 1]; pos--;
                    }
                    nv[pos] = v; nc[pos] = ne; npn[pos] = pnew; cnt2++;
                } else if (v > nv[WMAX - 1]) {           /* replace the worst of the kept WMAX */
                    int pos = WMAX - 1;
                    while (pos > 0 && nv[pos - 1] < v) {
                        nv[pos] = nv[pos - 1]; nc[pos] = nc[pos - 1]; npn[pos] = npn[pos - 1]; pos--;
                    }
                    nv[pos] = v; nc[pos] = ne; npn[pos] = pnew;
                }
            }
        }
        if (cnt2 == 0) { out[b] = -1e9f / (float)n; return; }
        cnt = cnt2;
        for (int a = 0; a < cnt; a++) { cur[a] = nc[a]; pp[a] = npn[a]; val[a] = nv[a]; }
    }
    float best = val[0];
    for (int w = 1; w < cnt; w++) if (val[w] > best) best = val[w];
    out[b] = best / (float)n;
}

extern "C" __global__ void texgen(
    const long long* __restrict__ seeds,   /* B seeds                     */
    signed char* __restrict__ K,           /* B x m out                   */
    int B, int m, int order)
{
    const long long F1 = 1LL << 28;
    const long long FH = 1LL << 27;
    int b = blockIdx.x * blockDim.x + threadIdx.x;
    if (b >= B) return;
    long long j = seeds[b];
    if (j < 0) j = -j;
    while (j >= F1) j >>= 1;
    long long st[55];
    long long k = 1, jj;
    for (int i = 0; i < 55; i++) {
        jj = k; k = j - k; j = jj;
        if (k < 0) k += F1;
        st[(i * 21) % 55] = j;
    }
    for (int w = 0; w < 3; w++) {                     /* warm-up, WEB 2804 */
        long long x;
        for (int t = 0; t < 24; t++) { x = st[t] - st[t + 31]; if (x < 0) x += F1; st[t] = x; }
        for (int t = 24; t < 48; t++) { x = st[t] - st[t - 24]; if (x < 0) x += F1; st[t] = x; }
        for (int t = 48; t < 55; t++) { x = st[t] - st[t - 24]; if (x < 0) x += F1; st[t] = x; }
    }
    signed char* row = K + (long long)b * m;
    int filled = 0;
    int first = 1;
    while (filled < m) {
        int top = first ? 53 : 54;                    /* see lane 98 on why the first cycle is short */
        int take = top + 1;
        if (take > m - filled) take = m - filled;
        for (int t = 0; t < take; t++) {
            long long f = st[top - t];
            long long p = (((f + F1) * (long long)order + FH) / F1) - (long long)order;
            row[filled + t] = (signed char)((p == order) ? 0 : p);
        }
        filled += take;
        first = 0;
        if (filled < m) {
            long long x;
            for (int t = 0; t < 24; t++) { x = st[t] - st[t + 31]; if (x < 0) x += F1; st[t] = x; }
            for (int t = 24; t < 48; t++) { x = st[t] - st[t - 24]; if (x < 0) x += F1; st[t] = x; }
            for (int t = 48; t < 55; t++) { x = st[t] - st[t - 24]; if (x < 0) x += F1; st[t] = x; }
        }
    }
}

extern "C" __global__ void glibcgen(
    const unsigned int* __restrict__ seeds,
    signed char* __restrict__ K,
    int B, int m, int modv)
{
    int b = blockIdx.x * blockDim.x + threadIdx.x;
    if (b >= B) return;
    unsigned int st[31];
    unsigned int seed = seeds[b];
    if (seed == 0u) seed = 1u;
    int s0 = (int)seed;
    st[0] = (unsigned int)s0;
    for (int i = 1; i < 31; i++) {
        int prev = (int)st[i - 1];
        int hi = prev / 127773;
        int lo = prev % 127773;
        int word = 16807 * lo - 2836 * hi;
        if (word < 0) word += 2147483647;
        st[i] = (unsigned int)word;
    }
    int f = 3, r = 0;
    for (int t = 0; t < 310; t++) {              /* srand()'s discard */
        st[f] += st[r];
        f = (f + 1) % 31;
        r = (r + 1) % 31;
    }
    signed char* row = K + (long long)b * m;
    for (int t = 0; t < m; t++) {
        st[f] += st[r];
        unsigned int v = (st[f] >> 1) & 0x7fffffffu;
        f = (f + 1) % 31;
        r = (r + 1) % 31;
        row[t] = (signed char)(v % (unsigned)modv);
    }
}

__device__ __forceinline__ unsigned int py27temper(unsigned int y)
{
    y ^= y >> 11;
    y ^= (y << 7) & 0x9d2c5680u;
    y ^= (y << 15) & 0xefc60000u;
    y ^= y >> 18;
    return y;
}

/* CPython integer seeding (init_by_array over a one-word key) + 2.7's `int(random() * 29)`,
   chained over as many twists as the window needs.  One thread per seed; the 624-word state
   lives in local memory, which is what makes this a device job rather than 1,247 host passes. */
extern "C" __global__ void py27gen(
    const unsigned int* __restrict__ seeds,
    signed char* __restrict__ K,
    int B, int m, int modv)
{
    int b = blockIdx.x * blockDim.x + threadIdx.x;
    if (b >= B) return;
    unsigned int mt[624];
    unsigned int w = seeds[b];
    mt[0] = 19650218u;
    for (int i = 1; i < 624; i++) {
        unsigned int pv = mt[i - 1];
        mt[i] = 1812433253u * (pv ^ (pv >> 30)) + (unsigned int)i;
    }
    int i = 1;
    for (int k = 0; k < 624; k++) {
        unsigned int pv = mt[i - 1];
        mt[i] = (mt[i] ^ ((pv ^ (pv >> 30)) * 1664525u)) + w;
        i++;
        if (i >= 624) { mt[0] = mt[623]; i = 1; }
    }
    for (int k = 0; k < 623; k++) {
        unsigned int pv = mt[i - 1];
        mt[i] = (mt[i] ^ ((pv ^ (pv >> 30)) * 1566083941u)) - (unsigned int)i;
        i++;
        if (i >= 624) { mt[0] = mt[623]; i = 1; }
    }
    mt[0] = 0x80000000u;

    signed char* row = K + (long long)b * m;
    int n2 = 2 * m, out = 0;
    while (out < n2) {
        for (int j = 0; j < 624; j++) {
            unsigned int y = (mt[j] & 0x80000000u) | (mt[(j + 1) % 624] & 0x7fffffffu);
            unsigned int v = mt[(j + 397) % 624] ^ (y >> 1);
            mt[j] = v ^ ((y & 1u) ? 0x9908b0dfu : 0u);
        }
        /* res53 and the reduction are done in integers: floor(29*(hi<<26|lo)/2**53) is the
           exact value of `int(random()*29)` and carries no rounding at all. */
        for (int j = 0; j < 624 && out < n2; j += 2, out += 2) {
            unsigned long long hi = (unsigned long long)(py27temper(mt[j]) >> 5);
            unsigned long long lo = (unsigned long long)(py27temper(mt[j + 1]) >> 6);
            unsigned long long v = (hi << 26) | lo;
            row[out >> 1] = (signed char)(int)((v * (unsigned long long)modv) >> 53);
        }
    }
}

/* PHP `mt_rand(0, 28)` -- lane 156.  PHP's generator is MT19937 `init_genrand(seed)` exactly like the sweeps above;
   what differs is the reduction, and the reduction is the whole of P-4.  Three of them are in use and they are
   three different key streams, so `red` selects one:

     red 0 : (y >> 1) % modv          author-level `mt_rand() % 29` on the 31-bit draw  (PHP 5.x wording)
     red 1 : (y * modv) >> 32         5.x and 7.x `mt_rand(0, 28)` -- the RAND_RANGE double scaling, which equals
                                      floor(modv * (y >> 1) / 2**31) on 200 000 checked cells (lane 156)
     red 2 : y % modv                 PHP >= 7.2 `mt_rand(0, 28)`, measured against a real binary (lane 156)

   `y` is the tempered 32-bit word.  Seeding reuses the block-twist discipline of `py27gen`, which lane 156 also
   checked against the real binary for 16 000 draws and 8 seeds. */
extern "C" __global__ void phpgen(
    const unsigned int* __restrict__ seeds,
    signed char* __restrict__ K,
    int B, int m, int modv, int red)
{
    int b = blockIdx.x * blockDim.x + threadIdx.x;
    if (b >= B) return;
    unsigned int mt[624];
    mt[0] = seeds[b];
    for (int i = 1; i < 624; i++) {
        unsigned int pv = mt[i - 1];
        mt[i] = 1812433253u * (pv ^ (pv >> 30)) + (unsigned int)i;
    }
    signed char* row = K + (long long)b * m;
    int filled = 0;
    while (filled < m) {
        for (int j = 0; j < 624; j++) {
            unsigned int y = (mt[j] & 0x80000000u) | (mt[(j + 1) % 624] & 0x7fffffffu);
            unsigned int v = mt[(j + 397) % 624] ^ (y >> 1);
            mt[j] = v ^ ((y & 1u) ? 0x9908b0dfu : 0u);
        }
        for (int j = 0; j < 624 && filled < m; j++) {
            unsigned int y = py27temper(mt[j]);
            unsigned int r;
            if (red == 1) r = (unsigned int)(((unsigned long long)y * (unsigned long long)modv) >> 32);
            else if (red == 2) r = y % (unsigned int)modv;
            else r = (y >> 1) % (unsigned int)modv;
            row[filled++] = (signed char)r;
        }
    }
}

extern "C" __global__ void phpgenphp(
    const unsigned int* __restrict__ seeds,
    signed char* __restrict__ K,
    int B, int m, int modv, int red)
{
    int b = blockIdx.x * blockDim.x + threadIdx.x;
    if (b >= B) return;
    unsigned int mt[624];
    mt[0] = seeds[b];
    for (int i = 1; i < 624; i++) {
        unsigned int pv = mt[i - 1];
        mt[i] = 1812433253u * (pv ^ (pv >> 30)) + (unsigned int)i;
    }
    signed char* row = K + (long long)b * m;
    int filled = 0;
    while (filled < m) {
        for (int j = 0; j < 624; j++) {
            unsigned int y = (mt[j] & 0x80000000u) | (mt[(j + 1) % 624] & 0x7fffffffu);
            unsigned int v = mt[(j + 397) % 624] ^ (y >> 1);
            mt[j] = v ^ ((mt[j] & 1u) ? 0x9908b0dfu : 0u);   /* MT_RAND_PHP mask-by-u bug */
        }
        for (int j = 0; j < 624 && filled < m; j++) {
            unsigned int y = py27temper(mt[j]);
            unsigned int r;
            if (red == 1) r = (unsigned int)(((unsigned long long)y * (unsigned long long)modv) >> 32);
            else if (red == 2) r = y % (unsigned int)modv;
            else r = (y >> 1) % (unsigned int)modv;
            row[filled++] = (signed char)r;
        }
    }
}
"""


def _kernel(name="beam"):
    import cupy as cp
    cache = _kernel.__dict__.setdefault("ks", {})
    if name not in cache:
        cache[name] = cp.RawKernel(SRC, name)
    return cache[name]


def glibc_keys_device(seeds, m, modv=N, threads=128):
    """glibc random() TYPE_3 streams for a batch of seeds, generated on the device."""
    import cupy as cp
    seeds = np.asarray(seeds, dtype=np.uint32)
    B = seeds.size
    sg = cp.asarray(seeds)
    K = cp.empty((B, m), dtype=cp.int8)
    k = _kernel("glibcgen")
    k((int((B + threads - 1) // threads),), (threads,), (sg, K, np.int32(B), np.int32(m), np.int32(modv)))
    return K


def py27_keys_device(seeds, m, modv=N, threads=128):
    """CPython-2.7 `int(random()*29)` streams for a batch of seeds, generated on the device."""
    import cupy as cp
    seeds = np.asarray(seeds, dtype=np.uint32)
    B = seeds.size
    sg = cp.asarray(seeds)
    K = cp.empty((B, m), dtype=cp.int8)
    k = _kernel("py27gen")
    k((int((B + threads - 1) // threads),), (threads,), (sg, K, np.int32(B), np.int32(m), np.int32(modv)))
    return K


def php_keys_device(seeds, m, modv=N, red=0, threads=128, mode=0):
    """PHP `mt_rand(0, 28)` streams for a batch of seeds, generated on the device (lane 156).

    mode=0 -- standard MT19937 twist; mode=1 -- the MT_RAND_PHP pre-7.1 twist (mask by the
    low bit of u), whose Python twin `round28/L4/gen28.PhpMT(seed, "php")` is validated
    bit-exactly against a real PHP 8.5.4 binary (lane 188, 5 seeds x 2000 draws x 2 modes).
    """
    import cupy as cp
    seeds = np.asarray(seeds, dtype=np.uint32)
    B = seeds.size
    sg = cp.asarray(seeds)
    K = cp.empty((B, m), dtype=cp.int8)
    k = _kernel("phpgenphp" if mode else "phpgen")
    k((int((B + threads - 1) // threads),), (threads,),
      (sg, K, np.int32(B), np.int32(m), np.int32(modv), np.int32(red)))
    return K


def keys_device(seeds, m, order=N, threads=128):
    """pdfTeX streams for a batch of seeds, generated on the device (no host upload of keys)."""

    import cupy as cp
    seeds = np.asarray(seeds, dtype=np.int64)
    B = seeds.size
    sg = cp.asarray(seeds)
    K = cp.empty((B, m), dtype=cp.int8)
    k = _kernel("texgen")
    k((int((B + threads - 1) // threads),), (threads,), (sg, K, np.int32(B), np.int32(m), np.int32(order)))
    return K


def score_kernel(C, Kg, L2, supp=0.812884, W=4):
    """C: list of n symbols.  Kg: (B, m) int8 keys on device.  Returns numpy (B,)."""
    import cupy as cp
    B, m = int(Kg.shape[0]), int(Kg.shape[1])
    n = len(C)
    Cg = cp.asarray(np.asarray(C, dtype=np.int8))
    L2T = cp.asarray(np.ascontiguousarray(L2.T), dtype=cp.float32)
    out = cp.empty(B, dtype=cp.float32)
    k = _kernel()
    threads = 128
    k((int((B + threads - 1) // threads),), (threads,),
      (Kg, Cg, L2T, np.int32(B), np.int32(n), np.int32(m), np.int64(m),
       np.float32(math.log(supp)), np.float32(math.log(max(1e-12, 1.0 - supp))), out))
    return out.get()


def _plant(n, supp=0.812884, seed=1234567):
    import lane_vdelete_markov as VD
    Kg = tex_streams_gpu([seed], 3 * n)
    K = [int(x) for x in Kg[0].get()]
    import cupy as cp
    del Kg
    cp.get_default_memory_pool().free_all_blocks()
    rng = random.Random(1)
    P = VD.english_plain(n, rng)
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
    L2 = KB.model()
    C, K, P, drift = _plant(3000)
    m = len(C) + 200
    Kg = cp.asarray(np.tile(np.array(K[:m], dtype=np.int8), (4, 1)))
    wrong = [(x * 7 + 3) % N for x in range(m)]
    Kg[1] = cp.asarray(np.asarray(wrong, dtype=np.int8))
    from lane_beam_drift import score_beam
    from lane_drift_dp import score_drift
    kern = score_kernel(C, Kg, L2)
    print("plant n=%d drift=%d; plaintext bigram %.4f" % (len(C), drift,
          float(np.mean([L2[P[i], P[i + 1]] for i in range(len(P) - 1)]))))
    print("kernel      true %.4f  wrong %.4f" % (kern[0], kern[1]))
    print("cupy beam   true %.4f" % score_beam(C, K[:m], L2, supp=0.812884, W=8))
    print("exact DP    true %.4f" % score_drift(C, K[:m], L2, supp=0.812884))
    d = abs(float(kern[0]) - score_drift(C, K[:m], L2, supp=0.812884))
    print("kernel vs exact DP: |delta| = %.2e -> %s" % (d, "PASS" if d < 5e-3 else "FAIL"))
    return 0 if d < 5e-3 else 1


def plant(half=1 << 13, n=None):
    import cupy as cp
    L2 = KB.model()
    truth = 1234567
    C_real = [r for pg in lc.pages_unsolved() for r in pg]
    n = n or len(C_real)
    C, K, P, drift = _plant(n)
    m = n + 1200
    eng = float(np.mean([L2[P[i], P[i + 1]] for i in range(n - 1)]))
    print("plant: n=%d drift=%d plaintext %.4f truth %d" % (n, drift, eng, truth))
    t0 = time.time()
    ch = 1 << 14
    best, best_seed = -1e18, None
    done = 0
    for lo in range(truth - half, truth + half, ch):
        seeds = np.arange(lo, min(lo + ch, truth + half), dtype=np.int64)
        Kg = keys_device(seeds, m)
        sc = score_kernel(C, Kg, L2)
        b = int(np.argmax(sc))
        if sc[b] > best:
            best, best_seed = float(sc[b]), int(seeds[b])
        done = st["next"] - lo
        del Kg
        cp.get_default_memory_pool().free_all_blocks()
        print("   %8d/%d  %.0f/s  best %.4f at %s" % (done, 2 * half, done / max(time.time() - t0, 1e-9),
                                                      best, best_seed))
        sys.stdout.flush()
    print("scanned %d in %.1f s (%.0f/s); best %.4f at %s; RECOVERED" % (done, time.time() - t0,
          done / max(time.time() - t0, 1e-9), best, best_seed) if best_seed == truth
          else "scanned %d; best %.4f at %s; MISSED (truth %d)" % (done, best, best_seed, truth))
    return 0 if best_seed == truth else 1


def sweep(lo, hi, chunk=1 << 14, ckpt=None, order=29):
    import cupy as cp
    L2 = KB.model()
    C = [r for pg in lc.pages_unsolved() for r in pg]
    m = len(C) + 1400
    st = {"lo": lo, "hi": hi, "next": lo, "best": -1e18, "best_seed": None, "width": m,
          "order": order, "flags": [], "counts": {}}
    if ckpt and os.path.exists(ckpt):
        st.update(json.load(open(ckpt, encoding="utf-8")))
        print("resuming at %d of %d, best %.4f" % (st["next"], hi, st["best"]))
    t0 = time.time()
    done = st["next"] - lo
    thr = (5.0, 5.5, 6.0, 6.5, 7.0)
    nm = None
    while st["next"] < hi:
        seeds = np.arange(st["next"], min(st["next"] + chunk, hi), dtype=np.int64)
        Kg = keys_device(seeds, m, order=order)
        sc = score_kernel(C, Kg, L2)
        if nm is None:
            nm, nsd = float(np.median(sc)), float(np.std(sc))
            st["null_median"], st["null_sd"] = nm, nsd
            print("null from first chunk: median %.4f sd %.4f" % (nm, nsd))
        b = int(np.argmax(sc))
        if float(sc[b]) > st["best"]:
            st["best"], st["best_seed"] = float(sc[b]), int(seeds[b])
        z = (sc - nm) / max(nsd, 1e-9)
        for t in thr:
            key = "%.1f" % t
            st["counts"][key] = st["counts"].get(key, 0) + int((z > t).sum())
        if z.max() > 5.0:
            j = int(np.argmax(z))
            st["flags"].append({"seed": int(seeds[j]), "score": float(sc[j]), "z": float(z[j])})
        st["next"] = int(seeds[-1]) + 1
        done = st["next"] - lo
        if ckpt:
            json.dump(st, open(ckpt, "w", encoding="utf-8"))
        print("%12d/%d  %.0f/s  best %.4f (%s)  flags %d  %s"
              % (st["next"], hi, done / max(time.time() - t0, 1e-9), st["best"], st["best_seed"],
                 len(st["flags"]), st["counts"]))
        sys.stdout.flush()
        del Kg
        cp.get_default_memory_pool().free_all_blocks()
    return 0



def sweep_glibc(lo, hi, chunk=1 << 14, ckpt=None):
    """glibc random() TYPE_3 over a seed range, scored at book length by the drift-aware kernel."""
    import cupy as cp
    L2 = KB.model()
    C = [r for pg in lc.pages_unsolved() for r in pg]
    m = len(C) + 1400
    st = {"lo": lo, "hi": hi, "next": lo, "best": -1e18, "best_seed": None, "family": "glibc",
          "width": m, "flags": [], "counts": {}}
    if ckpt and os.path.exists(ckpt):
        st.update(json.load(open(ckpt, encoding="utf-8")))
        print("resuming at %d of %d, best %.4f" % (st["next"], hi, st["best"]))
    t0 = time.time()
    med = None
    thr = (5.0, 5.5, 6.0, 6.5, 7.0)
    while st["next"] < hi:
        seeds = np.arange(st["next"], min(st["next"] + chunk, hi), dtype=np.uint32)
        Kg = glibc_keys_device(seeds, m)
        sc = score_kernel(C, Kg, L2)
        if med is None:
            med, sd = float(np.median(sc)), float(np.std(sc))
            st["null_median"], st["null_sd"] = med, sd
            print("null from first chunk: median %.4f sd %.4f" % (med, sd))
        b = int(np.argmax(sc))
        if float(sc[b]) > st["best"]:
            st["best"], st["best_seed"] = float(sc[b]), int(seeds[b])
        z = (sc - med) / max(sd, 1e-9)
        for t in thr:
            key = "%.1f" % t
            st["counts"][key] = st["counts"].get(key, 0) + int((z > t).sum())
        if z.max() > 5.0:
            j = int(np.argmax(z))
            st["flags"].append({"seed": int(seeds[j]), "score": float(sc[j]), "z": float(z[j])})
        st["next"] = int(seeds[-1]) + 1
        if ckpt:
            json.dump(st, open(ckpt, "w", encoding="utf-8"))
        print("%12d/%d  %.0f/s  best %.4f (%s)  flags %d  %s"
              % (st["next"], hi, (st["next"] - lo) / max(time.time() - t0, 1e-9), st["best"],
                 st["best_seed"], len(st["flags"]), st["counts"]))
        sys.stdout.flush()
        del Kg
        cp.get_default_memory_pool().free_all_blocks()
    return 0


def parity_py27(n=3000, batch=4096):
    """Gate for the py27 kernel: chained twists against the real `random` module at book length,
    plus the already-validated one-twist numpy path at n = 240."""
    seeds = [0, 1, 42, 12345, 2 ** 31, 2 ** 32 - 1]
    Kg = py27_keys_device(seeds, n)
    got = Kg.get()
    worst = 0
    for s, row in zip(seeds, got):
        r = random.Random(s)
        exp = [int(r.random() * N) for _ in range(n)]
        d = int(np.max(np.abs(np.asarray(exp, dtype=np.int64) - row.astype(np.int64))))
        worst = max(worst, d)
        print("seed %-11d n=%d  worst |delta| = %d" % (s, n, d))
    import lane_gpu_py27 as PY27
    sd = np.arange(0, 4096, dtype=np.uint32) * 7919 + 13
    a = py27_keys_device(sd, 240).get().astype(np.int64)
    b = PY27.streams(sd, 240).astype(np.int64)
    d2 = int(np.max(np.abs(a - b)))
    print("one-twist path, 4096 seeds x 240: worst |delta| = %d" % d2)
    ok = worst == 0 and d2 == 0
    print("PARITY %s" % ("IDENTICAL" if ok else "FAIL"))
    return 0 if ok else 1


def plant_py27(half=1 << 12, n=None):
    """End-to-end: py27 keys -> keyskip cipher at book length -> drift-aware kernel finds the seed."""
    import cupy as cp
    import lane_vdelete_markov as VD
    L2 = KB.model()
    truth = 200001
    C_real = [r for pg in lc.pages_unsolved() for r in pg]
    n = n or len(C_real)
    K = py27_keys_device([truth], 3 * n).get()[0].astype(np.int64).tolist()
    rng = random.Random(1)
    P = VD.english_plain(n, rng)
    C, j, prev = [], 0, None
    for p in P:
        while True:
            c = (p + K[j]) % N
            if prev is not None and c == prev and rng.random() < 0.812884:
                j += 1
                continue
            break
        C.append(c)
        j += 1
        prev = c
    drift = j - n
    eng = float(np.mean([L2[P[i], P[i + 1]] for i in range(n - 1)]))
    print("plant: n=%d drift=%d plaintext %.4f truth %d" % (n, drift, eng, truth))
    m = n + 1200
    t0, best, best_seed, done, ch = time.time(), -1e18, None, 0, 1 << 13
    for lo in range(truth - half, truth + half, ch):
        seeds = np.arange(lo, min(lo + ch, truth + half), dtype=np.uint32)
        Kg = py27_keys_device(seeds, m)
        sc = score_kernel(C, Kg, L2)
        b = int(np.argmax(sc))
        if float(sc[b]) > best:
            best, best_seed = float(sc[b]), int(seeds[b])
        done += seeds.size
        print("   %6d/%d  %.0f/s  best %.4f at %s" % (done, 2 * half, done / max(time.time() - t0, 1e-9),
                                                      best, best_seed))
        sys.stdout.flush()
        del Kg
        cp.get_default_memory_pool().free_all_blocks()
    k = "RECOVERED" if best_seed == truth else "MISSED (truth %d)" % truth
    print("scanned %d in %.1f s (%.0f/s); best %.4f at %s; %s"
          % (done, time.time() - t0, done / max(time.time() - t0, 1e-9), best, best_seed, k))
    return 0 if best_seed == truth else 1


def sweep_py27(lo, hi, chunk=1 << 14, ckpt=None):
    """CPython integer-seed py27 family over a seed range, scored at book length, drift-aware."""
    import cupy as cp
    L2 = KB.model()
    C = [r for pg in lc.pages_unsolved() for r in pg]
    m = len(C) + 1400
    st = {"lo": lo, "hi": hi, "next": lo, "best": -1e18, "best_seed": None, "family": "py27",
          "width": m, "flags": [], "counts": {}}
    if ckpt and os.path.exists(ckpt):
        st.update(json.load(open(ckpt, encoding="utf-8")))
        print("resuming at %d of %d, best %.4f" % (st["next"], hi, st["best"]))
    t0 = time.time()
    med = None
    thr = (5.0, 5.5, 6.0, 6.5, 7.0)
    while st["next"] < hi:
        seeds = np.arange(st["next"], min(st["next"] + chunk, hi), dtype=np.uint32)
        Kg = py27_keys_device(seeds, m)
        sc = score_kernel(C, Kg, L2)
        if med is None:
            med, sd = float(np.median(sc)), float(np.std(sc))
            st["null_median"], st["null_sd"] = med, sd
            print("null from first chunk: median %.4f sd %.4f" % (med, sd))
        b = int(np.argmax(sc))
        if float(sc[b]) > st["best"]:
            st["best"], st["best_seed"] = float(sc[b]), int(seeds[b])
        z = (sc - med) / max(sd, 1e-9)
        for t in thr:
            key = "%.1f" % t
            st["counts"][key] = st["counts"].get(key, 0) + int((z > t).sum())
        if z.max() > 5.0:
            j = int(np.argmax(z))
            st["flags"].append({"seed": int(seeds[j]), "score": float(sc[j]), "z": float(z[j])})
        st["next"] = int(seeds[-1]) + 1
        if ckpt:
            json.dump(st, open(ckpt, "w", encoding="utf-8"))
        print("%12d/%d  %.0f/s  best %.4f (%s)  flags %d  %s"
              % (st["next"], hi, (st["next"] - lo) / max(time.time() - t0, 1e-9), st["best"],
                 st["best_seed"], len(st["flags"]), st["counts"]))
        sys.stdout.flush()
        del Kg
        cp.get_default_memory_pool().free_all_blocks()
    return 0


def parity_php(n=3000):
    """Gate for the php kernel: the three reductions against the numpy model lane 142 wrote and lane 156
    validated.  Exact equality is required -- a reduction that is off by one draw makes the whole family a null."""
    import lane_php_mtrand as PM
    seeds = np.asarray([0, 1, 42, 12345, 2 ** 31, 2 ** 32 - 1, 1357171691, 1483228799], dtype=np.int64)
    raw = PM.mt_raws(seeds, n).astype(np.int64)
    dev = {0: php_keys_device(seeds, n, red=0).get().astype(np.int64),
           1: php_keys_device(seeds, n, red=1).get().astype(np.int64),
           2: php_keys_device(seeds, n, red=2).get().astype(np.int64)}
    ref = {0: (raw >> 1) % N,
           1: PM.php5_keys(seeds, n).astype(np.int64),
           2: raw % N}
    ok = True
    for red in (0, 1, 2):
        d = int(np.max(np.abs(dev[red] - ref[red])))
        ok = ok and d == 0
        print("red %d  %d seeds x %d  worst |delta| = %d  -> %s"
              % (red, seeds.size, n, d, "IDENTICAL" if d == 0 else "FAIL"))
    # and the two 5.x/7.x range forms are the same stream to within 7e-9, which is why one sweep covers both
    print("php5 form vs php7 form on this grid: differing cells %d of %d"
          % (int((PM.php5_keys(seeds, n) != PM.php7_keys(seeds, n)).sum()), seeds.size * n))
    print("PARITY %s" % ("IDENTICAL" if ok else "FAIL"))
    return 0 if ok else 1


def plant_php(red=0, half=1 << 12, n=None, mode=0):
    """End-to-end: php keys -> keyskip cipher at book length -> drift-aware kernel must find the seed."""
    import cupy as cp
    import lane_vdelete_markov as VD
    L2 = KB.model()
    truth = 1357171691
    C_real = [r for pg in lc.pages_unsolved() for r in pg]
    n = n or len(C_real)
    K = php_keys_device([truth], 3 * n, red=red, mode=mode).get()[0].astype(np.int64).tolist()
    rng = random.Random(1)
    P = VD.english_plain(n, rng)
    C, j, prev = [], 0, None
    for p in P:
        while True:
            c = (p + K[j]) % N
            if prev is not None and c == prev and rng.random() < 0.812884:
                j += 1
                continue
            break
        C.append(c)
        j += 1
        prev = c
    drift = j - n
    eng = float(np.mean([L2[P[i], P[i + 1]] for i in range(n - 1)]))
    print("plant (red %d): n=%d drift=%d plaintext %.4f truth %d" % (red, n, drift, eng, truth))
    m = n + 1200
    t0, best, best_seed, done, ch = time.time(), -1e18, None, 0, 1 << 13
    for lo in range(truth - half, truth + half, ch):
        seeds = np.arange(lo, min(lo + ch, truth + half), dtype=np.uint32)
        Kg = php_keys_device(seeds, m, red=red, mode=mode)
        sc = score_kernel(C, Kg, L2)
        b = int(np.argmax(sc))
        if float(sc[b]) > best:
            best, best_seed = float(sc[b]), int(seeds[b])
        done += seeds.size
        del Kg
        cp.get_default_memory_pool().free_all_blocks()
    k = "RECOVERED" if best_seed == truth else "MISSED (truth %d)" % truth
    print("scanned %d in %.1f s (%.0f/s); best %.4f at %s; %s"
          % (done, time.time() - t0, done / max(time.time() - t0, 1e-9), best, best_seed, k))
    return 0 if best_seed == truth else 1


def sweep_php(lo, hi, red=0, chunk=1 << 14, ckpt=None, mode=0):
    """PHP `mt_rand` family (reduction `red`) over a seed range, book length, drift-aware."""
    import cupy as cp
    L2 = KB.model()
    C = [r for pg in lc.pages_unsolved() for r in pg]
    m = len(C) + 1400
    st = {"lo": lo, "hi": hi, "next": lo, "best": -1e18, "best_seed": None, "family": "php%s_%d" % ("php" if mode else "mt", red),
          "width": m, "flags": [], "counts": {}}
    if ckpt and os.path.exists(ckpt):
        st.update(json.load(open(ckpt, encoding="utf-8")))
        print("resuming at %d of %d, best %.4f" % (st["next"], hi, st["best"]))
    t0 = time.time()
    med = None
    thr = (5.0, 5.5, 6.0, 6.5, 7.0)
    while st["next"] < hi:
        seeds = np.arange(st["next"], min(st["next"] + chunk, hi), dtype=np.uint32)
        Kg = php_keys_device(seeds, m, red=red, mode=mode)
        sc = score_kernel(C, Kg, L2)
        if med is None:
            med, sd = float(np.median(sc)), float(np.std(sc))
            st["null_median"], st["null_sd"] = med, sd
            print("null from first chunk: median %.4f sd %.4f" % (med, sd))
        b = int(np.argmax(sc))
        if float(sc[b]) > st["best"]:
            st["best"], st["best_seed"] = float(sc[b]), int(seeds[b])
        z = (sc - med) / max(sd, 1e-9)
        for t in thr:
            key = "%.1f" % t
            st["counts"][key] = st["counts"].get(key, 0) + int((z > t).sum())
        if z.max() > 5.0:
            j = int(np.argmax(z))
            st["flags"].append({"seed": int(seeds[j]), "score": float(sc[j]), "z": float(z[j])})
        st["next"] = int(seeds[-1]) + 1
        if ckpt:
            json.dump(st, open(ckpt, "w", encoding="utf-8"))
        print("%12d/%d  %.0f/s  best %.4f (%s)  flags %d  %s"
              % (st["next"], hi, (st["next"] - lo) / max(time.time() - t0, 1e-9), st["best"],
                 st["best_seed"], len(st["flags"]), st["counts"]))
        sys.stdout.flush()
        del Kg
        cp.get_default_memory_pool().free_all_blocks()
    return 0


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "parity"
    if mode == "parity":
        return parity()
    if mode == "plant":
        half = int(sys.argv[2]) if len(sys.argv) > 2 else (1 << 13)
        return plant(half)
    if mode in ("glibc", "py27"):
        lo, hi = int(sys.argv[2]), int(sys.argv[3])
        ck, ch = None, 1 << 14
        a = sys.argv[4:]
        for i, x in enumerate(a):
            if x == "--ckpt":
                ck = a[i + 1]
            elif x == "--chunk":
                ch = int(a[i + 1])
        fn = sweep_glibc if mode == "glibc" else sweep_py27
        return fn(lo, hi, chunk=ch, ckpt=ck)
    if mode == "py27parity":
        return parity_py27(n=int(sys.argv[2]) if len(sys.argv) > 2 else 3000)
    if mode == "php":
        sub = sys.argv[2] if len(sys.argv) > 2 else "parity"
        if sub == "parity":
            return parity_php(n=int(sys.argv[3]) if len(sys.argv) > 3 else 3000)
        if sub == "plant":
            red = int(sys.argv[3]) if len(sys.argv) > 3 else 0
            half = int(sys.argv[4]) if len(sys.argv) > 4 else (1 << 12)
            return plant_php(red=red, half=half)
        lo, hi, red = int(sub), int(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else 0
        ck, ch = None, 1 << 14
        a = sys.argv[5:]
        for i, x in enumerate(a):
            if x == "--ckpt":
                ck = a[i + 1]
            elif x == "--chunk":
                ch = int(a[i + 1])
        return sweep_php(lo, hi, red=red, chunk=ch, ckpt=ck)
    if mode == "py27plant":
        return plant_py27(half=int(sys.argv[2]) if len(sys.argv) > 2 else (1 << 12))
    if mode == "sweep":
        lo, hi = int(sys.argv[2]), int(sys.argv[3])
        ck, ch, order = None, 1 << 14, 29
        a = sys.argv[4:]
        for i, x in enumerate(a):
            if x == "--ckpt":
                ck = a[i + 1]
            elif x == "--chunk":
                ch = int(a[i + 1])
            elif x == "--order":
                order = int(a[i + 1])
        return sweep(lo, hi, chunk=ch, ckpt=ck, order=order)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
