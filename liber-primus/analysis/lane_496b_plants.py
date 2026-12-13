"""Lane 496b: the F-aware search has to find a planted key of seven and eight runes before its corpus rows mean anything.

Lane 496 reads the corpus at lengths seven and eight with the complete mechanism.  The instrument's power at those
lengths has only been measured for the *screen* (K-INST-90), and a negative from an objective is only worth recording
if the same objective recovers a plant at the same setting.  So: a fixture at the mechanism's own setting - bare-F
interrupters at one and a half per cent plus three and a half per cent dropped - with a key of seven and of eight
runes, the same eight restarts and three sweeps, against a shuffle of the same ciphertext.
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
from lane_492_fbare import decode_fbare  # noqa: E402
from lane_496_fbare_lengths import climb  # noqa: E402

N = 29
PATH = os.path.join(HERE, "lane_496b_plants.json")
LENGTHS = [7, 8]


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    QLOG = pscreen.mixture()
    screen = lambda c, k: SCREENS["path8"](c, k, QLOG)
    pt = l477.cleartext(240)
    for L in LENGTHS:
        tag = "%d" % L
        if tag in out:
            continue
        rng = np.random.default_rng(4960 + L)
        key = rng.integers(0, N, size=L)
        spots = set(int(x) for x in rng.choice(len(pt), size=int(0.018 * len(pt)), replace=False))
        ct = np.asarray(l409.encipher(pt, key, np.random.default_rng(4970 + L), interrupters=spots,
                                      drop_rate=0.034), dtype=np.int64)
        val, guess = climb(ct, L, QLOG, screen)
        hit = float(max(np.mean(np.roll(np.asarray(guess), s) == key) for s in range(L)))
        sh = ct.copy()
        np.random.default_rng(4980 + L).shuffle(sh)
        noise = float(climb(sh, L, QLOG, screen)[0])
        out[tag] = dict(length=L, len=int(len(ct)), score=round(float(val), 2), shuffled=round(noise, 2),
                        excess=round(float(val) - noise, 2), hit=round(hit, 3))
        print("L=%-2d len=%3d score %9.2f shuffle %9.2f excess %+8.2f hit %.2f"
              % (L, len(ct), val, noise, float(val) - noise, hit), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
