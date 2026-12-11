"""Lane 246b - a line counter that survives tight leading.

The projection detector of lane 246 reports a single band for the dense pages
(PDF 6-14), because the glyphs of adjacent lines touch.  This one does not look
for gaps at all: it finds the *peaks* of the row-ink profile, with the minimum
distance between peaks taken from the profile's own autocorrelation, which is
where the line pitch appears even when the lines never separate.
"""
import os

import numpy as np
import pymupdf
from scipy.signal import find_peaks

LP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PDF = os.path.join(os.path.dirname(os.path.dirname(LP)), "ext", "LiberPrimus.pdf")
RUNES = "ᚠᚢᚦᚩᚱᚳᚷᚹᚻᚾᛁᛄᛇᛈᛉᛋᛏᛒᛖᛗᛚᛝᛟᛞᚪᚫᚣᛠᛡᛢᛣᛥᛦᛧᛨᚴᛅ"
RSET = set(RUNES)
DPI = 150


def ink_profile(a, thr=150):
    return (a < thr).sum(axis=1).astype(float)


def pitch(prof):
    p = prof - prof.mean()
    ac = np.correlate(p, p, mode="full")[len(p) - 1:]
    lo, hi = 25, 140
    seg = ac[lo:hi]
    return lo + int(np.argmax(seg)) if len(seg) else 60


def count_lines(a, thr=150):
    prof = np.convolve(ink_profile(a, thr), np.ones(3) / 3, mode="same")
    if prof.max() <= 0:
        return 0, 0, prof
    d = pitch(prof)
    peaks, props = find_peaks(prof, distance=max(8, int(d * 0.55)),
                              prominence=prof.max() * 0.02)
    return len(peaks), d, prof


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
    print(f"{'pdf':>4} {'peaks':>5} {'pitch':>5}   (segment with the same line count)")
    tot_lines = 0
    by_count = {}
    for i, lines in enumerate(pages):
        if lines:
            by_count.setdefault(len(lines), []).append(i)
    hits = 0
    rows = []
    for pi in range(doc.page_count):
        pm = doc[pi].get_pixmap(dpi=DPI, colorspace=pymupdf.csGRAY)
        a = np.frombuffer(pm.samples, dtype=np.uint8).reshape(pm.height, pm.width)
        n, d, _ = count_lines(a)
        segs = by_count.get(n, [])
        rows.append((pi + 1, n, d, segs))
        print(f"{pi+1:4d} {n:5d} {d:5d}   segs {segs}")
        tot_lines += n
    doc.close()
    print(f"\ntotal printed lines counted: {tot_lines}")
    print(f"sum of transcribed lines: {sum(len(v) for v in pages)}")


if __name__ == "__main__":
    main()
