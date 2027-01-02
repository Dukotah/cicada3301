// Round 58 (C34) — Zero-MSVC NVRTC CUDA kernels for the Construction Axis at Scale.
// Exact GPU mirrors of challenges/examples/c34_unified_decoder.py for:
//   CONS_VPREFIX  (0): exact deterministic O(L) prefix-code decoder
//   CONS_VPRODUCT (1): multiplicative-feedback beam in F_29 (W=16)
//   CONS_VINTERVAL(2): 2-rune block joint integer-transport beam (W=16)
//   CONS_VNULL    (3): exact algebraic V-NULL jump DAG Viterbi (max_null_run=6, W=16)
//   CONS_VBACK    (4): exact one-backstep key-pointer beam (max_back=3, W=16)
//
// Scores every decoded plaintext across ALL 14 panel-R51-14 registers simultaneously (pmax14, arg14),
// plus R3 language-agnostic stats (ioc_n, min_distinct_32) on saved candidates & best hit.
// Self-contained NVRTC source (no host headers required).

typedef signed char int8_t;
typedef unsigned char uint8_t;
typedef short int16_t;
typedef unsigned short uint16_t;
typedef int int32_t;
typedef unsigned int uint32_t;
typedef long long int64_t;
typedef unsigned long long uint64_t;

#define NRUNE 29
#define NREG 14
#define LSCR 240
#define MAX_OUT 248
#define BW 16
#define MAX_NULL_RUN 6
#define MAX_BACK 3
#define MAX_CANDS 16384
#define HIST_BINS 300
#define HIST_LO (-5.0f)
#define HIST_STEP 0.10f
#define KEY_NEED 420
#define NCT_LP2 12956
#define STREAM_N 16800

// Constant memory (total < 40 KB)
__constant__ uint8_t  c_CT[NCT_LP2];
__constant__ float    c_MU[NREG];
__constant__ float    c_SD[NREG];
__constant__ int32_t  c_STARTS[64];
__constant__ int32_t  c_NSTARTS;
__constant__ uint8_t  c_INV29[29];
__constant__ uint8_t  c_MOD29[128]; // offset by +32: c_MOD29[x + 32] = ((x % 29) + 29) % 29
__constant__ float    c_LOG_NULL;
__constant__ float    c_LOG_SURV;
__constant__ float    c_LOG_BACK;
__constant__ float    c_LOG_NOBACK;
__constant__ float    c_LOG_REW;
__constant__ float    c_LOG_NOREW;

// Compact candidate record (32 bytes)
typedef struct {
    uint64_t trial_id;
    float    pmax14;
    float    ioc_n;
    int32_t  arg14;
    int32_t  min_d32;
    int32_t  out_len;
    int32_t  ptr_end;
} CandRec;

__device__ __forceinline__ int mod29(int x) {
    return (int)c_MOD29[x + 32];
}

__device__ __forceinline__ float lm_en(const float* __restrict__ lmt14, int a, int b, int c) {
    int ctx = (a * 29 + b) * 29 + c;
    return lmt14[ctx * 14]; // reg 0 = EN_MODERN
}

__device__ __forceinline__ uint64_t splitmix64(uint64_t* state) {
    uint64_t z = (*state += 0x9E3779B97F4A7C15ULL);
    z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ULL;
    z = (z ^ (z >> 27)) * 0x94D049BB133111EBULL;
    return z ^ (z >> 31);
}

// Compute exact R3 stats + pmax14 across all 14 registers of panel-R51-14
__device__ void score_plain14(
    const float* __restrict__ lmt14,
    const uint8_t* P,
    int plen,
    float* out_pmax,
    int* out_arg,
    float* out_ioc,
    int* out_min_d32
) {
    if (plen < 3) {
        *out_pmax = -99.0f;
        *out_arg = 0;
        *out_ioc = 0.0f;
        *out_min_d32 = 0;
        return;
    }
    float acc[14];
    #pragma unroll
    for (int r = 0; r < 14; ++r) acc[r] = 0.0f;
    int n_tri = plen - 2;
    int a = P[0], b = P[1];
    for (int i = 2; i < plen; ++i) {
        int c = P[i];
        int ctx = (a * 29 + b) * 29 + c;
        const float* row = lmt14 + ctx * 14;
        #pragma unroll
        for (int r = 0; r < 14; ++r) acc[r] += row[r];
        a = b;
        b = c;
    }
    float inv_n = 1.0f / (float)n_tri;
    float pmax = -1e30f;
    int arg = 0;
    #pragma unroll
    for (int r = 0; r < 14; ++r) {
        float z = (acc[r] * inv_n - c_MU[r]) / c_SD[r];
        if (z > pmax) { pmax = z; arg = r; }
    }
    *out_pmax = pmax;
    *out_arg = arg;

    // Fast IoC*N
    uint16_t cnt[29];
    #pragma unroll
    for (int i = 0; i < 29; ++i) cnt[i] = 0;
    for (int i = 0; i < plen; ++i) cnt[P[i]]++;
    int ss = 0;
    #pragma unroll
    for (int i = 0; i < 29; ++i) { int cc = cnt[i]; ss += cc * (cc - 1); }
    *out_ioc = 29.0f * (float)ss / (float)(plen * (plen - 1));

    // Min distinct symbols over 32-rune window (32-bit mask!)
    int min_d = 29;
    if (plen >= 32) {
        for (int i = 0; i <= plen - 32; ++i) {
            uint32_t mask = 0;
            for (int j = 0; j < 32; ++j) mask |= (1u << P[i + j]);
            int d = __popc(mask);
            if (d < min_d) min_d = d;
        }
    } else {
        uint32_t mask = 0;
        for (int j = 0; j < plen; ++j) mask |= (1u << P[j]);
        min_d = __popc(mask);
    }
    *out_min_d32 = min_d;
}

__device__ __forceinline__ void record_result(
    float pmax, int arg, float ioc, int min_d, int plen, int ptr_end,
    uint64_t trial_id, float save_thr,
    uint32_t* __restrict__ hist,
    CandRec* __restrict__ cands,
    uint32_t* __restrict__ n_cands,
    unsigned long long* __restrict__ best_packed
) {
    int bi = (int)((pmax - HIST_LO) / HIST_STEP);
    if (bi < 0) bi = 0;
    if (bi >= HIST_BINS) bi = HIST_BINS - 1;
    atomicAdd(&hist[bi], 1u);

    // Order-preserving float->uint32 for atomicMax
    uint32_t fb = __float_as_uint(pmax);
    uint32_t u = (fb & 0x80000000u) ? (~fb) : (fb ^ 0x80000000u);
    unsigned long long packed = (((unsigned long long)u) << 32) | ((unsigned long long)(trial_id & 0xFFFFFFFFULL));
    atomicMax(best_packed, packed);

    if (pmax >= save_thr) {
        uint32_t slot = atomicAdd(n_cands, 1u);
        if (slot < MAX_CANDS) {
            cands[slot].trial_id = trial_id;
            cands[slot].pmax14 = pmax;
            cands[slot].ioc_n = ioc;
            cands[slot].arg14 = arg;
            cands[slot].min_d32 = min_d;
            cands[slot].out_len = plen;
            cands[slot].ptr_end = ptr_end;
        }
    }
}

// ------------------------------------------------------------------ 0: V-PREFIX (exact O(L))
__device__ int dec_vprefix(const uint8_t* C, const uint8_t* K, int nK, int sign, int rmap, uint8_t* P, int* ptr_end) {
    int out_n = 0;
    int p0 = mod29((int)C[0] + sign * (int)K[0]);
    P[out_n++] = (uint8_t)(rmap ? (28 - p0) : p0);
    int j = 1;
    int ci = 1;
    while (ci < LSCR && out_n < MAX_OUT) {
        // Find next non-doublet delta
        int d = 0;
        while (ci < LSCR) {
            d = mod29((int)C[ci] - (int)C[ci - 1]);
            ci++;
            if (d != 0) break;
        }
        if (d == 0) break;
        if (j >= nK) break;
        int shift = (int)K[j++];
        // take28
        int t1 = -1;
        while (j < nK) {
            int kv = (int)K[j++];
            if (kv < 28) { t1 = kv; break; }
        }
        if (t1 < 0) break;
        int x = (d - 1 - t1) % 28;
        if (x < 0) x += 28;
        if (x == 27) {
            int d2 = 0;
            while (ci < LSCR) {
                d2 = mod29((int)C[ci] - (int)C[ci - 1]);
                ci++;
                if (d2 != 0) break;
            }
            if (d2 == 0) break;
            int t2 = -1;
            while (j < nK) {
                int kv = (int)K[j++];
                if (kv < 28) { t2 = kv; break; }
            }
            if (t2 < 0) break;
            int b2 = (d2 - 1 - t2) & 1;
            x += b2;
        }
        int p = mod29(x + sign * shift);
        P[out_n++] = (uint8_t)(rmap ? (28 - p) : p);
    }
    *ptr_end = j;
    return out_n;
}

// ------------------------------------------------------------------ 1: V-PRODUCT (beam BW=16)
__device__ int dec_vproduct(
    const float* __restrict__ lmt14,
    const uint8_t* C, const uint8_t* K, int sign, int rmap,
    uint8_t* P, int* ptr_end,
    uint16_t* __restrict__ hist_bt // size LSCR * BW per thread
) {
    int x0 = (int)C[0];
    int p0_raw = mod29(x0 + sign * (int)K[0]);
    int p0 = rmap ? (28 - p0_raw) : p0_raw;

    uint32_t st_cur[BW];
    float sc_cur[BW];
    int nb = 1;
    st_cur[0] = (uint32_t)x0 | (0u << 5) | ((uint32_t)p0 << 10);
    sc_cur[0] = 0.0f;
    hist_bt[0] = (uint16_t)p0;

    for (int i = 1; i < LSCR; ++i) {
        int d = mod29((int)C[i] - (int)C[i - 1]);
        int ki = (int)K[i];
        uint32_t cand_st[BW * 2];
        float cand_sc[BW * 2];
        uint16_t cand_bt[BW * 2];
        int nc = 0;

        for (int b = 0; b < nb; ++b) {
            uint32_t st = st_cur[b];
            int px = (int)(st & 31u);
            int a = (int)((st >> 5) & 31u);
            int bb = (int)((st >> 10) & 31u);
            float sc = sc_cur[b];

            int u = px ? px : 1;
            int x1 = (d * (int)c_INV29[u]) % 29;
            int p1_raw = mod29(x1 + sign * ki);
            int p1 = rmap ? (28 - p1_raw) : p1_raw;
            float lp1 = (i == 1) ? 0.0f : lm_en(lmt14, a, bb, p1);
            float s1 = sc + c_LOG_NOREW + lp1;
            uint32_t nst1 = (uint32_t)x1 | ((uint32_t)bb << 5) | ((uint32_t)p1 << 10);

            // Dedupe inline
            int dup = -1;
            for (int q = 0; q < nc; ++q) { if (cand_st[q] == nst1) { dup = q; break; } }
            if (dup >= 0) {
                if (s1 > cand_sc[dup]) { cand_sc[dup] = s1; cand_bt[dup] = (uint16_t)((b << 5) | p1); }
            } else {
                cand_st[nc] = nst1; cand_sc[nc] = s1; cand_bt[nc] = (uint16_t)((b << 5) | p1); nc++;
            }

            if (d != 0 && x1 != 0) {
                int pr_raw = mod29(sign * ki);
                int pr = rmap ? (28 - pr_raw) : pr_raw;
                float lpr = (i == 1) ? 0.0f : lm_en(lmt14, a, bb, pr);
                float sr = sc + c_LOG_REW + lpr;
                uint32_t nstr = 0u | ((uint32_t)bb << 5) | ((uint32_t)pr << 10);
                dup = -1;
                for (int q = 0; q < nc; ++q) { if (cand_st[q] == nstr) { dup = q; break; } }
                if (dup >= 0) {
                    if (sr > cand_sc[dup]) { cand_sc[dup] = sr; cand_bt[dup] = (uint16_t)((b << 5) | pr); }
                } else {
                    cand_st[nc] = nstr; cand_sc[nc] = sr; cand_bt[nc] = (uint16_t)((b << 5) | pr); nc++;
                }
            }
        }
        // Top-BW selection
        int keep = (nc < BW) ? nc : BW;
        for (int k = 0; k < keep; ++k) {
            int best = k;
            float bsc = cand_sc[k];
            for (int q = k + 1; q < nc; ++q) {
                if (cand_sc[q] > bsc) { bsc = cand_sc[q]; best = q; }
            }
            if (best != k) {
                uint32_t ts = cand_st[k]; cand_st[k] = cand_st[best]; cand_st[best] = ts;
                float tf = cand_sc[k]; cand_sc[k] = cand_sc[best]; cand_sc[best] = tf;
                uint16_t tb = cand_bt[k]; cand_bt[k] = cand_bt[best]; cand_bt[best] = tb;
            }
            st_cur[k] = cand_st[k];
            sc_cur[k] = cand_sc[k];
            hist_bt[i * BW + k] = cand_bt[k];
        }
        nb = keep;
    }

    int slot = 0;
    for (int i = LSCR - 1; i >= 1; --i) {
        uint16_t h = hist_bt[i * BW + slot];
        P[i] = (uint8_t)(h & 31u);
        slot = (int)(h >> 5);
    }
    P[0] = (uint8_t)p0;
    *ptr_end = LSCR;
    return LSCR;
}

// ------------------------------------------------------------------ 2: V-INTERVAL (2-rune block beam BW=16)
__device__ int dec_vinterval(
    const float* __restrict__ lmt14,
    const uint8_t* C, const uint8_t* K, int sign, int rmap,
    uint8_t* P, int* ptr_end,
    uint16_t* __restrict__ hist_bt // size LSCR * BW per thread (stores (parent<<10)|(p1<<5)|p0 per block!)
) {
    int p0_raw = mod29((int)C[0] + sign * (int)K[0]);
    int p0 = rmap ? (28 - p0_raw) : p0_raw;
    P[0] = (uint8_t)p0;

    uint16_t st_cur[BW];
    float sc_cur[BW];
    int nb = 1;
    st_cur[0] = (uint16_t)((0u << 5) | (uint32_t)p0);
    sc_cur[0] = 0.0f;

    int blk = 0;
    for (int i = 1; i < LSCR; i += 2, ++blk) {
        int b_len = (LSCR - i >= 2) ? 2 : 1;
        int m = 1, y = 0;
        for (int j = 0; j < b_len; ++j) {
            int d = mod29((int)C[i + j] - (int)C[i + j - 1]);
            if (d) { m *= 28; y = y * 28 + d - 1; }
        }
        int nval = (b_len == 2) ? 841 : 29;
        int lo_num = nval * y - m + 1;
        int lo = (lo_num <= 0) ? 0 : ((lo_num + m - 1) / m);
        int hi = (nval * y + nval - 1) / m;
        if (hi >= nval) hi = nval - 1;
        int span = hi - lo + 1;
        int step = (span <= 64) ? 1 : (span / 64);
        if (step < 1) step = 1;

        uint8_t cp0[66], cp1[66];
        int nc_in = 0;
        int ki0 = (int)K[i], ki1 = (b_len == 2) ? (int)K[i + 1] : 0;
        for (int x = lo; x <= hi && nc_in < 65; x += step) {
            int d0 = x % 29;
            int r0 = mod29(d0 + sign * ki0);
            cp0[nc_in] = (uint8_t)(rmap ? (28 - r0) : r0);
            if (b_len == 2) {
                int d1 = x / 29;
                int r1 = mod29(d1 + sign * ki1);
                cp1[nc_in] = (uint8_t)(rmap ? (28 - r1) : r1);
            } else {
                cp1[nc_in] = 0;
            }
            nc_in++;
        }

        // Maintain top-BW sorted insertion buffer directly to avoid large candidate array!
        uint16_t top_st[BW];
        float top_sc[BW];
        uint16_t top_bt[BW];
        int ntop = 0;

        for (int bi = 0; bi < nb; ++bi) {
            int a = (int)((st_cur[bi] >> 5) & 31u);
            int bb = (int)(st_cur[bi] & 31u);
            float sc0 = sc_cur[bi];
            for (int ci = 0; ci < nc_in; ++ci) {
                int q0 = cp0[ci];
                int q1 = cp1[ci];
                float s2 = sc0;
                uint16_t nst;
                if (b_len == 2) {
                    if (i >= 2) s2 += lm_en(lmt14, a, bb, q0);
                    s2 += lm_en(lmt14, bb, q0, q1);
                    nst = (uint16_t)((q0 << 5) | q1);
                } else {
                    if (i >= 2) s2 += lm_en(lmt14, a, bb, q0);
                    nst = (uint16_t)((bb << 5) | q0);
                }
                // Check dedupe in top buffer
                int found = -1;
                for (int q = 0; q < ntop; ++q) { if (top_st[q] == nst) { found = q; break; } }
                if (found >= 0) {
                    if (s2 > top_sc[found]) {
                        top_sc[found] = s2;
                        top_bt[found] = (uint16_t)((bi << 10) | (q1 << 5) | q0);
                    }
                    continue;
                }
                if (ntop < BW) {
                    top_st[ntop] = nst;
                    top_sc[ntop] = s2;
                    top_bt[ntop] = (uint16_t)((bi << 10) | (q1 << 5) | q0);
                    ntop++;
                } else {
                    // Replace worst
                    int wi = 0;
                    float ws = top_sc[0];
                    for (int q = 1; q < BW; ++q) { if (top_sc[q] < ws) { ws = top_sc[q]; wi = q; } }
                    if (s2 > ws) {
                        top_st[wi] = nst;
                        top_sc[wi] = s2;
                        top_bt[wi] = (uint16_t)((bi << 10) | (q1 << 5) | q0);
                    }
                }
            }
        }
        for (int q = 0; q < ntop; ++q) {
            st_cur[q] = top_st[q];
            sc_cur[q] = top_sc[q];
            hist_bt[blk * BW + q] = top_bt[q];
        }
        nb = ntop;
    }

    int slot = 0;
    float best_s = sc_cur[0];
    for (int q = 1; q < nb; ++q) { if (sc_cur[q] > best_s) { best_s = sc_cur[q]; slot = q; } }
    int nblk = blk;
    for (int bk = nblk - 1; bk >= 0; --bk) {
        int i = 1 + 2 * bk;
        uint16_t h = hist_bt[bk * BW + slot];
        P[i] = (uint8_t)(h & 31u);
        if (i + 1 < LSCR) P[i + 1] = (uint8_t)((h >> 5) & 31u);
        slot = (int)(h >> 10);
    }
    *ptr_end = LSCR;
    return LSCR;
}

// ------------------------------------------------------------------ 3: V-NULL (exact jump DAG Viterbi, BW=16)
__device__ int dec_vnull(
    const float* __restrict__ lmt14,
    const uint8_t* C, const uint8_t* K, int sign, int rmap,
    uint8_t* P, int* ptr_end,
    uint16_t* __restrict__ hist_bt // LSCR * BW per thread: (r<<4)|parent_slot
) {
    uint8_t p_raw[LSCR];
    uint8_t p_sc[LSCR];
    for (int i = 0; i < LSCR; ++i) {
        int pr = mod29((int)C[i] + sign * (int)K[i]);
        p_raw[i] = (uint8_t)pr;
        p_sc[i] = (uint8_t)(rmap ? (28 - pr) : pr);
    }

    // Ring buffer of 8 slots (k & 7)
    uint16_t rb_st[8][BW];
    float rb_sc[8][BW];
    int rb_nb[8];
    for (int i = 0; i < 8; ++i) rb_nb[i] = 0;

    rb_st[0][0] = (uint16_t)((0u << 5) | (uint32_t)p_sc[0]);
    rb_sc[0][0] = 0.0f;
    rb_nb[0] = 1;
    hist_bt[0] = 0;

    for (int k = 1; k < LSCR; ++k) {
        int prk = (int)p_raw[k];
        int psk = (int)p_sc[k];
        int max_r = (k < MAX_NULL_RUN) ? k : MAX_NULL_RUN;
        int ok_r = 0;
        for (int r = 1; r <= max_r; ++r) {
            int m = k - r;
            if (m >= 1 && C[m] != C[m - 1] && mod29(prk - sign * (int)K[m]) == (int)C[m - 1]) {
                ok_r = r;
            } else {
                break;
            }
        }
        uint16_t top_st[BW];
        float top_sc[BW];
        uint16_t top_bt[BW];
        int ntop = 0;
        for (int r = 0; r <= ok_r; ++r) {
            int pk = k - 1 - r;
            if (pk < 0) continue;
            int rslot = pk & 7;
            int pnb = rb_nb[rslot];
            float pen = c_LOG_SURV + (float)r * c_LOG_NULL;
            for (int bi = 0; bi < pnb; ++bi) {
                int a = (int)((rb_st[rslot][bi] >> 5) & 31u);
                int bb = (int)(rb_st[rslot][bi] & 31u);
                float s2 = rb_sc[rslot][bi] + pen + ((pk == 0) ? 0.0f : lm_en(lmt14, a, bb, psk));
                uint16_t nst = (uint16_t)((bb << 5) | psk);
                uint16_t bt = (uint16_t)((r << 4) | bi);
                int found = -1;
                for (int q = 0; q < ntop; ++q) { if (top_st[q] == nst) { found = q; break; } }
                if (found >= 0) {
                    if (s2 > top_sc[found]) { top_sc[found] = s2; top_bt[found] = bt; }
                    continue;
                }
                if (ntop < BW) {
                    top_st[ntop] = nst; top_sc[ntop] = s2; top_bt[ntop] = bt; ntop++;
                } else {
                    int wi = 0; float ws = top_sc[0];
                    for (int q = 1; q < BW; ++q) { if (top_sc[q] < ws) { ws = top_sc[q]; wi = q; } }
                    if (s2 > ws) { top_st[wi] = nst; top_sc[wi] = s2; top_bt[wi] = bt; }
                }
            }
        }
        int cur = k & 7;
        rb_nb[cur] = ntop;
        for (int q = 0; q < ntop; ++q) {
            rb_st[cur][q] = top_st[q];
            rb_sc[cur][q] = top_sc[q];
            hist_bt[k * BW + q] = top_bt[q];
        }
    }

    // Best ending allowing trailing null run
    float best_s = -1e30f;
    int best_k = LSCR - 1, best_slot = 0;
    for (int r = 0; r <= MAX_NULL_RUN && r < LSCR; ++r) {
        int ek = LSCR - 1 - r;
        int es = ek & 7;
        float pen = (float)r * c_LOG_NULL;
        for (int q = 0; q < rb_nb[es]; ++q) {
            float sc = rb_sc[es][q] + pen;
            if (sc > best_s) { best_s = sc; best_k = ek; best_slot = q; }
        }
    }
    uint8_t rev[LSCR];
    int rn = 0;
    int ck = best_k, cs = best_slot;
    while (ck >= 0 && rn < LSCR) {
        rev[rn++] = p_sc[ck];
        if (ck == 0) break;
        uint16_t h = hist_bt[ck * BW + cs];
        int r = (int)(h >> 4);
        cs = (int)(h & 15u);
        ck = ck - 1 - r;
    }
    for (int i = 0; i < rn; ++i) P[i] = rev[rn - 1 - i];
    *ptr_end = LSCR;
    return rn;
}

// ------------------------------------------------------------------ 4: V-BACK (one-backstep beam, BW=16)
__device__ int dec_vback(
    const float* __restrict__ lmt14,
    const uint8_t* C, const uint8_t* K, int sign, int rmap,
    uint8_t* P, int* ptr_end,
    uint16_t* __restrict__ hist_bt // LSCR * BW per thread: (parent<<5)|p_emit
) {
    int p0_raw = mod29((int)C[0] + sign * (int)K[0]);
    int p0 = rmap ? (28 - p0_raw) : p0_raw;

    // Pack state: j_ptr (10 bits, 0..511) | ctx_a (5 bits) | ctx_b (5 bits)
    uint32_t st_cur[BW];
    float sc_cur[BW];
    int nb = 1;
    st_cur[0] = (1u << 10) | (0u << 5) | (uint32_t)p0;
    sc_cur[0] = 0.0f;
    hist_bt[0] = (uint16_t)p0;

    for (int i = 1; i < LSCR; ++i) {
        int ci = (int)C[i], cp = (int)C[i - 1];
        int diff = (ci != cp);
        uint32_t top_st[BW];
        float top_sc[BW];
        uint16_t top_bt[BW];
        int ntop = 0;

        for (int bi = 0; bi < nb; ++bi) {
            uint32_t st = st_cur[bi];
            int j = (int)(st >> 10);
            int a = (int)((st >> 5) & 31u);
            int bb = (int)(st & 31u);
            float sc0 = sc_cur[bi];
            if (j >= KEY_NEED) continue;

            // m = 0: accept at j
            int p_raw = mod29(ci + sign * (int)K[j]);
            int p_sc = rmap ? (28 - p_raw) : p_raw;
            float s0 = sc0 + ((i == 1) ? 0.0f : lm_en(lmt14, a, bb, p_sc)) + (diff ? c_LOG_NOBACK : 0.0f);
            uint32_t nst0 = ((uint32_t)(j + 1) << 10) | ((uint32_t)bb << 5) | (uint32_t)p_sc;
            uint16_t bt0 = (uint16_t)((bi << 5) | p_sc);
            int found = -1;
            for (int q = 0; q < ntop; ++q) { if (top_st[q] == nst0) { found = q; break; } }
            if (found >= 0) {
                if (s0 > top_sc[found]) { top_sc[found] = s0; top_bt[found] = bt0; }
            } else if (ntop < BW) {
                top_st[ntop] = nst0; top_sc[ntop] = s0; top_bt[ntop] = bt0; ntop++;
            } else {
                int wi = 0; float ws = top_sc[0];
                for (int q = 1; q < BW; ++q) { if (top_sc[q] < ws) { ws = top_sc[q]; wi = q; } }
                if (s0 > ws) { top_st[wi] = nst0; top_sc[wi] = s0; top_bt[wi] = bt0; }
            }

            // m = 1..MAX_BACK
            if (diff) {
                int max_m = (j < MAX_BACK) ? j : MAX_BACK;
                for (int m = 1; m <= max_m; ++m) {
                    int jp = j - m;
                    int pt_raw = mod29(ci + sign * (int)K[jp]);
                    int ok = 1;
                    for (int t = jp + 1; t <= j; ++t) {
                        if (mod29(pt_raw - sign * (int)K[t]) != cp) { ok = 0; break; }
                    }
                    if (!ok) continue;
                    int pt_sc = rmap ? (28 - pt_raw) : pt_raw;
                    float sm = sc0 + ((i == 1) ? 0.0f : lm_en(lmt14, a, bb, pt_sc)) + (float)m * c_LOG_BACK + c_LOG_NOBACK;
                    uint32_t nstm = ((uint32_t)(jp + 1) << 10) | ((uint32_t)bb << 5) | (uint32_t)pt_sc;
                    uint16_t btm = (uint16_t)((bi << 5) | pt_sc);
                    found = -1;
                    for (int q = 0; q < ntop; ++q) { if (top_st[q] == nstm) { found = q; break; } }
                    if (found >= 0) {
                        if (sm > top_sc[found]) { top_sc[found] = sm; top_bt[found] = btm; }
                    } else if (ntop < BW) {
                        top_st[ntop] = nstm; top_sc[ntop] = sm; top_bt[ntop] = btm; ntop++;
                    } else {
                        int wi = 0; float ws = top_sc[0];
                        for (int q = 1; q < BW; ++q) { if (top_sc[q] < ws) { ws = top_sc[q]; wi = q; } }
                        if (sm > ws) { top_st[wi] = nstm; top_sc[wi] = sm; top_bt[wi] = btm; }
                    }
                }
            }
        }
        if (ntop == 0) { P[0] = (uint8_t)p0; *ptr_end = 1; return 1; }
        nb = ntop;
        for (int q = 0; q < nb; ++q) {
            st_cur[q] = top_st[q];
            sc_cur[q] = top_sc[q];
            hist_bt[i * BW + q] = top_bt[q];
        }
    }
    int slot = 0;
    float best_s = sc_cur[0];
    for (int q = 1; q < nb; ++q) { if (sc_cur[q] > best_s) { best_s = sc_cur[q]; slot = q; } }
    *ptr_end = (int)(st_cur[slot] >> 10);
    for (int i = LSCR - 1; i >= 1; --i) {
        uint16_t h = hist_bt[i * BW + slot];
        P[i] = (uint8_t)(h & 31u);
        slot = (int)(h >> 5);
    }
    P[0] = (uint8_t)p0;
    return LSCR;
}

__device__ __forceinline__ int run_decoder(
    int cons,
    const float* __restrict__ lmt14,
    const uint8_t* C, const uint8_t* K, int nK, int sign, int rmap,
    uint8_t* P, int* ptr_end, uint16_t* bt_row
) {
    if (cons == 0) return dec_vprefix(C, K, nK, sign, rmap, P, ptr_end);
    if (cons == 1) return dec_vproduct(lmt14, C, K, sign, rmap, P, ptr_end, bt_row);
    if (cons == 2) return dec_vinterval(lmt14, C, K, sign, rmap, P, ptr_end, bt_row);
    if (cons == 3) return dec_vnull(lmt14, C, K, sign, rmap, P, ptr_end, bt_row);
    if (cons == 4) return dec_vback(lmt14, C, K, sign, rmap, P, ptr_end, bt_row);
    return 0;
}

// ------------------------------------------------------------------ Kernel A: K4 Matched Random-Key Null
extern "C" __global__ void k_null(
    int cons,
    uint64_t seed_base,
    uint64_t n_trials,
    uint64_t trial_offset,
    const float* __restrict__ lmt14,
    uint16_t* __restrict__ scratch_bt,
    float save_thr,
    uint32_t* __restrict__ hist,
    CandRec* __restrict__ cands,
    uint32_t* __restrict__ n_cands,
    unsigned long long* __restrict__ best_packed
) {
    uint64_t tid = (uint64_t)blockIdx.x * blockDim.x + threadIdx.x;
    if (tid >= n_trials) return;
    uint64_t gid = trial_offset + tid;
    uint64_t rng = seed_base ^ (gid * 0x9E3779B97F4A7C15ULL);
    int si = (int)(splitmix64(&rng) % (uint64_t)c_NSTARTS);
    int st = c_STARTS[si];
    int sign = (splitmix64(&rng) & 1ULL) ? 1 : -1;
    int rmap = (int)(splitmix64(&rng) & 1ULL);

    uint8_t K[KEY_NEED];
    for (int i = 0; i < KEY_NEED; ++i) {
        K[i] = (uint8_t)(splitmix64(&rng) % 29ULL);
    }
    uint8_t P[MAX_OUT];
    int ptr_end = 0;
    uint16_t* bt_row = scratch_bt ? (scratch_bt + tid * (LSCR * BW)) : nullptr;
    int plen = run_decoder(cons, lmt14, c_CT + st, K, KEY_NEED, sign, rmap, P, &ptr_end, bt_row);
    float pmax = -99.0f, ioc = 0.0f;
    int arg = 0, min_d = 0;
    score_plain14(lmt14, P, plen, &pmax, &arg, &ioc, &min_d);
    record_result(pmax, arg, ioc, min_d, plen, ptr_end, gid, save_thr, hist, cands, n_cands, best_packed);
}

// ------------------------------------------------------------------ Kernel B: F1 Numeric Streams (chunked over stream*pair*sign*rmap)
extern "C" __global__ void k_f1(
    int cons,
    const uint8_t* __restrict__ streams, // [n_streams, STREAM_N]
    const int32_t* __restrict__ pair_st, // [n_pairs]
    const int32_t* __restrict__ pair_off,// [n_pairs]
    int32_t n_pairs,
    uint64_t start_idx,
    uint64_t count,
    const float* __restrict__ lmt14,
    uint16_t* __restrict__ scratch_bt,
    float save_thr,
    uint32_t* __restrict__ hist,
    CandRec* __restrict__ cands,
    uint32_t* __restrict__ n_cands,
    unsigned long long* __restrict__ best_packed
) {
    uint64_t tid = (uint64_t)blockIdx.x * blockDim.x + threadIdx.x;
    if (tid >= count) return;
    uint64_t gid = start_idx + tid;
    uint64_t rem = gid;
    int rmap = (int)(rem & 1ULL); rem >>= 1;
    int sign = (rem & 1ULL) ? 1 : -1; rem >>= 1;
    int pidx = (int)(rem % (uint64_t)n_pairs);
    int sid = (int)(rem / (uint64_t)n_pairs);

    int st = pair_st[pidx];
    int off = pair_off[pidx];
    const uint8_t* K = streams + (size_t)sid * STREAM_N + off;
    uint8_t P[MAX_OUT];
    int ptr_end = 0;
    uint16_t* bt_row = scratch_bt ? (scratch_bt + tid * (LSCR * BW)) : nullptr;
    int plen = run_decoder(cons, lmt14, c_CT + st, K, KEY_NEED, sign, rmap, P, &ptr_end, bt_row);
    float pmax = -99.0f, ioc = 0.0f;
    int arg = 0, min_d = 0;
    score_plain14(lmt14, P, plen, &pmax, &arg, &ioc, &min_d);
    record_result(pmax, arg, ioc, min_d, plen, ptr_end, gid, save_thr, hist, cands, n_cands, best_packed);
}

// ------------------------------------------------------------------ Kernel C: F2 Word Keys / Shifts
extern "C" __global__ void k_f2(
    int cons,
    const uint8_t* __restrict__ word_keys, // flat buffer [sum periods], periodic wrap
    const int32_t* __restrict__ w_base,    // [n_words]
    const int32_t* __restrict__ w_per,     // [n_words]
    const int32_t* __restrict__ task_w,    // [n_tasks]
    const int32_t* __restrict__ task_off,  // [n_tasks]
    int32_t n_tasks,
    uint64_t start_idx,
    uint64_t count,
    const float* __restrict__ lmt14,
    uint16_t* __restrict__ scratch_bt,
    float save_thr,
    uint32_t* __restrict__ hist,
    CandRec* __restrict__ cands,
    uint32_t* __restrict__ n_cands,
    unsigned long long* __restrict__ best_packed
) {
    uint64_t tid = (uint64_t)blockIdx.x * blockDim.x + threadIdx.x;
    if (tid >= count) return;
    uint64_t gid = start_idx + tid;
    uint64_t rem = gid;
    int rmap = (int)(rem & 1ULL); rem >>= 1;
    int sign = (rem & 1ULL) ? 1 : -1; rem >>= 1;
    int si = (int)(rem % (uint64_t)c_NSTARTS);
    int tk = (int)(rem / (uint64_t)c_NSTARTS);

    int wid = task_w[tk];
    int off = task_off[tk];
    int base = w_base[wid];
    int per = w_per[wid];
    uint8_t K[KEY_NEED];
    for (int i = 0; i < KEY_NEED; ++i) K[i] = word_keys[base + ((off + i) % per)];

    int st = c_STARTS[si];
    uint8_t P[MAX_OUT];
    int ptr_end = 0;
    uint16_t* bt_row = scratch_bt ? (scratch_bt + tid * (LSCR * BW)) : nullptr;
    int plen = run_decoder(cons, lmt14, c_CT + st, K, KEY_NEED, sign, rmap, P, &ptr_end, bt_row);
    float pmax = -99.0f, ioc = 0.0f;
    int arg = 0, min_d = 0;
    score_plain14(lmt14, P, plen, &pmax, &arg, &ioc, &min_d);
    record_result(pmax, arg, ioc, min_d, plen, ptr_end, gid, save_thr, hist, cands, n_cands, best_packed);
}

// ------------------------------------------------------------------ Kernel D: F3 Hashed Phrases (1 cell = 14096 keys x n_sect x 2 signs)
extern "C" __global__ void k_f3(
    int cons,
    const uint8_t* __restrict__ keys, // [n_keys, 600]
    int32_t n_keys,
    const int32_t* __restrict__ sect_sts,
    int32_t n_sect,
    uint64_t start_idx,
    uint64_t count,
    const float* __restrict__ lmt14,
    uint16_t* __restrict__ scratch_bt,
    float save_thr,
    uint32_t* __restrict__ hist,
    CandRec* __restrict__ cands,
    uint32_t* __restrict__ n_cands,
    unsigned long long* __restrict__ best_packed
) {
    uint64_t tid = (uint64_t)blockIdx.x * blockDim.x + threadIdx.x;
    if (tid >= count) return;
    uint64_t gid = start_idx + tid;
    uint64_t rem = gid;
    int sign = (rem & 1ULL) ? 1 : -1; rem >>= 1;
    int si = (int)(rem % (uint64_t)n_sect);
    int kid = (int)(rem / (uint64_t)n_sect);

    int st = sect_sts[si];
    const uint8_t* K = keys + (size_t)kid * 600;
    uint8_t P[MAX_OUT];
    int ptr_end = 0;
    uint16_t* bt_row = scratch_bt ? (scratch_bt + tid * (LSCR * BW)) : nullptr;
    int plen = run_decoder(cons, lmt14, c_CT + st, K, KEY_NEED, sign, 0, P, &ptr_end, bt_row);
    float pmax = -99.0f, ioc = 0.0f;
    int arg = 0, min_d = 0;
    score_plain14(lmt14, P, plen, &pmax, &arg, &ioc, &min_d);
    record_result(pmax, arg, ioc, min_d, plen, ptr_end, gid, save_thr, hist, cands, n_cands, best_packed);
}

// ------------------------------------------------------------------ Kernel E: Parity Check (explicit batch of (C, K, sign, rmap))
extern "C" __global__ void k_parity(
    int cons,
    const uint8_t* __restrict__ cts,   // [n, LSCR]
    const uint8_t* __restrict__ keys,  // [n, KEY_NEED]
    const int32_t* __restrict__ signs, // [n]
    const int32_t* __restrict__ rmaps, // [n]
    int32_t n,
    const float* __restrict__ lmt14,
    uint16_t* __restrict__ scratch_bt,
    float* __restrict__ out_pmax,
    int32_t* __restrict__ out_arg,
    float* __restrict__ out_ioc,
    int32_t* __restrict__ out_min_d32,
    int32_t* __restrict__ out_len,
    uint8_t* __restrict__ out_plain    // [n, MAX_OUT]
) {
    int tid = (int)(blockIdx.x * blockDim.x + threadIdx.x);
    if (tid >= n) return;
    uint8_t P[MAX_OUT];
    int ptr_end = 0;
    uint16_t* bt_row = scratch_bt ? (scratch_bt + (size_t)tid * (LSCR * BW)) : nullptr;
    int plen = run_decoder(cons, lmt14, cts + (size_t)tid * LSCR, keys + (size_t)tid * KEY_NEED,
                           KEY_NEED, signs[tid], rmaps[tid], P, &ptr_end, bt_row);
    float pmax = -99.0f, ioc = 0.0f;
    int arg = 0, min_d = 0;
    score_plain14(lmt14, P, plen, &pmax, &arg, &ioc, &min_d);
    out_pmax[tid] = pmax;
    out_arg[tid] = arg;
    out_ioc[tid] = ioc;
    out_min_d32[tid] = min_d;
    out_len[tid] = plen;
    uint8_t* dst = out_plain + (size_t)tid * MAX_OUT;
    for (int i = 0; i < MAX_OUT; ++i) dst[i] = (i < plen) ? P[i] : 255;
}
