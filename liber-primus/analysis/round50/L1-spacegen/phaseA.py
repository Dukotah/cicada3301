"""R50-L1 Phase A: is LP2's printed word-length sequence consistent with i.i.d. draws from a fixed table?

Descriptive (not verdict-bearing). Writes phaseA.json.
    python -X utf8 phaseA.py
"""
import json
import math
import os
import random
import sys

import numpy as np

import common as C

HERE = C.HERE
sys.path.insert(0, os.path.join(C.LP, "analysis", "round49", "W1-lenorder"))
rng = np.random.default_rng(5050)
NSH = 2000

W = C.parse()
L = np.array([w["L"] for w in W])
n = len(L)
K = L.max()
p = np.bincount(L, minlength=K + 1) / n
out = {"n_words": int(n), "n_runes": int(L.sum()), "length_counts": np.bincount(L).tolist(),
       "mean": float(L.mean()), "var": float(L.var())}


def zperm(stat, x, nsh=NSH):
    obs = stat(x)
    null = np.array([stat(rng.permutation(x)) for _ in range(nsh)])
    return float(obs), float(null.mean()), float(null.std()), float((obs - null.mean()) / (null.std() + 1e-12)), \
        float((np.sum(null >= obs) + 1) / (nsh + 1)), float((np.sum(null <= obs) + 1) / (nsh + 1))


# ---- 1. order: autocorrelation lags 1..10, equal-adjacent rate, runs up/down, MI
res = {}
for lag in (1, 2, 3, 5, 10):
    res[f"acf_lag{lag}"] = zperm(lambda x, lag=lag: float(np.corrcoef(x[:-lag], x[lag:])[0, 1]), L, 1000)
res["equal_adjacent"] = zperm(lambda x: float(np.mean(x[1:] == x[:-1])), L, 1000)
res["runs_above_median"] = zperm(lambda x: float(np.sum(np.diff((x > np.median(x)).astype(int)) != 0)), L, 1000)
res["turning_points"] = zperm(lambda x: float(np.sum((x[1:-1] - x[:-2]) * (x[1:-1] - x[2:]) > 0)), L, 1000)
# long-range: variance of 50-word block means (clustering/drift)
res["block50_mean_var"] = zperm(lambda x: float(np.var(x[:n // 50 * 50].reshape(-1, 50).mean(1))), L, 1000)
out["order_tests"] = {k: dict(zip(["obs", "null_mean", "null_sd", "z", "p_hi", "p_lo"], v)) for k, v in res.items()}

# ---- 2. stationarity across pages: chi2 homogeneity of length class (1,2,3,4,5,6,7,8+) by page
cls = np.minimum(L, 8)
pages = np.array([w["page"] for w in W])


def chi_homog(c, g):
    tab = np.zeros((g.max() + 1, 9))
    np.add.at(tab, (g, c), 1)
    tab = tab[:, 1:]
    tab = tab[tab.sum(1) > 0]
    e = tab.sum(1, keepdims=True) * tab.sum(0, keepdims=True) / tab.sum()
    return float(((tab - e) ** 2 / np.maximum(e, 1e-9)).sum())


obs = chi_homog(cls, pages)
null = np.array([chi_homog(rng.permutation(cls), pages) for _ in range(1000)])
out["page_homogeneity_chi2"] = dict(obs=obs, null_mean=float(null.mean()), null_sd=float(null.std()),
                                    z=float((obs - null.mean()) / null.std()))

# ---- 3. lengths at structural positions vs elsewhere
def grp(mask, name):
    a = L[mask]
    return dict(n=int(mask.sum()), mean=float(a.mean()) if len(a) else None,
                frac_le2=float(np.mean(a <= 2)) if len(a) else None)


sent_start = np.array([w["sent_start"] for w in W])
sent_end = np.zeros(n, bool)
sent_end[:-1] = sent_start[1:]
sent_end[-1] = True
spans = np.array([w["spans_line"] for w in W])
first = np.array([w["line_in_page"] for w in W])
out["position"] = {"all": grp(np.ones(n, bool), "all"), "sentence_first_word": grp(sent_start, ""),
                   "sentence_last_word": grp(sent_end, ""), "spans_line_break": grp(spans, ""),
                   "not_spanning": grp(~spans, "")}
# z for sentence-first / last mean vs random subsets of same size
for k, m in (("sentence_first_word", sent_start), ("sentence_last_word", sent_end)):
    s = m.sum()
    null = np.array([L[rng.choice(n, s, replace=False)].mean() for _ in range(2000)])
    out["position"][k]["z_mean"] = float((L[m].mean() - null.mean()) / null.std())
# expected length-bias for line-spanning words if breaks fall at random rune positions: size-biased mean
out["position"]["size_biased_mean_expected"] = float((L ** 2).sum() / L.sum())

# ---- 4. sentence lengths in words ('.'): geometric (i.i.d. per-word stop) vs prose-like
starts = np.flatnonzero(sent_start)
sl = np.diff(np.append(starts, n))
out["sentence_lengths"] = dict(n=int(len(sl)), mean=float(sl.mean()), sd=float(sl.std()),
                               cv=float(sl.std() / sl.mean()), geometric_cv=float(math.sqrt(1 - 1 / sl.mean())),
                               min=int(sl.min()), max=int(sl.max()), hist=np.bincount(sl).tolist())
# do sentence-end placements correlate with word lengths? (e.g. last word longer) handled in 3.

# ---- 5. composition fits (multinomial log-lik per word, and G-test p via parametric bootstrap)
def loglik(Lv, q):
    q = np.asarray(q, float)
    return float(np.sum(np.log(np.maximum(q[Lv], 1e-300))))


fits = {}
# geometric per-rune Bernoulli (space after each rune w.p. s): P(L=k) = s(1-s)^(k-1)
s = 1 / L.mean()
qg = np.array([0] + [s * (1 - s) ** (k - 1) for k in range(1, K + 1)])
fits["geometric_per_rune"] = qg
# uniform randint(a,b): best a,b covering support -> 1..14
fits["uniform_1_14"] = np.array([0] + [1 / 14] * 14)
# shifted geometric from 2 (min-length then Bernoulli) cannot give L=1 -> L=1 exists (83) so needs mixture; skip
# Poisson + 1
from math import exp, factorial
lam = L.mean() - 1
fits["poisson_plus1"] = np.array([0] + [exp(-lam) * lam ** (k - 1) / factorial(k - 1) for k in range(1, K + 1)])
# empirical tables from corpora (W1 loader), add-0.5 smoothing
try:
    import run as W1
    CW = W1.corpora_words()
    for reg in ("EN_MODERN", "EN_KJV", "DE", "LATIN"):
        c = np.bincount(np.minimum(CW[reg], K), minlength=K + 1).astype(float)
        c[1:] += 0.5
        c[0] = 0
        fits["table_" + reg] = c / c.sum()
except Exception as e:  # noqa
    out["corpus_error"] = repr(e)
fits["saturated_LP2"] = p
fres = {}
for name, q in fits.items():
    q = np.asarray(q, float)[:K + 1]
    q = q / q.sum()
    ll = loglik(L, q)
    # parametric bootstrap: distribution of log-lik of n draws from q
    sims = np.array([loglik(rng.choice(len(q), n, p=q), q) for _ in range(300)])
    fres[name] = dict(loglik=ll, sim_mean=float(sims.mean()), sim_sd=float(sims.std()),
                      z=float((ll - sims.mean()) / sims.std()),
                      G=float(2 * (loglik(L, p) - ll)))
out["composition_fits"] = fres

json.dump(out, open(os.path.join(HERE, "phaseA.json"), "w"), indent=1)
print(json.dumps({k: v for k, v in out.items() if k != "length_counts"}, indent=1)[:6000])
