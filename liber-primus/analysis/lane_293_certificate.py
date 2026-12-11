"""Lane 293: a certificate for decodes, because the bigram score is not one.

K-COR-50: the rune-bigram table ranks candidates but cannot certify them - page 71's
best candidate outscores the book's own Vigenere page and reads nothing.  A decryption
has to be recognised by its words.

This lane builds the missing test from data this project already holds: the English of
the corpus's own translations (data/scream314_lp.md) becomes a lexicon, and a candidate
decode is rendered from runes to letters (standard transliteration, TH/NG/OE/EO/IA/EA
as digraphs) and scored by how many of its letters fall inside lexicon words, using a
dynamic program for the best segmentation - so a wrong segmentation cannot depress a
true text, and an accidental short word cannot inflate a false one.

Controls, both required:
  * the book's own cleartext page must score high;
  * a shuffled copy of a true decode and uniform random letters must score low.
Then every page's best candidate from lane 291 is rescored, and the ranking is asked
to put the two known Vigenere pages first on the certificate as it did on the score.
"""
import json
import os
import re
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402
from lane_289_key_search import TXT  # noqa: E402


def lexicon():
    txt = open(os.path.join(m277.LP, "data", "scream314_lp.md"), encoding="utf-8").read().lower()
    words = re.findall(r"[a-z]{2,15}", txt)
    counts = {}
    for w in words:
        counts[w] = counts.get(w, 0) + 1
    counts.pop("jpg", None)
    return {w for w, c in counts.items() if c >= 2}


def coverage(text, lex):
    """best-segmentation coverage: fraction of letters that fall inside lexicon words"""
    s = "".join(ch for ch in text.lower() if ch.isalpha())
    n = len(s)
    if n == 0:
        return 0.0, []
    best = [0] * (n + 1)
    back = [0] * (n + 1)
    for i in range(1, n + 1):
        best[i] = best[i - 1]
        back[i] = 1
        for L in range(2, min(15, i) + 1):
            if s[i - L:i] in lex and best[i - L] + L > best[i]:
                best[i] = best[i - L] + L
                back[i] = L
    words, i = [], n
    while i > 0:
        L = back[i]
        if L > 1:
            words.append(s[i - L:i])
        i -= L
    return best[n] / n, list(reversed(words))


def main():
    lex = lexicon()
    pages = m277.parse_master()
    IDX = m277.IDX
    search = json.load(open(os.path.join(m264.LP, "analysis", "lane_291_page_search.json"),
                            encoding="utf-8"))
    deep = json.load(open(os.path.join(m264.LP, "analysis", "lane_292_deep_check.json"),
                          encoding="utf-8"))
    rng = np.random.RandomState(3301)
    out = {"lexicon": len(lex), "controls": {}, "pages": {}}

    clear = pages[72]  # master 73: the parable, cleartext in the master
    clear_txt = "".join(TXT[IDX[ch]] for ch in clear)
    out["controls"]["cleartext_page73"] = {"coverage": round(coverage(clear_txt, lex)[0], 3),
                                           "sample": clear_txt[:60]}
    koan = deep["pages"]["13"]["best_text"]
    letters = "".join(ch for ch in koan.lower() if ch.isalpha())
    shuf = list(letters)
    rng.shuffle(shuf)
    out["controls"]["koan_page13"] = {"coverage": round(coverage(koan, lex)[0], 3),
                                      "words": coverage(koan, lex)[1][:14]}
    out["controls"]["koan_shuffled"] = {"coverage": round(coverage("".join(shuf), lex)[0], 3)}
    uni = "".join("abcdefghijklmnopqrstuvwxyz"[int(x)] for x in rng.randint(0, 26, len(letters)))
    out["controls"]["uniform_noise"] = {"coverage": round(coverage(uni, lex)[0], 3)}
    p71 = deep["pages"]["71"]["best_text"]
    out["controls"]["page71_best"] = {"coverage": round(coverage(p71, lex)[0], 3),
                                      "words": coverage(p71, lex)[1][:14]}

    for k, v in search.items():
        cov, w = coverage(v["text"], lex)
        out["pages"][k] = {"dp": v["dp"], "L": v["L"], "coverage": round(cov, 3),
                           "words": w[:12]}
    ranked = sorted(out["pages"].items(), key=lambda kv: -kv[1]["coverage"])
    out["ranked_by_certificate"] = [(k, v["coverage"], v["dp"]) for k, v in ranked[:8]]
    out["page71_coverage"] = out["pages"]["71"]["coverage"]
    print(json.dumps({k: out[k] for k in ("lexicon", "controls", "ranked_by_certificate")},
                     ensure_ascii=False, indent=1))
    with open(os.path.join(m264.LP, "analysis", "lane_293_certificate.json"), "w",
              encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
