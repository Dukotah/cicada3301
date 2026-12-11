"""Lane 258b - the isolated round marks below the text block.

Lane 258's filter fired 7-31 times per page on shapes inside the runes, because a
rune contains round parts too.  A page ornament is different: it is isolated, with
no other ink within a wide box.  So the test is isolation plus roundness, and the
report is which pages carry such marks at all.
"""
import os

import numpy as np
from PIL import Image
from scipy import ndimage

CACHE = os.environ.get("LP_PAGES", "/tmp/lp_pages")


def marks(path, pad=60):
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
        if not (18 <= bh <= 60 and 18 <= bw <= 60):
            continue
        area = int((lab[o] == i).sum())
        fill = area / (bh * bw)
        if fill < 0.55 or not (0.7 <= bw / bh <= 1.4):
            continue
        y0 = max(0, o[0].start - pad)
        y1 = min(h, o[0].stop + pad)
        x0 = max(0, o[1].start - pad)
        x1 = min(w, o[1].stop + pad)
        sub = lab[y0:y1, x0:x1]
        others = int(((sub > 0) & (sub != i)).sum())
        if others > 0:
            continue
        out.append((o[0].start / h, o[1].start / w, bw, bh, round(fill, 2)))
    return out


def main():
    print(f"{'page':>6} {'marks':>5}  (y_frac, x_frac, w, h, fill)")
    for i in range(75):
        p = os.path.join(CACHE, "%02d.jpg" % i)
        if not os.path.exists(p):
            continue
        d = marks(p)
        if d:
            print(f"{i:6d} {len(d):5d}  " + " ".join(
                f"({y:.2f},{x:.2f},{bw},{bh},{f})" for y, x, bw, bh, f in d[:10]))


if __name__ == "__main__":
    main()
