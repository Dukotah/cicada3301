"""Lane 49 — the lag-2 sample-size bound, recomputed from first principles.

L6 in the audit's queue is "the sample size at which a lag-2 test could see the difference between two
constructions".  The number has been carried in prose (464 701 for 3 sigma, 1 290 836 for 5 sigma) and in
the triage table, but the derivation is three lines of algebra over the round-18 filter model, so this
file pins it instead of inheriting it:

    q      = 1/29                       the uniform coincidence rate
    lambda = the coin model's decay     rate(k) = q + (1 - q) * lambda^k
    e      = (1 - q) * lambda^2         the lag-2 rate excess over q
    n(k)   = k^2 * q * (1 - q) / e^2    the k-sigma sample size for a Bernoulli rate test

The last line is the only place a convention enters: a count statistic with mean `n p` and variance
`n p (1 - p)` reaches a k-sigma excess of size `e` when `e n >= k sqrt(n p (1 - p))`, i.e.
`n >= k^2 p (1 - p) / e^2`.  Chebyshev gives the same shape with `k^2` replaced by `1/eps`, so nothing
below depends on normality.

Usage: py -3 lane_lag2_bound.py
"""
import math

Q = 1.0 / 29.0
CORPUS = 12956


def decay_from_suppression(s):
    """The coin model's per-lag decay: a repeat is redrawn with probability s."""
    # rate(1) = q + (1-q) * lambda  with the observed lag-1 rate fixing lambda
    return s


def main():
    # the observed doublet rate fixes the suppression, as in round18/L2's PREREG
    obs = 86.0 / 12955.0
    q = Q
    # r(s) = q (1-s) / (1 - q s)  ->  s* such that r = obs
    # obs (1 - q s) = q (1 - s)  ->  obs - obs q s = q - q s  ->  s (q - obs q) = q - obs
    s = (q - obs) / (q - obs * q)
    rho = q * s / (1.0 - q * s)
    print(f"observed lag-1 doublet rate      {obs:.8f}   (86 / 12955)")
    print(f"implied suppression s*           {s:.6f}      (round18 PREREG: 0.8129)")
    print(f"extra key draws per rune rho     {rho:.6f}      (PREREG: 0.028839)")
    print(f"predicted extra draws over 12956 {rho * CORPUS:.1f}   (PREREG: 373.7)")

    # decay: the coin model gives rate(k) = q + (1 - q) * lambda^k, with rate(1) = q(1-s)/(1-qs)
    lam = (obs - q) / (1.0 - q)
    print(f"\nlambda from the lag-1 rate       {lam:+.6f}")
    print(f"  cross-check: rho = -lambda     {-rho:+.6f}   (they agree to {abs(-rho - lam):.2e})")
    e = (1.0 - q) * lam * lam
    print(f"lag-2 excess e = (1-q) lambda^2  {e:.9f}   (triage table: 0.000803)")
    print(f"  direct check rate(2) - q       {((obs - q) * lam):.9f}")

    print(f"\n{'k':>3} {'n required':>14} {'corpus multiple':>16}")
    for k in (3, 5):
        n = k * k * q * (1.0 - q) / (e * e)
        print(f"{k:3d} {n:14,.0f} {n / CORPUS:16.1f}")
    print("\ntriage table says 464 701 and 1 290 836; corpus is 12 956, so the lag-2 test needs the")
    z = 3.0 * math.sqrt(CORPUS * q * (1.0 - q))
    print(f"book {464701 / CORPUS:.1f} times over.  At LP2's length a 3-sigma bar is z = {z:.1f} counts,")
    print(f"and the expected lag-2 excess is {e * CORPUS:.1f} counts — {e * CORPUS / z:.3f} of the bar.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
