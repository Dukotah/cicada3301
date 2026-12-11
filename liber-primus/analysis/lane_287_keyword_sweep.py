"""Lane 287: Vigenere with F-skip, keyed by the book's own vocabulary, on LP2.

Lane 286 verified the book's second convention on its own worked example: pages
14/15.jpg decode to the koan at -2.739 (the cleartext level measured on the parable
page) with

    c = p + v(key rune) mod 29        (v = index of the key rune in the alphabet)
    a plaintext F is written as F and does not consume a key step,

and the corpus's published "shift" list is exactly -v.  So the author's second cipher
is a textbook Vigenere over rune indices with an escape, and the natural question is
whether the unsolved pages use the same scheme with another keyword.

This lane decodes every unsolved page with the escape-aware DP for each keyword in
the book's own vocabulary (the published key, the grid words of page 05, and the
phrases that page states), both key directions, and scores.  A hit is above -3.5;
the koan page under this same code scores -2.739.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402

THRESHOLD = -3.5
STD = m264.STD
L2I = {"F": 0, "U": 1, "TH": 2, "O": 3, "R": 4, "C": 5, "K": 5, "G": 6, "W": 7, "H": 8,
       "N": 9, "I": 10, "J": 11, "EO": 12, "P": 13, "X": 14, "S": 15, "T": 16, "B": 17,
       "E": 18, "M": 19, "L": 20, "NG": 21, "OE": 22, "D": 23, "A": 24, "AE": 25, "Y": 26,
       "IA": 27, "EA": 28}

FILES = ["relikd_p15-22.txt", "relikd_p23-26.txt", "relikd_p27-32.txt",
         "relikd_p33-39.txt", "relikd_p40-53.txt", "relikd_p54-55.txt"]

KEYWORDS = [
    "FIRFUMFERENFE",
    "THEPRIMESARESACRED", "THETOTIENTFUNCTIONISSACRED", "ALLTHINGSSHOULD BEENCRYPTED",
    "SOMEWISDOM", "KNOWTHIS", "PRIMES", "SACRED", "TOTIENT", "WISDOM",
    "CICADA", "INSTAR", "LIBERPRIMUS", "GEMATRIA", "PATIENCE", "CONSUMPTION",
    "DIVINITY", "CIRCUMFERENCE", "ENLIGHTENED", "PROGRAM", "REALITY",
    "SHADOWS", "AETHEREAL", "BUFFERS", "CARNAL", "OBSCURA", "FORM", "MOBIUS",
    "ANALOG", "MOURNFUL", "CABAL", "VOID", "PARABLE", "TUNNEL",
    "ONE", "THREE", "THIRTYTHREE", "THIRTYTHREEZEROONE", "THREEZEROONE",
    "DECRYPT", "ENCRYPT", "SECRET", "MESSAGE", "ANSWER", "TRUTH", "DEEPWEB",
]


def to_idx(text):
    t = "".join(ch for ch in text.upper() if ch.isalpha())
    out, i, keys = [], 0, sorted(L2I, key=len, reverse=True)
    while i < len(t):
        for k in keys:
            if t.startswith(k, i):
                out.append(L2I[k])
                i += len(k)
                break
        else:
            i += 1
    return out


def decode_skip(c, key, LOG, sign=-1, beam=6):
    states = {(0, 0): (0.0, [])}
    for cv in c:
        new = {}
        for (kp, prev), (sc, path) in states.items():
            p = (cv + sign * key[kp % len(key)]) % 29
            ns = sc + LOG[prev, p]
            k2 = ((kp + 1) % len(key), p)
            if k2 not in new or new[k2][0] < ns:
                new[k2] = (ns, path + [p])
            if cv == 0:
                ns2 = sc + LOG[prev, 0]
                k3 = (kp, 0)
                if k3 not in new or new[k3][0] < ns2:
                    new[k3] = (ns2, path + [0])
        by = {}
        for (kp, prev), v in new.items():
            by.setdefault(kp, []).append((v[0], prev, v[1]))
        states = {}
        for kp, lst in by.items():
            lst.sort(key=lambda t: -t[0])
            for sc, prev, path in lst[:beam]:
                states[(kp, prev)] = (sc, path)
    sc, path = max(states.values(), key=lambda v: v[0])
    return sc / (len(c) - 1), path


def main():
    TAB = m264.bigram_table()
    LOG = TAB.reshape(29, 29).astype(np.float64)
    out = {"threshold": THRESHOLD, "keywords": len(KEYWORDS), "pages": {}}
    for f in FILES:
        c = np.array(m264.runes(os.path.join(m264.LP, "data", "sources", f)), dtype=np.int32)
        if len(c) < 60:
            continue
        best = []
        for kw in KEYWORDS:
            key = to_idx(kw)
            if not key:
                continue
            for sign in (-1, 1):
                s, path = decode_skip(c, key, LOG, sign=sign)
                best.append({"keyword": kw, "sign": sign, "len": len(key),
                             "score": round(s, 4),
                             "text": "".join(STD[x] for x in path[:56])})
        best.sort(key=lambda r: -r["score"])
        out["pages"][f] = {"runes": int(len(c)), "top": best[:4],
                           "hit": bool(best[0]["score"] > THRESHOLD)}
    hits = [f for f, r in out["pages"].items() if r["hit"]]
    out["pages_with_english"] = hits
    print(json.dumps(out, ensure_ascii=False, indent=1))
    with open(os.path.join(m264.LP, "analysis", "lane_287_keyword_sweep.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0 if not hits else 2


if __name__ == "__main__":
    sys.exit(main())
