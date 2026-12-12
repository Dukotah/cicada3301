"""Lane 423: how much fault a page can carry and still be seen - the sweep's power curve.

The sweep's negative on a real page is only as good as its power on a page that *is* English under a six-rune key, and that
power is one number: the planted key's own coarse score, set against the ceiling a full sweep reaches on a real body page.
If the key scores above that ceiling it would have been found; below it, the screen is blind to it.  So the whole power curve
is a table of scores, and no sweep is needed to draw it.

Faults are the ones the map has measured: interrupters (a rune that consumes no key step, 1.8 % of the body per K-COR-83),
deletions (the key runs ahead by one, K-OPEN-10), and the soft re-draw on a plaintext doublet (K-COR-79).  Lengths are a
short block and a long one, since a score over 25-rune windows barely depends on the page's length.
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
import lane_409_deletions as l409  # noqa: E402
import pscreen  # noqa: E402

IDX = l384.IDX
KEY = [3, 7, 11, 17, 23, 5]
SPANS = ((0, 2), (2, 4))


def body_ceiling():
    """the best coarse score any page's full sweep reached - the band a key has to beat to be seen"""
    vals = []
    for path in glob.glob(os.path.join(HERE, "lane_417_page*_shard*.json")):
        try:
            st = json.load(open(path))
        except Exception:
            continue
        if st.get("page") == 999 or not st.get("pool"):
            continue
        vals.append(max(s for _, s in st["pool"]))
    return (max(vals) if vals else None), len(vals)


def spread_positions(n, count, seed):
    rng = np.random.default_rng(seed)
    if count == 0:
        return ()
    return tuple(sorted(rng.choice(np.arange(3, n - 3), size=count, replace=False).tolist()))


def main():
    QLOG = pscreen.mixture()
    pages = l384.m277.parse_master()
    src_short = [IDX[c] for c in pages[8] if c in IDX][:240]
    # a long page: the readable blocks that are English prose throughout, in order, so the windows read English
    joined = []
    for n in (9, 10, 11, 12, 4, 15):
        joined += [IDX[c] for c in pages[n - 1] if c in IDX]
    src_long = joined[:800]
    key = np.array([KEY], dtype=np.int32)
    ceil, npages = body_ceiling()
    print("body ceiling from %d swept pages: %s" % (npages, "%.3f" % ceil if ceil else "none yet"), flush=True)
    out = {"key": KEY, "ceiling": ceil, "pages_swept": npages, "cells": []}
    for tag, src in (("short", src_short), ("long", src_long)):
        if not src:
            continue
        for nint in (0, 2, 4, 8, 12, 16, 20):
            for drop in (0.0, 0.02, 0.05, 0.10):
                for repair in (0.0, 0.02):
                    pos = spread_positions(len(src), nint, 423 + nint)
                    ct = np.asarray(l409.encipher(src, KEY, np.random.default_rng(408), repair=repair,
                                                  interrupters=pos, drop_rate=drop), dtype=np.int64)
                    if len(ct) < 40:
                        continue
                    sc = float(cscreen.scores(ct, key, QLOG, windows=4, spans=SPANS)[0])
                    cell = {"len_tag": tag, "src_len": len(src), "len": int(len(ct)), "interrupters": nint,
                            "density": round(nint / max(1, len(ct)), 4), "drop": drop, "repair": repair,
                            "score": round(sc, 3),
                            "margin_over_ceiling": round(sc - ceil, 3) if ceil is not None else None}
                    out["cells"].append(cell)
                    print("%-5s %3d runes  int %2d (%.3f)  drop %.2f  repair %.2f  score %7.3f  margin %s"
                          % (tag, len(ct), nint, nint / max(1, len(ct)), drop, repair, sc,
                             "%+.3f" % (sc - ceil) if ceil is not None else "-"), flush=True)
    if ceil is not None:
        vis = [c for c in out["cells"] if c["margin_over_ceiling"] > 0]
        out["visible"] = len(vis)
        out["total"] = len(out["cells"])
        print("\nvisible above the body ceiling: %d of %d cells" % (len(vis), len(out["cells"])), flush=True)
    # the window ladder: does reading more, shorter windows buy back what deletions cost?
    ladder = []
    print("\nwindow ladder on the long page - penalty is relative to the same window count without faults", flush=True)
    for drop in (0.0, 0.02, 0.05, 0.10):
        row = {}
        for w in (2, 4, 8, 10):
            ct = np.asarray(l409.encipher(src_long, KEY, np.random.default_rng(408), repair=0.0,
                                          interrupters=(), drop_rate=drop), dtype=np.int64)
            sc = float(cscreen.scores(ct, key, QLOG, windows=w, spans=((0, w // 2), (w // 2, w)))[0])
            row[w] = round(sc, 3)
        base = row[2]
        print("drop %.2f  w2 %8.3f  w4 %8.3f  w8 %8.3f  w10 %8.3f" % (drop, row[2], row[4], row[8], row[10]),
              flush=True)
        ladder.append({"drop": drop, "scores": row})
    out["window_ladder"] = ladder
    json.dump(out, open(os.path.join(HERE, "lane_423_power.json"), "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
