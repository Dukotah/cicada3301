"""The same page-level sweep on the book's own pages, and how far the master's blocks drift from them.

Lane 353 established that master page boundaries do not coincide with the book's pages (52 of 73 fall inside an image
page).  Lanes 349 and 350 measured page-level statistics on master blocks, so their "page 2 is anomalous" result needs
re-measuring on the real units before it can be recorded either way, and the size of the misalignment decides how much
of the map's per-page work inherits a caveat.  This repeats the monogram sweep over the corpus's own page units and
reports, per master block, which share of its runes lie inside one image page.
"""
import json
import math
import os
import re
import sys
from collections import Counter

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402

N = 29
RUNE = set(m277.IDX)


def chi2_sf(x, df):
    if x <= 0:
        return 1.0
    a, k = x / 2.0, df / 2.0
    term, total = 1.0 / k, 1.0 / k
    for i in range(1, 200):
        term *= a / (k + i)
        total += term
        if term < 1e-14 * total:
            break
    return max(0.0, 1.0 - total * math.exp(-a + k * math.log(a) - math.lgamma(k)))


def main():
    sys.path.insert(0, os.path.join(m264.LP, "src"))
    from lp import corpus  # noqa: E402
    raw = open(os.path.join(m264.LP, "data", "scream314_lp.md"), encoding="utf-8").read()
    labels = re.findall(r"^## (.+)$", raw, re.M)
    units = []
    for lab in labels:
        p = corpus.page_by_label(lab)
        if not p:
            continue
        r = "".join(c for c in p["runes"] if c in RUNE)
        if len(r) >= 40:
            units.append((lab, r))
    block = Counter("".join(r for _, r in units))
    tot = sum(block.values())
    freq = np.array([block[m277.STD[i]] / tot for i in range(N)])

    rows = []
    for lab, r in units:
        c = np.array([Counter(r)[m277.STD[i]] for i in range(N)], dtype=float)
        size = c.sum()
        exp = freq * size
        chi = float((((c - exp) ** 2) / np.maximum(exp, 1e-9)).sum())
        rows.append({"unit": lab, "n": int(size), "chi": round(chi, 2), "p": chi2_sf(chi, N - 1)})
    rows.sort(key=lambda d: -d["chi"])
    out = {"units": len(rows), "top": rows[:6], "bonferroni_floor": rows[0]["p"] * len(rows)}

    # the same sweep on master blocks, to see whether the ordering changes with the unit
    pages = m277.parse_master()
    mrows = []
    for n, p in enumerate(pages, start=1):
        if len(p) < 40:
            continue
        c = np.array([Counter(p)[m277.STD[i]] for i in range(N)], dtype=float)
        exp = freq * c.sum()
        chi = float((((c - exp) ** 2) / np.maximum(exp, 1e-9)).sum())
        mrows.append({"block": n, "n": int(c.sum()), "chi": round(chi, 2), "p": chi2_sf(chi, N - 1)})
    mrows.sort(key=lambda d: -d["chi"])
    out["master_top"] = mrows[:4]

    # how much of each master block lies inside one image page
    master = "".join(pages)
    spans = []
    for lab, r in units:
        s = master.find(r[:60])
        if s >= 0:
            spans.append((s, s + len(r), lab))
    spans.sort()
    acc = 0
    purity = []
    for n, p in enumerate(pages, start=1):
        lo, hi = acc, acc + len(p)
        acc = hi
        if not len(p):
            purity.append({"block": n, "n": 0, "share_in_one_image": 0.0, "image": None})
            continue
        best, lab_best = 0.0, None
        for s, e, lab in spans:
            if e <= lo or s >= hi:
                continue
            share = (min(e, hi) - max(s, lo)) / len(p)
            if share > best:
                best, lab_best = share, lab
        purity.append({"block": n, "n": len(p), "share_in_one_image": round(best, 3), "image": lab_best})
    out["blocks_fully_inside_one_image"] = sum(1 for r in purity if r["share_in_one_image"] >= 0.999)
    out["blocks_mixed"] = sum(1 for r in purity if len(pages[r["block"] - 1]) >= 40 and
                              r["share_in_one_image"] < 0.999)
    out["purity_sample"] = [r for r in purity if r["n"] >= 40][:10]

    print(json.dumps(out, ensure_ascii=False, indent=1), flush=True)
    with open(os.path.join(m264.LP, "analysis", "lane_355_image_unit_sweep.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
