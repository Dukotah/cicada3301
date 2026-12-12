"""Lane 471: how far a planted key rises above the noise, as a function of how many runes were dropped.

Lane 470 audited the lead instrument end to end and found the reading survives deletions while the key
identity does not.  What it also showed, and what matters more, is that the *screen score* a plant
reaches falls steeply with the drop rate: -13.36 clean, -16.22 at ten per cent, -19.50 at fifteen.  The
sweep's negatives are a score comparison, and the noise maximum on the real pages sits near -19.3 to
-20.1 (lane 437's calibration, and the running campaign's own maxima).  So if the body carries fifteen
per cent deletions, a real key would sit within a few tenths of the noise maximum and the sweep would
be looking for something it cannot see.

So: for a ladder of drop rates, build a fixture from the cleartext pages with a random six-rune key,
score the true key (the ceiling this screen can give), climb it (what the sweep does), and climb the
shuffled ciphertext (the noise maximum at that length).  The statistic that decides the negatives is the
excess of the plant over its own matched noise, and the ladder says at what drop rate it collapses.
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
import lane_437_climb as l437  # noqa: E402
import pscreen  # noqa: E402

N = 29
IDX = l384.IDX
PATH = os.path.join(HERE, "lane_471_drop_margin.json")
L = 6
CLEARTEXT_PAGES = [4, 9, 10, 11, 12, 15, 73]
RATES = [0.0, 0.02, 0.05, 0.08, 0.10, 0.12, 0.15, 0.20, 0.25, 0.30]
REPLICAS = 3


def cleartext(n=240):
    pages = l384.m277.parse_master()
    out = []
    for pi in CLEARTEXT_PAGES:
        out.extend([IDX[c] for c in pages[pi - 1] if c in IDX])
        if len(out) >= n:
            break
    return np.asarray(out[:n], dtype=np.int64)


def hit(key, true):
    key = np.asarray(key, dtype=np.int64)
    true = np.asarray(true, dtype=np.int64)
    return float(max(np.mean(np.roll(key, s) == true) for s in range(len(true))))


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    rows = out.setdefault("rows", {})
    QLOG = pscreen.mixture()
    pt = cleartext(240)
    for d in RATES:
        for rep in range(REPLICAS):
            tag = "%.2f_%d" % (d, rep)
            if tag in rows:
                continue
            rng = np.random.default_rng(4710 + 97 * rep + int(1000 * d))
            key = rng.integers(0, N, size=L)
            ct = l409.encipher(pt, key, np.random.default_rng(4720 + rep), drop_rate=d)
            arr = np.asarray(ct, dtype=np.int64)
            ceiling = float(l437.score_many(arr, np.asarray([key], dtype=np.int32), QLOG)[0])
            plant, guess = l437.climb(arr, L, QLOG, restarts=1024, sweeps=6, seed=3)
            shuffled = arr.copy()
            np.random.default_rng(4730 + rep).shuffle(shuffled)
            noise, noise_key = l437.climb(shuffled, L, QLOG, restarts=1024, sweeps=6, seed=3)
            rows[tag] = dict(drop_rate=d, replica=rep, len=int(len(arr)),
                             ceiling=round(ceiling, 3), plant=round(float(plant), 3),
                             noise=round(float(noise), 3),
                             excess=round(float(plant) - float(noise), 3),
                             ceiling_excess=round(ceiling - float(noise), 3),
                             hit=round(hit(guess, key), 3), kept=round(len(arr) / len(pt), 3))
            print("%s len=%3d ceiling %8.3f plant %8.3f noise %8.3f excess %+6.3f hit %.2f"
                  % (tag, len(arr), ceiling, plant, noise, float(plant) - float(noise),
                     hit(guess, key)), flush=True)
            with open(PATH, "w") as fh:
                json.dump(out, fh, indent=2, sort_keys=True)
                fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
