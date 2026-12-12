"""Lane 472: is there a screen that keeps a key visible where the sweep's own screen goes blind?

Lane 471 measured the sweep's wall: against the matched noise maximum of the same ciphertext, a planted
six-rune key's excess runs +1.3 to +2.0 at ten per cent of runes dropped and is gone from twelve, and past
fifteen the noise maximum is set by keys that outscore the true key.  K-INST-54 had already shown that
eight windows instead of four cut the *plant's penalty* from 7.0 to 1.1 quadgram units at ten per cent -
but a penalty is not a margin, and a noisier screen pays both sides.

So the ladder is run again over the three screens the map already has - the sweep's four-window mean, the
eight-window mean, and the eight-window phase path of lane 430/433 - and the statistic is the same one
that decided lane 471: the plant's excess over its own matched shuffle maximum, at each drop rate.  If a
screen holds a two-unit excess past fifteen per cent, the corpus negatives can be re-issued in a form the
deletion fault cannot hide from; if none does, that is the honest bound on the whole six-rune family.
K-INST-60 says the screens are not independent instruments, so this asks the weaker and separate question
of whether any of them keeps the *published* margin in the deletion regime.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import cscreen  # noqa: E402
import lane_384_phrase_keys as l384  # noqa: E402
import lane_409_deletions as l409  # noqa: E402
import pscreen  # noqa: E402

N = 29
IDX = l384.IDX
PATH = os.path.join(HERE, "lane_472_screen_ladder.json")
L = 6
CLEARTEXT_PAGES = [4, 9, 10, 11, 12, 15, 73]
RATES = [0.0, 0.05, 0.10, 0.15, 0.20, 0.30]
REPLICAS = 2
SCREENS = {
    "mean4": lambda ct, keys, Q: cscreen.scores(ct, keys, Q, windows=4, spans=((0, 2), (2, 4))),
    "mean8": lambda ct, keys, Q: cscreen.scores(ct, keys, Q, windows=8, spans=((0, 4), (4, 8))),
    "path8": lambda ct, keys, Q: cscreen.scores_path(ct, keys, Q, windows=8, slack=3),
}


def cleartext(n=240):
    pages = l384.m277.parse_master()
    out = []
    for pi in CLEARTEXT_PAGES:
        out.extend([IDX[c] for c in pages[pi - 1] if c in IDX])
        if len(out) >= n:
            break
    return np.asarray(out[:n], dtype=np.int64)


def climb(ct, score, restarts=512, sweeps=6, seed=472):
    """the same coordinate ascent as lane 437, on whichever screen is handed in"""
    rng = np.random.default_rng(seed)
    K = rng.integers(0, N, size=(restarts, L)).astype(np.int32)
    sc = score(ct, K)
    best, best_key = float(sc.max()), K[int(np.argmax(sc))].copy()
    rows = np.repeat(np.arange(restarts), N)
    for _ in range(sweeps):
        for pos in range(L):
            cand = K[rows].copy()
            cand[np.arange(restarts * N), pos] = np.tile(np.arange(N), restarts)
            got = score(ct, cand).reshape(restarts, N)
            K[:, pos] = np.argmax(got, axis=1)
        sc = score(ct, K)
        i = int(np.argmax(sc))
        if float(sc[i]) > best:
            best, best_key = float(sc[i]), K[i].copy()
    return best, [int(x) for x in best_key]


def hit(key, true):
    key = np.asarray(key, dtype=np.int64)
    true = np.asarray(true, dtype=np.int64)
    return float(max(np.mean(np.roll(key, s) == true) for s in range(len(true))))


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    rows = out.setdefault("rows", {})
    QLOG = pscreen.mixture()
    pt = cleartext(240)
    for name, score in SCREENS.items():
        f = lambda ct, keys, _score=score: _score(ct, keys, QLOG)
        for d in RATES:
            for rep in range(REPLICAS):
                tag = "%s_%.2f_%d" % (name, d, rep)
                if tag in rows:
                    continue
                rng = np.random.default_rng(4720 + 97 * rep + int(1000 * d))
                key = rng.integers(0, N, size=L)
                ct = l409.encipher(pt, key, np.random.default_rng(4730 + rep), drop_rate=d)
                arr = np.asarray(ct, dtype=np.int64)
                plant, guess = climb(arr, f)
                shuffled = arr.copy()
                np.random.default_rng(4740 + rep).shuffle(shuffled)
                noise, _ = climb(shuffled, f)
                rows[tag] = dict(screen=name, drop_rate=d, replica=rep, len=int(len(arr)),
                                 plant=round(float(plant), 3), noise=round(float(noise), 3),
                                 excess=round(float(plant) - float(noise), 3),
                                 hit=round(hit(guess, key), 3))
                print("%-6s %.2f r%d len=%3d plant %8.3f noise %8.3f excess %+6.3f hit %.2f"
                      % (name, d, rep, len(arr), plant, noise, float(plant) - float(noise),
                         hit(guess, key)), flush=True)
                with open(PATH, "w") as fh:
                    json.dump(out, fh, indent=2, sort_keys=True)
                    fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
