// C24 Tier 2 (java.util.Random, crib-free) Hidden-Number Lattice CUDA Kernel (Zero-MSVC NVRTC)
// Checks (pos, crib) pairs across all L in [0, 2^17) in registers with delta-wrap fp32 Babai rounding
// and exact mod-2^31 uint32 lattice-vector verification with early exit on coordinate 0.

typedef unsigned char uint8_t;
typedef unsigned int uint32_t;
typedef int int32_t;

#define N_DIM 12
#define L_COUNT 131072
#define M31_MASK 0x7FFFFFFFu
#define M31_HALF 0x40000000u
#define HALF_BOUND 18512790  // (2^31 / 58) + 1 = 37025581/2? Wait: (1<<31)//58 = 37025580, +1 = 37025581!
#define HALF_TOL 37025581
#define TILE_Q 64

__constant__ uint8_t  c_CT[4096];
__constant__ uint32_t c_U29K[29];
__constant__ float    c_Rinv[N_DIM][N_DIM];
__constant__ float    c_M31_Rinv[N_DIM][N_DIM];
__constant__ uint32_t c_Ri[N_DIM][N_DIM];

// SoA layout: [N_DIM][L_COUNT]
// T0[t * L_COUNT + L], BC[j * L_COUNT + L]
// Hit record: { uint32_t pos; uint32_t crib_idx; uint32_t L; uint32_t x0; }
struct HitRec {
    uint32_t pos;
    uint32_t crib_idx;
    uint32_t L;
    uint32_t x0;
};

extern "C" __global__ void k_t2_sweep(
    const uint32_t* __restrict__ T0,
    const float*    __restrict__ BC,
    const uint8_t*  __restrict__ cribs,     // [n_cribs * N_DIM]
    int n_cribs,
    int pos_start,
    int pos_count,
    int crib_start,
    int crib_count,
    int n_ct,
    uint32_t* __restrict__ d_nhits,
    HitRec*   __restrict__ d_hits,
    uint32_t max_hits
) {
    uint32_t L = blockIdx.x * blockDim.x + threadIdx.x;
    if (L >= L_COUNT) return;

    // Load this thread's L-specific arrays into registers ONCE for the entire batch
    uint32_t t0[N_DIM];
    float bc[N_DIM];
    #pragma unroll
    for (int t = 0; t < N_DIM; ++t) {
        t0[t] = T0[t * L_COUNT + L];
    }
    #pragma unroll
    for (int j = 0; j < N_DIM; ++j) {
        bc[j] = BC[j * L_COUNT + L];
    }

    __shared__ uint32_t s_ck[TILE_Q][N_DIM];
    __shared__ float    s_ckR[TILE_Q][N_DIM];
    __shared__ uint32_t s_pos[TILE_Q];
    __shared__ uint32_t s_cidx[TILE_Q];

    int total_q = pos_count * crib_count;
    for (int q_base = 0; q_base < total_q; q_base += TILE_Q) {
        int q_tile = total_q - q_base;
        if (q_tile > TILE_Q) q_tile = TILE_Q;

        // Cooperatively populate tile of (pos, crib) -> ck, ckR
        if (threadIdx.x < (uint32_t)q_tile) {
            int qi = q_base + (int)threadIdx.x;
            int p_off = qi / crib_count;
            int c_off = qi % crib_count;
            int pos = pos_start + p_off;
            int cidx = crib_start + c_off;
            s_pos[threadIdx.x] = (uint32_t)pos;
            s_cidx[threadIdx.x] = (uint32_t)cidx;

            float cr[N_DIM];
            #pragma unroll
            for (int j = 0; j < N_DIM; ++j) cr[j] = 0.0f;

            const uint8_t* p_crib = cribs + cidx * N_DIM;
            #pragma unroll
            for (int t = 0; t < N_DIM; ++t) {
                int ct_val = (int)c_CT[pos + t];
                int pr_val = (int)p_crib[t];
                int k = ct_val - pr_val;
                if (k < 0) k += 29;
                uint32_t ck = c_U29K[k];
                s_ck[threadIdx.x][t] = ck;
                float ckf = (float)ck;
                #pragma unroll
                for (int j = 0; j < N_DIM; ++j) {
                    cr[j] += ckf * c_Rinv[t][j];
                }
            }
            #pragma unroll
            for (int j = 0; j < N_DIM; ++j) {
                s_ckR[threadIdx.x][j] = cr[j];
            }
        }
        __syncthreads();

        for (int q = 0; q < q_tile; ++q) {
            float acc[N_DIM];
            #pragma unroll
            for (int j = 0; j < N_DIM; ++j) {
                acc[j] = bc[j] + s_ckR[q][j];
            }

            uint32_t tgt[N_DIM];
            #pragma unroll
            for (int t = 0; t < N_DIM; ++t) {
                uint32_t s = t0[t] + s_ck[q][t];
                float w = (s >= 0x80000000u) ? 1.0f : 0.0f;
                tgt[t] = s & M31_MASK;
                #pragma unroll
                for (int j = 0; j < N_DIM; ++j) {
                    acc[j] = fmaf(-w, c_M31_Rinv[t][j], acc[j]);
                }
            }

            int32_t coef[N_DIM];
            #pragma unroll
            for (int j = 0; j < N_DIM; ++j) {
                coef[j] = (int32_t)rintf(acc[j]);
            }

            // Early exit on coordinate 0 (filters ~96.6%)
            uint32_t x0 = 0u;
            #pragma unroll
            for (int j = 0; j < N_DIM; ++j) {
                x0 += (uint32_t)coef[j] * c_Ri[j][0];
            }
            x0 &= M31_MASK;
            int32_t e0 = (int32_t)((x0 - tgt[0] + M31_HALF) & M31_MASK) - (int32_t)M31_HALF;
            if (e0 < -HALF_TOL || e0 > HALF_TOL) continue;

            // Check remaining coordinates
            bool ok = true;
            for (int t = 1; t < N_DIM; ++t) {
                uint32_t xt = 0u;
                #pragma unroll
                for (int j = 0; j < N_DIM; ++j) {
                    xt += (uint32_t)coef[j] * c_Ri[j][t];
                }
                xt &= M31_MASK;
                int32_t et = (int32_t)((xt - tgt[t] + M31_HALF) & M31_MASK) - (int32_t)M31_HALF;
                if (et < -HALF_TOL || et > HALF_TOL) {
                    ok = false;
                    break;
                }
            }

            if (ok) {
                uint32_t idx = atomicAdd(d_nhits, 1u);
                if (idx < max_hits) {
                    d_hits[idx].pos = s_pos[q];
                    d_hits[idx].crib_idx = s_cidx[q];
                    d_hits[idx].L = L;
                    d_hits[idx].x0 = x0;
                }
            }
        }
        __syncthreads();
    }
}
