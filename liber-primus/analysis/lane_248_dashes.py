"""Lane 248 - count the printed word markers and compare them with the transcription.

Every printed word is followed by a small dash, and a dash is the one part of
the page that is unambiguous without OCR: a tiny blob.  Counting those blobs per
printed line gives the word count per line directly, which is what the corpus
records per line as '-' markers.

Two open questions ride on this:
  * K-COR-25 counted 2 764 markers in the transcription and treats '%' as a page
    slot; if the printed pages carry the same number of dashes line by line, the
    transcription's line and page slots really are the printed ones;
  * K-OPEN-13 cannot decide which line ends are word boundaries; a dash count per
    line settles where the boundaries are on the page even if not which ones the
    transcriber kept.
"""
import os

import numpy as np
from PIL import Image
from scipy import ndimage

CACHE = os.environ.get("LP_PAGES", "/tmp/lp_pages")
LP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNES = "ᚠᚢᚦᚩᚱᚳᚷᚹᚻᚾᛁᛄᛇᛈᛉᛋᛏᛒᛖᛗᛚᛝᛟᛞᚪᚫᚣᛠᛡᛢᛣᛥᛦᛧᛨᚴᛅ"
RSET = set(RUNES)


def bands(a, thr=150, rel=0.05, min_h=30):
    ink = (a < thr).sum(axis=1).astype(float)
    sm = np.convolve(ink, np.ones(7) / 7, mode="same")
    peak = np.percentile(sm[sm > 0], 90) if (sm > 0).any() else 0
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


def dashes_in_band(a, y0, y1, thr=150):
    m = a[y0:y1] < thr
    lab, n = ndimage.label(m)
    objs = ndimage.find_objects(lab)
    out = []
    for i, o in enumerate(objs, 1):
        if o is None:
            continue
        h = o[0].stop - o[0].start
        w = o[1].stop - o[1].start
        if 3 <= h <= 22 and 6 <= w <= 45:
            out.append((o[1].start, w, h))
    return out


def main():
    raw = open(os.path.join(LP, "data", "krisyotam_runes.txt"), encoding="utf-8").read()
    segs = raw.split("%")

    print("== dashes per printed line vs '-' markers per transcribed line ==")
    for label in (44, 45, 46, 47, 48):
        name = "%02d.jpg" % label
        a = np.asarray(Image.open(os.path.join(CACHE, name)).convert("L"), dtype=np.uint8)
        rows = bands(a)
        printed = [len(dashes_in_band(a, y0, y1)) for y0, y1 in rows]
        seg = segs[label + 1] if label + 1 < len(segs) else ""
        lines = [l for l in seg.split("/") if l.strip()]
        transcribed = [l.count("-") for l in lines]
        print(f"  {name}: {len(rows)} printed lines, dashes {printed} (total {sum(printed)})")
        print(f"          seg {label+1}: {len(lines)} lines, markers {transcribed} "
              f"(total {sum(transcribed)})")


if __name__ == "__main__":
    main()
