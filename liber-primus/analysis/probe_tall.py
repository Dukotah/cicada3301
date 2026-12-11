import sys
sys.path.insert(0, "/mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus/analysis")
import numpy as np
from PIL import Image
import lane_glyph_identity as L
import lane_glyph_rows as R

P = "/mnt/c/Users/Admin/AppData/Local/Temp/rel"
canon = L.canonical_lines()

def page_lines(idx, tall):
    img = Image.open("%s/p%d.jpg" % (P, idx)).convert("L")
    ink = np.asarray(img, dtype=np.uint8) < 128
    bands = R.component_rows(ink)
    xr = R.text_clip(ink, bands)
    lines = []
    for b in bands:
        cs = L.cell_bitmaps(ink, b, tall=tall, xr=xr)
        if len(cs) >= 5:
            lines.append(cs)
    while lines and len(lines[0]) < 8:
        lines.pop(0)
    while lines and len(lines[-1]) < 3:
        lines.pop()
    return lines

for tall in (0.55, 0.60, 0.65, 0.70):
    gate = 0
    for idx in R.VERIFIED:
        got = [len(c) for c in page_lines(idx, tall)]
        gate += (got == [len(l) for l in canon[idx]])
    nine = {idx: (sum(len(c) for c in page_lines(idx, tall)), sum(len(l) for l in canon[idx])) for idx in R.TARGETS}
    exact = sum(1 for v in nine.values() if v[0] == v[1])
    print("tall %.2f: gate %2d/14 exact; nine pages with exact totals %d/9  %s"
          % (tall, gate, exact, {k: v[0]-v[1] for k, v in nine.items()}))
