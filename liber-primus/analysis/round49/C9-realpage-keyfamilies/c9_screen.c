/*
 * Exact V-NULL algebraic Viterbi DP and V-BACK backstep-aware beam decoder in C
 * for the 11-register real-LP2 section-starts key-family sweep (C9-realpage-keyfamilies).
 *
 * Implements exact algebraic admissibility for both challenges/c9_rejection_loops.py variants:
 *   - V-NULL (enc_null): j == i at every real rune; prev_k+1..k-1 are admissible nulls iff
 *     C[m] != C[m-1] and (p_raw[k] - sign*K[m]) % 29 == C[m-1] for all m in [prev_k+1, k-1].
 *   - V-BACK (enc_backstep): from prev key ptr pa, try b in 0..max_back (acc = pa + 1 - b >= 0),
 *     p = (C[i] + sign*K[acc]) % 29, admissible iff (p - sign*K[m]) % 29 == C[i-1] for all
 *     m in [acc+1, pa+1].
 *
 * Uses committed panel-r36.npz log-probabilities (converted to natural log nats/rune).
 * Zero external dependencies beyond libc / libm.
 */
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

#define N 29
#define MAX_WIN 320
#define MAX_VNULL_RUN 4
#define MAX_VBACK 3
#define MAX_BEAM 512

static inline int mod29(int x) {
    int r = x % N;
    return r < 0 ? r + N : r;
}

/*
 * Exact global 2nd-order Viterbi MAP over the sparse algebraic V-NULL DAG.
 *   lm:  flat [29*29*29] float32 natural-log P(r2 | r0, r1)
 *   bi:  flat [29*29]    float32 natural-log P(r1 | r0)
 *   uni: flat [29]       float32 natural-log P(r0)
 * Returns exact generative log-likelihood per printed rune, and optionally writes plain_idx.
 */
double vnull_viterbi_decode(
    const int32_t *C,
    const int32_t *K,
    int win,
    int sign,
    const float *lm,
    const float *bi,
    const float *uni,
    float log_null,
    float log_surv,
    int32_t *out_plain,
    int32_t *out_len
) {
    if (win <= 0 || win > MAX_WIN) {
        if (out_len) *out_len = 0;
        return -99.0;
    }

    int p_raw[MAX_WIN];
    for (int i = 0; i < win; i++) {
        p_raw[i] = mod29(C[i] + sign * K[i]);
    }

    /* Incoming admissible previous kept positions for each k = 1..win-1 */
    int in_prev[MAX_WIN][MAX_VNULL_RUN + 1];
    float in_eb[MAX_WIN][MAX_VNULL_RUN + 1];
    int in_cnt[MAX_WIN];
    in_cnt[0] = 1;
    in_prev[0][0] = -1;
    in_eb[0][0] = 0.0f;

    for (int k = 1; k < win; k++) {
        int cnt = 0;
        int pk = p_raw[k];
        float surv_b = (C[k] == C[k - 1]) ? log_surv : 0.0f;
        int max_r = (k - 1 < MAX_VNULL_RUN) ? (k - 1) : MAX_VNULL_RUN;
        for (int r = 0; r <= max_r; r++) {
            int prev_k = k - 1 - r;
            int ok = 1;
            for (int m = prev_k + 1; m < k; m++) {
                if (C[m] == C[m - 1] || mod29(pk - sign * K[m]) != C[m - 1]) {
                    ok = 0;
                    break;
                }
            }
            if (ok) {
                in_prev[k][cnt] = prev_k;
                in_eb[k][cnt] = r * log_null + surv_b;
                cnt++;
            }
        }
        in_cnt[k] = cnt;
    }

    float dp[MAX_WIN][MAX_VNULL_RUN + 1];
    int bp_slot[MAX_WIN][MAX_VNULL_RUN + 1];
    const float NEG_INF = -1e30f;

    dp[0][0] = uni[p_raw[0]];
    bp_slot[0][0] = -1;

    for (int k = 1; k < win; k++) {
        int pk = p_raw[k];
        int cnt = in_cnt[k];
        for (int s = 0; s < cnt; s++) {
            int prev_k = in_prev[k][s];
            float eb = in_eb[k][s];
            if (prev_k == 0) {
                dp[k][s] = dp[0][0] + bi[p_raw[0] * N + pk] + eb;
                bp_slot[k][s] = 0;
            } else {
                float best = NEG_INF;
                int best_ps = -1;
                int pcnt = in_cnt[prev_k];
                int r1 = p_raw[prev_k];
                for (int ps = 0; ps < pcnt; ps++) {
                    float base = dp[prev_k][ps];
                    if (base <= NEG_INF * 0.5f) continue;
                    int pp = in_prev[prev_k][ps];
                    float trans = (pp < 0)
                        ? bi[r1 * N + pk]
                        : lm[(p_raw[pp] * N + r1) * N + pk];
                    float cand = base + trans + eb;
                    if (cand > best) {
                        best = cand;
                        best_ps = ps;
                    }
                }
                dp[k][s] = best;
                bp_slot[k][s] = best_ps;
            }
        }
    }

    float best_final = NEG_INF;
    int best_s = 0;
    for (int s = 0; s < in_cnt[win - 1]; s++) {
        if (dp[win - 1][s] > best_final) {
            best_final = dp[win - 1][s];
            best_s = s;
        }
    }

    if (out_plain && out_len) {
        int tmp[MAX_WIN];
        int n_out = 0;
        int cur_k = win - 1;
        int cur_s = best_s;
        while (cur_k >= 0 && cur_s >= 0) {
            tmp[n_out++] = p_raw[cur_k];
            int prev_k = in_prev[cur_k][cur_s];
            int prev_s = bp_slot[cur_k][cur_s];
            cur_k = prev_k;
            cur_s = prev_s;
        }
        for (int i = 0; i < n_out; i++) {
            out_plain[i] = tmp[n_out - 1 - i];
        }
        *out_len = n_out;
    }

    return (double)best_final / (double)win;
}

/*
 * Fast multi-register batch V-NULL screen: evaluates all `n_regs` registers in one call
 * sharing the precomputed algebraic jump DAG (massive speedup!).
 */
void vnull_screen_all_regs(
    const int32_t *C,
    const int32_t *K,
    int win,
    int sign,
    int n_regs,
    const float *lms,   /* [n_regs, 29, 29, 29] */
    const float *bis,   /* [n_regs, 29, 29] */
    const float *unis,  /* [n_regs, 29] */
    float log_null,
    float log_surv,
    double *out_scores  /* [n_regs] */
) {
    int p_raw[MAX_WIN];
    for (int i = 0; i < win; i++) {
        p_raw[i] = mod29(C[i] + sign * K[i]);
    }

    int in_prev[MAX_WIN][MAX_VNULL_RUN + 1];
    float in_eb[MAX_WIN][MAX_VNULL_RUN + 1];
    int in_cnt[MAX_WIN];
    in_cnt[0] = 1;
    in_prev[0][0] = -1;
    in_eb[0][0] = 0.0f;

    for (int k = 1; k < win; k++) {
        int cnt = 0;
        int pk = p_raw[k];
        float surv_b = (C[k] == C[k - 1]) ? log_surv : 0.0f;
        int max_r = (k - 1 < MAX_VNULL_RUN) ? (k - 1) : MAX_VNULL_RUN;
        for (int r = 0; r <= max_r; r++) {
            int prev_k = k - 1 - r;
            int ok = 1;
            for (int m = prev_k + 1; m < k; m++) {
                if (C[m] == C[m - 1] || mod29(pk - sign * K[m]) != C[m - 1]) {
                    ok = 0;
                    break;
                }
            }
            if (ok) {
                in_prev[k][cnt] = prev_k;
                in_eb[k][cnt] = r * log_null + surv_b;
                cnt++;
            }
        }
        in_cnt[k] = cnt;
    }

    const float NEG_INF = -1e30f;
    float dp[MAX_WIN][MAX_VNULL_RUN + 1];

    for (int reg = 0; reg < n_regs; reg++) {
        const float *lm = lms + (size_t)reg * (N * N * N);
        const float *bi = bis + (size_t)reg * (N * N);
        const float *uni = unis + (size_t)reg * N;

        dp[0][0] = uni[p_raw[0]];
        for (int k = 1; k < win; k++) {
            int pk = p_raw[k];
            int cnt = in_cnt[k];
            for (int s = 0; s < cnt; s++) {
                int prev_k = in_prev[k][s];
                float eb = in_eb[k][s];
                if (prev_k == 0) {
                    dp[k][s] = dp[0][0] + bi[p_raw[0] * N + pk] + eb;
                } else {
                    float best = NEG_INF;
                    int pcnt = in_cnt[prev_k];
                    int r1 = p_raw[prev_k];
                    for (int ps = 0; ps < pcnt; ps++) {
                        float base = dp[prev_k][ps];
                        if (base <= NEG_INF * 0.5f) continue;
                        int pp = in_prev[prev_k][ps];
                        float trans = (pp < 0)
                            ? bi[r1 * N + pk]
                            : lm[(p_raw[pp] * N + r1) * N + pk];
                        float cand = base + trans + eb;
                        if (cand > best) best = cand;
                    }
                    dp[k][s] = best;
                }
            }
        }
        float best_final = NEG_INF;
        for (int s = 0; s < in_cnt[win - 1]; s++) {
            if (dp[win - 1][s] > best_final) best_final = dp[win - 1][s];
        }
        out_scores[reg] = (double)best_final / (double)win;
    }
}

/*
 * Backstep-aware V-BACK beam decoder in C (with optional exact backpointer reconstruction).
 * Deduplicates by (pa, r_prev1) keeping top `beam_w` states at each cipher step.
 */
typedef struct {
    float sc;
    int16_t pa;
    int8_t r2;
    int8_t r1;
    int32_t parent;
} BState;

static int cmp_bstate_desc(const void *a, const void *b) {
    float sa = ((const BState *)a)->sc;
    float sb = ((const BState *)b)->sc;
    return (sb > sa) - (sb < sa);
}

double vback_beam_decode(
    const int32_t *C,
    const int32_t *K,
    int k_len,
    int win,
    int sign,
    int beam_w,
    const float *lm,
    const float *bi,
    const float *uni,
    float log_supp,
    float log_surv,
    int32_t *out_plain
) {
    if (win <= 0 || win > MAX_WIN || beam_w <= 0) return -99.0;
    if (beam_w > MAX_BEAM) beam_w = MAX_BEAM;

    BState cur[MAX_BEAM];
    BState nxt[MAX_BEAM * (MAX_VBACK + 1)];
    int cur_n = 1;

    /* Backpointer pool only needed if out_plain != NULL */
    int32_t *bp_parent = NULL;
    int8_t *bp_rune = NULL;
    int bp_cap = 0, bp_sz = 0;
    if (out_plain) {
        bp_cap = win * beam_w + 16;
        bp_parent = (int32_t *)malloc((size_t)bp_cap * sizeof(int32_t));
        bp_rune = (int8_t *)malloc((size_t)bp_cap * sizeof(int8_t));
    }

    int p0 = mod29(C[0] + sign * K[0]);
    cur[0].sc = uni[p0];
    cur[0].pa = 0;
    cur[0].r2 = -1;
    cur[0].r1 = (int8_t)p0;
    if (out_plain) {
        bp_parent[0] = -1;
        bp_rune[0] = (int8_t)p0;
        bp_sz = 1;
        cur[0].parent = 0;
    } else {
        cur[0].parent = -1;
    }

    /* Deduplication table over (pa in 0..win+4, r1 in 0..28): flat stamp array */
    int max_pa = win + 8;
    int dedup_sz = max_pa * N;
    int16_t seen_stamp[MAX_WIN * N + 256];
    memset(seen_stamp, 0, (size_t)dedup_sz * sizeof(int16_t));

    for (int i = 1; i < win; i++) {
        int ci = C[i];
        int cprev = C[i - 1];
        int nxt_n = 0;

        for (int bi_idx = 0; bi_idx < cur_n; bi_idx++) {
            BState st = cur[bi_idx];
            for (int b = 0; b <= MAX_VBACK; b++) {
                int acc = (int)st.pa + 1 - b;
                if (acc < 0 || acc >= k_len) continue;
                int p = mod29(ci + sign * K[acc]);
                int ok = 1;
                for (int m = acc + 1; m <= (int)st.pa + 1; m++) {
                    if (m >= k_len || mod29(p - sign * K[m]) != cprev) {
                        ok = 0;
                        break;
                    }
                }
                if (!ok) continue;

                float trans = (st.r2 < 0)
                    ? bi[st.r1 * N + p]
                    : lm[(st.r2 * N + st.r1) * N + p];
                float eb = b * log_supp + ((ci == cprev && acc > 0) ? log_surv : 0.0f);

                BState ns;
                ns.sc = st.sc + trans + eb;
                ns.pa = (int16_t)acc;
                ns.r2 = st.r1;
                ns.r1 = (int8_t)p;
                ns.parent = st.parent;
                nxt[nxt_n++] = ns;
            }
        }

        if (nxt_n == 0) {
            if (out_plain) { free(bp_parent); free(bp_rune); }
            return -99.0;
        }
        if (nxt_n > 1) {
            qsort(nxt, (size_t)nxt_n, sizeof(BState), cmp_bstate_desc);
        }

        cur_n = 0;
        int16_t stamp = (int16_t)(i + 1);
        for (int j = 0; j < nxt_n && cur_n < beam_w; j++) {
            int key_id = (int)nxt[j].pa * N + (int)nxt[j].r1;
            if (key_id >= 0 && key_id < dedup_sz) {
                if (seen_stamp[key_id] == stamp) continue;
                seen_stamp[key_id] = stamp;
            }
            if (out_plain) {
                int node_id = bp_sz++;
                bp_parent[node_id] = nxt[j].parent;
                bp_rune[node_id] = nxt[j].r1;
                nxt[j].parent = node_id;
            }
            cur[cur_n++] = nxt[j];
        }
    }

    double best_sc = (double)cur[0].sc / (double)win;
    if (out_plain) {
        int node = cur[0].parent;
        for (int i = win - 1; i >= 0; i--) {
            out_plain[i] = (node >= 0) ? (int32_t)bp_rune[node] : 0;
            node = (node >= 0) ? bp_parent[node] : -1;
        }
        free(bp_parent);
        free(bp_rune);
    }
    return best_sc;
}


/*
 * Batch stream sweep across all (jobs x 2 signs x n_wins windows) x n_regs registers.
 * Records the top-K highest-scoring alignments per register for Stage-2 full decode.
 */
#define TOPK 5

static void insert_topk(
    double sc, int job, int sign, int win_id,
    double *top_sc, int32_t *top_job, int32_t *top_sign, int32_t *top_win
) {
    if (sc <= top_sc[TOPK - 1]) return;
    int pos = TOPK - 1;
    while (pos > 0 && sc > top_sc[pos - 1]) {
        top_sc[pos] = top_sc[pos - 1];
        top_job[pos] = top_job[pos - 1];
        top_sign[pos] = top_sign[pos - 1];
        top_win[pos] = top_win[pos - 1];
        pos--;
    }
    top_sc[pos] = sc;
    top_job[pos] = job;
    top_sign[pos] = sign;
    top_win[pos] = win_id;
}

void sweep_vnull_stream(
    const int32_t *windows,  /* [n_wins, win] */
    int n_wins,
    int win,
    const int32_t *keys,     /* [n_jobs, key_stride] */
    int n_jobs,
    int key_stride,
    int n_regs,
    const float *lms,
    const float *bis,
    const float *unis,
    float log_null,
    float log_surv,
    double *out_top_sc,      /* [n_regs, TOPK] */
    int32_t *out_top_job,    /* [n_regs, TOPK] */
    int32_t *out_top_sign,   /* [n_regs, TOPK] */
    int32_t *out_top_win     /* [n_regs, TOPK] */
) {
    for (int r = 0; r < n_regs * TOPK; r++) {
        out_top_sc[r] = -1e30;
        out_top_job[r] = -1;
        out_top_sign[r] = 0;
        out_top_win[r] = -1;
    }

    const int signs[2] = {-1, 1};
    double reg_sc[32];

    for (int j = 0; j < n_jobs; j++) {
        const int32_t *K = keys + (size_t)j * key_stride;
        for (int si = 0; si < 2; si++) {
            int sgn = signs[si];
            for (int w = 0; w < n_wins; w++) {
                const int32_t *C = windows + (size_t)w * win;
                vnull_screen_all_regs(C, K, win, sgn, n_regs, lms, bis, unis, log_null, log_surv, reg_sc);
                for (int r = 0; r < n_regs; r++) {
                    insert_topk(
                        reg_sc[r], j, sgn, w,
                        out_top_sc + r * TOPK,
                        out_top_job + r * TOPK,
                        out_top_sign + r * TOPK,
                        out_top_win + r * TOPK
                    );
                }
            }
        }
    }
}

void sweep_vback_stream(
    const int32_t *windows,  /* [n_wins, win] */
    int n_wins,
    int win,
    const int32_t *keys,     /* [n_jobs, key_stride] */
    int n_jobs,
    int key_stride,
    int n_regs,
    int beam_w,
    const float *lms,
    const float *bis,
    const float *unis,
    float log_supp,
    float log_surv,
    double *out_top_sc,      /* [n_regs, TOPK] */
    int32_t *out_top_job,    /* [n_regs, TOPK] */
    int32_t *out_top_sign,   /* [n_regs, TOPK] */
    int32_t *out_top_win     /* [n_regs, TOPK] */
) {
    for (int r = 0; r < n_regs * TOPK; r++) {
        out_top_sc[r] = -1e30;
        out_top_job[r] = -1;
        out_top_sign[r] = 0;
        out_top_win[r] = -1;
    }

    const int signs[2] = {-1, 1};

    for (int r = 0; r < n_regs; r++) {
        const float *lm = lms + (size_t)r * (N * N * N);
        const float *bi = bis + (size_t)r * (N * N);
        const float *uni = unis + (size_t)r * N;
        double *tsc = out_top_sc + r * TOPK;
        int32_t *tjob = out_top_job + r * TOPK;
        int32_t *tsgn = out_top_sign + r * TOPK;
        int32_t *twin = out_top_win + r * TOPK;

        for (int j = 0; j < n_jobs; j++) {
            const int32_t *K = keys + (size_t)j * key_stride;
            for (int si = 0; si < 2; si++) {
                int sgn = signs[si];
                for (int w = 0; w < n_wins; w++) {
                    const int32_t *C = windows + (size_t)w * win;
                    double sc = vback_beam_decode(C, K, key_stride, win, sgn, beam_w, lm, bi, uni, log_supp, log_surv, NULL);
                    insert_topk(sc, j, sgn, w, tsc, tjob, tsgn, twin);
                }
            }
        }
    }
}
