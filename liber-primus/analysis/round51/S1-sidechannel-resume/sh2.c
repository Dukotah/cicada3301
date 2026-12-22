/* R51-S1 UNSHUFFLE test v2 (extends round50/L1-spacegen/sh.c; same MI statistic, same z bar).
 * Printed lengths = true lengths after Fisher-Yates shuffle(s) driven by one seeded PRNG.
 * For each seed: invert the shuffle(s), score adjacent length-class MI (classes min(L,8)) as z vs (mu0, sd0).
 *
 * All shuffles: for i = m-1 down to 1: j = DRAW(i+1) in [0, i]; swap(x[i], x[j]).  DRAW per generator:
 *   py27  : Python 2.7 random.shuffle: j = int(random()*(i+1)), random() = res53 of MT init_by_array([seed])
 *   py3   : Python 3.2+ random.shuffle: j = _randbelow(i+1): k = (i+1).bit_length(); r = u32 >> (32-k);
 *           while r >= i+1: redraw.  Seeding = init_by_array([seed]) (same as 2.7 for 0 <= seed < 2^32)
 *   np    : numpy RandomState(seed).shuffle: j = random_interval(i): mask = smear(i); r = u32 & mask;
 *           while r > i: redraw.  Seeding = init_genrand(seed)
 *   glibc : PHP 5 shuffle(): php_rand() = random() after srand(seed); RAND_RANGE j = (i+1.0)*(r/2^31)
 *   d48   : Perl List::Util::shuffle: j = (int)(drand48()*(i+1)) after srand(seed)
 * Unit modes (optional unit file = unit start word indices, first must be 0):
 *   whole  : one shuffle of the whole list (= round50 sh.c)
 *   cont   : each unit shuffled in place, in unit order, ONE continuing stream
 *   reseed : each unit shuffled with the SAME seed re-seeded at the unit start
 * MI is always computed over the whole restored sequence (units keep their positions).
 * Build: gcc -O3 -march=native -fopenmp -o sh2 sh2.c -lm
 * Usage: ./sh2 <gen> <lo> <hi> <lenfile> <mu0> <sd0> <zthr> <threads> [unitfile cont|reseed]
 *        ./sh2 apply <gen> <seed> <lenfile> [unitfile mode]   -> prints the FORWARD-shuffled list (for validation)
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <math.h>
#include <omp.h>

#define NMAX 4096
#define NOUT (2 * NMAX)
static int NL; static uint8_t LEN[NMAX]; static int RAWV[NMAX];
static int NU = 1; static int US[NMAX + 1];   /* unit starts, US[NU] = NL */
static int UMODE = 0;                          /* 0 whole/cont, 1 reseed */
static uint32_t INIT19650218[624];
enum { PY27, PY3, NP, GLIBC, D48 };
static const char *GN[] = {"py27", "py3", "np", "glibc", "d48"};

static void init_genrand1(uint32_t *mt, uint32_t s)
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
static void init_genrand_x8(uint32_t V[624][8], const uint32_t *key)
{
    for (int l = 0; l < 8; l++) V[0][l] = key[l];
    for (int i = 1; i < 624; i++) for (int l = 0; l < 8; l++) V[i][l] = 1812433253u * (V[i - 1][l] ^ (V[i - 1][l] >> 30)) + (uint32_t)i;
}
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

/* raw stream for one seed: R[] (uint64), filled up to need. MT gens: copied from lane buffer. */
static void raw_scalar(int gen, uint64_t seed, uint64_t *R, int need)
{
    if (gen == GLIBC) {
        int32_t r[344 + NOUT];
        uint32_t sd = (uint32_t)seed; if (sd == 0) sd = 1;
        r[0] = (int32_t)sd;
        for (int i = 1; i < 31; i++) {
            int64_t hi = r[i - 1] / 127773, lo = r[i - 1] % 127773;
            int64_t w = 16807 * lo - 2836 * hi; if (w < 0) w += 2147483647; r[i] = (int32_t)w;
        }
        for (int i = 31; i < 34; i++) r[i] = r[i - 31];
        for (int i = 34; i < 344 + need; i++) r[i] = (int32_t)((uint32_t)r[i - 31] + (uint32_t)r[i - 3]);
        for (int k = 0; k < need; k++) R[k] = ((uint32_t)r[344 + k]) >> 1;
    } else { /* D48 */
        uint64_t x = (((uint64_t)(uint32_t)seed) << 16) | 0x330Eull;
        for (int k = 0; k < need; k++) { x = (x * 0x5DEECE66Dull + 0xBull) & 0xFFFFFFFFFFFFull; R[k] = x; }
    }
}

/* draw j in [0, b-1] from raw stream at *p. returns -1 if stream exhausted */
static inline int drawj(int gen, const uint64_t *R, int *p, int nraw, int b)
{
    switch (gen) {
    case PY27: { if (*p + 2 > nraw) return -1;
        uint32_t a = (uint32_t)R[*p] >> 5, c = (uint32_t)R[*p + 1] >> 6; *p += 2;
        double u = (a * 67108864.0 + c) * (1.0 / 9007199254740992.0); return (int)(u * (double)b); }
    case PY3: { int k = 32 - __builtin_clz((unsigned)b); uint32_t r;
        do { if (*p >= nraw) return -1; r = (uint32_t)R[(*p)++] >> (32 - k); } while (r >= (uint32_t)b);
        return (int)r; }
    case NP: { uint32_t mx = (uint32_t)(b - 1), m = mx; m |= m >> 1; m |= m >> 2; m |= m >> 4; m |= m >> 8; m |= m >> 16;
        if (mx == 0) return 0;
        uint32_t r;
        do { if (*p >= nraw) return -1; r = (uint32_t)R[(*p)++] & m; } while (r > mx);
        return (int)r; }
    case GLIBC: { if (*p >= nraw) return -1; uint32_t rv = (uint32_t)R[(*p)++];
        return (int)(long)((double)b * ((double)rv / 2147483648.0)); }
    default: { if (*p >= nraw) return -1; double u = (double)R[(*p)++] / 281474976710656.0; return (int)(u * (double)b); }
    }
}

/* compute swap list (I[k], J[k]) in forward order; returns #swaps or -1 */
static int swaps(int gen, const uint64_t *R, int nraw, int *I, int *J)
{
    int ns = 0, p = 0;
    for (int u = 0; u < NU; u++) {
        int a = US[u], m = US[u + 1] - US[u];
        if (UMODE == 1) p = 0;
        for (int i = m - 1; i >= 1; i--) {
            int j = drawj(gen, R, &p, nraw, i + 1); if (j < 0) return -1;
            I[ns] = a + i; J[ns] = a + j; ns++;
        }
    }
    return ns;
}

static double mi_of(const uint8_t *c, int n)
{
    int J8[64] = {0}, A[8] = {0}, B[8] = {0};
    for (int t = 0; t < n - 1; t++) { J8[c[t] * 8 + c[t + 1]]++; A[c[t]]++; B[c[t + 1]]++; }
    double m = n - 1, s = 0;
    for (int k = 0; k < 64; k++) if (J8[k]) s += J8[k] / m * log(J8[k] * m / ((double)A[k / 8] * B[k % 8]));
    return s;
}

static int gen_of(const char *s) { for (int i = 0; i < 5; i++) if (!strcmp(s, GN[i])) return i; fprintf(stderr, "bad gen\n"); exit(1); }

static void load(const char *lenf, int raw, const char *unitf, const char *mode)
{
    FILE *f = fopen(lenf, "r"); int v; NL = 0;
    while (NL < NMAX && fscanf(f, "%d", &v) == 1) { RAWV[NL] = v; LEN[NL++] = raw ? (uint8_t)v : (uint8_t)(v > 8 ? 8 : v) - 1; }
    fclose(f);
    NU = 1; US[0] = 0;
    if (unitf) {
        f = fopen(unitf, "r"); NU = 0;
        while (fscanf(f, "%d", &v) == 1) US[NU++] = v;
        fclose(f);
        if (US[0] != 0) { fprintf(stderr, "unit file must start at 0\n"); exit(1); }
        UMODE = !strcmp(mode, "reseed");
    }
    US[NU] = NL;
}

/* number of raw outputs needed per seed */
static int nraw_for(int gen)
{
    int steps = 0, maxu = 0;
    for (int u = 0; u < NU; u++) { int m = US[u + 1] - US[u] - 1; if (m > 0) steps += m; if (m > maxu) maxu = m; }
    if (UMODE == 1) steps = maxu;
    if (gen == PY27) return 2 * steps;
    if (gen == PY3 || gen == NP) { int r = 2 * steps + 64; return r > NOUT ? NOUT : r; }
    return steps;
}

/* ---------------- multi-config mode: one seed stream, several (lengths, units, mode, null) configs ---------- */
#define MAXC 16
typedef struct { char name[64]; int NL; uint8_t LEN[NMAX]; int NU; int US[NMAX + 1]; int UMODE; double mu, sd; } Cfg;
static Cfg CF[MAXC]; static int NC = 0;

static int swaps_c(const Cfg *c, int gen, const uint64_t *R, int nraw, int *I, int *J)
{
    int ns = 0, p = 0;
    for (int u = 0; u < c->NU; u++) {
        int a = c->US[u], m = c->US[u + 1] - c->US[u];
        if (c->UMODE == 1) p = 0;
        for (int i = m - 1; i >= 1; i--) {
            int j = drawj(gen, R, &p, nraw, i + 1); if (j < 0) return -1;
            I[ns] = a + i; J[ns] = a + j; ns++;
        }
    }
    return ns;
}

static int multi_main(int argc, char **argv)
{
    /* multi <gen> <lo> <hi> <cfgfile> <zthr> <threads>; cfg line: name lenfile unitfile|- whole|cont|reseed mu sd */
    int gen = gen_of(argv[2]);
    uint64_t lo = strtoull(argv[3], 0, 10), hi = strtoull(argv[4], 0, 10);
    double zthr = atof(argv[6]); omp_set_num_threads(atoi(argv[7]));
    FILE *f = fopen(argv[5], "r"); char nm[64], lf[512], uf[512], md[16]; double mu, sd;
    int nraw = 0;
    while (fscanf(f, "%63s %511s %511s %15s %lf %lf", nm, lf, uf, md, &mu, &sd) == 6) {
        load(lf, 0, strcmp(uf, "-") ? uf : NULL, md);
        Cfg *c = &CF[NC++]; strcpy(c->name, nm); c->NL = NL; memcpy(c->LEN, LEN, NL);
        c->NU = NU; memcpy(c->US, US, sizeof(int) * (NU + 1)); c->UMODE = UMODE; c->mu = mu; c->sd = sd;
        int r = nraw_for(gen); if (r > nraw) nraw = r;
        UMODE = 0;
    }
    fclose(f);
    long long npass = 0, nexh = 0; double zmax[MAXC]; uint64_t smax[MAXC]; long long zh[MAXC][40];
    for (int c = 0; c < NC; c++) { zmax[c] = -1e9; smax[c] = 0; memset(zh[c], 0, sizeof zh[c]); }
#pragma omp parallel reduction(+:npass,nexh)
    {
        static __thread uint32_t V[624][8];
        static __thread uint32_t OUT[NOUT][8];
        static __thread uint64_t R[NOUT];
        static __thread int I[NMAX * 2], J[NMAX * 2];
        uint8_t y[NMAX];
        long long lzh[MAXC][40]; double lzmax[MAXC]; uint64_t lsmax[MAXC];
        for (int c = 0; c < NC; c++) { lzmax[c] = -1e9; lsmax[c] = 0; memset(lzh[c], 0, sizeof lzh[c]); }
        long long nblk = ((long long)hi - (long long)lo + 7) / 8;
#pragma omp for schedule(dynamic, 64)
        for (long long bk = 0; bk < nblk; bk++) {
            long long s0 = (long long)lo + bk * 8;
            if (gen <= NP) {
                uint32_t key[8]; for (int l = 0; l < 8; l++) key[l] = (uint32_t)(s0 + l);
                if (gen == NP) init_genrand_x8(V, key); else init_by_array1_x8(V, key);
                outputs_x8(V, OUT, nraw);
            }
            for (int l = 0; l < 8; l++) {
                long long s = s0 + l; if (s >= (long long)hi) break;
                if (gen <= NP) for (int t = 0; t < nraw; t++) R[t] = OUT[t][l];
                else raw_scalar(gen, (uint64_t)s, R, nraw);
                for (int c = 0; c < NC; c++) {
                    const Cfg *C = &CF[c];
                    int ns = swaps_c(C, gen, R, nraw, I, J);
                    if (ns < 0) { nexh++; continue; }
                    memcpy(y, C->LEN, C->NL);
                    for (int k = ns - 1; k >= 0; k--) { uint8_t t = y[I[k]]; y[I[k]] = y[J[k]]; y[J[k]] = t; }
                    double z = (mi_of(y, C->NL) - C->mu) / C->sd;
                    int b = (int)floor(z + 10); if (b < 0) b = 0; if (b > 39) b = 39; lzh[c][b]++;
                    if (z > lzmax[c]) { lzmax[c] = z; lsmax[c] = (uint64_t)s; }
                    if (z >= zthr) {
#pragma omp critical
                        { printf("PASS %s %llu %s z=%.3f\n", GN[gen], (unsigned long long)s, C->name, z); fflush(stdout); }
                        npass++;
                    }
                }
            }
        }
#pragma omp critical
        for (int c = 0; c < NC; c++) { for (int i = 0; i < 40; i++) zh[c][i] += lzh[c][i]; if (lzmax[c] > zmax[c]) { zmax[c] = lzmax[c]; smax[c] = lsmax[c]; } }
    }
    for (int c = 0; c < NC; c++) {
        printf("CFG %s gen=%s lo=%llu hi=%llu n=%d units=%d zmax=%.3f seed_zmax=%llu zhist=", CF[c].name, GN[gen],
               (unsigned long long)lo, (unsigned long long)hi, CF[c].NL, CF[c].NU, zmax[c], (unsigned long long)smax[c]);
        for (int i = 0; i < 40; i++) printf("%lld%s", zh[c][i], i < 39 ? "," : "\n");
    }
    printf("SUMMARY multi gen=%s lo=%llu hi=%llu configs=%d passes=%lld exhausted=%lld\n", GN[gen], (unsigned long long)lo,
           (unsigned long long)hi, NC, npass, nexh);
    return 0;
}

int main(int argc, char **argv)
{
    init_genrand1(INIT19650218, 19650218u);
    if (argc >= 8 && !strcmp(argv[1], "multi")) return multi_main(argc, argv);
    if (argc >= 5 && !strcmp(argv[1], "apply")) {  /* forward shuffle of the raw values in lenfile */
        int gen = gen_of(argv[2]); uint64_t seed = strtoull(argv[3], 0, 10);
        load(argv[4], 1, argc > 6 ? argv[5] : NULL, argc > 6 ? argv[6] : "cont");
        static uint64_t R[NOUT]; int nraw = nraw_for(gen);
        if (gen <= NP) {
            static uint32_t V[624][8]; static uint32_t OUT[NOUT][8]; uint32_t key[8];
            for (int l = 0; l < 8; l++) key[l] = (uint32_t)seed;
            if (gen == NP) init_genrand_x8(V, key); else init_by_array1_x8(V, key);
            outputs_x8(V, OUT, nraw); for (int t = 0; t < nraw; t++) R[t] = OUT[t][0];
        } else raw_scalar(gen, seed, R, nraw);
        static int I[NMAX * 2], J[NMAX * 2];
        int ns = swaps(gen, R, nraw, I, J); if (ns < 0) { fprintf(stderr, "exhausted\n"); return 1; }
        for (int k = 0; k < ns; k++) { int t = RAWV[I[k]]; RAWV[I[k]] = RAWV[J[k]]; RAWV[J[k]] = t; }
        for (int i = 0; i < NL; i++) printf("%d\n", RAWV[i]);
        return 0;
    }
    if (argc < 9) { fprintf(stderr, "usage\n"); return 1; }
    int gen = gen_of(argv[1]);
    uint64_t lo = strtoull(argv[2], 0, 10), hi = strtoull(argv[3], 0, 10);
    load(argv[4], 0, argc > 10 ? argv[9] : NULL, argc > 10 ? argv[10] : "cont");
    double mu0 = atof(argv[5]), sd0 = atof(argv[6]), zthr = atof(argv[7]);
    omp_set_num_threads(atoi(argv[8]));
    int n = NL, nraw = nraw_for(gen);
    long long npass = 0, nexh = 0; double zmax = -1e9; uint64_t smax = 0;
    long long zh[40] = {0};
#pragma omp parallel reduction(+:npass,nexh)
    {
        static __thread uint32_t V[624][8];
        static __thread uint32_t OUT[NOUT][8];
        static __thread uint64_t R[NOUT];
        static __thread int I[NMAX * 2], J[NMAX * 2];
        uint8_t y[NMAX];
        long long lzh[40] = {0}; double lzmax = -1e9; uint64_t lsmax = 0;
        long long nblk = ((long long)hi - (long long)lo + 7) / 8;
#pragma omp for schedule(dynamic, 64)
        for (long long bk = 0; bk < nblk; bk++) {
            long long s0 = (long long)lo + bk * 8;
            if (gen <= NP) {
                uint32_t key[8]; for (int l = 0; l < 8; l++) key[l] = (uint32_t)(s0 + l);
                if (gen == NP) init_genrand_x8(V, key); else init_by_array1_x8(V, key);
                outputs_x8(V, OUT, nraw);
            }
            for (int l = 0; l < 8; l++) {
                long long s = s0 + l; if (s >= (long long)hi) break;
                if (gen <= NP) for (int t = 0; t < nraw; t++) R[t] = OUT[t][l];
                else raw_scalar(gen, (uint64_t)s, R, nraw);
                int ns = swaps(gen, R, nraw, I, J);
                if (ns < 0) { nexh++; continue; }
                memcpy(y, LEN, n);
                for (int k = ns - 1; k >= 0; k--) { uint8_t t = y[I[k]]; y[I[k]] = y[J[k]]; y[J[k]] = t; }
                double z = (mi_of(y, n) - mu0) / sd0;
                int b = (int)floor(z + 10); if (b < 0) b = 0; if (b > 39) b = 39; lzh[b]++;
                if (z > lzmax) { lzmax = z; lsmax = (uint64_t)s; }
                if (z >= zthr) {
#pragma omp critical
                    { printf("PASS %s %llu z=%.3f\n", GN[gen], (unsigned long long)s, z); fflush(stdout); }
                    npass++;
                }
            }
        }
#pragma omp critical
        { for (int i = 0; i < 40; i++) zh[i] += lzh[i]; if (lzmax > zmax) { zmax = lzmax; smax = lsmax; } }
    }
    printf("SUMMARY gen=%s lo=%llu hi=%llu n=%d units=%d umode=%s passes=%lld exhausted=%lld zmax=%.3f seed_zmax=%llu zhist(z+10 floor 0..39)=",
           GN[gen], (unsigned long long)lo, (unsigned long long)hi, n, NU, NU == 1 ? "whole" : (UMODE ? "reseed" : "cont"),
           npass, nexh, zmax, (unsigned long long)smax);
    for (int i = 0; i < 40; i++) printf("%lld%s", zh[i], i < 39 ? "," : "\n");
    return 0;
}
