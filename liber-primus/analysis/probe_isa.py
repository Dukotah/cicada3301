import sys
sys.path.insert(0, "/mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus/analysis")
import numpy as np
import lane_glyph_classify as C
import lane_glyph_identity as L
import lane_glyph_rows as R

full = C.bank()
canon = L.canonical_lines()
a, b = "ᛁ", "ᚾ"
print("templates: %s ink %d, %s ink %d, Hamming %d" % (a, full[a].sum(), b, full[b].sum(), C.ham(full[a], full[b])))

for truth in (a, b):
    ds, inks = [], []
    for idx in R.VERIFIED:
        for cells, runes in zip(C.page_cells(idx), canon[idx]):
            for c, r in zip(cells, runes):
                if r == truth:
                    ds.append((C.ham(c[2], full[a]), C.ham(c[2], full[b])))
                    inks.append(int(c[2].sum()))
    ds = np.array(ds)
    print("truth %s: n=%d ink median %d | dist to %s median %.0f, to %s median %.0f | closer to %s in %d/%d cells"
          % (truth, len(ds), np.median(inks), a, np.median(ds[:,0]), b, np.median(ds[:,1]),
             a if np.median(ds[:,0]) < np.median(ds[:,1]) else b,
             int((ds[:,0] < ds[:,1]).sum()), len(ds)))

# per-page: does the page-level mean of the truth-ᛁ cells drift toward ᚾ?
print("\nper page, truth-ᛁ cells: ink median and mean distance to each template")
for idx in R.VERIFIED:
    d = []
    for cells, runes in zip(C.page_cells(idx), canon[idx]):
        for c, r in zip(cells, runes):
            if r == a:
                d.append((C.ham(c[2], full[a]), C.ham(c[2], full[b]), int(c[2].sum())))
    if d:
        d = np.array(d)
        print("p%-3d n=%3d ink %3.0f  d(%s) %5.1f  d(%s) %5.1f  -> reads %s"
              % (idx, len(d), np.median(d[:,2]), a, d[:,0].mean(), b, d[:,1].mean(), a if d[:,0].mean() < d[:,1].mean() else b))
