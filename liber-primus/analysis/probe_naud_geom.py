import sys
sys.path.insert(0, "/mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus/analysis")
import numpy as np
from PIL import Image
import lane_glyph_identity as L
import lane_glyph_rows as R
import lane_glyph_classify as C

P = "/mnt/c/Users/Admin/AppData/Local/Temp/rel"
canon = L.canonical_lines()

def raw_cells(idx):
    img = Image.open("%s/p%d.jpg" % (P, idx)).convert("L")
    ink = np.asarray(img, dtype=np.uint8) < 128
    bands = R.component_rows(ink)
    xr = R.text_clip(ink, bands)
    lines = []
    for b in bands:
        cs = L.cell_bitmaps(ink, b, tall=0.65, xr=xr)
        if len(cs) >= 5:
            lines.append((b, cs))
    while lines and len(lines[0][1]) < 8:
        lines.pop(0)
    while lines and len(lines[-1][1]) < 3:
        lines.pop()
    return ink, xr, lines

def comps(mask):
    """4-connected component sizes and bounding boxes"""
    h, w = mask.shape
    seen = np.zeros_like(mask, dtype=bool)
    out = []
    for y in range(h):
        for x in range(w):
            if mask[y, x] and not seen[y, x]:
                stack = [(y, x)]
                seen[y, x] = True
                pix = []
                while stack:
                    cy, cx = stack.pop()
                    pix.append((cy, cx))
                    for dy, dx in ((1,0),(-1,0),(0,1),(0,-1)):
                        ny, nx = cy+dy, cx+dx
                        if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not seen[ny, nx]:
                            seen[ny, nx] = True
                            stack.append((ny, nx))
                ys = [p[0] for p in pix]; xs = [p[1] for p in pix]
                out.append((len(pix), (min(ys), max(ys), min(xs), max(xs))))
    return sorted(out, reverse=True)

full = C.bank()
stats = {}
for idx in R.VERIFIED:
    ink, xr, lines = raw_cells(idx)
    for (b, cells), runes in zip(lines, canon[idx]):
        for (x0, x1, bm), truth in zip(cells, runes):
            if truth not in "ᛁᚾ":
                continue
            sub = ink[b[0]:b[1], :][:, xr[0]:xr[1]][:, x0:x1]
            ys = np.where(sub.any(axis=1))[0]
            crop = sub[ys[0]:ys[-1]+1]
            cc = comps(crop)
            ncomp = len([c for c in cc if c[0] >= 12])
            pred = "ᛁ" if C.ham(bm, full["ᛁ"]) < C.ham(bm, full["ᚾ"]) else "ᚾ"
            stats.setdefault((truth, pred), []).append((ncomp, x1-x0, crop.sum(), cc[0][0] if cc else 0))

for k in sorted(stats):
    v = stats[k]
    nc = np.array([x[0] for x in v]); wd = np.array([x[1] for x in v]); nk = np.array([x[2] for x in v])
    top = np.array([x[3] for x in v])
    print("truth %s read %s  n=%3d | components>=12: %s | width %3.0f | ink %3.0f | largest comp %3.0f"
          % (k[0], k[1], len(v),
             {int(j): int((nc == j).sum()) for j in sorted(set(nc.tolist()))},
             np.median(wd), np.median(nk), np.median(top)))
