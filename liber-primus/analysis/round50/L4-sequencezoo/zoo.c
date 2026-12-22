/* R50-L4 hot loop: skip-aware keystream decoding of LP2 with a trigram-LM-ranked beam.
 *
 * Model (same as round49 t1lib.decode_ioc_v): plaintext p_i = (c_i - s*k_j) mod 29.  Output-side key-skip
 * filter: a key k_j is rejected at position i iff it would have produced c_(i-1); a skip of m keys at i is
 * self-consistent iff (c_(i-1) - s*k_(j+t)) == p for t < m (m <= MMAX).  Optional F-interrupters (intr=1): at a
 * cipher F (index 0) the beam also keeps "plaintext F, unenciphered, key not advanced".
 * Variant vm1=1 uses k-1 (Cicada's phi(p) = p-1 convention).
 *
 * Built as a shared library and driven from Python (ctypes):  gcc -O3 -march=native -shared -fPIC -o zoo.so zoo.c -lm
 */
#include <math.h>
#include <stdint.h>
#include <string.h>

#define NA 29
#define MAXW 16
#define MMAX 2
#define LMSZ (NA * NA * NA + NA * NA + NA)
#define LMAXZ 4096

typedef struct {
    int j, h1, h2;
    double sc;
    int cnt[NA];
} St;

static inline double lmp(const float *lm, int h2, int h1, int p) {
    if (h1 < 0) return lm[NA * NA * NA + NA * NA + p];
    if (h2 < 0) return lm[NA * NA * NA + h1 * NA + p];
    return lm[(h2 * NA + h1) * NA + p];
}

/* decode ct[start .. start+lcap) ; returns best-beam sum loglik, writes decoded length and (if cnt_out) counts */
double decode(const int8_t *ct, int n, int start, const int8_t *key, int K, int j0, int s, int vm1, int intr,
              const float *lm, int lcap, int W, int want_counts, int *Lout, int *cnt_out, int *jout) {
    St A[MAXW], B[MAXW * (MMAX + 2)];
    int nb = 1, L = 0;
    if (W > MAXW) W = MAXW;
    A[0].j = j0; A[0].h1 = -1; A[0].h2 = -1; A[0].sc = 0.0;
    if (want_counts) memset(A[0].cnt, 0, sizeof(A[0].cnt));
    int i;
    for (i = 0; i < lcap && start + i < n; i++) {
        int c = ct[start + i];
        int cp = (start + i > 0) ? ct[start + i - 1] : -1;
        int ex = 0;   /* stop as soon as any beam has run out of key (keeps all beams at equal length) */
        for (int b = 0; b < nb; b++) if (A[b].j >= K) ex = 1;
        if (ex) break;
        int nc = 0;
        int par[MAXW * (MMAX + 2)], pj[MAXW * (MMAX + 2)], pp[MAXW * (MMAX + 2)];
        double psc[MAXW * (MMAX + 2)];
        for (int b = 0; b < nb; b++) {
            int j = A[b].j;
            if (intr && c == 0) {
                par[nc] = b; pj[nc] = j; pp[nc] = 0;
                psc[nc] = A[b].sc + lmp(lm, A[b].h2, A[b].h1, 0); nc++;
            }
            for (int m = 0; m <= MMAX; m++) {
                if (j + m >= K) break;
                int k = key[j + m] - vm1; if (k < 0) k += NA;
                int p = (c - s * k) % NA; if (p < 0) p += NA;
                if (m > 0) {
                    if (cp < 0) break;
                    int ok = 1;
                    for (int t = 0; t < m; t++) {
                        int kt = key[j + t] - vm1; if (kt < 0) kt += NA;
                        int q = (cp - s * kt) % NA; if (q < 0) q += NA;
                        if (q != p) { ok = 0; break; }
                    }
                    if (!ok) continue;
                }
                par[nc] = b; pj[nc] = j + m + 1; pp[nc] = p;
                psc[nc] = A[b].sc + lmp(lm, A[b].h2, A[b].h1, p); nc++;
            }
        }
        if (nc == 0) break;
        /* fast path: exactly one candidate per beam, in order */
        int fast = (nc == nb);
        for (int q = 0; fast && q < nc; q++) if (par[q] != q) fast = 0;
        if (fast) {
            for (int q = 0; q < nc; q++) {
                A[q].j = pj[q]; A[q].h2 = A[q].h1; A[q].h1 = pp[q]; A[q].sc = psc[q];
                if (want_counts) A[q].cnt[pp[q]]++;
            }
            L = i + 1;
            continue;
        }
        /* order candidates by score (selection), dedupe identical (j,h1,h2) states, keep top W */
        int ord[MAXW * (MMAX + 2)];
        for (int q = 0; q < nc; q++) ord[q] = q;
        for (int a = 0; a < nc; a++) {
            int bi = a;
            for (int q = a + 1; q < nc; q++) if (psc[ord[q]] > psc[ord[bi]]) bi = q;
            int t = ord[a]; ord[a] = ord[bi]; ord[bi] = t;
        }
        int nn = 0;
        for (int a = 0; a < nc && nn < W; a++) {
            int q = ord[a];
            int nh1 = pp[q], nh2 = A[par[q]].h1, dup = 0;
            for (int r = 0; r < nn; r++)
                if (B[r].j == pj[q] && B[r].h1 == nh1 && B[r].h2 == nh2) { dup = 1; break; }
            if (dup) continue;
            B[nn].j = pj[q]; B[nn].h1 = nh1; B[nn].h2 = nh2; B[nn].sc = psc[q];
            if (want_counts) { memcpy(B[nn].cnt, A[par[q]].cnt, sizeof(B[nn].cnt)); B[nn].cnt[nh1]++; }
            nn++;
        }
        memcpy(A, B, nn * sizeof(St));
        nb = nn;
        L = i + 1;
    }
    int bb = 0;
    for (int r = 1; r < nb; r++) if (A[r].sc > A[bb].sc) bb = r;
    *Lout = L;
    if (jout) *jout = A[bb].j - j0;
    if (want_counts && cnt_out) memcpy(cnt_out, A[bb].cnt, sizeof(A[bb].cnt));
    return A[bb].sc;
}

/* Scan keys [k0,k1).  For every start x offset x vm1{0,1} x s{-1,+1} x intr{0..intr_max} x reg{0,1}:
 *   z = (sumLL/L - mu[reg][intr][L]) / sd[reg][intr][L]      (L >= lmin)
 * Two-stage (abz > -100): z is first computed on the first lmin runes; only if it is >= abz is the decode
 * continued to full length (the trial statistic is then the full-length z, else the lmin-rune z).
 * best[key][cell] (cell = vm1*4 + (s>0)*2 + intr) = max z over reg, start, offset; arg[...] = start*1e7 +
 * off*1e4 + reg*1e3 + L (packed).  hist[intr][bin] counts every z (bin width 0.05 from -10).
 * Calibration mode (calib != 0): instead accumulate acc[reg][intr][L][0..2] = n, sum m, sum m^2 of m = sumLL/L.
 */
void scan(const int8_t *ct, int n, const int32_t *starts, int ns, const float *lm, int nreg,
          const int8_t *keys, const int64_t *off, int k0, int k1, int offmax, int lcap, int lmin, int W,
          int intr_max, int vm1_max, const double *mu, const double *sd, double abz, int calib, double *acc,
          float *best, int64_t *arg, int64_t *hist, int nbins) {
    for (int kk = k0; kk < k1; kk++) {
        const int8_t *key = keys + off[kk];
        int K = (int)(off[kk + 1] - off[kk]);
        for (int c8 = 0; c8 < 8; c8++) { best[(int64_t)(kk - k0) * 8 + c8] = -1e9f; arg[(int64_t)(kk - k0) * 8 + c8] = -1; }
        for (int si = 0; si < ns; si++) {
            int st = starts[si];
            for (int o = 0; o < offmax; o++) {
                if (K - o < lmin) break;
                for (int vm1 = 0; vm1 <= vm1_max; vm1++)
                for (int sg = 0; sg < 2; sg++)
                for (int intr = 0; intr <= intr_max; intr++)
                for (int r = 0; r < nreg; r++) {
                    int L;
                    const float *lmr = lm + (int64_t)r * LMSZ;
                    double ll;
                    if (abz > -100 && !calib) {
                        /* two-stage: score the first lmin runes; continue to full length only if z >= abz */
                        ll = decode(ct, n, st, key, K, o, sg ? 1 : -1, vm1, intr, lmr, lmin, W, 0, &L, 0, 0);
                        if (L < lmin) continue;
                        int mi0 = (r * 2 + intr) * LMAXZ + L;
                        if ((ll / L - mu[mi0]) / sd[mi0] >= abz)
                            ll = decode(ct, n, st, key, K, o, sg ? 1 : -1, vm1, intr, lmr, lcap, W, 0, &L, 0, 0);
                    } else {
                        ll = decode(ct, n, st, key, K, o, sg ? 1 : -1, vm1, intr, lmr, lcap, W, 0, &L, 0, 0);
                    }
                    if (L < lmin) continue;
                    double m = ll / L;
                    int64_t ix = ((int64_t)(r * 2 + intr) * LMAXZ + L) * 3;
                    if (calib) { acc[ix] += 1; acc[ix + 1] += m; acc[ix + 2] += m * m; continue; }
                    int mi = (r * 2 + intr) * LMAXZ + L;
                    double z = (m - mu[mi]) / sd[mi];
                    int cell = vm1 * 4 + sg * 2 + intr;
                    int64_t bi = (int64_t)(kk - k0) * 8 + cell;
                    if (z > best[bi]) { best[bi] = (float)z; arg[bi] = (int64_t)st * 10000000 + o * 10000 + r * 1000 + L; }
                    int h = (int)((z + 10.0) / 0.05); if (h < 0) h = 0; if (h >= nbins) h = nbins - 1;
                    hist[intr * nbins + h]++;
                }
            }
        }
    }
}

/* Arithmetic-zoo scan for ONE long key: for each start si (decode up to lcaps[si] runes), offset o < offmax,
 * cell (vm1, s, intr) and register r: out[((si*offmax + o)*8 + cell)*nreg + r][0..2] = mean loglik, L, IoC*29.  */
void scanz(const int8_t *ct, int n, const int32_t *starts, const int32_t *lcaps, int ns, const float *lm, int nreg,
           const int8_t *key, int K, int offmax, int W, float *out) {
    for (int si = 0; si < ns; si++)
        for (int o = 0; o < offmax; o++)
            for (int cell = 0; cell < 8; cell++)
                for (int r = 0; r < nreg; r++) {
                    int vm1 = cell >> 2, sg = (cell >> 1) & 1, intr = cell & 1, L, cnt[NA];
                    double ll = decode(ct, n, starts[si], key, K, o, sg ? 1 : -1, vm1, intr,
                                       lm + (int64_t)r * LMSZ, lcaps[si], W, 1, &L, cnt, 0);
                    double ss = 0;
                    for (int a = 0; a < NA; a++) ss += (double)cnt[a] * (cnt[a] - 1);
                    float *q = out + ((((int64_t)si * offmax + o) * 8 + cell) * nreg + r) * 3;
                    q[0] = (float)(L ? ll / L : 0); q[1] = (float)L; q[2] = (float)(L > 1 ? NA * ss / ((double)L * (L - 1)) : 0);
                }
}
