"""Lane 34 — powered sweep for V-TWOLAYER in its *readable* regime (Q2 <= 0.02).

Lane 33 measured that V-TWOLAYER at the doublet-census rate Q2 = 0.186 is unreadable even
with the key and the pointer trajectory given. That leaves one untested regime, named there
as the follow-up: Q2 small enough that a short window usually sits inside a single segment.

What makes that regime testable without the shift is the same algebra that made lane 33 a
bound. Inside a constant-shift segment,

    C_i = (A_i + s) mod 29      =>      decode(C, K) = (p_i + s) mod 29

so the decode carries the right plaintext up to one Caesar constant per window. Searching
that constant is free: add delta to every decoded rune and rescore. The statistic is

    S(window) = max_{delta in 0..28} english(decode(C_window, K_window) + delta)

The max over 29 options inflates the statistic under any key, so the null is the *same max*
under random keys, with its own spread across random keys - not a fixed bar and not a
uniform-key bar. delta = 0 is inside the search, so the statistic keeps its power for plain
KEYSKIP too; the price is a 29-fold multiple comparison, paid by the null.

Usage: py -3 lane_twolayer_sweep.py plants     # power on plants (KEYSKIP, V-TWOLAYER, uniform)
       py -3 lane_twolayer_sweep.py lp2        # the same instrument on the corpus
"""
import os
import random
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_continuous2 as lc          # noqa: E402
import lane_twolayer as L33            # noqa: E402
import driftbeam as DB                 # noqa: E402
from fastprime import primes           # noqa: E402

N = 29
W = 40              # window length: 0.98^40 = 45 % of windows are single-segment at Q2 = 0.02
BEAM = 64


def windows(seq, w=W):
    return [(i, seq[i:i + w]) for i in range(0, len(seq) - w + 1, w)]


def ladders(need):
    """Key families: the two that solve the solved pages, plus cheap structured ones."""
    P = primes(need + 32)
    out = [("totient_prime", [(p - 1) % N for p in P]),
           ("prime", [p % N for p in P]),
           ("index", [i % N for i in range(need + 32)]),
           ("squares", [(i * i) % N for i in range(need + 32)]),
           ("cubes", [(i * i * i) % N for i in range(need + 32)])]
    fib = [1, 1]
    while len(fib) < need + 32:
        fib.append((fib[-1] + fib[-2]) % N)
    out.append(("fib", fib))
    return out


def window_scores(seq, K, model, sign=-1):
    """S(window) for every window, with the key pointer carried across windows.

    The first version started every window at key index `g`, the window's position in the
    stream.  That is wrong by the accumulated skip count: the strict filter consumes extra
    key symbols, so by rune 1000 the true pointer is ~35 ahead, and the "correct key" arm was
    reading gibberish - it separated from the null at z = +3.2 instead of decisively.  The
    pointer is now rolled forward by the skips the previous window actually used.

    This is legitimate for the shift layer as well: the filter compares *cipher* symbols, and
    a constant shift preserves every such comparison, so skip decisions - and therefore the
    pointer - are invariant to the shift we are searching over.
    """
    out, ptr = [], 0
    for (g, cw) in windows(seq):
        kw = K[ptr:ptr + len(cw) + 8]
        if len(kw) < len(cw) + 4:
            kw = K[:len(cw) + 8]
        d = DB.beam_decode(cw, kw, sign=sign, o=0, beam_w=BEAM, want_path=True)
        ptr += len(cw) + d["n_skips"]
        plain = d["plain_idx"]
        best, bestd = None, 0
        for delta in range(N):
            sc = L33.score_seq(model, [(x + delta) % N for x in plain])
            if best is None or sc > best:
                best, bestd = sc, delta
        out.append((g, best, bestd))
    return out


def summarise(scores):
    return [s for (_, s, _) in scores]


def arm(seq, K, model):
    """Return (mean S, per-window S list)."""
    sc = window_scores(seq, K, model)
    return statistics.fmean(summarise(sc)), summarise(sc)


def null_distribution(seq, need, model, draws=24, seed=7):
    """Two nulls, because they answer different questions:

    * `means` - spread of the mean S across random keys, which is the noise on the headline
      number (323 windows make it tight: sd ~0.007 on the corpus);
    * `pooled` - every individual window score under every random key, which is what a
      per-window comparison must use.  The first version compared per-window scores against
      the 95th percentile of the *means*, which is a different distribution and made a null
      ladder look as if 49 % of its windows were extreme.
    """
    rng = random.Random(f"lane34|null|{seed}")
    means, pooled = [], []
    for _ in range(draws):
        K = [rng.randrange(N) for _ in range(need)]
        m, per = arm(seq, K, model)
        means.append(m)
        pooled.extend(per)
    return means, pooled


def report(name, seq, ladder_K, model, null):
    null_means, null_pooled = null
    m, per = arm(seq, ladder_K, model)
    mu = statistics.fmean(null_means)
    sd = statistics.pstdev(null_means)
    z = (m - mu) / sd if sd > 0 else float("nan")
    p95 = sorted(null_pooled)[int(0.95 * (len(null_pooled) - 1))]
    above = sum(1 for x in per if x > p95)
    print(f"{name:>18}  mean S {m:7.4f}   null {mu:7.4f} +- {sd:.4f}   z {z:+6.2f}   "
          f"windows above null p95: {above}/{len(per)}")
    return z, above / max(1, len(per)), m


def plants():
    model = L33.train_trigram(L33.english(240000, off=200000))
    n = 1200                                   # 30 windows, enough to see a separation
    rng = random.Random("lane34|plants")
    P = L33.english(n, off=rng.randrange(0, 100000))
    lad = dict(ladders(8 * n))          # slack for filter skips

    print("power on plants, 1200 runes, W =", W)
    for q2, label in ((0.0, "KEYSKIP (no layer)"), (0.02, "V-TWOLAYER Q2=0.02"),
                      (0.05, "V-TWOLAYER Q2=0.05"), (0.186, "V-TWOLAYER Q2=0.186")):
        K = lad["totient_prime"]
        if q2 == 0.0:
            A, _ = L33.strict_encode(P, K)
            C = A
        else:
            C, _, _ = L33.plant(P, K, q2, rng)
        null = null_distribution(C, n, model, draws=16)
        report(label, C, K, model, null)

    # control: the same instrument on a uniform plaintext must not fire
    U = [rng.randrange(N) for _ in range(n)]
    A, _ = L33.strict_encode(U, lad["totient_prime"])
    null = null_distribution(A, n, model, draws=16)
    print()
    report("uniform plaintext", A, lad["totient_prime"], model, null)
    return 0


def power_full():
    """Power at the corpus's own length, so the z values are comparable.

    The 1200-rune plant below runs on 30 windows; the corpus runs on 323, and the null sd of
    the mean falls as 1/sqrt(windows). Comparing those two z values directly would overstate
    the corpus's sensitivity by a factor of ~3.
    """
    model = L33.train_trigram(L33.english(240000, off=200000))
    n = 12956
    rng = random.Random("lane34|powerfull")
    P = L33.english(n, off=rng.randrange(0, 20000))
    K = dict(ladders(8 * n))["totient_prime"]
    print(f"power at n = {n}, {len(windows(P))} windows of {W}")
    for q2, label in ((0.0, "KEYSKIP"), (0.02, "V-TWOLAYER Q2=0.02"), (0.05, "V-TWOLAYER Q2=0.05")):
        if q2 == 0.0:
            C, _ = L33.strict_encode(P, K)
        else:
            C, _, _ = L33.plant(P, K, q2, rng)
        null = null_distribution(C, 2 * n, model, draws=12)
        report(label, C, K, model, null)
    return 0


def lp2():
    model = L33.train_trigram(L33.english(240000, off=200000))
    seq = [r for pg in lc.pages_unsolved() for r in pg]
    print(f"corpus {len(seq)} runes, {len(windows(seq))} windows of {W}")
    need = 2 * len(seq)          # slack for filter skips across 12 956 runes
    null = null_distribution(seq, need, model, draws=24)
    print(f"null: {len(null[0])} random keys, mean {statistics.fmean(null[0]):.4f} "
          f"+- {statistics.pstdev(null[0]):.4f}; {len(null[1])} pooled window scores")
    best = None
    for name, K in ladders(need):
        z, frac, m = report(name, seq, K, model, null)
        if best is None or z > best[0]:
            best = (z, name, frac, m)
    print(f"\nbest: {best[1]} z = {best[0]:+.2f}, fraction above null p95 = {best[2]:.3f}")
    return 0


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "lp2"
    if mode == "plants":
        return plants()
    if mode == "powerfull":
        return power_full()
    return lp2()


if __name__ == "__main__":
    sys.exit(main())
