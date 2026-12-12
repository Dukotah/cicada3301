"""Lane 473: the corpus, read with the screen that survives deletions.

Lane 472 found the one screen that keeps a six-rune key visible in the deletion regime: the eight-window
phase path of lane 430 recovers the true key at fifteen and at twenty per cent of runes dropped, where the
sweep's own four-window mean recovers one or two runes of six from ten per cent up.  The corpus negatives
were all read with the four-window mean - the sweep's screen, and lane 437's climb.  So the question this
lane settles is the one that decides whether the negatives are worth anything in the regime the body's own
deletion hypothesis puts it in: read every block with the path screen, against a shuffle of the same block
as its null, and see whether any block stands out.

Two screens are run side by side - the eight-window mean and the eight-window path - so the answer does not
depend on one aggregate.  The statistic is lane 437's: the block's climb minus the climb on its own
shuffle, which is the matched noise maximum at that length.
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
import lane_417_queue as l417  # noqa: E402
import pscreen  # noqa: E402

N = 29
IDX = l384.IDX
PATH = os.path.join(HERE, "lane_473_path8_corpus.json")
L = 6
SCREENS = {
    "mean8": lambda ct, keys, Q: cscreen.scores(ct, keys, Q, windows=8, spans=((0, 4), (4, 8))),
    "path8": lambda ct, keys, Q: cscreen.scores_path(ct, keys, Q, windows=8, slack=3),
}


def climb(ct, score, restarts=512, sweeps=6, seed=473):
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


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    rows = out.setdefault("rows", {})
    QLOG = pscreen.mixture()
    pages = l384.m277.parse_master()
    for page in l417.unsolved():
        ct = np.asarray([IDX[c] for c in pages[page - 1] if c in IDX], dtype=np.int64)
        if len(ct) < 40:
            continue
        shuffled = ct.copy()
        np.random.default_rng(1000 + page).shuffle(shuffled)
        for name, score in SCREENS.items():
            tag = "%s_%d" % (name, page)
            if tag in rows:
                continue
            f = lambda c, k, _s=score: _s(c, k, QLOG)
            plant, key = climb(ct, f)
            noise, _ = climb(shuffled, f)
            rows[tag] = dict(screen=name, page=int(page), len=int(len(ct)),
                             score=round(float(plant), 3), shuffled=round(float(noise), 3),
                             excess=round(float(plant) - float(noise), 3),
                             key=l384.translit(np.array(key)))
            print("%-6s page %-3d len=%3d %8.3f shuffle %8.3f excess %+6.3f  %s"
                  % (name, page, len(ct), plant, noise, float(plant) - float(noise),
                     rows[tag]["key"]), flush=True)
            with open(PATH, "w") as fh:
                json.dump(out, fh, indent=2, sort_keys=True)
                fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
