"""Lane 441: the eight-window climb over the whole corpus - the deletion test without waiting for the sweep.

The eight-window screen exists because it absorbs dropped runes (K-INST-54), and a campaign that sweeps 29^6 at eight windows
costs twenty minutes a block.  The climb reproduces the four-window sweep's maximum to the digit in a second, so the same trick
should give the eight-window verdict per page in half a minute: a block whose key needs the finer screen would show a larger
excess over its own rune-shuffled control at eight windows than at four.

That comparison is the point.  Every block's four-window excess is already recorded (lane 438); here the same block is climbed at
eight windows beside a control, and the difference of differences is what would mark a page.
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
L = 6
IDX = l384.IDX
WINDOWS = 8
SPANS = ((0, 4), (4, 8))


def score_many(ct, keys, QLOG):
    return cscreen.scores(ct, keys, QLOG, windows=WINDOWS, spans=SPANS)


def climb(ct, QLOG, restarts=1024, sweeps=6, seed=441):
    rng = np.random.default_rng(seed)
    K = rng.integers(0, N, size=(restarts, L)).astype(np.int32)
    sc = score_many(ct, K, QLOG)
    best, best_key = float(sc.max()), K[int(np.argmax(sc))].copy()
    rows = np.repeat(np.arange(restarts), N)
    for _ in range(sweeps):
        for pos in range(L):
            cand = K[rows].copy()
            cand[np.arange(restarts * N), pos] = np.tile(np.arange(N), restarts)
            s = score_many(ct, cand, QLOG).reshape(restarts, N)
            K[:, pos] = np.argmax(s, axis=1)
        s = score_many(ct, K, QLOG)
        i = int(np.argmax(s))
        if float(s[i]) > best:
            best, best_key = float(s[i]), K[i].copy()
    return best, [int(x) for x in best_key]


def unsolved():
    pages = l384.m277.parse_master()
    known = set(l384.CLEARTEXT) | {2, 3, 13, 14}
    return [n for n in range(1, len(pages) + 1) if n not in known and len(pages[n - 1]) >= 40]


def main():
    QLOG = pscreen.mixture()
    pages = l384.m277.parse_master()
    path = os.path.join(HERE, "lane_441_climb_w8.json")
    out = json.load(open(path)) if os.path.exists(path) else {"windows": WINDOWS, "pages": {}}
    base = {}
    four = os.path.join(HERE, "lane_438_climb_corpus.json")
    if os.path.exists(four):
        base = json.load(open(four))["pages"]
    for page in unsolved():
        if str(page) in out["pages"]:
            continue
        ct = np.asarray([IDX[c] for c in pages[page - 1] if c in IDX], dtype=np.int64)
        val, key = climb(ct, QLOG)
        shuffled = np.random.default_rng(3000 + page).permutation(ct)
        ctl, _ = climb(shuffled, QLOG)
        four_ex = float(base[str(page)]["excess"]) if str(page) in base else None
        rec = {"len": int(len(ct)), "climb8": round(val, 3), "control8": round(ctl, 3),
               "excess8": round(val - ctl, 3), "key": l384.translit(np.array(key))[:12],
               "excess4": four_ex, "gain": round((val - ctl) - four_ex, 3) if four_ex is not None else None}
        out["pages"][str(page)] = rec
        print("page %-4s len %-4d w8 %8.3f  ctl %8.3f  excess8 %+6.3f  excess4 %s  gain %s"
              % (page, len(ct), val, ctl, val - ctl,
                 "%+6.3f" % four_ex if four_ex is not None else "  -   ",
                 "%+6.3f" % rec["gain"] if rec["gain"] is not None else "  -   "), flush=True)
        json.dump(out, open(path, "w"), indent=1)
    gains = [r["gain"] for r in out["pages"].values() if r["gain"] is not None]
    if gains:
        g = sorted(gains)
        print("\ngain from eight windows: %+.3f to %+.3f, median %+.3f over %d blocks"
              % (g[0], g[-1], g[len(g) // 2], len(g)), flush=True)
        out["gain_summary"] = {"min": round(g[0], 3), "max": round(g[-1], 3), "median": round(g[len(g) // 2], 3)}
    json.dump(out, open(path, "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
