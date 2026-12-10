"""Lane 51 — what scale of non-stationarity can produce T7?  Three models, one out-of-sample statistic.

T7 is the only structure in the corpus that no admissible construction reproduces: the lag-1 autocorrelation
of the 85 inter-doublet gaps is +0.380 against a null of -0.010 +- 0.105 (lane 30/38; njloof reproduces it
independently at p = 0.0006).  The localisation is three long gaps in a row, 400 / 712 / 537 against a
typical 151, spanning runes 2739-4388.

The natural reading is "sessioned generation": the suppression rate is not constant.  But *which* kind of
non-stationarity?  A slow drift between long sessions leaves adjacent gaps independent, so it raises only
the dispersion of the counts.  A short saturated interlude (suppression switched on for a few hundred runes)
makes adjacent gaps long together, so it raises the autocorrelation.  These are different mechanisms and the
corpus can tell them apart, because the two statistics are not equally sensitive to them:

    statistic 1  Pearson dispersion of doublet counts across the 55 segments
    statistic 2  lag-1 autocorrelation of the 85 gaps

    H0  constant suppression                       both at the null
    H1  per-segment rate, logit-normal, one tau    dispersion scales with tau, ac1 stays at the null
    H2  saturated windows: nwin windows of length wlen with suppression ~1, s = S_STAR elsewhere

H1 is fitted to statistic 1 and *predicts* statistic 2.  H2 takes its window count, length and saturation
from T7's own localisation (three windows, ~400/712/537, saturated) and therefore predicts both statistics
with no free parameter.  If H2 lands and H1 does not, T7 is a measurement of saturated interludes rather
than of slow drift, and the next lane has a named target instead of an anomaly.

Every null is simulated in the same process with the same encoder at the corpus's own segmentation, so the
corpus's page lengths and the construction's own gap statistics are inside the null, not assumed.

Usage: py -3 lane_t7_session.py [nsim]
"""
import math
import os
import random
import statistics
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_continuous2 as lc          # noqa: E402
import lane_vdelete_markov as VD       # noqa: E402

N = 29
Q = 1.0 / 29.0
S_STAR = 0.812884                      # lane 33/49: r(s) = q(1-s)/(1-qs) at r = 86/12955
BIN = 1000


def pages():
    return lc.pages_unsolved()


def segments():
    return [len(pg) for pg in pages()]


def positions(C):
    return [i for i in range(1, len(C)) if C[i] == C[i - 1]]


def gaps(pos):
    return [b - a for a, b in zip(pos, pos[1:])]


def ac1(g):
    n = len(g)
    if n < 4:
        return 0.0
    a = np.array(g[:-1], dtype=float)
    b = np.array(g[1:], dtype=float)
    if a.std() == 0 or b.std() == 0:
        return 0.0
    return float(((a - a.mean()) * (b - b.mean())).mean() / (a.std() * b.std()))


def edges_of(blocks):
    out, c = [], 0
    for L in blocks:
        c += L
        out.append(c)
    return out


def counts_per_block(pos, blocks):
    e = edges_of(blocks)
    out = [0] * len(blocks)
    for i in pos:
        k = 0
        while k < len(e) and i >= e[k]:
            k += 1
        if k < len(out):
            out[k] += 1
    return out


def dispersion(counts, blocks):
    """Pearson chi-square of block counts against the pooled rate."""
    r = sum(counts) / sum(blocks)
    return sum((c - r * L) ** 2 / (r * L) for c, L in zip(counts, blocks) if r * L > 0)


def bins_of(seglens, width=BIN):
    """Fixed-width bins laid over the stream, as the hand calculation used (~1000 runes)."""
    L = sum(seglens)
    return [min(width, L - i) for i in range(0, L, width)]


def encipher(P, K, supp, seed=0):
    """KEYSKIP verbatim (lane 35 `encipher_keyskip`) with a per-position suppression probability."""
    rng = random.Random(seed)
    C, j, c_prev = [], 0, None
    for i, p in enumerate(P):
        sp = supp[i] if len(supp) > 1 else supp[0]
        while True:
            c = (p + K[j]) % N
            if c_prev is not None and c == c_prev and rng.random() < sp:
                j += 1
                continue
            break
        C.append(c)
        j += 1
        c_prev = c
    return C


def logistic(x):
    return 1.0 / (1.0 + math.exp(-x))


def eng(L, seed):
    return VD.english_plain(L, random.Random(seed))


def sim_constant(seglens, seed):
    L = sum(seglens)
    P = eng(L, seed)
    krng = random.Random(seed + 1)
    K = [krng.randrange(N) for _ in range(4 * L)]
    return positions(encipher(P, K, [S_STAR], seed=seed + 2))


def sim_segment_rate(seglens, tau, seed):
    """H1: one suppression rate per segment, logit-normal around S_STAR."""
    rng = random.Random(seed)
    L = sum(seglens)
    m = math.log(S_STAR / (1.0 - S_STAR))
    supp = []
    for Lk in seglens:
        supp.extend([logistic(m + tau * rng.gauss(0.0, 1.0))] * Lk)
    supp = supp[:L]
    P = eng(L, seed ^ 0x5EED)
    K = [rng.randrange(N) for _ in range(4 * L)]
    return positions(encipher(P, K, supp, seed=seed ^ 0xC0FFEE))


def sim_windows(seglens, nwin, wlen, s_in, seed):
    """H2: `nwin` saturated interludes of mean length `wlen`; S_STAR outside."""
    rng = random.Random(seed)
    L = sum(seglens)
    supp = [S_STAR] * L
    for _ in range(nwin):
        w = max(20, int(rng.expovariate(1.0 / wlen)))
        a = rng.randrange(0, max(1, L - w))
        for i in range(a, min(L, a + w)):
            supp[i] = s_in
    P = eng(L, seed ^ 0x5EED)
    K = [rng.randrange(N) for _ in range(4 * L)]
    return positions(encipher(P, K, supp, seed=seed ^ 0xC0FFEE))


def measure(pos, blocks, bins):
    return (dispersion(counts_per_block(pos, blocks), blocks),
            dispersion(counts_per_block(pos, bins), bins),
            ac1(gaps(pos)), len(pos))


def summarise(tag, rows):
    d1 = [r[0] for r in rows]
    d2 = [r[1] for r in rows]
    a = [r[2] for r in rows]
    n = [r[3] for r in rows]
    print(f"  {tag:<34} segments {statistics.fmean(d1):7.2f}+-{statistics.pstdev(d1):5.2f}   "
          f"1000-bins {statistics.fmean(d2):7.2f}+-{statistics.pstdev(d2):5.2f}   "
          f"ac1 {statistics.fmean(a):+.4f}+-{statistics.pstdev(a):.4f}   doublets {statistics.fmean(n):5.1f}")
    return (statistics.fmean(d1), statistics.pstdev(d1), statistics.fmean(d2),
            statistics.pstdev(d2), statistics.fmean(a), statistics.pstdev(a))


def z(obs, mu, sd):
    return (obs - mu) / sd if sd else 0.0


def main():
    nsim = int(sys.argv[1]) if len(sys.argv) > 1 else 120
    seglens = segments()
    bins = bins_of(seglens)
    seq = [r for pg in pages() for r in pg]
    pos = positions(seq)
    g = gaps(pos)
    obs = measure(pos, seglens, bins)
    print(f"corpus {len(seq)} runes, {len(seglens)} segments, {len(bins)} bins of {BIN}, "
          f"{len(pos)} doublets, {len(g)} gaps")
    print(f"observed: segments dispersion {obs[0]:.2f}, 1000-bin dispersion {obs[1]:.2f}, "
          f"ac1 {obs[2]:+.4f}, doublets {obs[3]}")
    print(f"segment counts: {counts_per_block(pos, seglens)}")
    print(f"typical gap {statistics.fmean(g):.0f}, largest three {sorted(g)[-3:]}")
    print(f"\n{nsim} sims per model, correlation is between adjacent gaps (n = {len(g) - 1} pairs)")

    base = summarise("H0 constant s = 0.8129",
                     [measure(sim_constant(seglens, 1000 + t), seglens, bins) for t in range(nsim)])
    print(f"    observed z: segments {z(obs[0], base[0], base[1]):+.2f}, "
          f"bins {z(obs[1], base[2], base[3]):+.2f}, ac1 {z(obs[2], base[4], base[5]):+.2f}")

    print("\nH1 per-segment rate, one parameter tau (fitted to the segment dispersion, then ac1 predicted)")
    grid = []
    for tau in (0.5, 1.0, 1.5, 2.0, 3.0):
        rows = [measure(sim_segment_rate(seglens, tau, 5000 + 17 * t), seglens, bins)
                for t in range(max(30, nsim // 3))]
        grid.append((tau,) + summarise(f"tau {tau:4.2f}", rows))
    tau_hat = None
    for a, b in zip(grid, grid[1:]):
        if a[1] <= obs[0] <= b[1]:
            tau_hat = a[0] + (b[0] - a[0]) * (obs[0] - a[1]) / (b[1] - a[1])
            break
    print(f"  fitted tau = {tau_hat if tau_hat is not None else 'out of grid'}")

    print("\nH2 saturated windows, parameters from T7's own localisation (three windows, mean 550, s -> 1)")
    for nwin, wlen, s_in in ((3, 550, 0.999), (3, 550, 0.95), (8, 300, 0.999), (3, 550, 0.90)):
        rows = [measure(sim_windows(seglens, nwin, wlen, s_in, 91000 + 31 * t), seglens, bins)
                for t in range(nsim)]
        s = summarise(f"{nwin} windows x {wlen}, s_in {s_in}", rows)
        print(f"    observed z: segments {z(obs[0], s[0], s[1]):+.2f}, bins {z(obs[1], s[2], s[3]):+.2f}, "
              f"ac1 {z(obs[2], s[4], s[5]):+.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
