"""Lane 251 - look at the ten adjacent identical pairs the detector found.

K-COR-31 left a loose end: the print shows 0.81 % adjacent identical glyph pairs
against 0.32 % in the transcription, i.e. six pairs per six pages that one of the
two sides is getting wrong.  Either the transcription lost them, or the detector
is counting one glyph that fell into two components.

The way to tell is to look: render all ten pairs as a montage, each pair split,
so a single glyph cut in two is obvious.
"""
import os

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

CACHE = os.environ.get("LP_PAGES", "/tmp/lp_pages")
LP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
THR = 150
PAGES = (45, 46, 47, 48, 49, 50)


def bands(a, rel=0.05, min_h=30):
    ink = (a < THR).sum(axis=1).astype(float)
    sm = np.convolve(ink, np.ones(7) / 7, mode="same")
    peak = np.percentile(sm[sm > 0], 90) if (sm > 0).any() else 0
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
    return rows


def comps(a, y0, y1):
    m = a[y0:y1] < THR
    lab, n = ndimage.label(m)
    objs = ndimage.find_objects(lab)
    out = []
    for i, o in enumerate(objs, 1):
        if o is None:
            continue
        h = o[0].stop - o[0].start
        w = o[1].stop - o[1].start
        if h < 40 or w < 6 or w > 60:
            continue
        out.append({"x0": o[1].start, "x1": o[1].stop, "y0": o[0].start, "y1": o[0].stop,
                    "bmp": (lab[o] == i).astype(np.float32)})
    out.sort(key=lambda d: d["x0"])
    return out, m


def sim(v1, v2, shape=(40, 30)):
    def prep(b):
        img = Image.fromarray((b * 255).astype(np.uint8)).resize((shape[1], shape[0]),
                                                                Image.BILINEAR)
        v = np.asarray(img, dtype=np.float32)
        v = v - v.mean()
        s = v.std()
        return v / s if s > 0 else v
    return float((prep(v1) * prep(v2)).sum() / (shape[0] * shape[1]))


def main():
    pairs = []
    for label in PAGES:
        a = np.asarray(Image.open(os.path.join(CACHE, "%02d.jpg" % label)).convert("L"),
                       dtype=np.uint8)
        for li, (y0, y1) in enumerate(bands(a), 1):
            cs, _ = comps(a, y0, y1)
            for k in range(len(cs) - 1):
                c1, c2 = cs[k], cs[k + 1]
                gap = c2["x0"] - c1["x1"]
                if gap < 6 or abs(c1["y0"] - c2["y0"]) > 10 or abs(c1["y1"] - c2["y1"]) > 10:
                    continue
                s = sim(c1["bmp"], c2["bmp"])
                if s > 0.95:
                    pairs.append((label, li, round(s, 3), gap, c1, c2))
    print(f"{len(pairs)} pairs above 0.95")
    cw, ch = 300, 150
    cols = 2
    rows_n = (len(pairs) + cols - 1) // cols
    m = Image.new("L", (cols * cw, rows_n * ch), 255)
    d = ImageDraw.Draw(m)
    for k, (label, li, s, gap, c1, c2) in enumerate(pairs):
        x, y = (k % cols) * cw, (k // cols) * ch
        for j, c in enumerate((c1, c2)):
            img = Image.fromarray((c["bmp"] * 255).astype(np.uint8)).resize((110, 110),
                                                                           Image.LANCZOS)
            m.paste(img, (x + 12 + j * 130, y + 30))
        d.text((x + 6, y + 6), f"{label}.jpg L{li} s{s} gap{gap}", fill=0)
    p = os.path.join(LP, "analysis", "pageimg", "pairs_10.png")
    m.save(p)
    print("montage", p, m.size)
    for k, (label, li, s, gap, c1, c2) in enumerate(pairs):
        print(f"  {k}: {label}.jpg line {li} sim {s} gap {gap} widths "
              f"{c1['x1']-c1['x0']},{c2['x1']-c2['x0']} heights {c1['y1']-c1['y0']},{c2['y1']-c2['y0']}")


if __name__ == "__main__":
    main()
