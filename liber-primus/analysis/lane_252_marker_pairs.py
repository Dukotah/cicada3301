"""Lane 252 - adjacent identical runes with the gap heuristic replaced by markers.

Lane 251 counted printed pairs by a gap threshold, and its result moved between
10 and 17 as the threshold changed, because the marker dot between two words was
filtered out and a word crossing then looked like adjacency.  This version does
what the page does:

  1. a marker is a blob of 5-25 px width and 4-25 px height (measured 9x10);
  2. components that belong to one glyph are grouped: overlapping or within 8 px
     horizontally, with vertical overlap;
  3. words are the groups between markers, so adjacency is decided by the page,
     not by a distance.

Then every consecutive pair inside a word is compared by normalised bitmap
correlation, and the count is reported next to the transcription's doublets and
next to the same-rune rate at distance (always ~1/29 if the detector works).
"""
import json
import os

import numpy as np
from PIL import Image
from scipy import ndimage

CACHE = os.environ.get("LP_PAGES", "/tmp/lp_pages")
LP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
THR = 150
RUNES = "ᚠᚢᚦᚩᚱᚳᚷᚹᚻᚾᛁᛄᛇᛈᛉᛋᛏᛒᛖᛗᛚᛝᛟᛞᚪᚫᚣᛠᛡᛢᛣᛥᛦᛧᛨᚴᛅ"
PAGES = (45, 46, 47, 48, 49, 50)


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


def blobs(a, y0, y1):
    m = a[y0:y1] < THR
    lab, n = ndimage.label(m)
    objs = ndimage.find_objects(lab)
    out = []
    for i, o in enumerate(objs, 1):
        if o is None:
            continue
        h = o[0].stop - o[0].start
        w = o[1].stop - o[1].start
        if h < 4 or w < 4:
            continue
        out.append({"x0": o[1].start, "x1": o[1].stop, "y0": o[0].start, "y1": o[0].stop,
                    "w": w, "h": h, "mask": (lab[o] == i).astype(np.float32)})
    out.sort(key=lambda d: d["x0"])
    return out


def is_marker(b):
    return b["w"] <= 26 and b["h"] <= 26


def group_glyphs(bs):
    """Merge blobs that belong to one printed glyph; keep markers separate."""
    groups, cur = [], None
    for b in bs:
        if is_marker(b):
            if cur:
                groups.append(cur)
                cur = None
            groups.append({"marker": True})
            continue
        if cur is not None:
            gap = b["x0"] - cur["x1"]
            overlap_y = min(b["y1"], cur["y1"]) - max(b["y0"], cur["y0"])
            if gap <= 2 and overlap_y > 0.5 * min(b["h"], cur["y1"] - cur["y0"]):
                cur["x1"] = max(cur["x1"], b["x1"])
                cur["y0"] = min(cur["y0"], b["y0"])
                cur["y1"] = max(cur["y1"], b["y1"])
                cur["parts"].append(b)
                continue
            groups.append(cur)
        cur = {"marker": False, "x0": b["x0"], "x1": b["x1"], "y0": b["y0"], "y1": b["y1"],
               "parts": [b]}
    if cur:
        groups.append(cur)
    return groups


def glyph_vec(g, shape=(40, 30)):
    """Bitmap of one glyph: its parts stacked into one canvas."""
    h = g["y1"] - g["y0"]
    w = g["x1"] - g["x0"]
    canvas = np.zeros((h, w), dtype=np.float32)
    for b in g["parts"]:
        sub = b["mask"]
        y = b["y0"] - g["y0"]
        x = b["x0"] - g["x0"]
        canvas[y:y + sub.shape[0], x:x + sub.shape[1]] = np.maximum(
            canvas[y:y + sub.shape[0], x:x + sub.shape[1]],
            np.asarray(Image.fromarray((sub * 255).astype(np.uint8)).resize(
                (sub.shape[1], sub.shape[0])), dtype=np.float32) / 255.0)
    img = Image.fromarray((canvas * 255).astype(np.uint8)).resize((shape[1], shape[0]),
                                                                 Image.BILINEAR)
    v = np.asarray(img, dtype=np.float32)
    v = v - v.mean()
    s = v.std()
    return v / s if s > 0 else v


def main():
    raw = open(os.path.join(LP, "data", "krisyotam_runes.txt"), encoding="utf-8").read()
    segs = raw.split("%")
    tot = {"runes": 0, "glyphs": 0, "words": 0, "pairs": 0, "adj": 0, "far": 0, "far_n": 0,
           "dbl": 0}
    print(f"{'page':>6} {'glyphs':>7} {'words':>6} {'pairs':>6} {'adj>0.95':>9} "
          f"{'far>0.95':>9} {'runes_txt':>9} {'dbl_txt':>8}")
    per_page = {}
    for label in PAGES:
        a = np.asarray(Image.open(os.path.join(CACHE, "%02d.jpg" % label)).convert("L"),
                       dtype=np.uint8)
        glyphs = 0
        words = 0
        pairs = 0
        adj = 0
        far = 0
        far_n = 0
        adj_list = []
        for li, (y0, y1) in enumerate(bands(a), 1):
            gs = group_glyphs(blobs(a, y0, y1))
            # words: consecutive glyphs between markers
            word = []
            words_here = []
            for g in gs:
                if g["marker"]:
                    if word:
                        words_here.append(word)
                    word = []
                else:
                    word.append(g)
            if word:
                words_here.append(word)
            glyphs += sum(len(w) for w in words_here)
            words += len(words_here)
            for w in words_here:
                vs = [glyph_vec(g) for g in w]
                for i in range(len(w) - 1):
                    pairs += 1
                    s = float((vs[i] * vs[i + 1]).sum() / vs[i].size)
                    if s > 0.95:
                        adj += 1
                        adj_list.append((label, li, i, round(s, 3)))
                for i in range(len(w)):
                    for j in range(i + 2, len(w)):
                        far_n += 1
                        if float((vs[i] * vs[j]).sum() / vs[i].size) > 0.95:
                            far += 1
        seg = segs[label + 1]
        n = sum(1 for c in seg if c in RUNES)
        dbl = sum(1 for i in range(len(seg) - 1) if seg[i] == seg[i + 1] and seg[i] in RUNES)
        per_page[label] = {"glyphs": glyphs, "words": words, "pairs": pairs, "adj": adj,
                           "far": far, "far_pairs": far_n, "runes_txt": n, "dbl_txt": dbl,
                           "adjacent": adj_list}
        for k, v in (("runes", n), ("glyphs", glyphs), ("words", words), ("pairs", pairs),
                     ("adj", adj), ("far", far), ("far_n", far_n), ("dbl", dbl)):
            tot[k] += v
        print(f"{label:6d} {glyphs:7d} {words:6d} {pairs:6d} {adj:9d} "
              f"{far:5d}/{far_n:<5d} {n:9d} {dbl:8d}")
    print(f"\ntotals: printed glyphs {tot['glyphs']} vs transcribed runes {tot['runes']}; "
          f"printed words {tot['words']}; same-word pairs {tot['pairs']}, "
          f"adjacent identical {tot['adj']} ({100*tot['adj']/max(tot['pairs'],1):.2f} %); "
          f"identical at distance {tot['far']}/{tot['far_n']} "
          f"({100*tot['far']/max(tot['far_n'],1):.2f} %); transcribed doublets {tot['dbl']}")
    json.dump(per_page, open(os.path.join(LP, "analysis", "lane_252_pairs.json"), "w",
                             encoding="utf-8"), indent=1)


if __name__ == "__main__":
    main()
