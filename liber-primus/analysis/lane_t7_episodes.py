"""Lane 52 — T7's shape: clusters of long gaps, not a varying rate.  Episodes, and what they predict.

Lane 51 established two things with one instrument and matched nulls:

  * the *dispersion* of doublet counts is at the null at both scales (55 segments z +0.53, 13 bins of
    1000 runes z +0.90) — so there is no evidence of rate heterogeneity in the counts, and the hand
    argument that read a "contrast of 4" off the bin maxima and minima was reading Poisson noise;
  * the *autocorrelation* of the gaps is +0.380 against an H0 null of -0.016 +- 0.091 (z +4.38).

What kind of structure raises the second without the first?  Not a slowly varying rate: adjacent gaps then
share a rate and the extra variance shows up in the dispersion at the same time, and lane 51's H1 shows the
autocorrelation barely moves however much the dispersion is inflated.

This lane tests the other shape: *episodes* — a bounded stretch of the stream inside which the suppression
is much higher, so that the gaps inside it are long and adjacent to each other.  The parameters are read
off the corpus, not fitted:

    the ten gaps above 300 are at gap indices 8, 9, 17, 18, 19, 25, 44, 63, 64, 67 and their adjacent
    clusters are (8,9), (17,18,19), (63,64) -> three clusters, ~1100 runes each, local rate ~4x lower

The global doublet count then pins the two rates: with three episodes of 1100 runes and a 4x ratio,
`3300 r_in + 9656 r_out = 86` gives r_out = 0.008205 (mean gap 122) and r_in = 0.002051 (mean gap 488).
The prediction is then ac1 and the dispersion, both out of sample — nothing is tuned to them.

Usage: py -3 lane_t7_episodes.py [nsim]
"""
import math
import os
import random
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_t7_session as T7            # noqa: E402
import lane_vdelete_markov as VD        # noqa: E402

N = 29
Q = 1.0 / 29.0


def s_from_rate(r):
    """Invert r(s) = q(1-s)/(1-q s): the suppression that yields a doublet rate r."""
    return (Q - r) / (Q * (1.0 - r))


def sim_episodes(seglens, nep, ep_len, r_in, r_out, seed):
    rng = random.Random(seed)
    L = sum(seglens)
    s_in, s_out = s_from_rate(r_in), s_from_rate(r_out)
    supp = [s_out] * L
    for _ in range(nep):
        w = max(20, int(rng.expovariate(1.0 / ep_len)))
        a = rng.randrange(0, max(1, L - w))
        for i in range(a, min(L, a + w)):
            supp[i] = s_in
    P = T7.eng(L, seed ^ 0x5EED)
    K = [rng.randrange(N) for _ in range(4 * L)]
    return T7.positions(T7.encipher(P, K, supp, seed=seed ^ 0xC0FFEE))


def main():
    nsim = int(sys.argv[1]) if len(sys.argv) > 1 else 120
    seglens = T7.segments()
    bins = T7.bins_of(seglens)
    seq = [r for pg in T7.pages() for r in pg]
    pos = T7.positions(seq)
    g = T7.gaps(pos)
    obs = T7.measure(pos, seglens, bins)
    L = len(seq)
    print(f"corpus {L} runes, {len(pos)} doublets; observed segments {obs[0]:.2f}, "
          f"bins {obs[1]:.2f}, ac1 {obs[2]:+.4f}")

    clusters = [(8, 9), (17, 18, 19), (63, 64)]
    print(f"gaps above 300 at indices {[k for k in range(len(g)) if g[k] > 300]}, "
          f"clusters {clusters}")

    # the two rates are pinned by the global count and the 4x ratio, not fitted to ac1
    nep, ep_len, ratio = 3, 1100.0, 4.0
    span = nep * ep_len
    r_out = len(pos) / (span / ratio + (L - span))
    r_in = r_out / ratio
    print(f"episodes {nep} x {ep_len:.0f} = {span:.0f} runes; r_out {r_out:.6f} (mean gap "
          f"{1 / r_out:.0f}), r_in {r_in:.6f} (mean gap {1 / r_in:.0f}); "
          f"s_out {s_from_rate(r_out):.4f}, s_in {s_from_rate(r_in):.4f}")

    for nep2, ep_len2, ratio2 in ((3, 1100.0, 4.0), (3, 1100.0, 6.0), (3, 700.0, 6.0),
                                  (5, 700.0, 4.0), (3, 1650.0, 4.0)):
        span2 = nep2 * ep_len2
        rout2 = len(pos) / (span2 / ratio2 + (L - span2))
        rin2 = rout2 / ratio2
        rows = [T7.measure(sim_episodes(seglens, nep2, ep_len2, rin2, rout2, 7000 + 31 * t),
                           seglens, bins) for t in range(nsim)]
        s = T7.summarise(f"{nep2} episodes x {ep_len2:.0f}, ratio {ratio2}", rows)
        print(f"    observed z: segments {T7.z(obs[0], s[0], s[1]):+.2f}, "
              f"bins {T7.z(obs[1], s[2], s[3]):+.2f}, ac1 {T7.z(obs[2], s[4], s[5]):+.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
