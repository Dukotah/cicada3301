"""EXPLORATORY: does LP2's long-word excess look like letter-count English with a fraction delta of spaces dropped
(words merged), or with a different text register? G statistic vs delta."""
import json, numpy as np, l3lib as X
rng = np.random.default_rng(8)
s = X.lp2(); obs = np.bincount(np.minimum(s["lens"], 12), minlength=13)[1:13].astype(float); n = obs.sum()
seq = []
for f in ["king_in_yellow", "mabinogion", "self_reliance", "book_of_the_law"]:
    raw = open(X.LP + "/data/keys/%s.txt" % f, encoding="utf-8", errors="ignore").read()
    seq += [len(X.word_to_runes(t.replace("'", ""), False)) for t in X.text_tokens(raw) if t not in ".,;:!?"]
seq = np.array([x for x in seq if x > 0])
out = {}
for dg_name, base in (("letter", seq),):
    for d in [0, 0.02, 0.04, 0.06, 0.08, 0.10, 0.12]:
        keep = rng.random(len(base)) >= d; keep[0] = True       # space before word i dropped -> merge into previous
        grp = np.cumsum(keep) - 1; merged = np.bincount(grp, weights=base).astype(int)
        p = np.bincount(np.minimum(merged, 12), minlength=13)[1:13] / len(merged)
        m = obs > 0; G = 2 * (obs[m] * np.log(obs[m] / (n * p[m]))).sum()
        out["%s_delta%.2f" % (dg_name, d)] = dict(G=float(G), mean=float(merged.mean()))
print(json.dumps(out, indent=1)); json.dump(out, open("p1_merge.json", "w"), indent=1)
