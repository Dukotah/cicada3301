"""Lane 285: the book's own Vigenere page, and the F-skip convention verified.

The corpus states that pages 14.jpg and 15.jpg are a Vigenere over the runes with
the 13-value key FIRFUMFERENFE, shifts 29, 19, 25, 29, 28, 10, 29, 11, 25, 11, 20,
29, 11, and - the part that matters - that "every clear text F is an F and needs to
be skipped".  That is the same convention K-COR-38 recovered from the AN END page
without being told it.

This lane checks the convention arithmetically on the book's own worked example: it
takes the ciphertext from the master, the plaintext from the corpus translation, and
tests whether c = p + shift[s] with the key index advancing only on runes that are
not a literal F reproduces the page exactly.  If it does, the convention is verified
on a second page and the crib is usable.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_277_master_gpos as m277  # noqa: E402

KEY = [29, 19, 25, 29, 28, 10, 29, 11, 25, 11, 20, 29, 11]
L2I = {"F": 0, "U": 1, "TH": 2, "O": 3, "R": 4, "C": 5, "K": 5, "G": 6, "W": 7, "H": 8,
       "N": 9, "I": 10, "J": 11, "EO": 12, "P": 13, "X": 14, "S": 15, "T": 16, "B": 17,
       "E": 18, "M": 19, "L": 20, "NG": 21, "OE": 22, "D": 23, "A": 24, "AE": 25, "Y": 26,
       "IA": 27, "EA": 28}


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


def corpus_plaintext():
    """the two translation blocks the markdown gives for 14.jpg and 15.jpg"""
    txt = open(os.path.join(m277.LP, "data", "scream314_lp.md"), encoding="utf-8").read()
    blocks = []
    for m in re.finditer(r"using a Vigenere cipher and key `FIRFUMFERENFE` yields:\s*\n(.*?)\nOutguess:", txt, re.S):
        blocks.append(m.group(1))
    out = []
    for b in blocks:
        lines = [ln.strip() for ln in b.splitlines() if ln.strip()]
        out.append(" ".join(lines))
    return " ".join(out)


def main():
    pages = m277.parse_master()
    IDX = m277.IDX
    c = [IDX[ch] for ch in pages[12]] + [IDX[ch] for ch in pages[13]]
    plain = corpus_plaintext()
    p = to_idx(plain)
    out = {"cipher_runes": len(c), "plain_rune_len": len(p), "key": KEY,
           "corpus_plaintext_head": plain[:120]}

    # encipher with the F-skip rule: a literal F is written as F and consumes no shift
    enc, s, skipped = [], 0, 0
    for x in p:
        if x == 0:
            enc.append(0)
            skipped += 1
        else:
            enc.append((x + KEY[s % len(KEY)]) % 29)
            s += 1
    out["shifts_consumed"] = s
    out["F_skipped"] = skipped
    out["exact"] = enc == c
    out["lengths_agree"] = len(enc) == len(c)

    # where do they diverge?
    diffs = [i for i in range(min(len(enc), len(c))) if enc[i] != c[i]]
    out["n_diffs"] = len(diffs)
    out["first_diffs"] = diffs[:12]
    if diffs:
        i0 = diffs[0]
        out["first_diff_detail"] = {
            "i": i0,
            "cipher": m277.STD[c[i0]] if i0 < len(c) else None,
            "expected_from_plain": m277.STD[enc[i0]] if i0 < len(enc) else None,
            "plain_at": m277.STD[p[i0]] if i0 < len(p) else None,
            "plain_ctx": "".join(m277.STD[x] for x in p[max(0, i0 - 10):i0 + 10]),
            "corpus_ctx": plain[max(0, i0 - 14):i0 + 14],
            "cipher_ctx": "".join(m277.STD[x] for x in c[max(0, i0 - 10):i0 + 10]),
        }
    # also test the opposite shift direction, for the record
    enc2, s2 = [], 0
    for x in p:
        if x == 0:
            enc2.append(0)
        else:
            enc2.append((x - KEY[s2 % len(KEY)]) % 29)
            s2 += 1
    out["opposite_direction_exact"] = enc2 == c

    print(json.dumps(out, ensure_ascii=False, indent=1))
    with open(os.path.join(m277.LP, "analysis", "lane_285_vigenere_check.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
