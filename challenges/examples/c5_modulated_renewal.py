"""Candidate C5 mechanism: modulated renewal ("a leak schedule with a drifting period").

Story: a repeat is let through not by an independent coin at each position, but on a schedule: the
encipherer's tool (or its key generator) allows the next repeat after a roughly regular interval, and that
interval drifts slowly from one leak to the next. Regular spacing keeps window counts steady (no smooth rate
heterogeneity, S3 = 0); the drift makes consecutive gaps alike (T7 > 0).

Free parameters (4):
  MEAN   mean gap in rune pairs (sets the doublet count)
  KAPPA  gamma shape of each gap (1 = memoryless as in the flat filter; > 1 = more regular)
  PHI    lag-1 persistence of the log mean gap from one leak to the next (0 = no drift)
  SIGMA  stationary sd of the log mean gap
Runes: a uniform no-repeat chain, with an exact doublet at each scheduled site (no triples).
"""
import numpy as np

MEAN, KAPPA, PHI, SIGMA = 150.0, 4.0, 0.5, 0.7
N = 29


def sites(rng, n_pairs):
    out, t = [], int(rng.integers(0, int(MEAN)))
    a = rng.normal(0, SIGMA)
    while True:
        mu = MEAN * np.exp(a - SIGMA ** 2 / 2)
        g = max(2, int(round(rng.gamma(KAPPA, mu / KAPPA))))
        t += g
        if t >= n_pairs - 1:
            return np.array(out, dtype=np.int64)
        out.append(t)
        a = PHI * a + np.sqrt(max(0.0, 1 - PHI ** 2)) * rng.normal(0, SIGMA)


def generate(rng, page):
    n = len(page)
    x = np.cumsum(np.concatenate([[rng.integers(N)], rng.integers(1, N, n - 1)])) % N   # no-repeat chain
    for p in sites(rng, n - 1):
        x[p + 1] = x[p]
        if p + 2 < n and x[p + 2] == x[p + 1]:
            bad = {int(x[p + 1])} | ({int(x[p + 3])} if p + 3 < n else set())
            c = int(rng.integers(N))
            while c in bad:
                c = int(rng.integers(N))
            x[p + 2] = c
    return x
