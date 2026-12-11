"""Lane 247 - calibrate a glyph counter on the published page images.

The project's own PDF renders are 200 dpi and did not calibrate (EXP-242-GLYPH).
The community archive publishes the same pages at 2400x3600, i.e. 300 dpi with no
resampling through a PDF print, so the counter is calibrated there instead.

Truth: the code table is split over labels 66, 67, 68 as 80, 104, 72 cells, and
each cell prints a numeral and a rune, so 160, 208, 144 printed glyphs.
"""
import os

import numpy as np
from PIL import Image
from scipy import ndimage

CACHE = os.environ.get("LP_PAGES", "/tmp/lp_pages")
TRUTH = {"66.jpg": 160, "67.jpg": 208, "68.jpg": 144}


def gray(name):
    im = Image.open(os.path.join(CACHE, name)).convert("L")
    return np.asarray(im, dtype=np.uint8)


def count(a, thr, min_area, min_h, merge_dx=0, merge_dy=0):
    m = a < thr
    lab, n = ndimage.label(m)
    objs = ndimage.find_objects(lab)
    boxes = []
    for i, o in enumerate(objs, 1):
        if o is None:
            continue
        y0, y1, x0, x1 = o[0].start, o[0].stop, o[1].start, o[1].stop
        if (y1 - y0) < min_h:
            continue
        area = int((lab[o] == i).sum())
        if area < min_area:
            continue
        boxes.append([x0, x1, y0, y1])
    if not (merge_dx or merge_dy) or not boxes:
        return len(boxes), boxes
    b = np.array(boxes, float)
    n_ = len(b)
    parent = list(range(n_))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(n_):
        for j in range(i + 1, n_):
            dx = max(b[i, 0], b[j, 0]) - min(b[i, 1], b[j, 1])
            dy = max(b[i, 2], b[j, 2]) - min(b[i, 3], b[j, 3])
            oy = min(b[i, 3], b[j, 3]) - max(b[i, 2], b[j, 2])
            ox = min(b[i, 1], b[j, 1]) - max(b[i, 0], b[j, 0])
            side = dx <= merge_dx and oy > 0.5 * min(b[i, 3] - b[i, 2], b[j, 3] - b[j, 2])
            stack = dy <= merge_dy and ox > 0.4 * min(b[i, 1] - b[i, 0], b[j, 1] - b[j, 0])
            if side or stack:
                ri, rj = find(i), find(j)
                if ri != rj:
                    parent[rj] = ri
    groups = len({find(i) for i in range(n_)})
    return groups, boxes


def main():
    print("== sweep: threshold / min area / min height, no merge ==")
    best = []
    for name, truth in TRUTH.items():
        a = gray(name)
        print(f"  {name}: {a.shape}, ink<150 = {int((a<150).sum())} px")
        for thr in (120, 140, 160, 180):
            for min_area in (60, 120, 200):
                for min_h in (30, 40, 50):
                    n, _ = count(a, thr, min_area, min_h)
                    best.append((abs(n - truth), name, thr, min_area, min_h, n, truth))
    best.sort()
    print("\n  best 12 parameter sets (summed |error| over the three pages):")
    from collections import defaultdict
    agg = defaultdict(float)
    for err, name, thr, ma, mh, n, truth in best:
        agg[(thr, ma, mh)] += err
    for (thr, ma, mh), e in sorted(agg.items(), key=lambda kv: kv[1])[:12]:
        line = f"   thr {thr} area {ma} h {mh}: total |err| {e:.0f} -> "
        for name, truth in TRUTH.items():
            n, _ = count(gray(name), thr, ma, mh)
            line += f"{name} {n}/{truth}  "
        print(line)


if __name__ == "__main__":
    main()
