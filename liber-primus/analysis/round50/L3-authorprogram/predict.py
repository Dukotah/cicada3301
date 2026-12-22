"""Confirmatory predictions P1, P2, P4 (PREREG.md)."""
import json, math, ast, numpy as np, l3lib as X
from scipy import stats
s = X.lp2(); lens = s["lens"]; out = {}
def hist(L):
    c = np.bincount(np.minimum(L, 12), minlength=13)[1:13].astype(float); return c
obs = hist(lens)
def ll(dist_counts):
    p = (dist_counts + 0.5) / (dist_counts + 0.5).sum(); return float((obs * np.log(p)).sum())
def words_of(raw, dg):
    out = []
    for t in X.text_tokens(raw):
        if t in ".,;:!?": continue
        r = X.word_to_runes(t.replace("'", ""), dg)
        if r: out.append(len(r))
    return np.array(out)
texts = {}
for f in ["king_in_yellow", "mabinogion", "self_reliance", "book_of_the_law"]:
    texts[f] = open(X.LP + "/data/keys/%s.txt" % f, encoding="utf-8", errors="ignore").read()
import sys; sys.path.insert(0, X.LP + "/src")
from lp import corpus
lp1 = []
for p in corpus.parse():
    if p["runes"] and p["key_note"] and "?" not in p["key_note"]:
        for b in (p["latin_blocks"] if isinstance(p["latin_blocks"], list) else ast.literal_eval(p["latin_blocks"])):
            if "PGP" not in b and "Outguess" not in b and "NGRAMW" not in b and "=" not in b: lp1.append(b)
texts["LP1_solved"] = "\n".join(lp1)
P1 = {}; wins = 0
for k, raw in texts.items():
    a, b = words_of(raw, True), words_of(raw, False)
    la, lb = ll(hist(a)), ll(hist(b))
    P1[k] = dict(n_words=len(a), rune_count_LL=la, letter_count_LL=lb, letter_wins=lb > la,
                 mean_rune=float(a.mean()), mean_letter=float(b.mean()),
                 f2_rune=float((a == 2).mean()), f2_letter=float((b == 2).mean()))
    wins += lb > la
P1["verdict"] = "CONFIRMED" if wins >= 4 else "NOT CONFIRMED"; P1["wins"] = int(wins)
out["P1"] = P1
# P2 per-page doublets ~ words/29 (WR) vs runes*p0 (coin)
ct = s["ct"]; d = X.doublets(ct); pg = s["page_of"]
Dp = np.bincount(pg[d + 1], minlength=55); Rp = np.bincount(pg, minlength=55)
Wp = np.bincount(pg[s["wstart"]], minlength=55)
p0 = len(d) / (len(ct) - 1)
lw = stats.poisson.logpmf(Dp, Wp / 29).sum(); lc = stats.poisson.logpmf(Dp, Rp * p0).sum()
lw_fit = stats.poisson.logpmf(Dp, Wp * len(d) / Wp.sum()).sum()
out["P2"] = dict(logL_WR_zero_param=float(lw), logL_coin_fitted=float(lc), logL_WR_rescaled=float(lw_fit),
                 dlogL_WR_minus_coin=float(lw - lc), dlogL_WRrescaled_minus_coin=float(lw_fit - lc),
                 cv_mean_wordlen_by_page=float(np.std(Rp / Wp) / np.mean(Rp / Wp)),
                 corr_doubletrate_vs_wordrate=float(np.corrcoef(Dp / Rp, Wp / Rp)[0, 1]))
# P4
mu = s["wstart"].sum() / 29
out["P4"] = dict(n_words=int(s["wstart"].sum()), expected=mu, observed=len(d),
                 p_two_sided=float(min(1, 2 * min(stats.poisson.cdf(len(d), mu), stats.poisson.sf(len(d) - 1, mu)))))
json.dump(out, open("predict_results.json", "w"), indent=1)
print(json.dumps(out, indent=1))
