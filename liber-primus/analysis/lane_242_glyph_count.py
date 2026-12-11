"""Lane 242 - automatic glyph counting on the PDF masters.

Question (K-OPEN-14): are the 86 transcribable doublets a real encoder filter,
or did the transcriber merge doubled glyphs?  Deciding needs an independent
glyph census of the printed book, so count the printed glyphs from the scan.

Segmentation: threshold -> connected components -> merge (a) parts of one
glyph that sit side by side, (b) a dot above a stem -> count.

Calibration uses the three code pages (PDF 67/68/69), whose cell counts are
known from the code table (80 / 104 / 72 cells, two printed glyphs per cell).
"""
import numpy as np
import pymupdf
from scipy import ndimage

PDF = "../../ext/LiberPrimus.pdf"
DPI = 200
THR = 140
MIN_AREA = 30
MIN_H = 15


def page_gray(idx):
    doc = pymupdf.open(PDF)
    pm = doc[idx].get_pixmap(dpi=DPI, colorspace=pymupdf.csGRAY)
    a = np.frombuffer(pm.samples, dtype=np.uint8).reshape(pm.height, pm.width)
    doc.close()
    return a


def components(a):
    m = a < THR
    lab, n = ndimage.label(m)
    objs = ndimage.find_objects(lab)
    boxes = []
    for i, o in enumerate(objs, 1):
        if o is None:
            continue
        y0, y1 = o[0].start, o[0].stop
        x0, x1 = o[1].start, o[1].stop
        area = int((lab[o] == i).sum())
        if area < MIN_AREA or (y1 - y0) < MIN_H:
            continue
        boxes.append([x0, x1, y0, y1, area])
    return np.array(boxes, dtype=float)


def overlap_frac(a0, a1, b0, b1):
    inter = min(a1, b1) - max(a0, b0)
    if inter <= 0:
        return 0.0
    return inter / min(a1 - a0, b1 - b0)


def merge(boxes, dx=6.0, dy=12.0):
    """Union-find merge of boxes that belong to one printed glyph."""
    n = len(boxes)
    parent = list(range(n))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def uni(i, j):
        ri, rj = find(i), find(j)
        if ri != rj:
            parent[rj] = ri

    for i in range(n):
        xi0, xi1, yi0, yi1, _ = boxes[i]
        for j in range(i + 1, n):
            xj0, xj1, yj0, yj1, _ = boxes[j]
            # side by side, comparable heights
            gx = max(xi0, xj0) - min(xi1, xj1)
            side = gx <= dx and overlap_frac(yi0, yi1, yj0, yj1) > 0.5
            # stacked (dot over stem), comparable widths
            gy = max(yi0, yj0) - min(yi1, yj1)
            stack = gy <= dy and overlap_frac(xi0, xi1, xj0, xj1) > 0.4
            if side or stack:
                uni(i, j)

    groups = {}
    for i in range(n):
        groups.setdefault(find(i), []).append(i)
    out = []
    for idxs in groups.values():
        sub = boxes[idxs]
        out.append([sub[:, 0].min(), sub[:, 1].max(),
                    sub[:, 2].min(), sub[:, 3].max(),
                    sub[:, 4].sum()])
    return np.array(out)


def glyphs(a, dx=6.0, dy=12.0):
    b = components(a)
    return merge(b, dx, dy)


def rows_of(boxes, gap=14.0):
    """Cluster merged boxes into printed rows by vertical centre."""
    if not len(boxes):
        return []
    cy = (boxes[:, 2] + boxes[:, 3]) / 2.0
    order = np.argsort(cy)
    rows, cur = [], [order[0]]
    for k in order[1:]:
        if cy[k] - cy[cur[-1]] > gap:
            rows.append(cur)
            cur = [k]
        else:
            cur.append(k)
    rows.append(cur)
    return rows


def census(idx, dx=6.0, dy=12.0, verbose=True):
    a = page_gray(idx)
    g = glyphs(a, dx, dy)
    rows = rows_of(g)
    counts = [len(r) for r in rows]
    if verbose:
        print(f"pdf {idx+1}: glyphs {len(g)} in {len(rows)} rows {counts}")
    return len(g), rows, g


if __name__ == "__main__":
    print("== calibration on the three code pages (truth: 80/104/72 cells, 160/208/144 glyphs) ==")
    for idx, cells in ((66, 80), (67, 104), (68, 72)):
        n, rows, g = census(idx)
        print(f"   cells {cells} -> glyph truth {2*cells}, measured {n}, "
              f"ratio {n/(2*cells):.3f}, cells-by-rows {2*len(rows)}")
