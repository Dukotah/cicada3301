"""R49-W2: is LP2's printed word-length sequence copied from any text in the library (as its plaintext in order, or
as lengths borrowed from a key text)? Generic exact-run search: every 14-gram of LP2's 2,896 printed lengths (rune
counts, GP rule R-A) against every 14-gram of every library text's word lengths, matches extended both ways.

Chance level (computed, not assumed): sum_l p_l^2 of the LP2 length distribution per word; expected random 14-run
matches = (#LP2 14-grams) x (#text 14-grams) x q^14, reported per text. Round 8 SKELETON (C-01) searched only
pride + moby (R45-I1 not_covered).

    python run.py   -> results.json
"""
import glob
import json
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(LP, "analysis", "round45", "W1-spaces"))
import w1lib as W     # noqa: E402

K = 14


def main():
    lp2 = [w["len"] for w in W.load_lp2()[1]]
    a = np.array(lp2)
    p = np.bincount(a) / len(a)
    q = float((p ** 2).sum())
    grams = {}
    for i in range(len(a) - K + 1):
        grams.setdefault(tuple(a[i:i + K]), []).append(i)
    D = os.path.join(LP, "data")
    fs = sorted(glob.glob(os.path.join(D, "keys", "*.txt")) + glob.glob(os.path.join(D, "keys", "armada18", "*.txt"))
                + glob.glob(os.path.join(D, "keys", "armada19", "*.txt")) + glob.glob(os.path.join(D, "*.txt"))
                + glob.glob(os.path.join(LP, "analysis", "bookcipher", "books", "*.txt"))
                + glob.glob(os.path.join(LP, "analysis", "latin", "*.txt")))
    res = {"K": K, "q_per_word": q, "lp2_words": len(a), "texts": []}
    tot_exp = 0.0
    for f in fs:
        if "quadgram" in f:
            continue
        t = W.clean_text(open(f, encoding="utf-8", errors="ignore").read())
        L = [len(W.to_runes(m.group().replace("'", ""))) for m in re.finditer(r"[A-Za-z]+(?:'[A-Za-z]+)*", t)]
        L = [x for x in L if x]
        b = np.array(L)
        best = (0, None, None)
        hits = 0
        for j in range(len(b) - K + 1):
            g = tuple(b[j:j + K])
            if g in grams:
                for i in grams[g]:
                    hits += 1
                    s, e = 0, K
                    while i - s - 1 >= 0 and j - s - 1 >= 0 and a[i - s - 1] == b[j - s - 1]:
                        s += 1
                    while i + e < len(a) and j + e < len(b) and a[i + e] == b[j + e]:
                        e += 1
                    if s + e > best[0]:
                        best = (s + e, i - s, j - s)
        exp = (len(a) - K + 1) * max(0, len(b) - K + 1) * q ** K
        tot_exp += exp
        res["texts"].append(dict(text=os.path.relpath(f, LP).replace("\\", "/"), words=len(b), hits14=hits,
                                 expected14=exp, longest_run=best[0], lp2_word=best[1], text_word=best[2]))
        print(os.path.basename(f), len(b), "hits", hits, "exp %.3f" % exp, "longest", best[0], flush=True)
    res["total_expected14"] = tot_exp
    res["total_hits14"] = sum(t["hits14"] for t in res["texts"])
    json.dump(res, open(os.path.join(HERE, "results.json"), "w"), indent=1)
    print("TOTAL hits", res["total_hits14"], "expected", round(tot_exp, 3))


if __name__ == "__main__":
    main()
