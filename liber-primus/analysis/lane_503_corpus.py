"""Lane 503 corpus mode: read the lengths the cheaper search made decidable, and their shuffle nulls.

Lane 498's ladder left twelve, fourteen and fifteen undecided: at eight restarts the plant came back with hits of 0.33,
0.14 and 0.40, so a null at those lengths said nothing about the book (K-INST-112, K-EX-47).  The cheap search in lane
503 - exact key updates under a held alignment, alternating with the exact dynamic program - recovers the plant whole
at twelve (256 restarts, 44 s), at fourteen (256 restarts, 57 s) and at fifteen (1024 restarts, 274 s), so all three can
be read now (K-INST-119).

Every unsolved block, checkpointed per block, and then the top blocks against shuffles of themselves searched the same
way - the only honest null for a search (K-INST-114).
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
from lane_503_em_climb import climb_em  # noqa: E402

PATH = os.environ.get("LP_CORPUS_PATH") or os.path.join(HERE, "lane_503_corpus.json")
IDX = l384.IDX
RESTARTS = 256
NEGATE = os.environ.get("LP_NEGATE") == "1"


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
            if NEGATE:
                # Beaufort: c = k - p decodes as p = k - c, which is the same additive search on the negated ciphertext
                ct = (-ct) % 29
            if len(ct) < L + 40:
                continue
            t0 = time.time()
            val, key = climb_em(ct, L, QLOG, restarts=restarts, seed=5030 + page + 97 * L)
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


def mode_nulls(out, L, restarts, top=5, shuffles=2):
    """The only honest null for a search: the same search on a shuffle of the block (K-INST-114)."""
    nulls = out.setdefault("nulls", {})
    rows = out.setdefault("rows", {})
    QLOG = pscreen.mixture()
    pages = l384.m277.parse_master()
    mine = sorted([(v["per_window"], v["page"]) for v in rows.values() if v["length"] == L], reverse=True)[:top]
    for per_window, page in mine:
        tag = "L%d_%d" % (L, page)
        if tag in nulls:
            continue
        ct = np.asarray([IDX[c] for c in pages[page - 1] if c in IDX], dtype=np.int64)
        vals = []
        for i in range(shuffles):
            sh = ct.copy()
            np.random.default_rng(8900 + 31 * page + i).shuffle(sh)
            vals.append(climb_em(sh, L, QLOG, restarts=restarts, seed=5031 + page + i)[0] / max(1, len(sh) - 3))
        nulls[tag] = dict(page=int(page), per_window=per_window, null_max=round(max(vals), 4),
                          excess=round(per_window - max(vals), 4))
        print("nulls L%d page %-3d %8.4f shuffle best %8.4f excess %+7.4f"
              % (L, page, per_window, max(vals), nulls[tag]["excess"]), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    return 0


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    mode = sys.argv[1] if len(sys.argv) > 1 else "12,14"
    if mode == "nulls":
        return mode_nulls(out, int(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else RESTARTS)
    lengths = [int(x) for x in mode.split(",")]
    restarts = int(sys.argv[2]) if len(sys.argv) > 2 else RESTARTS
    return mode_pages(out, lengths, restarts)


if __name__ == "__main__":
    sys.exit(main())
