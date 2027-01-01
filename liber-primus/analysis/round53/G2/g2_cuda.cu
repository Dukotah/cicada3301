/* Round 53 (C29) Lane G2 — exact Py2.7-MT keyskip1 'exact' (S2) & keyskip2 'pair' (S1)
 * beam decoder + panel-R51-14 (and panel-R36 12-reg simultaneous scoring).
 *
 * Compiles cleanly in BOTH modes:
 *   1. NVRTC CUDA kernel (__CUDACC__ / __NVRTC__, zero MSVC, zero stdlib headers)
 *   2. Standalone CPU C++ shared library (g++ -O3 -shared -fPIC -Wall -Wextra -Werror)
 */

#if !defined(__CUDACC__) && !defined(__NVRTC__)
#include <stdint.h>
#include <math.h>
#include <string.h>
#define __device__
#define __host__
#define __global__
#define __restrict__
#define __constant__ static
#define HD
#define LDG(p) (*(p))
#else
#define HD __device__
#define LDG(p) __ldg(p)
typedef signed char int8_t;
typedef unsigned char uint8_t;
typedef short int16_t;
typedef unsigned short uint16_t;
typedef int int32_t;
typedef unsigned int uint32_t;
typedef long long int64_t;
typedef unsigned long long uint64_t;
#endif

#define NRUNE 29
#define LSCREEN 120
#define BEAMW 64
#define NREG12 12
#define NREG14 14
#define NTRI 24389
#define QSZ 456976
#define HIST_BINS 2600

/* S2 exact: pair=0, max_skip=3, max acc=119*4=476 < 480 */
#define S2_MAXCH 256
#define S2_KS_NEED 480

/* S1 pair: pair=1, max_skip=8, max acc=119*9=1071 < 1088 (engine.dat uses 784 zero-padded) */
#define S1_MAXCH 576
#define S1_KS_LEN 784
#define S1_NK 1872  /* 784 + 120*9 + 8 */

typedef struct {
    double sc;
    int16_t acc;
    int16_t nid;
    int16_t nchars;
    uint8_t tail[3];
    uint8_t tlen;
} Hyp;

typedef struct {
    double pmax14;
    double pmax12;
    double beam_score;
    int32_t arg14;
    int32_t arg12;
    int32_t ptr_end;
    int32_t n_skips;
    int32_t nchars;
} G2Out;

typedef struct {
    uint32_t seed;
    uint32_t arg14_12;   /* (arg14 << 8) | arg12 */
    double pmax14;
    double pmax12;
} G2Cand;

#if defined(__CUDACC__) || defined(__NVRTC__)
__device__ __constant__ uint8_t d_TL[NRUNE]  = {1,1,2,1,1,1,1,1,1,1,1,1,2,1,1,1,1,1,1,1,1,2,2,1,1,2,1,2,2};
__device__ __constant__ uint8_t d_TC0[NRUNE] = {5,20,19,14,17,2,6,22,7,13,8,9,4,15,23,18,19,1,4,12,11,13,14,3,0,0,24,8,4};
__device__ __constant__ uint8_t d_TC1[NRUNE] = {0,0,7,0,0,0,0,0,0,0,0,0,14,0,0,0,0,0,0,0,0,6,4,0,0,4,0,0,0};
#else
static const uint8_t d_TL[NRUNE]  = {1,1,2,1,1,1,1,1,1,1,1,1,2,1,1,1,1,1,1,1,1,2,2,1,1,2,1,2,2};
static const uint8_t d_TC0[NRUNE] = {5,20,19,14,17,2,6,22,7,13,8,9,4,15,23,18,19,1,4,12,11,13,14,3,0,0,24,8,4};
static const uint8_t d_TC1[NRUNE] = {0,0,7,0,0,0,0,0,0,0,0,0,14,0,0,0,0,0,0,0,0,6,4,0,0,4,0,0,0};
#endif

HD static inline void mt_twist(uint32_t *mt) {
    for (int kk = 0; kk < 227; kk++) {
        uint32_t y = (mt[kk] & 0x80000000u) | (mt[kk + 1] & 0x7FFFFFFFu);
        mt[kk] = mt[kk + 397] ^ (y >> 1) ^ ((y & 1u) ? 0x9908B0DFu : 0u);
    }
    for (int kk = 227; kk < 623; kk++) {
        uint32_t y = (mt[kk] & 0x80000000u) | (mt[kk + 1] & 0x7FFFFFFFu);
        mt[kk] = mt[kk - 227] ^ (y >> 1) ^ ((y & 1u) ? 0x9908B0DFu : 0u);
    }
    uint32_t y = (mt[623] & 0x80000000u) | (mt[0] & 0x7FFFFFFFu);
    mt[623] = mt[396] ^ (y >> 1) ^ ((y & 1u) ? 0x9908B0DFu : 0u);
}

HD static inline uint32_t mt_temper(uint32_t y) {
    y ^= y >> 11;
    y ^= (y << 7) & 0x9D2C5680u;
    y ^= (y << 15) & 0xEFC60000u;
    y ^= y >> 18;
    return y;
}

HD static void py27_ks_random29(uint32_t w, uint8_t *ks, int n_gen, int n_pad, uint32_t *mt) {
    mt[0] = 19650218u;
    for (int i = 1; i < 624; i++)
        mt[i] = 1812433253u * (mt[i - 1] ^ (mt[i - 1] >> 30)) + (uint32_t)i;
    int i = 1;
    for (int k = 624; k; k--) {
        mt[i] = (mt[i] ^ ((mt[i - 1] ^ (mt[i - 1] >> 30)) * 1664525u)) + w;
        i++;
        if (i >= 624) { mt[0] = mt[623]; i = 1; }
    }
    for (int k = 623; k; k--) {
        mt[i] = (mt[i] ^ ((mt[i - 1] ^ (mt[i - 1] >> 30)) * 1566083941u)) - (uint32_t)i;
        i++;
        if (i >= 624) { mt[0] = mt[623]; i = 1; }
    }
    mt[0] = 0x80000000u;
    int idx = 624;
    for (int out_i = 0; out_i < n_gen; out_i++) {
        if (idx >= 624) { mt_twist(mt); idx = 0; }
        uint32_t a = mt_temper(mt[idx++]) >> 5;
        if (idx >= 624) { mt_twist(mt); idx = 0; }
        uint32_t b = mt_temper(mt[idx++]) >> 6;
        double rv = ((double)a * 67108864.0 + (double)b) * (1.0 / 9007199254740992.0);
        ks[out_i] = (uint8_t)(int)(rv * 29.0);
    }
    for (int out_i = n_gen; out_i < n_pad; out_i++) ks[out_i] = 0;
}

HD static void stable_sort_desc(Hyp *a, Hyp *t, int n) {
    if (n < 2) return;
    if (n <= 48) {
        for (int i = 1; i < n; i++) {
            if (a[i].sc <= a[i - 1].sc) continue;
            Hyp key = a[i];
            int j = i;
            while (j > 0 && a[j - 1].sc < key.sc) { a[j] = a[j - 1]; j--; }
            a[j] = key;
        }
        return;
    }
    for (int width = 1; width < n; width *= 2) {
        for (int lo = 0; lo < n; lo += 2 * width) {
            int mid = lo + width;
            if (mid >= n) break;
            int hi2 = lo + 2 * width;
            if (hi2 > n) hi2 = n;
            int i = lo, j = mid, k = lo;
            while (i < mid && j < hi2)
                t[k++] = (a[i].sc >= a[j].sc) ? a[i++] : a[j++];
            while (i < mid) t[k++] = a[i++];
            while (j < hi2) t[k++] = a[j++];
            for (int m = lo; m < hi2; m++) a[m] = t[m];
        }
    }
}

template <int PAIR, int MAX_SKIP, int KS_GEN, int KS_PAD, int MAXCH>
HD static void g2_decode_one(
    uint32_t w,
    const uint8_t *__restrict__ pm_all,   /* (LSCREEN * 29) */
    const uint8_t *__restrict__ vm_all,   /* (LSCREEN * 29) */
    const double  *__restrict__ qtab,     /* (456976) */
    const float   *__restrict__ lmt14,    /* (24389 * 14) */
    const double  *__restrict__ mu14,     /* (14) */
    const double  *__restrict__ sd14,     /* (14) */
    G2Out *out,
    uint8_t *plain_out
) {
    uint32_t mt[624];
    uint8_t Kx[KS_PAD];
    py27_ks_random29(w, Kx, KS_GEN, KS_PAD, mt);

    Hyp beams[BEAMW];
    Hyp ch[MAXCH];
    Hyp tmp[MAXCH];
    uint16_t bt[LSCREEN][BEAMW];          /* (parent_beam_idx << 5) | rune */
    uint8_t par_tmp[MAXCH];
    uint8_t rune_tmp[MAXCH];
    uint8_t cnt[NRUNE];
    for (int r = 0; r < NRUNE; r++) cnt[r] = 0;

    int nb;
    {
        uint8_t p0 = pm_all[Kx[0]];
        Hyp *h = &beams[0];
        h->sc = 0.0;
        h->acc = 0;
        h->nid = 0;
        h->tlen = d_TL[p0];
        h->tail[0] = d_TC0[p0];
        h->tail[1] = d_TC1[p0];
        h->tail[2] = 0;
        h->nchars = (int16_t)d_TL[p0];
        bt[0][0] = (uint16_t)p0;
        nb = 1;
    }

    const int step_pair = PAIR ? 2 : 1;

    for (int i = 1; i < LSCREEN; i++) {
        const uint8_t *pm = pm_all + i * NRUNE;
        const uint8_t *vm = vm_all + i * NRUNE;
        int nch = 0;
        for (int b = 0; b < nb; b++) {
            const Hyp *h = &beams[b];
            const int base = (int)h->acc + 1;
            int hi = base, maxcnt = 0;
            const int L1 = (int)h->nchars;
            const int long_form = (L1 < 3);
            for (int dsk = 0; dsk <= MAX_SKIP; dsk++) {
                const int acc = base + dsk;
                if (acc >= KS_PAD) break;
                int need;
                if (dsk) {
                    if (!PAIR || (dsk & 1)) {
                        uint8_t km = Kx[acc - 1];
                        uint8_t c2 = (uint8_t)(cnt[km] + 1);
                        cnt[km] = c2;
                        if (c2 > maxcnt) maxcnt = c2;
                    }
                    hi = acc;
                    if (PAIR) {
                        if (dsk & 1) continue;
                        need = dsk >> 1;
                    } else {
                        need = dsk;
                    }
                    if (need > maxcnt) break;
                } else {
                    need = 0;
                }
                const uint8_t kacc = Kx[acc];
                if (need > (int)cnt[vm[kacc]]) continue;
                const uint8_t p = pm[kacc];
                const int la = (int)d_TL[p];
                double tot;
                uint8_t nt0, nt1, nt2, ntl;
                if (!long_form) {
                    const int b3 = ((int)h->tail[0] * 26 + (int)h->tail[1]) * 26 + (int)h->tail[2];
                    const int c0 = (int)d_TC0[p];
                    const int a4 = b3 * 26 + c0;
                    if (la == 1) {
                        tot = LDG(&qtab[a4]);
                        nt0 = h->tail[1]; nt1 = h->tail[2]; nt2 = (uint8_t)c0; ntl = 3;
                    } else {
                        const int c1 = (int)d_TC1[p];
                        tot = LDG(&qtab[a4]) + LDG(&qtab[(a4 % 17576) * 26 + c1]);
                        nt0 = h->tail[2]; nt1 = (uint8_t)c0; nt2 = (uint8_t)c1; ntl = 3;
                    }
                } else {
                    uint8_t s2[5];
                    int n2 = 0;
                    for (int m = 0; m < (int)h->tlen; m++) s2[n2++] = h->tail[m];
                    s2[n2++] = d_TC0[p];
                    if (la == 2) s2[n2++] = d_TC1[p];
                    tot = (n2 >= 4)
                        ? LDG(&qtab[(((int)s2[0] * 26 + (int)s2[1]) * 26 + (int)s2[2]) * 26 + (int)s2[3]])
                        : 0.0;
                    ntl = (uint8_t)(n2 < 3 ? n2 : 3);
                    nt0 = s2[n2 - ntl];
                    nt1 = ntl > 1 ? s2[n2 - ntl + 1] : 0;
                    nt2 = ntl > 2 ? s2[n2 - ntl + 2] : 0;
                }
                Hyp *c = &ch[nch];
                c->sc = h->sc + tot;
                c->acc = (int16_t)acc;
                c->nchars = (int16_t)(L1 + la);
                c->tail[0] = nt0; c->tail[1] = nt1; c->tail[2] = nt2; c->tlen = ntl;
                c->nid = (int16_t)nch;
                par_tmp[nch] = (uint8_t)b;
                rune_tmp[nch] = p;
                nch++;
            }
            if (hi > base) {
                for (int m = base; m < hi; m += step_pair) cnt[Kx[m]] = 0;
            }
        }
        stable_sort_desc(ch, tmp, nch);
        nb = nch < BEAMW ? nch : BEAMW;
        for (int k = 0; k < nb; k++) {
            int orig = (int)ch[k].nid;
            bt[i][k] = (uint16_t)(((uint32_t)par_tmp[orig] << 5) | (uint32_t)rune_tmp[orig]);
            beams[k] = ch[k];
            beams[k].nid = (int16_t)k;
        }
    }

    uint8_t plain[LSCREEN];
    int node = 0;
    for (int step = LSCREEN - 1; step >= 0; step--) {
        uint16_t packed = bt[step][node];
        plain[step] = (uint8_t)(packed & 31u);
        node = (int)(packed >> 5);
    }
    if (plain_out) {
        for (int i = 0; i < LSCREEN; i++) plain_out[i] = plain[i];
    }

    double acc14[NREG14];
    for (int r = 0; r < NREG14; r++) acc14[r] = 0.0;
    for (int i = 0; i < LSCREEN - 2; i++) {
        int fidx = ((int)plain[i] * NRUNE + (int)plain[i + 1]) * NRUNE + (int)plain[i + 2];
        const float *row = lmt14 + fidx * NREG14;
        for (int r = 0; r < NREG14; r++) acc14[r] += (double)LDG(&row[r]);
    }
    double pmax12 = -1e30, pmax14 = -1e30;
    int arg12 = 0, arg14 = 0;
    for (int r = 0; r < NREG14; r++) {
        double z = (acc14[r] / 118.0 - mu14[r]) / sd14[r];
        if (z > pmax14) { pmax14 = z; arg14 = r; }
        if (r < NREG12 && z > pmax12) { pmax12 = z; arg12 = r; }
    }
    out->pmax14 = pmax14;
    out->pmax12 = pmax12;
    out->arg14 = arg14;
    out->arg12 = arg12;
    out->beam_score = beams[0].nchars > 3 ? beams[0].sc / (double)(beams[0].nchars - 3) : -999.0;
    out->ptr_end = (int32_t)beams[0].acc;
    out->n_skips = (int32_t)beams[0].acc - (LSCREEN - 1);
    out->nchars = (int32_t)beams[0].nchars;
}

#if defined(__CUDACC__) || defined(__NVRTC__)
__device__ static inline uint32_t ordered_f32(double x) {
    float f = (float)x;
    uint32_t u = __float_as_uint(f);
    return (u & 0x80000000u) ? (~u) : (u ^ 0x80000000u);
}

extern "C" __global__ void g2_eval_seeds_s2(
    const uint32_t *__restrict__ seeds,
    int n_seeds,
    const uint8_t *__restrict__ pm_all,
    const uint8_t *__restrict__ vm_all,
    const double  *__restrict__ qtab,
    const float   *__restrict__ lmt14,
    const double  *__restrict__ mu14,
    const double  *__restrict__ sd14,
    G2Out *__restrict__ outs,
    uint8_t *__restrict__ plains
) {
    int tid = (int)(blockIdx.x * blockDim.x + threadIdx.x);
    if (tid >= n_seeds) return;
    g2_decode_one<0, 3, S2_KS_NEED, S2_KS_NEED, S2_MAXCH>(
        seeds[tid], pm_all, vm_all, qtab, lmt14, mu14, sd14,
        outs + tid, plains ? (plains + tid * LSCREEN) : NULL);
}

extern "C" __global__ void g2_eval_seeds_s1(
    const uint32_t *__restrict__ seeds,
    int n_seeds,
    const uint8_t *__restrict__ pm_all,
    const uint8_t *__restrict__ vm_all,
    const double  *__restrict__ qtab,
    const float   *__restrict__ lmt14,
    const double  *__restrict__ mu14,
    const double  *__restrict__ sd14,
    G2Out *__restrict__ outs,
    uint8_t *__restrict__ plains
) {
    int tid = (int)(blockIdx.x * blockDim.x + threadIdx.x);
    if (tid >= n_seeds) return;
    g2_decode_one<1, 8, S1_KS_LEN, S1_NK, S1_MAXCH>(
        seeds[tid], pm_all, vm_all, qtab, lmt14, mu14, sd14,
        outs + tid, plains ? (plains + tid * LSCREEN) : NULL);
}

extern "C" __global__ void g2_sweep_s2(
    uint32_t start_seed,
    uint32_t count,
    const uint8_t *__restrict__ pm_all,
    const uint8_t *__restrict__ vm_all,
    const double  *__restrict__ qtab,
    const float   *__restrict__ lmt14,
    const double  *__restrict__ mu14,
    const double  *__restrict__ sd14,
    double save_bar,
    unsigned long long *__restrict__ hist14,
    unsigned long long *__restrict__ hist12,
    unsigned long long *__restrict__ best14_packed,
    unsigned long long *__restrict__ best12_packed,
    G2Cand *__restrict__ cands,
    uint32_t *__restrict__ n_cands,
    uint32_t max_cands
) {
    uint32_t tid = (uint32_t)(blockIdx.x * blockDim.x + threadIdx.x);
    if (tid >= count) return;
    uint32_t w = start_seed + tid;
    G2Out o;
    g2_decode_one<0, 3, S2_KS_NEED, S2_KS_NEED, S2_MAXCH>(
        w, pm_all, vm_all, qtab, lmt14, mu14, sd14, &o, NULL);

    int b14 = (int)(o.pmax14 * 100.0);
    if (b14 < 0) b14 = 0;
    if (b14 >= HIST_BINS) b14 = HIST_BINS - 1;
    atomicAdd(&hist14[b14], 1ULL);

    int b12 = (int)(o.pmax12 * 100.0);
    if (b12 < 0) b12 = 0;
    if (b12 >= HIST_BINS) b12 = HIST_BINS - 1;
    atomicAdd(&hist12[b12], 1ULL);

    unsigned long long p14 = ((unsigned long long)ordered_f32(o.pmax14) << 32) | (unsigned long long)w;
    if (p14 > *best14_packed) atomicMax(best14_packed, p14);
    unsigned long long p12 = ((unsigned long long)ordered_f32(o.pmax12) << 32) | (unsigned long long)w;
    if (p12 > *best12_packed) atomicMax(best12_packed, p12);

    if (o.pmax14 >= save_bar || o.pmax12 >= save_bar) {
        uint32_t pos = atomicAdd(n_cands, 1u);
        if (pos < max_cands) {
            cands[pos].seed = w;
            cands[pos].arg14_12 = ((uint32_t)o.arg14 << 8) | (uint32_t)o.arg12;
            cands[pos].pmax14 = o.pmax14;
            cands[pos].pmax12 = o.pmax12;
        }
    }
}

/* ==================== OPTIMIZED S2 FAST-PATH KERNELS ====================
 * 100% bit-exact optimizations:
 *   1. Partial MT19937 twist (only 320 words for KS_FAST=160 instead of 624 -> 1.95x faster twist)
 *   2. Exact integer random29 reduction: uint32_t prod = a * 29u; if ((prod & 0x07FFFFFFu) < 0x07FFFFE3u)
 *      return prod >> 27 (skips mt_temper(b) + ALL FP64 on 99.999978% of draws; exact FP64 fallback on boundary)
 *   3. 1-byte backtrack table bt[120][64] storing (parent_beam_idx << 2) | dsk (7.68 KB vs 15.36 KB)
 *   4. Index-only stable sort (uint8_t ord[256] + tmp[256] = 512 B instead of 4 KB Hyp tmp[])
 *   5. Scope-isolated mt[624] so stack slot is reused by bt[120][64]
 *   6. Exact fallback to g2_decode_one<0, 3, 480, 480, 256> if any beam reaches acc >= KS_FAST (160)
 * Plus optional FP32 beam scoring mode (qtab_f32, 1.8 MB L2 footprint, 64x FP32:FP64 ALU on sm_89)
 * with exact FP64 re-scoring on every candidate >= save_bar.
 */
#define KS_FAST 160
#define KS_FAST_WORDS (KS_FAST * 2)

__device__ static void py27_ks_fast160(uint32_t w, uint8_t *ks) {
    uint32_t mt[624];
    mt[0] = 19650218u;
    for (int i = 1; i < 624; i++)
        mt[i] = 1812433253u * (mt[i - 1] ^ (mt[i - 1] >> 30)) + (uint32_t)i;
    int i = 1;
    for (int k = 624; k; k--) {
        mt[i] = (mt[i] ^ ((mt[i - 1] ^ (mt[i - 1] >> 30)) * 1664525u)) + w;
        i++;
        if (i >= 624) { mt[0] = mt[623]; i = 1; }
    }
    for (int k = 623; k; k--) {
        mt[i] = (mt[i] ^ ((mt[i - 1] ^ (mt[i - 1] >> 30)) * 1566083941u)) - (uint32_t)i;
        i++;
        if (i >= 624) { mt[0] = mt[623]; i = 1; }
    }
    mt[0] = 0x80000000u;
    /* Partial twist: only compute twisted mt[0..319] (100% bit-exact) */
    for (int kk = 0; kk < 227; kk++) {
        uint32_t y = (mt[kk] & 0x80000000u) | (mt[kk + 1] & 0x7FFFFFFFu);
        mt[kk] = mt[kk + 397] ^ (y >> 1) ^ ((y & 1u) ? 0x9908B0DFu : 0u);
    }
    for (int kk = 227; kk < KS_FAST_WORDS; kk++) {
        uint32_t y = (mt[kk] & 0x80000000u) | (mt[kk + 1] & 0x7FFFFFFFu);
        mt[kk] = mt[kk - 227] ^ (y >> 1) ^ ((y & 1u) ? 0x9908B0DFu : 0u);
    }
    for (int out_i = 0; out_i < KS_FAST; out_i++) {
        uint32_t a = mt_temper(mt[out_i * 2]) >> 5;
        uint32_t prod = a * 29u;
        uint32_t r = prod & 0x07FFFFFFu;
        if (r < (0x08000000u - 29u)) {
            ks[out_i] = (uint8_t)(prod >> 27);
        } else {
            uint32_t b = mt_temper(mt[out_i * 2 + 1]) >> 6;
            double rv = ((double)a * 67108864.0 + (double)b) * (1.0 / 9007199254740992.0);
            ks[out_i] = (uint8_t)(int)(rv * 29.0);
        }
    }
}

template <typename SC>
struct HypF {
    SC sc;
    uint8_t acc;
    uint8_t nchars;
    uint8_t tail[3];
    uint8_t tlen;
    uint8_t par_dsk;
    uint8_t _pad;
};

template <typename SC>
__device__ static void stable_sort_idx_desc(const SC *__restrict__ scores, uint8_t *ord, uint8_t *tmp, int n) {
    if (n < 2) return;
    if (n <= 48) {
        for (int i = 1; i < n; i++) {
            uint8_t key_i = ord[i];
            SC key_s = scores[key_i];
            if (key_s <= scores[ord[i - 1]]) continue;
            int j = i;
            while (j > 0 && scores[ord[j - 1]] < key_s) {
                ord[j] = ord[j - 1];
                j--;
            }
            ord[j] = key_i;
        }
        return;
    }
    for (int width = 1; width < n; width *= 2) {
        for (int lo = 0; lo < n; lo += 2 * width) {
            int mid = lo + width;
            if (mid >= n) break;
            int hi2 = lo + 2 * width;
            if (hi2 > n) hi2 = n;
            int i = lo, j = mid, k = lo;
            while (i < mid && j < hi2)
                tmp[k++] = (scores[ord[i]] >= scores[ord[j]]) ? ord[i++] : ord[j++];
            while (i < mid) tmp[k++] = ord[i++];
            while (j < hi2) tmp[k++] = ord[j++];
            for (int m = lo; m < hi2; m++) ord[m] = tmp[m];
        }
    }
}

template <typename SC, int USE_F32_SCORE>
__device__ static bool g2_decode_s2_fast(
    uint32_t w,
    const uint8_t *__restrict__ pm_all,
    const uint8_t *__restrict__ vm_all,
    const SC      *__restrict__ qtab,
    const float   *__restrict__ lmt14,
    const double  *__restrict__ mu14,
    const double  *__restrict__ sd14,
    G2Out *out
) {
    uint8_t Kx[KS_FAST];
    py27_ks_fast160(w, Kx);

    HypF<SC> beams[BEAMW];
    HypF<SC> ch[S2_MAXCH];
    SC ch_sc[S2_MAXCH];
    uint8_t ord[S2_MAXCH];
    uint8_t tmp_ord[S2_MAXCH];
    uint8_t bt[LSCREEN][BEAMW];
    uint8_t cnt[NRUNE];
    for (int r = 0; r < NRUNE; r++) cnt[r] = 0;

    int nb;
    {
        uint8_t p0 = LDG(&pm_all[Kx[0]]);
        HypF<SC> *h = &beams[0];
        h->sc = (SC)0;
        h->acc = 0;
        h->tlen = d_TL[p0];
        h->tail[0] = d_TC0[p0];
        h->tail[1] = d_TC1[p0];
        h->tail[2] = 0;
        h->nchars = d_TL[p0];
        h->par_dsk = 0;
        bt[0][0] = 0;
        nb = 1;
    }

    for (int i = 1; i < LSCREEN; i++) {
        const uint8_t *pm = pm_all + i * NRUNE;
        const uint8_t *vm = vm_all + i * NRUNE;
        int nch = 0;
        for (int b = 0; b < nb; b++) {
            const HypF<SC> *h = &beams[b];
            const int base = (int)h->acc + 1;
            int hi = base, maxcnt = 0;
            const int L1 = (int)h->nchars;
            const int long_form = (L1 < 3);
            for (int dsk = 0; dsk <= 3; dsk++) {
                const int acc = base + dsk;
                if (acc >= KS_FAST) return false;
                if (dsk) {
                    uint8_t km = Kx[acc - 1];
                    uint8_t c2 = (uint8_t)(cnt[km] + 1);
                    cnt[km] = c2;
                    if (c2 > maxcnt) maxcnt = c2;
                    hi = acc;
                    if (dsk > maxcnt) break;
                }
                const uint8_t kacc = Kx[acc];
                if (dsk > (int)cnt[LDG(&vm[kacc])]) continue;
                const uint8_t p = LDG(&pm[kacc]);
                const int la = (int)d_TL[p];
                SC tot;
                uint8_t nt0, nt1, nt2, ntl;
                if (!long_form) {
                    const int b3 = ((int)h->tail[0] * 26 + (int)h->tail[1]) * 26 + (int)h->tail[2];
                    const int c0 = (int)d_TC0[p];
                    const int a4 = b3 * 26 + c0;
                    if (la == 1) {
                        tot = LDG(&qtab[a4]);
                        nt0 = h->tail[1]; nt1 = h->tail[2]; nt2 = (uint8_t)c0; ntl = 3;
                    } else {
                        const int c1 = (int)d_TC1[p];
                        tot = LDG(&qtab[a4]) + LDG(&qtab[(a4 % 17576) * 26 + c1]);
                        nt0 = h->tail[2]; nt1 = (uint8_t)c0; nt2 = (uint8_t)c1; ntl = 3;
                    }
                } else {
                    uint8_t s2[5];
                    int n2 = 0;
                    for (int m = 0; m < (int)h->tlen; m++) s2[n2++] = h->tail[m];
                    s2[n2++] = d_TC0[p];
                    if (la == 2) s2[n2++] = d_TC1[p];
                    tot = (n2 >= 4)
                        ? LDG(&qtab[(((int)s2[0] * 26 + (int)s2[1]) * 26 + (int)s2[2]) * 26 + (int)s2[3]])
                        : (SC)0;
                    ntl = (uint8_t)(n2 < 3 ? n2 : 3);
                    nt0 = s2[n2 - ntl];
                    nt1 = ntl > 1 ? s2[n2 - ntl + 1] : 0;
                    nt2 = ntl > 2 ? s2[n2 - ntl + 2] : 0;
                }
                SC nsc = h->sc + tot;
                HypF<SC> *c = &ch[nch];
                c->sc = nsc;
                c->acc = (uint8_t)acc;
                c->nchars = (uint8_t)(L1 + la);
                c->tail[0] = nt0; c->tail[1] = nt1; c->tail[2] = nt2; c->tlen = ntl;
                c->par_dsk = (uint8_t)((b << 2) | dsk);
                ch_sc[nch] = nsc;
                ord[nch] = (uint8_t)nch;
                nch++;
            }
            if (hi > base) {
                for (int m = base; m < hi; m++) cnt[Kx[m]] = 0;
            }
        }
        /* Fast-path when nch == 1..64 still needs descending sort so beams[0] is max */
        stable_sort_idx_desc<SC>(ch_sc, ord, tmp_ord, nch);
        nb = nch < BEAMW ? nch : BEAMW;
        for (int k = 0; k < nb; k++) {
            const HypF<SC> *sel = &ch[ord[k]];
            bt[i][k] = sel->par_dsk;
            beams[k] = *sel;
        }
    }

    uint8_t plain[LSCREEN];
    int node = 0;
    int acc = (int)beams[0].acc;
    for (int step = LSCREEN - 1; step >= 1; step--) {
        plain[step] = LDG(&pm_all[step * NRUNE + Kx[acc]]);
        uint8_t packed = bt[step][node];
        node = (int)(packed >> 2);
        acc -= 1 + (int)(packed & 3u);
    }
    plain[0] = LDG(&pm_all[Kx[0]]);

    if (USE_F32_SCORE) {
        float acc14[NREG14];
        for (int r = 0; r < NREG14; r++) acc14[r] = 0.0f;
        for (int i = 0; i < LSCREEN - 2; i++) {
            int fidx = ((int)plain[i] * NRUNE + (int)plain[i + 1]) * NRUNE + (int)plain[i + 2];
            const float *row = lmt14 + fidx * NREG14;
            for (int r = 0; r < NREG14; r++) acc14[r] += LDG(&row[r]);
        }
        double pmax12 = -1e30, pmax14 = -1e30;
        int arg12 = 0, arg14 = 0;
        for (int r = 0; r < NREG14; r++) {
            double z = ((double)acc14[r] / 118.0 - mu14[r]) / sd14[r];
            if (z > pmax14) { pmax14 = z; arg14 = r; }
            if (r < NREG12 && z > pmax12) { pmax12 = z; arg12 = r; }
        }
        out->pmax14 = pmax14; out->pmax12 = pmax12;
        out->arg14 = arg14; out->arg12 = arg12;
    } else {
        double acc14[NREG14];
        for (int r = 0; r < NREG14; r++) acc14[r] = 0.0;
        for (int i = 0; i < LSCREEN - 2; i++) {
            int fidx = ((int)plain[i] * NRUNE + (int)plain[i + 1]) * NRUNE + (int)plain[i + 2];
            const float *row = lmt14 + fidx * NREG14;
            for (int r = 0; r < NREG14; r++) acc14[r] += (double)LDG(&row[r]);
        }
        double pmax12 = -1e30, pmax14 = -1e30;
        int arg12 = 0, arg14 = 0;
        for (int r = 0; r < NREG14; r++) {
            double z = (acc14[r] / 118.0 - mu14[r]) / sd14[r];
            if (z > pmax14) { pmax14 = z; arg14 = r; }
            if (r < NREG12 && z > pmax12) { pmax12 = z; arg12 = r; }
        }
        out->pmax14 = pmax14; out->pmax12 = pmax12;
        out->arg14 = arg14; out->arg12 = arg12;
    }
    out->beam_score = beams[0].nchars > 3 ? (double)beams[0].sc / (double)(beams[0].nchars - 3) : -999.0;
    out->ptr_end = (int32_t)beams[0].acc;
    out->n_skips = (int32_t)beams[0].acc - (LSCREEN - 1);
    out->nchars = (int32_t)beams[0].nchars;
    return true;
}

extern "C" __global__ void g2_sweep_s2_fast64(
    uint32_t start_seed,
    uint32_t count,
    const uint8_t *__restrict__ pm_all,
    const uint8_t *__restrict__ vm_all,
    const double  *__restrict__ qtab64,
    const float   *__restrict__ lmt14,
    const double  *__restrict__ mu14,
    const double  *__restrict__ sd14,
    double save_bar,
    unsigned long long *__restrict__ hist14,
    unsigned long long *__restrict__ hist12,
    unsigned long long *__restrict__ best14_packed,
    unsigned long long *__restrict__ best12_packed,
    G2Cand *__restrict__ cands,
    uint32_t *__restrict__ n_cands,
    uint32_t max_cands
) {
    uint32_t tid = (uint32_t)(blockIdx.x * blockDim.x + threadIdx.x);
    if (tid >= count) return;
    uint32_t w = start_seed + tid;
    G2Out o;
    if (!g2_decode_s2_fast<double, 0>(w, pm_all, vm_all, qtab64, lmt14, mu14, sd14, &o)) {
        g2_decode_one<0, 3, S2_KS_NEED, S2_KS_NEED, S2_MAXCH>(
            w, pm_all, vm_all, qtab64, lmt14, mu14, sd14, &o, NULL);
    }

    int b14 = (int)(o.pmax14 * 100.0);
    if (b14 < 0) b14 = 0;
    if (b14 >= HIST_BINS) b14 = HIST_BINS - 1;
    atomicAdd(&hist14[b14], 1ULL);

    int b12 = (int)(o.pmax12 * 100.0);
    if (b12 < 0) b12 = 0;
    if (b12 >= HIST_BINS) b12 = HIST_BINS - 1;
    atomicAdd(&hist12[b12], 1ULL);

    unsigned long long p14 = ((unsigned long long)ordered_f32(o.pmax14) << 32) | (unsigned long long)w;
    if (p14 > *best14_packed) atomicMax(best14_packed, p14);
    unsigned long long p12 = ((unsigned long long)ordered_f32(o.pmax12) << 32) | (unsigned long long)w;
    if (p12 > *best12_packed) atomicMax(best12_packed, p12);

    if (o.pmax14 >= save_bar || o.pmax12 >= save_bar) {
        uint32_t pos = atomicAdd(n_cands, 1u);
        if (pos < max_cands) {
            cands[pos].seed = w;
            cands[pos].arg14_12 = ((uint32_t)o.arg14 << 8) | (uint32_t)o.arg12;
            cands[pos].pmax14 = o.pmax14;
            cands[pos].pmax12 = o.pmax12;
        }
    }
}

extern "C" __global__ void g2_sweep_s2_fast32(
    uint32_t start_seed,
    uint32_t count,
    const uint8_t *__restrict__ pm_all,
    const uint8_t *__restrict__ vm_all,
    const float   *__restrict__ qtab32,
    const double  *__restrict__ qtab64,
    const float   *__restrict__ lmt14,
    const double  *__restrict__ mu14,
    const double  *__restrict__ sd14,
    double save_bar,
    unsigned long long *__restrict__ hist14,
    unsigned long long *__restrict__ hist12,
    unsigned long long *__restrict__ best14_packed,
    unsigned long long *__restrict__ best12_packed,
    G2Cand *__restrict__ cands,
    uint32_t *__restrict__ n_cands,
    uint32_t max_cands
) {
    uint32_t tid = (uint32_t)(blockIdx.x * blockDim.x + threadIdx.x);
    if (tid >= count) return;
    uint32_t w = start_seed + tid;
    G2Out o;
    if (!g2_decode_s2_fast<float, 1>(w, pm_all, vm_all, qtab32, lmt14, mu14, sd14, &o)) {
        g2_decode_one<0, 3, S2_KS_NEED, S2_KS_NEED, S2_MAXCH>(
            w, pm_all, vm_all, qtab64, lmt14, mu14, sd14, &o, NULL);
    }

    int b14 = (int)(o.pmax14 * 100.0);
    if (b14 < 0) b14 = 0;
    if (b14 >= HIST_BINS) b14 = HIST_BINS - 1;
    atomicAdd(&hist14[b14], 1ULL);

    int b12 = (int)(o.pmax12 * 100.0);
    if (b12 < 0) b12 = 0;
    if (b12 >= HIST_BINS) b12 = HIST_BINS - 1;
    atomicAdd(&hist12[b12], 1ULL);

    unsigned long long p14 = ((unsigned long long)ordered_f32(o.pmax14) << 32) | (unsigned long long)w;
    if (p14 > *best14_packed) atomicMax(best14_packed, p14);
    unsigned long long p12 = ((unsigned long long)ordered_f32(o.pmax12) << 32) | (unsigned long long)w;
    if (p12 > *best12_packed) atomicMax(best12_packed, p12);

    if (o.pmax14 >= save_bar || o.pmax12 >= save_bar) {
        uint32_t pos = atomicAdd(n_cands, 1u);
        if (pos < max_cands) {
            cands[pos].seed = w;
            cands[pos].arg14_12 = ((uint32_t)o.arg14 << 8) | (uint32_t)o.arg12;
            cands[pos].pmax14 = o.pmax14;
            cands[pos].pmax12 = o.pmax12;
        }
    }
}
#else
static inline uint8_t mod29_host(int x) {
    int r = x % 29;
    return (uint8_t)(r < 0 ? r + 29 : r);
}

static void build_tables(const int *C, uint8_t *pm_all, uint8_t *vm_all) {
    for (int k = 0; k < NRUNE; k++) pm_all[k] = mod29_host(C[0] - k);
    for (int i = 1; i < LSCREEN; i++) {
        int ci = C[i];
        int delta = mod29_host(ci - C[i - 1]);
        for (int k = 0; k < NRUNE; k++) {
            pm_all[i * NRUNE + k] = mod29_host(ci - k);
            vm_all[i * NRUNE + k] = mod29_host(k - delta);
        }
    }
}

extern "C" void cpu_eval_s2(
    uint32_t w, const int *C,
    const double *qtab, const float *lmt14,
    const double *mu14, const double *sd14,
    G2Out *out, uint8_t *plain_out
) {
    uint8_t pm_all[LSCREEN * NRUNE], vm_all[LSCREEN * NRUNE];
    build_tables(C, pm_all, vm_all);
    g2_decode_one<0, 3, S2_KS_NEED, S2_KS_NEED, S2_MAXCH>(
        w, pm_all, vm_all, qtab, lmt14, mu14, sd14, out, plain_out);
}

extern "C" void cpu_eval_s1(
    uint32_t w, const int *C,
    const double *qtab, const float *lmt14,
    const double *mu14, const double *sd14,
    G2Out *out, uint8_t *plain_out
) {
    uint8_t pm_all[LSCREEN * NRUNE], vm_all[LSCREEN * NRUNE];
    build_tables(C, pm_all, vm_all);
    g2_decode_one<1, 8, S1_KS_LEN, S1_NK, S1_MAXCH>(
        w, pm_all, vm_all, qtab, lmt14, mu14, sd14, out, plain_out);
}
#endif
