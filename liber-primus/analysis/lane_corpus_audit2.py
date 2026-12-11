"""Lane 169b -- the same audit with the image mapping corrected, and the disagreements given margins.

Lane 169 read pages 0..54 against images p0..p54.  Pages 0..49 matched one to one; from canon page 50 the images sit
one position late (the bundle carries an extra image at position 50, and p56.jpg is a 14-byte stub).  That was my
mapping error, not a reading failure, so the mapping is now explicit and the remaining pages get read too.

Every disagreement is reported with the classifier margin (second-best minus best distance) and the cell's raw width,
because a disagreement at margin 11 with an average width is a transcription question, while a disagreement at margin
90 is a claim that the paper plainly shows another rune.
"""
from __future__ import annotations
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import lane_glyph_classify as C
import lane_glyph_classify2 as C2
import lane_glyph_identity as L

canon = L.canonical_lines()
tpl = C2.build()

def img(i):
    """image file for corpus page i: pages 0-49 are p<i>.jpg, 50-54 are p<i+1>.jpg (the bundle carries an extra
    image at position 50), and the last two pages come from their own named files (p55/p56.jpg are unusable)."""
    if i == 55:
        return "56_an_end"
    if i == 56:
        return "57_parable"
    return i if i < 50 else i + 1

def read(idx):
    tgt = img(idx)
    if isinstance(tgt, str):
        # the last two pages are separate named files; p55/p56.jpg in the bundle are unusable
        import numpy as np
        from PIL import Image
        import lane_glyph_rows as R
        ink = np.asarray(Image.open("/mnt/c/Users/Admin/AppData/Local/Temp/rel/p%s.jpg" % tgt).convert("L"),
                         dtype=np.uint8) < 128
        bands = R.component_rows(ink)
        xr = R.text_clip(ink, bands)
        lines = []
        for b in bands:
            cs = L.cell_bitmaps(ink, b, tall=0.65, xr=xr)
            if len(cs) >= 5:
                lines.append(cs)
        while lines and len(lines[0]) < 8:
            lines.pop(0)
        while lines and len(lines[-1]) < 3:
            lines.pop()
        return lines
    return C.page_cells(tgt)

rows = []
tot = agree = 0
disagreements = []
for idx in range(len(canon)):
    try:
        cells = read(idx)
    except Exception as e:
        rows.append((idx, "ERROR", str(e))); continue
    n = a = 0
    bad = []
    skipped = []
    for li, (cl, ru) in enumerate(zip(cells, canon[idx])):
        bms = [c[2] for c in cl]
        if len(bms) == len(ru) + 1:
            sc = [np.mean([C.ham(b, tpl[r][0]) for b, r in zip(bms[:j] + bms[j+1:], ru)]) for j in range(len(bms))]
            j = int(np.argmin(sc)); bms = bms[:j] + bms[j+1:]
        if len(bms) != len(ru):
            skipped.append((li, len(bms), len(ru)))
            continue
        for bm, truth in zip(bms, ru):
            (d0, p0), (d1, p1) = C2.near(bm, tpl)
            n += 1; a += (p0 == truth)
            if p0 != truth:
                bad.append((li, p0, truth, d1 - d0, int(bm.any(axis=0).sum()), d0))
    tot += n; agree += a
    if bad:
        st = "differs"
    elif skipped:
        st = "line-skipped"
    else:
        st = "exact"
    for li, p0, truth, mg, w, d0 in bad:
        disagreements.append((idx, li, p0, truth, mg, w, d0))
    note = " ".join("L%d:%s?%s(m%.0f,w%d)" % (b[0], b[1], b[2], b[3], b[4]) for b in bad[:4])
    if skipped:
        note = ("skipped " + ",".join("L%d(%d/%d)" % s2 for s2 in skipped[:3]) + " | " + note).strip(" |")
    rows.append((idx, st, note, n, a))

json.dump(disagreements, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "corpus_disagreements.json"), "w"))
print("%-4s %-10s %-5s %-5s %s" % ("page", "status", "cells", "agree", "note"))
for r in rows:
    print("%-4d %-10s %-5s %-5s %s" % (r[0], r[1], r[3] if len(r) > 3 else "", r[4] if len(r) > 4 else "", r[2][:60]))
st = {}
for r in rows:
    st[r[1]] = st.get(r[1], 0) + 1
print("\nSUMMARY: %s" % st)
print("cells compared %d, agree %d (%.5f)" % (tot, agree, agree / max(tot, 1)))
print("disagreements: %d cells" % len(disagreements))
for d in disagreements:
    print("   page %-3d line %-2d read %s, transcribed %s | margin %.0f | width %d px" % (d[0], d[1], d[2], d[3], d[4], d[5]))
