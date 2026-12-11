"""Lane 245c - structural check of the two pages K-EXT-12 disputed.

Pixel similarity says the mapping is the identity.  K-EXT-12 recorded the
opposite for PDF 58 and PDF 34, so compare *structure* -- the number of printed
text bands -- between each contested PDF page and its neighbours' jpgs.  A page
matches the image whose band count it reproduces; similarity alone could pair
two pages of the same layout.
"""
import os

import numpy as np
import pymupdf
from PIL import Image

LP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PDF = os.path.join(os.path.dirname(os.path.dirname(LP)), "ext", "LiberPrimus.pdf")
CACHE = os.environ.get("LP_PAGES", "/tmp/lp_pages")


def nb(img, thr=150, rel=0.06, min_h=8):
    a = np.asarray(img.convert("L"), dtype=np.uint8)
    ink = (a < thr).sum(axis=1).astype(float)
    if not (ink > 0).any():
        return 0, []
    sm = np.convolve(ink, np.ones(5) / 5, mode="same")
    peak = np.percentile(sm[sm > 0], 90)
    on = sm > max(rel * peak, 1.0)
    rows, i = [], 0
    while i < len(on):
        if on[i]:
            j = i
            while j < len(on) and on[j]:
                j += 1
            if j - i >= min_h:
                rows.append((i, j))
            i = j
        else:
            i += 1
    hs = [y1 - y0 for y0, y1 in rows]
    return len(rows), hs


def render(i, dpi=150):
    doc = pymupdf.open(PDF)
    pm = doc[i].get_pixmap(dpi=dpi, colorspace=pymupdf.csGRAY)
    img = Image.frombytes("L", (pm.width, pm.height), pm.samples)
    doc.close()
    return img


def main():
    for pi in (33, 57, 66):
        n_pdf, hs_pdf = nb(render(pi))
        print(f"pdf page {pi+1}: {n_pdf} bands, heights {hs_pdf}")
        for lab in range(pi - 2, pi + 3):
            if not 0 <= lab < 75:
                continue
            p = os.path.join(CACHE, "%02d.jpg" % lab)
            if not os.path.exists(p):
                continue
            n_j, hs_j = nb(Image.open(p))
            print(f"   {lab:02d}.jpg: {n_j} bands, heights {hs_j[:6]}")


if __name__ == "__main__":
    main()
