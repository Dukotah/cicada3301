"""Is page 2's monogram excess a repeated phrase, and does any other unit of the book show the same?

Lane 350 found page 2's monogram non-uniform at Bonferroni p = 1.4e-5 (chi 83.1 on 28 df under a block-frequency null),
with the excess spread over six runes and no position clustering - so not a clear header and not a key period.  Two
mechanisms remain: the page carries a phrase repeated many times (a spike that survives any additive or substitution
cipher), or the page is a unit of a different size than the master's page delimiter believes it is (two or three
sources of text merged under one %).  They separate cheaply.  A repeated phrase leaves long repeated substrings; a
merged unit leaves a monogram that is the mixture of two flat ones and hence flatter, not spikier.  This measures the
repeated-substring mass of every page and, for contrast, of the known-clear and known-enciphered pages.
"""
import json
import os
import sys
from collections import Counter

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402

N = 29
CLEARTEXT = {1, 4, 5, 6, 7, 8, 9, 10, 11, 12, 15, 73}


def repeat_profile(text, k):
    """excess mass carried by substrings that occur more than once, for word length k"""
    c = Counter(text[i:i + k] for i in range(len(text) - k + 1))
    repeated = sum(v for v in c.values() if v > 1)
    top = c.most_common(3)
    return repeated, len(text) - k + 1, top


def main():
    pages = m277.parse_master()
    out = {"pages": {}}
    for n, text in enumerate(pages, start=1):
        if len(text) < 40:
            continue
        row = {"n": len(text), "clear": n in CLEARTEXT}
        for k in (3, 4, 5):
            rep, tot, top = repeat_profile(text, k)
            row["repeat_%d" % k] = round(rep / tot, 3) if tot else 0.0
            if k == 4:
                row["top4"] = [[s, c] for s, c in top]
        out["pages"][str(n)] = row

    rep4 = {n: r["repeat_4"] for n, r in out["pages"].items()}
    order = sorted(rep4, key=lambda n: -rep4[n])
    out["ranking_repeat4"] = order[:8]
    print("page 2 profile:", out["pages"]["2"], flush=True)
    print("clear-page repeat4 mean: %.3f   enciphered mean: %.3f" % (
        np.mean([r["repeat_4"] for r in out["pages"].values() if r["clear"]]),
        np.mean([r["repeat_4"] for r in out["pages"].values() if not r["clear"]])), flush=True)
    print("highest repeat4:", [(n, rep4[n]) for n in order[:8]], flush=True)
    print("page 2 top 4-grams:", out["pages"]["2"]["top4"], flush=True)

    # where do page 2's repeated 4-grams sit?  a phrase repeated in place clusters; a shared vocabulary does not.
    text = pages[1]
    c = Counter(text[i:i + 4] for i in range(len(text) - 3))
    dense = [s for s, v in c.items() if v >= 3]
    pos = {}
    for s in dense[:6]:
        idx, start = [], text.find(s)
        while start >= 0:
            idx.append(start)
            start = text.find(s, start + 1)
        pos[s] = {"count": len(idx), "positions": idx[:12],
                  "rune_names": [m277.STD.index(ch) for ch in s]}
    out["page2_dense4"] = pos
    print("page 2 4-grams with >=3 hits:", json.dumps(pos, ensure_ascii=False), flush=True)

    with open(os.path.join(m264.LP, "analysis", "lane_352_page2_repeats.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
