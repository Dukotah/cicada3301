"""Lane 479b: how many restarts a climb on the exact likelihood needs, at the rates that matter.

Lane 479 found the likelihood is the better objective in kind: eight restarts on it recovered the key at five
per cent, where the path screen needed five hundred twelve.  It failed at ten per cent.  So this lane walks the
restart count up at ten and fifteen per cent, to fix the setting a corpus run should use.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import pscreen  # noqa: E402
from lane_473_path8_corpus import SCREENS  # noqa: E402
from lane_477_drift_decode import N, L, cleartext, drift_decode, encipher_with  # noqa: E402
from lane_479_dp_objective import dp_climb  # noqa: E402

PATH = os.path.join(HERE, "lane_479b_restarts.json")
RATES = [0.10, 0.15]
RESTARTS = [8, 16, 32]
SWEEPS = 3


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    rows = out.setdefault("rows", {})
    QLOG = pscreen.mixture()
    screen = lambda c, k: SCREENS["path8"](c, k, QLOG)
    pt = cleartext(240)
    for d in RATES:
        rng = np.random.default_rng(4790 + int(1000 * d))
        key = rng.integers(0, N, size=L)
        n_drop = int(round(d * len(pt)))
        dropped = set(int(x) for x in rng.choice(len(pt), size=n_drop, replace=False)) if n_drop else set()
        ct, expected = encipher_with(pt, key, dropped)
        ct = np.asarray(ct, dtype=np.int64)
        for r in RESTARTS:
            tag = "%.2f_%d" % (d, r)
            if tag in rows:
                continue
            val, guess = dp_climb(ct, QLOG, screen, restarts=r, sweeps=SWEEPS)
            hit = float(max(np.mean(np.roll(np.asarray(guess), s) == key) for s in range(L)))
            text = drift_decode(ct, guess, QLOG)[0]
            rows[tag] = dict(drop_rate=d, restarts=r, dp=round(float(val), 2), key_hit=round(hit, 3),
                             read=round(float(np.mean(text == expected)), 3))
            print("%.2f restarts %2d: likelihood %.2f key hit %.2f read %.3f"
                  % (d, r, val, hit, rows[tag]["read"]), flush=True)
            with open(PATH, "w") as fh:
                json.dump(out, fh, indent=2, sort_keys=True)
                fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
