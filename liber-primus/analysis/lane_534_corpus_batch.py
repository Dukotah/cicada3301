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


def mode_nulls(out, L, restarts, pages, shuffles=3):
    """The only honest null for a search: the same search on shuffles of the block (K-INST-114).

    Run for the blocks that cleared the pre-registered bar (K-INST-165), because a bare score above the bar is a claim
    about the book only if the same search does worse on the block's own shuffle."""
    nulls = out.setdefault("nulls", {})
    rows = out.get("rows", {})
    QLOG = pscreen.mixture()
    master = l384.m277.parse_master()
    for page in pages:
        tag = "L%d_%d" % (L, page)
        if tag in nulls:
            continue
        ct = np.asarray([IDX[c] for c in master[page - 1] if c in IDX], dtype=np.int64)
        real = rows.get(tag, {}).get("per_window")
        vals = []
        for i in range(shuffles):
            sh = ct.copy()
            np.random.default_rng(8900 + 31 * page + i).shuffle(sh)
            vals.append(l533.climb_batch(sh, L, QLOG, restarts=restarts, seed=5031 + page + i)[0]
                        / max(1, len(sh) - 3))
        nulls[tag] = dict(page=int(page), length=L, restarts=restarts, per_window=real,
                          null_best=round(max(vals), 4), null_all=[round(v, 4) for v in vals],
                          excess=round(real - max(vals), 4) if real is not None else None)
        print("nulls %s page %-3d real %8.4f shuffle best %8.4f excess %+7.4f"
              % (tag, page, real if real is not None else float('nan'), max(vals),
                 nulls[tag]["excess"] if nulls[tag]["excess"] is not None else float('nan')), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    return 0


def mode_ladder(out, page, lengths, restarts, shuffles=2):
    """Does the rise of the score with key length belong to the block or to the fit?

    The corpus medians rise at every step from ten to fifteen (-13.28 to -13.13).  A longer key has more parameters, so
    the maximum of a search over noise rises with it too; the control is the same ladder on shuffles of the same block.
    If the shuffles rise by the same amount, the trend is the parameter count and the fixed bar gets easier with length.
    """
    rows = out.setdefault("ladder", {})
    QLOG = pscreen.mixture()
    master = l384.m277.parse_master()
    ct = np.asarray([IDX[c] for c in master[page - 1] if c in IDX], dtype=np.int64)
    for L in lengths:
        tag = "p%d_L%d@%d" % (page, L, restarts)
        if tag in rows:
            continue
        real = l533.climb_batch(ct, L, QLOG, restarts=restarts, seed=5030 + page + 97 * L)[0] / max(1, len(ct) - 3)
        shuf = []
        for i in range(shuffles):
            sh = ct.copy()
            np.random.default_rng(8900 + 31 * page + i).shuffle(sh)
            shuf.append(l533.climb_batch(sh, L, QLOG, restarts=restarts, seed=5031 + page + i)[0] / max(1, len(sh) - 3))
        rows[tag] = dict(page=int(page), length=L, restarts=restarts, per_window=round(real, 4),
                         shuffle_best=round(max(shuf), 4), shuffle_all=[round(v, 4) for v in shuf],
                         excess=round(real - max(shuf), 4))
        print("page %-2d L=%-2d real %8.4f shuffle best %8.4f excess %+7.4f"
              % (page, L, real, max(shuf), rows[tag]["excess"]), flush=True)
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
    if len(sys.argv) > 1 and sys.argv[1] == "nulls":
        return mode_nulls(out, int(sys.argv[2]), int(sys.argv[3]),
                          [int(x) for x in sys.argv[4].split(",")])
    if len(sys.argv) > 1 and sys.argv[1] == "ladder":
        return mode_ladder(out, int(sys.argv[2]), [int(x) for x in sys.argv[3].split(",")], int(sys.argv[4]))
    raise SystemExit("usage: lane_534_corpus_batch.py pages 17,18 [restarts] | nulls L restarts pages | "
                     "ladder page 10,11,.. restarts")


if __name__ == "__main__":
    raise SystemExit(main())
