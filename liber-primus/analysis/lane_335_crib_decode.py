"""Lane 335: decode 14.jpg and compare with the English the corpus prints beside it.

Lanes 328-334 showed that *encoding* the corpus's printed English does not reproduce the page.  That is a
statement about the printed English, not necessarily about the cipher: the printed text is a translation
- it writes LESSION for LESSON, splits CIRCUMFERENCE across a line break, and punctuates where runes cannot -
so its letter count need not equal the page's rune count, and one missing letter shifts every later key
position.

The decode direction has no such problem.  Reading the page with the stated key, the sign the corpus gives,
the escape rule and the right phase recovers the plaintext *runes* exactly, position by position, and they
can then be compared with the printed English as a text rather than as arithmetic.  This lane does that and
reports how many edit operations separate the two, which is the honest measure of how well the crib is
verified: if the answer is a handful, the convention is right and the printed translation is the imperfect
half; if it is large, something in the convention is wrong.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_277_master_gpos as m277  # noqa: E402
import lane_285_vigenere_check as m285  # noqa: E402
from lane_333_crib_corpus_runes import corpus_runes  # noqa: E402

N = 29
KEYLEN = len(m285.KEY)
VOW = set("AEIOUY")


def decode(c, phase, sign, f_skips_key):
    p, s = [], 0
    for x in c:
        if x == 0:
            p.append(0)
            if not f_skips_key:
                s += 1
            continue
        p.append((x - sign * m285.KEY[(s + phase) % KEYLEN]) % N)
        s += 1
    return p


def render_tokens(idx, space_marker=None):
    return "".join(m277.STD[i] for i in idx)


def edits(a, b, limit=400):
    """Levenshtein distance with unit costs, capped"""
    la, lb = len(a), len(b)
    prev = list(range(lb + 1))
    for i in range(1, la + 1):
        cur = [i] + [0] * lb
        for j in range(1, lb + 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a[i - 1] != b[j - 1]))
        prev = cur
    return prev[lb]


def main():
    got = corpus_runes()
    IDX = m277.IDX
    c = [IDX[ch] for ch in got["14_runes"]]
    printed = m285.to_idx(got["plain_blocks"][0])
    out = {"cipher_runes": len(c), "printed_plain_runes": len(printed), "phases": {}}
    best = None
    for sign in (-1, 1):
        for phase in range(KEYLEN):
            for f_skips_key in (True, False):
                for off in range(0, 13):
                    q = decode(c[off:], phase, sign, f_skips_key)
                    d = edits(q, printed)
                    out["phases"]["%d_%d_%s_%d" % (sign, phase, f_skips_key, off)] = d
                    if best is None or d < best[0]:
                        best = (d, sign, phase, f_skips_key, q, off)
    d, sign, phase, f_skips_key, q, off = best
    out["best"] = {"sign": sign, "phase": phase, "f_skips_key": f_skips_key, "offset": off,
                   "edit_distance": d, "of": len(printed), "decoded_len": len(q),
                   "rate": round(d / len(printed), 3),
                   "decoded_head": "".join(m277.STD[i] for i in q[:80]),
                   "printed_head": got["plain_blocks"][0][:100]}
    print(json.dumps(out["best"], ensure_ascii=False, indent=1), flush=True)
    print("rune text:", render_tokens(q[:120]), flush=True)

    # the F-escape positions: how many literal F runes the page carries
    out["literal_F_runes"] = sum(1 for x in c if x == 0)
    with open(os.path.join(m277.LP, "analysis", "lane_335_crib_decode.json"), "w",
              encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
