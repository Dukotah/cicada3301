"""T2: is M3L identifiable versus its closest 1-parameter relative (coin filter with s fitted to D, same shuffled
letter-count spacing = L3's M1 with letter-count lengths)?  The spacing statistics are identical by construction
(both print a shuffle of letter-count lengths), so only the doublet point process can separate them:
(a) D given the printed word count (M3L: Poisson-ish around (W-1)/29; coin: free);
(b) short-lag pair correlation of doublet positions (M3L doublets sit on true word starts, so lag-1 pairs need a
    1-letter word, lag-2 a 2-letter word ...; coin is flat).
Also (c) the 1-parameter partial-reset family r (fraction of true boundaries that clear the filter), nesting M3L (r=1).
Simulated on L3's own corpora/windows (letter-wise English: moby, pride, war, kjv), L3's increment generator."""
import json, os, sys
import numpy as np
from scipy import stats
import corpus_lib as C
X = C.X
rng = np.random.default_rng(5102)
s = X.lp2(); n = len(s["ct"]); ct = s["ct"]
CORP = ["moby", "pride", "war", "kjv"]
LAGS = np.arange(1, 13)
R = int(sys.argv[1]) if len(sys.argv) > 1 else 3000


def pair_counts(d):
    d = np.asarray(d); out = np.zeros(len(LAGS))
    for i, L in enumerate(LAGS):
        out[i] = np.isin(d + L, d).sum()
    return out


def draw(mech, r=1.0):
    W = X.corpus_words(CORP[rng.integers(4)], digraphs=False)
    pt, wl, _ = X.window(W, n, rng)
    ws = X.starts_from_lens(wl, n)
    if mech == "M3L":
        reset = ws if r >= 1 else ws & (rng.random(n) < r)
        c = X.gen_from_resets(reset, rng)
    else:  # coin, s fitted so E[D] = 86
        c = X.gen_from_resets(np.zeros(n, bool), rng, X.coin_p0())
    return X.doublets(c), len(wl)


sim = {}
for mech in ("M3L", "coin"):
    Ds, P, Wc = [], [], []
    for _ in range(R):
        d, w = draw(mech); Ds.append(len(d)); P.append(pair_counts(d)); Wc.append(w)
    sim[mech] = dict(D=np.array(Ds), P=np.array(P), W=np.array(Wc))
    print(mech, np.mean(Ds), np.mean(Wc), np.array(P).mean(0).round(3), flush=True)
dl = X.doublets(ct); D0 = len(dl); P0 = pair_counts(dl)
# g(d) normalised by D^2/n
g = {m: (v["P"].sum(0) / (v["D"].astype(float) ** 2 / n).sum()) for m, v in sim.items()}
lg = np.log(np.maximum(g["M3L"], 1e-3) / np.maximum(g["coin"], 1e-3))
T = lambda P: P @ lg
TM = sim["M3L"]["P"] @ lg; TC = sim["coin"]["P"] @ lg; T0 = float(T(P0))
auc = float((TM[:, None] > TC[None, :]).mean() + 0.5 * (TM[:, None] == TC[None, :]).mean())
# power at 5% (reject coin when T > coin's 95th pct?  M3L predicts FEWER short-lag pairs -> T higher for M3L)
thr = np.quantile(TC, 0.95)
out = dict(R=R, LP2=dict(D=D0, pairs_by_lag=P0.tolist(), T=T0),
           g_M3L=g["M3L"].round(3).tolist(), g_coin=g["coin"].round(3).tolist(),
           T_M3L_mean=float(TM.mean()), T_coin_mean=float(TC.mean()), AUC_T=auc,
           power_T_at_5pct=float((TM > thr).mean()),
           LP2_T_pct_under_M3L=float((TM <= T0).mean()), LP2_T_pct_under_coin=float((TC <= T0).mean()),
           M3L_D=dict(mean=float(sim["M3L"]["D"].mean()), q=np.quantile(sim["M3L"]["D"], [.005, .05, .5, .995]).tolist(),
                      pct_LP2=float((sim["M3L"]["D"] <= D0).mean()), sim_words_mean=float(sim["M3L"]["W"].mean())))
# (a) D given printed word count: M3L exact law under L3's generator = Binomial(W-1, 1/29) (resets i.i.d.)
Wp = len(s["lens"])
out["a_D_given_W"] = dict(W=Wp, mean=(Wp - 1) / 29, p_le_86=float(stats.binom.cdf(D0, Wp - 1, 1 / 29)),
                          p_two_sided=float(min(1, 2 * stats.binom.cdf(D0, Wp - 1, 1 / 29))),
                          poisson_p_le=float(stats.poisson.cdf(D0, (Wp - 1) / 29)))
# Bayes factor M3L vs coin with uniform prior on keep-fraction (1-s) in [0,1]: lambda_coin = (n-1)(1-s)/29
lam = np.linspace(1e-6, (n - 1) / 29, 200001)
marg_coin = np.trapz(stats.poisson.pmf(D0, lam), lam) / ((n - 1) / 29)
p_m3l = stats.binom.pmf(D0, Wp - 1, 1 / 29)
out["a_bayes_factor_M3L_over_coin_uniform_prior"] = float(p_m3l / marg_coin)
# with a log-uniform prior on keep fraction in [1e-3,1] (scale-free)
lk = np.linspace(np.log(1e-3), 0, 200001); lamk = (n - 1) * np.exp(lk) / 29
marg_coin2 = np.trapz(stats.poisson.pmf(D0, lamk), lk) / (-np.log(1e-3))
out["a_bayes_factor_M3L_over_coin_loguniform_prior"] = float(p_m3l / marg_coin2)
out["a_likelihood_ratio_coin_MLE_over_M3L"] = float(stats.poisson.pmf(D0, D0) / p_m3l)
# (c) partial-reset family: MLE r and CI
rr = np.linspace(0.5, 1.2, 701)
ll = stats.binom.logpmf(D0, Wp - 1, np.minimum(rr / 29, 1))
out["c_partial_reset_r_MLE"] = float(rr[ll.argmax()])
ci = rr[ll >= ll.max() - 1.92]; out["c_partial_reset_r_95CI"] = [float(ci.min()), float(min(ci.max(), 1.2))]
print(json.dumps(out, indent=1))
json.dump(out, open(os.path.join(C.HERE, "t2_identify.json"), "w"), indent=1)
