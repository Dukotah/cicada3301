"""Lane 250 - a machine glyph inventory of one printed page.

The bitmap-correlation instrument of lane 249 detects identical runes reliably
(its control fires at exactly 1/29 at distance), so the same instrument can build
an inventory: cluster every glyph on a page into classes, then read the page as a
sequence of class ids.  Nothing here depends on the transcription; the page is
read on its own, which makes the comparison afterwards an independent check.

Outputs
  analysis/pageimg/clusters_45.png   montage of cluster medoids, labelled
  analysis/lane_250_page45.json      cluster sizes and the page's class sequence
"""
import json
import os

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

CACHE = os.environ.get("LP_PAGES", "/tmp/lp_pages")
LP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(LP, "analysis")
THR = 150
LABEL = 45


def bands(a, rel=0.05, min_h=30):
    ink = (a < THR).sum(axis=1).astype(float)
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


def comps(a, y0, y1):
    m = a[y0:y1] < THR
    lab, n = ndimage.label(m)
    objs = ndimage.find_objects(lab)
    out = []
    for i, o in enumerate(objs, 1):
        if o is None:
            continue
        h = o[0].stop - o[0].start
        w = o[1].stop - o[1].start
        if h < 40 or w < 6:
            continue
        out.append({"x0": o[1].start, "x1": o[1].stop,
                    "bmp": (lab[o] == i).astype(np.float32)})
    out.sort(key=lambda d: d["x0"])
    return out, m.shape[1]


def norm(b, shape=(40, 30)):
    img = Image.fromarray((b * 255).astype(np.uint8)).resize((shape[1], shape[0]),
                                                            Image.BILINEAR)
    v = np.asarray(img, dtype=np.float32)
    return v


def corr(v1, v2):
    a = v1.ravel() - v1.mean()
    b = v2.ravel() - v2.mean()
    d = a.std() * b.std() * a.size
    return float(a @ b / d) if d > 0 else 0.0


def main():
    a = np.asarray(Image.open(os.path.join(CACHE, "%02d.jpg" % LABEL)).convert("L"),
                   dtype=np.uint8)
    rows = bands(a)
    clusters = []          # list of dicts: vec, members
    seq = []               # per line: list of (cluster id or -1 for marker, x)
    for y0, y1 in rows:
        cs, _ = comps(a, y0, y1)
        line = []
        for c in cs:
            w = c["x1"] - c["x0"]
            if w < 16:                      # the word marker
                line.append(("mark", None))
                continue
            v = norm(c["bmp"])
            best, bi = -1.0, None
            for k, cl in enumerate(clusters):
                s = corr(v, cl["vec"])
                if s > best:
                    best, bi = s, k
            if bi is not None and best > 0.90:
                clusters[bi]["members"].append(v)
                clusters[bi]["vec"] = clusters[bi]["vec"] * 0.8 + v * 0.2
                line.append((bi, c["x0"]))
            else:
                clusters.append({"vec": v.copy(), "members": [v]})
                line.append((len(clusters) - 1, c["x0"]))
        seq.append(line)

    # montage of medoids
    n = len(clusters)
    cols = 8
    rows_n = (n + cols - 1) // cols
    cw, ch = 90, 110
    m = Image.new("L", (cols * cw, rows_n * ch), 255)
    d = ImageDraw.Draw(m)
    for k, cl in enumerate(clusters):
        med = np.median(np.stack(cl["members"]), axis=0)
        img = Image.fromarray(med.astype(np.uint8))
        img = img.resize((cw - 20, ch - 34), Image.LANCZOS)
        x, y = (k % cols) * cw, (k // cols) * ch
        m.paste(img, (x + 10, y + 26))
        d.rectangle([x, y, x + cw - 2, y + ch - 2], outline=200)
        d.text((x + 6, y + 4), f"{k}:{len(cl['members'])}", fill=0)
    p = os.path.join(OUT, "pageimg", f"clusters_{LABEL}.png")
    m.save(p)
    print(f"clusters {n}, montage {p} ({m.width}x{m.height})")
    sizes = sorted(((len(c["members"]), k) for k, c in enumerate(clusters)), reverse=True)
    print("cluster sizes:", sizes)

    json.dump({"label": LABEL,
               "clusters": [{"id": k, "size": len(c["members"])} for k, c in enumerate(clusters)],
               "sequence": [[[i, x] for i, x in line] for line in seq]},
              open(os.path.join(OUT, "lane_250_page45.json"), "w", encoding="utf-8"))
    for li, line in enumerate(seq, 1):
        print(f"line {li:2d}: " + " ".join("·" if i == "mark" else str(i) for i, _ in line))


if __name__ == "__main__":
    main()
