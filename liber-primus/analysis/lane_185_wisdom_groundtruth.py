"""Lane 185 -- the rubrication's semantics, read off a solved page: which line is red, and what does it say.

Lane 183b found that on the solved WISDOM page the line the reader sees first is 43 % red while the body lines are 0 %,
and that one line is 100 % red.  That is enough to say "red marks a heading", but not enough to know what a *fully* red
line means -- and pages 52 (three fully red lines) and 55 depend on that distinction.

So read the page with the instrument instead of counting ink: segment rows and cells, classify every cell with the
width-featured bank (leave-one-page-out 1.000, lane 168), print each line's runes beside its red fraction, and match
against the page's known text.  Ground truth makes this a calibration of the channel, not a guess.
"""
import sys, os
sys.path.insert(0, "/mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus/src")
sys.path.insert(0, "/mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus/analysis")
from PIL import Image
import numpy as np
import lane_glyph_identity as L
import lane_glyph_rows as R
import lane_glyph_classify as C
import lane_glyph_classify2 as C2
from lp import gematria as G

P = "/mnt/c/Users/Admin/AppData/Local/Temp/rel"
tpl = C2.build()

def read_page(path):
    im = Image.open(path)
    a = np.asarray(im.convert("RGB"), dtype=np.int16)
    r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    red = (r > 110) & (g < 100) & (b < 100) & ((r - g) > 60) & ((r - b) > 60)
    ink = np.asarray(im.convert("L"), dtype=np.uint8) < 128
    bands = R.component_rows(ink)
    xr = R.text_clip(ink, bands)
    out = []
    for bi, bd in enumerate(bands):
        cells = L.cell_bitmaps(ink, bd, tall=0.65, xr=xr)
        if not cells:
            continue
        seq = []
        for (x0, x1, bm) in cells:
            (d0, p0), _ = C2.near(bm, tpl)
            seq.append(p0)
        n = int(ink[bd[0]:bd[1], xr[0]:xr[1]].sum())
        rr = int(red[bd[0]:bd[1], xr[0]:xr[1]].sum())
        out.append((bi, bd, len(cells), (rr / n if n else 0.0), "".join(seq)))
    return out

for name in ("0_wisdom.jpg", "0_koan_1_1.jpg", "0_warning.jpg"):
    p = os.path.join(P, name)
    if not os.path.exists(p):
        continue
    print("\n=== %s ===" % name)
    for bi, bd, ncells, frac, seq in read_page(p):
        trans = G.runes_to_translit(seq)[:60]
        print("  band %-2d y%4d-%4d cells %-3d red %.2f  %-28s %s"
              % (bi, bd[0], bd[1], ncells, frac, trans, "" if frac < 0.05 else "<-- RED"))
print("\nknown text of the WISDOM page (solved):")
print(open("/mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus/analysis/relikd/solved_0_wisdom.txt",
           encoding="utf-8").read())
