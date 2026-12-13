"""Lane 499: the corpus at the lengths the F-aware search can decide.

Lane 498 measured which of the untested lengths the instrument reaches: nine comes back whole at eight restarts, twelve
and fourteen do not.  So nine is read here over the corpus, and the others are carried as bounds until a setting is
found that recovers them.

Nine matters because the family is otherwise excluded at six, seven, eight, ten, eleven and thirteen - a gap at a
length a person might plausibly choose is exactly the kind of thing that should not be left standing in a map that
calls the family closed.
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
from lane_477_drift_decode import N  # noqa: E402
from lane_492_fbare import decode_fbare  # noqa: E402
from lane_496_fbare_lengths import climb  # noqa: E402

IDX = l384.IDX
PATH = os.path.join(HERE, "lane_499_gaps_corpus.json")
LENGTHS = [9]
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
        for L in LENGTHS:
            for page in l417.unsolved():
                tag = "L%d_%d" % (L, page)
                if tag in rows:
                    continue
                ct = np.asarray([IDX[c] for c in pages[page - 1] if c in IDX], dtype=np.int64)
                if len(ct) < 40:
                    continue
                val, key = climb(ct, L, QLOG, screen)
                rows[tag] = dict(length=L, page=int(page), len=int(len(ct)), score=round(float(val), 2),
                                 per_window=round(float(val) / max(1, len(ct) - 3), 4),
                                 key=l384.translit(np.array(key)))
                print("L%-2d page %-3d len=%3d %9.2f per window %7.4f  %s"
                      % (L, page, len(ct), val, rows[tag]["per_window"], rows[tag]["key"]), flush=True)
                with open(PATH, "w") as fh:
                    json.dump(out, fh, indent=2, sort_keys=True)
                    fh.write("\n")
        return 0

    top = sorted(rows.items(), key=lambda kv: -kv[1]["per_window"])[:4]
    for tag, row in top:
        if tag in nulls:
            continue
        page = row["page"]
        ct = np.asarray([IDX[c] for c in pages[page - 1] if c in IDX], dtype=np.int64)
        sh = ct.copy()
        np.random.default_rng(9500 + 31 * page).shuffle(sh)
        noise = float(climb(sh, row["length"], QLOG, screen)[0])
        nulls[tag] = dict(page=int(page), per_window=row["per_window"],
                          shuffle_per_window=round(noise / max(1, len(sh) - 3), 4),
                          excess=round(row["per_window"] - noise / max(1, len(sh) - 3), 4))
        print("nulls page %-3d %7.4f shuffle %7.4f excess %+7.4f"
              % (page, row["per_window"], nulls[tag]["shuffle_per_window"], nulls[tag]["excess"]), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
