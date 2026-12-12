"""Lane 460b: length-matched nulls for the fourth-order filter scan.

The scan of lane 460 finished over all 56 blocks, and the highest values came from the two shortest
pages - 76 and 66 runes - where a five-parameter family has the most room to overfit.  Ordering that
against a null is exactly what K-INST-75 insists on: real material of the same length, run through the
same machinery, not reshuffles of one page, and here the machinery is the maximum over 707 281 filters.

Usage: python3 analysis/lane_460b_nulls.py [pages...]
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_451_em_shared_key as l451  # noqa: E402
import lane_460_order4_filter as l460  # noqa: E402

PATH = os.path.join(HERE, "lane_460_order4_filter.json")


def main():
    pages = [int(a) for a in sys.argv[1:] if a.isdigit()] or [71, 65, 72, 38, 30, 16]
    out = json.load(open(PATH))
    out.setdefault("null", {})
    for page in pages:
        for rep in range(1):
            tag = "n%d" % page
            if tag in out["null"]:
                continue
            c = l451.block(page)
            rng = np.random.default_rng(4690 + page)
            sh = c[rng.permutation(len(c))]
            rows, pre = l460.search4(sh)
            out["null"][tag] = dict(len=int(len(c)), z=round(float(rows[0][0]), 2), pre_rank_max=round(pre, 2))
            print("null %-4s len=%3d best z %.2f" % (tag, len(c), rows[0][0]), flush=True)
            with open(PATH, "w") as fh:
                json.dump(out, fh, indent=2, sort_keys=True)
                fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
