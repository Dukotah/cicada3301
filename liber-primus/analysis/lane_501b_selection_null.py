"""Lane 501b: the right null for lane 501 - keys selected by a screen, not random ones.

Lane 501 scored each block's two hundred best pool keys under the F-aware likelihood and compared them with two hundred
*random* keys, finding an excess of about +0.1 to +0.3 per window.  That excess is not evidence of anything: the pool
keys were chosen by the four-window screen, and any two hundred keys a screen likes will beat two hundred it never saw
under a correlated objective.

So the null is selection rather than randomness: from a shuffled block, score twenty thousand random keys with the same
four-window screen, keep the two hundred it likes best, and score those with the F-aware likelihood.  What a screen
selection buys on a page with no key is then the baseline the real pools have to beat.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
import pscreen  # noqa: E402
from lane_492_fbare import decode_fbare  # noqa: E402

IDX = l384.IDX
N = 29
L = 6
PATH = os.path.join(HERE, "lane_501b_selection_null.json")
POOL = 20000
TAKE = 200
PAGES = [48, 72, 38, 71, 18]


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    rows = out.setdefault("rows", {})
    QLOG = pscreen.mixture()
    screen = lambda c, k: pscreen.coarse(c, k, QLOG, windows=4)
    pages = l384.m277.parse_master()
    rng = np.random.default_rng(5011)
    for page in PAGES:
        tag = "%d" % page
        if tag in rows:
            continue
        ct = np.asarray([IDX[c] for c in pages[page - 1] if c in IDX], dtype=np.int64)
        sh = ct.copy()
        np.random.default_rng(9500 + page).shuffle(sh)
        keys = rng.integers(0, N, size=(POOL, L)).astype(np.int32)
        sc = screen(sh, keys)
        keep = keys[np.argsort(-sc)[:TAKE]]
        sel = [float(decode_fbare(sh, [int(x) for x in k], QLOG)[1]) for k in keep]
        plain = [float(decode_fbare(sh, [int(x) for x in k], QLOG)[1]) for k in keys[:TAKE * 2]]
        scale = max(1, len(sh) - 3)
        rows[tag] = dict(page=int(page), len=int(len(ct)),
                         selected_best=round(max(sel) / scale, 4), random_best=round(max(plain) / scale, 4),
                         selection_gain=round((max(sel) - max(plain)) / scale, 4))
        print("page %-3d shuffled: screen-selected best %7.4f, random best %7.4f, selection gain %+7.4f"
              % (page, rows[tag]["selected_best"], rows[tag]["random_best"], rows[tag]["selection_gain"]), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
