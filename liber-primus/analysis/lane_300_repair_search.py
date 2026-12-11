"""Lane 300: the repair-aware key search, over every page that resists.

Lane 299 built a decoder that reads a page whose repeats were repaired: at each position it
takes either the honest branch (p = c(i) - k) or the repaired one (p = c(i-1) - k), and on a
simulated page carrying the block's own repair rate it recovered all thirteen key slots and
0.808 of the plaintext, where the naive decoder recovered 0.059.  That is the first decoder
in this project that can survive the observed mechanism.

This lane runs it over the whole unsolved block: lengths 11 and 13, random restarts with
coordinate ascent, every candidate verified by the repair-aware dynamic program, and every
page's best candidate certified by long-word coverage (K-COR-52).  Resumable, one file per
run, results appended as pages finish.

Two controls, both already on the record: the koan pages must be recovered (EXP-292), and
the repair decoder's scores run higher than the plain decoder's (-2.561 against -2.693 on the
same page), so the line for a candidate is drawn from the certificate, not the score.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402
from lane_289_key_search import render  # noqa: E402
from lane_293_certificate import lexicon  # noqa: E402
from lane_295_word_certificate import longcov  # noqa: E402
from lane_299_repair_decoder import climb, dp_repair  # noqa: E402

READABLE = {1, 4, 5, 6, 7, 8, 9, 10, 11, 12, 15, 73}
LENGTHS = [11, 13]
OUT = "lane_300_repair_search.json"


def main():
    TAB = m264.bigram_table()
    LOG = TAB.reshape(29, 29).astype(np.float64)
    lex = lexicon()
    pages = m277.parse_master()
    IDX = m277.IDX
    state = {}
    if os.path.exists(OUT):
        state = json.load(open(OUT, encoding="utf-8"))
    for n, txt in enumerate(pages, start=1):
        if n in READABLE or len(txt) < 40 or str(n) in state:
            continue
        c = np.array([IDX[ch] for ch in txt], dtype=np.int32)
        rng = np.random.RandomState(3301 + n)
        best = (-1e9, None, None, None)
        for L in LENGTHS:
            s, key, path = climb(c, L, LOG, rng)
            if s > best[0]:
                best = (s, key, path, L)
        text = render(best[2])
        cov, w = longcov(text, lex)
        state[str(n)] = {"runes": int(len(c)), "L": best[3], "key": best[1],
                         "score": round(best[0], 4), "cert": round(cov, 3),
                         "long_words": w[:10], "text": text[:80]}
        with open(OUT, "w", encoding="utf-8") as fh:
            json.dump(state, fh, ensure_ascii=False, indent=1)
        print(n, state[str(n)]["score"], state[str(n)]["L"], state[str(n)]["cert"],
              " ".join(w[:5]), flush=True)
    order = sorted(state.items(), key=lambda kv: -kv[1]["cert"])
    print("BY CERTIFICATE", [(k, v["cert"], v["score"]) for k, v in order[:8]])
    print("WITH LONG WORDS", [(k, v["long_words"]) for k, v in order if v["long_words"]][:8])
    return 0


if __name__ == "__main__":
    sys.exit(main())
