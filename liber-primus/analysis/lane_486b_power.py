"""Lane 486b: can the path screen be powered past length eleven at all?

Lane 486's plants came back at length eleven (hit 1.00, excess +1.91 at five per cent of runes dropped) and not
at thirteen or sixteen (hit 0.23 and 0.25, excess -0.26 and -0.01) with two hundred fifty-six restarts.  Before
those lengths are written down as negative, the question is whether the instrument can be powered there at all:
a coordinate ascent over a thirteen-rune key has thirteen positions to get right on about twenty runes a phase,
and if more restarts and sweeps do not find the plant, the honest record is a bound on the instrument, not a
statement about the book.

So the same plant at the same drop rate with four times the restarts and one more sweep, at thirteen and sixteen,
plus a longer cleartext source for thirteen so the lack is not simply runes per phase.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
import lane_409_deletions as l409  # noqa: E402
import pscreen  # noqa: E402
from lane_473_path8_corpus import SCREENS  # noqa: E402
from lane_486_long_keys import climb_L  # noqa: E402

N = 29
IDX = l384.IDX
PATH = os.path.join(HERE, "lane_486b_power.json")
LENGTHS = [13, 16]
CONFIGS = [dict(restarts=1024, sweeps=7, runes=240), dict(restarts=1024, sweeps=7, runes=480)]
CLEARTEXT_PAGES = [4, 9, 10, 11, 12, 15, 73]


def cleartext(n):
    pages = l384.m277.parse_master()
    out = []
    for pi in CLEARTEXT_PAGES:
        out.extend([IDX[c] for c in pages[pi - 1] if c in IDX])
        if len(out) >= n:
            break
    return np.asarray(out[:n], dtype=np.int64)


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    rows = out.setdefault("rows", {})
    QLOG = pscreen.mixture()
    score = lambda c, k: SCREENS["path8"](c, k, QLOG)
    for L in LENGTHS:
        for cfg in CONFIGS:
            tag = "L%d_%d_%d" % (L, cfg["restarts"], cfg["runes"])
            if tag in rows:
                continue
            pt = cleartext(cfg["runes"])
            rng = np.random.default_rng(4860 + L)
            key = rng.integers(0, N, size=L)
            ct = np.asarray(l409.encipher(pt, key, np.random.default_rng(4870 + L), drop_rate=0.05), dtype=np.int64)
            val, guess = climb_L(ct, score, L, restarts=cfg["restarts"], sweeps=cfg["sweeps"])
            hit = float(max(np.mean(np.roll(np.asarray(guess), s) == key) for s in range(L)))
            rows[tag] = dict(length=L, restarts=cfg["restarts"], sweeps=cfg["sweeps"], runes=int(len(ct)),
                             score=round(float(val), 3), hit=round(hit, 3))
            print("%-14s runes=%3d score %.3f hit %.2f" % (tag, len(ct), val, hit), flush=True)
            with open(PATH, "w") as fh:
                json.dump(out, fh, indent=2, sort_keys=True)
                fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
