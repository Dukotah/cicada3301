"""Lane 531: the corpus band at every length read, against the plant band - and what the closest block means.

A negative per length is weaker than one statement across lengths.  If the key length were the thing we were missing, then at
the right length some block should stand out from the others; if every length reads the same band, the periodic family is
uniformly wrong rather than "not yet found at the right length".  This lane prints, per length, the number of blocks read,
the median, the best block, and the distance from that best to the plant band - and then, for the best block anywhere, its
own searched shuffle null, because a raw distance is not evidence without one (K-INST-114, K-INST-141).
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
import lane_477_drift_decode as l477  # noqa: E402
import pscreen  # noqa: E402
from lane_503_em_climb import climb_em  # noqa: E402

PATH = os.path.join(HERE, "lane_531_bands.json")
PLANT_BAND = -11.35
SOURCES = {10: "lane_503_corpus10.json", 11: "lane_503_corpus11.json", 12: "lane_503_corpus.json",
           13: "lane_503_corpus13.json", 14: "lane_503_corpus.json", 15: "lane_503_corpus.json"}


def collect():
    out = {}
    for L, name in SOURCES.items():
        p = os.path.join(HERE, name)
        if not os.path.exists(p):
            continue
        d = json.load(open(p))
        for r in (d.get("rows") or {}).values():
            if int(r["length"]) == L:
                out.setdefault(L, []).append(dict(page=int(r["page"]), score=float(r["per_window"]),
                                                  key=r.get("key", ""), len=int(r["len"])))
    return out


def main():
    table = collect()
    res = {"plant_band": PLANT_BAND, "lengths": {}}
    for L in sorted(table):
        v = sorted(x["score"] for x in table[L])
        best = max(table[L], key=lambda x: x["score"])
        res["lengths"][str(L)] = dict(blocks=len(v), median=round(float(np.median(v)), 4),
                                      best=round(v[-1], 4), best_page=best["page"],
                                      gap_to_plant=round(v[-1] - PLANT_BAND, 4))
        print("L%-2s n=%2d  median %8.4f  best %8.4f (page %2d)  gap to plant %+6.2f"
              % (L, len(v), np.median(v), v[-1], best["page"], v[-1] - PLANT_BAND), flush=True)
    meds = [r["median"] for r in res["lengths"].values()]
    res["median_spread"] = round(float(max(meds) - min(meds)), 4)
    print("\nmedians span %.3f nats across lengths - %s"
          % (res["median_spread"], "no length stands out" if res["median_spread"] < 0.2 else "a length stands out"))

    # the closest block anywhere: is it better than its own searched shuffle?
    allrows = [(x["score"], L, x) for L, xs in table.items() for x in xs]
    allrows.sort(reverse=True, key=lambda t: t[0])
    score, L, row = allrows[0]
    pages = l384.m277.parse_master()
    ct = np.asarray([l384.IDX[c] for c in pages[row["page"] - 1] if c in l384.IDX], dtype=np.int64)
    QLOG = pscreen.mixture()
    rng = np.random.default_rng(5310)
    nulls = []
    for _ in range(3):
        shuf = rng.permutation(ct)
        val, key = climb_em(shuf, L, QLOG, restarts=256, seed=5311 + L)
        nulls.append(float(val) / max(1, len(shuf) - 3))
    res["closest"] = dict(length=L, page=row["page"], score=round(score, 4), null_max=round(float(max(nulls)), 4),
                          nulls=[round(x, 4) for x in nulls],
                          beaten_by_shuffle=bool(score <= max(nulls)),
                          note="the same search on three shuffles of that block, which is the only honest null for a "
                               "searched key")
    print("closest block: L%d page %d at %8.4f; its own searched shuffles reach %8.4f -> %s"
          % (L, row["page"], score, max(nulls),
             "the shuffle wins" if score <= max(nulls) else "THE BLOCK BEATS ITS SHUFFLES - look at it"))
    with open(PATH, "w") as fh:
        json.dump(res, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
