/* R50-L1 UNSHUFFLE test (coordinator addendum, from L3): printed lengths = true word lengths after ONE Fisher-Yates
 * shuffle of the whole 2,896-word list. For each seed, invert the shuffle and score adjacent length-class MI
 * (round45 w1lib.mi: classes min(L,8)), as z against the analytic-free null mu0/sd0 (passed in, measured by
 * shuffle_null.py on the same multiset). A right seed restores prose order (z ~ 6-20); a wrong seed gives a random
 * permutation (z ~ N-ish(0,1)).
 *
 * All three shuffles have the same structure: for i = n-1 down to 1: j = floor(u * (i+1)); swap(x[i], x[j]).
 *   py27  : Python 2.7 random.shuffle, u = random() (init_by_array seed, res53), j = int(random() * (i+1))
 *   glibc : PHP 5 shuffle(): php_rand() = random() after srand(seed); RAND_RANGE: j = (long)((n_left+1.0) * (r / 2147483648.0))
 *   d48   : Perl List::Util::shuffle (XS): swap = (int)(Drand01() * (double)(index--)), srand(seed) -> drand48
 * Build: gcc -O3 -march=native -fopenmp -o sh sh.c -lm
 * Usage: ./sh <gen> <lo> <hi> <lenfile> <mu0> <sd0> <zthr> [threads]
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <math.h>
#include <omp.h>

#define NMAX 4096
static int NL; static uint8_t LEN[NMAX];
static uint32_t INIT19650218[624];
static double LOGT[NMAX * NMAX / 64];

static void init_genrand(uint32_t *mt, uint32_t s)
{ mt[0] = s; for (int i = 1; i < 624; i++) mt[i] = 1812433253u * (mt[i - 1] ^ (mt[i - 1] >> 30)) + (uint32_t)i; }

static void init_by_array1_x8(uint32_t V[624][8], const uint32_t *key)
{
    for (int i = 0; i < 624; i++) for (int l = 0; l < 8; l++) V[i][l] = INIT19650218[i];
    int i = 1;
    for (int k = 624; k; k--) {
        for (int l = 0; l < 8; l++) V[i][l] = (V[i][l] ^ ((V[i - 1][l] ^ (V[i - 1][l] >> 30)) * 1664525u)) + key[l];
        i++; if (i >= 624) { for (int l = 0; l < 8; l++) V[0][l] = V[623][l]; i = 1; }
    }
    for (int k = 623; k; k--) {
        for (int l = 0; l < 8; l++) V[i][l] = (V[i][l] ^ ((V[i - 1][l] ^ (V[i - 1][l] >> 30)) * 1566083941u)) - (uint32_t)i;
        i++; if (i >= 624) { for (int l = 0; l < 8; l++) V[0][l] = V[623][l]; i = 1; }
    }
    for (int l = 0; l < 8; l++) V[0][l] = 0x80000000u;
}

static void mt_reload(uint32_t *mt)
{
#define TW(m, u, v) ((m) ^ ((((u) & 0x80000000u) | ((v) & 0x7fffffffu)) >> 1) ^ (((v) & 1u) ? 0x9908b0dfu : 0u))
    int k;
    for (k = 0; k < 227; k++) mt[k] = TW(mt[k + 397], mt[k], mt[k + 1]);
    for (; k < 623; k++) mt[k] = TW(mt[k - 227], mt[k], mt[k + 1]);
    mt[623] = TW(mt[396], mt[623], mt[0]);
}
static inline uint32_t temper(uint32_t y)
{ y ^= y >> 11; y ^= (y << 7) & 0x9d2c5680u; y ^= (y << 15) & 0xefc60000u; y ^= y >> 18; return y; }

static void reload_x8(uint32_t V[624][8])
{
    int k;
    for (k = 0; k < 227; k++) for (int l = 0; l < 8; l++) {
        uint32_t y = (V[k][l] & 0x80000000u) | (V[k + 1][l] & 0x7fffffffu);
        V[k][l] = V[k + 397][l] ^ (y >> 1) ^ ((0u - (V[k + 1][l] & 1u)) & 0x9908b0dfu); }
    for (; k < 623; k++) for (int l = 0; l < 8; l++) {
        uint32_t y = (V[k][l] & 0x80000000u) | (V[k + 1][l] & 0x7fffffffu);
        V[k][l] = V[k - 227][l] ^ (y >> 1) ^ ((0u - (V[k + 1][l] & 1u)) & 0x9908b0dfu); }
    for (int l = 0; l < 8; l++) {
        uint32_t y = (V[623][l] & 0x80000000u) | (V[0][l] & 0x7fffffffu);
        V[623][l] = V[396][l] ^ (y >> 1) ^ ((0u - (V[0][l] & 1u)) & 0x9908b0dfu); }
}
/* all 8 lanes: OUT[t][l] = tempered output t, t < nout */
static void outputs_x8(uint32_t V[624][8], uint32_t (*OUT)[8], int nout)
{
    for (int t0 = 0; t0 < nout; t0 += 624) {
        reload_x8(V);
        int m = nout - t0 < 624 ? nout - t0 : 624;
        for (int t = 0; t < m; t++) for (int l = 0; l < 8; l++) {
            uint32_t y = V[t][l];
            y ^= y >> 11; y ^= (y << 7) & 0x9d2c5680u; y ^= (y << 15) & 0xefc60000u; y ^= y >> 18;
            OUT[t0 + t][l] = y; }
    }
}

/* fill J[k] for k=0..n-2 (step k swaps i=n-1-k) */
static void draws(int gen, uint64_t seed, uint32_t *mtbuf, int n, int *J)
{
    if (gen == 0) {         /* py27: mtbuf already holds the seeded state */
        int mti = 624;
        for (int k = 0; k < n - 1; k++) {
            if (mti >= 623) { /* need two outputs */ }
            uint32_t a, b;
            if (mti >= 624) { mt_reload(mtbuf); mti = 0; }
            a = temper(mtbuf[mti++]) >> 5;
            if (mti >= 624) { mt_reload(mtbuf); mti = 0; }
            b = temper(mtbuf[mti++]) >> 6;
            double u = (a * 67108864.0 + b) * (1.0 / 9007199254740992.0);
            int i = n - 1 - k;
            J[k] = (int)(u * (double)(i + 1));
        }
    } else if (gen == 1) {  /* glibc random() via PHP 5 RAND_RANGE */
        static __thread int32_t r[34 + NMAX + 400];
        uint32_t sd = (uint32_t)seed; if (sd == 0) sd = 1;
        r[0] = (int32_t)sd;
        for (int i = 1; i < 31; i++) {
            int64_t hi = r[i - 1] / 127773, lo = r[i - 1] % 127773;
            int64_t w = 16807 * lo - 2836 * hi; if (w < 0) w += 2147483647; r[i] = (int32_t)w;
        }
        for (int i = 31; i < 34; i++) r[i] = r[i - 31];
        int gi = 34;
        for (int k = 0; k < 310; k++) { r[gi] = (int32_t)((uint32_t)r[gi - 31] + (uint32_t)r[gi - 3]); gi++; }
        /* reuse a sliding window: keep it simple with a big buffer */
        static __thread int32_t big[400 + NMAX];
        for (int q = 0; q < 34 + 310; q++) big[q] = r[q];
        for (int k = 0; k < n - 1; k++) {
            int p = 344 + k;
            big[p] = (int32_t)((uint32_t)big[p - 31] + (uint32_t)big[p - 3]);
            uint32_t rv = ((uint32_t)big[p]) >> 1;
            int nleft = n - 1 - k;
            J[k] = (int)(long)((double)((double)nleft - 0 + 1.0) * ((double)rv / (2147483647.0 + 1.0)));
        }
    } else {                /* d48 / Perl */
        uint64_t x = (((uint64_t)(uint32_t)seed) << 16) | 0x330Eull;
        for (int k = 0; k < n - 1; k++) {
            x = (x * 0x5DEECE66Dull + 0xBull) & 0xFFFFFFFFFFFFull;
            double u = (double)x / 281474976710656.0;
            int index = n - k;              /* index-- : uses n-k, swaps with n-k-1 */
            J[k] = (int)(u * (double)index);
        }
    }
}

static double mi_of(const uint8_t *c, int n)
{
    int J8[64] = {0}, A[8] = {0}, B[8] = {0};
    for (int t = 0; t < n - 1; t++) { J8[c[t] * 8 + c[t + 1]]++; A[c[t]]++; B[c[t + 1]]++; }
    double m = n - 1, s = 0;
    for (int k = 0; k < 64; k++) if (J8[k]) s += J8[k] / m * log(J8[k] * m / ((double)A[k / 8] * B[k % 8]));
    return s;
}

int main(int argc, char **argv)
{
    init_genrand(INIT19650218, 19650218u);
    const char *gn[] = {"py27", "glibc", "d48"};
    int gen = -1; for (int i = 0; i < 3; i++) if (!strcmp(argv[1], gn[i])) gen = i;
    if (argc == 5 && !strcmp(argv[1], "unshuf")) { return 0; }
    uint64_t lo = strtoull(argv[2], 0, 10), hi = strtoull(argv[3], 0, 10);
    FILE *f = fopen(argv[4], "r"); int v; NL = 0;
    while (NL < NMAX && fscanf(f, "%d", &v) == 1) LEN[NL++] = (uint8_t)(v > 8 ? 8 : v) - 1;   /* class 0..7 */
    fclose(f);
    double mu0 = atof(argv[5]), sd0 = atof(argv[6]), zthr = atof(argv[7]);
    omp_set_num_threads(argc > 8 ? atoi(argv[8]) : 2);
    int n = NL;
    long long npass = 0; double zmax = -1e9; uint64_t smax = 0;
    long long zh[40] = {0};
#pragma omp parallel reduction(+:npass)
    {
        static __thread uint32_t V[624][8];
        static __thread uint32_t OUT[2 * NMAX][8];
        uint32_t mt[624]; int J[NMAX]; uint8_t y[NMAX];
        long long lzh[40] = {0}; double lzmax = -1e9; uint64_t lsmax = 0;
        long long nblk = ((long long)hi - (long long)lo + 7) / 8;
#pragma omp for schedule(dynamic, 64)
        for (long long bk = 0; bk < nblk; bk++) {
            long long s0 = (long long)lo + bk * 8;
            if (gen == 0) { uint32_t key[8]; for (int l = 0; l < 8; l++) key[l] = (uint32_t)(s0 + l); init_by_array1_x8(V, key);
                            outputs_x8(V, OUT, 2 * (n - 1)); }
            for (int l = 0; l < 8; l++) {
                long long s = s0 + l; if (s >= (long long)hi) break;
                if (gen == 0) {
                    for (int k = 0; k < n - 1; k++) {
                        uint32_t a = OUT[2 * k][l] >> 5, b = OUT[2 * k + 1][l] >> 6;
                        double u = (a * 67108864.0 + b) * (1.0 / 9007199254740992.0);
                        J[k] = (int)(u * (double)(n - k));
                    }
                } else draws(gen, (uint64_t)s, mt, n, J);
                memcpy(y, LEN, n);
                /* forward: step k (i = n-1-k) swapped x[i], x[J[k]]; undo in reverse order k = n-2 .. 0 */
                for (int k = n - 2; k >= 0; k--) { int i = n - 1 - k, j = J[k]; uint8_t t = y[i]; y[i] = y[j]; y[j] = t; }
                double z = (mi_of(y, n) - mu0) / sd0;
                int b = (int)floor(z + 10); if (b < 0) b = 0; if (b > 39) b = 39; lzh[b]++;
                if (z > lzmax) { lzmax = z; lsmax = (uint64_t)s; }
                if (z >= zthr) {
#pragma omp critical
                    printf("PASS %s %llu z=%.3f\n", gn[gen], (unsigned long long)s, z);
                    npass++;
                }
            }
        }
#pragma omp critical
        { for (int i = 0; i < 40; i++) zh[i] += lzh[i]; if (lzmax > zmax) { zmax = lzmax; smax = lsmax; } }
    }
    printf("SUMMARY gen=%s lo=%llu hi=%llu n=%d passes=%lld zmax=%.3f seed_zmax=%llu zhist(z+10 floor 0..39)=",
           gn[gen], (unsigned long long)lo, (unsigned long long)hi, n, npass, zmax, (unsigned long long)smax);
    for (int i = 0; i < 40; i++) printf("%lld%s", zh[i], i < 39 ? "," : "\n");
    return 0;
}
