"""R49-W1: does ANY panel register carry word-length order as weak as LP2's printed spacing?

R45-W1 measured that LP2's 2,896 printed word lengths carry no sequential order (A_global LLR z = -1.18; MI null)
while English and Cicada's own solved pages do (solved: z = +3.79 at 739 words, about +7.5 scaled to 2,896). That
test was English-trained (LLR) or model-free (MI) but only CALIBRATED on English. Here: the model-free MI statistic
(adjacent length-class mutual information, 8 classes, as R45 w1lib.mi) on 2,896-word windows of every panel register,
z against 400 within-window shuffles. If every register shows z >> 0 while LP2 shows ~0, the printed spaces are not
in-order plaintext word boundaries in any panel language.

    python run.py      -> results.json
"""
import glob
import json
import os
import random
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
B6 = os.path.join(LP, "analysis", "round10b", "B6-non-english-plaintext")
R36 = os.path.join(LP, "analysis", "round36", "I1-new-registers")
for p in (os.path.join(LP, "src"), B6, R36, os.path.join(LP, "analysis", "round45", "W1-spaces")):
    sys.path.insert(0, p)
import detectors as D          # noqa: E402
import mappings_r36 as MP      # noqa: E402
import w1lib as W              # noqa: E402

NW = 2896
NSH = 400
WIN = 8


def rd(p):
    return open(p, encoding="utf-8", errors="ignore").read()


def words_of(text, lang):
    out = []
    for w in re.findall(r"[^\W\d_]+", text):
        n = len(D.text_to_runes(w, lang))
        if n:
            out.append(n)
    return out


def corpora_words():
    C = {}
    C["EN_MODERN"] = words_of(rd(os.path.join(LP, "data", "keys", "self_reliance.txt"))
                              + rd(os.path.join(LP, "data", "keys", "mabinogion.txt")), "EN")
    C["EN_KJV"] = words_of(rd(os.path.join(LP, "data", "kjv.txt"))[200000:900000], "EN")
    C["LATIN"] = words_of(rd(os.path.join(LP, "analysis", "latin", "latin_218.txt"))
                          + rd(os.path.join(LP, "analysis", "latin", "latin_28233.txt")), "LA")
    oe = rd(os.path.join(B6, "corpora", "oe_beowulf.txt"))
    oe = "\n".join(l for l in oe.split("\n") if re.search(r"[þðæÞÐÆ]", l))
    C["OE"] = words_of(oe, "OE")
    C["DE"] = words_of(rd(os.path.join(B6, "corpora", "de_faust.txt")) + rd(os.path.join(B6, "corpora", "de_2.txt")),
                       "DE")
    C["CY"] = words_of(rd(os.path.join(LP, "data", "keys", "welsh", "welsh_mabinogion.txt")), "CY")
    gf = sorted(glob.glob(os.path.join(R36, "corpora", "greek_nestle1904", "*.xhtml")))
    C["GREEK"] = words_of(" ".join(MP.greek_to_ascii(MP.greek_html_text(rd(f)), 1) for f in gf), "EN")
    hf = sorted(glob.glob(os.path.join(R36, "corpora", "hebrew_wlc", "*.xml")))
    C["HEBREW"] = words_of(" ".join(MP.hebrew_to_ascii(MP.hebrew_osis_words(rd(f)), 1) for f in hf), "EN")
    nf = sorted(glob.glob(os.path.join(R36, "corpora", "norse_heimskringla", "*.html")))
    C["NORSE"] = words_of(" ".join(MP.norse_to_ascii(MP.norse_html_text(rd(f)), 1) for f in nf), "EN")
    # vowel-dropped English: drop vowels inside each word, drop words that vanish
    en = rd(os.path.join(LP, "data", "keys", "self_reliance.txt"))
    C["EN_NOVOWEL"] = [n for n in (len(D.text_to_runes(re.sub("[AEIOUaeiou]", "", w), "EN"))
                                   for w in re.findall(r"[A-Za-z]+", en)) if n]
    return C


def mi_z(lens, rng):
    L = [W.cls(n) for n in lens]
    obs = W.mi(L)
    null = []
    for _ in range(NSH):
        s = L[:]
        rng.shuffle(s)
        null.append(W.mi(s))
    null = np.array(null)
    return float((obs - null.mean()) / null.std()), float(obs)


def main():
    rng = random.Random(49301)
    res = {"NW": NW, "NSH": NSH, "registers": {}}
    lp2 = [w["len"] for w in W.load_lp2()[1]]
    res["LP2"] = dict(n_words=len(lp2), mi_z=mi_z(lp2[:NW], rng)[0], mi_z_all=mi_z(lp2, rng)[0])
    solved = [w["len"] for w in W.load_lp1()[1]]
    res["LP1_solved_printed"] = dict(n_words=len(solved), mi_z=mi_z(solved, rng)[0])
    print("LP2", res["LP2"], "LP1", res["LP1_solved_printed"], flush=True)
    for reg, lens in corpora_words().items():
        zs = []
        if len(lens) < NW:
            zs.append(mi_z(lens, rng)[0])
        else:
            step = max(1, (len(lens) - NW) // WIN)
            for k in range(WIN):
                zs.append(mi_z(lens[k * step:k * step + NW], rng)[0])
        res["registers"][reg] = dict(n_words=len(lens), mean_len=float(np.mean(lens)), z=zs,
                                     z_min=float(min(zs)), z_median=float(np.median(zs)))
        print(reg, len(lens), "mean len %.2f" % np.mean(lens), "MI z min/med %.2f / %.2f" % (min(zs), np.median(zs)),
              flush=True)
    json.dump(res, open(os.path.join(HERE, "results.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
