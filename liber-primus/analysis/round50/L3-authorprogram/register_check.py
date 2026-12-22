"""Instrument check: how does letter-wise English look to a rune-trigram LM trained on Cicada digraph English
(the convention of the panel's EN registers), vs to a letter-wise LM?  Score = mean log-lik per rune on 300-rune
windows; z vs uniform-random windows under the same LM."""
import json, numpy as np, l3lib as X
from planted_decoder import lm
rng = np.random.default_rng(4)
LMd, LMl = lm(True), lm(False)
def score(L, a): return float(L[a[:-2], a[1:-1], a[2:]].mean())
def wins(dg, k=200, n=300):
    out = []
    for i in range(k):
        W = X.corpus_words(["war", "kjv"][i % 2], dg); pt, _, _ = X.window(W, n, rng); out.append(pt)
    return out
res = {}
rand = [rng.integers(0, 29, 300) for _ in range(200)]
for lname, L in (("digraphLM", LMd), ("letterLM", LMl)):
    r = np.array([score(L, a) for a in rand])
    for tname, dg in (("digraph_text", True), ("letter_text", False)):
        s = np.array([score(L, a) for a in wins(dg)])
        res[lname + "|" + tname] = dict(mean=float(s.mean()), z_vs_random=float((s.mean() - r.mean()) / r.std()),
                                        min_z=float((s.min() - r.mean()) / r.std()))
    res[lname + "|random"] = dict(mean=float(r.mean()), sd=float(r.std()))
print(json.dumps(res, indent=1)); json.dump(res, open("register_check.json", "w"), indent=1)
