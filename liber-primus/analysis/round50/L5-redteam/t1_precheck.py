"""T1: re-test coordinator pre-checks under alternative segmentations and nulls."""
import json, sys, os
import numpy as np
from scipy.stats import fisher_exact
import l5lib as L
sys.path.insert(0, os.path.join(L.LP, "analysis", "round49"))
import r49lib
d = L.load(); ct = d["ct"]; n = len(ct)
same = ct[1:] == ct[:-1]
s49 = r49lib.lp2_structure()
assert (s49["ct"] == ct).all()
segs = {
    "r49 (page break NOT a word break)": s49["word_of"],
    "page break = word break": d["word"],
    "+ line break = word break": np.cumsum(np.r_[0, (d["word"][1:] != d["word"][:-1]) | (d["line"][1:] != d["line"][:-1])]),
}
# only '-' counts (clause '.' not a break): rebuild quickly
txt = open(os.path.join(L.LP, "data", "krisyotam_runes.txt"), encoding="utf-8").read()
pages = [s for s in txt.split("%") if any(c in L.R for c in s)][:55]
w = 0; wo = []
for s in pages:
    for ch in s:
        if ch in L.R: wo.append(w)
        elif ch in "-$&": w += 1
segs["only '-','$','&' (clause '.' NOT a break)"] = np.array(wo)
out = {}
for k, wid in segs.items():
    inw = wid[1:] == wid[:-1]
    a, b = same[inw].sum(), inw.sum(); c, e = same[~inw].sum(), (~inw).sum()
    p = fisher_exact([[a, b - a], [c, e - c]])[1]
    out[k] = dict(in_pairs=int(b), in_eq=int(a), in_rate=a / b, gap_pairs=int(e), gap_eq=int(c), gap_rate=c / e,
                  fisher_p_equal_rates=p, gap_rate_vs_chance_binom_z=(c - e / 29) / np.sqrt(e / 29 * 28 / 29))
    print(k, out[k])
# Null check for the unigram/bigram precheck: does supp choice matter? generate at supp matched to observed rate
def chi(a):
    c = np.bincount(a, minlength=29); e = len(a) / 29; return ((c - e) ** 2 / e).sum()
def bichi(a):
    m = np.zeros((29, 29)); np.add.at(m, (a[:-1], a[1:]), 1)
    mask = ~np.eye(29, dtype=bool); e = m[mask].sum() / mask.sum(); return ((m[mask] - e) ** 2 / e).sum()
rng = np.random.default_rng(7)
nul = np.array([(chi(g), bichi(g), (g[1:] == g[:-1]).sum()) for g in (L.gen(n, rng=rng) for _ in range(500))])
out["null_check"] = dict(real_unichi=chi(ct), null_uni=[nul[:, 0].mean(), nul[:, 0].std()], uni_pct=float((nul[:, 0] <= chi(ct)).mean()),
                         real_bichi=bichi(ct), null_bi=[nul[:, 1].mean(), nul[:, 1].std()], bi_pct=float((nul[:, 1] <= bichi(ct)).mean()),
                         null_doublets=[nul[:, 2].mean(), nul[:, 2].std()], real_doublets=int(same.sum()))
# the off-diagonal bigram expectation in precheck uses flat e; with non-uniform unigram the flat expectation inflates chi2 in both real and null equally. Also compute independence-based bigram chi2
def bichi_ind(a):
    m = np.zeros((29, 29)); np.add.at(m, (a[:-1], a[1:]), 1)
    mask = ~np.eye(29, dtype=bool)
    r = m.sum(1, keepdims=True); c = m.sum(0, keepdims=True)
    e = r * c; e = e * (m[mask].sum() / e[mask].sum())
    return (((m - e) ** 2 / e)[mask]).sum()
nb = np.array([bichi_ind(g) for g in (L.gen(n, rng=rng) for _ in range(300))])
out["null_check"].update(real_bichi_ind=bichi_ind(ct), null_bi_ind=[nb.mean(), nb.std()], bi_ind_pct=float((nb <= bichi_ind(ct)).mean()))
print(out["null_check"])
json.dump(out, open("t1_precheck.json", "w"), indent=1, default=float)
