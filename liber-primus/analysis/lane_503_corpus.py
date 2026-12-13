"""Lane 503 corpus mode: read the two lengths the cheaper search made decidable.

Lane 498's ladder left twelve, fourteen and fifteen undecided: at eight restarts the plant came back with hits of 0.33,
0.14 and 0.40, so a null at those lengths said nothing about the book (K-INST-112, K-EX-47).  The cheap search in this
lane - exact key updates under a held alignment, alternating with the exact dynamic program - recovers the plant whole
at twelve (44 s) and at fourteen (57 s) with two hundred fifty-six restarts, so those two lengths can be read now.
Fifteen still fails at that budget, so it stays open as a question about the search.

This is the reading.  Every unsolved block, both lengths, checkpointed per block exactly as lane 489 and 499 do it.
"""
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
import lane_417_queue as l417  # noqa: E402
import pscreen  # noqa: E402
from lane_492_fbare import N  # noqa: E402

sys.path.insert(0, HERE)
from lane_503_em_climb import climb_em  # noqa: E402

PATH = os.path.join(HERE, "lane_503_corpus.json")
IDX = l384.IDX
RESTARTS = 256


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    rows = out.setdefault("rows", {})
    QLOG = pscreen.mixture()
    pages = l384.m277.parse_master()
    lengths = [int(x) for x in (sys.argv[1] if len(sys.argv) > 1 else "12,14").split(",")]
    restarts = int(sys.argv[2]) if len(sys.argv) > 2 else RESTARTS
    for L in lengths:
        for page in l417.unsolved():
            tag = "L%d_%d" % (L, page)
            if tag in rows:
                continue
            ct = np.asarray([IDX[c] for c in pages[page - 1] if c in IDX], dtype=np.int64)
            if len(ct) < L + 40:
                continue
            t0 = time.time()
            val, key = climb_em(ct, L, QLOG, restarts=restarts, seed=5030 + page + 97 * L)
            rows[tag] = dict(page=int(page), length=L, len=int(len(ct)), score=round(float(val), 2),
                             per_window=round(float(val) / max(1, len(ct) - 3), 4),
                             key=l384.translit(np.array(key)), seconds=round(time.time() - t0, 1))
            print("%s page %2d len=%3d %9.2f per window %8.4f  %s"
                  % (tag, page, len(ct), val, rows[tag]["per_window"], rows[tag]["key"]), flush=True)
            with open(PATH, "w") as fh:
                json.dump(out, fh, indent=2, sort_keys=True)
                fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
