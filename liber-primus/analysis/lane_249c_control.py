"""Lane 249c - the sensitivity control for the printed-doublet count.

Lane 249b found 5 adjacent identical glyph pairs over six printed pages against
4 doublets in the transcription.  Before that can be trusted, the detector has to
show it would have seen a doublet if one were printed: the same comparison on
same-rune pairs that are NOT adjacent, which are known to exist about 1/29 of the
time in any rune text.
"""
import os

import numpy as np
from PIL import Image

from lane_249b_pairs_null import bands, comps, sim

CACHE = os.environ.get("LP_PAGES", "/tmp/lp_pages")
LP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNES = "ᚠᚢᚦᚩᚱᚳᚷᚹᚻᚾᛁᛄᛇᛈᛉᛋᛏᛒᛖᛗᛚᛝᛟᛞᚪᚫᚣᛠᛡᛢᛣᛥᛦᛧᛨᚴᛅ"


def main():
    raw = open(os.path.join(LP, "data", "krisyotam_runes.txt"), encoding="utf-8").read()
    segs = raw.split("%")
    print(f"{'page':>6} {'rune':>6} {'adjacent>0.95':>13} {'non-adjacent>0.95':>18} {'dbl_txt':>8}")
    for label in (45, 46, 47, 48, 49, 50):
        a = np.asarray(Image.open(os.path.join(CACHE, "%02d.jpg" % label)).convert("L"),
                       dtype=np.uint8)
        adj = 0
        far = 0
        far_pairs = 0
        for y0, y1 in bands(a):
            cs = comps(a, y0, y1)
            small = [c for c in cs if c["x1"] - c["x0"] <= 60]
            for k in range(len(small) - 1):
                c1, c2 = small[k], small[k + 1]
                gap = c2["x0"] - c1["x1"]
                if gap >= 6 and abs(c1["y0"] - c2["y0"]) <= 10 and abs(c1["y1"] - c2["y1"]) <= 10:
                    if sim(c1["bmp"], c2["bmp"]) > 0.95:
                        adj += 1
            for i in range(len(small)):
                for j in range(i + 2, len(small)):
                    far_pairs += 1
                    if sim(small[i]["bmp"], small[j]["bmp"]) > 0.95:
                        far += 1
        seg = segs[label + 1]
        dbl = sum(1 for i in range(len(seg) - 1) if seg[i] == seg[i + 1] and seg[i] in RUNES)
        n_runes = sum(1 for c in seg if c in RUNES)
        print(f"{label:6d} {n_runes:6d} {adj:13d} {far:12d}/{far_pairs:<5d} {dbl:8d}")


if __name__ == "__main__":
    main()
