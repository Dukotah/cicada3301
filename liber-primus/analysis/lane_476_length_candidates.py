"""Lane 476: the blocks lane 475 raised at lengths seven, eight and ten, against twenty-four shuffles each.

Lane 475 read all fifty-six blocks with the deletion-proof screen at three key lengths and nothing stood out,
but its nulls are one shuffle per block, which is the design K-INST-89 has just repriced.  So the three
highest blocks at each length are re-read against twenty-four shuffles of their own rune multiset: pages 67,
43 and 38 at length seven, 62, 71 and 33 at eight, 49, 57 and 28 at ten.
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
from lane_473_path8_corpus import SCREENS  # noqa: E402
from lane_475_path8_lengths import climb  # noqa: E402

N = 29
IDX = l384.IDX
PATH = os.path.join(HERE, "lane_476_length_candidates.json")
NULLS = 24
CANDIDATES = {7: [67, 43, 38], 8: [62, 71, 33], 10: [49, 57, 28]}


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    rows = out.setdefault("rows", {})
    QLOG = pscreen.mixture()
    pages = l384.m277.parse_master()
    for L, cands in sorted(CANDIDATES.items()):
        score = lambda c, k: SCREENS["path8"](c, k, QLOG)
        for page in cands:
            tag = "L%d_%d" % (L, page)
            if tag in rows:
                continue
            ct = np.asarray([IDX[c] for c in pages[page - 1] if c in IDX], dtype=np.int64)
            val, key = climb(ct, score, L)
            nulls = []
            for i in range(NULLS):
                sh = ct.copy()
                np.random.default_rng(7100 + 37 * page + i).shuffle(sh)
                nulls.append(float(climb(sh, score, L)[0]))
            mu, sd, best = float(np.mean(nulls)), float(np.std(nulls, ddof=1)), max(nulls)
            rows[tag] = dict(length=L, page=int(page), len=int(len(ct)), score=round(float(val), 3),
                             null_mean=round(mu, 3), null_sd=round(sd, 3), null_max=round(best, 3),
                             z=round((float(val) - mu) / max(1e-9, sd), 3),
                             excess_best=round(float(val) - best, 3),
                             nulls=[round(x, 3) for x in nulls],
                             key=l384.translit(np.array(key)))
            print("L%-2d page %-3d len=%3d %8.3f | nulls %.3f +- %.3f, best %.3f | z %+6.2f excess %+6.3f"
                  % (L, page, len(ct), val, mu, sd, best, rows[tag]["z"], rows[tag]["excess_best"]), flush=True)
            with open(PATH, "w") as fh:
                json.dump(out, fh, indent=2, sort_keys=True)
                fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
