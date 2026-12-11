"""Lane 248 - the printed word markers, counted exactly.

A printed word marker is a small dot: 9 px wide, 10 px tall, ~90 px of ink at
300 dpi (measured on 45.jpg line 1, where the transcription records four markers
in the line and exactly four such blobs sit on it).  Nothing else on a rune page
has that signature, so the count of markers per line is a hard measurement.

Consequences if the counts match the transcription line by line:
  * the corpus's '-' markers are the printed ones, which is what K-COR-25 needed;
  * word counts per printed line come out of the masters, which is what
    K-OPEN-13 lacked;
  * the line and page slots of the corpus are the printed ones, so lane 246's
    apparent drift is down to its band detector and not to the transcription.
"""
import os

import numpy as np
from PIL import Image
from scipy import ndimage

CACHE = os.environ.get("LP_PAGES", "/tmp/lp_pages")
LP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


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


def markers(a, y0, y1, thr=150):
    m = a[y0:y1] < thr
    lab, n = ndimage.label(m)
    objs = ndimage.find_objects(lab)
    out = []
    for i, o in enumerate(objs, 1):
        if o is None:
            continue
        h = o[0].stop - o[0].start
        w = o[1].stop - o[1].start
        if not (5 <= w <= 15 and 5 <= h <= 15):
            continue
        area = int((lab[o] == i).sum())
        if 50 <= area <= 200:
            out.append(o[1].start)
    return sorted(out)


def main():
    raw = open(os.path.join(LP, "data", "krisyotam_runes.txt"), encoding="utf-8").read()
    segs = raw.split("%")
    print("== printed markers vs '-' markers, line by line ==")
    tot_p = tot_t = 0
    for label in range(44, 52):
        name = "%02d.jpg" % label
        path = os.path.join(CACHE, name)
        if not os.path.exists(path):
            continue
        a = np.asarray(Image.open(path).convert("L"), dtype=np.uint8)
        rows = bands(a)
        printed = [len(markers(a, y0, y1)) for y0, y1 in rows]
        seg = segs[label + 1] if label + 1 < len(segs) else ""
        lines = [l for l in seg.split("/") if l.strip()]
        transcribed = [l.count("-") for l in lines]
        tot_p += sum(printed)
        tot_t += sum(transcribed)
        print(f"  {name}: printed {printed} = {sum(printed)}")
        print(f"  {' ' * len(name)}  transcribed {transcribed} = {sum(transcribed)}")
    print(f"\nsum over the printed pages: printed {tot_p}, transcribed {tot_t}, "
          f"ratio {tot_p / max(tot_t, 1):.3f}")


if __name__ == "__main__":
    main()
