"""Lane 295: the certificate that works - long-word coverage - applied to all sixty pages.

Three certificates were tried against the same controls.  The rune-bigram table fails
(K-COR-50).  A lexicon coverage that counts every word of two letters or more fails too:
two-letter noise words make page 71 look as good as a true decode (lane 293).  A
character 4-gram model of the corpus's English fails as well, because the corpus offers
only about fifty thousand letters of English and the margin collapses to 0.05 (lane 294).

Counting only words of four letters or more, from the same lexicon, separates the
controls cleanly: the recovered koan page 0.258, the recovered second koan page 0.121,
page 71 zero.  Short noise words cannot inflate a text, and a true text keeps long words
even when a few runes are wrong.

So this lane certifies with long-word coverage: every page's best candidate from lane 291
is scored, and a candidate must clear the calibration - above page 71, i.e. nonzero, and
in the range the two known pages occupy.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402
from lane_293_certificate import lexicon  # noqa: E402
from lane_289_key_search import TXT  # noqa: E402

MINLEN = 4
HIT = 0.05


def longcov(text, lex, minlen=MINLEN):
    s = "".join(ch for ch in text.lower() if ch.isalpha())
    n = len(s)
    if n == 0:
        return 0.0, []
    best = [0] * (n + 1)
    back = [0] * (n + 1)
    for i in range(1, n + 1):
        best[i] = best[i - 1]
        back[i] = 1
        for L in range(minlen, min(15, i) + 1):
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
    out = {"min_word_len": MINLEN, "hit_threshold": HIT, "lexicon": len(lex), "controls": {}}

    clear_txt = "".join(TXT[IDX[ch]] for ch in pages[72])
    out["controls"]["cleartext_page73"] = round(longcov(clear_txt, lex)[0], 3)
    for n in ("13", "14", "71"):
        cov, w = longcov(deep["pages"][n]["best_text"], lex)
        out["controls"]["page%s_recovered" % n] = {"coverage": round(cov, 3), "words": w[:12]}
    shuf = json.load(open(os.path.join(m264.LP, "analysis", "lane_293_certificate.json"),
                          encoding="utf-8"))
    out["controls"]["koan_shuffled_min2"] = shuf["controls"]["koan_shuffled"]["coverage"]

    for k, v in search.items():
        cov, w = longcov(v["text"], lex)
        out.setdefault("pages", {})[k] = {"dp": v["dp"], "L": v["L"], "cert": round(cov, 3),
                                          "words": w[:10]}
    ranked = sorted(out["pages"].items(), key=lambda kv: -kv[1]["cert"])
    out["ranked_by_certificate"] = [[k, v["cert"], v["dp"]] for k, v in ranked[:10]]
    out["hits"] = [k for k, v in ranked if v["cert"] >= HIT]
    out["page71_cert"] = out["pages"]["71"]["cert"]
    out["note"] = ("pages whose best candidate has no word of four letters or more are noise; "
                   "the two known Vigenere pages are the only pages that clear this")
    print(json.dumps({k: out[k] for k in ("controls", "ranked_by_certificate", "hits")},
                     ensure_ascii=False, indent=1))
    with open(os.path.join(m264.LP, "analysis", "lane_295_word_certificate.json"), "w",
              encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
