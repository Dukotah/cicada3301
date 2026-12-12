"""Lane 475: key lengths the sweep cannot reach, read with the screen that survives deletions.

The exhaustive sweep is a six-rune instrument: 29^7 is four hours a page at its rate, 29^8 is five days.  Lane
437 climbed those lengths with the four-window mean and found nothing, but K-INST-85 shows that screen is
blind past about eleven per cent of runes dropped, so that negative carries the same weakness the sweep's
does.  Lane 472 gave the cure: the eight-window phase path still recovers a planted six-rune key at twenty
per cent.  Its plant validation at longer lengths is the same climb, so the same screen can be asked about
seven, eight and ten runes a page, on every block, against a shuffle of the same block.

This is the deletion-regime version of lane 437's negative - the one statement the map has never been able to
make: that no repeating key of length seven to ten is present, read with an instrument that sees through the
body's own fault.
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
from lane_473_path8_corpus import SCREENS  # noqa: E402

N = 29
IDX = l384.IDX
PATH = os.path.join(HERE, "lane_475_path8_lengths.json")
LENGTHS = [7, 8, 10]
PLANT_VALIDATION = 30


def cleartext(n=240):
    out = []
    pages = l384.m277.parse_master()
    for pi in [4, 9, 10, 11, 12, 15, 73]:
        out.extend([IDX[c] for c in pages[pi - 1] if c in IDX])
        if len(out) >= n:
            break
    return np.asarray(out[:n], dtype=np.int64)


def climb(ct, score, L, restarts=512, sweeps=6, seed=475):
    """lane 472's coordinate ascent, with the key length as an argument"""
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
    out.setdefault("lengths", LENGTHS)
    rows = out.setdefault("rows", {})
    QLOG = pscreen.mixture()
    score = lambda c, k: SCREENS["path8"](c, k, QLOG)

    # the plant has to come back at each length before the corpus answer means anything
    plants = out.setdefault("plants", {})
    pt = cleartext(240)
    for L in LENGTHS:
        if str(L) in plants:
            continue
        rng = np.random.default_rng(4750 + L)
        key = rng.integers(0, N, size=L)
        ct = np.asarray(l409.encipher(pt, key, np.random.default_rng(4760 + L), drop_rate=0.10), dtype=np.int64)
        val, guess = climb(ct, score, L, restarts=PLANT_VALIDATION)
        hit = float(max(np.mean(np.roll(np.asarray(guess), s) == key) for s in range(L)))
        plants[str(L)] = dict(len=int(len(ct)), score=round(float(val), 3), hit=round(hit, 3))
        print("plant L=%-3d hit %.2f at %.3f" % (L, hit, val), flush=True)
        json.dump(out, open(PATH, "w"), indent=2, sort_keys=True)

    pages = l384.m277.parse_master()
    for page in l417.unsolved():
        ct = np.asarray([IDX[c] for c in pages[page - 1] if c in IDX], dtype=np.int64)
        if len(ct) < 40:
            continue
        shuffled = ct.copy()
        np.random.default_rng(2000 + page).shuffle(shuffled)
        for L in LENGTHS:
            tag = "L%d_%d" % (L, page)
            if tag in rows:
                continue
            val, key = climb(ct, score, L)
            noise, _ = climb(shuffled, score, L)
            rows[tag] = dict(length=L, page=int(page), len=int(len(ct)), score=round(float(val), 3),
                             shuffled=round(float(noise), 3), excess=round(float(val) - float(noise), 3),
                             key=l384.translit(np.array(key)))
            print("L%-2d page %-3d len=%3d %8.3f shuffle %8.3f excess %+6.3f  %s"
                  % (L, page, len(ct), val, noise, float(val) - float(noise), rows[tag]["key"]), flush=True)
            json.dump(out, open(PATH, "w"), indent=2, sort_keys=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
