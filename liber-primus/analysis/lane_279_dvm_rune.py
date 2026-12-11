"""Lane 279: settle the D-vs-M rune of K-OPEN-06 from the page image.

Lane 277/278 located it exactly: in the transcription's own numbering gpos 9877 is
master page 57, line 1, rune 6, where the master reads M (ᛗ) and the very next rune
is D (ᛞ) - the pair the claim is about.

This lane reads the page instead of trusting either transcription.  Page 57 has 12
lines with known rune counts [22, 22, 26, 24, 21, 23, 21, 22, 24, 21, 23, 24]; the
glyphs of each line are segmented by column projection and compared by normalised
bitmap correlation.  The decision is taken from the shapes alone: if the glyph at
line 1 position 6 looks like the page's other M glyphs and not like its D glyphs
(or the reverse), that settles it.
"""
import json
import os
import sys

import numpy as np
from PIL import Image

STD = "ᚠᚢᚦᚩᚱᚳᚷᚹᚻᚾᛁᛄᛇᛈᛉᛋᛏᛒᛖᛗᛚᛝᛟᛞᚪᚫᚣᛡᛠ"
IDX = {r: i for i, r in enumerate(STD)}
SRC = "/tmp/lp_pages"
OUT = "/mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus/analysis/pageimg"

LINES = [22, 22, 26, 24, 21, 23, 21, 22, 24, 21, 23, 24]
LINE1 = "ᛠᛁᚪᛋᚣᛗᛞᚣᛋᛒᛞᛄᛞᚩᚾᛏᛚᚳᚪᛝᚱᚷ"


def segment(img, a, x0=620, x1=1900):
    """text column only: the page carries decorative trees outside it"""
    dark = a < 128
    H, W = a.shape
    col = dark[:, x0:x1]
    rowsum = col.sum(axis=1)
    bands, i = [], 0
    while i < H:
        if rowsum[i] > 8:
            j = i
            while j < H and rowsum[j] > 8:
                j += 1
            if j - i > 25:
                bands.append((i, j))
            i = j
        else:
            i += 1
    out = []
    for (y0, y1) in bands:
        sub = dark[y0:y1, x0:x1]
        colsum = sub.sum(axis=0)
        segs, x = [], 0
        while x < x1 - x0:
            if colsum[x] > 0:
                y = x
                while y < x1 - x0 and colsum[y] > 0:
                    y += 1
                if y - x >= 12:                     # drop separator dots
                    segs.append((x + x0, y + x0))
                x = y
            else:
                x += 1
        out.append({"band": (y0, y1), "segs": segs})
    return out, dark


def bitmap(dark, y0, y1, x0, x1, size=(24, 32)):
    sub = dark[y0:y1, x0:x1]
    im = Image.fromarray((sub * 255).astype(np.uint8)).resize(size, Image.BILINEAR)
    v = np.asarray(im, dtype=np.float32).ravel()
    v -= v.mean()
    n = np.linalg.norm(v)
    return v / n if n else v


def main():
    a = np.array(Image.open(os.path.join(SRC, "58.jpg")).convert("L"))
    bands, dark = segment(None, a)
    out = {"image": "58.jpg", "bands_found": len(bands),
           "band_rune_counts": [len(b["segs"]) for b in bands], "expected": LINES}
    # keep the 12 text bands: the rune lines are the ones whose segment counts are large
    text = [b for b in bands if len(b["segs"]) >= 15]
    out["text_bands"] = len(text)
    if len(text) < 2:
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return 1

    # glyph bitmaps of every text band
    items = []
    for bi, b in enumerate(text):
        y0, y1 = b["band"]
        for si, (x0, x1) in enumerate(b["segs"]):
            items.append({"band": bi, "seg": si, "x": (x0, x1), "y": (y0, y1),
                          "vec": bitmap(dark, y0, y1, x0, x1)})
    out["glyphs"] = len(items)

    # the target and the labels the master gives line 1
    first = [it for it in items if it["band"] == 0]
    out["line1_segments"] = len(first)
    if len(first) != len(LINE1):
        out["note"] = "line 1 segment count differs from the transcription"
    labels = [most for most in LINE1]

    target = first[5] if len(first) > 6 else None
    if target is None:
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return 1
    tvec = target["vec"]

    # similarity of the target to every glyph on the page, grouped by the label the
    # transcription gives it (line 1 only, since the other lines' labels are not in hand)
    sims = []
    for i, it in enumerate(first):
        sims.append({"pos": i + 1, "rune": labels[i], "sim": float(np.dot(tvec, it["vec"]))})
    sims_sorted = sorted(sims, key=lambda r: -r["sim"])
    out["target"] = {"line": 1, "pos": 6, "master_reads": "ᛗ", "next_rune_master": "ᛞ",
                     "most_similar": sims_sorted[:8],
                     "similarity_to_M_positions": [s for s in sims if s["rune"] == "ᛗ"],
                     "similarity_to_D_positions": [s for s in sims if s["rune"] == "ᛞ"]}
    # cluster the whole line into two groups around position 6 and the adjacent D
    dvec = first[6]["vec"] if len(first) > 7 else None
    if dvec is not None:
        out["target"]["sim_to_pos7"] = float(np.dot(tvec, dvec))
        into_m = [float(np.dot(tvec, it["vec"])) for i, it in enumerate(first) if labels[i] == "ᛗ"]
        into_d = [float(np.dot(tvec, it["vec"])) for i, it in enumerate(first) if labels[i] == "ᛞ"]
        out["target"]["mean_sim_M"] = round(float(np.mean(into_m)), 4) if into_m else None
        out["target"]["mean_sim_D"] = round(float(np.mean(into_d)), 4) if into_d else None
        # how tightly do the transcription's own D glyphs agree with each other?
        pairs = []
        dpos = [i for i, l in enumerate(labels) if l == "ᛞ"]
        for i in range(len(dpos)):
            for j in range(i + 1, len(dpos)):
                pairs.append(float(np.dot(first[dpos[i]]["vec"], first[dpos[j]]["vec"])))
        out["target"]["mean_pairwise_sim_among_D"] = round(float(np.mean(pairs)), 4) if pairs else None

    print(json.dumps(out, ensure_ascii=False, indent=1))
    with open(os.path.join(OUT, "lane_279_dvm.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
