"""Lane 534: read the corpus at the lengths the batched climb has just made reachable.

The reach ladder stopped at sixteen for a reason of cost, not of reach: sixteen needed 1024 restarts at 17.4 minutes a
block (K-INST-161, K-INST-162), seventeen was measured on plants only, and eighteen was recorded as failing outright at
64 restarts.  Lane 533 made the restart cheap without changing the search - the batched climb returns the same key as
climb_em from the same starts, and reproduces the recorded sixteen result to the digit (hit 1.00, -2733.07) in 89 s
instead of 1042.9 s - so seventeen and eighteen stop being lengths that cost too much and become lengths that were simply
never read.

This driver is lane 503's corpus pass with one substitution: the climb.  Nothing else changes, so the rows stay
comparable with the block-by-block table the campaign has been reading all along.
"""
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import pscreen  # noqa: E402
import lane_384_phrase_keys as l384  # noqa: E402
import lane_417_queue as l417  # noqa: E402
import lane_533_sparse_align as l533  # noqa: E402

IDX = l384.IDX
PATH = os.environ.get("LP_CORPUS_PATH") or os.path.join(HERE, "lane_534_corpus_batch.json")
RESTARTS = int(os.environ.get("LP_RESTARTS") or 1024)


def mode_pages(out, lengths, restarts):
    rows = out.setdefault("rows", {})
    QLOG = pscreen.mixture()
    pages = l384.m277.parse_master()
    for L in lengths:
        for page in l417.unsolved():
            tag = "L%d_%d" % (L, page)
            if tag in rows:
                continue
            ct = np.asarray([IDX[c] for c in pages[page - 1] if c in IDX], dtype=np.int64)
            if len(ct) < L + 40:
                continue
            t0 = time.time()
            val, key = l533.climb_batch(ct, L, QLOG, restarts=restarts, seed=5030 + page + 97 * L)
            rows[tag] = dict(page=int(page), length=L, len=int(len(ct)), score=round(float(val), 2),
                             per_window=round(float(val) / max(1, len(ct) - 3), 4),
                             key=l384.translit(np.array(key)), restarts=restarts,
                             seconds=round(time.time() - t0, 1))
            print("%s page %2d len=%3d %9.2f per window %8.4f  %s"
                  % (tag, page, len(ct), val, rows[tag]["per_window"], rows[tag]["key"]), flush=True)
            with open(PATH, "w") as fh:
                json.dump(out, fh, indent=2, sort_keys=True)
                fh.write("\n")
    return 0


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    if len(sys.argv) > 1 and sys.argv[1] == "pages":
        lengths = [int(x) for x in sys.argv[2].split(",")]
        restarts = int(sys.argv[3]) if len(sys.argv) > 3 else RESTARTS
        return mode_pages(out, lengths, restarts)
    raise SystemExit("usage: lane_534_corpus_batch.py pages 17,18 [restarts]")


if __name__ == "__main__":
    raise SystemExit(main())
