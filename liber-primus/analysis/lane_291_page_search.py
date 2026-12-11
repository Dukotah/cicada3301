"""Lane 291: the calibrated escape-aware key search, pointed at every page that resists.

Lane 290 established the operating point on a page whose answer we know: random
restarts over the escape-aware decoder recover the koan page's 13-slot key to 12/13
slots and reproduce the plaintext, scoring -2.95 where the true key scores -2.75,
while the same search on a shuffled copy of the page stays at -3.66.  So a page
scoring above -3.10 is a decryption candidate and anything below -3.4 is noise.

This lane applies exactly that procedure to every master page that EXP-282 found
unreadable, for key lengths 1..13, and verifies each page's best candidate with the
full dynamic program.  It is resumable: results are written per page as they finish.

The expectation, from K-COR-40 (the corpus has the plaintext-F rate of a random rune,
not the 5.9% of the book's own Vigenere page), is a clean negative.  Running it turns
that expectation into evidence.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402
from lane_289_key_search import dp_decode, greedy_decode, render  # noqa: E402

SOLVED = -3.10
NOISE = -3.40
MAXL = 13
RESTARTS = 3
SWEEPS = 2
OUT = "lane_291_page_search.json"


def climb(c, L, LOG, rng, restarts, sweeps):
    best = (-1e9, None)
    for _ in range(restarts):
        key = [int(rng.randint(29)) for _ in range(L)]
        s = greedy_decode(c, key, LOG)[0]
        for _ in range(sweeps):
            improved = False
            for j in range(L):
                cur = key[j]
                for v in range(29):
                    key[j] = v
                    t = greedy_decode(c, key, LOG)[0]
                    if t > s + 1e-9:
                        s, cur, improved = t, v, True
                key[j] = cur
            if not improved:
                break
        sdp, path = dp_decode(c, key, LOG)
        if sdp > best[0]:
            best = (sdp, key, path)
    return best


def main():
    TAB = m264.bigram_table()
    LOG = TAB.reshape(29, 29).astype(np.float64)
    pages = m277.parse_master()
    IDX = m277.IDX
    readable = {1, 4, 5, 6, 7, 8, 9, 10, 11, 12, 15, 73}
    state = {}
    if os.path.exists(OUT):
        state = json.load(open(OUT, encoding="utf-8"))
    rng = np.random.RandomState(3301)
    for n, txt in enumerate(pages, start=1):
        if n in readable or len(txt) < 40:
            continue
        if str(n) in state:
            continue
        c = np.array([IDX[ch] for ch in txt], dtype=np.int32)
        best = (-1e9, None, None)
        for L in range(1, MAXL + 1):
            cand = climb(c, L, LOG, rng, RESTARTS, SWEEPS)
            if cand[0] > best[0]:
                best = cand
        state[str(n)] = {"runes": int(len(c)), "L": len(best[1]), "key": best[1],
                         "dp": round(best[0], 4), "text": render(best[2][:80]),
                         "solved": bool(best[0] > SOLVED)}
        with open(OUT, "w", encoding="utf-8") as fh:
            json.dump(state, fh, ensure_ascii=False, indent=1)
        print(n, state[str(n)]["dp"], state[str(n)]["L"], state[str(n)]["solved"],
              state[str(n)]["text"], flush=True)
    scores = sorted((v["dp"], k) for k, v in state.items())
    print("PAGES", len(state), "BEST", scores[-5:], "WORST", scores[:3])
    print("SOLVED", [k for k, v in state.items() if v["solved"]])
    return 0


if __name__ == "__main__":
    sys.exit(main())
