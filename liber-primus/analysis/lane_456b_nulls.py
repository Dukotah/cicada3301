"""Lane 456b: length-matched nulls for the short pages of the linear-filter search.

The corpus's best filter score came from the two shortest blocks - page 65 at 66 runes and page 67 at 92
- and a quadgram z on 63 windows has a much wider spread than on 237, so comparing them with nulls built
from 240-rune blocks is not a comparison at all.  This builds the null from each page's own shuffle, so
the lengths match exactly, and repeats it twice per page.

Usage: python3 analysis/lane_456b_nulls.py 65 67 69 71 72
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_451_em_shared_key as l451  # noqa: E402
import lane_456_linear_filter as l456  # noqa: E402

PATH = os.path.join(HERE, "lane_456_linear_filter.json")


def main():
    pages = [int(a) for a in sys.argv[1:] if a.isdigit()] or [65, 67, 71, 72]
    out = json.load(open(PATH))
    out.setdefault("null_matched", {})
    for page in pages:
        c = l451.block(page)
        for rep in range(2):
            tag = "%d#%d" % (page, rep)
            if tag in out["null_matched"]:
                continue
            rng = np.random.default_rng(4600 + 13 * page + rep)
            sh = c[rng.permutation(len(c))]
            rows = l456.search(sh)
            out["null_matched"][tag] = dict(len=int(len(c)), top=rows[0])
            print("null %-8s len=%3d top z=%.2f" % (tag, len(c), rows[0][0]), flush=True)
            with open(PATH, "w") as fh:
                json.dump(out, fh, indent=2, sort_keys=True)
                fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
