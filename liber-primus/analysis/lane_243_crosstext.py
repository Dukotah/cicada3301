"""Lane 243 - is the doublet deficit a transcription artifact?

K-OPEN-14 asks whether the 86 doublets in 12901 pairs (0.67 %) are a real
property of the printed text or the result of a transcriber merging two
identical glyphs into one.  A merge is a hypothesis about the *transcription*,
so it is decided by comparing independent transcriptions of the same book:
three are in tree.

  canon   data/krisyotam_runes.txt      (used by the whole pipeline)
  relikd  data/sources/relikd_p*.txt    (independent, different delimiters)
  scream  data/scream314_lp.md          (independent markdown transcription)

If one transcriber merged doubles and another did not, their doublet rates
differ by a large factor and the doublet positions do not agree.  If both
report ~0.67 % at the same positions, the printed text really lacks them.

Method
  1. extract the rune stream from each source,
  2. doublet rate = #{i : s[i] == s[i+1]} / (len(s) - 1), plus a shuffle null,
  3. align canon to each other source with difflib on the rune streams and,
     inside matched blocks only, compare the doublet masks position by
     position: concordance, source-A-only, source-B-only.
"""
import difflib
import os
import random
import re
import sys
import unicodedata

LP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(LP, "data")

RUNES = "ᚠᚢᚦᚩᚱᚳᚷᚹᚻᚾᛁᛄᛇᛈᛉᛋᛏᛒᛖᛗᛚᛝᛟᛞᚪᚫᚣᛠᛡᛢᛣᛥᛦᛧᛨᚴᛅ"
RSET = set(RUNES)


def runes_only(text):
    return "".join(ch for ch in text if ch in RSET)


def load_canon():
    raw = open(os.path.join(SRC, "krisyotam_runes.txt"), encoding="utf-8").read()
    pages = raw.split("%")
    return runes_only(raw), [runes_only(p) for p in pages]


def load_relikd():
    d = os.path.join(SRC, "sources")
    parts = []
    for name in sorted(os.listdir(d)):
        if name.startswith("relikd_p") and name.endswith(".txt"):
            parts.append(open(os.path.join(d, name), encoding="utf-8").read())
    raw = "\n".join(parts)
    return runes_only(raw), [runes_only(p) for p in raw.split("\n\n\n")]


def load_scream():
    raw = open(os.path.join(SRC, "scream314_lp.md"), encoding="utf-8").read()
    # rune-bearing page blocks: keep only lines that are mostly runes
    out = []
    for line in raw.splitlines():
        s = "".join(ch for ch in line if ch in RSET)
        letters = sum(1 for ch in line if ch.isalpha() or ch in RSET)
        if s and letters and len(s) / max(letters, 1) > 0.5:
            out.append(s)
    stream = "".join(out)
    return stream, [stream]


def dbl(s):
    return sum(1 for i in range(len(s) - 1) if s[i] == s[i + 1])


def rate(s):
    n = len(s) - 1
    return (dbl(s) / n if n > 0 else 0.0), n


def shuffle_null(s, trials=200, seed=1337):
    rnd = random.Random(seed)
    chars = list(s)
    xs = []
    for _ in range(trials):
        rnd.shuffle(chars)
        r = dbl("".join(chars)) / (len(chars) - 1)
        xs.append(r)
    m = sum(xs) / len(xs)
    sd = (sum((x - m) ** 2 for x in xs) / (len(xs) - 1)) ** 0.5
    return m, sd


def compare(a, b, min_block=50, label=""):
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    both = only_a = only_b = 0
    pairs = 0
    # offsets inside matched blocks
    for blk in sm.get_matching_blocks():
        if blk.size < min_block:
            continue
        xa, xb, n = blk.a, blk.b, blk.size
        for i in range(n - 1):
            pairs += 1
            da = a[xa + i] == a[xa + i + 1]
            db = b[xb + i] == b[xb + i + 1]
            if da and db:
                both += 1
            elif da:
                only_a += 1
            elif db:
                only_b += 1
    print(f"  align {label}: {pairs} aligned rune pairs, "
          f"both {both} ({100*both/max(pairs,1):.2f} %), A-only {only_a}, B-only {only_b}")
    if both:
        jac = both / (both + only_a + only_b)
        print(f"    Jaccard of doublet positions {jac:.3f}")
    return pairs, both, only_a, only_b


def main():
    canon_s, canon_pages = load_canon()
    rel_s, rel_pages = load_relikd()
    scr_s, _ = load_scream()
    print("== rune streams ==")
    for name, s in (("canon", canon_s), ("relikd", rel_s), ("scream", scr_s)):
        r, n = rate(s)
        print(f"  {name:7s} runes {len(s):6d}  doublets {dbl(s):4d}  pairs {n:6d}  rate {100*r:.3f} %")

    m, sd = shuffle_null(canon_s)
    print(f"  shuffle null on canon: {100*m:.3f} % +- {100*sd:.3f} "
          f"(z of canonical rate {(rate(canon_s)[0]-m)/sd:+.1f})")

    print("== position-level agreement (matched blocks only) ==")
    compare(canon_s, rel_s, label="canon vs relikd")
    compare(canon_s, scr_s, label="canon vs scream")


if __name__ == "__main__":
    main()
