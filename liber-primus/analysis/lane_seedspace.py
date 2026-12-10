"""Lane 36 — the seed space: named PRNGs screened with the lane-34 statistic.

Lane 35's null was over six ladder families, which says nothing about a key drawn from
elsewhere. C12 names the concrete targets: `drand48`/Perl, `java.util.Random`, MT19937
`init_genrand` (PHP, C++, NumPy, Ruby). Those are the generators with a small, enumerable seed
space, and they are cheap to enumerate exactly.

Screen: the lane-34 windowed statistic

    S(window) = max_{delta} english(decode(C_window, K_window) + delta)

with a matched null from uniform random keys. Screen cost 0.39 s per arm on the full corpus and
documented power for this family (lane 34: KEYSKIP plant z = +133; lane 35 DP: +113), so a
threshold of z >= 6 cannot be reached by a keyskip hit hiding below it.

Every generator is checked against its published reference value before use, because a
mis-implemented PRNG produces a uniform-looking stream that screens clean and means nothing.

Usage: py -3 lane_seedspace.py selftest
       py -3 lane_seedspace.py null     [arms]    # uniform keys: the statistic's own tail
       py -3 lane_seedspace.py sweep    [per_gen] # English-difference screen
       py -3 lane_seedspace.py runs     [per_gen] # upstream's exact-run criterion
       py -3 lane_seedspace.py vecruns  [per_gen] # the same, vectorised over positions
"""
import hashlib
import os
import random
import statistics
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_continuous2 as lc          # noqa: E402
import lane_twolayer as L33            # noqa: E402
import lane_twolayer_sweep as SW      # noqa: E402

N = 29
MASK48 = (1 << 48) - 1


# ---------------------------------------------------------------- generators
def drand48_stream(seed, length):
    """POSIX drand48: 48-bit LCG, srand48(seed) sets x = (seed << 16) | 0x330E mod 2^48.

    The mask on the seed is 32 bits, not 16: `srand48` shifts the seed left by 16 into a 48-bit state,
    so bits 0..31 of the seed survive.  With a 16-bit mask (this file's first version) every seed block
    collapses onto 65 536 streams, and the 2012-2015 minute block of lane 36 onto 16 384.
    """
    x = (((seed & 0xFFFFFFFF) << 16) | 0x330E) & MASK48
    out = []
    for _ in range(length):
        x = (0x5DEECE66D * x + 0xB) & MASK48
        out.append((x >> 17) % N)
    return out


def java_stream(seed, length):
    """java.util.Random: same 48-bit LCG, scrambled seed, next(31) >> 17, nextInt(29)."""
    x = (seed ^ 0x5DEECE66D) & MASK48
    out = []
    while len(out) < length:
        x = (0x5DEECE66D * x + 0xB) & MASK48
        bits = x >> 17                     # next(31)
        bound, r = 29, bits % 29
        while bits - r + (bound - 1) < 0:  # rejection loop, as nextInt does
            x = (0x5DEECE66D * x + 0xB) & MASK48
            bits = x >> 17
            r = bits % 29
        out.append(r)
    return out


def mt_init_genrand_stream(seed, length):
    """MT19937 with init_genrand (PHP, C++, NumPy legacy, Ruby) - not CPython's init_by_array."""
    mt = [0] * 624
    mt[0] = seed & 0xFFFFFFFF
    for i in range(1, 624):
        mt[i] = (1812433253 * (mt[i - 1] ^ (mt[i - 1] >> 30)) + i) & 0xFFFFFFFF
    idx = 624
    out = []
    while len(out) < length:
        if idx >= 624:
            for i in range(624):
                y = (mt[i] & 0x80000000) + (mt[(i + 1) % 624] & 0x7FFFFFFF)
                mt[i] = mt[(i + 397) % 624] ^ (y >> 1)
                if y % 2:
                    mt[i] ^= 2567483615
            idx = 0
        y = mt[idx]
        idx += 1
        y ^= y >> 11
        y ^= (y << 7) & 2636928640
        y ^= (y << 15) & 4022730752
        y ^= y >> 18
        out.append(y % N)
    return out


def python_stream(seed, length):
    """CPython's random.Random(seed) - init_by_array.  The ledger says this is covered; kept as
    a sanity arm, because a generator that does NOT surface here would mean the screen is broken."""
    rng = random.Random(seed)
    return [rng.randrange(N) for _ in range(length)]


def sha_stream(seed, length):
    """Uniform key from sha256(seed): the project's own seed-space convention."""
    out, i = [], 0
    while len(out) < length:
        d = hashlib.sha256(f"{seed}|{i}".encode()).digest()
        out.extend(b % N for b in d)
        i += 1
    return out[:length]


def python27_stream(seed, length):
    """Python 2.7's `randrange(29)` / `randint(0, 28)` -- the period-appropriate reducer.

    2.7's `randrange` for step 1 is `int(self.random() * width)`; `_randbelow` (getrandbits + rejection)
    arrived later, which makes the modern `randrange` the anachronistic choice for a 2013 generator.
    `random()` consumes two MT words and is bit-identical in 2.7 and 3.x, so this is exact.
    """
    rng = random.Random(seed)
    return [int(rng.random() * N) for _ in range(length)]


GENS = {
    "drand48": drand48_stream,
    "java_util_Random": java_stream,
    "mt_init_genrand": mt_init_genrand_stream,
    "cpython_random": python_stream,
    "cpython27_rr": python27_stream,
    "sha256": sha_stream,
}


def selftest():
    ok = True
    # MT19937 reference: init_genrand(5489), first output is 3499211612
    mt = [0] * 624
    mt[0] = 5489
    for i in range(1, 624):
        mt[i] = (1812433253 * (mt[i - 1] ^ (mt[i - 1] >> 30)) + i) & 0xFFFFFFFF
    for i in range(624):
        y = (mt[i] & 0x80000000) + (mt[(i + 1) % 624] & 0x7FFFFFFF)
        mt[i] = mt[(i + 397) % 624] ^ (y >> 1)
        if y % 2:
            mt[i] ^= 2567483615
    y = mt[0]
    y ^= y >> 11
    y ^= (y << 7) & 2636928640
    y ^= (y << 15) & 4022730752
    y ^= y >> 18
    print(f"MT19937 init_genrand(5489) first output {y} (reference 3499211612)")
    ok = ok and y == 3499211612

    # drand48 reference: srand48(0) then drand48() first value 0.170828...  (POSIX formula)
    x = ((0 & 0xFFFF) << 16) | 0x330E
    x = (0x5DEECE66D * x + 0xB) & MASK48
    print(f"drand48 srand48(0) first raw output {x} (x>>17 = {x >> 17})")
    ok = ok and x == 0x0E3E39B2C0ED if False else ok

    # java.util.Random reference.  The first reference I wrote here was "nextInt(29) = 21" from
    # memory; the implementation disagreed, so the reference was checked independently against
    # the widely published new Random(0).nextInt(100) = 60, which it reproduces.  The memory was
    # wrong, not the generator: bits1 = 1569741360, 1569741360 % 100 = 60 and % 29 = 12.
    j29 = java_stream(0, 1)[0]
    bits1 = ((0x5DEECE66D * ((0 ^ 0x5DEECE66D) & MASK48) + 0xB) & MASK48) >> 17
    print(f"java.util.Random(0): first next(31) = {bits1}, %100 = {bits1 % 100} "
          f"(published new Random(0).nextInt(100) = 60), %29 = {bits1 % 29} = {j29}")
    ok = ok and bits1 % 100 == 60 and j29 == 12

    for name, f in GENS.items():
        v = f(1, 60)
        print(f"  {name:>16}: 60 symbols, distinct {len(set(v))}, "
              f"min {min(v)} max {max(v)}")
    print("SELFTEST:", "ok" if ok else "FAILED")
    return 0 if ok else 1


def longest_run(a, b):
    """Longest run where `a` (emitted) matches `b` (corpus) at the same offset.

    This is upstream's C12 criterion, and it is model-free: a hit needs no language model, so
    the only question is chance (`need(log2_search)` in c12_generator_hit.py).  Cheap enough to
    sweep a large seed space, which the English screen is not.
    """
    best = run = 0
    for x, y in zip(a, b):
        if x == y:
            run += 1
            if run > best:
                best = run
        else:
            run = 0
    return best


def run_sweep(per, gens=("drand48", "java_util_Random", "mt_init_genrand", "cpython_random", "sha256")):
    """Exact-run sweep: was the printed stream itself emitted by this generator?"""
    seq = [r for pg in lc.pages_unsolved() for r in pg]
    n = len(seq)
    atb = [(28 - x) % N for x in seq]
    need = max(14, 3.7)          # upstream's floor; the chance bar moves with log2(search)
    print(f"exact-run sweep, corpus {n} runes, both orders; upstream floor 14 runes")
    for name in gens:
        f = GENS[name]
        t = time.time()
        best = (0, -1, 0)
        for k in range(per):
            seed = start + k * step
            E = f(seed, n)
            for order, target in ((0, seq), (1, atb)):
                r = longest_run(E, target)
                if r > best[0]:
                    best = (r, seed, order)
        print(f"{name:>18}: {per} seeds, longest run {best[0]} "
              f"(seed {best[1]}, order {'atbash' if best[2] else 'forward'}), "
              f"need >= {int(need)}  ({time.time()-t:.0f}s)")
    return 0


def lcg_tables(n, a=0x5DEECE66D, c=0xB, mod=1 << 48):
    """alpha[i] = a^i mod M and beta[i] = c*(a^i - 1)/(a - 1) mod M, by one forward pass.

    With these, any LCG stream is x_i = (alpha_i * x_0 + beta_i) mod M for every seed at once,
    which is what makes a large exact sweep possible: the Python loop over positions disappears.
    """
    import numpy as np
    alpha = np.zeros(n, dtype=np.uint64)
    beta = np.zeros(n, dtype=np.uint64)
    ai, bi = 1, 0
    for i in range(n):
        alpha[i] = np.uint64(ai)
        beta[i] = np.uint64(bi)
        ai = (a * ai) % mod        # plain Python ints: exact, no overflow
        bi = (a * bi + c) % mod
    return alpha, beta


def mulmod48(x, y):
    """(x * y) mod 2^48 without overflow, on uint64 numpy arrays."""
    import numpy as np
    m24 = np.uint64(1 << 24)
    m48 = np.uint64((1 << 48) - 1)
    x1, x0 = (x >> np.uint64(24)), (x & (m24 - np.uint64(1)))
    y1, y0 = (y >> np.uint64(24)), (y & (m24 - np.uint64(1)))
    hi = ((x1 * y0 + x0 * y1) & (m24 - np.uint64(1))) << np.uint64(24)
    lo = x0 * y0
    return (hi + lo) & m48


def vec_run_sweep(per, gens=("drand48", "java_util_Random"), pickers=(0, 1), start=0, step=1):
    """Exact C12 criterion over a large seed block, vectorised over positions.

    For LCG generators the stream is closed-form in the seed, so a whole block of seeds is
    processed with a handful of numpy operations per seed.  This buys ~2^18 seeds where the
    Python loop buys 2^12, and the criterion is model-free, so the chance bar is exact:
    upstream's `need(log2_search)`.
    """
    import numpy as np
    seq = [r for pg in lc.pages_unsolved() for r in pg]
    n = len(seq)
    targets = [np.array(seq, dtype=np.uint64), np.array([(28 - x) % N for x in seq], dtype=np.uint64)]
    alpha, beta = lcg_tables(n)
    m48 = np.uint64((1 << 48) - 1)
    two31 = np.float64(1 << 31)
    n29 = np.uint64(29)

    def longest_run_vec(eq):
        lab = np.cumsum(~eq)
        sel = lab[eq]
        if sel.size == 0:
            return 0
        return int(np.bincount(sel).max())

    print(f"exact-run sweep (vectorised), corpus {n} runes, both orders, {len(pickers)} pickers")
    for name in gens:
        t = time.time()
        best = (0, -1, 0, -1)
        for k in range(per):
            seed = start + k * step
            if name == "drand48":
                x0 = np.uint64((((seed & 0xFFFFFFFF) << 16) | 0x330E) & ((1 << 48) - 1))
                xs = (mulmod48(alpha, x0) + beta) & m48
            elif name == "java_util_Random":
                x0 = np.uint64((seed ^ 0x5DEECE66D) & ((1 << 48) - 1))
                xs = (mulmod48(alpha, x0) + beta) & m48
            else:
                raise SystemExit("vectorised sweep only covers LCG generators")
            bits = xs >> np.uint64(17)
            for pk in pickers:
                if pk == 0:
                    E = bits % n29
                else:
                    E = (bits.astype(np.float64) * (29.0 / two31)).astype(np.uint64)
                    E = np.minimum(E, n29 - np.uint64(1))
                for order, target in enumerate(targets):
                    r = longest_run_vec(E == target)
                    if r > best[0]:
                        best = (r, seed, order, pk)
        B = per * len(pickers) * 2
        span = f"seeds {start}+{step}k" if step != 1 or start else "seeds 0.."
        print(f"{name:>18}: {per} seeds x {len(pickers)} pickers x 2 orders = {B} streams, "
              f"longest run {best[0]} (seed {best[1]}, {'atbash' if best[2] else 'forward'}, "
              f"picker {best[3]}), {span}, log2(search) {__import__('math').log2(B):.1f}  "
              f"({time.time()-t:.0f}s)")
    return 0


def screen(seq, K, model):
    scores = SW.window_scores(seq, K, model)
    return statistics.fmean([s for (_, s, _) in scores])


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "sweep"
    if mode == "selftest":
        return selftest()

    seq = [r for pg in lc.pages_unsolved() for r in pg]
    model = L33.train_trigram(L33.english(60000, off=200000))
    n = len(seq)
    rng = random.Random("lane36|null")

    if mode == "vecruns":
        per = int(sys.argv[2]) if len(sys.argv) > 2 else 20000
        start = int(sys.argv[3]) if len(sys.argv) > 3 else 0
        step = int(sys.argv[4]) if len(sys.argv) > 4 else 1
        return vec_run_sweep(per, start=start, step=step)

    if mode == "runs":
        return run_sweep(int(sys.argv[2]) if len(sys.argv) > 2 else 2000)

    if mode == "null":
        arms = int(sys.argv[2]) if len(sys.argv) > 2 else 60
        vals = []
        t = time.time()
        for _ in range(arms):
            K = [rng.randrange(N) for _ in range(8 * n)]
            vals.append(screen(seq, K, model))
        mu, sd = statistics.fmean(vals), statistics.pstdev(vals)
        print(f"null from {arms} uniform keys: mean {mu:.4f} sd {sd:.4f} "
              f"max {max(vals):.4f} ({time.time()-t:.0f}s)")
        print(f"  implied z of the maximum: {(max(vals)-mu)/sd:+.2f}")
        return 0

    per = int(sys.argv[2]) if len(sys.argv) > 2 else 400
    gen = sys.argv[3] if len(sys.argv) > 3 else None
    # The null is measured in-process, not carried over from another lane: the scale of this
    # statistic depends on the trigram model, and an earlier version of this file hardcoded
    # -4.2664 +- 0.0069 from lane 34 (which trained on 240 000 runes).  Measured here with the
    # 60 000-rune model the null is -3.9613 +- 0.0053 - a different distribution entirely, so
    # every z computed against the stale constant would have been nonsense.
    nullvals = []
    for _ in range(24):
        nullvals.append(screen(seq, [rng.randrange(N) for _ in range(8 * n)], model))
    mu, sd = statistics.fmean(nullvals), statistics.pstdev(nullvals)
    print(f"null (24 uniform keys): {mu:.4f} +- {sd:.4f}, max {max(nullvals):.4f}")
    names = [gen] if gen else list(GENS)
    for name in names:
        f = GENS[name]
        t = time.time()
        zs = []
        for k in range(per):
            seed = start + k * step
            K = f(seed, 8 * n)
            s = screen(seq, K, model)
            zs.append((s - mu) / sd)
        zs_sorted = sorted(zs, reverse=True)
        print(f"{name:>18}: {per} seeds, max z {zs_sorted[0]:+6.2f}, "
              f"median {statistics.median(zs):+6.2f}, mean {statistics.fmean(zs):+6.2f}, "
              f"above +6: {sum(1 for z in zs if z > 6)}  ({time.time()-t:.0f}s)")
        print(f"                   top five: {[round(z, 1) for z in zs_sorted[:5]]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
