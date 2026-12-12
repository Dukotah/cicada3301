/* coarse_kernel: pscreen.coarse as flat arrays, OpenMP-parallel, with three aggregations.

   For every key the kernel repeats pscreen's statistic exactly: per window the best standardised quadgram score over all
   phases of the key.  What differs between the three entry points is how the window scores are combined.

     coarse_scores       the best mean over the given spans - the sweep's screen since lane 417;
     coarse_scores_min   the worst window a key touches (EXP-428: measured, no better than the mean);
     coarse_scores_path  the best path of phases that drifts by at most one step a window (lane 430: the faults move the
                         key by one, so a free choice of phase per window is more freedom than a real page allows).

   Build:
     gcc -O3 -march=native -fopenmp -shared -fPIC -o analysis/coarse_kernel.so analysis/coarse_kernel.c

   The caller passes plain arrays; see analysis/cscreen.py for the wrapper and the agreement checks.
*/
#include <stddef.h>

#define MAXW 64
#define MAXLEN 512
#define MAXL 32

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

/* Phases must form a path that drifts by at most one step a window.

   An interrupter, a dropped rune or a re-draw each move the key one step, so window w+1 sits at the phase of window w or a
   neighbour of it.  Letting every window choose freely - what coarse_scores does - is more freedom than a real page has,
   and K-INST-55 showed the noise uses exactly that freedom.  The dynamic programme costs nseg * L * 3 additions a key.
*/
void coarse_scores_path(const int *keys, int n, int L,
                        const int *seg, const int *seg_off, const int *seg_len, int nseg,
                        const float *QL, float qm, float qs, int dlo, int dhi,
                        float *out)
{
    int ph, w, j;

#pragma omp parallel for schedule(static)
    for (int i = 0; i < n; i++) {
        const int *k = keys + (size_t)i * (size_t)L;
        float score[MAXW][MAXL];
        float prev[MAXL], cur[MAXL];
        if (L > MAXL || nseg > MAXW) {
            out[i] = -1e18f;
            continue;
        }
        for (w = 0; w < nseg; w++) {
            const int *s = seg + seg_off[w];
            int m = seg_len[w];
            int nq = m - 3;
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
                score[w][ph] = (acc / (float)nq - qm) / qs;
            }
        }
        for (ph = 0; ph < L; ph++)
            prev[ph] = score[0][ph];
        for (w = 1; w < nseg; w++) {
            for (ph = 0; ph < L; ph++) {
                float best = -1e18f;
                for (int d = dlo; d <= dhi; d++) {
                    int q = ph + d;
                    if (q >= 0 && q < L && prev[q] > best)
                        best = prev[q];
                }
                cur[ph] = best + score[w][ph];
            }
            for (ph = 0; ph < L; ph++)
                prev[ph] = cur[ph];
        }
        float top = prev[0];
        for (ph = 1; ph < L; ph++)
            if (prev[ph] > top)
                top = prev[ph];
        out[i] = top / (float)nseg;
    }
}
