"""Lane 487b: the thirteen-rune plant's own excess at the restart count lane 487 used.

Lane 487 read thirteen at a thousand twenty-four restarts and its nulls come out between -0.45 and +0.39.  For
those numbers to mean anything the plant has to show what a real thirteen-rune key looks like under the identical
setting: same source, same drop rate, same restarts and sweeps, against a shuffle of its own ciphertext.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_409_deletions as l409  # noqa: E402
import pscreen  # noqa: E402
from lane_473_path8_corpus import SCREENS  # noqa: E402
from lane_486_long_keys import climb_L, cleartext  # noqa: E402

N = 29
PATH = os.path.join(HERE, "lane_487b_plant.json")
L = 13
RESTARTS = 1024
SWEEPS = 7


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    QLOG = pscreen.mixture()
    score = lambda c, k: SCREENS["path8"](c, k, QLOG)
    for rate in (0.0, 0.034, 0.05):
        tag = "%.3f" % rate
        if tag in out:
            continue
        pt = cleartext(240)
        rng = np.random.default_rng(4860 + L)
        key = rng.integers(0, N, size=L)
        ct = np.asarray(l409.encipher(pt, key, np.random.default_rng(4870 + L), drop_rate=rate), dtype=np.int64)
        val, guess = climb_L(ct, score, L, restarts=RESTARTS, sweeps=SWEEPS, seed=487)
        hit = float(max(np.mean(np.roll(np.asarray(guess), s) == key) for s in range(L)))
        sh = ct.copy()
        np.random.default_rng(4880 + L).shuffle(sh)
        noise = float(climb_L(sh, score, L, restarts=RESTARTS, sweeps=SWEEPS, seed=487)[0])
        out[tag] = dict(drop_rate=rate, len=int(len(ct)), score=round(float(val), 3), hit=round(hit, 3),
                        shuffled=round(noise, 3), excess=round(float(val) - noise, 3))
        print("rate %.3f len=%3d score %.3f hit %.2f shuffle %.3f excess %+.3f"
              % (rate, len(ct), val, hit, noise, float(val) - noise), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
