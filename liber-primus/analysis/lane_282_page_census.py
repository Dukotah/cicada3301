"""Lane 282: a per-page census of the simple ciphers, with exact page numbers.

The parable page (master 73) is plaintext runes and scores -2.707 under the English
bigram table, so that table reads real book text at its own level.  This makes a
cheap, complete census possible: for every one of the 73 master pages, score the
best of

    identity, all 29 Caesar shifts, atbash, atbash followed by all 29 shifts

i.e. every affine map of the rune alphabet onto itself that the book's early pages
are known to use.  A page that reads at about -2.7 under one of them is simple, and
a page that does not is not - and now the report is per page, under the numbering
fixed in K-COR-41, instead of per lumped file.

This is the map's first per-page statement of which pages still resist everything
simple, and it re-derives the known solved pages as a control.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402

FLOOR = -3.5


def score(seq, LOG):
    a = np.asarray(seq, dtype=np.int32)
    if len(a) < 20:
        return None
    return float(LOG[a[:-1], a[1:]].mean())


def main():
    pages = m277.parse_master()
    IDX = m277.IDX
    TAB = m264.bigram_table()
    LOG = TAB.reshape(29, 29).astype(np.float64)
    out = {"pages": {}, "floor": FLOOR, "reference": {"parable_identity": -2.707, "noise": -5.2}}

    for pi, runes in enumerate(pages, 1):
        c = [IDX[ch] for ch in runes]
        if len(c) < 20:
            out["pages"][pi] = {"runes": len(c), "note": "too short"}
            continue
        best = None
        for ab in (False, True):
            base = [(28 - x) for x in c] if ab else c
            for k in range(29):
                seq = [(x + k) % 29 for x in base]
                s = score(seq, LOG)
                if s is None:
                    continue
                if best is None or s > best["score"]:
                    best = {"score": s, "atbash": ab, "shift": k,
                            "text": "".join(m264.STD[x] for x in seq[:56])}
        rec = {"runes": len(c), "best": {k: (round(v, 3) if k == "score" else v)
                                         for k, v in best.items()},
               "simple": best["score"] > FLOOR}
        out["pages"][pi] = rec

    simple = [p for p, r in out["pages"].items() if r.get("simple")]
    out["simple_pages"] = simple
    out["resisting_pages"] = [p for p, r in out["pages"].items() if r.get("best") and not r["simple"]]
    print(json.dumps(out, ensure_ascii=False, indent=1))
    with open(os.path.join(m264.LP, "analysis", "lane_282_page_census.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
