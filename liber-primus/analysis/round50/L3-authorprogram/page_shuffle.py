"""DESCRIPTIVE (not pre-registered): was the printed-length shuffle global or local?
Between-page variance of mean printed word length (LP2's 55 pages) vs (a) global-shuffle null (lengths permuted
across all pages, page word counts kept), (b) real letter-wise English cut into 55 pages of LP2's word counts."""
import json, numpy as np, l3lib as X
rng = np.random.default_rng(12)
s = X.lp2(); L = s["lens"]; ws = np.flatnonzero(s["wstart"]); pg = s["page_of"][ws]
cnt = np.bincount(pg, minlength=55)
def stat(lens):
    b = np.concatenate([[0], np.cumsum(cnt)]); m = np.array([lens[b[i]:b[i + 1]].mean() for i in range(55)])
    return float(m.var())
obs = stat(L)
glob = np.array([stat(rng.permutation(L)) for _ in range(2000)])
real = []
for i in range(300):
    W = X.corpus_words(["moby", "pride", "war", "kjv"][i % 4], False)
    st = rng.integers(0, len(W) - len(L)); real.append(stat(np.array([len(r) for r, _ in W[st:st + len(L)]])))
real = np.array(real)
res = dict(obs=obs, global_null_mean=float(glob.mean()), pct_vs_global=float((glob < obs).mean()),
           real_text_mean=float(real.mean()), pct_vs_real=float((real < obs).mean()))
print(res); json.dump(res, open("page_shuffle.json", "w"), indent=1)
