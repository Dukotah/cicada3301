"""Lane 245 - the page index, by matching the masters against the published page images.

K-EXT-12 showed that the PDF order is not the community label order and that
arithmetic on the file name cannot recover the mapping.  The project's PDF is a
75 page scan and the community archive publishes the same book as 75 files
00.jpg ... 74.jpg, so the mapping is decided by image content: render each PDF
page, downscale both sides to a fixed grid, and solve the assignment problem.

This is the index that K-OPEN-06, K-OPEN-11 and K-OPEN-14 need: with it, a
transcribed position can be addressed on a master page.
"""
import io
import json
import os
import urllib.request

import numpy as np
import pymupdf
from PIL import Image
from scipy.optimize import linear_sum_assignment

LP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PDF = os.path.join(os.path.dirname(os.path.dirname(LP)), "ext", "LiberPrimus.pdf")
CACHE = os.environ.get("LP_PAGES", "/tmp/lp_pages")
BASE = ("https://raw.githubusercontent.com/scream314/cicada3301/master/"
        "assets/2014/liber-primus-complete/%02d.jpg")
OUT = os.path.join(LP, "analysis", "lane_245_pageindex.json")
N = 75
GRID = 48


def fetch():
    os.makedirs(CACHE, exist_ok=True)
    have, missing = [], []
    for i in range(N):
        p = os.path.join(CACHE, "%02d.jpg" % i)
        if os.path.exists(p) and os.path.getsize(p) > 1000:
            have.append(i)
            continue
        try:
            with urllib.request.urlopen(BASE % i, timeout=40) as r:
                data = r.read()
            open(p, "wb").write(data)
            have.append(i)
        except Exception as e:
            missing.append((i, str(e)))
    return have, missing


def sig(img):
    a = np.asarray(img.convert("L").resize((GRID, GRID), Image.BILINEAR), dtype=float)
    a = a - a.mean()
    s = a.std()
    return (a / s).ravel() if s > 0 else a.ravel()


def pdf_sigs():
    doc = pymupdf.open(PDF)
    out = []
    for i in range(doc.page_count):
        pm = doc[i].get_pixmap(dpi=110, colorspace=pymupdf.csGRAY)
        img = Image.frombytes("L", (pm.width, pm.height), pm.samples)
        out.append(sig(img))
    doc.close()
    return np.array(out)


def jpg_sigs():
    out = []
    for i in range(N):
        img = Image.open(os.path.join(CACHE, "%02d.jpg" % i))
        out.append(sig(img))
    return np.array(out)


def main():
    have, missing = fetch()
    print(f"downloaded {len(have)}/{N} community pages, missing {missing}")
    P = pdf_sigs()
    J = jpg_sigs()
    S = P @ J.T / P.shape[1]  # cosine similarity, 75 x 75
    r, c = linear_sum_assignment(-S)
    mapping = {int(ri): int(ci) for ri, ci in zip(r, c)}
    diag = S[r, c]
    order = np.sort(S, axis=1)
    margin = diag - order[:, -2]

    print("== pdf page -> community label (1-based label = index+1) ==")
    rows = []
    for ri in range(P.shape[0]):
        ci = mapping[ri]
        rows.append({"pdf_index": ri, "pdf_page": ri + 1, "label": ci,
                     "label_file": "%02d.jpg" % ci, "sim": round(float(S[ri, ci]), 4),
                     "margin": round(float(margin[ri]), 4)})
    for r_ in rows:
        print(f"  pdf {r_['pdf_page']:3d} -> {r_['label_file']}  sim {r_['sim']:.3f} "
              f"margin {r_['margin']:+.3f}")
    low = [x for x in rows if x["margin"] < 0.05]
    print(f"\nlow-margin assignments (<0.05): {[(x['pdf_page'], x['label_file'], x['margin']) for x in low]}")
    labels = [x["label"] for x in rows]
    print(f"permutation: {sorted(labels) == list(range(N))}, "
          f"monotone: {labels == sorted(labels)}")
    json.dump({"grid": GRID, "dpi": 110, "source": BASE % 0,
               "mapping": rows, "low_margin": low},
              open(OUT, "w", encoding="utf-8"), indent=1)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
