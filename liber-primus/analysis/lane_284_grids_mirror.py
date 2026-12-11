"""Lane 284: the two 5x5 grids, and the mirror between 1033 and 3301.

Correction to what lane 276 found: the second grid is not on page 16 - it is the
table of page 05.jpg, and its cells are *words* (SHADOWS, AETHEREAL, BUFFERS, VOID,
CARNAL, OBSCURA, FORM, MOBIUS, ANALOG, MOURNFUL, CABAL) mixed with numbers, every
line summing to 1033 in Gematria values.  That page also carries the sentence the
totient cipher of K-COR-34 answers to: THE PRIMES ARE SACRED / THE TOTIENT FUNCTION
IS SACRED / ALL THINGS SHOULD BE ENCRYPTED.

Its constant 1033 is the digit reversal of the page-16 square's 3301, and both are
prime.  This lane therefore tests the reversal as an operation rather than a
curiosity: every reading below is done on the values as printed and on their
digit-reversed form, scored with the English rune-bigram table, in five traversals.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402

# page 05.jpg, as printed (words and numbers); values in Gematria Primus
P5_WORDS = [
    [272, 138, "SHADOWS", 131, 151],
    ["AETHEREAL", "BUFFERS", "VOID", "CARNAL", 18],
    [226, "OBSCURA", "FORM", 245, "MOBIUS"],
    [18, "ANALOG", "VOID", "MOURNFUL", "AETHEREAL"],
    [151, 131, "CABAL", 138, 272],
]
# the value matrix, which the corpus says is the same as the OOB data
P5_VALUES = [[272, 138, 341, 131, 151],
             [366, 199, 130, 320, 18],
             [226, 245, 91, 245, 226],
             [18, 320, 130, 199, 366],
             [151, 131, 341, 138, 272]]
P16_VALUES = [[434, 1311, 312, 278, 966],
              [204, 812, 934, 280, 1071],
              [626, 620, 809, 620, 626],
             [1071, 280, 934, 812, 204],
              [966, 278, 312, 1311, 434]]


def rev(v):
    return int(str(v)[::-1])


def traversals(g):
    flat = [g[i][j] for i in range(5) for j in range(5)]
    bous = [g[i][j] for i in range(5) for j in (range(5) if i % 2 == 0 else range(4, -1, -1))]
    return {"rowmajor": flat, "boustrophedon": bous,
            "transposed": [g[j][i] for i in range(5) for j in range(5)]}


def main():
    TAB = m264.bigram_table()
    LOG = TAB.reshape(29, 29)
    out = {"grids": {}, "arithmetic": {}}

    for name, g in (("p5_values", P5_VALUES), ("p16_values", P16_VALUES)):
        rows = [sum(r) for r in g]
        cols = [sum(g[i][j] for i in range(5)) for j in range(5)]
        out["arithmetic"][name] = {"rows": rows, "cols": cols,
                                   "diag": [sum(g[i][i] for i in range(5)),
                                            sum(g[i][4 - i] for i in range(5))]}
        rec = {}
        for tname, flat in traversals(g).items():
            for label, seq in (("mod29", [v % 29 for v in flat]),
                               ("rev_mod29", [rev(v) % 29 for v in flat]),
                               ("rev_divmod29", [rev(v) // 29 % 29 for v in flat] +
                                [rev(v) % 29 for v in flat])):
                arr = np.asarray(seq, dtype=np.int32)
                rec[f"{tname}:{label}"] = {
                    "score": round(float(LOG[arr[:-1], arr[1:]].mean()), 3),
                    "text": "".join(m264.STD[x] for x in arr)}
        out["grids"][name] = rec

    # the mirror relation itself
    out["mirror"] = {
        "3301_reversed": rev(3301), "1033_reversed": rev(1033),
        "both_prime": [all(3301 % d for d in range(2, 58)), all(1033 % d for d in range(2, 33))],
        "p16_distinct_reversed": sorted({rev(v) for r in P16_VALUES for v in r}),
        "p5_distinct": sorted({v for r in P5_VALUES for v in r}),
        "p5_once_from_words_only": sorted({341, 366, 199, 130, 320, 226, 91, 245, 18}),
    }
    # do the word values of page 5, digit-reversed, meet page 16's values?
    p16 = {v for r in P16_VALUES for v in r}
    p5 = {v for r in P5_VALUES for v in r}
    out["mirror"]["p5_rev_hits_in_p16"] = sorted({rev(v) for v in p5} & p16)
    out["mirror"]["p16_rev_hits_in_p5"] = sorted({rev(v) for v in p16} & p5)

    print(json.dumps(out, ensure_ascii=False, indent=1))
    with open(os.path.join(m264.LP, "analysis", "lane_284_grids_mirror.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
