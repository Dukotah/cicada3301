import sys, os
sys.path.insert(0, "/mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus/analysis")
from PIL import Image
import numpy as np
P = "/mnt/c/Users/Admin/AppData/Local/Temp/rel"

def red_mask(a):
    r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    return (r > 110) & (g < 100) & (b < 100) & ((r - g) > 60) & ((r - b) > 60)

for name in ("p27.jpg", "p33.jpg", "p53.jpg", "p57_parable.jpg"):
    f = os.path.join(P, name)
    a = np.asarray(Image.open(f).convert("RGB"), dtype=np.int16)
    m = red_mask(a)
    ys, xs = np.where(m)
    print("\n%s: %d red px, bbox y%d-%d x%d-%d" % (name, m.sum(), ys.min(), ys.max(), xs.min(), xs.max()))
    # column profile of the red mask, coarsened
    colp = m.sum(axis=0)
    nz = np.where(colp > 0)[0]
    print("   x-extent of red: %d..%d ; columns with >50 red px: %d"
          % (nz.min(), nz.max(), int((colp > 50).sum())))
    # fill ratio of the whole bbox and of the densest 200x500 window
    h, w = m.shape
    y0, y1 = ys.min(), ys.max(); x0, x1 = xs.min(), xs.max()
    sub = m[y0:y1+1, x0:x1+1]
    print("   whole-bbox fill ratio %.3f" % (sub.sum() / float(max(1, sub.size))))
    # row profile: is the red confined to a few tall bands (blocks) or spread over all text rows?
    rowp = m.sum(axis=1)
    runs, st = [], None
    for y, v in enumerate(rowp):
        if v > 3 and st is None:
            st = y
        elif v <= 3 and st is not None:
            runs.append((st, y)); st = None
    if st is not None:
        runs.append((st, len(rowp)))
    big = [r for r in runs if r[1] - r[0] > 20]
    print("   vertical red runs >20 px: %d %s" % (len(big), big[:8]))
