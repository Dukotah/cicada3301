"""Lane 438: the whole corpus at six runes in minutes, by climb, with its own control.

The exhaustive sweep costs eight minutes a block; the climb of lane 437 reproduces its maximum to the digit on every block tried,
in about a second, and where it fails it fails low - page 22 came back 0.13 short, never long.  A screen that under-reports and
never over-reports is exactly what a negative wants, so the climb is run over every unsolved block, each beside a control made
by shuffling its own runes, and the sweep's own maximum is quoted where the sweep has reached the page.

What the control buys: the excess of a page's climb over its shuffled copy.  A page that carries a key should exceed its control
by several units; a page that does not exceeds it by nothing more than the scatter the climb itself produces.
"""
import glob
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
import lane_437_climb as l437  # noqa: E402
import pscreen  # noqa: E402

N = 29
IDX = l384.IDX
L = 6


def unsolved():
    pages = l384.m277.parse_master()
    known = set(l384.CLEARTEXT) | {2, 3, 13, 14}
    return [n for n in range(1, len(pages) + 1) if n not in known and len(pages[n - 1]) >= 40]


def sweep_max(page):
    path = os.path.join(HERE, "lane_417_page%d_shard0.json" % page)
    if not os.path.exists(path):
        return None
    try:
        st = json.load(open(path))
        return round(max(s for _, s in st["pool"]), 3) if st.get("pool") else None
    except Exception:
        return None


def main():
    QLOG = pscreen.mixture()
    pages = l384.m277.parse_master()
    path = os.path.join(HERE, "lane_438_climb_corpus.json")
    out = json.load(open(path)) if os.path.exists(path) else {"L": L, "pages": {}}
    for page in unsolved():
        if str(page) in out["pages"]:
            continue
        ct = np.asarray([IDX[c] for c in pages[page - 1] if c in IDX], dtype=np.int64)
        val, key = l437.climb(ct, L, QLOG)
        shuffled = ct.copy()
        np.random.default_rng(2000 + page).shuffle(shuffled)
        ctl, _ = l437.climb(shuffled, L, QLOG)
        rec = {"len": int(len(ct)), "climb": round(val, 3), "key": l384.translit(np.array(key))[:12],
               "shuffled": round(ctl, 3), "excess": round(val - ctl, 3), "sweep_max": sweep_max(page)}
        out["pages"][str(page)] = rec
        print("page %-4s len %-4d climb %8.3f  control %8.3f  excess %+6.3f  sweep %s"
              % (page, len(ct), val, ctl, val - ctl,
                 "%8.3f" % rec["sweep_max"] if rec["sweep_max"] is not None else "   -    "), flush=True)
        json.dump(out, open(path, "w"), indent=1)
    ex = [r["excess"] for r in out["pages"].values()]
    both = [(r["climb"], r["sweep_max"]) for r in out["pages"].values() if r["sweep_max"] is not None]
    print("\npages %d  climb %.3f to %.3f  excess %+.3f to %+.3f" % (len(ex), min(r["climb"] for r in out["pages"].values()),
                                                                    max(r["climb"] for r in out["pages"].values()),
                                                                    min(ex), max(ex)), flush=True)
    if both:
        diffs = [c - s for c, s in both]
        print("climb against the sweep on %d pages: max difference %+.3f, worst %+.3f"
              % (len(both), max(diffs), min(diffs)), flush=True)
        out["agreement"] = {"n": len(both), "max_diff": round(max(diffs), 3), "min_diff": round(min(diffs), 3)}
    json.dump(out, open(path, "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
