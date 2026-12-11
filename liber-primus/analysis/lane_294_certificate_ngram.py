"""Lane 294: a letter model of the book's English, as the certificate to replace a score
that cannot certify.

K-COR-50 says the rune-bigram table ranks but does not certify.  The lexicon coverage of
lane 293 half-worked (it put the koan first, but page 14 - a true decode - only just beat
page 71 - noise) because a small word list breaks on one wrong rune.  Letters survive
errors better than words do, so this lane models the English of the corpus's own
translations as a character n-gram distribution and scores a candidate decode by its mean
log probability under that model.

Controls: the book's own cleartext page and the two recovered koan pages must score high;
a shuffled true decode, uniform noise, and lane 291's best candidates from the unsolved
pages must score low.  The ordering that matters is koan pages above the noise pages by a
margin wide enough to be a test, not a hint.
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

N = 4
ALPHA = "abcdefghijklmnopqrstuvwxyz "
SYM = {c: i for i, c in enumerate(ALPHA)}
NSYM = len(ALPHA)


def train():
    txt = open(os.path.join(m277.LP, "data", "scream314_lp.md"), encoding="utf-8").read().lower()
    txt = re.sub(r"[^a-z ]+", " ", txt)
    txt = re.sub(r"\s+", " ", txt)
    counts = np.full((NSYM,) * N, 0.5, dtype=np.float64)  # add-0.5 smoothing
    idx = [SYM.get(c, SYM[" "]) for c in txt]
    total = 0
    for i in range(len(idx) - N):
        counts[tuple(idx[i:i + N])] += 1.0
        total += 1
    # conditional distribution of the last symbol given the previous N-1
    marg = counts.sum(axis=N - 1)
    return np.log(counts / marg[..., None]), total, len(txt)


def score(text, LOGP):
    s = "".join(ch if ch in ALPHA else " " for ch in text.lower())
    s = re.sub(r"\s+", " ", s)
    idx = [SYM[c] for c in s]
    if len(idx) <= N:
        return 0.0
    tot = 0.0
    for i in range(len(idx) - N + 1):
        tot += LOGP[tuple(idx[i:i + N])]
    return tot / (len(idx) - N + 1)


def main():
    LOGP, ngrams, chars = train()
    pages = m277.parse_master()
    IDX = m277.IDX
    search = json.load(open(os.path.join(m264.LP, "analysis", "lane_291_page_search.json"),
                            encoding="utf-8"))
    deep = json.load(open(os.path.join(m264.LP, "analysis", "lane_292_deep_check.json"),
                          encoding="utf-8"))
    rng = np.random.RandomState(3301)
    out = {"n": N, "train_ngrams": int(ngrams), "train_chars": int(chars), "controls": {},
           "pages": {}}

    clear_txt = "".join(TXT[IDX[ch]] for ch in pages[72])
    koan = deep["pages"]["13"]["best_text"]
    k14 = deep["pages"]["14"]["best_text"]
    p71 = deep["pages"]["71"]["best_text"]
    letters = "".join(ch for ch in koan.lower() if ch in ALPHA)
    shuf = list(letters)
    rng.shuffle(shuf)
    uni = "".join(ALPHA[int(x) % 27] for x in rng.randint(0, 26, len(letters)))
    out["controls"] = {
        "cleartext_page73": round(score(clear_txt, LOGP), 3),
        "koan_page13_recovered": round(score(koan, LOGP), 3),
        "koan_page14_recovered": round(score(k14, LOGP), 3),
        "koan_shuffled": round(score("".join(shuf), LOGP), 3),
        "uniform_noise": round(score(uni, LOGP), 3),
        "page71_best": round(score(p71, LOGP), 3),
    }
    for k, v in search.items():
        out["pages"][k] = {"dp": v["dp"], "L": v["L"], "cert": round(score(v["text"], LOGP), 3)}
    ranked = sorted(out["pages"].items(), key=lambda kv: -kv[1]["cert"])
    out["ranked_by_certificate"] = [[k, v["cert"], v["dp"]] for k, v in ranked[:8]]
    out["page13_rank"], out["page14_rank"] = None, None
    for i, (k, _v) in enumerate(ranked, start=1):
        if k == "13":
            out["page13_rank"] = i
        if k == "14":
            out["page14_rank"] = i
    c = out["controls"]
    out["separation"] = round(min(c["koan_page13_recovered"], c["koan_page14_recovered"])
                              - max(c["page71_best"], c["koan_shuffled"]), 3)
    print(json.dumps({k: out[k] for k in ("n", "train_ngrams", "controls",
                                          "ranked_by_certificate", "page13_rank",
                                          "page14_rank", "separation")},
                     ensure_ascii=False, indent=1))
    with open(os.path.join(m264.LP, "analysis", "lane_294_certificate_ngram.json"), "w",
              encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
