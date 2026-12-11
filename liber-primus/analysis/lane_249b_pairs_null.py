"""Lane 249b - adjacent identical glyphs, with the null and the split-glyph trap removed.

Lane 249 counted adjacent component pairs whose bitmaps correlate above 0.80 and
found 7-9 per page against 0-1 transcribed doublets -- but one printed glyph can
fall into two components (a stem and a detached stroke), and those two parts are
also adjacent and often similar.  The signature of that trap is a small gap and
a vertical offset, so this version requires the pair to sit on one baseline with
a gap that a real letter space would have.

Every count is reported next to a null: the same comparison on non-adjacent
pairs of the same page, which is what "different runes" scores.
"""
import os

import numpy as np
from PIL import Image
from scipy import ndimage

CACHE = os.environ.get("LP_PAGES", "/tmp/lp_pages")
LP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
THR = 150
RUNES = "ᚠᚢᚦᚩᚱᚳᚷᚹᚻᚾᛁᛄᛇᛈᛉᛋᛏᛒᛖᛗᛚᛝᛟᛞᚪᚫᚣᛠᛡᛢᛣᛥᛦᛧᛨᚴᛅ"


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
        out.append({"x0": o[1].start, "x1": o[1].stop, "y0": o[0].start, "y1": o[0].stop,
                    "bmp": (lab[o] == i).astype(np.float32)})
    out.sort(key=lambda d: d["x0"])
    return out


def sim(b1, b2, shape=(32, 24)):
    def fix(b):
        img = Image.fromarray((b * 255).astype(np.uint8)).resize(
            (shape[1], shape[0]), Image.BILINEAR)
        v = np.asarray(img, dtype=np.float32).ravel()
        v = v - v.mean()
        s = v.std()
        return v / s if s > 0 else v
    return float(fix(b1) @ fix(b2) / (shape[0] * shape[1]))


def main():
    raw = open(os.path.join(LP, "data", "krisyotam_runes.txt"), encoding="utf-8").read()
    segs = raw.split("%")
    rnd = np.random.default_rng(1337)
    print(f"{'page':>8} {'pairs':>6} {'gapok':>6} {'S>.95':>6} {'S>.90':>6} "
          f"{'null mean':>9} {'null p99':>8} {'dbl_txt':>7}")
    for label in (45, 46, 47, 48, 49, 50):
        a = np.asarray(Image.open(os.path.join(CACHE, "%02d.jpg" % label)).convert("L"),
                       dtype=np.uint8)
        rows = bands(a)
        adj, nulls = [], []
        n_ok = 0
        for y0, y1 in rows:
            cs = comps(a, y0, y1)
            for k in range(len(cs) - 1):
                c1, c2 = cs[k], cs[k + 1]
                if c1["x1"] - c1["x0"] > 60 or c2["x1"] - c2["x0"] > 60:
                    continue
                gap = c2["x0"] - c1["x1"]
                dtop = abs(c1["y0"] - c2["y0"])
                dbot = abs(c1["y1"] - c2["y1"])
                s = sim(c1["bmp"], c2["bmp"])
                if gap >= 6 and dtop <= 10 and dbot <= 10:
                    n_ok += 1
                    adj.append((s, label, gap))
                else:
                    nulls.append(s)
            for _ in range(min(12, max(1, len(cs) - 2))):
                i = int(rnd.integers(0, max(1, len(cs) - 2)))
                j = int(rnd.integers(0, max(1, len(cs) - 2)))
                if abs(i - j) > 1:
                    nulls.append(sim(cs[i]["bmp"], cs[j]["bmp"]))
        seg = segs[label + 1]
        dbl = sum(1 for i in range(len(seg) - 1) if seg[i] == seg[i + 1] and seg[i] in RUNES)
        adj_s = np.array([s for s, _, _ in adj]) if adj else np.array([0.0])
        nl = np.array(nulls) if nulls else np.array([0.0])
        print(f"{label:8d} {len(adj) + len(nulls):6d} {n_ok:6d} "
              f"{int((adj_s > 0.95).sum()):6d} {int((adj_s > 0.90).sum()):6d} "
              f"{nl.mean():9.3f} {np.percentile(nl, 99):8.3f} {dbl:7d}")


if __name__ == "__main__":
    main()
