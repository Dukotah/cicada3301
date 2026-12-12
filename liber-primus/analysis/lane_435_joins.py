"""Lane 435: joins of words, eight to twenty runes, under the fault-tolerant screen.

Three families were excluded rigidly.  K-EX-33 took phrases of eight to twenty-four runes from the external corpora and scored
an eighty-rune prefix at a fixed phase; K-EX-34 took two- and three-word joins of the book's forty-one thematic words the same
way; K-INST-23 excluded periods up to twenty the same way.  All three assume the phase does not move, and the body's phase does
move - that is what its re-draws do.  So the joins are re-tried here on the screen that lets every window choose its phase, with
the bar the sweep itself sets: the best of all 594 823 321 six-rune keys on the same page.
"""
import glob
import json
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import cscreen  # noqa: E402
import lane_384_phrase_keys as l384  # noqa: E402
import lane_431_words as l431  # noqa: E402
import pscreen  # noqa: E402

N = 29
IDX = l384.IDX
SPANS = ((0, 2), (2, 4))
KEYS = os.path.join(os.path.dirname(HERE), "data", "keys")
MINLEN, MAXLEN = 8, 20


def vocabulary():
    """thematic words, the most frequent corpus words, and the single words lane 431 already built"""
    them, freq = [], {}
    path = os.path.join(KEYS, "thematic.txt")
    if os.path.exists(path):
        for w in re.findall(r"[A-Za-z]{3,20}", open(path, encoding="utf-8", errors="ignore").read()):
            r = l431.to_runes(w)
            if r and tuple(r) not in {tuple(t) for t in them}:
                them.append(tuple(r))
    for name in ("mabinogion.txt", "self_reliance.txt", "runepoem_translit.txt", "solved_plaintext.txt"):
        p = os.path.join(KEYS, name)
        if not os.path.exists(p):
            continue
        for w in re.findall(r"[A-Za-z]{3,20}", open(p, encoding="utf-8", errors="ignore").read()):
            r = l431.to_runes(w)
            if 3 <= len(r) <= 12:
                t = tuple(r)
                freq[t] = freq.get(t, 0) + 1
    top = [t for t, _ in sorted(freq.items(), key=lambda kv: -kv[1])[:400]]
    singles = [tuple(k) for k in l431.words()]
    return them, top, singles[:2000]


def joins(them, top, singles):
    keys, seen = [], set()

    def add(t):
        if MINLEN <= len(t) <= MAXLEN and t not in seen:
            seen.add(t)
            keys.append(t)

    for a in them:                              # thematic pairs and triples, the family K-EX-34 tried
        for b in them:
            add(a + b)
            for c in them:
                add(a + b + c)
    for a in top:                               # pairs of frequent corpus words
        for b in top:
            add(a + b)
    for a in singles:                           # a single word joined to a thematic one
        for b in them:
            add(a + b)
    return keys


def main():
    QLOG = pscreen.mixture()
    pages = l384.m277.parse_master()
    them, top, singles = vocabulary()
    ks = joins(them, top, singles)
    bylen = {}
    for k in ks:
        bylen.setdefault(len(k), []).append(k)
    print("join keys: %d, lengths %s" % (len(ks), sorted(bylen)), flush=True)
    out = {"keys": len(ks), "lengths": sorted(bylen), "pages": []}
    margins = []
    for path in sorted(glob.glob(os.path.join(HERE, "lane_417_page*_shard0.json"))):
        try:
            st = json.load(open(path))
        except Exception:
            continue
        if not st.get("complete") or not st.get("pool"):
            continue
        page = st["page"]
        ct = np.asarray([IDX[c] for c in pages[page - 1] if c in IDX], dtype=np.int64)
        best = (-1e18, None)
        for L, group in bylen.items():
            sc = cscreen.scores(ct, np.array(group, dtype=np.int32), QLOG, windows=4, spans=SPANS)
            j = int(np.argmax(sc))
            if float(sc[j]) > best[0]:
                best = (float(sc[j]), group[j])
        page_max = max(s for _, s in st["pool"])
        rec = {"page": page, "len": int(len(ct)), "join_best": round(best[0], 3),
               "join_key": l384.translit(np.array(best[1]))[:26], "page_sweep_max": round(page_max, 3),
               "margin": round(best[0] - page_max, 3)}
        out["pages"].append(rec)
        margins.append(rec["margin"])
        print("page %-4s len %-4d best join %8.3f (%s)  sweep max %8.3f  margin %+7.3f"
              % (page, len(ct), best[0], rec["join_key"], page_max, rec["margin"]), flush=True)
    if margins:
        out["margin_max"] = max(margins)
        print("\nbest margin of any join over the sweep's maximum: %+.3f" % max(margins), flush=True)
    json.dump(out, open(os.path.join(HERE, "lane_435_joins.json"), "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
