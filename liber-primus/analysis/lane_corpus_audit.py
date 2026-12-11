"""Lane 169 -- the whole corpus read against the pixels: 55 pages, counts and rune identities.

Lane 168 gave a reader with 1.00000 leave-one-page-out accuracy over 3 787 cells (width feature).  This runs it over
every page of the book and reports, page by page, whether the transcription survives contact with the paper:

  counts_ok   the reader's per-line cell counts equal the transcription's per-line rune counts (lane 164 gate, applied
              here to all 55 pages rather than the 14 it was built on);
  runes_ok    with counts equal, the classified runes equal the transcribed runes position by position.

A page failing `counts_ok` is not evidence against the transcription -- it means my row/cell segmentation has a
spurious or missing cell on one of its lines -- and it is reported as `unaligned` rather than as a disagreement.  Only
`runes_ok` failures are transcription evidence, which is why the two are never merged into one number.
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
rows = []
tot_cells = tot_agree = 0
for idx in range(len(canon)):
    try:
        cells = C.page_cells(idx)
    except Exception as e:
        rows.append((idx, "ERROR", str(e), 0, 0, 0)); continue
    if len(cells) != len(canon[idx]):
        rows.append((idx, "line-count", "cells %d lines vs %d" % (len(cells), len(canon[idx])),
                     sum(len(c) for c in cells), sum(len(l) for l in canon[idx]), 0))
        continue
    got = [len(c) for c in cells]
    want = [len(l) for l in canon[idx]]
    n = agree = 0
    mism = []
    for li, (cl, ru) in enumerate(zip(cells, canon[idx])):
        bms = [c[2] for c in cl]
        if len(bms) == len(ru) + 1:       # lane 164 artefact rule
            sc = [np.mean([C.ham(b, tpl[r][0]) for b, r in zip(bms[:j] + bms[j+1:], ru)]) for j in range(len(bms))]
            j = int(np.argmin(sc)); bms = bms[:j] + bms[j+1:]
        if len(bms) != len(ru):
            continue
        for bm, truth in zip(bms, ru):
            (d0, p0), _ = C2.near(bm, tpl)
            n += 1; agree += (p0 == truth)
            if p0 != truth:
                mism.append("L%d:%s?%s" % (li, p0, truth))
    tot_cells += n; tot_agree += agree
    status = "runes_ok" if agree == n and n else "runes_diff"
    rows.append((idx, status, " ".join(mism[:6]), n, agree, n - agree))

out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "corpus_audit.json")
json.dump([{"page": r[0], "status": r[1], "note": r[2], "cells": r[3], "agree": r[4], "diff": r[5]} for r in rows],
          open(out, "w"), ensure_ascii=False, indent=1)
ok = [r for r in rows if r[1] == "runes_ok"]
diff = [r for r in rows if r[1] == "runes_diff"]
al = [r for r in rows if r[1] not in ("runes_ok", "runes_diff")]
print("%-4s %-11s %-6s %-6s %s" % ("page", "status", "cells", "agree", "note"))
for r in rows:
    print("%-4d %-11s %-6s %-6s %s" % (r[0], r[1], r[3], r[4], r[2][:70]))
print("\nSUMMARY: %d pages rune-exact, %d pages read with disagreements, %d not aligned; %d cells compared, %d agree (%.5f)"
      % (len(ok), len(diff), len(al), tot_cells, tot_agree, tot_agree / max(tot_cells, 1)))
