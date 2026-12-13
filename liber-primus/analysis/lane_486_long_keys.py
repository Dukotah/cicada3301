"""Lane 486: lengths eleven to sixteen, the stretch the deletion-aware screen has not yet covered.

Lane 475 put the eight-window path to lengths seven, eight and ten and found nothing; lane 437 had climbed
thirteen with the four-window mean, which is blind past about eleven per cent of runes dropped (K-INST-85).  So
the deletion regime is covered at seven, eight and ten and, by an instrument that cannot see the fault, at
thirteen.  What is left is the rest of the range a repeated key could plausibly occupy: eleven, thirteen and
sixteen, read with the path screen against a shuffle of each block.

The screen climb barely notices the key length, so this is affordable where an exhaustive sweep is not: 29^11 is
years, and the screen is the only thing that reaches it at all.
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
import lane_417_queue as l417  # noqa: E402
import pscreen  # noqa: E402
from lane_472_screen_ladder import climb  # noqa: E402
from lane_473_path8_corpus import SCREENS  # noqa: E402

N = 29
IDX = l384.IDX
PATH = os.path.join(HERE, "lane_486_long_keys.json")
LENGTHS = [11, 13, 16]
CLEARTEXT_PAGES = [4, 9, 10, 11, 12, 15, 73]


def cleartext(n=240):
    pages = l384.m277.parse_master()
    out = []
    for pi in CLEARTEXT_PAGES:
        out.extend([IDX[c] for c in pages[pi - 1] if c in IDX])
        if len(out) >= n:
            break
    return np.asarray(out[:n], dtype=np.int64)


def climb_L(ct, score, L, restarts=256, sweeps=6, seed=486):
    rng = np.random.default_rng(seed)
    K = rng.integers(0, N, size=(restarts, L)).astype(np.int32)
    sc = score(ct, K)
    best, best_key = float(sc.max()), K[int(np.argmax(sc))].copy()
    rows = np.repeat(np.arange(restarts), N)
    for _ in range(sweeps):
        for pos in range(L):
            cand = K[rows].copy()
            cand[np.arange(restarts * N), pos] = np.tile(np.arange(N), restarts)
            K[:, pos] = np.argmax(score(ct, cand).reshape(restarts, N), axis=1)
        sc = score(ct, K)
        i = int(np.argmax(sc))
        if float(sc[i]) > best:
            best, best_key = float(sc[i]), K[i].copy()
    return best, [int(x) for x in best_key]


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    QLOG = pscreen.mixture()
    score = lambda c, k: SCREENS["path8"](c, k, QLOG)

    plants = out.setdefault("plants", {})
    pt = cleartext(240)
    for L in LENGTHS:
        if str(L) in plants:
            continue
        rng = np.random.default_rng(4860 + L)
        key = rng.integers(0, N, size=L)
        ct = np.asarray(l409.encipher(pt, key, np.random.default_rng(4870 + L), drop_rate=0.05), dtype=np.int64)
        val, guess = climb_L(ct, score, L)
        hit = float(max(np.mean(np.roll(np.asarray(guess), s) == key) for s in range(L)))
        sh = ct.copy()
        np.random.default_rng(4880 + L).shuffle(sh)
        noise, _ = climb_L(sh, score, L)
        plants[str(L)] = dict(len=int(len(ct)), score=round(float(val), 3), shuffled=round(float(noise), 3),
                              excess=round(float(val) - float(noise), 3), hit=round(hit, 3))
        print("plant L=%-3d hit %.2f at %.3f, shuffle %.3f, excess %+.3f"
              % (L, hit, val, noise, float(val) - float(noise)), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")

    rows = out.setdefault("rows", {})
    pages = l384.m277.parse_master()
    for page in l417.unsolved():
        ct = np.asarray([IDX[c] for c in pages[page - 1] if c in IDX], dtype=np.int64)
        if len(ct) < 120:
            continue
        shuffled = ct.copy()
        np.random.default_rng(4000 + page).shuffle(shuffled)
        for L in LENGTHS:
            tag = "L%d_%d" % (L, page)
            if tag in rows:
                continue
            val, key = climb_L(ct, score, L)
            noise, _ = climb_L(shuffled, score, L)
            rows[tag] = dict(length=L, page=int(page), len=int(len(ct)), score=round(float(val), 3),
                             shuffled=round(float(noise), 3), excess=round(float(val) - float(noise), 3),
                             key=l384.translit(np.array(key)))
            print("L%-2d page %-3d len=%3d %8.3f shuffle %8.3f excess %+6.3f"
                  % (L, page, len(ct), val, noise, float(val) - float(noise)), flush=True)
            with open(PATH, "w") as fh:
                json.dump(out, fh, indent=2, sort_keys=True)
                fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
