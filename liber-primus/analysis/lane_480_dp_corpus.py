"""Lane 480: the corpus searched with the exact likelihood instead of a screen.

Lane 479 settled that the body's own model likelihood - additive key plus phase steps, quadgram order, exact
Viterbi - is the better objective: a climb on it recovers a planted six-rune key with eight restarts at ten and
at fifteen per cent of runes dropped, where the eight-window path screen needs five hundred twelve.  Every
corpus negative on the map so far was read with a screen.

So every block is searched with the likelihood, the screen only shortlisting five candidates a position, and the
per-window likelihood recorded so blocks of different lengths can be compared.  The null is the same search on
a shuffle of the block, run for the highest blocks.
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
from lane_477_drift_decode import N, L, drift_decode  # noqa: E402
from lane_479_dp_objective import dp_climb  # noqa: E402

IDX = l384.IDX
PATH = os.path.join(HERE, "lane_480_dp_corpus.json")
RESTARTS = 8
SWEEPS = 3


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
            if len(ct) < 40:
                continue
            val, key = dp_climb(ct, QLOG, screen, restarts=RESTARTS, sweeps=SWEEPS)
            text, sc, jumps = drift_decode(ct, key, QLOG)
            rows[tag] = dict(page=int(page), len=int(len(ct)), dp=round(float(sc), 2),
                             per_window=round(float(sc) / max(1, len(ct) - 3), 4), jumps=jumps,
                             key=l384.translit(np.array(key)), text=l384.translit(text))
            print("page %-3d len=%3d likelihood %9.2f per window %7.4f jumps %2d  %s"
                  % (page, len(ct), sc, rows[tag]["per_window"], jumps, rows[tag]["key"]), flush=True)
            with open(PATH, "w") as fh:
                json.dump(out, fh, indent=2, sort_keys=True)
                fh.write("\n")
    else:
        top = sorted(rows.items(), key=lambda kv: -kv[1]["per_window"])[:6]
        for tag, row in top:
            if tag in nulls:
                continue
            page = row["page"]
            ct = np.asarray([IDX[c] for c in pages[page - 1] if c in IDX], dtype=np.int64)
            vals = []
            for i in range(3):
                sh = ct.copy()
                np.random.default_rng(8100 + 31 * page + i).shuffle(sh)
                _v, k = dp_climb(sh, QLOG, screen, restarts=RESTARTS, sweeps=SWEEPS)
                vals.append(float(drift_decode(sh, k, QLOG)[1]) / max(1, len(sh) - 3))
            nulls[tag] = dict(page=int(page), per_window=row["per_window"],
                              null_mean=round(float(np.mean(vals)), 4),
                              null_max=round(float(max(vals)), 4),
                              excess=round(float(row["per_window"] - max(vals)), 4))
            print("nulls page %-3d %7.4f vs shuffle best %7.4f -> excess %+7.4f"
                  % (page, row["per_window"], max(vals), nulls[tag]["excess"]), flush=True)
            with open(PATH, "w") as fh:
                json.dump(out, fh, indent=2, sort_keys=True)
                fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
