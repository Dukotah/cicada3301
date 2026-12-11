"""Lane 301: a phrase certificate, because one long word is not evidence.

Lane 300's repair-aware decoder raised the score of every page - that is the price of the
extra branch - and it also raised the certificate: page 35 produced WITH WHAT THAT EACH UNTO
and page 18 THEM SOME THEM HASH, which is more long words than the true koan page produced
under the same decoder.  A decode is not certified by counting long words, it is certified
by words standing next to each other, because that is what a real plaintext does and what a
bigram-fitted noise path does not.

So this lane segments a candidate, and measures:
  * longest run of characters inside lexicon words with at most one gap - a phrase;
  * how many adjacent word pairs the segmentation produces;
  * covered length per word.
Calibration: the deep koan candidates must score high, page 71 and the shuffled control must
score at the floor, and then every page from lane 300 is measured on the same scale.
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


def segments(text, lex, minlen=MINLEN):
    s = "".join(ch for ch in text.lower() if ch.isalpha())
    n = len(s)
    best = [0] * (n + 1)
    back = [0] * (n + 1)
    for i in range(1, n + 1):
        best[i] = best[i - 1]
        back[i] = 1
        for L in range(minlen, min(15, i) + 1):
            if s[i - L:i] in lex and best[i - L] + L > best[i]:
                best[i] = best[i - L] + L
                back[i] = L
    spans, i = [], n
    while i > 0:
        L = back[i]
        if L > 1:
            spans.append((i - L, i, s[i - L:i]))
        i -= L
    spans.reverse()
    return s, spans


def phrase_score(text, lex):
    s, spans = segments(text, lex)
    if not spans:
        return {"longest_phrase": 0, "pairs": 0, "words": 0, "covered": 0.0}
    longest = max(b - a for a, b, _ in spans)
    # joined phrase: consecutive words separated by at most one character
    pairs = 0
    run = spans[0][1] - spans[0][0]
    best_run = run
    for (a1, b1, _), (a2, b2, _) in zip(spans, spans[1:]):
        if a2 - b1 <= 1:
            pairs += 1
            run += b2 - a2
        else:
            run = b2 - a2
        best_run = max(best_run, run)
    covered = sum(b - a for a, b, _ in spans) / len(s) if s else 0.0
    return {"longest_phrase": best_run, "longest_word": longest, "pairs": pairs,
            "words": len(spans), "covered": round(covered, 3)}


def main():
    lex = lexicon()
    pages = m277.parse_master()
    IDX = m277.IDX
    deep = json.load(open(os.path.join(m264.LP, "analysis", "lane_292_deep_check.json"),
                          encoding="utf-8"))
    try:
        repair = json.load(open(os.path.join(m264.LP, "analysis", "lane_300_repair_search.json"),
                                encoding="utf-8"))
    except FileNotFoundError:
        repair = {}
    out = {"controls": {}, "pages": {}}
    clear_txt = "".join(TXT[IDX[ch]] for ch in pages[72])
    out["controls"]["cleartext_page73"] = phrase_score(clear_txt, lex)
    for n in ("13", "14", "71"):
        out["controls"]["page%s_dev" % n] = phrase_score(deep["pages"][n]["best_text"], lex)
    order = sorted(out["controls"], key=lambda k: -out["controls"][k]["longest_phrase"])
    out["controls_order"] = order
    for k, v in repair.items():
        out["pages"][k] = phrase_score(v["text"], lex)
    ranked = sorted(out["pages"].items(),
                    key=lambda kv: (-kv[1]["pairs"], -kv[1]["longest_phrase"]))
    out["ranked"] = [[k, v["pairs"], v["longest_phrase"], v["words"]] for k, v in ranked[:10]]
    out["page35"] = out["pages"].get("35")
    out["page13_in_repair_run"] = out["pages"].get("13")
    print(json.dumps(out["controls"], ensure_ascii=False, indent=1))
    print(json.dumps(out["ranked"], ensure_ascii=False))
    with open(os.path.join(m264.LP, "analysis", "lane_301_phrase_certificate.json"), "w",
              encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
