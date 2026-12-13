"""Lane 475b: the plant validation lane 475 needs, at the restart count the corpus run uses.

Lane 475 validated its plants with thirty restarts, which is enough at seven and eight runes a page and not
at ten: the ten-rune plant came back on two of ten runes, so the ten-rune corpus rows would have been
unpowered.  At the five hundred twelve restarts the corpus climb actually uses the same plant comes back
whole, so this records the validation that belongs with those rows.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import pscreen  # noqa: E402
from lane_475_path8_lengths import LENGTHS, PATH, cleartext, climb  # noqa: E402
from lane_473_path8_corpus import SCREENS  # noqa: E402
import lane_409_deletions as l409  # noqa: E402

N = 29
RESTARTS = 512


def main():
    out = json.load(open(PATH))
    QLOG = pscreen.mixture()
    score = lambda c, k: SCREENS["path8"](c, k, QLOG)
    pt = cleartext(240)
    plants = out.setdefault("plants", {})
    for L in LENGTHS:
        rng = np.random.default_rng(4750 + L)
        key = rng.integers(0, N, size=L)
        ct = np.asarray(l409.encipher(pt, key, np.random.default_rng(4760 + L), drop_rate=0.10), dtype=np.int64)
        val, guess = climb(ct, score, L, restarts=RESTARTS)
        hit = float(max(np.mean(np.roll(np.asarray(guess), s) == key) for s in range(L)))
        shuffled = ct.copy()
        np.random.default_rng(4755 + L).shuffle(shuffled)
        noise, _ = climb(shuffled, score, L, restarts=RESTARTS)
        plants[str(L)] = dict(len=int(len(ct)), score=round(float(val), 3), hit=round(hit, 3),
                              restarts=RESTARTS, drop_rate=0.10, shuffled=round(float(noise), 3),
                              excess=round(float(val) - float(noise), 3))
        print("plant L=%-3d restarts %d hit %.2f at %.3f, shuffle %.3f, excess %+.3f"
              % (L, RESTARTS, hit, val, noise, float(val) - float(noise)), flush=True)
    json.dump(out, open(PATH, "w"), indent=2, sort_keys=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
