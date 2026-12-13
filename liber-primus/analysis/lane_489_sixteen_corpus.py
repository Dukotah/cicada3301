"""Lane 489: the corpus read at sixteen, the one length the family still leaves open.

K-INST-102 showed the model likelihood recovers a sixteen-rune plant at the mechanism's three and a half per cent
(hit 1.00) and K-EX-46 was demoted from a wall to a run because of it.  This is the run: every block of two hundred
runes and up - sixteen phases need about that much to have any evidence per phase - searched on the zero-inclusive
likelihood with eight restarts and three sweeps, the path screen shortlisting five candidates a position, and the
highest blocks re-read against shuffles of themselves.

At about six minutes a block this is the most expensive thing in the map's instrument set, so it checkpoints after
every block and carries on from wherever it stopped.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
import lane_417_queue as l417  # noqa: E402
import pscreen  # noqa: E402
from lane_473_path8_corpus import SCREENS  # noqa: E402
from lane_486_long_keys import climb_L  # noqa: E402
from lane_488_sixteen import dp_climb  # noqa: E402

IDX = l384.IDX
PATH = os.path.join(HERE, "lane_489_sixteen_corpus.json")
L = 16
MIN_RUNES = 200


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    rows = out.setdefault("rows", {})
    nulls = out.setdefault("nulls", {})
    QLOG = pscreen.mixture()
    screen = lambda c, k: SCREENS["path8"](c, k, QLOG)
    pages = l384.m277.parse_master()
    mode = sys.argv[1] if len(sys.argv) > 1 else "pages"

    if mode == "pages":
        for page in l417.unsolved():
            tag = "%d" % page
            if tag in rows:
                continue
            ct = np.asarray([IDX[c] for c in pages[page - 1] if c in IDX], dtype=np.int64)
            if len(ct) < MIN_RUNES:
                continue
            val, key = dp_climb(ct, QLOG, screen)
            rows[tag] = dict(page=int(page), len=int(len(ct)), score=round(float(val), 2),
                             per_window=round(float(val) / max(1, len(ct) - 3), 4),
                             key=l384.translit(np.array(key)))
            print("page %-3d len=%3d likelihood %9.2f per window %7.4f  %s"
                  % (page, len(ct), val, rows[tag]["per_window"], rows[tag]["key"]), flush=True)
            with open(PATH, "w") as fh:
                json.dump(out, fh, indent=2, sort_keys=True)
                fh.write("\n")
        return 0

    top = sorted(rows.items(), key=lambda kv: -kv[1]["per_window"])[:5]
    for tag, row in top:
        if tag in nulls:
            continue
        page = row["page"]
        ct = np.asarray([IDX[c] for c in pages[page - 1] if c in IDX], dtype=np.int64)
        vals = []
        for i in range(2):
            sh = ct.copy()
            np.random.default_rng(8900 + 31 * page + i).shuffle(sh)
            vals.append(float(dp_climb(sh, QLOG, screen)[0]) / max(1, len(sh) - 3))
        nulls[tag] = dict(page=int(page), per_window=row["per_window"], null_max=round(max(vals), 4),
                          excess=round(row["per_window"] - max(vals), 4))
        print("nulls page %-3d %7.4f shuffle best %7.4f excess %+7.4f"
              % (page, row["per_window"], max(vals), nulls[tag]["excess"]), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
