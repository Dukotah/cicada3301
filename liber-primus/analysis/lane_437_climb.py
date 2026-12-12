"""Lane 437: a restart climb on the modern screen, at every key length - the region the sweep cannot reach.

The map's older key search (K-COR-48, EXP-291) climbed with an escape-aware decoder, two sweeps and forty restarts, and it
validated itself by putting the book's two known Vigenere pages at the top of sixty.  Its weakness is exactly what the compiled
screen fixed since: the objective.  The screen used by the running sweep scores four twenty-five-rune windows with a free phase
each, on a book-register mixture, and the sweep has calibrated it end to end - a planted six-rune key is recovered, a body page's
best of 594 million keys sits near -19.3, and a page that really carries a key reaches -12.

So the same objective is put under a climb here, with a thousand restarts rather than forty, and the climb is judged against
that scale rather than against an old operating point.  What it buys if it works is the one region left: key lengths seven and
above, where the exhaustive space is out of reach (29^7 is four hours a page, 29^8 is five days) but a climb is seconds.
"""
import glob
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
KEY = [3, 7, 11, 17, 23, 5]
SPANS = ((0, 2), (2, 4))


def score_many(ct, keys, QLOG):
    return cscreen.scores(ct, keys, QLOG, windows=4, spans=SPANS)


def climb(ct, L, QLOG, restarts=1024, sweeps=6, seed=437):
    """coordinate ascent over the key's symbols, vectorised over restarts"""
    rng = np.random.default_rng(seed)
    K = rng.integers(0, N, size=(restarts, L)).astype(np.int32)
    best = float(score_many(ct, K, QLOG).max())
    best_key = K[int(np.argmax(score_many(ct, K, QLOG)))].copy()
    rows = np.repeat(np.arange(restarts), N)
    for _ in range(sweeps):
        for pos in range(L):
            cand = K[rows].copy()
            cand[np.arange(restarts * N), pos] = np.tile(np.arange(N), restarts)
            sc = score_many(ct, cand, QLOG).reshape(restarts, N)
            j = np.argmax(sc, axis=1)
            K[:, pos] = j
        sc = score_many(ct, K, QLOG)
        i = int(np.argmax(sc))
        if float(sc[i]) > best:
            best, best_key = float(sc[i]), K[i].copy()
    return best, [int(x) for x in best_key]


def plant(pages, nint=4):
    src = []
    for n in (9, 10, 11, 12):
        src += [IDX[c] for c in pages[n - 1] if c in IDX]
    src = src[:300]
    pos = tuple(range(3, len(src) - 3, max(1, len(src) // max(1, nint))))[:nint]
    return np.asarray(l409.encipher(src, KEY, np.random.default_rng(408), repair=0.02, interrupters=pos),
                      dtype=np.int64)


def main():
    QLOG = pscreen.mixture()
    pages = l384.m277.parse_master()
    lengths = [int(x) for x in (os.environ.get("LENGTHS") or "6,7,8,10,13").split(",")]
    out = {"lengths": lengths, "validation": {}, "pages": []}
    # validation: the climb must find the planted key, and must place a body page where the sweep puts it
    pct = plant(pages)
    v = {}
    for L in (6,):
        val, key = climb(pct, L, QLOG)
        v["plant_L%d" % L] = {"score": round(val, 3), "key": l384.translit(np.array(key))}
        print("plant L=%d: %.3f  key %s" % (L, val, l384.translit(np.array(key))), flush=True)
    body = np.asarray([IDX[c] for c in pages[15] if c in IDX], dtype=np.int64)
    val, key = climb(body, 6, QLOG)
    v["page16_L6"] = {"score": round(val, 3), "key": l384.translit(np.array(key)),
                      "sweep_max": -19.315}
    print("page 16 L=6: climb %.3f (key %s) against the exhaustive maximum -19.315"
          % (val, l384.translit(np.array(key))), flush=True)
    out["validation"] = v
    for path in sorted(glob.glob(os.path.join(HERE, "lane_417_page*_shard0.json"))):
        try:
            st = json.load(open(path))
        except Exception:
            continue
        if not st.get("complete") or not st.get("pool"):
            continue
        page = st["page"]
        ct = np.asarray([IDX[c] for c in pages[page - 1] if c in IDX], dtype=np.int64)
        row = {"page": page, "len": int(len(ct)), "sweep_max": round(max(s for _, s in st["pool"]), 3), "climb": {}}
        shuffled = ct.copy()
        np.random.default_rng(1000 + page).shuffle(shuffled)
        for L in lengths:
            val, key = climb(ct, L, QLOG)
            ctl, ctl_key = climb(shuffled, L, QLOG)
            row["climb"][L] = {"score": round(val, 3), "key": l384.translit(np.array(key))[:30],
                               "shuffled": round(ctl, 3), "excess": round(val - ctl, 3)}
        out["pages"].append(row)
        print("page %-4s sweep %8.3f | %s" % (page, row["sweep_max"],
              "  ".join("L%-2d %8.3f/%8.3f (%+.2f)" % (L, row["climb"][L]["score"], row["climb"][L]["shuffled"],
                                                        row["climb"][L]["excess"]) for L in lengths)), flush=True)
    json.dump(out, open(os.path.join(HERE, "lane_437_climb.json"), "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
