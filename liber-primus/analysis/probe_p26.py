import sys
sys.path.insert(0, "/mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus/analysis")
import numpy as np
from collections import defaultdict
import lane_glyph_identity as L
import lane_glyph_rows as R

canon = L.canonical_lines(); L.NPIX = 80
P = "/mnt/c/Users/Admin/AppData/Local/Temp/rel"
acc = defaultdict(list)
for idx in R.VERIFIED:
    lines = R.cells_of_page("%s/p%d.jpg" % (P, idx))
    flat = "".join(canon[idx]); k = 0
    for line in lines:
        for cell in line:
            if k < len(flat): acc[flat[k]].append(cell[2])
            k += 1
cents = {c: (np.mean(np.stack(v).astype(np.float32), axis=0) > 0.5) for c, v in acc.items()}
def cls(bm):
    best, bd = None, 1<<30
    for c, cm in cents.items():
        d = int(np.count_nonzero(bm != cm))
        if d < bd: best, bd = c, d
    return best
for idx in (26, 32, 37):
    lines = R.cells_of_page("%s/p%d.jpg" % (P, idx))
    want = canon[idx]
    print("p%d: %d detected lines, %d canonical" % (idx, len(lines), len(want)))
    for j, line in enumerate(lines):
        pred = "".join(cls(c[2]) for c in line)
        tgt = want[j] if j < len(want) else ""
        agree = sum(1 for a, b in zip(pred, tgt) if a == b)
        print("   line %2d  got %2d  canon %2d  agree %2d  %s" % (j, len(pred), len(tgt), agree, "OK" if pred == tgt else ""))
