"""Lane 258 - the dot constellations at the foot of some pages.

Page 73.jpg (the solved AN END page) carries five isolated round dots below its
text, and the same kind of mark appears on other pages of the book.  Two readings:
ornament, or data.  Cheap discriminator: which pages carry them and how many.  If
they sit only on solved or ceremonial pages they are decoration; if they vary
across unsolved pages they are worth reading.
"""
import os

import numpy as np
from PIL import Image
from scipy import ndimage

CACHE = os.environ.get("LP_PAGES", "/tmp/lp_pages")


def dots(path):
    a = np.asarray(Image.open(path).convert("L"), dtype=np.uint8)
    h, w = a.shape
    m = a < 150
    lab, n = ndimage.label(m)
    objs = ndimage.find_objects(lab)
    out = []
    for i, o in enumerate(objs, 1):
        if o is None:
            continue
        bh = o[0].stop - o[0].start
        bw = o[1].stop - o[1].start
        if not (10 <= bh <= 45 and 10 <= bw <= 45):
            continue
        area = int((lab[o] == i).sum())
        fill = area / (bh * bw)
        if fill < 0.6 or not (0.7 <= bw / bh <= 1.4):
            continue
        out.append((o[0].start / h, o[1].start / w, bw, bh, round(fill, 2)))
    return out


def main():
    print(f"{'page':>6} {'dots':>5}  positions (y_frac, x_frac)")
    for i in range(75):
        p = os.path.join(CACHE, "%02d.jpg" % i)
        if not os.path.exists(p):
            continue
        d = dots(p)
        if d:
            print(f"{i:6d} {len(d):5d}  " + " ".join(f"({y:.2f},{x:.2f})" for y, x, *_ in d[:8]))


if __name__ == "__main__":
    main()
