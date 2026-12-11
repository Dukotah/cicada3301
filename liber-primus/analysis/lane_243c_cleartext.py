"""Lane 243c - doublet rate on the CLEARTEXT pages.

The cleartext pages are English written directly in runes.  English has
adjacent equal letters in about 6.6 % of pairs, so those pages are a control
that needs no cipher model at all:

  rate ~6 %   the transcription and the printing preserve doubled glyphs
              -> the deficit on the enciphered pages is produced by the cipher
  rate ~1 %   doubles are missing even where nothing was enciphered
              -> a merge (transcriber or printer) or a homophonic encoding

Control: the same measurement on English text mapped one-to-one into the
Gematria alphabet, so the comparison is runes-to-runes, not letters.
"""
import os
import random
import re

LP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(LP, "data", "krisyotam_runes.txt")

# Gematria Primus 2013, rune -> Latin
GEM = {
    "ᚠ": "F", "ᚢ": "U", "ᚦ": "TH", "ᚩ": "O", "ᚱ": "R", "ᚳ": "C", "ᚷ": "G",
    "ᚹ": "W", "ᚻ": "H", "ᚾ": "N", "ᛁ": "I", "ᛄ": "J", "ᛇ": "EO", "ᛈ": "P",
    "ᛉ": "X", "ᛋ": "S", "ᛏ": "T", "ᛒ": "B", "ᛖ": "E", "ᛗ": "M", "ᛚ": "L",
    "ᛝ": "NG", "ᛟ": "OE", "ᛞ": "D", "ᚪ": "A", "ᚫ": "AE", "ᚣ": "Y",
    "ᛠ": "IA", "ᛡ": "IO",
}
RSET = set(GEM)


def runes_only(t):
    return "".join(c for c in t if c in RSET)


def dbl(s):
    return sum(1 for i in range(len(s) - 1) if s[i] == s[i + 1])


def rate(s):
    n = len(s) - 1
    return (dbl(s) / n if n else 0.0), dbl(s), n


def translit(s):
    return "".join(GEM.get(c, c) for c in s)


# English -> runes, best-effort, longest rune first
LAT2RUNE = {}
for r, lat in sorted(GEM.items(), key=lambda kv: -len(kv[1])):
    LAT2RUNE.setdefault(lat, r)


def to_runes(eng):
    eng = eng.upper()
    out = []
    i = 0
    keys = sorted(LAT2RUNE, key=len, reverse=True)
    while i < len(eng):
        for k in keys:
            if eng.startswith(k, i):
                out.append(LAT2RUNE[k])
                i += len(k)
                break
        else:
            i += 1
    return "".join(out)


def main():
    raw = open(SRC, encoding="utf-8").read()
    pages = [runes_only(p) for p in raw.split("%")]
    print("== transliterated page heads (cleartext pages read as English) ==")
    clear = []
    for i, p in enumerate(pages):
        if len(p) < 40:
            continue
        txt = translit(p)
        # crude English detector: share of letters inside common bigrams
        common = sum(txt.count(b) for b in ("TH", "HE", "IN", "ER", "AN", "RE", "ON", "AT", "EN", "ND", "OU", "EA"))
        score = common / max(len(txt) / 2.0, 1)
        if score > 0.5:
            clear.append(i)
        print(f"  seg {i:2d} n={len(p):4d} eng-hits {score:.2f}  {txt[:56]}")
    print(f"\ncleartext candidates: {clear}")

    tot_p = tot_d = 0
    print("\n== doublet rate on cleartext candidates ==")
    for i in clear:
        r, d, n = rate(pages[i])
        print(f"  seg {i:2d}: {d} / {n} pairs = {100*r:.2f} %")
        tot_d += d
        tot_p += n
    print(f"  combined: {tot_d} / {tot_p} = {100*tot_d/max(tot_p,1):.2f} %")

    kjv = open(os.path.join(LP, "data", "kjv.txt"), encoding="utf-8", errors="ignore").read()
    kjv = re.sub(r"[^A-Za-z ]", " ", kjv).upper()
    eng = to_runes(kjv)
    r, d, n = rate(eng)
    print(f"  control KJV in runes: {d} / {n} pairs = {100*r:.2f} %")

    # random-English null: shuffle the cleartext rune multiset
    rnd = random.Random(1337)
    xs = []
    for i in clear:
        chars = list(pages[i])
        for _ in range(200):
            rnd.shuffle(chars)
            xs.append(dbl("".join(chars)) / (len(chars) - 1))
    m = sum(xs) / len(xs)
    print(f"  shuffle null for those pages: {100*m:.2f} %")


if __name__ == "__main__":
    main()
