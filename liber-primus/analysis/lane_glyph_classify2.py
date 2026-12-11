"""Lane 168 -- the classifier's one error class was its own normalisation, and fixing it reads the nine pages clean.

Lane 165 built a 29-rune bank from the 14 gate pages and scored 0.986 leave-one-page-out, with every one of the 53
errors being isa read as naud.  Lane 167 showed these transcription witnesses make no isa/naud error where the truth
is knowable (0 repairs over 213 pair occurrences on the solved pages), and lane 168's geometry probe showed why the
classifier erred: cells transcribed isa and read naud are **10 px wide with a single component** -- isa's width (9),
not naud's (34).  Aspect-preserving normalisation scales a tall narrow bar to fill the 48-px box, so a tall isa lands
on the naud template's ink rows.

Fix: keep the bitmap comparison but add glyph width in canvas pixels as a feature, with an explicit weight, because
width is the feature the font actually uses to separate these two (9-10 against 34).  Then re-run the same
leave-one-page-out gate, and audit the nine over-counted pages again.

    d(cell, template) = Hamming(cell, template) + LAMBDA * |width_cell - width_template|

A weight high enough to separate isa/naud must not cost accuracy elsewhere; the LOOCV number is the check.
"""
from __future__ import annotations
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import lane_glyph_classify as C
import lane_glyph_identity as L
import lane_glyph_rows as R

LAMBDA = 2.0
canon = L.canonical_lines()

def width(bm):
    return int(bm.any(axis=0).sum())

def build(skip=None):
    acc = {}
    for idx in R.VERIFIED:
        if idx == skip:
            continue
        for cells, runes in zip(C.page_cells(idx), canon[idx]):
            assert len(cells) == len(runes)
            for c, r in zip(cells, runes):
                acc.setdefault(r, []).append(c[2].astype(np.float32))
    tpl = {}
    for r, v in acc.items():
        m = (np.mean(v, axis=0) > 0.5)
        tpl[r] = (m, float(np.median([width((b > 0.5)) for b in v])))
    return tpl

def near(bm, tpl, k=2):
    w = width(bm)
    d = sorted((C.ham(bm, t[0]) + LAMBDA * abs(w - t[1]), r) for r, t in tpl.items())
    return d[0], d[1]

# LOOCV
tot = ok = 0
conf = {}
margin = []
for idx in R.VERIFIED:
    tpl = build(skip=idx)
    for cells, runes in zip(C.page_cells(idx), canon[idx]):
        for c, truth in zip(cells, runes):
            (d0, p0), (d1, p1) = near(c[2], tpl)
            tot += 1; ok += (p0 == truth); margin.append(d1 - d0)
            if p0 != truth:
                conf[(truth, p0)] = conf.get((truth, p0), 0) + 1
print("LOOCV with width feature: %d cells, accuracy %.5f (%d wrong)" % (tot, ok / tot, tot - ok))
print("   margin median %.1f, p05 %.1f, min %.1f" % (np.median(margin), np.percentile(margin, 5), min(margin)))
print("   confusions: %s" % (", ".join("%s->%s x%d" % (a, b, n) for (a, b), n in sorted(conf.items(), key=lambda kv: -kv[1])[:6]) or "none"))
tpl = build()
print("   isa width %.0f, naud width %.0f (canvas px)" % (tpl["ᛁ"][1], tpl["ᚾ"][1]))

# audit the nine pages
print("\naudit of the nine over-counted pages, width feature on:")
tot = mism = 0
for idx in R.TARGETS:
    lines_cells = C.page_cells(idx)
    bad = []
    for cells, runes in zip(lines_cells, canon[idx]):
        bms = [c[2] for c in cells]
        if len(bms) == len(runes) + 1:      # lane 164 artefact rule
            sc = [np.mean([C.ham(b, tpl[r][0]) for b, r in zip(bms[:j] + bms[j+1:], runes)]) for j in range(len(bms))]
            j = int(np.argmin(sc))
            bms = bms[:j] + bms[j+1:]
        for bm, truth in zip(bms, runes):
            (d0, p0), _ = near(bm, tpl)
            tot += 1
            if p0 != truth:
                mism += 1
                bad.append(p0 + "?" + truth)
    print("   p%-3d %s" % (idx, "clean" if not bad else "%d mismatches: %s" % (len(bad), " ".join(bad[:8]))))
print("   total %d cells, %d mismatched (%.4f)" % (tot, mism, mism / tot if tot else 0))
