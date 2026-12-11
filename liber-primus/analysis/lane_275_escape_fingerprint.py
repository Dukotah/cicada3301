"""Lane 275: the escape rule leaves a fingerprint in the ciphertext alone.

If a page is written with the AN END rule, a plaintext F is copied literally, so the
ciphertext gains an extra F on top of the ~1/29 that every rune gets by chance:

    P(c = F) = P(p = F) + P(p != F)/29  ~  0.025 + 0.975/29 = 5.9 %
    P(c = x) = P(p = x) + P(p != F)/29  ~        1/29 = 3.4 %   for x != F

So the F rate alone, with no key, flags whether a page even has the escape branch.
This lane measures it per page and for the whole unsolved corpus, with an exact
binomial tail against 1/29, and compares with the one page known to carry the rule.
"""
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402

FILES = ["relikd_p15-22.txt", "relikd_p23-26.txt", "relikd_p27-32.txt",
         "relikd_p33-39.txt", "relikd_p40-53.txt", "relikd_p54-55.txt"]


def binom_tail(k, n, p):
    """P(X >= k) for X ~ Bin(n, p)"""
    if k <= 0:
        return 1.0
    lg = math.lgamma
    tot = 0.0
    for i in range(k, n + 1):
        tot += math.exp(lg(n + 1) - lg(i + 1) - lg(n - i + 1) + i * math.log(p) + (n - i) * math.log(1 - p))
    return min(tot, 1.0)


def counts(seq):
    c = np.bincount(np.asarray(seq, dtype=np.int32), minlength=29)
    return c


def main():
    out = {"baseline": 1 / 29, "expected_with_escape": 0.025 + 0.975 / 29, "pages": {}}
    allr = []
    for f in FILES:
        r = np.array(m264.runes(os.path.join(m264.LP, "data/sources", f)), dtype=np.int32)
        if len(r) < 60:
            continue
        allr.append(r)
        c = counts(r)
        n = int(c.sum())
        kF = int(c[0])
        others = c[1:]
        out["pages"][f] = {
            "runes": n, "F": kF, "F_rate": round(kF / n, 4),
            "mean_other_rate": round(float(others.mean()) / n, 4),
            "ratio_F_to_others": round((kF / n) / (float(others.mean()) / n), 2),
            "p_value_vs_1_29": float(f"{binom_tail(kF, n, 1/29):.3g}"),
        }
    cat = np.concatenate(allr)
    c = counts(cat)
    n = int(c.sum())
    out["corpus"] = {"runes": n, "F": int(c[0]), "F_rate": round(int(c[0]) / n, 4),
                     "mean_other_rate": round(float(c[1:].mean()) / n, 4),
                     "expected_if_escape": round((0.025 + 0.975 / 29) * n, 1),
                     "p_value_vs_1_29": float(f"{binom_tail(int(c[0]), n, 1/29):.3g}"),
                     "p_value_vs_escape_model": float(f"{binom_tail(int(c[0]), n, 0.025 + 0.975/29):.3g}"),
                     "full_histogram": [int(x) for x in c]}

    # the control page: AN END, which is known to carry the rule
    import lane_263_anend_std as m263
    bs = m263.blocks()
    pg = np.array(list(bs[0]) + list(bs[1]), dtype=np.int32)
    cp = counts(pg)
    out["anend_control"] = {"runes": int(cp.sum()), "F": int(cp[0]),
                            "F_rate": round(int(cp[0]) / int(cp.sum()), 4),
                            "note": "known to carry the escape rule; 85 runes is too few to test"}

    print(json.dumps(out, ensure_ascii=False, indent=1))
    with open(os.path.join(m264.LP, "analysis/lane_275_escape_fingerprint.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
