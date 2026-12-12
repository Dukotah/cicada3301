"""Lane 474: the candidates lane 473 raised, judged against a real null distribution.

Lane 473 read all fifty-six blocks with the eight-window mean and the eight-window path, each against one
shuffle of itself.  Nothing stood out - the largest path excess is +0.40 on page 71 against a median of
+0.04, and the largest mean excess is +0.74 on page 30 - but one shuffle is not a distribution, and this map
has already been burned once by a maximum taken over too few nulls (K-INST-75, the page 65 edge that was a
shuffle artefact).

So the five highest blocks on each screen are re-read against twenty-four shuffles each: the same climb on
the page's own rune multiset, twenty-four times.  The statistic is the page's z against that distribution
and its excess over the best of the twenty-four, which is the bar a candidate would have to beat to be worth
a second look.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import cscreen  # noqa: E402
import lane_384_phrase_keys as l384  # noqa: E402
import pscreen  # noqa: E402
from lane_473_path8_corpus import SCREENS, climb  # noqa: E402

N = 29
IDX = l384.IDX
PATH = os.path.join(HERE, "lane_474_candidate_nulls.json")
NULLS = 24
CANDIDATES = {
    "path8": [71, 69, 65, 20, 28],
    "mean8": [30, 38, 46, 20, 33],
}


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    rows = out.setdefault("rows", {})
    QLOG = pscreen.mixture()
    pages = l384.m277.parse_master()
    for name, cands in CANDIDATES.items():
        for page in cands:
            tag = "%s_%d" % (name, page)
            if tag in rows:
                continue
            ct = np.asarray([IDX[c] for c in pages[page - 1] if c in IDX], dtype=np.int64)
            f = lambda c, k, _s=SCREENS[name]: _s(c, k, QLOG)
            plant, key = climb(ct, f)
            nulls = []
            for i in range(NULLS):
                sh = ct.copy()
                np.random.default_rng(9000 + 31 * page + i).shuffle(sh)
                nulls.append(float(climb(sh, f)[0]))
            mu = float(np.mean(nulls))
            sd = float(np.std(nulls, ddof=1))
            rows[tag] = dict(screen=name, page=int(page), len=int(len(ct)), score=round(float(plant), 3),
                             null_mean=round(mu, 3), null_sd=round(sd, 3),
                             null_max=round(max(nulls), 3),
                             z=round((float(plant) - mu) / max(1e-9, sd), 3),
                             excess_best=round(float(plant) - max(nulls), 3),
                             nulls=[round(x, 3) for x in nulls],
                             key=l384.translit(np.array(key)))
            print("%-6s page %-3d len=%3d %8.3f | nulls %.3f +- %.3f, best %.3f | z %+6.2f excess %+6.3f"
                  % (name, page, len(ct), plant, mu, sd, max(nulls),
                     rows[tag]["z"], rows[tag]["excess_best"]), flush=True)
            with open(PATH, "w") as fh:
                json.dump(out, fh, indent=2, sort_keys=True)
                fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
