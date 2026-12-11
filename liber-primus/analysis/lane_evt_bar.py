#!/usr/bin/env python3
"""lane 75 -- extreme-value bar for the DP scorer, fitted on the running sweep.

Why this exists
---------------
The z reported by every lane is (score - mu) / sd where mu, sd come from a null
of ~240-rune random keys.  That is the right scale for ONE candidate.  It is NOT
the right scale for a MAXIMUM over 10^9 candidates, and the running 2**32 sweep
made the difference visible: at 49 807 360 candidates we had already collected
47 exceedances of z=6.  Under a Gaussian null the expected count is
49.8e6 * 9.9e-10 = 0.05.  So the scorer's null has a fat upper tail, and every
"z" printed so far overstates significance by a lot once you take a maximum.

This lane fits the tail from the exceedances the sweep has already logged and
extrapolates the bar to the full 2**32 (and to any other multiplicity).

Method
------
Peaks-over-threshold with an exponential tail: for z > u,
    P(z > u + t) = rate(u) * exp(-t / beta),  beta = mean excess over u.
beta is the method-of-moments (= MLE for the exponential) estimate.  With only
exceedances stored we cannot see sub-threshold scores, which is fine: the
exponential fit only uses the exceedances.

Then for a sweep of N candidates, the number above z is
    N * rate(u) * exp(-(z-u)/beta)
and the bar at family-wise level a is the z where that expectation equals a
(default a = 1, i.e. "expected one false flag per sweep").  The median of the
maximum and its 5/95 % quantiles come from P(max < z) = exp(-N p(z)).

Usage
-----
    py -3 lane_evt_bar.py gpu_block_py27.json [--u 6.0] [--total 4294967296]
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def gaussian_tail(z: float) -> float:
    return 0.5 * math.erfc(z / math.sqrt(2.0))


def gaussian_quantile_max(n: float) -> float:
    """z such that n * gaussian_tail(z) = 1 (bisection)."""
    lo, hi = 0.0, 40.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if n * gaussian_tail(mid) > 1.0:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def exp_bar(rate: float, beta: float, u: float, n: float, a: float = 1.0) -> float:
    """z at which the expected number of exceedances in n trials equals a."""
    expected = n * rate
    if expected <= a:
        return float("nan")
    return u + beta * math.log(expected / a)


def max_quantiles(rate: float, beta: float, u: float, n: float, ps=(0.05, 0.5, 0.95)):
    """Quantiles of the maximum of n draws with an exponential upper tail."""
    out = []
    for p in ps:
        # P(max < z) = exp(-n*rate*exp(-(z-u)/beta)) = p
        #   => n*rate*exp(-(z-u)/beta) = -ln p
        z = u + beta * math.log(n * rate / (-math.log(p)))
        out.append(z)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("ckpt")
    ap.add_argument("--u", type=float, default=6.0)
    ap.add_argument("--total", type=float, default=float(2 ** 32))
    args = ap.parse_args(argv)

    path = args.ckpt if os.path.isabs(args.ckpt) else os.path.join(HERE, args.ckpt)
    with open(path) as fh:
        ck = json.load(fh)
    flags = [f for f in ck.get("flags", []) if f.get("z", 0.0) > args.u]
    n = float(ck["next"])
    if not flags:
        print("no exceedances above u=%.2f -- cannot fit" % args.u)
        return 1

    zs = sorted((f["z"] for f in flags), reverse=True)
    k = len(zs)
    rate = k / n
    excess = [z - args.u for z in zs]
    beta = sum(excess) / k

    print("checkpoint          %s" % os.path.basename(path))
    print("candidates scanned  %d  (%.3f %% of 2**32)" % (n, 100.0 * n / args.total))
    print("exceedances z > %.2f  %d   -> rate %.3e  (1 in %.2e)" % (args.u, k, rate, 1.0 / rate))
    print("mean excess beta    %.4f   (lambda = %.3f)" % (beta, 1.0 / beta))
    print("largest z           %s" % ", ".join("%.3f" % z for z in zs[:8]))
    print()
    print("Gaussian would give %d exceedances above %.2f (got %d)" % (
        int(round(n * gaussian_tail(args.u))), args.u, k))
    print()
    print("%-28s %10s %10s %10s" % ("multiplicity", "exp max", "median", "95 %"))
    for label, mult in (("this checkpoint", n),
                        ("2**24", 2.0 ** 24),
                        ("2**28", 2.0 ** 28),
                        ("2**32 (full sweep)", args.total),
                        ("2**34", 2.0 ** 34)):
        q05, q50, q95 = max_quantiles(rate, beta, args.u, mult)
        want = mult * rate
        exp_max = exp_bar(rate, beta, args.u, mult, 1.0) if want > 1 else float("nan")
        print("%-28s %10.2f %10.2f %10.2f   (expect %.1f exceedances, Gaussian bar %.2f)" % (
            label, exp_max, q50, q95, want, gaussian_quantile_max(mult) if mult > 0 else 0.0))
    print()
    # sensitivity: fit on the top half only (a steeper/fatter tail shows up here)
    half = zs[: max(3, k // 2)]
    beta_half = sum(z - args.u for z in half) / len(half)
    print("sensitivity: beta(top half) = %.4f, beta(all) = %.4f -> bar at 2**32 %.2f vs %.2f" % (
        beta_half, beta,
        exp_bar(len(half) / n, beta_half, args.u, args.total, 1.0),
        exp_bar(rate, beta, args.u, args.total, 1.0)))
    # a strictly Gaussian reading of the same max, for the record
    print("Gaussian bar at our own multiplicity: this checkpoint %.2f, 2**32 %.2f" % (
        gaussian_quantile_max(n), gaussian_quantile_max(args.total)))
    print()
    print("READING RULE (binding for every later lane):")
    print("  a candidate is a HIT only if z > the EVT bar at the sweep's own")
    print("  multiplicity, AND z grows with length (> 1.0 per doubling).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
