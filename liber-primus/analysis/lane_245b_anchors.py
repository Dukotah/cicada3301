"""Lane 245b - validate the identity mapping on independent anchors.

Lane 245 says the PDF order equals the community label order (pdf page N+1 is
NN.jpg) for 68 of 75 pages, with the exceptions confined to the front matter.
That contradicts the recorded K-EXT-12 (\"no constant offset\"), so it needs an
anchor that is decided by content rather than by image similarity:

  * the magic square is community 16.jpg, so it must be PDF 17
  * the code table is community 66.jpg, so it must be PDF 67 (already
    established by eye as K-EXT-11, so it is a consistency check)
"""
import json
import os

import numpy as np
import pymupdf
from PIL import Image

LP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PDF = os.path.join(os.path.dirname(os.path.dirname(LP)), "ext", "LiberPrimus.pdf")
CACHE = os.environ.get("LP_PAGES", "/tmp/lp_pages")
GRID = 48


def sig_img(img):
    a = np.asarray(img.convert("L").resize((GRID, GRID), Image.BILINEAR), dtype=float)
    a = a - a.mean()
    s = a.std()
    return (a / s).ravel() if s > 0 else a.ravel()


def page_render(i, dpi=110):
    doc = pymupdf.open(PDF)
    pm = doc[i].get_pixmap(dpi=dpi, colorspace=pymupdf.csGRAY)
    img = Image.frombytes("L", (pm.width, pm.height), pm.samples)
    doc.close()
    return img


def groups_per_band(img, thr=150):
    """Count column groups per text band: a numeral grid gives 5 per band."""
    a = np.asarray(img, dtype=np.uint8)
    ink = (a < thr).sum(axis=1).astype(float)
    sm = np.convolve(ink, np.ones(5) / 5, mode="same")
    peak = np.percentile(sm[sm > 0], 90) if (sm > 0).any() else 0
    on = sm > max(0.06 * peak, 1.0)
    rows, i = [], 0
    while i < len(on):
        if on[i]:
            j = i
            while j < len(on) and on[j]:
                j += 1
            if j - i >= 8:
                rows.append((i, j))
            i = j
        else:
            i += 1
    out = []
    for y0, y1 in rows:
        cols = (a[y0:y1] < thr).any(axis=0)
        idx = np.flatnonzero(cols)
        if not len(idx):
            out.append(0)
            continue
        runs, start = 0, idx[0]
        for k in range(1, len(idx)):
            if idx[k] - idx[k - 1] > 12:
                runs += 1
                start = idx[k]
        out.append(runs + 1)
    return len(rows), out


def main():
    d = json.load(open(os.path.join(LP, "analysis", "lane_245_pageindex.json"), encoding="utf-8"))
    mp = {r["pdf_page"]: r for r in d["mapping"]}

    # rebuild the similarity matrix rows we care about
    pages = {i: sig_img(page_render(i)) for i in (16, 33, 57, 66)}
    comm = {i: sig_img(Image.open(os.path.join(CACHE, "%02d.jpg" % i))) for i in range(75)}
    print("== top-3 community jpgs for four PDF pages ==")
    for pi, v in pages.items():
        sims = sorted(((float(v @ comm[j] / GRID ** 2), j) for j in comm), reverse=True)
        print(f"  pdf page {pi+1:3d}: " + ", ".join(f"{j:02d}.jpg {s:.3f}" for s, j in sims[:3])
              + f"   [map says {mp[pi+1]['label_file']}]")

    print("\n== content check: does the page the map calls community 16.jpg carry a numeral grid? ==")
    for i in (15, 16, 17):
        img = page_render(i, dpi=200)
        nb, g = groups_per_band(img)
        print(f"  pdf page {i+1:3d}: bands {nb}, groups per band {g}")

    print("\n== content check: code table on PDF 67 (map: 66.jpg) ==")
    for i in (65, 66, 67):
        img = page_render(i, dpi=200)
        nb, g = groups_per_band(img)
        print(f"  pdf page {i+1:3d}: bands {nb}, groups per band {g[:8]}")


if __name__ == "__main__":
    main()
