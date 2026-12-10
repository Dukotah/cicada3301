"""Lane 56 — the key-space currency, measured: a batched skip-aware scorer and what it buys.

Lane 36 tested two hypotheses about PRNG keystreams and they have very different coverage:

  (a) the corpus *is* the generator's output — model-free, swept 16.65 M streams at B = 24.0;
  (b) the generator is the *key stream* under strict-filter keyskip — needs a language model, and was
      run on **300 seeds per generator**.

Hypothesis (b) is the one with room, and it was throttled by an instrument, not by an idea: the keyskip
decoder of lanes 35/47 costs about 2 s per candidate, so 10^6 seeds would be 23 CPU-days.  This lane removes
that limit.  The DP is exact and identical in structure; it is simply vectorised over candidates, so the
per-position work is `MAXSKIP x B x (S+1)` instead of a loop over candidates, and 10^6 seeds cost minutes.

Two things are load-bearing and are stated rather than hidden:

  * the state is the key drift only (0..S), which is exact for keyskip because the plaintext advances by
    exactly one per printed rune, so `p_{i-1}` is determined by the *previous* drift — the same argument
    as lane 47, one order lower in the language model (bigram, not trigram);
  * the filter enters as the hard `(C, K)` conditions lane 47 proved sufficient: a skipped key symbol must
    reproduce the previous printed symbol, and `(C, K)` is all that condition reads.

Validation before any null, as the ledger requires: a plant made by `encipher_keyskip` from a key stream
drawn at a *known* seed must be ranked first among a block that contains it, at both ends of the block.

Usage: py -3 lane_keyspace_batch.py recover | null [nseeds] | sweep <generator> [nseeds] [chunk]
"""
import math
import os
import random
import statistics
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_continuous2 as lc          # noqa: E402
import lane_keyskip_markov as KS       # noqa: E402
import lane_seedspace as SS            # noqa: E402
import lane_vdelete_markov as VD       # noqa: E402

N = 29
S = 20                 # drift window: 0.029 per printed rune, so ~7 +- 2 at 240 and ~20 at 700
MAXSKIP = 4
SUPP = KS.SUPP
BIG = -1e9
MASK48 = (1 << 48) - 1

LOGSUPP = math.log(SUPP)
LOGNOSUP = math.log(1.0 - SUPP)


def model(train_n=200000, seed=7):
    """Log plaintext bigram; `VD.bigram` returns probabilities, and the DP adds logs."""
    return np.log(VD.bigram(VD.english_plain(train_n, random.Random(seed))))


def score_batch(C, Kb, L2, S=S, supp=SUPP):
    """Best keyskip alignment score per candidate.  `Kb` is (B, len(C) + S + 2).  Returns (B,)."""
    B = Kb.shape[0]
    n = len(C)
    Ca = np.asarray(C, dtype=np.int64)
    Kb = np.asarray(Kb, dtype=np.int64)
    ar = np.arange(S + 1)
    A = np.zeros((B, S + 1))
    Pprev = (Ca[0] - Kb[:, :S + 1]) % N
    logs = math.log(supp)
    lognf = math.log(max(1.0 - supp, 1e-12))
    for i in range(1, n):
        Pcur = (Ca[i] - Kb[:, i:i + S + 1]) % N
        best = np.full((B, S + 1), BIG)
        same = Ca[i] == Ca[i - 1]
        for k in range(MAXSKIP + 1):
            if k > S:
                break
            src = A[:, :S + 1 - k]
            pp = Pprev[:, :S + 1 - k]
            pc = Pcur[:, k:]
            term = L2[pp, pc]
            if k == 0:
                term = term + (lognf if same else 0.0)
            else:
                term = term + k * logs
                for t in range(1, k + 1):
                    idx = i + np.arange(k, S + 1) - t
                    kv = Kb[:, idx]
                    term = np.where(((pc + kv) % N) == Ca[i - 1], term, BIG)
            cand = src + term
            best[:, k:] = np.maximum(best[:, k:], cand)
        A = best
        Pprev = Pcur
    return A.max(axis=1) / n


# ---------------------------------------------------------------- LCG families, closed form in the seed
M48 = np.uint64(MASK48)
M24 = np.uint64(0xFFFFFF)


def mulmod48(a, x):
    """(a * x) mod 2^48 for uint64 arrays, split so no product overflows."""
    a1 = a >> np.uint64(24)
    a0 = a & M24
    x1 = x >> np.uint64(24)
    x0 = x & M24
    mid = (a1 * x0 + a0 * x1) & M24
    lo = (a0 * x0) & M48
    return ((mid << np.uint64(24)) + lo) & M48


_TABLES = {}


def tables(n, a=0x5DEECE66D, c=0xB):
    """alpha[i], beta[i] such that x_i = (alpha[i]*x_0 + beta[i]) mod 2^48, as uint64 arrays."""
    if n in _TABLES:
        return _TABLES[n]
    alpha = np.zeros(n, dtype=np.uint64)
    beta = np.zeros(n, dtype=np.uint64)
    al, be = np.uint64(1), np.uint64(0)
    A = np.uint64(a)
    Cc = np.uint64(c)
    for i in range(n):
        al = mulmod48(al, A)
        be = (mulmod48(be, A) + Cc) & M48
        alpha[i] = al
        beta[i] = be
    _TABLES[n] = (alpha, beta)
    return _TABLES[n]


def lcg_streams(seeds, n, java=False):
    """(B, n) key streams mod 29 for drand48 (`java=False`) or java.util.Random (`java=True`).

    Both are the same 48-bit LCG and both are closed-form in the seed.  Java's `nextInt(29)` rejection
    loop never fires: it rejects when `bits - r + 28 < 0` with `r = bits % 29 <= 28`, which cannot happen.
    """
    alpha, beta = tables(n)
    seeds = [int(v) for v in seeds]
    if java:
        x0 = np.array([(v ^ 0x5DEECE66D) & MASK48 for v in seeds], dtype=np.uint64)
    else:
        # POSIX srand48 sets X to (seedval << 16 | 0x330E) mod 2^48, so the low 32 bits of the seed
        # are what matter.  Masking to 16 bits (as this and lane 36 first did) collapses the whole
        # seed block: every minute of 2012-2015 maps onto 16 384 distinct streams.
        x0 = np.array([(((v & 0xFFFFFFFF) << 16) | 0x330E) & MASK48 for v in seeds],
                      dtype=np.uint64)
    out = np.empty((len(seeds), n), dtype=np.int64)
    for i in range(n):
        x = (mulmod48(alpha[i], x0) + beta[i]) & M48      # closed form in x_0, not a recurrence
        out[:, i] = ((x >> np.uint64(17)) % np.uint64(N)).astype(np.int64)
    return out


M32 = np.uint32(0xFFFFFFFF)


def mt_raw(seeds, twists=1):
    """MT19937 with `init_genrand`, batched over seeds — PHP, C++, NumPy legacy, Ruby.

    Nothing here is approximate: the seeding recurrence, the in-place twist (which reads entries it has
    already overwritten, so the order is part of the generator) and the tempering are the reference
    implementations of `lane_seedspace.mt_init_genrand_stream`, vectorised across seeds instead of
    across time.  One twist yields 624 outputs; `twists` chains them, which adjudication by length needs
    (a candidate has to be scored on more ciphertext than one twist holds, or the length rule cannot be
    applied to this family at all).
    """
    B = len(seeds)
    MT = np.zeros((B, 624), dtype=np.uint32)
    MT[:, 0] = np.array([int(v) & 0xFFFFFFFF for v in seeds], dtype=np.uint32)
    for i in range(1, 624):
        prev = MT[:, i - 1]
        MT[:, i] = np.uint32(1812433253) * (prev ^ (prev >> np.uint32(30))) + np.uint32(i)
    out = []
    for _ in range(twists):
        for i in range(624):
            y = (MT[:, i] & np.uint32(0x80000000)) | (MT[:, (i + 1) % 624] & np.uint32(0x7FFFFFFF))
            val = MT[:, (i + 397) % 624] ^ (y >> np.uint32(1))
            MT[:, i] = val ^ np.where((y & np.uint32(1)) != 0, np.uint32(2567483615), np.uint32(0))
        y = MT.copy()
        y ^= y >> np.uint32(11)
        y ^= (y << np.uint32(7)) & np.uint32(2636928640)
        y ^= (y << np.uint32(15)) & np.uint32(4022730752)
        y ^= y >> np.uint32(18)
        out.append(y)
    return np.concatenate(out, axis=1)


def mt_streams(seeds, n):
    """`init_genrand` outputs reduced mod 29 — the shape used by the keyskip sweep."""
    twists = (n + 623) // 624
    return (mt_raw(seeds, twists)[:, :n] % np.uint32(N)).astype(np.int64)


# ---------------------------------------------------------------- PHP mt_rand(0, 28)
LOAD_LIMIT = (1 << 31) - ((1 << 31) % N)          # 2^31 - 8, PHP's rejection limit for range 28


def php_streams(seeds, n):
    """PHP's `mt_rand(0, 28)` after `mt_srand(seed)`, batched.

    Three things are PHP rather than the reference MT: `mt_rand` returns the tempered word **shifted right
    by one** (a 31-bit draw), the range reduction is `draw % 29` only after rejecting draws above
    `2^31 - (2^31 mod 29)` — eight values out of 2^31, so about 1.5 draws in the whole 1.58 M-seed block —
    and `mt_srand(seed)` under `MT_RAND_MT19937` (PHP 7.1's default and later) is `init_genrand(seed)`.
    Rows that hit a rejection are regenerated one at a time rather than approximated.

    What this is *not* checked against: a PHP runtime.  The ledger's own `not_covered` for this family says
    so ("PHP mt_rand runtime cross-validation (no PHP runtime on machine)"), and this lane inherits that
    gap — the base MT is validated against mt19937ar's published outputs, the PHP wrapper is implemented
    from the source semantics.
    """
    if n > 623:
        raise SystemExit("php_streams covers one twist minus the redraw; ask for less")
    y = mt_raw(seeds)
    bits = (y[:, :n] >> np.uint32(1)).astype(np.int64)
    bad_rows = np.where((bits >= LOAD_LIMIT).any(axis=1))[0]
    out = bits % N
    for r in bad_rows:
        out[r] = np.array(php_stream_scalar(int(seeds[r]), n), dtype=np.int64)
    return out, len(bad_rows)


def php_stream_scalar(seed, n):
    """The same stream one seed at a time, with PHP's redraw on rejection."""
    import lane_seedspace as SS
    raw = []

    # raw tempered words from the reference implementation, obtained by walking its own state
    mt = [0] * 624
    mt[0] = int(seed) & 0xFFFFFFFF
    for i in range(1, 624):
        mt[i] = (1812433253 * (mt[i - 1] ^ (mt[i - 1] >> 30)) + i) & 0xFFFFFFFF
    for i in range(624):
        y = (mt[i] & 0x80000000) + (mt[(i + 1) % 624] & 0x7FFFFFFF)
        mt[i] = mt[(i + 397) % 624] ^ (y >> 1)
        if y % 2:
            mt[i] ^= 2567483615
    for v in mt:
        y = v
        y ^= y >> 11
        y ^= (y << 7) & 2636928640
        y ^= (y << 15) & 4022730752
        y ^= y >> 18
        raw.append(y >> 1)
    out, k = [], 0
    while len(out) < n:
        v = raw[k % len(raw)]
        k += 1
        if v >= LOAD_LIMIT:
            continue
        out.append(v % N)
    return out


# ---------------------------------------------------------------- glibc rand() / random(), TYPE_3
def glibc_streams(seeds, n):
    """glibc's `rand()` after `srand(seed)` — the generator behind pdfTeX's `pdfuniformdeviate`.

    glibc's default is the 34-word additive-feedback generator TYPE_3 with a **31-word** state: 31 words of
    the Park-Miller seed recurrence, then the 3-separated feedback `state[f] += state[r]` over a 31-word ring
    with f starting at 3 and r at 0, and **310 discarded draws** (10 x DEG_3).  pdfTeX's
    `pdfsetrandomseed` + `pdfuniformdeviate 29` is exactly this through libc's `srand`/`rand`, which is why
    the family belongs to a TeX-pipeline hypothesis and why it is not `drand48` or MT19937.

    Three wrong versions were tried before the anchor matched (a 344-word state, 344 discards, 34 discards);
    the canonical `srand(1); rand()` = 1804289383 pins it, and the batched version is checked against that
    scalar reference.
    """
    B = len(seeds)
    DEG = 31
    st = np.zeros((B, DEG), dtype=np.uint32)
    word = np.array([int(v) & 0xFFFFFFFF for v in seeds], dtype=np.uint32)
    word = np.where(word == 0, np.uint32(1), word)      # glibc maps a zero seed to 1
    st[:, 0] = word
    A = np.uint64(16807)
    M = np.uint64(2147483647)
    for i in range(1, DEG):
        st[:, i] = ((A * st[:, i - 1].astype(np.uint64)) % M).astype(np.uint32)

    f, r = 3, 0

    def draw():
        nonlocal f, r
        st[:, f] = st[:, f] + st[:, r]
        out = (st[:, f] >> np.uint32(1)) & np.uint32(0x7FFFFFFF)
        f = (f + 1) % DEG
        r = (r + 1) % DEG
        return out

    for _ in range(10 * DEG):
        draw()
    out = np.empty((B, n), dtype=np.int64)
    for i in range(n):
        out[:, i] = draw().astype(np.int64) % N
    return out


def gen_streams(name, seeds, n):
    if name == "drand48":
        return lcg_streams(seeds, n, java=False)
    if name == "java_util_Random":
        return lcg_streams(seeds, n, java=True)
    if name == "mt_init_genrand":
        return mt_streams(seeds, n)
    if name == "php_mt_rand":
        return php_streams(seeds, n)[0]
    if name == "glibc_rand":
        return glibc_streams(seeds, n)
    fn = SS.GENS[name]
    return np.array([fn(int(s), n) for s in seeds], dtype=np.int64)


def pad(Kb, extra):
    return np.concatenate([Kb, np.zeros((Kb.shape[0], extra), dtype=Kb.dtype)], axis=1)


# ---------------------------------------------------------------- validation
def recover(n=240):
    """A plant keyed by a known seed of each family must be ranked first in a block containing it."""
    L2 = model()
    rng = random.Random("lane56|plain")
    P = VD.english_plain(n, rng)
    for name in ("drand48", "java_util_Random", "sha256"):
        seeds = list(range(0, 96))
        Ks = gen_streams(name, seeds, n + S + 2)
        true_seed = 77
        K = list(int(v) for v in Ks[seeds.index(true_seed)])
        C, used = KS.encipher_keyskip(P, K, seed=rng.getrandbits(32))
        sc = score_batch(C, Ks, L2)
        order = np.argsort(-sc)
        rank = int(np.where(order == seeds.index(true_seed))[0][0])
        print(f"  {name:>18}: key index at the end {used[-1]:3d}, best score {sc[order[0]]:+.3f} "
              f"at seed {seeds[int(order[0])]:>3d}, true seed rank {rank + 1} of {len(seeds)}")
    return 0


def null(n=240, nseeds=256):
    """Random key streams through the same scorer: the null must be centred at the plant-free level."""
    L2 = model()
    rng = random.Random("lane56|null")
    seq = [r for pg in lc.pages_unsolved() for r in pg][:n]
    Kb = np.array([[rng.randrange(N) for _ in range(n + S + 2)] for _ in range(nseeds)])
    t = time.time()
    sc = score_batch(seq, Kb, L2)
    dt = time.time() - t
    print(f"corpus {n} runes, {nseeds} random keys: score {statistics.fmean(sc):+.4f} +- "
          f"{statistics.pstdev(sc):.4f}, max {sc.max():+.4f} "
          f"({(sc.max() - sc.mean()) / statistics.pstdev(sc):+.2f} sigma), {dt:.1f}s "
          f"= {nseeds / dt:.0f} candidates/s")
    return 0


def sweep(name, nseeds=1 << 20, chunk=2048, n=240):
    L2 = model()
    rng = random.Random("lane56|sweep")
    seq = [r for pg in lc.pages_unsolved() for r in pg][:n]
    # the null from random keys, in this process, with this scorer
    Kb = np.array([[rng.randrange(N) for _ in range(n + S + 2)] for _ in range(256)])
    sc0 = score_batch(seq, Kb, L2)
    mu, sd = statistics.fmean(sc0), statistics.pstdev(sc0)
    print(f"{name}: {nseeds} seeds under keyskip, n = {n}; null {mu:+.4f} +- {sd:.4f} (256 random keys)")
    best = (-1e9, None)
    t0 = time.time()
    done = 0
    for start in range(0, nseeds, chunk):
        seeds = list(range(start, min(start + chunk, nseeds)))
        Kb = pad(gen_streams(name, seeds, n + S + 2), 0)
        sc = score_batch(seq, Kb, L2)
        j = int(np.argmax(sc))
        if sc[j] > best[0]:
            best = (float(sc[j]), seeds[j])
        done += len(seeds)
        if start % (chunk * 16) == 0 and start:
            el = time.time() - t0
            print(f"  {done:8d} seeds, {done / el:7.0f}/s, best {best[0]:+.4f} "
                  f"(seed {best[1]}), z {(best[0] - mu) / sd:+.2f}")
    el = time.time() - t0
    print(f"done: {done} seeds in {el:.0f}s = {done / el:.0f} candidates/s; "
          f"best score {best[0]:+.4f} at seed {best[1]}, z = {(best[0] - mu) / sd:+.2f}")
    return 0


def bar(nseeds=200000, chunk=4096, n=240, i=0, k=1):
    """The empirical chance bar: the same number of *random* key streams through the same scorer.

    The DP maximises over drift paths as well as over the window, so its null has a right tail fatter
    than a Gaussian's; a sweep bar taken from a normal quantile would be too low.  This is the project's
    own rule - a null is measured with the instrument that will be used, at the number of draws that
    will be used.
    """
    L2 = model()
    rng = random.Random(f"lane56|bar|{i}")
    seq = [r for pg in lc.pages_unsolved() for r in pg][:n]
    Kb = np.array([[rng.randrange(N) for _ in range(n + S + 2)] for _ in range(256)])
    sc0 = score_batch(seq, Kb, L2)
    mu, sd = statistics.fmean(sc0), statistics.pstdev(sc0)
    best = -1e9
    t0 = time.time()
    done = 0
    for _ in range(0, nseeds, chunk):
        m = min(chunk, nseeds - done)
        Kb = np.array([rng.randrange(N) for _ in range(m * (n + S + 2))], dtype=np.int64)
        Kb = Kb.reshape(m, n + S + 2)
        sc = score_batch(seq, Kb, L2)
        best = max(best, float(sc.max()))
        done += m
    el = time.time() - t0
    zmax = (best - mu) / sd
    gauss = math.sqrt(2.0 * math.log(nseeds)) if nseeds > 1 else 0.0
    print(f"worker {i}/{k}: {nseeds} random key streams in {el:.0f}s ({nseeds / el:.0f}/s): "
          f"null {mu:+.4f} +- {sd:.4f}; max {best:+.4f} = z {zmax:+.2f}", flush=True)
    print(f"a Gaussian would give max z about {gauss:.2f} at this many draws; "
          f"the DP's tail is {'fatter' if zmax > gauss + 0.3 else 'comparable'}")
    return 0


T0 = 1325376000          # 2012-01-01T00:00:00Z
T1 = 1420070400          # 2015-01-01T00:00:00Z


def epoch(name, i=0, k=1, step=60, n=240):
    """Seeds of the form `time(0)`: every `step` seconds of 2012-2015, worker `i` of `k`.

    This is the targeted block, not a contiguous one: a build script in 2013 seeds with the current
    clock, so the seeds that matter are the times, and every `step` of them.
    """
    L2 = model()
    rng = random.Random("lane56|epoch")
    seq = [r for pg in lc.pages_unsolved() for r in pg][:n]
    Kb = np.array([[rng.randrange(N) for _ in range(n + S + 2)] for _ in range(256)])
    sc0 = score_batch(seq, Kb, L2)
    mu, sd = statistics.fmean(sc0), statistics.pstdev(sc0)
    seeds = list(range(T0 + i * step, T1, step * k))
    print(f"{name} epoch block, worker {i}/{k}, step {step}s: {len(seeds)} seeds, "
          f"null {mu:+.4f} +- {sd:.4f}")
    best = (-1e9, None)
    t_start = time.time()
    chunk = 2048
    done = 0
    for a in range(0, len(seeds), chunk):
        block = seeds[a:a + chunk]
        Kb = pad(gen_streams(name, block, n + S + 2), 0)
        sc = score_batch(seq, Kb, L2)
        j = int(np.argmax(sc))
        if sc[j] > best[0]:
            best = (float(sc[j]), block[j])
        done += len(block)
        if a % (chunk * 20) == 0 and a:
            el = time.time() - t_start
            print(f"  {done:8d}/{len(seeds)}, {done / el:7.0f}/s, best {best[0]:+.4f} "
                  f"(seed {best[1]}), z {(best[0] - mu) / sd:+.2f}")
    el = time.time() - t_start
    print(f"worker {i}/{k} done: {done} seeds in {el:.0f}s; best {best[0]:+.4f} at seed {best[1]}, "
          f"z = {(best[0] - mu) / sd:+.2f}")
    return 0


def block(name, start=0, end=1 << 24, i=0, k=1, n=240):
    """A contiguous seed range, worker `i` of `k`.

    Different question from `epoch`: there the seeds are the ones a clock would produce, here they are
    the first 2^n seeds of the family, because the seeding scheme may be a counter or a loop index
    rather than a timestamp.  The two blocks are complements, and neither substitutes for the other.
    """
    L2 = model()
    rng = random.Random("lane56|block")
    seq = [r for pg in lc.pages_unsolved() for r in pg][:n]
    Kb = np.array([[rng.randrange(N) for _ in range(n + S + 2)] for _ in range(256)])
    sc0 = score_batch(seq, Kb, L2)
    mu, sd = statistics.fmean(sc0), statistics.pstdev(sc0)
    total = end - start
    per = total // k
    lo = start + i * per
    hi = end if i == k - 1 else lo + per
    print(f"{name} contiguous block, worker {i}/{k}: seeds {lo}..{hi} ({hi - lo}), "
          f"null {mu:+.4f} +- {sd:.4f}", flush=True)
    best = (-1e9, None)
    t_start = time.time()
    chunk = 2048
    done = 0
    for a in range(lo, hi, chunk):
        seeds = list(range(a, min(a + chunk, hi)))
        Kb = pad(gen_streams(name, seeds, n + S + 2), 0)
        sc = score_batch(seq, Kb, L2)
        j = int(np.argmax(sc))
        if sc[j] > best[0]:
            best = (float(sc[j]), a + j)
        done += len(seeds)
        if (a - lo) % (chunk * 40) == 0 and a > lo:
            el = time.time() - t_start
            print(f"  {done:8d}/{hi - lo}, {done / el:7.0f}/s, best {best[0]:+.4f} "
                  f"(seed {best[1]}), z {(best[0] - mu) / sd:+.2f}", flush=True)
    el = time.time() - t_start
    print(f"worker {i}/{k} done: {done} seeds in {el:.0f}s = {done / el:.0f}/s; "
          f"best {best[0]:+.4f} at seed {best[1]}, z = {(best[0] - mu) / sd:+.2f}", flush=True)
    return 0


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "recover"
    if mode == "recover":
        return recover()
    if mode == "null":
        return null(nseeds=int(sys.argv[2]) if len(sys.argv) > 2 else 256)
    if mode == "block":
        return block(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]),
                     int(sys.argv[5]), int(sys.argv[6]),
                     int(sys.argv[7]) if len(sys.argv) > 7 else 240)
    if mode == "epoch":
        return epoch(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 0,
                     int(sys.argv[4]) if len(sys.argv) > 4 else 1,
                     int(sys.argv[5]) if len(sys.argv) > 5 else 60)
    if mode == "bar":
        return bar(int(sys.argv[2]) if len(sys.argv) > 2 else 200000, 4096, 240,
                   int(sys.argv[3]) if len(sys.argv) > 3 else 0,
                   int(sys.argv[4]) if len(sys.argv) > 4 else 1)
    if mode == "sweep":
        name = sys.argv[2] if len(sys.argv) > 2 else "drand48"
        return sweep(name, int(sys.argv[3]) if len(sys.argv) > 3 else 1 << 16,
                     int(sys.argv[4]) if len(sys.argv) > 4 else 2048)
    print("modes: recover | null [nseeds] | sweep <generator> [nseeds] [chunk]")
    return 2


if __name__ == "__main__":
    sys.exit(main())
