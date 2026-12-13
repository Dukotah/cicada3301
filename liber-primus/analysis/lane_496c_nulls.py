"""Lane 496c: the highest blocks at lengths seven and eight against shuffles of themselves.

Lane 496 read the corpus at seven and eight with the F-aware objective and its highest blocks are the short pages 71,
65, 72 and 67 - exactly the pages whose maxima are inflated by their length (K-INST-76).  The plant's excess over its
own shuffle is +374.28 and +332.27 likelihood units at the two lengths, so this lane gives the three highest blocks at
each length the same treatment: one shuffle, same search, and the difference.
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
from lane_496_fbare_lengths import climb  # noqa: E402

IDX = l384.IDX
PATH = os.path.join(HERE, "lane_496c_nulls.json")


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    src = json.load(open(os.path.join(HERE, "lane_496_fbare_lengths.json")))["rows"]
    QLOG = pscreen.mixture()
    screen = lambda c, k: SCREENS["path8"](c, k, QLOG)
    pages = l384.m277.parse_master()
    for L in (7, 8):
        top = sorted(((v["per_window"], v["page"]) for v in src.values() if v["length"] == L), reverse=True)[:3]
        for per_window, page in top:
            tag = "L%d_%d" % (L, page)
            if tag in out:
                continue
            ct = np.asarray([IDX[c] for c in pages[page - 1] if c in IDX], dtype=np.int64)
            sh = ct.copy()
            np.random.default_rng(9300 + 31 * page + L).shuffle(sh)
            noise = float(climb(sh, L, QLOG, screen)[0])
            out[tag] = dict(length=L, page=int(page), len=int(len(ct)), per_window=per_window,
                            shuffle_per_window=round(noise / max(1, len(sh) - 3), 4),
                            excess=round(per_window - noise / max(1, len(sh) - 3), 4))
            print("L%-2d page %-3d %7.4f shuffle %7.4f excess %+7.4f"
                  % (L, page, per_window, out[tag]["shuffle_per_window"], out[tag]["excess"]), flush=True)
            with open(PATH, "w") as fh:
                json.dump(out, fh, indent=2, sort_keys=True)
                fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
