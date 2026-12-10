"""Lane 53 — T7's own power: the corpus cannot identify the mechanism it exposed, and here is the length that can.

Lanes 51 and 52 measured what T7 is:

  * H0, constant suppression: ac1 -0.016 +- 0.091 on this corpus, observed +0.380 (z +4.38); the count
    dispersions are at the null at both scales (+0.53 over segments, +0.90 over thousand-rune bins), so the
    anomaly is not "the rate varies", it is "the long gaps come in clusters";
  * H1, per-segment rate: inflating the dispersion from 54 to 210 leaves ac1 in 0.02-0.09.  Dead;
  * H2, three low-rate episodes of 1100 runes at a 4-6x lower rate (parameters read off the gap clusters,
    not fitted): dispersion at the null (-0.4 to -0.7), ac1 +0.07 to +0.09 with sd 0.14, so the excess drops
    from 4.4 sd to about 2.1 sd.

The episode shape is therefore consistent with the corpus and no rate-heterogeneity model is, but the
autocorrelation at 85 gaps has a null sd near 0.1: T7 can reject uniformity and cannot identify which
non-uniform structure produced it.  This lane measures that limit: H0 and H2 side by side at increasing
stream lengths, and the length at which they separate at 80 % power.  That is the "fixed finish line" C18
asks for, stated in runes rather than in hopes.

The engine is the construction's own coin rewritten on the difference stream.  A printed repeat fires
exactly when `(p_i - p_{i-1}) = (K[j_prev] - K[j])` mod 29, where `j` is the pointer at position i and
`j_prev` the pointer at the previous printed position; that is one comparison per position once the
plaintext differences are precomputed, which is what makes the long lengths affordable.  It is checked
against lane 51's H0 at the corpus length (86 doublets, ac1 near the null) before the curve is run.

Usage: py -3 lane_t7_power.py [nsim]
"""
import os
import random
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_t7_session as T7           # noqa: E402
import lane_vdelete_markov as VD       # noqa: E402

N = 29
Q = 1.0 / 29.0
S_STAR = T7.S_STAR


def pos_fast(P, K, supp, seed=0):
    """Doublet positions of the KEYSKIP construction, one comparison per position."""
    rng = random.Random(seed)
    rnd = rng.random
    d = [(P[i] - P[i - 1]) % N for i in range(1, len(P))]
    out = []
    # position 0 consumed key index 0, so position 1 starts at j = 1 with jprev = 0
    j, jprev = 1, 0
    nk = len(K)
    for i, di in enumerate(d):
        sp = supp[i + 1] if len(supp) > 1 else supp[0]
        if jprev is not None:
            while j < nk and (di + K[j] - K[jprev]) % N == 0 and rnd() < sp:
                j += 1
            if j < nk and (di + K[j] - K[jprev]) % N == 0:
                out.append(i + 1)
        jprev = j
        j += 1
    return out


def s_from_rate(r):
    return (Q - r) / (Q * (1.0 - r))


def supp_episodes(L, nep, ep_len, r_in, r_out, seed):
    rng = random.Random(seed)
    supp = [s_from_rate(r_out)] * L
    s_in = s_from_rate(r_in)
    for _ in range(nep):
        w = max(20, int(rng.expovariate(1.0 / ep_len)))
        a = rng.randrange(0, max(1, L - w))
        for i in range(a, min(L, a + w)):
            supp[i] = s_in
    return supp


def measure(P, supp, seed):
    rng = random.Random(seed)
    K = [rng.randrange(N) for _ in range(4 * len(P) + 8)]
    pos = pos_fast(P, K, supp, seed=seed ^ 0xBEEF)
    return pos


def main():
    nsim = int(sys.argv[1]) if len(sys.argv) > 1 else 40
    base = [r for pg in T7.pages() for r in pg]
    L0 = len(base)
    print(f"validation at the corpus length {L0}; lane 51's H0 gives 85.8 doublets and ac1 -0.016 +- 0.091")
    for t in range(3):
        p = measure(base, [S_STAR] * L0, 4000 + t)
        print(f"  fast engine, H0 sim {t}: {len(p)} doublets, ac1 {T7.ac1(T7.gaps(p)):+.4f}")

    print(f"\n{nsim} sims per cell; episodes are three of 1100 runes at a 4x lower rate, placed at random")
    print(f"{'length':>8} {'doublets':>9} {'H0 ac1':>18} {'episode ac1':>18} {'power':>7}")
    for mult in (1, 2, 4, 8):
        L = L0 * mult
        P = (base * mult)[:L] if mult > 1 else base
        nep = 3 * mult
        ep_len = 1100.0
        covered = nep * ep_len
        # the global doublet count pins the two rates: covered*rin + (L-covered)*rout = 86*mult
        rout = 86 * mult / (L - covered + covered / 4.0)
        rin = rout / 4.0
        a0, a2 = [], []
        for t in range(nsim):
            a0.append(T7.ac1(T7.gaps(measure(P, [S_STAR] * L, 6000 + t))))
            supp = supp_episodes(L, nep, ep_len, rin, rout, 7000 + t)
            a2.append(T7.ac1(T7.gaps(measure(P, supp, 8000 + t))))
        thr = sorted(a0)[int(0.95 * len(a0))]
        pw = sum(1 for x in a2 if x > thr) / len(a2)
        print(f"{L:8d} {86 * mult:9d} {statistics.fmean(a0):+9.4f}+-{statistics.pstdev(a0):.4f} "
              f"{statistics.fmean(a2):+9.4f}+-{statistics.pstdev(a2):.4f} {pw:7.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
