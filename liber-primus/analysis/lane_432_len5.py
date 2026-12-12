"""Lane 432: five-rune keys, exhausted - the one short length the sweep does not cover.

The campaign sweeps 29^6 keys a block.  A five-rune key is not inside that space, and K-INST-23 excluded it only rigidly, with
a screen that assumes the phase never moves.  Twenty-nine to the fifth is twenty and a half million keys, seventeen seconds a
block at full speed, so the whole corpus costs minutes: there is no reason to leave length five on a rigid instrument.

Each block's best five-rune key is reported beside the best six-rune key the campaign found, and beside the key the book
states on the page it states it on - so the number is read on a scale that already has both ends.
"""
import glob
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

N = 29
L = 5
TOTAL = N ** L
CHUNK = 2_000_000
SPANS = ((0, 2), (2, 4))
IDX = l384.IDX


def unsolved():
    pages = l384.m277.parse_master()
    known = set(l384.CLEARTEXT) | {2, 3, 13, 14}
    return [n for n in range(1, len(pages) + 1) if n not in known and len(pages[n - 1]) >= 40]


def keys_of(idx):
    return np.stack(np.unravel_index(idx, (N,) * L), axis=1).astype(np.int32)


def main():
    QLOG = pscreen.mixture()
    pages = l384.m277.parse_master()
    path = os.path.join(HERE, "lane_432_len5.json")
    out = json.load(open(path)) if os.path.exists(path) else {"L": L, "pages": {}}
    for page in unsolved():
        if str(page) in out["pages"] and out["pages"][str(page)].get("complete"):
            continue
        ct = np.asarray([IDX[c] for c in pages[page - 1] if c in IDX], dtype=np.int64)
        best = (-1e18, -1)
        for start in range(0, TOTAL, CHUNK):
            idx = np.arange(start, min(start + CHUNK, TOTAL), dtype=np.int64)
            sc = cscreen.scores(ct, keys_of(idx), QLOG, windows=4, spans=SPANS)
            j = int(np.argmax(sc))
            if float(sc[j]) > best[0]:
                best = (float(sc[j]), int(idx[j]))
        # the six-rune number for the same page, if the campaign has it
        six = None
        st = os.path.join(HERE, "lane_417_page%d_shard0.json" % page)
        if os.path.exists(st):
            try:
                six = max(s for _, s in json.load(open(st))["pool"])
            except Exception:
                six = None
        rec = {"len": int(len(ct)), "best5": round(best[0], 3),
               "key5": l384.translit(np.array(np.unravel_index(best[1], (N,) * L))),
               "best6": round(six, 3) if six is not None else None, "complete": True}
        out["pages"][str(page)] = rec
        print("page %-4s len %-4d best 5-rune %8.3f (%s)   best 6-rune %s   %s"
              % (page, len(ct), best[0], rec["key5"],
                 "%8.3f" % six if six is not None else "    -   ",
                 "%+.3f" % (best[0] - six) if six is not None else ""), flush=True)
        json.dump(out, open(path, "w"), indent=1)
    vals = [r["best5"] for r in out["pages"].values() if r.get("complete")]
    if vals:
        print("\nfive-rune maxima over %d blocks: %.3f to %.3f" % (len(vals), min(vals), max(vals)), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
