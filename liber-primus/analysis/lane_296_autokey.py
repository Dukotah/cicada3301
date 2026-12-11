"""Lane 296: is the unsolved text autokeyed from the book's own plaintext?

The book's one verified Vigenere page is keyed by a word.  The pages after it are not
keyed by any word this project can name (K-COR-47), and a single repeating key of length
1..15 does not decrypt them (K-COR-49).  The remaining classical design that behaves
exactly like that is the autokey: the key is the plaintext itself, taken at a fixed lag,

    p_i = c_i - p_{i-lag}  mod 29

which no amount of key guessing can break, and which an author who signs everything with
primes would naturally seed with a prime lag.  A self-keying design also explains why the
readable pages are readable: they need no key at all.

This lane tests it.  For every page and every lag 1..30 the page is decoded with the
plaintext as its own key, under four seeds: zeros, and where the page follows the book's
own cleartext, that cleartext's tail, and the same two with the sign of the shift reversed.
The only thing that can survive is a decode that reads as English.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402
from lane_289_key_search import TXT  # noqa: E402
from lane_295_word_certificate import longcov  # noqa: E402
from lane_293_certificate import lexicon  # noqa: E402

HIT = -3.5
LAGS = list(range(1, 31))


def autokey(c, lag, LOG, seed=None, sign=1):
    n = len(c)
    p = [0] * n
    seed = list(seed or [])
    prev = [seed[i] if i < len(seed) else 0 for i in range(lag)]
    for i in range(n):
        keystream = prev[-lag] if len(prev) >= lag else 0
        p[i] = (int(c[i]) - sign * keystream) % 29
        prev.append(p[i])
    tot = sum(LOG[p[i - 1], p[i]] for i in range(1, n))
    return tot / max(1, n - 1), p


def main():
    TAB = m264.bigram_table()
    LOG = TAB.reshape(29, 29).astype(np.float64)
    pages = m277.parse_master()
    IDX = m277.IDX
    lex = lexicon()
    readable = {1, 4, 5, 6, 7, 8, 9, 10, 11, 12, 15, 73}
    out = {"lags": LAGS, "threshold": HIT, "controls": {}, "pages": {}}

    # control: an autokeyed text must come back.  Take the koan page's plaintext, autokey
    # it with lag 13, and ask the same decoder for it back.
    kp = json.load(open(os.path.join(m264.LP, "analysis", "lane_292_deep_check.json"),
                        encoding="utf-8"))["pages"]["14"]["best_key"]
    pages_ids = [IDX[ch] for ch in pages[13]]
    from lane_289_key_search import dp_decode
    plain = dp_decode(np.array(pages_ids, dtype=np.int32), kp, LOG)[1]
    for lag in (7, 13, 23):
        enc = []
        for i in range(len(plain)):
            k = plain[i - lag] if i >= lag else 0
            enc.append((plain[i] + k) % 29)
        s, back = autokey(np.array(enc, dtype=np.int32), lag, LOG)
        out["controls"]["lag%d" % lag] = {
            "score": round(s, 4),
            "recovered": back[:len(plain)] == plain[:len(back)],
            "text": "".join(TXT[x] for x in back[:60])}
    s_chance, back_chance = autokey(np.array(pages_ids, dtype=np.int32), 13, LOG)
    out["controls"]["unkeyed_page14_lag13"] = {"score": round(s_chance, 4),
                                               "text": "".join(TXT[x] for x in back_chance[:60])}

    for n, txt in enumerate(pages, start=1):
        if n in readable or len(txt) < 40:
            continue
        c = np.array([IDX[ch] for ch in txt], dtype=np.int32)
        seeds = [("zero", None)]
        if n - 1 in readable:
            tail = [IDX[ch] for ch in pages[n - 2]][-40:]
            seeds.append(("prevpage", tail))
        best = (-1e9, None)
        for name, seed in seeds:
            for sign in (1, -1):
                for lag in LAGS:
                    s, p = autokey(c, lag, LOG, seed, sign)
                    if s > best[0]:
                        best = (s, {"seed": name, "sign": sign, "lag": lag, "path": p})
        text = "".join(TXT[x] for x in best[1]["path"])
        cov, w = longcov(text, lex)
        out["pages"][str(n)] = {"runes": int(len(c)), "score": round(best[0], 4),
                                "best": {"seed": best[1]["seed"], "sign": best[1]["sign"],
                                         "lag": best[1]["lag"]},
                                "text": text[:80], "long_words": w[:8],
                                "hit": bool(best[0] > HIT)}
    order = sorted(out["pages"].items(), key=lambda kv: -kv[1]["score"])
    out["best_pages"] = [[k, v["score"], v["best"]] for k, v in order[:6]]
    out["hits"] = [k for k, v in out["pages"].items() if v["hit"]]
    print(json.dumps({k: out[k] for k in ("controls", "best_pages", "hits")},
                     ensure_ascii=False, indent=1))
    with open(os.path.join(m264.LP, "analysis", "lane_296_autokey.json"), "w",
              encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
