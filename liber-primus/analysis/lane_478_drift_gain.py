"""Lane 478: does drift help a real block more than it helps a shuffle of it?

Lane 477 built a decoder that follows the key phase through dropped runes and showed that on a fixture it
recovers the page.  That gives the map a new statistic which needs no key at all: how much a page's best
reading improves when the phase is allowed to step, over the best single rotation of the same key.  If the
body's pages really carry a drifting phase, a real block should gain more than a shuffle of itself does,
because a shuffle has the same runes and no order for the drift to find.

The controls are both ends: a planted fixture at the mechanism's three and a half per cent (a large gain,
since there is a reading to find), and the block's own shuffle (the null).  The key is the one the eight-window
path climb returns, so the test does not depend on the exhaustive sweep, and the statistic is the mean
quadgram of the decoded page, before and after the drift is allowed.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
import lane_417_queue as l417  # noqa: E402
import pscreen  # noqa: E402
from lane_473_path8_corpus import SCREENS  # noqa: E402
from lane_475_path8_lengths import climb  # noqa: E402
from lane_477_drift_decode import N, L, cleartext, drift_decode, encipher_with  # noqa: E402

IDX = l384.IDX
PATH = os.path.join(HERE, "lane_478_drift_gain.json")


def quadmean(seq, QLOG):
    a = np.asarray(seq, dtype=np.int64)
    if len(a) < 4:
        return float("nan")
    idx = a[:-3] * N ** 3 + a[1:-2] * N ** 2 + a[2:-1] * N + a[3:]
    return float(QLOG[idx].mean())


def single_rotation(ct, key):
    """the best a fixed phase can do: every rotation of the key, no jumps"""
    ct = np.asarray(ct, dtype=np.int64)
    key = np.asarray(key, dtype=np.int64)
    outs = []
    for rot in range(len(key)):
        outs.append((ct - key[(np.arange(len(ct)) + rot) % len(key)]) % N)
    return outs


def gain(ct, key, QLOG):
    base = max(quadmean(o, QLOG) for o in single_rotation(ct, key))
    text, _, jumps = drift_decode(ct, key, QLOG)
    return quadmean(text, QLOG) - base, jumps, base


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    rows = out.setdefault("rows", {})
    QLOG = pscreen.mixture()
    score = lambda c, k: SCREENS["path8"](c, k, QLOG)

    if "plant" not in out:
        pt = cleartext(240)
        rng = np.random.default_rng(4780)
        key = rng.integers(0, N, size=L)
        dropped = set(int(x) for x in rng.choice(len(pt), size=int(0.034 * len(pt)), replace=False))
        ct, expected = encipher_with(pt, key, dropped)
        g, jumps, base = gain(ct, [int(x) for x in key], QLOG)
        truth = quadmean(expected, QLOG)
        out["plant"] = dict(drop_rate=0.034, len=int(len(ct)), gain=round(g, 3), jumps=jumps,
                            base=round(base, 3), true_reading=round(truth, 3))
        print("plant 3.4%% len=%d gain %+.3f (jumps %d) base %.3f, the reading itself %.3f"
              % (len(ct), g, jumps, base, truth), flush=True)
        json.dump(out, open(PATH, "w"), indent=2, sort_keys=True)

    pages = l384.m277.parse_master()
    for page in l417.unsolved():
        ct = np.asarray([IDX[c] for c in pages[page - 1] if c in IDX], dtype=np.int64)
        if len(ct) < 40:
            continue
        tag = "%d" % page
        if tag in rows:
            continue
        _sc, key = climb(ct, score, L)
        sh = ct.copy()
        np.random.default_rng(3000 + page).shuffle(sh)
        _sc2, key_sh = climb(sh, score, L)
        g_real, jumps_real, base_real = gain(ct, key, QLOG)
        g_sh, jumps_sh, base_sh = gain(sh, key_sh, QLOG)
        rows[tag] = dict(page=int(page), len=int(len(ct)), gain=round(g_real, 3), jumps=jumps_real,
                         base=round(base_real, 3), gain_shuffle=round(g_sh, 3), jumps_shuffle=jumps_sh,
                         base_shuffle=round(base_sh, 3), diff=round(g_real - g_sh, 3))
        print("page %-3d len=%3d gain %+.3f (jumps %2d) | shuffle %+.3f (jumps %2d) | diff %+.3f"
              % (page, len(ct), g_real, jumps_real, g_sh, jumps_sh, g_real - g_sh), flush=True)
        json.dump(out, open(PATH, "w"), indent=2, sort_keys=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
