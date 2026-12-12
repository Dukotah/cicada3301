/* coarse_kernel: pscreen.coarse as flat arrays, OpenMP-parallel.

   For every key the kernel repeats pscreen's statistic exactly: per window the best standardised quadgram score over all
   phases of the key, then the best mean over the spans.  The point is speed - the numpy version spends 528 table gathers a
   key in interpreted vector calls, this one is a single tight loop per thread.

   Build:
     gcc -O3 -march=native -fopenmp -shared -fPIC -o analysis/coarse_kernel.so analysis/coarse_kernel.c

   The caller passes plain arrays; see analysis/cscreen.py for the wrapper and the agreement check.
*/
#include <stddef.h>

#define MAXW 64
#define MAXLEN 512

void coarse_scores(const int *keys, int n, int L,
                   const int *seg, const int *seg_off, const int *seg_len, int nseg,
                   const float *QL, float qm, float qs,
                   const int *span_off, const int *span_len, int nspan,
                   float *out)
{
    int ph, w, j;

#pragma omp parallel for schedule(static)
    for (int i = 0; i < n; i++) {
        const int *k = keys + (size_t)i * (size_t)L;
        float segbest[MAXW];
        for (w = 0; w < nseg; w++) {
            const int *s = seg + seg_off[w];
            int m = seg_len[w];
            int nq = m - 3;
            float best = -1e18f;
            for (ph = 0; ph < L; ph++) {
                int kk[MAXLEN];
                int p[MAXLEN];
                for (j = 0; j < m; j++) {
                    int t = ph + j;
                    kk[j] = k[t % L];
                    p[j] = s[j] - kk[j];
                    if (p[j] < 0)
                        p[j] += 29;
                }
                float acc = 0.0f;
                for (j = 0; j < nq; j++) {
                    int idx = ((p[j] * 29 + p[j + 1]) * 29 + p[j + 2]) * 29 + p[j + 3];
                    acc += QL[idx];
                }
                float z = (acc / (float)nq - qm) / qs;
                if (z > best)
                    best = z;
            }
            segbest[w] = best;
        }
        float bests = -1e18f;
        for (int sp = 0; sp < nspan; sp++) {
            int off = span_off[sp], len = span_len[sp];
            if (len <= 0)
                continue;
            float acc = 0.0f;
            for (int t = 0; t < len; t++)
                acc += segbest[off + t];
            acc /= (float)len;
            if (acc > bests)
                bests = acc;
        }
        out[i] = bests;
    }
}

/* The same per-window scores, aggregated by the *worst* window instead of a mean over spans.

   K-INST-55 found the maximum of the mean-aggregated score is set by keys that fit part of a window; asking a key to read
   well in every window it touches should suppress exactly that, because a partial fit cannot pass all of them.  The loop
   is identical to coarse_scores above, so the per-window numbers are comparable between the two.
*/
void coarse_scores_min(const int *keys, int n, int L,
                       const int *seg, const int *seg_off, const int *seg_len, int nseg,
                       const float *QL, float qm, float qs,
                       float *out)
{
    int ph, w, j;

#pragma omp parallel for schedule(static)
    for (int i = 0; i < n; i++) {
        const int *k = keys + (size_t)i * (size_t)L;
        float worst = 1e18f;
        for (w = 0; w < nseg; w++) {
            const int *s = seg + seg_off[w];
            int m = seg_len[w];
            int nq = m - 3;
            float best = -1e18f;
            for (ph = 0; ph < L; ph++) {
                int kk[MAXLEN];
                int p[MAXLEN];
                for (j = 0; j < m; j++) {
                    int t = ph + j;
                    kk[j] = k[t % L];
                    p[j] = s[j] - kk[j];
                    if (p[j] < 0)
                        p[j] += 29;
                }
                float acc = 0.0f;
                for (j = 0; j < nq; j++) {
                    int idx = ((p[j] * 29 + p[j + 1]) * 29 + p[j + 2]) * 29 + p[j + 3];
                    acc += QL[idx];
                }
                float z = (acc / (float)nq - qm) / qs;
                if (z > best)
                    best = z;
            }
            if (best < worst)
                worst = best;
        }
        out[i] = worst;
    }
}
