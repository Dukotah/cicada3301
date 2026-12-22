"""P1 follow-up (descriptive): absolute goodness of fit of LP2 printed lengths to pooled held-out English,
letter-count vs rune-count; parametric bootstrap p-value of the G statistic."""
import json, numpy as np, l3lib as X
rng = np.random.default_rng(7)
s = X.lp2(); L = s["lens"]
def hist(a): return np.bincount(np.minimum(a, 12), minlength=13)[1:13].astype(float)
obs = hist(L); n = obs.sum()
res = {}
for dg, name in ((True, "rune_count"), (False, "letter_count")):
    pool = []
    for f in ["king_in_yellow", "mabinogion", "self_reliance", "book_of_the_law"]:
        raw = open(X.LP + "/data/keys/%s.txt" % f, encoding="utf-8", errors="ignore").read()
        pool += [len(X.word_to_runes(t.replace("'", ""), dg)) for t in X.text_tokens(raw) if t not in ".,;:!?"]
    pool = np.array([x for x in pool if x > 0]); p = hist(pool) / len(pool)
    def G(o): m = o > 0; return 2 * (o[m] * np.log(o[m] / (n * p[m]))).sum()
    g = G(obs); null = np.array([G(rng.multinomial(int(n), p).astype(float)) for _ in range(4000)])
    res[name] = dict(G=float(g), p_boot=float((null >= g).mean()), dist=p.round(4).tolist(),
                     resid=((obs - n * p) / np.sqrt(n * p)).round(2).tolist())
res["LP2_hist"] = (obs / n).round(4).tolist()
json.dump(res, open("p1_gof.json", "w"), indent=1); print(json.dumps(res, indent=1))
