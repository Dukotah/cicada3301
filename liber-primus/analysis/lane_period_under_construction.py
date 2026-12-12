"""Does my lag-coincidence test survive V-DELETE and V-SILENT?  Plant first, then claim.

`lag_spectrum.py` tests a short periodic key by the coincidence rate P(c_i == c_{i+d}) and found
nothing at d = 2..200.  That test assumes ciphertext positions align one-to-one with source
positions -- true for keyskip, false under deletion or silent symbols, where the printed pair at
distance d corresponds to a source distance k >= d and the key phase coincides only when k is a
multiple of the period.  So the same plant may fall below the same bar, which would make the
claim "no periodic key" a statement about keyskip only.

This plants a period-8 key (the solved page's DIVINITY period) three ways and reports the z that
my own bar uses (z = 3.66 family-wise):
  KEYSKIP    -- strict filter, no deletion (the construction lag_spectrum.py assumes)
  V-DELETE   -- strict filter, then 18.7 % of cipher runes deleted
  V-SILENT   -- mod 36, 29 printed, 7 silent (kept simple: iid silent symbols at 7/36)

Nothing about LP2 here: this is purely a measurement of the instrument.
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_continuous2 as lc  # noqa: E402

N = 29
PERIOD = 8
BAR = 3.66


def strict(P, K):
    out, j, cp = [], 0, None
    for p in P:
        while (p + K[j]) % N == cp:
            j += 1
        cp = (p + K[j]) % N
        out.append(cp)
        j += 1
    return out


def rate_at(C, d):
    n = len(C) - d
    if n < 50:
        return None
    hit = sum(1 for i in range(n) if C[i] == C[i + d])
    p0 = 1.0 / N
    se = math.sqrt(p0 * (1 - p0) / n)
    return hit / n, n, (hit / n - p0) / se


def main():
    rng = random.Random(4242)
    L = 3000
    P = lc.english_stream(L + 400)
    K = [(i % PERIOD) * 3 + 1 for i in range(4 * L)]        # period-8 key, arbitrary values
    arms = {}

    A = strict(P, K)
    arms["KEYSKIP"] = A[:L]

    keep = [rng.random() >= 0.187 for _ in A]
    arms["V-DELETE"] = [c for c, k in zip(A, keep) if k][:L]

    # V-SILENT: mod-36 cipher, symbols >= 29 print nothing
    K36 = [k % 36 for k in K]
    A36, j, cp = [], 0, None
    for p in P:
        while (p + K36[j]) % 36 == cp:
            j += 1
        cp = (p + K36[j]) % 36
        A36.append(cp)
        j += 1
    vis = [c for c in A36 if c < 29]
    arms["V-SILENT"] = vis[:L]

    print(f"period-8 key, bar z = {BAR} (family-wise over d = 2..200 in lag_spectrum.py)")
    print(f"{'construction':11s} {'|C|':>5} {'d':>4} {'rate':>8} {'n':>6} {'z':>7}")
    for name, C in arms.items():
        for d in (PERIOD, 2 * PERIOD, 3 * PERIOD, 13, 26):
            r = rate_at(C, d)
            if r is None:
                continue
            v, n, z = r
            flag = "  <-- fires" if z > BAR else ""
            print(f"{name:11s} {len(C):5d} {d:4d} {v:8.4f} {n:6d} {z:+7.2f}{flag}")

    # max over the whole scanned range, the way the original test decides
    print("\nmax z over d = 2..200 (this is what the original bar was set against):")
    for name, C in arms.items():
        best = max((rate_at(C, d)[2], d) for d in range(2, min(201, len(C) // 2)))
        print(f"  {name:11s} max z {best[0]:+6.2f} at d = {best[1]}  "
              f"{'ABOVE bar' if best[0] > BAR else 'below bar -> this construction is invisible'}")


if __name__ == "__main__":
    main()
