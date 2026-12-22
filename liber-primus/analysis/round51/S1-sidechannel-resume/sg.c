/* R50-L1 SPACE-GEN: table-free exact seed test for "LP2's printed word lengths are PRNG output".
 *
 * For each seed of a generator, the draw stream d_0, d_1, ... (uint64 keys, monotone in the
 * generator's float/int output) is tested against the length sequence L_0, L_1, ...:
 *
 *  INTERVAL test (any CDF / inverse-table / randint / scaled draw, ANY ordering of the table):
 *     lengths are a step function of the draw  =>  sorted by draw, each length value occupies ONE
 *     contiguous block.  E = (#runs in draw-sorted length sequence) - (#distinct lengths).
 *     True seed: E = 0 (+<=2 per mis-transcribed length).  E is non-decreasing as words are added,
 *     so we stop as soon as E > TI.  Words d_o .. d_{o+KI-1} (offset o = draws skipped first).
 *  BIN test (table[int(u*n)] / random.choice(list of n) / table[r % n], unsorted table):
 *     lengths are a function of the bin index.  Greedy violation count over KB words; stop at > TB.
 *     'scale' bins: (key*n) >> B;  'mod' bins (integer generators only): key % n.
 *
 * Interleaving models (mode):
 *   0  OWN: length i uses draw o+i              (own instance, or lengths drawn first, or after o draws)
 *   1  WORD-THEN-KEY: per word, 1 length draw then L key draws (one draw per rune, no key redraws)
 *   2  KEY-THEN-WORD: per word, L key draws then 1 length draw
 *   modes 1/2 only for the interval test, prefix KI words, offset o.
 *
 * Generators (key, bit width B):
 *   py27   Python 2.7/3.x random.seed(int s) (init_by_array([s])) + random(): key=(a>>5)<<26|(b>>6), B=53
 *   mtg53  MT19937 init_genrand(s) + res53 (numpy.random.seed(s).random_sample, Ruby, ...), B=53
 *   mt32   MT19937 init_genrand(s) raw 32-bit (C++ std::mt19937, mt_rand PHP>=7.1 >>1 is a subset), B=32
 *   php5   PHP 5 mt_srand(s) legacy twist, mt_rand() = out>>1, B=31
 *   d48    drand48 / Perl srand(s): x=(s<<16)|0x330E, key = x (48 bits), B=48
 *   glibc  srandom(s); random(), B=31
 *   bash42 bash 4.2 LP64 $RANDOM (with its anti-repeat wrapper), RANDOM=s, B=15
 *   bash50 bash 5.0 $RANDOM (Lehmer), B=15
 *   msvc   MSVC rand(): s=s*214013+2531011, (s>>16)&0x7fff, B=15
 *
 * Build (WSL): gcc -O3 -march=native -fopenmp -o sg sg.c
 * Usage: ./sg <gen> <lo> <hi> <lenfile> <mode> <O_int> <O_bin> [nthreads]
 *   prints "PASS gen seed mode test n off score" lines and a final "SUMMARY" line.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <omp.h>

#define KI 64
#define TI 3
#define KB 256
#define TB 3
#define MAXD 8192
#define NNS 64

static int NL; static uint8_t LEN[4096];
static int NSET[NNS]; static int nn = 0;

/* ------------------------------------------------------------------ generators */
typedef struct {
    int gen; uint32_t mt[624]; int mti; int legacy;   /* MT family */
    uint64_t x;                                         /* d48 / lcg / bash */
    int32_t gr[34 + MAXD * 2]; int gi;                  /* glibc ring (simple array) */
    int last;                                           /* bash anti-repeat */
    uint64_t key[MAXD]; int filled;
} G;

enum { PY27, MTG53, MT32, PHP5, D48, GLIBC, BASH42, BASH50, MSVC };
static const char *GN[] = {"py27", "mtg53", "mt32", "php5", "d48", "glibc", "bash42", "bash50", "msvc"};
static const int GB[] = {53, 53, 32, 31, 48, 31, 15, 15, 15};
static const int GINT[] = {0, 0, 1, 1, 0, 1, 1, 1, 1};

static uint32_t INIT19650218[624];
#define TW(m, u, v) ((m) ^ ((((u) & 0x80000000u) | ((v) & 0x7fffffffu)) >> 1) ^ ((((legacy ? (u) : (v)) & 1u)) ? 0x9908b0dfu : 0u))

static void init_genrand(uint32_t *mt, uint32_t s)
{
    mt[0] = s;
    for (int i = 1; i < 624; i++) mt[i] = 1812433253u * (mt[i - 1] ^ (mt[i - 1] >> 30)) + (uint32_t)i;
}

static void init_by_array1(uint32_t *mt, uint32_t key)
{
    memcpy(mt, INIT19650218, sizeof INIT19650218);
    int i = 1;
    for (int k = 624; k; k--) {
        mt[i] = (mt[i] ^ ((mt[i - 1] ^ (mt[i - 1] >> 30)) * 1664525u)) + key; /* + key[0] + j(=0) */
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

/* 8-lane seeding (auto-vectorised): state layout V[i][lane] */
static void init_by_array1_x8(uint32_t V[624][8], const uint32_t *key)
{
    for (int i = 0; i < 624; i++) for (int l = 0; l < 8; l++) V[i][l] = INIT19650218[i];
    int i = 1;
    for (int k = 624; k; k--) {
        for (int l = 0; l < 8; l++) V[i][l] = (V[i][l] ^ ((V[i - 1][l] ^ (V[i - 1][l] >> 30)) * 1664525u)) + key[l];
        i++;
        if (i >= 624) { for (int l = 0; l < 8; l++) V[0][l] = V[623][l]; i = 1; }
    }
    for (int k = 623; k; k--) {
        for (int l = 0; l < 8; l++) V[i][l] = (V[i][l] ^ ((V[i - 1][l] ^ (V[i - 1][l] >> 30)) * 1566083941u)) - (uint32_t)i;
        i++;
        if (i >= 624) { for (int l = 0; l < 8; l++) V[0][l] = V[623][l]; i = 1; }
    }
    for (int l = 0; l < 8; l++) V[0][l] = 0x80000000u;
}
static void init_genrand_x8(uint32_t V[624][8], const uint32_t *key)
{
    for (int l = 0; l < 8; l++) V[0][l] = key[l];
    for (int i = 1; i < 624; i++) for (int l = 0; l < 8; l++) V[i][l] = 1812433253u * (V[i - 1][l] ^ (V[i - 1][l] >> 30)) + (uint32_t)i;
}

/* on-demand in-place twist: output i of a block is twisted only when first read. Identical to the batch
 * reload because the batch reload is itself a sequential in-place pass (new[i] reads old[i], old[i+1] and
 * mt[(i+397)%624], which is old for i<227 and already-new for i>=227; mt[623] reads new mt[0]). */
static inline uint32_t mt_next(G *g)
{
    if (g->mti >= 624) g->mti = 0;
    int i = g->mti++;
    int legacy = g->legacy;
    uint32_t *mt = g->mt;
    uint32_t y;
    if (i < 227) y = TW(mt[i + 397], mt[i], mt[i + 1]);
    else if (i < 623) y = TW(mt[i - 227], mt[i], mt[i + 1]);
    else y = TW(mt[396], mt[623], mt[0]);
    mt[i] = y;
    y ^= y >> 11; y ^= (y << 7) & 0x9d2c5680u; y ^= (y << 15) & 0xefc60000u; y ^= y >> 18;
    return y;
}

static inline uint32_t bash42_step(uint64_t *s)
{
    if (*s == 0) *s = 123459876ull;
    uint64_t h = *s / 127773ull, l = *s % 127773ull;
    *s = 16807ull * l - 2836ull * h;   /* LP64 unsigned wrap, negative correction compiled out */
    return (uint32_t)(*s & 32767ull);
}

static inline uint32_t bash50_step(uint64_t *s)
{
    uint32_t r = (uint32_t)*s;
    if (r == 0) r = 123459876u;
    int32_t h = (int32_t)(r / 127773u), l = (int32_t)(r - 127773u * (uint32_t)h);
    int32_t t = (int32_t)(16807u * (uint32_t)l - 2836u * (uint32_t)h);
    if (t < 0) t += 0x7fffffff;
    *s = (uint32_t)t;
    return (uint32_t)t & 32767u;
}

static void gseed_lane(G *g, int gen, uint32_t V[624][8], int l)
{
    g->gen = gen; g->filled = 0; g->mti = 624; g->legacy = (gen == PHP5);
    for (int i = 0; i < 624; i++) g->mt[i] = V[i][l];
}

static void gseed(G *g, int gen, uint64_t s)
{
    g->gen = gen; g->filled = 0;
    switch (gen) {
    case PY27: init_by_array1(g->mt, (uint32_t)s); g->mti = 624; g->legacy = 0; break;
    case MTG53: case MT32: init_genrand(g->mt, (uint32_t)s); g->mti = 624; g->legacy = 0; break;
    case PHP5: init_genrand(g->mt, (uint32_t)s); g->mti = 624; g->legacy = 1; break;
    case D48: g->x = (((uint64_t)(uint32_t)s) << 16) | 0x330Eull; break;
    case GLIBC: {
        int32_t *r = g->gr; uint32_t sd = (uint32_t)s; if (sd == 0) sd = 1;
        r[0] = (int32_t)sd;
        for (int i = 1; i < 31; i++) {
            int64_t hi = r[i - 1] / 127773, lo = r[i - 1] % 127773;
            int64_t w = 16807 * lo - 2836 * hi; if (w < 0) w += 2147483647; r[i] = (int32_t)w;
        }
        for (int i = 31; i < 34; i++) r[i] = r[i - 31];
        g->gi = 34;
        for (int k = 0; k < 310; k++) { r[g->gi] = (int32_t)((uint32_t)r[g->gi - 31] + (uint32_t)r[g->gi - 3]); g->gi++; }
        break; }
    case BASH42: case BASH50: g->x = s; g->last = 0; break;   /* sbrand: rseed = s, last_random_value = 0 */
    case MSVC: g->x = (uint32_t)s; break;
    }
}

static inline uint64_t gdraw(G *g)
{
    switch (g->gen) {
    case PY27: case MTG53: { uint32_t a = mt_next(g) >> 5, b = mt_next(g) >> 6; return ((uint64_t)a << 26) | b; }
    case MT32: return mt_next(g);
    case PHP5: return mt_next(g) >> 1;
    case D48: g->x = (g->x * 0x5DEECE66Dull + 0xBull) & 0xFFFFFFFFFFFFull; return g->x;
    case GLIBC: { int32_t *r = g->gr; r[g->gi] = (int32_t)((uint32_t)r[g->gi - 31] + (uint32_t)r[g->gi - 3]);
                  uint32_t o = ((uint32_t)r[g->gi]) >> 1; g->gi++; return o; }
    case BASH42: { uint32_t v; do v = bash42_step(&g->x); while ((int)v == g->last); g->last = v; return v; }
    case BASH50: { uint32_t v; do v = bash50_step(&g->x); while ((int)v == g->last); g->last = v; return v; }
    case MSVC: g->x = (uint32_t)(g->x * 214013u + 2531011u); return (g->x >> 16) & 0x7fff;
    }
    return 0;
}

static inline uint64_t K(G *g, int i)
{
    while (g->filled <= i) g->key[g->filled++] = gdraw(g);
    return g->key[i];
}

/* ------------------------------------------------------------------ tests */
/* interval test over a list of draw indices idx[0..k) vs lengths LEN[w0..]. returns words survived (k if pass) and E */
static int interval_test(G *g, const int *idx, int k, int *Eout)
{
    uint64_t su[KI]; uint8_t sl[KI]; int m = 0, R = 0; uint32_t D = 0;
    for (int w = 0; w < k; w++) {
        uint64_t u = K(g, idx[w]); uint8_t L = LEN[w];
        int pos = m; while (pos > 0 && su[pos - 1] > u) pos--;
        if (m == 0) R = 1;
        else if (pos == 0) R += (sl[0] != L);
        else if (pos == m) R += (sl[m - 1] != L);
        else R += (sl[pos - 1] != L) + (L != sl[pos]) - (sl[pos - 1] != sl[pos]);
        memmove(su + pos + 1, su + pos, (m - pos) * sizeof(uint64_t));
        memmove(sl + pos + 1, sl + pos, (m - pos));
        su[pos] = u; sl[pos] = L; m++;
        D |= 1u << L;
        int E = R - __builtin_popcount(D);
        if (E > TI) { *Eout = E; return w; }
        *Eout = E;
    }
    return k;
}

static int bin_test(G *g, int off, int n, int bits, int modbins, int *Vout)
{
    uint8_t tab[1024]; memset(tab, 0, n);
    int V = 0;
    for (int w = 0; w < KB; w++) {
        uint64_t u = K(g, off + w);
        unsigned b = modbins ? (unsigned)(u % (uint64_t)n) : (unsigned)((u * (uint64_t)n) >> bits);
        if (!tab[b]) tab[b] = LEN[w];
        else if (tab[b] != LEN[w]) { if (++V > TB) { *Vout = V; return w; } }
    }
    *Vout = V;
    return KB;
}

int main(int argc, char **argv)
{
    if (argc == 5 && !strcmp(argv[1], "dump")) {   /* dump <gen> <seed> <n>: first n draw keys */
        int gd = -1; for (int i = 0; i < 9; i++) if (!strcmp(argv[2], GN[i])) gd = i;
        init_genrand(INIT19650218, 19650218u);
        G *g = malloc(sizeof(G)); gseed(g, gd, strtoull(argv[3], 0, 10));
        int n = atoi(argv[4]); for (int i = 0; i < n; i++) printf("%llu\n", (unsigned long long)K(g, i));
        return 0;
    }
    if (argc < 8) { fprintf(stderr, "usage\n"); return 1; }
    int gen = -1;
    for (int i = 0; i < 9; i++) if (!strcmp(argv[1], GN[i])) gen = i;
    if (gen < 0) { fprintf(stderr, "bad gen\n"); return 1; }
    uint64_t lo = strtoull(argv[2], 0, 10), hi = strtoull(argv[3], 0, 10);
    FILE *f = fopen(argv[4], "r"); int v; NL = 0;
    while (NL < 4096 && fscanf(f, "%d", &v) == 1) LEN[NL++] = (uint8_t)(v > 31 ? 31 : v);
    fclose(f);
    int mode = atoi(argv[5]), OI = atoi(argv[6]), OB = atoi(argv[7]);
    int nth = argc > 8 ? atoi(argv[8]) : 2;
    omp_set_num_threads(nth);
    for (int n = 8; n <= 40; n++) NSET[nn++] = n;
    int extra[] = {48, 50, 64, 80, 96, 100, 128, 200, 256};
    for (unsigned i = 0; i < sizeof extra / sizeof *extra; i++) NSET[nn++] = extra[i];
    init_genrand(INIT19650218, 19650218u);
    int bits = GB[gen], isint = GINT[gen];
    long long npass = 0, ntest_i = 0, ntest_b = 0;
    long long hist_i[KI + 1] = {0};

#pragma omp parallel reduction(+:npass,ntest_i,ntest_b)
    {
        G *g = malloc(sizeof(G));
        int idx[KI];
        long long lh[KI + 1] = {0};
        static __thread uint32_t V[624][8];
        int ismt = (gen == PY27 || gen == MTG53 || gen == MT32 || gen == PHP5);
        long long nblk = ((long long)hi - (long long)lo + 7) / 8;
#pragma omp for schedule(dynamic, 512)
        for (long long bk = 0; bk < nblk; bk++) {
          long long s0 = (long long)lo + bk * 8;
          if (ismt) {
            uint32_t key[8]; for (int l = 0; l < 8; l++) key[l] = (uint32_t)(s0 + l);
            if (gen == PY27) init_by_array1_x8(V, key); else init_genrand_x8(V, key);
          }
          for (int l = 0; l < 8; l++) {
            long long s = s0 + l;
            if (s >= (long long)hi) break;
            if (ismt) gseed_lane(g, gen, V, l); else gseed(g, gen, (uint64_t)s);
            for (int o = 0; o < OI; o++) {
                int p = o;
                for (int w = 0; w < KI; w++) {
                    if (mode == 0) idx[w] = o + w;
                    else if (mode == 1) { idx[w] = p; p += 1 + LEN[w]; }
                    else { p += LEN[w]; idx[w] = p; p += 1; }
                }
                int E, sv = interval_test(g, idx, KI, &E);
                ntest_i++; lh[sv]++;
                if (sv == KI) {
#pragma omp critical
                    printf("PASS %s %llu mode%d interval 0 %d E=%d\n", GN[gen], (unsigned long long)s, mode, o, E);
                    npass++;
                }
            }
            if (mode == 0) for (int o = 0; o < OB; o++) for (int mb = 0; mb <= isint; mb++) for (int j = 0; j < nn; j++) {
                int V2, sv = bin_test(g, o, NSET[j], bits, mb, &V2);
                ntest_b++;
                if (sv == KB) {
#pragma omp critical
                    printf("PASS %s %llu mode0 %s %d %d V=%d\n", GN[gen], (unsigned long long)s, mb ? "modbin" : "bin", NSET[j], o, V2);
                    npass++;
                }
            }
          }
        }
#pragma omp critical
        for (int i = 0; i <= KI; i++) hist_i[i] += lh[i];
        free(g);
    }
    printf("SUMMARY gen=%s lo=%llu hi=%llu mode=%d OI=%d OB=%d interval_tests=%lld bin_tests=%lld passes=%lld survive_hist=",
           GN[gen], (unsigned long long)lo, (unsigned long long)hi, mode, OI, OB, ntest_i, ntest_b, npass);
    for (int i = 0; i <= KI; i++) printf("%lld%s", hist_i[i], i < KI ? "," : "\n");
    return 0;
}
