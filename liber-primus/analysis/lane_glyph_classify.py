"""Lane 165 -- does the glyph bank read identities, and is the transcription right rune by rune?

Lane 164 built a 29-rune template bank from the 14 pages whose per-line cell counts the reader reproduces exactly.
This turns that bank into a classifier and asks two questions the plan left open (LP2-PLAN 3e item 4):

  Q1  Accuracy.  Leave-one-page-out over the 14 solved pages: build templates from 13, classify the 14th against its
      known plaintext.  An instrument that cannot read pages whose reading is known cannot audit pages whose is not.
      Reported: cell accuracy, per-rune recall, the confusions, and the best-vs-second margin (a classifier can be
      right for the wrong reason).
  Q2  Audit.  Classify the nine pages the reader over-counts, removing at most one artefact cell per line by the
      lane-164 rule, and diff the reading against the canonical transcription.  Differences are either transcription
      errors or classifier errors, and the margin says which.

Templates are per-rune mean bitmaps thresholded at 0.5; distance is Hamming on 48x48 thresholded cells.
"""
from __future__ import annotations
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image
import lane_glyph_identity as L
import lane_glyph_rows as R

P = "/mnt/c/Users/Admin/AppData/Local/Temp/rel"
TALL = 0.65
canon = L.canonical_lines()

def page_cells(idx):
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

def bank(skip=None):
    acc = {}
    for idx in R.VERIFIED:
        if idx == skip:
            continue
        for cells, runes in zip(page_cells(idx), canon[idx]):
            assert len(cells) == len(runes)
            for c, r in zip(cells, runes):
                acc.setdefault(r, []).append(c[2].astype(np.float32))
    return {r: (np.mean(v, axis=0) > 0.5) for r, v in acc.items()}

def ham(a, b):
    return int(np.count_nonzero(a != b))

def rank(bm, tpl):
    d = sorted((ham(bm, t), r) for r, t in tpl.items())
    return d[0], d[1]

# ---- Q1: leave-one-page-out over the solved pages -------------------------------------------------
tot = ok = 0
conf = {}
margins = []
recall = {}
for idx in R.VERIFIED:
    tpl = bank(skip=idx)
    for cells, runes in zip(page_cells(idx), canon[idx]):
        for c, truth in zip(cells, runes):
            (d0, p0), (d1, p1) = rank(c[2], tpl)
            tot += 1
            ok += (p0 == truth)
            recall.setdefault(truth, [0, 0])
            recall[truth][1] += 1
            recall[truth][0] += (p0 == truth)
            margins.append(d1 - d0)
            if p0 != truth:
                conf[(truth, p0)] = conf.get((truth, p0), 0) + 1
print("Q1 leave-one-page-out: %d cells, accuracy %.5f (%d wrong)" % (tot, ok / tot, tot - ok))
print("   margin (2nd-best minus best Hamming): median %.1f, p05 %.1f, min %d"
      % (np.median(margins), np.percentile(margins, 5), min(margins)))
worst = sorted(((v[0] / v[1], r, v) for r, v in recall.items()))[:6]
print("   weakest runes: " + ", ".join("%s %d/%d" % (k[1], k[2][0], k[2][1]) for k in worst))
if conf:
    print("   confusions: " + ", ".join("%s->%s x%d" % (a, b, n) for (a, b), n in sorted(conf.items(), key=lambda kv: -kv[1])[:8]))
else:
    print("   confusions: none")

# template-template separability, the near-pair question from lane 148
full = bank()
names = sorted(full)
pairs = sorted(((ham(full[a], full[b]), a, b) for i, a in enumerate(names) for b in names[i+1:]))
print("Q1b closest template pairs: " + ", ".join("%s/%s %d" % (a, b, d) for d, a, b in pairs[:6]))

# ---- Q2: audit the nine over-counted pages -------------------------------------------------------
print("\nQ2 audit of the nine pages (one artefact cell removed per over-count line):")
tot = mism = 0
for idx in R.TARGETS:
    lines_cells = page_cells(idx)
    diffs = []
    for cells, runes in zip(lines_cells, canon[idx]):
        bms = [c[2] for c in cells]
        if len(bms) == len(runes) + 1:
            scores = [np.mean([ham(b, tpl2) for b, tpl2 in zip(bms[:j] + bms[j + 1:], runes)]
                              if all(r in full for r in runes) else 0) for j in range(len(bms))]
            j = int(np.argmin(scores))
            bms = bms[:j] + bms[j + 1:]
        for bm, truth in zip(bms, runes):
            (d0, p0), (d1, p1) = rank(bm, full)
            tot += 1
            if p0 != truth:
                mism += 1
                diffs.append("%s@%d(%.0f)" % (truth + ">" + p0, len(diffs), d1 - d0))
    print("   p%-3d cells %d vs canon %d | mismatches %d %s"
          % (idx, sum(len(c) for c in lines_cells), sum(len(l) for l in canon[idx]), len(diffs), " ".join(diffs[:6])))
print("   total: %d cells compared, %d mismatched (%.4f)" % (tot, mism, mism / tot if tot else 0))
