"""Lane 180 -- where the colour is, and whether it marks runes.

Lane 179 found chroma up to 210 levels on 0.21 % of pixels while every lane here read the pages in greyscale.  Real
colour, not JPEG noise (noise in a grey scan is 2-5 levels).  This lane locates it: which hue, which rows, and whether
the coloured pixels fall inside rune cells or in the margins -- i.e. whether the book marks specific runes.

For each page with chroma: cluster the coloured pixels, report the hue (as RGB and as a name from the hue angle), and
overlay the clusters on the reader's row bands and cells.  If the colour is a heading it will sit in a band of its own;
if it marks runes it will be inside cells among ordinary text.
"""
import sys, glob, os, colorsys
sys.path.insert(0, "/mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus/src")
sys.path.insert(0, "/mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus/analysis")
from PIL import Image
import numpy as np
import lane_glyph_rows as R

P = "/mnt/c/Users/Admin/AppData/Local/Temp/rel"

def hue_name(r, g, b):
    h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
    deg = h * 360
    if s < 0.15:
        return "grey", deg
    for lo, hi, nm in ((0, 15, "red"), (15, 45, "orange"), (45, 70, "yellow"), (70, 160, "green"),
                       (160, 200, "cyan"), (200, 260, "blue"), (260, 320, "violet"), (320, 361, "red")):
        if lo <= deg < hi:
            return nm, deg
    return "?", deg

def clusters(mask, minpx=40):
    """4-connected clusters of the chroma mask, returning bboxes"""
    h, w = mask.shape
    seen = np.zeros_like(mask, dtype=bool)
    out = []
    ys, xs = np.where(mask)
    for y0, x0 in zip(ys, xs):
        if seen[y0, x0]:
            continue
        stack = [(y0, x0)]
        seen[y0, x0] = True
        pix = []
        while stack:
            cy, cx = stack.pop()
            pix.append((cy, cx))
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    ny, nx = cy + dy, cx + dx
                    if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True
                        stack.append((ny, nx))
        if len(pix) >= minpx:
            ys2 = [p[0] for p in pix]; xs2 = [p[1] for p in pix]
            out.append((min(ys2), max(ys2), min(xs2), max(xs2), len(pix)))
    return out

for name in ("p0.jpg", "p3.jpg", "p15.jpg", "p23.jpg", "p27.jpg", "p33.jpg", "p53.jpg", "p57_parable.jpg"):
    f = os.path.join(P, name)
    if not os.path.exists(f):
        continue
    im = Image.open(f).convert("RGB")
    a = np.asarray(im, dtype=np.int16)
    chroma = a.max(axis=2) - a.min(axis=2)
    mask = chroma > 60
    if mask.sum() == 0:
        print("%-16s no chroma > 60" % name); continue
    sel = a[mask]
    mr, mg, mb = sel[:, 0].mean(), sel[:, 1].mean(), sel[:, 2].mean()
    nm, deg = hue_name(mr, mg, mb)
    cl = clusters(mask)
    ink = np.asarray(im.convert("L"), dtype=np.uint8) < 128
    bands = R.component_rows(ink)
    print("\n%-16s %d px  mean RGB (%3.0f,%3.0f,%3.0f) -> %s at %.0f deg  | %d clusters  | %d text bands"
          % (name, mask.sum(), mr, mg, mb, nm, deg, len(cl), len(bands)))
    for (y0, y1, x0, x1, npx) in sorted(cl, key=lambda c: -c[4])[:5]:
        band = [i for i, (b0, b1) in enumerate(bands) if not (y1 < b0 or y0 > b1)]
        print("    cluster y%4d-%4d x%4d-%4d  %5d px  overlaps band(s) %s" % (y0, y1, x0, x1, npx, band[:3]))
