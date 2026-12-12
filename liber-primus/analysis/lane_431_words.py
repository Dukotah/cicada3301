"""Lane 431: dictionary keys of every length, read by the fault-tolerant screen.

The map excludes a phrase key of eight to twenty-four runes (K-EX-33) with a rigid scorer over an eighty-rune prefix, and
excludes short periods rigidly (K-INST-23).  Both instruments assume the key's phase is fixed across the page, which the body's
own faults break: every interrupter, dropped rune or re-draw moves the phase by a step.  A dictionary word of six to thirteen
runes under that fault is therefore not excluded by anything, and it is cheap to try - a few thousand words against fifty-six
blocks costs seconds now that the screen is compiled.

The bar is strict and needs no new calibration: a word key has to beat the best of all 594 823 321 keys a page's sweep already
found.  Anything short of that is worse than a key the sweep has already rejected.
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
import pscreen  # noqa: E402

N = 29
IDX = l384.IDX
NAMES = l384.NAMES
SPANS = ((0, 2), (2, 4))
KEYS = os.path.join(os.path.dirname(HERE), "data", "keys")
SUBST = [("PH", "F"), ("CK", "C"), ("QU", "C"), ("GH", "G"), ("TH", "TH"), ("NG", "NG")]


def to_runes(word):
    """English word to runes: the book's orthography is U for V and C for K, and its runes carry a few digraphs"""
    w = re.sub(r"[^A-Z]", "", word.upper())
    for a, b in SUBST:
        w = w.replace(a, b)
    w = w.replace("V", "U").replace("K", "C").replace("Q", "C").replace("Z", "S").replace("X", "X")
    order = sorted(range(N), key=lambda i: -len(NAMES[i]))
    out, i = [], 0
    while i < len(w):
        for j in order:
            if w.startswith(NAMES[j], i):
                out.append(j)
                i += len(NAMES[j])
                break
        else:
            i += 1
    return out


def words():
    seen = set()
    for name in ("mabinogion.txt", "self_reliance.txt", "runepoem_translit.txt", "solved_plaintext.txt",
                 "words_expanded.txt", "thematic.txt"):
        path = os.path.join(KEYS, name)
        if not os.path.exists(path):
            continue
        try:
            text = open(path, encoding="utf-8", errors="ignore").read()
        except Exception:
            continue
        for tok in re.findall(r"[A-Za-z]{3,20}", text):
            seen.add(tok.upper())
    pages = l384.m277.parse_master()
    for n in sorted(l384.CLEARTEXT):
        for tok in pages[n - 1]:
            if isinstance(tok, str) and tok.isalpha():
                seen.add(tok.upper())
    keys, seen_runes = [], set()
    for w in seen:
        r = to_runes(w)
        if 5 <= len(r) <= 13:
            t = tuple(r)
            if t not in seen_runes:
                seen_runes.add(t)
                keys.append(r)
    return keys


def main():
    QLOG = pscreen.mixture()
    pages = l384.m277.parse_master()
    ks = words()
    Ls = sorted({len(k) for k in ks})
    print("dictionary keys: %d, lengths %s" % (len(ks), Ls), flush=True)
    out = {"keys": len(ks), "lengths": Ls, "pages": []}
    worst = []
    for path in sorted(glob.glob(os.path.join(HERE, "lane_417_page*_shard0.json"))):
        try:
            st = json.load(open(path))
        except Exception:
            continue
        if not st.get("complete") or not st.get("pool"):
            continue
        page = st["page"]
        ct = np.asarray([IDX[c] for c in pages[page - 1] if c in IDX], dtype=np.int64)
        bylen = {}
        for k in ks:
            bylen.setdefault(len(k), []).append(k)
        best = (-1e18, None)
        for L, group in bylen.items():
            arr = np.array(group, dtype=np.int32)
            sc = cscreen.scores(ct, arr, QLOG, windows=4, spans=SPANS)
            j = int(np.argmax(sc))
            if float(sc[j]) > best[0]:
                best = (float(sc[j]), group[j])
        page_max = max(s for _, s in st["pool"])
        rec = {"page": page, "len": int(len(ct)), "word_best": round(best[0], 3),
               "word_key": l384.translit(np.array(best[1])), "page_sweep_max": round(page_max, 3),
               "margin": round(best[0] - page_max, 3)}
        out["pages"].append(rec)
        worst.append(rec["margin"])
        print("page %-4s len %-4d best word %8.3f (%s)  sweep max %8.3f  margin %+7.3f"
              % (page, len(ct), best[0], rec["word_key"], page_max, rec["margin"]), flush=True)
    if worst:
        out["margin_max"] = max(worst)
        print("\nbest margin of any dictionary key over the sweep's maximum: %+.3f" % max(worst), flush=True)
    json.dump(out, open(os.path.join(HERE, "lane_431_words.json"), "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
