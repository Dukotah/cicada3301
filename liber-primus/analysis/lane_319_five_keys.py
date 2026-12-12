"""Lane 319: five-rune keys enumerated, with the screen shortened and its power re-measured.

Lane 318 enumerated all 707 281 four-rune keys under the repair model and found nothing on any of the
sixty pages, with a control that puts the true key at rank 1 and recovers 0.956 of the text.  The
next length is 29 times bigger - 20 505 269 keys - so the screen has to be cheaper, and that means
screening on a prefix instead of a whole page.

Which makes the prefix a new premise, and a premise needs a control.  This lane therefore does two
things in one run: it measures the rank of a known five-rune key under the prefix screen (the round
trip, on the same generated page as lane 318's four-key control), and then it applies the search to
the corpus.  If the true key does not survive the shortened screen, the corpus half is reported as
without power rather than as a negative.
"""
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402
from lane_289_key_search import render  # noqa: E402
from lane_301_phrase_certificate import phrase_score  # noqa: E402
from lane_293_certificate import lexicon  # noqa: E402
from lane_318_four_keys import (all_keys, encode_periodic, ref_seq, screen, tile,  # noqa: E402
                                dp_key)

L = 5
PREFIX = 120
KEEP = 250
BATCH = 20000
Q = 0.775
CLEARTEXT = {1, 4, 5, 6, 7, 8, 9, 10, 11, 12, 15, 73}


def search(c, LOG, keep=KEEP, n_keys=None):
    keys = all_keys(L, BATCH)
    n = min(len(c), PREFIX)
    pool = []
    for s in range(0, len(keys), BATCH):
        blk = keys[s:s + BATCH]
        kx = tile(blk, n + 5)            # tile per batch: the whole key table will not fit
        sc = screen(c[:n], kx, LOG)
        order = np.argsort(-sc)[:keep]
        pool.append(np.stack([order + s, sc[order]], axis=1))
    pool = np.concatenate(pool)
    pool = pool[np.argsort(-pool[:, 1])][:keep]
    cand = keys[pool[:, 0].astype(int)]
    csc = screen(c, tile(cand, len(c) + 5), LOG)
    rows = []
    for i in np.argsort(-csc)[:keep]:
        key = [int(v) for v in cand[i]]
        s2, path = dp_key(c, key, LOG)
        rows.append({"key": key, "score": round(float(s2), 4), "text": render(path[:60])})
    rows.sort(key=lambda r: -r["score"])
    return rows


def main():
    TAB = m264.bigram_table()
    LOG = TAB.reshape(29, 29).astype(np.float64)
    pages = m277.parse_master()
    IDX = m277.IDX
    lex = lexicon()
    out = {"L": L, "prefix": PREFIX, "keep": KEEP, "controls": {}, "pages": {}}

    plain = ref_seq()[:252]
    key_true = [3, 11, 20, 7, 25]
    cq = encode_periodic(plain, key_true, Q, np.random.RandomState(3301))
    rows = search(cq, LOG)
    rank = next((i + 1 for i, r in enumerate(rows) if r["key"] == key_true), None)
    best_ov = 0.0
    for r in rows[:5]:
        p = dp_key(cq, [int(v) for v in r["key"]], LOG)[1]
        best_ov = max(best_ov, sum(1 for a, b in zip(p, plain) if a == b) / len(plain))
    out["controls"]["five_key_round_trip"] = {
        "key": key_true, "rank_of_true_key": rank, "best_score": rows[0]["score"],
        "best_overlap": round(best_ov, 3), "true_key_score": round(dp_key(cq, key_true, LOG)[0], 4),
        "text": rows[0]["text"]}
    print("control", out["controls"]["five_key_round_trip"], flush=True)

    if rank is None or rank > KEEP:
        out["power"] = "screen does not keep the true key; corpus half has no power"
        print(out["power"])
    else:
        out["power"] = "screen keeps the true key at rank %d" % rank
        for n, txt in enumerate(pages, start=1):
            if n in CLEARTEXT or len(txt) < 40:
                continue
            c = np.array([IDX[ch] for ch in txt], dtype=np.int32)
            rows_p = search(c, LOG, keep=120)
            best = rows_p[0]
            cert = phrase_score(best["text"], lex)
            out["pages"][str(n)] = {"key": best["key"], "score": best["score"],
                                    "cert": cert, "text": best["text"]}
            print(n, best["key"], best["score"], cert["pairs"], cert["longest_phrase"], flush=True)
            with open(os.path.join(m264.LP, "analysis", "lane_319_five_keys.json"), "w",
                      encoding="utf-8") as fh:
                json.dump(out, fh, ensure_ascii=False, indent=1)
        ranked = sorted(out["pages"].items(), key=lambda kv: -kv[1]["cert"]["pairs"])
        out["best"] = [[k, v["key"], v["score"], v["cert"]["pairs"]] for k, v in ranked[:8]]
        out["pair_hits"] = [[k, v["cert"]["pairs"]] for k, v in ranked if v["cert"]["pairs"] > 0]
        print(json.dumps(out["best"], ensure_ascii=False))
        print("PAIRS", out["pair_hits"])
    with open(os.path.join(m264.LP, "analysis", "lane_319_five_keys.json"), "w",
              encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
