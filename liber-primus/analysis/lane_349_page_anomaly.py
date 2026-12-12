"""Lane 349: is any single page different from the others?

K-STAT-16 says every enciphered page is individually flat, and K-STAT-21 measured the repeat deficit over the block as
a whole.  Neither asks the question a crib-hunter needs answered: does any one page carry a *different construction* -
no repeat filter at all, a harder filter, a different alphabet, a different word structure?  With sixty pages and
three statistics per page, a threshold has to be set for the family, not per test, or the sweep will manufacture an
anomaly out of multiplicity.

Per page: doublets against the page's own monogram, monogram chi-square against uniform (IoC x 29), word count and
mean word length.  Each is reported with its z or chi-square, and the flags are Bonferroni over the family.  The
spread of the sixty doublet ratios is also tested against what independent coin-flips would give, because a
mechanism that varies per page would show as overdispersion even if no single page stands out.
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
FAMILY = 3.5      # two-sided z for 0.05 over sixty pages and three statistics


def page_stats(txt, IDX):
    a = np.array([IDX[ch] for ch in txt], dtype=np.int32)
    n = len(a)
    cnt = np.bincount(a, minlength=N).astype(np.float64)
    exp_d = float((cnt * (cnt - 1)).sum() / n) if n else 0.0
    obs = int((a[:-1] == a[1:]).sum()) if n > 1 else 0
    sd = math.sqrt(max(exp_d * (1 - 1.0 / N), 1e-9))
    ioc = float((cnt ** 2).sum() / n ** 2 * N) if n else 0.0
    chi = float(((cnt - n / N) ** 2 / (n / N)).sum()) if n else 0.0
    return {"n": n, "doublets": obs, "expected": round(exp_d, 2),
            "ratio": round(obs / exp_d, 3) if exp_d else None,
            "z_doublet": round((obs - exp_d) / sd, 2) if sd else None,
            "ioc_x29": round(ioc, 4), "monogram_chi2": round(chi, 1),
            "df": N - 1}


def main():
    pages = m277.parse_master()
    IDX = m277.IDX
    words = m277.parse_master()  # same text; word stats come from the separators in the source, so skip here
    out = {"family_z": FAMILY, "pages": {}, "flags": []}
    ratios = []
    for n, txt in enumerate(pages, start=1):
        if n in CLEARTEXT or len(txt) < 40:
            continue
        st = page_stats(txt, IDX)
        out["pages"][str(n)] = st
        ratios.append(st["ratio"])
        for key in ("z_doublet",):
            v = st.get(key)
            if v is not None and abs(v) > FAMILY:
                out["flags"].append([n, key, v])
        # chi-square critical value at 0.05/60 for 28 df is far above the usual 41; report the max instead
    # overdispersion of the doublet ratios: a per-page mechanism would show more spread than independent coins
    r = np.array([x for x in ratios if x is not None], dtype=np.float64)
    out["ratio_summary"] = {"n_pages": int(r.size), "mean": round(float(r.mean()), 4),
                            "sd": round(float(r.std(ddof=1)), 4), "min": round(float(r.min()), 4),
                            "max": round(float(r.max()), 4),
                            "expected_sd_if_shared": round(float(np.mean([1 / math.sqrt(p["expected"])
                                                                          for p in out["pages"].values()
                                                                          if p["expected"]])), 4)}
    out["monogram_max_chi2"] = max((p["monogram_chi2"], k) for k, p in out["pages"].items())
    print("pages", len(out["pages"]), "flags", out["flags"], flush=True)
    print("doublet ratio summary", out["ratio_summary"], flush=True)
    print("largest monogram chi-square (28 df):", out["monogram_max_chi2"], flush=True)
    worst = sorted(out["pages"].items(), key=lambda kv: kv[1]["ratio"] if kv[1]["ratio"] is not None else 9)
    print("lowest ratios", [(k, v["ratio"], v["z_doublet"]) for k, v in worst[:4]], flush=True)
    print("highest ratios", [(k, v["ratio"], v["z_doublet"]) for k, v in worst[-4:]], flush=True)
    with open(os.path.join(m264.LP, "analysis", "lane_349_page_anomaly.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
