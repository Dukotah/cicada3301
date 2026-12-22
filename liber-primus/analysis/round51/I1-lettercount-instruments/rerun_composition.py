"""R51 I1 part 3 rerun (composition half of R49-W1-LENORDER-REGISTERS): G (9 classes 1..8, 9+) of LP2's 2,896 printed
lengths against each panel-source corpus's length distribution, counted (i) in GP runes with the panel's digraph map
(detectors.text_to_runes per word, LA/EN rules; = the recorded convention) and (ii) in Latin letters (lw.tokens).
Corpora: EN_MODERN sources, EN_KJV source, LATIN sources (lw.corpora_lw loaders).  2,896-word window null per corpus
(200 windows) gives each corpus's own G spread.   -> rerun_composition.json"""
import json, math, os
import numpy as np
import r51h as H
from r51h import lw
import importlib.util
sp = importlib.util.spec_from_file_location("w1l", os.path.join(lw.AN, "round45", "W1-spaces", "w1lib.py")); w = importlib.util.module_from_spec(sp); sp.loader.exec_module(w)
D = lw.load_mod("detectors_b6c", os.path.join(lw.AN, "round10b", "B6-non-english-plaintext", "detectors.py"))
_, w2 = w.load_lp2(); LP2 = np.array([x["len"] for x in w2])
cl = lambda a: np.bincount(np.minimum(a, 9) - 1, minlength=9)


def G(c, ref):
    q = (ref + 0.5) / (ref.sum() + 4.5); n = c.sum()
    return float(2 * sum(x * math.log(x / (n * p)) for x, p in zip(c, q) if x))


src = {"EN_MODERN": (["data/keys/self_reliance.txt", "data/keys/mabinogion.txt"], "EN", False),
       "EN_KJV": (["data/kjv.txt"], "EN", True), "LATIN": (["analysis/latin/latin_218.txt", "analysis/latin/latin_28233.txt"], "LA", False)}
rng = np.random.default_rng(5107); out = {"LP2_mean": round(float(LP2.mean()), 3)}
for r, (fs, lang, kjv) in src.items():
    txt = " ".join(lw._mid(lw._read(os.path.join(lw.LP, f))) for f in fs)
    if kjv: txt = txt[:900000]
    toks = lw.tokens(txt, lang)
    letters = np.array([len(t) for t in toks])
    runes = np.array([len(D.text_to_runes(t, lang)) for t in toks]); keep = runes > 0
    row = {}
    for name, a in (("runes", runes[keep]), ("letters", letters)):
        ref = cl(a); g = G(cl(LP2), ref); nul = []
        for _ in range(200):
            s = int(rng.integers(0, len(a) - 2896)); nul.append(G(cl(a[s:s + 2896]), ref))
        row[name] = {"G_LP2": round(g, 1), "mean_len": round(float(a.mean()), 3), "share2": round(float((a == 2).mean()), 4),
                     "own_window_G_q99": round(float(np.quantile(nul, .99)), 1), "p": float((np.sum(np.array(nul) >= g) + 1) / 201)}
    out[r] = row
    print(r, row, flush=True)
json.dump(out, open("rerun_composition.json", "w"), indent=1)
