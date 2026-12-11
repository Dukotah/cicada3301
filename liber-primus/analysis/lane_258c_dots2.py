"""Lane 258c - isolated round marks, allowing a constellation of them.

Lane 258b rejected page 73's five dots because each dot's clearance box caught its
neighbour.  A constellation is exactly that, so the rule becomes: a mark must have
no *non-mark* ink nearby.  All round candidates are collected first, their pixels
removed from the ink mask, and only then is clearance tested.
"""
import os

import numpy as np
from PIL import Image
from scipy import ndimage

CACHE = os.environ.get("LP_PAGES", "/tmp/lp_pages")


def marks(path, pad=55):
    a = np.asarray(Image.open(path).convert("L"), dtype=np.uint8)
    h, w = a.shape
    ink = a < 150
    lab, n = ndimage.label(ink)
    objs = ndimage.find_objects(lab)
    cands = []
    for i, o in enumerate(objs, 1):
        if o is None:
            continue
        bh = o[0].stop - o[0].start
        bw = o[1].stop - o[1].start
        if not (16 <= bh <= 95 and 16 <= bw <= 95):
            continue
        area = int((lab[o] == i).sum())
        fill = area / (bh * bw)
        if fill < 0.5 or not (0.65 <= bw / bh <= 1.5):
            continue
        cands.append((i, o))
    if not cands:
        return []
    rest = ink.copy()
    for i, o in cands:
        rest[o] = rest[o] & (lab[o] != i)
    out = []
    for i, o in cands:
        y0, y1 = max(0, o[0].start - pad), min(h, o[0].stop + pad)
        x0, x1 = max(0, o[1].start - pad), min(w, o[1].stop + pad)
        if rest[y0:y1, x0:x1].sum() > 0:
            continue
        bh = o[0].stop - o[0].start
        bw = o[1].stop - o[1].start
        out.append((round(o[0].start / h, 3), round(o[1].start / w, 3), bw, bh))
    return out


def main():
    for i in range(75):
        p = os.path.join(CACHE, "%02d.jpg" % i)
        if not os.path.exists(p):
            continue
        d = marks(p)
        if d:
            print(f"page {i:2d}: {len(d)} marks  " + " ".join(
                f"({y},{x},w{bw}h{bh})" for y, x, bw, bh in d[:10]))


if __name__ == "__main__":
    main()
