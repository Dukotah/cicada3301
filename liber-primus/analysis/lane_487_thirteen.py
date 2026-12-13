"""Lane 487: the thirteen-rune length, done at the restart count K-INST-99 says it needs.

Lane 486 read thirteen at two hundred fifty-six restarts, where its own plant fails, so its rows say nothing.  A
thousand twenty-four restarts do recover the plant at that length, on 229 runes and again on 453, so the length
is decidable - at about a minute a climb.  This lane pays that: every block of a hundred twenty runes and up at
length thirteen, then the six highest against three shuffles each, which is what turns the row from a bound into
a statement.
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

IDX = l384.IDX
PATH = os.path.join(HERE, "lane_487_thirteen.json")
L = 13
RESTARTS = 1024
SWEEPS = 7


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    rows = out.setdefault("rows", {})
    nulls = out.setdefault("nulls", {})
    QLOG = pscreen.mixture()
    score = lambda c, k: SCREENS["path8"](c, k, QLOG)
    pages = l384.m277.parse_master()
    mode = sys.argv[1] if len(sys.argv) > 1 else "pages"

    if mode == "pages":
        for page in l417.unsolved():
            tag = "%d" % page
            if tag in rows:
                continue
            ct = np.asarray([IDX[c] for c in pages[page - 1] if c in IDX], dtype=np.int64)
            if len(ct) < 120:
                continue
            val, key = climb_L(ct, score, L, restarts=RESTARTS, sweeps=SWEEPS, seed=487)
            rows[tag] = dict(page=int(page), len=int(len(ct)), score=round(float(val), 3),
                             key=l384.translit(np.array(key)))
            print("page %-3d len=%3d %8.3f  %s" % (page, len(ct), val, rows[tag]["key"]), flush=True)
            with open(PATH, "w") as fh:
                json.dump(out, fh, indent=2, sort_keys=True)
                fh.write("\n")
        return 0

    top = sorted(rows.items(), key=lambda kv: -kv[1]["score"])[:6]
    for tag, row in top:
        if tag in nulls:
            continue
        page = row["page"]
        ct = np.asarray([IDX[c] for c in pages[page - 1] if c in IDX], dtype=np.int64)
        vals, ref = [], row["score"]
        for i in range(3):
            sh = ct.copy()
            np.random.default_rng(8700 + 31 * page + i).shuffle(sh)
            vals.append(float(climb_L(sh, score, L, restarts=RESTARTS, sweeps=SWEEPS, seed=487)[0]))
        nulls[tag] = dict(page=int(page), score=ref, null_mean=round(float(np.mean(vals)), 3),
                          null_max=round(max(vals), 3), excess=round(ref - max(vals), 3))
        print("nulls page %-3d %8.3f shuffle best %8.3f excess %+6.3f"
              % (page, ref, max(vals), nulls[tag]["excess"]), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
