"""Lane 488: can the model likelihood decide length sixteen, where the screen cannot?

K-INST-99 left length sixteen as the one row the path screen cannot reach: its plant stays at hit 0.12 on 226 and
again on 459 runes at a thousand restarts.  The likelihood objective is a different instrument - it scores the
whole page as one model rather than eight windows - and it recovered a ten-rune key with eight restarts where the
screen needed five hundred twelve (K-INST-94).  So the same question is put to it: a sixteen-rune plant at five
per cent of runes dropped, coordinate ascent on the zero-inclusive likelihood, eight restarts.

If the plant comes back, the corpus can be read at sixteen and K-EX-46 closes; if it does not, the bound on the
instrument is the honest end of the repeating-key family.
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
from lane_477_drift_decode import N  # noqa: E402
from lane_486_long_keys import cleartext  # noqa: E402
from lane_482_zero_step import drift_steps  # noqa: E402

PATH = os.path.join(HERE, "lane_488_sixteen.json")
L = 16
STEPS = (0, 1, 2)
RESTARTS = 8
SWEEPS = 3
SHORTLIST = 5


def dp_climb(ct, QLOG, screen, restarts=RESTARTS, sweeps=SWEEPS, seed=488):
    rng = np.random.default_rng(seed)
    best, best_key = -np.inf, None
    for _ in range(restarts):
        k = rng.integers(0, N, size=L).astype(np.int32)
        cur = float(drift_steps(ct, [int(x) for x in k], QLOG, STEPS)[1])
        for _s in range(sweeps):
            for pos in range(L):
                cand = np.repeat(k[None, :], N, axis=0)
                cand[:, pos] = np.arange(N)
                sc = screen(ct, cand.astype(np.int32))
                for j in np.argsort(-sc)[:SHORTLIST]:
                    val = float(drift_steps(ct, [int(x) for x in cand[j]], QLOG, STEPS)[1])
                    if val > cur:
                        cur, k = val, cand[j].copy()
        if cur > best:
            best, best_key = cur, k.copy()
    return best, [int(x) for x in best_key]


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    QLOG = pscreen.mixture()
    screen = lambda c, k: SCREENS["path8"](c, k, QLOG)
    for rate in (0.05, 0.034):
        tag = "%.3f" % rate
        if tag in out:
            continue
        pt = cleartext(240)
        rng = np.random.default_rng(4860 + L)
        key = rng.integers(0, N, size=L)
        ct = np.asarray(l409.encipher(pt, key, np.random.default_rng(4870 + L), drop_rate=rate), dtype=np.int64)
        val, guess = dp_climb(ct, QLOG, screen)
        hit = float(max(np.mean(np.roll(np.asarray(guess), s) == key) for s in range(L)))
        out[tag] = dict(drop_rate=rate, len=int(len(ct)), score=round(float(val), 2), hit=round(hit, 3),
                        restarts=RESTARTS, sweeps=SWEEPS)
        print("rate %.3f len=%3d likelihood %.2f hit %.2f" % (rate, len(ct), val, hit), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
