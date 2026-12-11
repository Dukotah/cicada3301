"""Lane 251b - the same count with the word-crossing pairs removed.

The montage of lane 251 shows that five of the ten pairs sit 67-118 px apart,
which is a word space, not a letter space: the marker dot that separates those
words was filtered out with the small components, so the last rune of one word
and the same rune starting the next were compared as if they were neighbours.
Those are not doublets.  A letter gap on this page is 6-23 px.

Re-count with gap <= 30 px, and compare with the transcription.
"""
import os

import numpy as np
from PIL import Image

from lane_249b_pairs_null import bands, comps, sim

CACHE = os.environ.get("LP_PAGES", "/tmp/lp_pages")
LP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNES = "ᚠᚢᚦᚩᚱᚳᚷᚹᚻᚾᛁᛄᛇᛈᛉᛋᛏᛒᛖᛗᛚᛝᛟᛞᚪᚫᚣᛠᛡᛢᛣᛥᛦᛧᛨᚴᛅ"
PAGES = (45, 46, 47, 48, 49, 50)


def main():
    raw = open(os.path.join(LP, "data", "krisyotam_runes.txt"), encoding="utf-8").read()
    segs = raw.split("%")
    raw_stream = "".join(segs[i + 1] for i in PAGES[:0])  # placeholder, unused
    tot_runes = tot_dbl = tot_same = tot_cross = 0
    print(f"{'page':>6} {'runes':>6} {'same-word pairs':>16} {'cross-word pairs':>17} {'dbl_txt':>8}")
    for label in PAGES:
        a = np.asarray(Image.open(os.path.join(CACHE, "%02d.jpg" % label)).convert("L"),
                       dtype=np.uint8)
        same = cross = 0
        for y0, y1 in bands(a):
            cs = comps(a, y0, y1)
            small = [c for c in cs if c["x1"] - c["x0"] <= 60]
            for k in range(len(small) - 1):
                c1, c2 = small[k], small[k + 1]
                gap = c2["x0"] - c1["x1"]
                if abs(c1["y0"] - c2["y0"]) > 10 or abs(c1["y1"] - c2["y1"]) > 10:
                    continue
                if sim(c1["bmp"], c2["bmp"]) > 0.95:
                    if gap <= 30:
                        same += 1
                    else:
                        cross += 1
        seg = segs[label + 1]
        n = sum(1 for c in seg if c in RUNES)
        dbl = sum(1 for i in range(len(seg) - 1) if seg[i] == seg[i + 1] and seg[i] in RUNES)
        tot_runes += n
        tot_dbl += dbl
        tot_same += same
        tot_cross += cross
        print(f"{label:6d} {n:6d} {same:16d} {cross:17d} {dbl:8d}")
    print(f"\ntotal: {tot_runes} runes, same-word printed pairs {tot_same} "
          f"({100*tot_same/tot_runes:.2f} %), cross-word {tot_cross}, transcribed doublets {tot_dbl} "
          f"({100*tot_dbl/tot_runes:.2f} %)")


if __name__ == "__main__":
    main()
