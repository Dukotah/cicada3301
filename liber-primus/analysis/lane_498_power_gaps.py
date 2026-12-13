"""Lane 498: which of the untested lengths the F-aware search can actually decide.

The repeating-key family is excluded at six (exhaustive), seven, eight, ten, eleven and thirteen, and sixteen is being
read.  That leaves nine, twelve, fourteen and fifteen never tested at all - a gap in a family the map otherwise treats as
closed, and one that has to be filled or named.

Before any of them is run over the corpus, the instrument has to be shown to work there.  The cost of the dynamic
program grows with the cube of the key length and the search's restarts multiply it, so the question is practical: at
which of these lengths does eight restarts and three sweeps recover a planted six-to-fifteen-rune key at the
mechanism's own setting?
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_409_deletions as l409  # noqa: E402
import lane_477_drift_decode as l477  # noqa: E402
import pscreen  # noqa: E402
from lane_473_path8_corpus import SCREENS  # noqa: E402
from lane_477_drift_decode import N  # noqa: E402
from lane_492_fbare import decode_fbare  # noqa: E402
from lane_496_fbare_lengths import climb  # noqa: E402

PATH = os.path.join(HERE, "lane_498_power_gaps.json")
LENGTHS = [9, 12, 14, 15]


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    rows = out.setdefault("rows", {})
    QLOG = pscreen.mixture()
    screen = lambda c, k: SCREENS["path8"](c, k, QLOG)
    pt = l477.cleartext(240)
    for L in LENGTHS:
        tag = "%d" % L
        if tag in rows:
            continue
        rng = np.random.default_rng(4980 + L)
        key = rng.integers(0, N, size=L)
        spots = set(int(x) for x in rng.choice(len(pt), size=int(0.018 * len(pt)), replace=False))
        ct = np.asarray(l409.encipher(pt, key, np.random.default_rng(4990 + L), interrupters=spots,
                                      drop_rate=0.034), dtype=np.int64)
        val, guess = climb(ct, L, QLOG, screen)
        hit = float(max(np.mean(np.roll(np.asarray(guess), s) == key) for s in range(L)))
        rows[tag] = dict(length=L, len=int(len(ct)), score=round(float(val), 2), hit=round(hit, 3))
        print("L=%-2d len=%3d score %9.2f hit %.2f" % (L, len(ct), val, hit), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
