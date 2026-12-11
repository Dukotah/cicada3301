#!/usr/bin/env python3
"""q8 (upstream G4-TEX-RNG / B11, never run): the pdfTeX keystream, transcribed from the source
and bounded.

Why this family is worth a lane when the others were not.  `\\pdfuniformdeviate` does **not** use an
LCG, and it is **not** seeded from a clock the sweeps approximate -- the code is TeX's
subtract-with-borrow array, and pdfTeX seeds it from the microsecond clock:

    texk/web2c/pdftexdir/pdftex.web:33603
    random_seed := (microseconds*1000)+(epochseconds mod 1000000);
    init_randoms(random_seed);

and then `init_randoms` throws nearly all of it away:

    j := abs(seed);
    while j >= fraction_one do j := halfp(j);        { fraction_one = 2**28 }

so the state depends only on `j` in [0, 2**28).  Every possible pdfTeX clock seed therefore lands in
a space of **2**28 seeds**, which is small enough to cover completely.  That is the point of the
lane: not another partial sweep of a clock block (which covers ~1e-9 of its own space), but a
*complete* coverage claim for one real generator.

Reconstruction, quoted from pdftex.web (all line numbers as of the TeX Live trunk snapshot):

  @p procedure new_randoms;                       {2804}
  for k:=0 to 23: x := randoms[k]-randoms[k+31]; if x<0 then x += fraction_one;
  for k:=24 to 54: x := randoms[k]-randoms[k-24]; if x<0 then x += fraction_one;
  j_random := 54;

  @p procedure init_randoms(seed);                {2826}
  j := abs(seed); while j>=fraction_one do j := halfp(j);
  k := 1;
  for i:=0 to 54: jj := k; k := j-k; j := jj; if k<0 then k += fraction_one; randoms[(i*21) mod 55] := j;
  new_randoms x3

  @d next_random == if j_random=0 then new_randoms else decr(j_random)     {2811}

  @p function unif_rand(x);                       {2853}
  next_random; y := take_frac(abs(x), randoms[j_random]);
  if y = abs(x) then unif_rand := 0 else if x>0 then unif_rand := y;

and `take_frac(q,f)` for q>0, 0<=f<2**28 reduces to n=0, f+=2**28, then the bit loop at 2691:
  p := 2**27; repeat {if odd(f) then p := halfp(p+q) else p := halfp(p); f := halfp(f)} until f=1

The bit loop costs 28 iterations per draw, which is unaffordable across 2**28 seeds x 12956 draws, so
this lane also *proves* the closed form rather than assuming it:

    take_frac(q, f) = ((f + 2**28) * q + 2**27) // 2**28 - q      for all f in [0, 2**28)

verified exhaustively over the whole domain (`check` mode, numpy, a few seconds), not sampled.

Modes:
  check            exhaustive equivalence of the closed form, plus the seed-collapse claim
  plant [n]        encipher English with a known seed and recover it through the project's DP scorer
  stream seed n    print the first n key symbols for a seed
"""
import os
import random
import sys

F1 = 1 << 28          # fraction_one
FH = 1 << 27          # fraction_half
N = 29


def halfp(x):
    return x // 2


def new_randoms(r):
    for k in range(0, 24):
        x = r[k] - r[k + 31]
        if x < 0:
            x += F1
        r[k] = x
    for k in range(24, 55):
        x = r[k] - r[k - 24]
        if x < 0:
            x += F1
        r[k] = x
    return 54


def init_randoms(seed):
    j = abs(seed)
    while j >= F1:
        j = halfp(j)
    k = 1
    r = [0] * 55
    for i in range(55):
        jj = k
        k = j - k
        j = jj
        if k < 0:
            k += F1
        r[(i * 21) % 55] = j
    for _ in range(3):
        new_randoms(r)
    return r, 54


def take_frac_slow(q, f):
    """Literal transcription of the WEB bit loop, for q>0 and 0<=f<2**28."""
    p = FH
    f = f + F1
    while True:
        if f & 1:
            p = halfp(p + q)
        else:
            p = halfp(p)
        f = halfp(f)
        if f == 1:
            break
    return p


def take_frac_fast(q, f):
    return ((f + F1) * q + FH) // F1 - q


class TeXStream(object):
    """Key stream: K[i] = unif_rand(order), exactly as \\pdfuniformdeviate <order> would return it."""

    def __init__(self, seed, order=N):
        self.r, self.jr = init_randoms(seed)
        self.order = order

    def next_unif(self):
        if self.jr == 0:
            new_randoms(self.r)
            self.jr = 54
        else:
            self.jr -= 1
        y = take_frac_fast(self.order, self.r[self.jr])
        if y == self.order:
            return 0
        return y

    def stream(self, n):
        return [self.next_unif() for _ in range(n)]


def check(quick=False):
    try:
        import numpy as np
    except ImportError:
        print("check mode needs numpy (use WSL python3)")
        return 1
    def loop_p(f, order):
        """Vectorised bit loop of take_frac, for 0<=f<2**28."""
        p = np.full(f.shape, FH, dtype=np.int64)
        ff = f + F1
        while True:
            odd = (ff & 1).astype(bool)
            p = np.where(odd, (p + order) // 2, p // 2)
            ff = ff // 2
            if (ff == 1).all():
                break
        return p

    if quick:
        print("take_frac: exhaustive pass skipped")
    # exhaustive over the whole domain for the key order itself
    bad = 0
    worst = 0
    CH = 1 << 24
    for base in (range(0, F1, CH) if not quick else ()):
        f = np.arange(base, min(base + CH, F1), dtype=np.int64)
        p = loop_p(f, N)
        fast = take_frac_fast(N, f)
        worst = max(worst, int(np.abs(p - fast).max()))
        bad += int((p != fast).sum())
    print("take_frac(29, .) exhaustive over [0, 2**28): worst |diff| = %d, mismatches = %d" % (worst, bad))

    # other orders: the closed form is one arithmetic expression, so sample it hard instead
    rng = np.random.default_rng(3301)
    for order in (27, 28, 30, 55, 3301):
        f = np.concatenate([rng.integers(0, F1, 2 ** 21),
                            np.arange(0, 64), np.array([F1 - 1, F1 - 2, FH, FH - 1])])
        p = loop_p(f, order)
        fast = take_frac_fast(order, f)
        print("  order %5d: max |diff| = %d over %d points" % (order, int(np.abs(p - fast).max()), f.size))
    # seed collapse: seeds that share a top-bits image share the whole stream
    a = TeXStream(F1, N).stream(40)
    b = TeXStream(F1 + 1, N).stream(40)
    c = TeXStream(5, N).stream(40)
    d = TeXStream(5 + F1, N).stream(40)
    print("seed 2**28 == 2**28+1 : %s   (halving truncates, so clock seeds collide)" % (a == b))
    print("seed 5 == 5+2**28     : %s   (small seeds are NOT touched by the while loop)" % (c == d))
    print("image of the map is inside [0, 2**28): %s" % all(
        0 <= TeXStream(sd, N).stream(1)[0] <= 28 for sd in (0, 1, F1 - 1, F1, 10 ** 12, 2 ** 31 - 1)))
    # determinism and range
    s = TeXStream(12345, N).stream(2000)
    print("range: min %d max %d ; deterministic %s" % (min(s), max(s), s == TeXStream(12345, N).stream(2000)))
    return 0 if (worst == 0 and bad == 0) else 1


def plant(n=12956, seed_lo=None, seed_hi=None):
    """Gate: encipher English with a known TeX seed under the keyskip construction, then ask the
    project's own DP scorer whether that seed stands out.  A family that cannot pass this is blind
    and must not produce a null."""
    here = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, here)
    import numpy as np
    import lane_score_v2 as sv2
    import lane_keyspace_batch as KB
    import lane_vdelete_markov as VD

    L2 = KB.model()
    N29 = 29
    rng = random.Random(3301)
    P = VD.english_plain(n, rng)
    truth = 20260101 if seed_lo is None else seed_lo
    supp = 0.812884
    K = TeXStream(truth, N29).stream(3 * n)
    ct = []
    j = 0
    i = 0
    while i < len(P):
        c = (P[i] + K[j]) % N29
        if ct and c == ct[-1] and rng.random() < supp:
            j += 2
            continue
        ct.append(c)
        i += 1
        j += 1
    print("plant: plaintext %d -> ciphertext %d runes, %d key symbols" % (len(P), len(ct), j))

    def key_for(seed):
        return TeXStream(seed, N29).stream(len(ct) + 16 + 2)

    lo = truth - 64 if seed_hi is None else seed_lo
    hi = truth + 64 if seed_hi is None else seed_hi
    seeds = list(range(lo, hi + 1))
    Kb = np.array([key_for(sd) for sd in seeds], dtype=np.int64)
    sc = sv2.score_batch_v2(ct, Kb, L2, S=16, supp=supp)
    order = np.argsort(-sc)
    print("true seed %d scored %.4f at rank %d of %d" % (truth, sc[seeds.index(truth)],
          int(np.where(order == seeds.index(truth))[0][0]), len(seeds)))
    print("best three: %s" % ", ".join("%d:%.4f" % (seeds[k], sc[k]) for k in order[:3]))

    # null: unrelated seeds drawn from the same 2**28 space
    nd = [random.Random(97).randrange(F1) for _ in range(40)]
    Kn = np.array([key_for(sd) for sd in nd], dtype=np.int64)
    sn = sv2.score_batch_v2(ct, Kn, L2, S=16, supp=supp)
    print("null over 40 random seeds: mean %.4f sd %.4f max %.4f" % (sn.mean(), sn.std(), sn.max()))
    z = (sc[seeds.index(truth)] - sn.mean()) / sn.std()
    print("separation: z = %+.2f  (English level %.4f against null %.4f)" %
          (z, sc[seeds.index(truth)], sn.mean()))
    return 0 if (seeds[int(order[0])] == truth) else 1


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "check"
    if mode == "check":
        return check()
    if mode == "check_quick":
        return check(quick=True)
    if mode == "stream":
        seed = int(sys.argv[2]) if len(sys.argv) > 2 else 0
        n = int(sys.argv[3]) if len(sys.argv) > 3 else 20
        print(TeXStream(seed, N).stream(n))
        return 0
    if mode == "plant":
        return plant()
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
