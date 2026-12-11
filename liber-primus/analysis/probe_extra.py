import sys
sys.path.insert(0, "/mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus/analysis")
import numpy as np
from PIL import Image
import lane_glyph_identity as L
import lane_glyph_rows as R

P = "/mnt/c/Users/Admin/AppData/Local/Temp/rel"
canon = L.canonical_lines()
TALL = 0.65

def page_cells2(idx):
    img = Image.open("%s/p%d.jpg" % (P, idx)).convert("L")
    ink = np.asarray(img, dtype=np.uint8) < 128
    bands = R.component_rows(ink)
    xr = R.text_clip(ink, bands)
    lines = []
    for b in bands:
        cs = L.cell_bitmaps(ink, b, tall=TALL, xr=xr)
        if len(cs) >= 5:
            lines.append(cs)
    while lines and len(lines[0]) < 8:
        lines.pop(0)
    while lines and len(lines[-1]) < 3:
        lines.pop()
    return lines

# template bank from the 14 gate pages, where cells align 1:1 with the canonical runes
acc = {}
for idx in R.VERIFIED:
    for cells, runes in zip(page_cells2(idx), canon[idx]):
        assert len(cells) == len(runes), (idx, len(cells), len(runes))
        for (x0, x1, bm), r in zip(cells, runes):
            acc.setdefault(r, []).append(bm.astype(np.float32))
tpl = {r: (np.mean(v, axis=0) > 0.5) for r, v in acc.items()}
print("bank: %d runes, %d samples" % (len(tpl), sum(len(v) for v in acc.values())))

def ham(a, b):
    return int(np.count_nonzero(a != b))

letters = sorted(tpl)
def line_cost(bms, runes):
    return np.mean([min(ham(bm, tpl[l]) for l in letters) for bm in bms]) if False else \
           np.mean([ham(bm, tpl[r]) for bm, r in zip(bms, runes)])

# baseline: cost of the gate pages themselves (perfect alignment)
base = []
for idx in R.VERIFIED:
    for cells, runes in zip(page_cells2(idx), canon[idx]):
        base.append(line_cost([c[2] for c in cells], runes))
print("gate line cost: mean %.2f  p95 %.2f  max %.2f" % (np.mean(base), np.percentile(base, 95), np.max(base)))

for idx in R.TARGETS:
    for li, (cells, runes) in enumerate(zip(page_cells2(idx), canon[idx])):
        n, m = len(cells), len(runes)
        if n != m + 1:
            continue
        bms = [c[2] for c in cells]
        scores = []
        for j in range(n):
            scores.append(line_cost(bms[:j] + bms[j+1:], runes))
        j = int(np.argmin(scores))
        w = cells[j][1] - cells[j][0]
        med = np.median([c[1] - c[0] for c in cells])
        print("p%-3d L%-2d got %d vs canon %d | drop cell %d (w=%d, line median %.0f) -> cost %.2f  [next best %.2f]"
              % (idx, li, n, m, j, w, med, scores[j], sorted(scores)[1]))
