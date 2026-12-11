"""Lane 246 - audit the transcription against the masters, page by page.

With the page index settled (K-EXT-13: page p of the PDF is (p-1).jpg) the
corpus segment i can be compared with the printed page i+1 directly.  The first
cheap comparison is the number of printed lines: a segment that says 12 lines
should sit on a page with 12 ink bands.  A systematic offset means the
segmentation of the transcription re-wrapped the text, which would invalidate
every word-boundary statistic; a per-page mismatch points at a specific page to
read by eye.
"""
import os

import numpy as np
import pymupdf

LP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PDF = os.path.join(os.path.dirname(os.path.dirname(LP)), "ext", "LiberPrimus.pdf")
RUNES = "ᚠᚢᚦᚩᚱᚳᚷᚹᚻᚾᛁᛄᛇᛈᛉᛋᛏᛒᛖᛗᛚᛝᛟᛞᚪᚫᚣᛠᛡᛢᛣᛥᛦᛧᛨᚴᛅ"
RSET = set(RUNES)
DPI = 150


def bands(a, thr=150, rel=0.06, min_h=6):
    ink = (a < thr).sum(axis=1).astype(float)
    if not (ink > 0).any():
        return []
    sm = np.convolve(ink, np.ones(5) / 5, mode="same")
    peak = np.percentile(sm[sm > 0], 90)
    on = sm > max(rel * peak, 1.0)
    rows, i = [], 0
    while i < len(on):
        if on[i]:
            j = i
            while j < len(on) and on[j]:
                j += 1
            if j - i >= min_h:
                rows.append((i, j))
            i = j
        else:
            i += 1
    return rows


def corpus_pages():
    raw = open(os.path.join(LP, "data", "krisyotam_runes.txt"), encoding="utf-8").read()
    out = []
    for seg in raw.split("%"):
        lines = [sum(1 for c in line if c in RSET) for line in seg.split("/")]
        out.append([n for n in lines if n])
    return out


def main():
    pages = corpus_pages()
    doc = pymupdf.open(PDF)
    print(f"{'seg':>4} {'pdf':>4} {'lines_txt':>9} {'bands':>6} {'d':>3}  band heights (merged = >2x median)")
    rows = []
    for i, lines in enumerate(pages):
        if not lines:
            continue
        pi = i + 1
        if pi >= doc.page_count:
            continue
        pm = doc[pi].get_pixmap(dpi=DPI, colorspace=pymupdf.csGRAY)
        a = np.frombuffer(pm.samples, dtype=np.uint8).reshape(pm.height, pm.width)
        bs = bands(a)
        hs = [y1 - y0 for y0, y1 in bs]
        med = float(np.median(hs)) if hs else 0.0
        # split merged bands by height so a 2-line band counts as 2
        eff = sum(max(1, int(round(h / med))) if med else 1 for h in hs)
        rows.append((i, pi, len(lines), len(bs), eff, hs, med))
        flag = "" if eff == len(lines) else "  <-- mismatch"
        print(f"{i:4d} {pi:4d} {len(lines):9d} {len(bs):6d} {eff - len(lines):+3d}  "
              f"{[round(h/med,2) if med else h for h in hs]}{flag}")
    doc.close()

    ok = sum(1 for r in rows if r[4] == r[2])
    print(f"\npages where the effective band count equals the transcribed line count: {ok}/{len(rows)}")
    diffs = [r[4] - r[2] for r in rows]
    print(f"median difference {np.median(diffs):+.1f}, mean {np.mean(diffs):+.2f}")


if __name__ == "__main__":
    main()
