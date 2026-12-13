"""Lane 479: is the exact model likelihood a better objective than the screen?

The sweep's objective is a four-window mean; lane 472 found the eight-window path is what survives deletions;
lane 477 gave the map the exact likelihood of the body's own mechanism - additive key plus phase steps - at
quadgram order, computed by Viterbi.  An exact likelihood should beat any aggregate of windows at telling a
planted key from noise, and it should be usable as a search objective too.

Two questions here.  First, margin: on a fixture at three rates, the true key's score against twenty random
keys, on the path screen and on the likelihood, so the two objectives can be compared on the same ciphertext.
Second, search: a coordinate ascent on the likelihood, with the screen used only to shortlist five candidates
per position (a likelihood call costs fifty milliseconds, a screen call microseconds), does it recover a key
the screen needs eighty times more restarts for?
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
from lane_475_path8_lengths import climb  # noqa: E402
from lane_477_drift_decode import N, L, cleartext, drift_decode, encipher_with  # noqa: E402

PATH = os.path.join(HERE, "lane_479_dp_objective.json")
RATES = [0.0, 0.05, 0.10]
NOISE = 20
SHORTLIST = 5
RESTARTS = 8
SWEEPS = 2


def dp_score(ct, key, QLOG):
    return float(drift_decode(ct, key, QLOG)[1])


def dp_climb(ct, QLOG, screen, L=L, restarts=RESTARTS, sweeps=SWEEPS, seed=479):
    """coordinate ascent on the exact likelihood, the screen only shortlisting candidates"""
    rng = np.random.default_rng(seed)
    K = rng.integers(0, N, size=(restarts, L)).astype(np.int32)
    best_key, best = None, -np.inf
    for r in range(restarts):
        k = K[r].copy()
        cur = dp_score(ct, [int(x) for x in k], QLOG)
        for _ in range(sweeps):
            for pos in range(L):
                cand = np.repeat(k[None, :], N, axis=0)
                cand[:, pos] = np.arange(N)
                sc = screen(ct, cand.astype(np.int32))
                order = np.argsort(-sc)[:SHORTLIST]
                for j in order:
                    trial = cand[j]
                    val = dp_score(ct, [int(x) for x in trial], QLOG)
                    if val > cur:
                        cur, k = val, trial.copy()
        if cur > best:
            best, best_key = cur, k.copy()
    return best, [int(x) for x in best_key]


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    QLOG = pscreen.mixture()
    screen = lambda c, k: SCREENS["path8"](c, k, QLOG)
    pt = cleartext(240)
    out.setdefault("margins", {})
    out.setdefault("search", {})

    for d in RATES:
        tag = "%.2f" % d
        if tag in out["margins"]:
            continue
        rng = np.random.default_rng(4790 + int(1000 * d))
        key = rng.integers(0, N, size=L)
        n_drop = int(round(d * len(pt)))
        dropped = set(int(x) for x in rng.choice(len(pt), size=n_drop, replace=False)) if n_drop else set()
        ct, expected = encipher_with(pt, key, dropped)
        dp_true = dp_score(ct, [int(x) for x in key], QLOG)
        scr_true = float(screen(ct, np.asarray([key], dtype=np.int32))[0])
        noise = rng.integers(0, N, size=(NOISE, L))
        dp_noise = [dp_score(ct, [int(x) for x in k], QLOG) for k in noise]
        scr_noise = [float(screen(ct, np.asarray([k], dtype=np.int32))[0]) for k in noise]
        out["margins"][tag] = dict(drop_rate=d, len=int(len(ct)),
                                   dp_true=round(dp_true, 3), dp_noise_max=round(max(dp_noise), 3),
                                   scr_true=round(scr_true, 3), scr_noise_max=round(max(scr_noise), 3),
                                   dp_hit=round(float(np.mean(drift_decode(ct, [int(x) for x in key], QLOG)[0]
                                                              == expected)), 3))
        print("%s len=%3d | likelihood true %9.2f noise %9.2f margin %+8.2f | screen true %7.3f noise %7.3f "
              "margin %+6.3f | read %.3f"
              % (tag, len(ct), dp_true, max(dp_noise), dp_true - max(dp_noise), scr_true, max(scr_noise),
                 scr_true - max(scr_noise), out["margins"][tag]["dp_hit"]), flush=True)
        json.dump(out, open(PATH, "w"), indent=2, sort_keys=True)

    for d in (0.05, 0.10):
        tag = "%.2f" % d
        if tag in out["search"]:
            continue
        rng = np.random.default_rng(4790 + int(1000 * d))
        key = rng.integers(0, N, size=L)
        n_drop = int(round(d * len(pt)))
        dropped = set(int(x) for x in rng.choice(len(pt), size=n_drop, replace=False)) if n_drop else set()
        ct, expected = encipher_with(pt, key, dropped)
        val, guess = dp_climb(np.asarray(ct, dtype=np.int64), QLOG, screen)
        hit = float(max(np.mean(np.roll(np.asarray(guess), s) == key) for s in range(L)))
        text = drift_decode(ct, guess, QLOG)[0]
        out["search"][tag] = dict(drop_rate=d, restarts=RESTARTS, dp=round(float(val), 2), key_hit=round(hit, 3),
                                  read=round(float(np.mean(text == expected)), 3))
        print("search %s: %d restarts, likelihood %.2f, key hit %.2f, read %.3f"
              % (tag, RESTARTS, val, hit, out["search"][tag]["read"]), flush=True)
        json.dump(out, open(PATH, "w"), indent=2, sort_keys=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
