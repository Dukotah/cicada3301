"""Page 2's monogram is the one outlier in sixty: is it a real anomaly or a short-page artefact with one rune in it?

Lane 349's family sweep flagged nothing on the doublet statistic, but its largest monogram chi-square - page 2 at
84.6 on 28 degrees of freedom - sits well past the Bonferroni threshold for sixty pages.  That is either the first
page-level anomaly this map has ever found or an artefact, and the difference is cheap to establish: the exact
p-value under the correct null (the page's own length, draws from the block's own frequencies rather than from
uniform), the runes that carry the excess, and whether the excess is one rune's worth of counting.
"""
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402

N = 29
CLEARTEXT = {1, 4, 5, 6, 7, 8, 9, 10, 11, 12, 15, 73}


def chi2_sf(x, df):
    """survival function of the chi-square, integer df, by the incomplete gamma series"""
    if x <= 0:
        return 1.0
    a, k = x / 2.0, df / 2.0
    term = 1.0 / k
    total = term
    for i in range(1, 200):
        term *= a / (k + i)
        total += term
        if term < 1e-14 * total:
            break
    lower = total * math.exp(-a + k * math.log(a) - math.lgamma(k))
    return max(0.0, 1.0 - lower)


def main():
    pages = m277.parse_master()
    IDX = m277.IDX
    unsolved = [n for n, t in enumerate(pages, start=1) if n not in CLEARTEXT and len(t) >= 40]
    counts = {}
    for n in unsolved:
        a = np.array([IDX[ch] for ch in pages[n - 1]], dtype=np.int32)
        counts[n] = np.bincount(a, minlength=N).astype(np.float64)
    block = np.sum(list(counts.values()), axis=0)
    block_freq = block / block.sum()
    out = {"block_freq": [round(float(v), 4) for v in block_freq], "pages": {}}

    worst = None
    for n, c in counts.items():
        size = c.sum()
        exp = block_freq * size
        chi_unif = float(((c - size / N) ** 2 / (size / N)).sum())
        chi_block = float(((c - exp) ** 2 / exp).sum())
        p_unif = chi2_sf(chi_unif, N - 1)
        p_block = chi2_sf(chi_block, N - 1)
        out["pages"][str(n)] = {"n": int(size), "chi_unif": round(chi_unif, 2), "p_unif": p_unif,
                                "chi_block": round(chi_block, 2), "p_block": p_block}
        if worst is None or p_block < worst[1]:
            worst = (n, p_block, chi_block, chi_unif, p_unif, c, size)
    n, p_b, chi_b, chi_u, p_u, c, size = worst
    order = np.argsort(-(c - block_freq * size) / np.sqrt(block_freq * size))
    out["worst"] = {"page": n, "chi_block": round(chi_block, 2), "p_block": p_b,
                    "chi_unif": round(chi_unif, 2), "p_unif": p_u, "n": int(size),
                    "bonferroni_p_block": min(1.0, p_b * len(counts)),
                    "top_excess_runes": [[int(j), int(c[j]), round(float(block_freq[j] * size), 2)]
                                         for j in order[:6]]}
    print("worst page by block-null:", out["worst"], flush=True)
    for key in ("2", "3", "21", "23", "29", "30"):
        if key in out["pages"]:
            print("page", key, out["pages"][key], flush=True)
    with open(os.path.join(m264.LP, "analysis", "lane_350_page2.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
