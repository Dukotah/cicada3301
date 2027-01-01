/*
 * Cicada 3301 / Liber Primus LP2 — Round 53 (C29) Lane G1 MEGA GPU Scanner (v2)
 * Faithful CUDA port of Dukotah/cicada3301 liber-primus/analysis/round50/L1-spacegen/sg.c
 * (byte-identical to round51/S1-sidechannel-resume/sg.c), EXTENDED with:
 *   - py3u32: Python 3.x init_by_array([s]) + raw 32-bit mt_next() (getrandbits(k), power-of-2 randrange/choice)
 *   - py3rb:  CPython 3.2+ random.randrange(n) / choice() (_randbelow_with_getrandbits rejection sampling, 42 n's)
 *   - npri:   NumPy RandomState(s).randint(0, n) (rk_interval masked rejection sampling, 42 n's)
 *
 * Compiles as:
 *   CUDA GPU: nvcc -O3 -arch=sm_89 -o sg_cuda sg_cuda.cu
 *   CPU ref:  g++  -O3 -Wall -Wextra -x c++ -o sg_cpu sg_cuda.cu
 *
 * CLI:
 *   sg_cuda dump <gen> <seed> <n>                  (for py3rb/npri, dumps n=14 draws by default)
 *   sg_cuda dumpr <gen> <seed> <n_range> <count>   (exact rejection-stream dump for py3rb/npri)
 *   sg_cuda <gen> <lo> <hi> <lenfile> <mode> <O_int> <O_bin> [block_size]
 *
 * Generators (12):
 *   py27, py3u32, mtg53, mt32, php5, d48, glibc, bash42, bash50, msvc, py3rb, npri
 *
 * Modes:
 *   0 = OWN (length i uses draw o+i; optional bin/modbin test with O_bin > 0)
 *       (for py3rb/npri: rejection-sampled bin test over 42 table sizes, O_int ignored)
 *   1 = WORD-THEN-KEY (per word: 1 length draw then L key draws; interval only)
 *   2 = KEY-THEN-WORD (per word: L key draws then 1 length draw; interval only)
 */

#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <inttypes.h>

#ifdef __CUDACC__
#include <cuda_runtime.h>
#define HD __host__ __device__
#define INLINE __forceinline__
#define CONST_MEM __constant__
#define CUDA_CHECK(call) do { \
    cudaError_t _e = (call); \
    if (_e != cudaSuccess) { \
        fprintf(stderr, "CUDA error at %s:%d: %s\n", __FILE__, __LINE__, cudaGetErrorString(_e)); \
        exit(2); \
    } \
} while (0)
#else
#define HD
#define INLINE inline
#define CONST_MEM static
#endif

#define KI 64
#define TI 3
#define KB 256
#define TB 3
#define N_NSET 42
#define MAX_PASSES 65536u
#define MAX_LEN_LOAD 4096
#define MAX_CACHE_CPU 8192
#define REJ_RAW_CACHE 640

enum {
    GEN_PY27 = 0,
    GEN_PY3U32,
    GEN_MTG53,
    GEN_MT32,
    GEN_PHP5,
    GEN_D48,
    GEN_GLIBC,
    GEN_BASH42,
    GEN_BASH50,
    GEN_MSVC,
    GEN_PY3RB,
    GEN_NPRI,
    GEN_COUNT
};

static const char *GN[GEN_COUNT] = {
    "py27", "py3u32", "mtg53", "mt32", "php5", "d48", "glibc", "bash42", "bash50", "msvc", "py3rb", "npri"
};
static const int GB[GEN_COUNT]   = {53, 32, 53, 32, 31, 48, 31, 15, 15, 15, 32, 32};
static const int GINT[GEN_COUNT] = { 0,  1,  0,  1,  1,  0,  1,  1,  1,  1,  1,  1};

static const int NSET_HOST[N_NSET] = {
     8,  9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23,
    24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40,
    48, 50, 64, 80, 96, 100, 128, 200, 256
};

static uint32_t h_INIT[624];

#ifdef __CUDACC__
CONST_MEM uint32_t c_INIT[624];
CONST_MEM uint8_t  c_LEN[KB];
CONST_MEM int      c_NSET[N_NSET];
#endif

typedef struct {
    uint64_t seed;
    int32_t  test;   /* 0 = interval, 1 = bin, 2 = modbin, 3 = rejbin */
    int32_t  n;      /* 0 for interval, bin size otherwise */
    int32_t  off;
    int32_t  score;  /* E for interval, V for bin/modbin/rejbin */
} PassRec;

HD static INLINE int popcnt32(uint32_t x) {
#ifdef __CUDA_ARCH__
    return __popc(x);
#else
    return __builtin_popcount(x);
#endif
}

HD static INLINE int bit_length_u32(uint32_t x) {
    int k = 0;
    while (x > 0u) { k++; x >>= 1; }
    return k;
}

static void build_init_table(uint32_t *t) {
    t[0] = 19650218u;
    for (int i = 1; i < 624; i++) {
        t[i] = 1812433253u * (t[i - 1] ^ (t[i - 1] >> 30)) + (uint32_t)i;
    }
}

/* ---------------------------------------------------------------- MT core */
HD static INLINE uint32_t mt_twist_word(uint32_t m, uint32_t u, uint32_t v, int legacy) {
    uint32_t y = (u & 0x80000000u) | (v & 0x7fffffffu);
    uint32_t lsb = (legacy ? u : v) & 1u;
    return m ^ (y >> 1) ^ (lsb ? 0x9908b0dfu : 0u);
}

HD static INLINE void mt_init_genrand(uint32_t *mt, uint32_t s) {
    mt[0] = s;
    for (int i = 1; i < 624; i++) {
        mt[i] = 1812433253u * (mt[i - 1] ^ (mt[i - 1] >> 30)) + (uint32_t)i;
    }
}

HD static INLINE void mt_init_by_array1(uint32_t *mt, uint32_t key, const uint32_t *init_tab) {
    for (int j = 0; j < 624; j++) mt[j] = init_tab[j];
    int i = 1;
    for (int k = 624; k; k--) {
        mt[i] = (mt[i] ^ ((mt[i - 1] ^ (mt[i - 1] >> 30)) * 1664525u)) + key;
        i++;
        if (i >= 624) { mt[0] = mt[623]; i = 1; }
    }
    for (int k = 623; k; k--) {
        mt[i] = (mt[i] ^ ((mt[i - 1] ^ (mt[i - 1] >> 30)) * 1566083941u)) - (uint32_t)i;
        i++;
        if (i >= 624) { mt[0] = mt[623]; i = 1; }
    }
    mt[0] = 0x80000000u;
}

HD static INLINE uint32_t mt_next_word(uint32_t *mt, int *mti, int legacy) {
    if (*mti >= 624) *mti = 0;
    int i = (*mti)++;
    uint32_t y;
    if (i < 227)      y = mt_twist_word(mt[i + 397], mt[i], mt[i + 1], legacy);
    else if (i < 623) y = mt_twist_word(mt[i - 227], mt[i], mt[i + 1], legacy);
    else              y = mt_twist_word(mt[396], mt[623], mt[0], legacy);
    mt[i] = y;
    y ^= y >> 11;
    y ^= (y << 7) & 0x9d2c5680u;
    y ^= (y << 15) & 0xefc60000u;
    y ^= y >> 18;
    return y;
}

/* ----------------------------------------------------------- Non-MT cores */
HD static INLINE uint32_t bash42_step(uint64_t *s) {
    if (*s == 0) *s = 123459876ull;
    uint64_t h = *s / 127773ull;
    uint64_t l = *s % 127773ull;
    *s = 16807ull * l - 2836ull * h;
    return (uint32_t)(*s & 32767ull);
}

HD static INLINE uint32_t bash50_step(uint64_t *s) {
    uint32_t r = (uint32_t)*s;
    if (r == 0) r = 123459876u;
    int32_t h = (int32_t)(r / 127773u);
    int32_t l = (int32_t)(r - 127773u * (uint32_t)h);
    int32_t t = (int32_t)(16807u * (uint32_t)l - 2836u * (uint32_t)h);
    if (t < 0) t += 0x7fffffff;
    *s = (uint32_t)t;
    return (uint32_t)t & 32767u;
}

typedef struct {
    uint32_t mt[624];
    int mti;
} MtState;

typedef struct {
    uint64_t x;
    int last;
} SmallState;

typedef struct {
    int32_t r[31];
    int p;
} GlibcState;

HD static INLINE void glibc_seed(GlibcState *st, uint64_t s) {
    uint32_t sd = (uint32_t)s;
    if (sd == 0) sd = 1;
    st->r[0] = (int32_t)sd;
    for (int i = 1; i < 31; i++) {
        int64_t hi = st->r[i - 1] / 127773;
        int64_t lo = st->r[i - 1] % 127773;
        int64_t w = 16807 * lo - 2836 * hi;
        if (w < 0) w += 2147483647;
        st->r[i] = (int32_t)w;
    }
    int p = 3;
    for (int k = 0; k < 310; k++) {
        int q = p - 3;
        if (q < 0) q += 31;
        st->r[p] = (int32_t)((uint32_t)st->r[p] + (uint32_t)st->r[q]);
        if (++p == 31) p = 0;
    }
    st->p = p;
}

HD static INLINE uint64_t glibc_next(GlibcState *st) {
    int p = st->p;
    int q = p - 3;
    if (q < 0) q += 31;
    int32_t v = (int32_t)((uint32_t)st->r[p] + (uint32_t)st->r[q]);
    st->r[p] = v;
    if (++p == 31) p = 0;
    st->p = p;
    return ((uint32_t)v) >> 1;
}

/* ----------------------------------------------------- Generic seed/draw */
template <int GEN>
struct GenCtx {
    MtState mt;
    SmallState sm;
    GlibcState gl;
};

template <int GEN>
HD static INLINE void gen_seed(GenCtx<GEN> *ctx, uint64_t s, const uint32_t *init_tab) {
    if (GEN == GEN_PY27 || GEN == GEN_PY3U32 || GEN == GEN_PY3RB) {
        mt_init_by_array1(ctx->mt.mt, (uint32_t)s, init_tab);
        ctx->mt.mti = 624;
    } else if (GEN == GEN_MTG53 || GEN == GEN_MT32 || GEN == GEN_PHP5 || GEN == GEN_NPRI) {
        mt_init_genrand(ctx->mt.mt, (uint32_t)s);
        ctx->mt.mti = 624;
    } else if (GEN == GEN_D48) {
        ctx->sm.x = (((uint64_t)(uint32_t)s) << 16) | 0x330Eull;
    } else if (GEN == GEN_GLIBC) {
        glibc_seed(&ctx->gl, s);
    } else if (GEN == GEN_BASH42 || GEN == GEN_BASH50) {
        ctx->sm.x = s;
        ctx->sm.last = 0;
    } else if (GEN == GEN_MSVC) {
        ctx->sm.x = (uint32_t)s;
    }
}

template <int GEN>
HD static INLINE uint64_t gen_draw(GenCtx<GEN> *ctx) {
    if (GEN == GEN_PY27 || GEN == GEN_MTG53) {
        uint32_t a = mt_next_word(ctx->mt.mt, &ctx->mt.mti, 0) >> 5;
        uint32_t b = mt_next_word(ctx->mt.mt, &ctx->mt.mti, 0) >> 6;
        return ((uint64_t)a << 26) | b;
    } else if (GEN == GEN_PY3U32 || GEN == GEN_MT32 || GEN == GEN_PY3RB || GEN == GEN_NPRI) {
        return mt_next_word(ctx->mt.mt, &ctx->mt.mti, 0);
    } else if (GEN == GEN_PHP5) {
        return mt_next_word(ctx->mt.mt, &ctx->mt.mti, 1) >> 1;
    } else if (GEN == GEN_D48) {
        ctx->sm.x = (ctx->sm.x * 0x5DEECE66Dull + 0xBull) & 0xFFFFFFFFFFFFull;
        return ctx->sm.x;
    } else if (GEN == GEN_GLIBC) {
        return glibc_next(&ctx->gl);
    } else if (GEN == GEN_BASH42) {
        uint32_t v;
        do { v = bash42_step(&ctx->sm.x); } while ((int)v == ctx->sm.last);
        ctx->sm.last = (int)v;
        return v;
    } else if (GEN == GEN_BASH50) {
        uint32_t v;
        do { v = bash50_step(&ctx->sm.x); } while ((int)v == ctx->sm.last);
        ctx->sm.last = (int)v;
        return v;
    } else if (GEN == GEN_MSVC) {
        ctx->sm.x = (uint32_t)(ctx->sm.x * 214013u + 2531011u);
        return (ctx->sm.x >> 16) & 0x7fffu;
    }
    return 0;
}

/* ------------------------------------------- Exact rejection-sampling eval */
template <int GEN>
HD static INLINE void rej_bin_eval(
    uint64_t s, int OB,
    const uint32_t *init_tab, const uint8_t *lens, const int *nset,
    uint32_t *raw_cache,
    int *max_surv_out, int *pass_count, PassRec *local_passes, int max_local_passes
) {
    GenCtx<GEN> ctx;
    gen_seed<GEN>(&ctx, s, init_tab);
    int raw_filled = 0;
    int pc = 0;
    int max_sv = 0;

    for (int o = 0; o < OB; o++) {
        for (int j = 0; j < N_NSET; j++) {
            int n = nset[j];
            /* Python 3 _randbelow(n): k = n.bit_length(), v = u32 >> (32 - k), reject v >= n
             * NumPy RandomState.randint(0, n): off = n - 1, mask = (1 << off.bit_length()) - 1, v = u32 & mask, reject v > off */
            int k_py = bit_length_u32((uint32_t)n);
            int shift_py = 32 - k_py;
            uint32_t mask_np = (1u << bit_length_u32((uint32_t)(n - 1))) - 1u;

            uint8_t tab[256];
            for (int t = 0; t < n; t++) tab[t] = 0;

            int raw_idx = o;
            int V = 0, sv = KB;
            /* Rare overflow (> REJ_RAW_CACHE raw draws): fallback local MT state */
            MtState extra_mt;
            int extra_ready = 0;
            int extra_pos = 0;

            for (int w = 0; w < KB; w++) {
                uint32_t b;
                for (;;) {
                    uint32_t u;
                    if (raw_idx < REJ_RAW_CACHE) {
                        while (raw_filled <= raw_idx) {
                            raw_cache[raw_filled++] = (uint32_t)gen_draw<GEN>(&ctx);
                        }
                        u = raw_cache[raw_idx++];
                    } else {
                        if (!extra_ready) {
                            if (GEN == GEN_PY3RB) mt_init_by_array1(extra_mt.mt, (uint32_t)s, init_tab);
                            else mt_init_genrand(extra_mt.mt, (uint32_t)s);
                            extra_mt.mti = 624;
                            for (int f = 0; f < raw_idx; f++) mt_next_word(extra_mt.mt, &extra_mt.mti, 0);
                            extra_pos = raw_idx;
                            extra_ready = 1;
                        }
                        u = mt_next_word(extra_mt.mt, &extra_mt.mti, 0);
                        extra_pos++;
                        raw_idx = extra_pos;
                    }
                    if (GEN == GEN_PY3RB) {
                        b = u >> shift_py;
                    } else {
                        b = u & mask_np;
                    }
                    if (b < (uint32_t)n) break;
                }
                uint8_t L = lens[w];
                if (!tab[b]) tab[b] = L;
                else if (tab[b] != L) {
                    if (++V > TB) { sv = w; break; }
                }
            }
            if (sv > max_sv) max_sv = sv;
            if (sv == KB && pc < max_local_passes) {
                local_passes[pc].seed = s;
                local_passes[pc].test = 3;
                local_passes[pc].n = n;
                local_passes[pc].off = o;
                local_passes[pc].score = V;
                pc++;
            }
        }
    }
    *max_surv_out = max_sv;
    *pass_count = pc;
}

/* ------------------------------------------- Standard interval + bin eval */
template <int GEN>
HD static INLINE void interval_and_bin_eval(
    uint64_t s, int mode, int OI, int OB,
    const uint32_t *init_tab, const uint8_t *lens, const int *nset,
    uint64_t *cache, int *surv_out, int *pass_count, PassRec *local_passes, int max_local_passes
) {
    GenCtx<GEN> ctx;
    gen_seed<GEN>(&ctx, s, init_tab);
    int filled = 0;

    int bits = (GEN == GEN_PY27 || GEN == GEN_MTG53) ? 53 :
               (GEN == GEN_D48) ? 48 :
               (GEN == GEN_MT32 || GEN == GEN_PY3U32) ? 32 :
               (GEN == GEN_PHP5 || GEN == GEN_GLIBC) ? 31 : 15;
    int isint = (GEN == GEN_MT32 || GEN == GEN_PY3U32 || GEN == GEN_PHP5 || GEN == GEN_GLIBC ||
                 GEN == GEN_BASH42 || GEN == GEN_BASH50 || GEN == GEN_MSVC) ? 1 : 0;

    int pc = 0;
    for (int o = 0; o < OI; o++) {
        uint64_t su[KI];
        uint8_t  sl[KI];
        int m = 0, R = 0, E = 0, sv = KI;
        uint32_t D = 0;
        int p = o;
        for (int w = 0; w < KI; w++) {
            int idx;
            uint8_t L = lens[w];
            if (mode == 0) {
                idx = o + w;
            } else if (mode == 1) {
                idx = p;
                p += 1 + (int)L;
            } else {
                p += (int)L;
                idx = p;
                p += 1;
            }
            while (filled <= idx) {
                cache[filled++] = gen_draw<GEN>(&ctx);
            }
            uint64_t u = cache[idx];
            int pos = m;
            while (pos > 0 && su[pos - 1] > u) pos--;
            if (m == 0) R = 1;
            else if (pos == 0) R += (sl[0] != L);
            else if (pos == m) R += (sl[m - 1] != L);
            else R += (sl[pos - 1] != L) + (L != sl[pos]) - (sl[pos - 1] != sl[pos]);
            for (int j = m; j > pos; j--) {
                su[j] = su[j - 1];
                sl[j] = sl[j - 1];
            }
            su[pos] = u;
            sl[pos] = L;
            m++;
            D |= 1u << L;
            E = R - popcnt32(D);
            if (E > TI) { sv = w; break; }
        }
        surv_out[o] = sv;
        if (sv == KI && pc < max_local_passes) {
            local_passes[pc].seed = s;
            local_passes[pc].test = 0;
            local_passes[pc].n = 0;
            local_passes[pc].off = o;
            local_passes[pc].score = E;
            pc++;
        }
    }

    if (mode == 0 && OB > 0) {
        for (int o = 0; o < OB; o++) {
            for (int mb = 0; mb <= isint; mb++) {
                for (int j = 0; j < N_NSET; j++) {
                    int n = nset[j];
                    uint8_t tab[256];
                    for (int t = 0; t < n; t++) tab[t] = 0;
                    int V = 0, sv = KB;
                    for (int w = 0; w < KB; w++) {
                        int idx = o + w;
                        while (filled <= idx) {
                            cache[filled++] = gen_draw<GEN>(&ctx);
                        }
                        uint64_t u = cache[idx];
                        unsigned b = mb ? (unsigned)(u % (uint64_t)n)
                                        : (unsigned)((u * (uint64_t)n) >> bits);
                        uint8_t L = lens[w];
                        if (!tab[b]) tab[b] = L;
                        else if (tab[b] != L) {
                            if (++V > TB) { sv = w; break; }
                        }
                    }
                    if (sv == KB && pc < max_local_passes) {
                        local_passes[pc].seed = s;
                        local_passes[pc].test = mb ? 2 : 1;
                        local_passes[pc].n = n;
                        local_passes[pc].off = o;
                        local_passes[pc].score = V;
                        pc++;
                    }
                }
            }
        }
    }
    *pass_count = pc;
}

#ifdef __CUDACC__
template <int GEN, int MODE, int MAX_K>
__global__ void sg_kernel(
    uint64_t lo, uint64_t hi, int OI, int OB,
    unsigned long long *d_hist,
    unsigned int *d_npass, PassRec *d_passes
) {
    __shared__ unsigned int s_hist[KI + 1];
    for (int i = threadIdx.x; i <= KI; i += blockDim.x) s_hist[i] = 0u;
    __syncthreads();

    uint64_t idx = (uint64_t)blockIdx.x * blockDim.x + threadIdx.x;
    uint64_t s = lo + idx;
    if (s < hi) {
        uint64_t cache[MAX_K];
        int surv[16];
        int pc = 0;
        PassRec lpass[16];
        interval_and_bin_eval<GEN>(s, MODE, OI, OB, c_INIT, c_LEN, c_NSET, cache, surv, &pc, lpass, 16);
        for (int o = 0; o < OI; o++) atomicAdd(&s_hist[surv[o]], 1u);
        for (int k = 0; k < pc; k++) {
            unsigned int slot = atomicAdd(d_npass, 1u);
            if (slot < MAX_PASSES) d_passes[slot] = lpass[k];
        }
    }
    __syncthreads();

    for (int i = threadIdx.x; i <= KI; i += blockDim.x) {
        if (s_hist[i]) atomicAdd(&d_hist[i], (unsigned long long)s_hist[i]);
    }
}

template <int GEN>
__global__ void sg_rej_kernel(
    uint64_t lo, uint64_t hi, int OB,
    unsigned long long *d_hist,
    unsigned int *d_npass, PassRec *d_passes
) {
    __shared__ unsigned int s_hist[KI + 1];
    for (int i = threadIdx.x; i <= KI; i += blockDim.x) s_hist[i] = 0u;
    __syncthreads();

    uint64_t idx = (uint64_t)blockIdx.x * blockDim.x + threadIdx.x;
    uint64_t s = lo + idx;
    if (s < hi) {
        uint32_t raw_cache[REJ_RAW_CACHE];
        int max_sv = 0, pc = 0;
        PassRec lpass[16];
        rej_bin_eval<GEN>(s, OB, c_INIT, c_LEN, c_NSET, raw_cache, &max_sv, &pc, lpass, 16);
        int bin_slot = max_sv >> 2; /* 0..256 scaled into 0..64 histogram slots */
        if (bin_slot > KI) bin_slot = KI;
        atomicAdd(&s_hist[bin_slot], 1u);
        for (int k = 0; k < pc; k++) {
            unsigned int slot = atomicAdd(d_npass, 1u);
            if (slot < MAX_PASSES) d_passes[slot] = lpass[k];
        }
    }
    __syncthreads();

    for (int i = threadIdx.x; i <= KI; i += blockDim.x) {
        if (s_hist[i]) atomicAdd(&d_hist[i], (unsigned long long)s_hist[i]);
    }
}

template <int GEN>
static void launch_for_gen(
    uint64_t lo, uint64_t hi, int mode, int OI, int OB, int block_size,
    unsigned long long *d_hist, unsigned int *d_npass, PassRec *d_passes
) {
    uint64_t max_threads_per_launch = 1ULL << 22; /* ~4.2M threads/launch: WDDM TDR-safe on Windows */
    for (uint64_t cur = lo; cur < hi; cur += max_threads_per_launch) {
        uint64_t end = cur + max_threads_per_launch;
        if (end > hi) end = hi;
        uint64_t grid = ((end - cur) + (uint64_t)block_size - 1ULL) / (uint64_t)block_size;
        if (mode == 0 && OB == 0) {
            sg_kernel<GEN, 0, 80><<<(unsigned int)grid, block_size>>>(cur, end, OI, 0, d_hist, d_npass, d_passes);
        } else if (mode == 0) {
            sg_kernel<GEN, 0, 272><<<(unsigned int)grid, block_size>>>(cur, end, OI, OB, d_hist, d_npass, d_passes);
        } else if (mode == 1) {
            sg_kernel<GEN, 1, 512><<<(unsigned int)grid, block_size>>>(cur, end, OI, 0, d_hist, d_npass, d_passes);
        } else {
            sg_kernel<GEN, 2, 512><<<(unsigned int)grid, block_size>>>(cur, end, OI, 0, d_hist, d_npass, d_passes);
        }
        CUDA_CHECK(cudaGetLastError());
    }
    CUDA_CHECK(cudaDeviceSynchronize());
}

template <int GEN>
static void launch_rej(
    uint64_t lo, uint64_t hi, int OB, int block_size,
    unsigned long long *d_hist, unsigned int *d_npass, PassRec *d_passes
) {
    uint64_t max_threads_per_launch = 1ULL << 20; /* ~1.05M threads/launch: WDDM TDR-safe for rejbin */
    for (uint64_t cur = lo; cur < hi; cur += max_threads_per_launch) {
        uint64_t end = cur + max_threads_per_launch;
        if (end > hi) end = hi;
        uint64_t grid = ((end - cur) + (uint64_t)block_size - 1ULL) / (uint64_t)block_size;
        sg_rej_kernel<GEN><<<(unsigned int)grid, block_size>>>(cur, end, OB, d_hist, d_npass, d_passes);
        CUDA_CHECK(cudaGetLastError());
    }
    CUDA_CHECK(cudaDeviceSynchronize());
}
#endif

static int parse_gen(const char *s) {
    for (int i = 0; i < GEN_COUNT; i++) {
        if (strcmp(s, GN[i]) == 0) return i;
    }
    return -1;
}

static void cpu_dump(int gen, uint64_t seed, int n) {
    build_init_table(h_INIT);
    switch (gen) {
    case GEN_PY27:   { GenCtx<GEN_PY27> c;   gen_seed(&c, seed, h_INIT); for (int i = 0; i < n; i++) printf("%llu\n", (unsigned long long)gen_draw(&c)); break; }
    case GEN_PY3U32: { GenCtx<GEN_PY3U32> c; gen_seed(&c, seed, h_INIT); for (int i = 0; i < n; i++) printf("%llu\n", (unsigned long long)gen_draw(&c)); break; }
    case GEN_MTG53:  { GenCtx<GEN_MTG53> c;  gen_seed(&c, seed, h_INIT); for (int i = 0; i < n; i++) printf("%llu\n", (unsigned long long)gen_draw(&c)); break; }
    case GEN_MT32:   { GenCtx<GEN_MT32> c;   gen_seed(&c, seed, h_INIT); for (int i = 0; i < n; i++) printf("%llu\n", (unsigned long long)gen_draw(&c)); break; }
    case GEN_PHP5:   { GenCtx<GEN_PHP5> c;   gen_seed(&c, seed, h_INIT); for (int i = 0; i < n; i++) printf("%llu\n", (unsigned long long)gen_draw(&c)); break; }
    case GEN_D48:    { GenCtx<GEN_D48> c;    gen_seed(&c, seed, h_INIT); for (int i = 0; i < n; i++) printf("%llu\n", (unsigned long long)gen_draw(&c)); break; }
    case GEN_GLIBC:  { GenCtx<GEN_GLIBC> c;  gen_seed(&c, seed, h_INIT); for (int i = 0; i < n; i++) printf("%llu\n", (unsigned long long)gen_draw(&c)); break; }
    case GEN_BASH42: { GenCtx<GEN_BASH42> c; gen_seed(&c, seed, h_INIT); for (int i = 0; i < n; i++) printf("%llu\n", (unsigned long long)gen_draw(&c)); break; }
    case GEN_BASH50: { GenCtx<GEN_BASH50> c; gen_seed(&c, seed, h_INIT); for (int i = 0; i < n; i++) printf("%llu\n", (unsigned long long)gen_draw(&c)); break; }
    case GEN_MSVC:   { GenCtx<GEN_MSVC> c;   gen_seed(&c, seed, h_INIT); for (int i = 0; i < n; i++) printf("%llu\n", (unsigned long long)gen_draw(&c)); break; }
    case GEN_PY3RB:  { GenCtx<GEN_PY3RB> c;  gen_seed(&c, seed, h_INIT); for (int i = 0; i < n; i++) printf("%llu\n", (unsigned long long)gen_draw(&c)); break; }
    case GEN_NPRI:   { GenCtx<GEN_NPRI> c;   gen_seed(&c, seed, h_INIT); for (int i = 0; i < n; i++) printf("%llu\n", (unsigned long long)gen_draw(&c)); break; }
    }
}

static void cpu_dumpr(int gen, uint64_t seed, int n_range, int count) {
    build_init_table(h_INIT);
    int k_py = bit_length_u32((uint32_t)n_range);
    int shift_py = 32 - k_py;
    uint32_t mask_np = (1u << bit_length_u32((uint32_t)(n_range - 1))) - 1u;
    MtState mt;
    if (gen == GEN_PY3RB) mt_init_by_array1(mt.mt, (uint32_t)seed, h_INIT);
    else mt_init_genrand(mt.mt, (uint32_t)seed);
    mt.mti = 624;
    for (int i = 0; i < count; i++) {
        uint32_t b;
        for (;;) {
            uint32_t u = mt_next_word(mt.mt, &mt.mti, 0);
            b = (gen == GEN_PY3RB) ? (u >> shift_py) : (u & mask_np);
            if (b < (uint32_t)n_range) break;
        }
        printf("%u\n", b);
    }
}

static int load_lengths(const char *path, uint8_t *out, int max_n) {
    FILE *f = fopen(path, "r");
    if (!f) { fprintf(stderr, "Cannot open lenfile: %s\n", path); return -1; }
    int n = 0, v = 0;
    while (n < max_n && fscanf(f, "%d", &v) == 1) {
        if (v < 0) v = 0;
        if (v > 31) v = 31;
        out[n++] = (uint8_t)v;
    }
    fclose(f);
    return n;
}

static void print_pass(int gen, int mode, const PassRec *pr) {
    if (pr->test == 0) {
        printf("PASS %s %llu mode%d interval 0 %d E=%d\n",
               GN[gen], (unsigned long long)pr->seed, mode, pr->off, pr->score);
    } else if (pr->test == 3) {
        printf("PASS %s %llu mode0 rejbin %d %d V=%d\n",
               GN[gen], (unsigned long long)pr->seed, pr->n, pr->off, pr->score);
    } else {
        printf("PASS %s %llu mode0 %s %d %d V=%d\n",
               GN[gen], (unsigned long long)pr->seed,
               pr->test == 2 ? "modbin" : "bin", pr->n, pr->off, pr->score);
    }
}

int main(int argc, char **argv) {
    if (argc == 5 && strcmp(argv[1], "dump") == 0) {
        int gen = parse_gen(argv[2]);
        if (gen < 0) { fprintf(stderr, "bad gen: %s\n", argv[2]); return 1; }
        cpu_dump(gen, strtoull(argv[3], NULL, 10), atoi(argv[4]));
        return 0;
    }
    if (argc == 6 && strcmp(argv[1], "dumpr") == 0) {
        int gen = parse_gen(argv[2]);
        if (gen != GEN_PY3RB && gen != GEN_NPRI) { fprintf(stderr, "dumpr only for py3rb/npri\n"); return 1; }
        int nr = atoi(argv[4]);
        if (nr < 2 || nr > 256) { fprintf(stderr, "n_range must be 2..256\n"); return 1; }
        cpu_dumpr(gen, strtoull(argv[3], NULL, 10), nr, atoi(argv[5]));
        return 0;
    }
    if (argc < 8) {
        fprintf(stderr, "Usage:\n");
        fprintf(stderr, "  %s dump <gen> <seed> <n>\n", argv[0]);
        fprintf(stderr, "  %s dumpr <py3rb|npri> <seed> <n_range> <count>\n", argv[0]);
        fprintf(stderr, "  %s <gen> <lo> <hi> <lenfile> <mode> <O_int> <O_bin> [block_size]\n", argv[0]);
        return 1;
    }
    int gen = parse_gen(argv[1]);
    if (gen < 0) { fprintf(stderr, "bad gen: %s\n", argv[1]); return 1; }
    uint64_t lo = strtoull(argv[2], NULL, 10);
    uint64_t hi = strtoull(argv[3], NULL, 10);
    if (hi <= lo) { fprintf(stderr, "hi must be > lo\n"); return 1; }

    uint8_t lens[MAX_LEN_LOAD];
    int nl = load_lengths(argv[4], lens, MAX_LEN_LOAD);
    if (nl < KB) { fprintf(stderr, "lenfile must contain >= %d ints (got %d)\n", KB, nl); return 1; }

    int mode = atoi(argv[5]);
    int OI = atoi(argv[6]);
    int OB = atoi(argv[7]);
    int block_size = (argc > 8) ? atoi(argv[8]) : 128;
    int is_rej = (gen == GEN_PY3RB || gen == GEN_NPRI);

    if (mode < 0 || mode > 2) { fprintf(stderr, "mode must be 0, 1, or 2\n"); return 1; }
    if (OI < 0 || OI > 16) { fprintf(stderr, "O_int must be 0..16\n"); return 1; }
    if (OB < 0 || OB > 16) { fprintf(stderr, "O_bin must be 0..16\n"); return 1; }
    if (is_rej) { mode = 0; OI = 0; if (OB < 1) OB = 1; }
    if (mode != 0) OB = 0;
    if (block_size < 32 || block_size > 512) block_size = 128;

    if (!is_rej && mode != 0 && OI > 0) {
        int max_idx = OI - 1;
        for (int w = 0; w < KI; w++) max_idx += (int)lens[w] + 1;
        if (max_idx >= 512) {
            fprintf(stderr, "max draw index %d exceeds GPU cache 512 (lower O_int)\n", max_idx);
            return 1;
        }
    }

    build_init_table(h_INIT);
    unsigned long long h_hist[KI + 1];
    memset(h_hist, 0, sizeof(h_hist));
    unsigned int h_npass = 0;
    PassRec *h_passes = (PassRec *)malloc(MAX_PASSES * sizeof(PassRec));
    if (!h_passes) { fprintf(stderr, "OOM\n"); return 1; }

#ifdef __CUDACC__
    CUDA_CHECK(cudaMemcpyToSymbol(c_INIT, h_INIT, sizeof(h_INIT)));
    CUDA_CHECK(cudaMemcpyToSymbol(c_LEN, lens, KB * sizeof(uint8_t)));
    CUDA_CHECK(cudaMemcpyToSymbol(c_NSET, NSET_HOST, sizeof(NSET_HOST)));

    unsigned long long *d_hist = NULL;
    unsigned int *d_npass = NULL;
    PassRec *d_passes = NULL;
    CUDA_CHECK(cudaMalloc(&d_hist, (KI + 1) * sizeof(unsigned long long)));
    CUDA_CHECK(cudaMalloc(&d_npass, sizeof(unsigned int)));
    CUDA_CHECK(cudaMalloc(&d_passes, MAX_PASSES * sizeof(PassRec)));
    CUDA_CHECK(cudaMemset(d_hist, 0, (KI + 1) * sizeof(unsigned long long)));
    CUDA_CHECK(cudaMemset(d_npass, 0, sizeof(unsigned int)));

    switch (gen) {
    case GEN_PY27:   launch_for_gen<GEN_PY27>(lo, hi, mode, OI, OB, block_size, d_hist, d_npass, d_passes); break;
    case GEN_PY3U32: launch_for_gen<GEN_PY3U32>(lo, hi, mode, OI, OB, block_size, d_hist, d_npass, d_passes); break;
    case GEN_MTG53:  launch_for_gen<GEN_MTG53>(lo, hi, mode, OI, OB, block_size, d_hist, d_npass, d_passes); break;
    case GEN_MT32:   launch_for_gen<GEN_MT32>(lo, hi, mode, OI, OB, block_size, d_hist, d_npass, d_passes); break;
    case GEN_PHP5:   launch_for_gen<GEN_PHP5>(lo, hi, mode, OI, OB, block_size, d_hist, d_npass, d_passes); break;
    case GEN_D48:    launch_for_gen<GEN_D48>(lo, hi, mode, OI, OB, block_size, d_hist, d_npass, d_passes); break;
    case GEN_GLIBC:  launch_for_gen<GEN_GLIBC>(lo, hi, mode, OI, OB, block_size, d_hist, d_npass, d_passes); break;
    case GEN_BASH42: launch_for_gen<GEN_BASH42>(lo, hi, mode, OI, OB, block_size, d_hist, d_npass, d_passes); break;
    case GEN_BASH50: launch_for_gen<GEN_BASH50>(lo, hi, mode, OI, OB, block_size, d_hist, d_npass, d_passes); break;
    case GEN_MSVC:   launch_for_gen<GEN_MSVC>(lo, hi, mode, OI, OB, block_size, d_hist, d_npass, d_passes); break;
    case GEN_PY3RB:  launch_rej<GEN_PY3RB>(lo, hi, OB, block_size, d_hist, d_npass, d_passes); break;
    case GEN_NPRI:   launch_rej<GEN_NPRI>(lo, hi, OB, block_size, d_hist, d_npass, d_passes); break;
    }

    CUDA_CHECK(cudaMemcpy(h_hist, d_hist, sizeof(h_hist), cudaMemcpyDeviceToHost));
    CUDA_CHECK(cudaMemcpy(&h_npass, d_npass, sizeof(unsigned int), cudaMemcpyDeviceToHost));
    unsigned int to_copy = h_npass < MAX_PASSES ? h_npass : MAX_PASSES;
    if (to_copy > 0) CUDA_CHECK(cudaMemcpy(h_passes, d_passes, to_copy * sizeof(PassRec), cudaMemcpyDeviceToHost));
    cudaFree(d_hist);
    cudaFree(d_npass);
    cudaFree(d_passes);
#else
    uint64_t *cache = (uint64_t *)malloc(MAX_CACHE_CPU * sizeof(uint64_t));
    uint32_t *raw_cache = (uint32_t *)malloc(REJ_RAW_CACHE * sizeof(uint32_t));
    for (uint64_t s = lo; s < hi; s++) {
        int surv[16];
        PassRec lp[64];
        int pc = 0, max_sv = 0;
        if (is_rej) {
            if (gen == GEN_PY3RB) rej_bin_eval<GEN_PY3RB>(s, OB, h_INIT, lens, NSET_HOST, raw_cache, &max_sv, &pc, lp, 64);
            else rej_bin_eval<GEN_NPRI>(s, OB, h_INIT, lens, NSET_HOST, raw_cache, &max_sv, &pc, lp, 64);
            int slot = max_sv >> 2;
            if (slot > KI) slot = KI;
            h_hist[slot]++;
        } else {
            switch (gen) {
            case GEN_PY27:   interval_and_bin_eval<GEN_PY27>(s, mode, OI, OB, h_INIT, lens, NSET_HOST, cache, surv, &pc, lp, 64); break;
            case GEN_PY3U32: interval_and_bin_eval<GEN_PY3U32>(s, mode, OI, OB, h_INIT, lens, NSET_HOST, cache, surv, &pc, lp, 64); break;
            case GEN_MTG53:  interval_and_bin_eval<GEN_MTG53>(s, mode, OI, OB, h_INIT, lens, NSET_HOST, cache, surv, &pc, lp, 64); break;
            case GEN_MT32:   interval_and_bin_eval<GEN_MT32>(s, mode, OI, OB, h_INIT, lens, NSET_HOST, cache, surv, &pc, lp, 64); break;
            case GEN_PHP5:   interval_and_bin_eval<GEN_PHP5>(s, mode, OI, OB, h_INIT, lens, NSET_HOST, cache, surv, &pc, lp, 64); break;
            case GEN_D48:    interval_and_bin_eval<GEN_D48>(s, mode, OI, OB, h_INIT, lens, NSET_HOST, cache, surv, &pc, lp, 64); break;
            case GEN_GLIBC:  interval_and_bin_eval<GEN_GLIBC>(s, mode, OI, OB, h_INIT, lens, NSET_HOST, cache, surv, &pc, lp, 64); break;
            case GEN_BASH42: interval_and_bin_eval<GEN_BASH42>(s, mode, OI, OB, h_INIT, lens, NSET_HOST, cache, surv, &pc, lp, 64); break;
            case GEN_BASH50: interval_and_bin_eval<GEN_BASH50>(s, mode, OI, OB, h_INIT, lens, NSET_HOST, cache, surv, &pc, lp, 64); break;
            case GEN_MSVC:   interval_and_bin_eval<GEN_MSVC>(s, mode, OI, OB, h_INIT, lens, NSET_HOST, cache, surv, &pc, lp, 64); break;
            }
            for (int o = 0; o < OI; o++) h_hist[surv[o]]++;
        }
        for (int k = 0; k < pc; k++) {
            if (h_npass < MAX_PASSES) h_passes[h_npass] = lp[k];
            h_npass++;
        }
    }
    free(cache);
    free(raw_cache);
#endif

    unsigned int printed = h_npass < MAX_PASSES ? h_npass : MAX_PASSES;
    for (unsigned int i = 0; i < printed; i++) print_pass(gen, mode, &h_passes[i]);
    if (h_npass > MAX_PASSES) {
        fprintf(stderr, "WARNING: pass buffer overflow (%u > %u)\n", h_npass, MAX_PASSES);
    }

    uint64_t nseeds = hi - lo;
    unsigned long long ntest_i = is_rej ? 0ULL : (unsigned long long)nseeds * (unsigned long long)OI;
    unsigned long long ntest_b = is_rej
        ? (unsigned long long)nseeds * (unsigned long long)OB * (unsigned long long)N_NSET
        : ((mode == 0) ? (unsigned long long)nseeds * (unsigned long long)OB * (unsigned long long)(1 + GINT[gen]) * (unsigned long long)N_NSET : 0ULL);

    printf("SUMMARY gen=%s lo=%llu hi=%llu mode=%d OI=%d OB=%d interval_tests=%llu bin_tests=%llu passes=%u survive_hist=",
           GN[gen], (unsigned long long)lo, (unsigned long long)hi, mode, OI, OB,
           ntest_i, ntest_b, h_npass);
    for (int i = 0; i <= KI; i++) printf("%llu%s", h_hist[i], (i < KI) ? "," : "\n");
    free(h_passes);
    return 0;
}
