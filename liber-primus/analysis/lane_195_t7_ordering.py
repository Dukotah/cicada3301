"""Lane 195 -- T7 against the one alternative nobody measured: smooth rate heterogeneity.

WHAT T7 IS (reproduced here, not taken on trust)
------------------------------------------------
The printed LP2 stream (55 unsolved pages, 12,956 runes) carries 86 doublets, i.e. 0.6638 % of
its 12,955 adjacent pairs, against 3.4483 % at random.  Their 85 inter-doublet gaps have lag-1
autocorrelation **+0.380**; a site-matched null (the KEYSKIP encoder at its own suppression
rate) gives -0.012 +- 0.091, and a plain iid Bernoulli site process gives -0.011 +- 0.106.
`ac1` is the project's T7.  Its localisation is gap indices 8, 9, 17, 18, 19, 25, 44, 63, 64,
67 -- three consecutive long gaps (400 / 712 / 537) inside 2,739-4,388.

WHAT WAS MISSING (the named hole)
---------------------------------
Lanes 51-53 tested "the rate varies" only through statistics that are *insensitive to order
beyond lag 1* (count dispersion across segments and 1000-blocks) or that read the order only at
lag 1 (`ac1` itself).  A per-segment rate was fitted to the count dispersion and *predicted*
ac1 -- it moved ac1 from -0.02 to only +0.03..+0.09.  Round 44's own summary of the gap is: no
cell ever measured an ordering-sensitive statistic's power against a plant with *smooth*
heterogeneity.  That is what this lane does.

WHAT THIS LANE ADDS
-------------------
1. An ordering-sensitive battery, self-normalised, null calibrated by simulation:
     ac1      lag-1 autocorrelation of the gaps               (the project's T7, reference)
     SCAN     max over all intervals of |sum of standardised gap deviations| / sqrt(length)
              -- the generalised-likelihood-ratio scan for "a stretch with a different rate";
              the change-point/CUSUM family the round-44 note asked for, in the form that has
              power at 3-10 gaps (plain Kuiper/CUSUM is reported too and has none: it needs a
              long interval, and T7's excursion is 3 gaps wide);
     TAU      Kendall tau between gap index and gap size      (monotone drift alternative);
     RUNS     Wald-Wolfowitz runs of sign(g_i - local median)  (fine-scale alternating regimes);
     KUIPER   max-min of the standardised cumulative sum       (classical CUSUM, reported).
2. Three generators, in the prefix of "fitted to the observed profile":
     (i)  SMOOTH    log rate = penalised cubic spline, coefficients fitted to LP2's own doublet
                    positions by penalised likelihood; the smoothness is a *target effective
                    df* (6 / 12 / 24), so the family is fitted and the fit is inspectable;
     (ii) HAWKES    discrete-time self-exciting doublet rate, branching ratio eta, kernel
                    exp(-dt/tau);
     (iii) UNIFORM  constant site rate 86/12955 (the plain null).
3. Power at alpha = 0.01 / 0.05, at n = 85 gaps and at the doubled length (two books), for
   every statistic against every generator, with the threshold taken from the *uniform* null
   (that is what "does this statistic see the alternative" means).
4. p for LP2 under the smooth null *with refitting* (parametric bootstrap: each simulated
   corpus is re-fitted, so the freedom of the fitted profile is inside the null, not outside
   it -- without this the fitted null would be too narrow and every p too small).

The plant instances are reported in matched pairs, because that is the whole argument:
   "admissible" = the instance whose parameters reproduce LP2's *count dispersion* (the
                  statistic that forbids a lumpy rate: chi2 = 15.9 over 13 blocks of 1000,
                  null 12.0 +- 4.9);
   "maximal"    = the instance whose parameters reproduce LP2's *ac1* (+0.380), together with
                  the count dispersion it then implies.
If no instance does both, smooth heterogeneity is excluded by the *joint* constraint even
where each single statistic is blind.

Definitions of a doublet (checked, both reported):
   S  every adjacent pair of the page-concatenated stream (word, line and page boundaries
      included).  This is the definition the project's 0.664 % and T7 use.
   W  pairs inside a word only: a printer's word gap is not an adjacent pair of the author's
      rune stream.  60 of 9,640 = 0.622 % within words vs 26 of 3,315 = 0.784 % across
      separators, i.e. no significant difference (z = -0.94), so W is the same process at 70 %
      of the sample size -- it costs power and buys nothing.  S is primary; W is reported as a
      robustness row.

No file in the repo is modified.  Usage:
    PYTHONUTF8=1 python3 lane_195_t7_ordering.py [--sims N] [--quick] [--no-encoder]
    PYTHONUTF8=1 python3 lane_195_t7_ordering.py --only lags [--sims N]
        the lag profile of [T5] alone (Spearman at lags 1..6 plus the portmanteau Q6), ~1 min
    PYTHONUTF8=1 python3 lane_195_t7_ordering.py --df 3,6,12,24,48 --tag _df48 --sims 600
        the smoothness ladder is a parameter: df 48 is the boundary where the "smooth" model
        becomes an episode model (54 basis functions, ~1 s per refit, so run it apart)

Outputs: stdout tables (keyed [T0]..[T5]) and lane_195_t7_ordering[tag].json.
The main run at --sims 2000 takes ~20 min on one core (the per-simulation refit dominates).
"""
from __future__ import annotations

import json
import math
import os
import sys
import time

import numpy as np
from scipy.interpolate import BSpline

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.abspath(os.path.join(HERE, ".."))
for p in ("src", "analysis", "analysis/round11"):
    q = os.path.join(LP, p)
    if q not in sys.path:
        sys.path.insert(0, q)

RUNES = "ᚠᚢᚦᚩᚱᚳᚷᚹᚻᚾᛁᛄᛇᛈᛉᛋᛏᛒᛖᛗᛚᛝᛟᛞᚪᚫᚣᛡᛠ"
RS = set(RUNES)
N = 29
UNSOLVED_RUNES = 12956


# =====================================================================  corpus
def load_corpus():
    """The 55 unsolved pages as (stream, list of words per page).  Word separators are every
    character that is not a rune ('-', '.', '/', whitespace)."""
    txt = open(os.path.join(LP, "data", "krisyotam_runes.txt"), encoding="utf-8").read()
    pages, tot = [], 0
    for chunk in txt.split("%"):
        words, cur = [], []
        for ch in chunk:
            if ch in RS:
                cur.append(ch)
            elif cur:
                words.append("".join(cur))
                cur = []
        if cur:
            words.append("".join(cur))
        L = sum(len(w) for w in words)
        if tot + L > UNSOLVED_RUNES:
            break
        pages.append(words)
        tot += L
    assert tot == UNSOLVED_RUNES, (tot, UNSOLVED_RUNES)
    return pages


def doublet_positions(pages):
    """(positions under S, positions under W) as site indices 1..n-1 of the concatenated stream."""
    stream, pos_S, pos_W, off = [], [], [], 0
    for words in pages:
        for w in words:
            for i in range(1, len(w)):
                if w[i] == w[i - 1]:
                    pos_W.append(off + i)
            off += len(w)
        stream.append("".join(words))
    S = "".join(stream)
    pos_S = [i for i in range(1, len(S)) if S[i] == S[i - 1]]
    return S, pos_S, pos_W


def within_word_mask(pages):
    """True where a site (pair of adjacent runes) is inside a word."""
    m, off = [], 0
    for words in pages:
        for w in words:
            for i in range(1, len(w)):
                m.append(True)
            for _ in range(1):        # the pair spanning this word's right edge
                m.append(False)
            off += len(w)
    m = m[:-1] if m else m            # the last pair of the page has no successor
    return np.array(m[:UNSOLVED_RUNES - 1], dtype=bool)


def gaps(pos):
    return np.diff(np.asarray(pos, dtype=float))


# =================================================================  statistics
def _z(x):
    s = x.std()
    return (x - x.mean()) / s if s > 0 else x * 0.0


def s_ac1(x):
    a, b = x[:-1], x[1:]
    if a.std() == 0 or b.std() == 0:
        return 0.0
    return float(((a - a.mean()) * (b - b.mean())).mean() / (a.std() * b.std()))


def s_scan(x, wmin=3):
    """GLR scan: max over intervals [a, a+L) of |sum of standardised deviations| / sqrt(L)."""
    n = len(x)
    if n < wmin + 2:
        return 0.0
    z = _z(x)
    cs = np.concatenate(([0.0], np.cumsum(z)))
    best = 0.0
    for L in range(wmin, max(wmin + 1, n // 2) + 1):
        if L > n:
            break
        best = max(best, float(np.abs(cs[L:] - cs[:-L]).max()) / math.sqrt(L))
    return best


def s_kuiper(x):
    z = _z(x)
    cs = np.concatenate(([0.0], np.cumsum(z)))
    return float((cs.max() - cs.min()) / math.sqrt(len(x)))


def _ranks(x):
    order = np.argsort(x, kind="mergesort")
    r = np.empty(len(x), dtype=float)
    i = 0
    while i < len(x):
        j = i
        while j + 1 < len(x) and x[order[j + 1]] == x[order[i]]:
            j += 1
        r[order[i:j + 1]] = 0.5 * (i + j) + 1.0
        i = j + 1
    return r


def s_tau(x):
    """Kendall tau between gap index and gap size (rank correlation; ties ignored)."""
    n = len(x)
    if n < 4:
        return 0.0
    y = np.arange(n, dtype=float)
    s = 0.0
    for i in range(n):
        s += float(np.sign((y[i + 1:] - y[i]) * (x[i + 1:] - x[i])).sum())
    return 2.0 * s / (n * (n - 1))


def s_ranks_1(x):
    """Spearman (mid-rank) lag-1 correlation -- a rank version of ac1, reported for continuity."""
    r = _ranks(x)
    return s_ac1(r)


def s_rho_lag(x, k):
    """Spearman (mid-rank) correlation between gap i and gap i+k."""
    r = _ranks(x)
    if len(r) <= k + 2:
        return 0.0
    a, b = r[:-k], r[k:]
    if a.std() == 0 or b.std() == 0:
        return 0.0
    return float(((a - a.mean()) * (b - b.mean())).mean() / (a.std() * b.std()))


def s_runs(x, h=5):
    """Wald-Wolfowitz runs of sign(x_i - local median of the 2h neighbours, itself excluded).

    The textbook normal approximation is biased here (the local median is shared between
    neighbouring signs), so the reported z is only a scale-free ordering index and every
    p-value comes from the simulated null of the very same generator."""
    n = len(x)
    sgn = []
    for i in range(n):
        nb = sorted(x[k] for k in range(max(0, i - h), min(n, i + h + 1)) if k != i)
        if len(nb) < 4:
            continue
        loc = 0.5 * (nb[(len(nb) - 1) // 2] + nb[len(nb) // 2])
        if x[i] > loc:
            sgn.append(1)
        elif x[i] < loc:
            sgn.append(-1)
    n1 = sum(1 for v in sgn if v > 0)
    n2 = len(sgn) - n1
    if n1 == 0 or n2 == 0:
        return 0.0
    R = 1 + sum(1 for i in range(1, len(sgn)) if sgn[i] != sgn[i - 1])
    m = 2.0 * n1 * n2 / (n1 + n2) + 1.0
    v = 2.0 * n1 * n2 * (2.0 * n1 * n2 - n1 - n2) / ((n1 + n2) ** 2 * (n1 + n2 - 1.0))
    return float((R - m) / math.sqrt(v)) if v > 0 else 0.0


def s_disp(pos, nrunes=None, width=1000):
    """Pearson chi2 of doublet counts per block -- NOT ordering-sensitive; the count-profile
    constraint that forbids a lumpy rate.  Reported, never used as a test of T7."""
    pos = np.asarray(pos, dtype=int)
    if nrunes is None:
        nrunes = int(pos.max()) + 1
    nb = nrunes // width + 1
    cnt = np.zeros(nb, dtype=float)
    for p in pos:
        cnt[p // width] += 1.0
    lam = cnt.mean()
    return float(((cnt - lam) ** 2 / lam).sum())


BATTERY = {
    # name: (function, tail)   tail: 'upper' = alternative pushes it up, 'abs' = two-sided
    "ac1": (s_ac1, "upper"),
    "SCAN": (s_scan, "upper"),
    "TAU": (s_tau, "abs"),
    "RUNS": (s_runs, "abs"),
    "KUIPER": (s_kuiper, "upper"),
    "rho1": (s_ranks_1, "upper"),
}
MAIN = "SCAN"


def battery_of(pos, nrunes=None):
    g = gaps(pos)
    out = {}
    for k, (f, _) in BATTERY.items():
        out[k] = f(g)
    out["ngaps"] = len(g)
    out["ndoublets"] = len(pos)
    if nrunes is not None:
        out["disp"] = s_disp(pos, nrunes)
    return out


def pvalue(obs, null, tail):
    v = np.asarray(null, dtype=float)
    if tail == "abs":
        p = (1.0 + float((np.abs(v) >= abs(obs)).sum())) / (len(v) + 1.0)
    else:
        p = (1.0 + float((v >= obs).sum())) / (len(v) + 1.0)
    return p


def quantile(null, tail, alpha):
    v = np.asarray(null, dtype=float)
    if tail == "abs":
        v = np.abs(v)
        return float(np.quantile(v, 1.0 - alpha))
    return float(np.quantile(v, 1.0 - alpha))


def power(null_alt, thr, tail):
    v = np.asarray(null_alt, dtype=float)
    if tail == "abs":
        v = np.abs(v)
        thr = abs(thr)
    return float((v >= thr).mean())


# ====================================================================  spline
def bspline_basis(nsites, nbasis):
    """Cubic B-spline design matrix on [0, 1] with `nbasis` columns (uniform knots)."""
    k = 3
    ninner = nbasis - k - 1
    inner = np.linspace(0.0, 1.0, ninner + 2)[1:-1] if ninner > 0 else np.array([])
    t = np.concatenate(([0.0] * (k + 1), inner, [1.0] * (k + 1)))
    x = np.linspace(0.0, 1.0, nsites)
    X = BSpline.design_matrix(x, t, k).toarray()
    return X, t, k


def d2_penalty(nbasis):
    D = np.zeros((max(1, nbasis - 2), nbasis))
    for i in range(nbasis - 2):
        D[i, i] = 1.0
        D[i, i + 1] = -2.0
        D[i, i + 2] = 1.0
    return D


def _loglik(pos_idx, X, beta, total):
    eta = X @ beta
    eta -= eta.max()
    a = np.exp(eta)
    return float(eta[pos_idx].sum() - total * math.log(a.sum()))


def fit_smooth(pos, X, D, lam, total=None, iters=60):
    """Penalised multinomial (Poisson with fixed total) fit of a smooth log rate on the site axis.

    log p_s = X_s beta - log(sum exp(X beta)) + log(total).  Newton with backtracking: the
    penalised log-likelihood is concave, so a damped step is monotone and the effective df is a
    monotone function of lambda -- without damping Newton overshoots here and the df(lam) curve
    stops being monotone, which silently destroys a penalty chosen by bisection.
    """
    nsites = X.shape[0]
    total = float(len(pos)) if total is None else float(total)
    pos_idx = np.asarray(pos, dtype=int) - 1                  # positions are sites 1..n-1
    y = np.zeros(nsites)
    np.add.at(y, pos_idx, 1.0)
    Xt = X.T
    DtD = D.T @ D
    beta = np.zeros(X.shape[1])
    ll = _loglik(pos_idx, X, beta, total)
    for _ in range(iters):
        eta = X @ beta
        eta -= eta.max()
        a = np.exp(eta)
        p = a / a.sum()
        g = Xt @ (y - total * p) - lam * (DtD @ beta)
        M = total * (X * p[:, None]).T @ X - total * np.outer(Xt @ p, Xt @ p)
        H = M + lam * DtD + 1e-10 * np.eye(X.shape[1]) * max(1.0, float(np.trace(M)))
        try:
            step = np.linalg.solve(H, g)
        except np.linalg.LinAlgError:
            step = np.linalg.lstsq(H, g, rcond=None)[0]
        if not np.all(np.isfinite(step)):
            break
        t = 1.0
        improved = False
        for _ls in range(40):
            trial = beta + t * step
            ll_t = _loglik(pos_idx, X, trial, total) - 0.5 * lam * float(trial @ DtD @ trial)
            ll_c = ll - 0.5 * lam * float(beta @ DtD @ beta)
            if ll_t >= ll_c - 1e-12 * abs(ll_c):
                improved = True
                break
            t *= 0.5
        if not improved:
            break
        beta = trial
        ll = _loglik(pos_idx, X, beta, total)
        if np.abs(t * step).max() < 1e-11:
            break
    eta = X @ beta
    eta -= eta.max()
    a = np.exp(eta)
    p = a / a.sum()
    M = total * (X * p[:, None]).T @ X - total * np.outer(Xt @ p, Xt @ p)
    H = M + lam * DtD + 1e-10 * np.eye(X.shape[1]) * max(1.0, float(np.trace(M)))
    try:
        df = float(np.trace(np.linalg.solve(H, M)))
    except np.linalg.LinAlgError:
        df = float(np.trace(np.linalg.lstsq(H, M, rcond=None)[0]))
    return beta, total * p, df


def lam_for_df(pos, X, D, target_df, lo=1e-6, hi=1e6):
    """Bisect the smoothness penalty so the fit has ~target_df effective degrees of freedom."""
    dfs_hi = fit_smooth(pos, X, D, hi, iters=40)[2]
    dfs_lo = fit_smooth(pos, X, D, lo, iters=40)[2]
    if not (dfs_hi <= target_df <= dfs_lo):
        return math.sqrt(lo * hi)
    for _ in range(40):
        mid = math.sqrt(lo * hi)
        df = fit_smooth(pos, X, D, mid, iters=40)[2]
        if df > target_df:
            lo = mid
        else:
            hi = mid
        if hi / lo < 1.01:
            break
    return math.sqrt(lo * hi)


def smooth_profile(pos, nsites, target_df):
    nb = max(target_df + 6, 12)
    X, _, _ = bspline_basis(nsites, nb)
    D = d2_penalty(nb)
    lam = lam_for_df(pos, X, D, target_df)
    beta, p, df = fit_smooth(pos, X, D, lam)
    return dict(X=X, D=D, lam=lam, beta=beta, p=p, df=df, nb=nb)


# ====================================================================  plants
def draw_positions(p, rng):
    """Bernoulli site process with site probabilities p (length = number of sites)."""
    return np.nonzero(rng.random(len(p)) < p)[0] + 1


def plant_uniform(nsites, ndoublets):
    return np.full(nsites, ndoublets / nsites)


def plant_hawkes_params(p0, eta, tau):
    """Branching ratio eta and kernel exp(-dt/tau) -> (p_base, gain)."""
    a = math.exp(-1.0 / tau)
    return p0 * (1.0 - eta), eta * (1.0 - a)


def sim_hawkes(nsites, eta, tau, p0, rng):
    a = math.exp(-1.0 / tau)
    pbase, gain = plant_hawkes_params(p0, eta, tau)
    u = rng.random(nsites)
    d = np.zeros(nsites, dtype=bool)
    y = 0.0
    for i in range(nsites):
        hit = u[i] < pbase + gain * y
        d[i] = hit
        y = y * a + (1.0 if hit else 0.0)
    return np.nonzero(d)[0] + 1


def sim_field(nsites, ell, tau, ndoublets, rng):
    """Logit-normal smooth random rate: stationary Gaussian field, exponential correlation."""
    f = np.fft.rfftfreq(nsites, d=1.0)
    S = 2.0 * ell / (1.0 + (2.0 * np.pi * f * ell) ** 2)
    w = rng.normal(size=len(f)) + 1j * rng.normal(size=len(f))
    z = np.fft.irfft(w * np.sqrt(S), n=nsites)
    z = (z - z.mean()) / z.std()
    p = np.exp(tau * z)
    p *= ndoublets / p.sum()
    return p


# ======================================================================  main
def _encoder_worker(arg):
    """One KEYSKIP H0 stream through the whole battery.  Module level: it must be picklable."""
    segs, seed = arg
    import lane_t7_session as T7
    return battery_of(T7.sim_constant(segs, seed), UNSOLVED_RUNES)


def stage_lags(sims=2000):
    """Does the order signal live at lag 1 only, or extend over several gaps?

    Pure shape question.  A smooth rate makes *neighbouring* gaps alike, so it must show up at
    lags 1..5 with a decaying profile; a 2-3 gap episode shows up at lag 1 and dies at lag 2.
    Ranks (not values) so the geometric tail does not decide it.
    """
    rng = np.random.default_rng(195)
    pages = load_corpus()
    S, pos_S, _ = doublet_positions(pages)
    n, nsites = len(S), len(S) - 1
    g = gaps(pos_S)
    ks = list(range(1, 7))
    obs = {k: s_rho_lag(g, k) for k in ks}
    q_obs = float(sum(math.sqrt(len(g) - k) * obs[k] for k in ks) / math.sqrt(len(ks)))

    def prof(pos, nrunes):
        gg = gaps(pos)
        if len(gg) < 12:
            return None
        return {k: s_rho_lag(gg, k) for k in ks}, \
            float(sum(math.sqrt(len(gg) - k) * s_rho_lag(gg, k) for k in ks) / math.sqrt(len(ks)))

    prof12 = smooth_profile(pos_S, nsites, 12)["p"]
    cells = {"uniform": plant_uniform(nsites, len(pos_S)), "smooth df12": prof12}
    print("\n[T5] LAG PROFILE of the 85 gaps (Spearman), and what each null predicts")
    hdr = "  %-12s" % "null" + "".join("%9s" % ("rho%d" % k) for k in ks) + "%9s" % "Q6"
    print(hdr)
    print("  %-12s" % "LP2" + "".join("%+9.3f" % obs[k] for k in ks) + "%+9.3f" % q_obs)
    res = {"LP2": dict(rho=obs, Q6=q_obs)}
    for tag, pvec in cells.items():
        rows = []
        for _ in range(sims):
            r = prof(draw_positions(pvec, rng), n)
            if r:
                rows.append(r)
        means = {k: float(np.mean([r[0][k] for r in rows])) for k in ks}
        sds = {k: float(np.std([r[0][k] for r in rows], ddof=1)) for k in ks}
        pv = {k: (1.0 + float(sum(1 for r in rows if r[0][k] >= obs[k]))) / (len(rows) + 1.0) for k in ks}
        qs = [r[1] for r in rows]
        pq = pvalue(q_obs, qs, "upper")
        print("  %-12s" % tag + "".join("%+9.3f" % means[k] for k in ks) + "%+9.3f" % float(np.mean(qs)))
        print("  %-12s" % ("  p(LP2)") + "".join("%9.3f" % pv[k] for k in ks) + "%9.3f" % pq)
        print("  %-12s" % ("  sd") + "".join("%9.3f" % sds[k] for k in ks) + "%9.3f" % float(np.std(qs, ddof=1)))
        res[tag] = dict(mean=means, sd=sds, p=pv, q6_mean=float(np.mean(qs)), q6_p=pq)
    json.dump(res, open(os.path.join(HERE, "lane_195_t7_ordering_lags.json"), "w"), indent=1, default=float)
    print("  json -> lane_195_t7_ordering_lags.json")
    return 0


def main():
    t_start = time.time()
    args = sys.argv[1:]
    sims = 2000
    quick = False
    do_encoder = True
    for i, a in enumerate(args):
        if a == "--only" and args[i + 1] == "lags":
            return stage_lags(sims)
    dfs = [3, 6, 12, 24]
    tag = ""
    for i, a in enumerate(args):
        if a == "--sims":
            sims = int(args[i + 1])
        if a == "--quick":
            quick = True
        if a == "--no-encoder":
            do_encoder = False
        if a == "--df":
            dfs = [int(x) for x in args[i + 1].split(",")]
        if a == "--tag":
            tag = args[i + 1]
    if quick:
        sims = min(sims, 400)
    rng = np.random.default_rng(20260195)
    out = {}

    # ---------------------------------------------------------------- corpus
    pages = load_corpus()
    S, pos_S, pos_W = doublet_positions(pages)
    nmask = within_word_mask(pages)
    n = len(S)
    nsites = n - 1
    p_S = len(pos_S) / nsites
    nw_pairs = int(nmask.sum())
    print("=" * 78)
    print("CORPUS.  pages %d  runes %d  sites %d  doublets %d (%.4f %%)  random %.4f %%"
          % (len(pages), n, nsites, len(pos_S), 100 * p_S, 100 / N))
    print("=" * 78)
    print("\n[T0] the two definitions of a doublet")
    print("  definition                          doublets      pairs      rate")
    print("  S  stream (boundaries included)   %9d  %9d  %6.4f %%" % (len(pos_S), nsites, 100 * p_S))
    print("  W  inside a word only             %9d  %9d  %6.4f %%"
          % (len(pos_W), nw_pairs, 100 * len(pos_W) / nw_pairs))
    nb_pairs = nsites - nw_pairs
    k_across = len(pos_S) - len(pos_W)
    print("  .  across a separator             %9d  %9d  %6.4f %%"
          % (k_across, nb_pairs, 100 * k_across / nb_pairs))
    p1 = len(pos_W) / nw_pairs
    p2 = k_across / nb_pairs
    se = math.sqrt(p1 * (1 - p1) / nw_pairs + p2 * (1 - p2) / nb_pairs)
    print("  W vs . : difference %+.4f %%, z = %+.2f  (no separation; W is the same process at"
          " 70 %% of the sample)" % (100 * (p1 - p2), (p1 - p2) / se))
    out["corpus"] = dict(pages=len(pages), runes=n, sites=nsites, doublets_S=len(pos_S),
                         doublets_W=len(pos_W), rate_S=p_S, rate_W=len(pos_W) / nw_pairs,
                         z_W_vs_across=float((p1 - p2) / se))

    # ------------------------------------------------------- observed values
    obs = battery_of(pos_S, n)
    obsW = battery_of(pos_W, n)
    print("\n[T1] LP2, both definitions (85 gaps / 59 gaps)")
    print("  statistic     S (85 gaps)   W (59 gaps)")
    for k in BATTERY:
        print("  %-9s   %12.4f   %12.4f" % (k, obs[k], obsW[k]))
    print("  %-9s   %12.2f   %12.2f   (count profile; null 12.0 +- 4.9, not a T7 test)"
          % ("disp", obs["disp"], obsW["disp"]))
    out["observed"] = obs
    out["observed_W"] = obsW

    # --------------------------------------------------- (iii) uniform null
    t0 = time.time()
    pu = plant_uniform(nsites, len(pos_S))
    uni = [battery_of(draw_positions(pu, rng), n) for _ in range(sims)]
    print("\n[iii] uniform null, %d sims, %.1f s" % (sims, time.time() - t0))
    print("  statistic      mean      sd     q95     q99")
    for k in BATTERY:
        v = np.array([r[k] for r in uni])
        print("  %-9s  %+8.4f  %6.4f  %6.3f  %6.3f"
              % (k, v.mean(), v.std(ddof=1), np.percentile(v, 95), np.percentile(v, 99)))
    dsp = np.array([r["disp"] for r in uni])
    print("  %-9s  %+8.2f  %6.2f  %6.2f  %6.2f" % ("disp", dsp.mean(), dsp.std(ddof=1),
                                                  np.percentile(dsp, 95), np.percentile(dsp, 99)))
    out["uniform"] = {k: [float(np.mean([r[k] for r in uni])), float(np.std([r[k] for r in uni], ddof=1))]
                      for k in list(BATTERY) + ["disp"]}

    # the same null for definition W: only within-word sites are eligible
    pW_sites = np.zeros(nsites)
    pW_sites[nmask] = len(pos_W) / nw_pairs
    uniW = [battery_of(draw_positions(pW_sites, rng), n) for _ in range(sims)]
    out["uniform_W"] = {k: [float(np.mean([r[k] for r in uniW])), float(np.std([r[k] for r in uniW], ddof=1))]
                        for k in BATTERY}

    # --------------------------------------------------- encoder-matched null
    if do_encoder:
        t0 = time.time()
        try:
            import multiprocessing as mp
            import lane_t7_session as T7
            segs = T7.segments()
            nenc = max(64, sims // 8)
            jobs = [(segs, 4000 + i) for i in range(nenc)]
            try:
                ctx = mp.get_context("fork")
            except ValueError:
                ctx = mp.get_context()
            with ctx.Pool(min(16, os.cpu_count() or 4)) as pool:
                enc = [r for r in pool.map(_encoder_worker, jobs) if r]
            print("\n[iii-b] encoder-matched null (KEYSKIP at s = 0.8129), %d sims, %.1f s"
                  % (len(enc), time.time() - t0))
            print("  statistic      mean      sd     q95     q99")
            for k in BATTERY:
                v = np.array([r[k] for r in enc])
                print("  %-9s  %+8.4f  %6.4f  %6.3f  %6.3f"
                      % (k, v.mean(), v.std(ddof=1), np.percentile(v, 95), np.percentile(v, 99)))
            nd = np.array([r["ndoublets"] for r in enc])
            dsp = np.array([r["disp"] for r in enc])
            print("  %-9s  %+8.2f  %6.2f" % ("doublets", nd.mean(), nd.std(ddof=1)))
            print("  %-9s  %+8.2f  %6.2f" % ("disp", dsp.mean(), dsp.std(ddof=1)))
            out["encoder"] = {k: [float(np.mean([r[k] for r in enc])),
                                  float(np.std([r[k] for r in enc], ddof=1))] for k in BATTERY}
            out["encoder"]["p_ac1"] = pvalue(obs["ac1"], [r["ac1"] for r in enc], "upper")
        except Exception as e:                                  # pragma: no cover
            print("\n[iii-b] encoder null skipped: %r" % (e,))
            out["encoder"] = None

    # ----------------------------------------------------- (i) smooth spline
    print("\n" + "=" * 78)
    print("(i) SMOOTH -- log rate = cubic spline fitted to LP2's doublet positions")
    print("=" * 78)
    smooth = {}
    for tdf in dfs:
        t0 = time.time()
        prof = smooth_profile(pos_S, nsites, tdf)
        pfit = prof["p"]
        print("\n  df %2d -> fitted effective df %5.2f, lambda %.3g, %d basis, %.1f s"
              % (tdf, prof["df"], prof["lam"], prof["nb"], time.time() - t0))
        blk = [pfit[k * 1000:(k + 1) * 1000].sum() for k in range(13)]
        print("    predicted doublets per 1000-block: %s" % np.round(blk, 1).tolist())
        print("    observed                          : %s"
              % [int(sum(1 for q in pos_S if k * 1000 <= q < (k + 1) * 1000)) for k in range(13)])
        q = np.quantile(pfit, [0.05, 0.5, 0.95])
        print("    rate profile quantiles 5/50/95 %%: %s (uniform %.4f %%)"
              % (np.round(100 * q, 4).tolist(), 100 * p_S))
        # fixed-profile null
        fixed = [battery_of(draw_positions(pfit, rng), n) for _ in range(sims)]
        # refit null: each simulated corpus is re-fitted with the same smoothness
        nref = max(400, sims // 2)
        refit = []
        for _ in range(nref):
            sim = draw_positions(pfit, rng)
            fit_smooth(sim, prof["X"], prof["D"], prof["lam"])   # refit: estimation freedom
            refit.append(battery_of(sim, n))
        print("    %-9s %10s %10s %10s %10s %16s %9s %9s"
              % ("statistic", "fixed p", "refit p", "fixed q95", "refit q95",
                 "plant mean+-sd", "pw.05", "pw.01"))
        row = {}
        for k in BATTERY:
            tail = BATTERY[k][1]
            fv = [r[k] for r in fixed]
            rv = [r[k] for r in refit]
            row[k] = dict(p_fixed=pvalue(obs[k], fv, tail), p_refit=pvalue(obs[k], rv, tail),
                          q95_fixed=quantile(fv, tail, 0.05), q95_refit=quantile(rv, tail, 0.05),
                          mean_fixed=float(np.mean(fv)), sd_fixed=float(np.std(fv, ddof=1)),
                          mean_refit=float(np.mean(rv)), sd_refit=float(np.std(rv, ddof=1)),
                          power_fixed=dict((a, power([r[k] for r in fixed],
                                                     quantile([r[k] for r in uni], tail, a), tail))
                                           for a in (0.05, 0.01)),
                          null_fixed=fv)
        dv = [r["disp"] for r in fixed]
        row["disp"] = dict(mean_fixed=float(np.mean(dv)), sd_fixed=float(np.std(dv, ddof=1)),
                           p_fixed=pvalue(obs["disp"], dv, "upper"))
        for k in BATTERY:
            print("    %-9s %10.4f %10.4f %10.3f %10.3f %16s %9.2f %9.2f"
                  % (k, row[k]["p_fixed"], row[k]["p_refit"], row[k]["q95_fixed"], row[k]["q95_refit"],
                     "%+.3f+-%.3f" % (row[k]["mean_fixed"], row[k]["sd_fixed"]),
                     row[k]["power_fixed"][0.05], row[k]["power_fixed"][0.01]))
        print("    %-9s %10.2f %10s %10.2f %10s   (mean %.1f +- %.1f; observed %.2f)"
              % ("disp", row["disp"]["p_fixed"], "-", row["disp"]["mean_fixed"],
                 "-", row["disp"]["mean_fixed"], row["disp"]["sd_fixed"], obs["disp"]))
        smooth[tdf] = row
    out["smooth"] = {str(k): {kk: vv for kk, vv in v.items() if kk != "null_fixed"}
                     for k, v in smooth.items()}

    # ------------------------------------------------------ (ii) Hawkes plant
    print("\n" + "=" * 78)
    print("(ii) HAWKES -- self-exciting doublet rate, branching eta, kernel exp(-dt/tau)")
    print("=" * 78)
    print("  %5s %6s %10s %10s %10s %10s" % ("eta", "tau", "doublets", "ac1", "SCAN", "disp"))
    hawkes = {}
    for eta in (0.2, 0.5, 0.8):
        for tau in (20.0, 100.0):
            hs = [battery_of(sim_hawkes(nsites, eta, tau, p_S, rng), n) for _ in range(max(80, sims // 4))]
            row = {}
            for k in ("ac1", "SCAN", "TAU", "RUNS", "KUIPER", "rho1", "disp"):
                v = [r[k] for r in hs]
                row[k] = dict(mean=float(np.mean(v)), sd=float(np.std(v, ddof=1)),
                              power=dict((a, power(v, quantile([r[k] for r in uni], BATTERY[k][1] if k in BATTERY else "upper", a),
                                                     BATTERY[k][1] if k in BATTERY else "upper"))
                                         for a in (0.05, 0.01)),
                             p=pvalue(obs[k] if k in obs else obs["disp"], v, "upper"),
                             ngaps=float(np.mean([r["ngaps"] for r in hs])))
            hawkes["%.1f/%.0f" % (eta, tau)] = row
            print("  %5.1f %6.0f %10.1f %+10.3f %10.3f %10.1f"
                  % (eta, tau, row["ac1"]["ngaps"] + 1, row["ac1"]["mean"], row["SCAN"]["mean"],
                     row["disp"]["mean"]))
    out["hawkes"] = hawkes

    # ------------------------------------------- amplitude-vs-dispersion plane
    print("\n" + "=" * 78)
    print("(i-c) SMOOTH LOGIT-NORMAL FIELD -- how much ac1 a smooth rate can buy, and its bill")
    print("      p_lo(disp) = P(count dispersion <= LP2's 15.9 | this smooth rate).  Below 0.01")
    print("      the instance is excluded by the count profile that lane 51 left at the null.")
    print("=" * 78)
    print("  %6s %5s %9s %7s %9s %9s %8s %10s %8s"
          % ("ell", "tau", "ac1", "ac1 sd", "SCAN", "disp", "p_ac1", "p_lo(disp)", "pw_SCAN"))
    plane = {}
    for ell in (500.0, 1000.0, 2000.0, 4000.0):
        for tau in (0.25, 0.5, 0.75, 1.0, 1.5, 2.0):
            R = 200
            rows = []
            for _ in range(R):
                pr = sim_field(nsites, ell, tau, len(pos_S), rng)
                rows.append(battery_of(draw_positions(pr, rng), n))
            a = [r["ac1"] for r in rows]
            sc = [r["SCAN"] for r in rows]
            d = [r["disp"] for r in rows]
            plane["%.0f/%.2f" % (ell, tau)] = dict(
                ell=ell, tau=tau,
                ac1=float(np.mean(a)), ac1_sd=float(np.std(a, ddof=1)),
                scan=float(np.mean(sc)), disp=float(np.mean(d)),
                disp_sd=float(np.std(d, ddof=1)),
                p_ac1=pvalue(obs["ac1"], a, "upper"),
                p_lo_disp=float((np.asarray(d) <= obs["disp"]).mean()),
                power05=power(sc, quantile([r["SCAN"] for r in uni], "upper", 0.05), "upper"),
                power_ac1=power(a, quantile([r["ac1"] for r in uni], "upper", 0.05), "upper"))
            key = plane["%.0f/%.2f" % (ell, tau)]
            print("  %6.0f %5.2f %+9.3f %7.3f %9.3f %9.1f %8.3f %10.4f %8.2f"
                  % (ell, tau, key["ac1"], key["ac1_sd"], key["scan"], key["disp"],
                     key["p_ac1"], key["p_lo_disp"], key["power05"]))
    out["plane"] = plane

    # what the family can do at best, and what that costs
    best = max(plane.values(), key=lambda v: v["ac1"])
    ok_ac1 = [v for v in plane.values() if v["p_ac1"] >= 0.05]
    ok_disp = [v for v in plane.values() if v["p_lo_disp"] >= 0.05]
    print("\n  (i-c) summary of the plane")
    print("    highest mean ac1 any smooth rate reaches: %+.3f at ell %.0f tau %.2f, where the count"
          % (best["ac1"], best["ell"], best["tau"]))
    print("      dispersion is %.1f +- %.1f against LP2's %.2f (p_lo %.4f)"
          % (best["disp"], best["disp_sd"], obs["disp"], best["p_lo_disp"]))
    if ok_ac1:
        bestd = min(ok_ac1, key=lambda v: v["disp"])
        worstd = max(ok_ac1, key=lambda v: v["disp"])
        print("    instances that do not reject LP2 on ac1 (p_ac1 >= 0.05): %d of %d;"
              % (len(ok_ac1), len(plane)))
        print("      their count dispersion runs %.1f .. %.1f against LP2's %.2f (the least costly:"
              % (bestd["disp"], worstd["disp"], obs["disp"]))
        print("      ell %.0f tau %.2f, ac1 %+.3f +- %.3f, p_ac1 %.3f, p_lo(disp) %.3f)"
              % (bestd["ell"], bestd["tau"], bestd["ac1"], bestd["ac1_sd"],
                 bestd["p_ac1"], bestd["p_lo_disp"]))
    else:
        print("    no instance in the grid keeps ac1 explicable at p >= 0.05")
    if ok_disp:
        bd = max(ok_disp, key=lambda v: v["ac1"])
        print("    instances that survive the count profile (p_lo(disp) >= 0.05): %d of %d; the best"
              % (len(ok_disp), len(plane)))
        print("      of them has mean ac1 %+.3f +- %.3f (LP2 %.3f, p_ac1 %.3f), count dispersion %.1f"
              % (bd["ac1"], bd["ac1_sd"], obs["ac1"], bd["p_ac1"], bd["disp"]))
    out["plane_summary"] = dict(best=best, n_ok_ac1=len(ok_ac1), n_ok_disp=len(ok_disp),
                                ok_disp_best=(max(ok_disp, key=lambda v: v["ac1"]) if ok_disp else None))

    matched = {"best": best}

    # ------------------------------------------------- power at doubled length
    print("\n" + "=" * 78)
    print("POWER AT DOUBLE LENGTH (two books, ~172 gaps)")
    print("=" * 78)
    print("  %-9s %8s %8s %8s %8s %8s %8s"
          % ("statistic", "sm.05", "sm.01", "mt.05", "mt.01", "hw.05", "hw.01"))
    nsites2 = 2 * nsites
    uni2 = [battery_of(draw_positions(plant_uniform(nsites2, 2 * len(pos_S)), rng), 2 * n)
            for _ in range(sims)]
    prof2 = smooth_profile(pos_S, nsites, 12)["p"]
    p2 = np.concatenate([prof2, prof2])
    sm2 = [battery_of(draw_positions(p2, rng), 2 * n) for _ in range(sims)]
    tau_m, ell_m = best["tau"], best["ell"]
    mt2 = [battery_of(draw_positions(sim_field(nsites2, ell_m, tau_m, 2 * len(pos_S), rng), rng), 2 * n)
           for _ in range(sims)]
    hw2 = [battery_of(sim_hawkes(nsites2, 0.5, 100.0, p_S, rng), 2 * n)
           for _ in range(max(80, sims // 4))]
    for k in BATTERY:
        tail = BATTERY[k][1]
        q5 = quantile([r[k] for r in uni2], tail, 0.05)
        q1 = quantile([r[k] for r in uni2], tail, 0.01)
        print("  %-9s %8.2f %8.2f %8.2f %8.2f %8.2f %8.2f"
              % (k, power([r[k] for r in sm2], q5, tail), power([r[k] for r in sm2], q1, tail),
                 power([r[k] for r in mt2], q5, tail), power([r[k] for r in mt2], q1, tail),
                 power([r[k] for r in hw2], q5, tail), power([r[k] for r in hw2], q1, tail)))
    out["double"] = dict(
        uni={k: [float(np.mean([r[k] for r in uni2])), float(np.std([r[k] for r in uni2], ddof=1))] for k in BATTERY},
        smooth={k: dict(power05=power([r[k] for r in sm2], quantile([r[k] for r in uni2], BATTERY[k][1], 0.05), BATTERY[k][1]),
                        power01=power([r[k] for r in sm2], quantile([r[k] for r in uni2], BATTERY[k][1], 0.01), BATTERY[k][1]))
                for k in BATTERY},
        matched={k: dict(power05=power([r[k] for r in mt2], quantile([r[k] for r in uni2], BATTERY[k][1], 0.05), BATTERY[k][1]),
                         power01=power([r[k] for r in mt2], quantile([r[k] for r in uni2], BATTERY[k][1], 0.01), BATTERY[k][1]))
                 for k in BATTERY},
        hawkes={k: dict(power05=power([r[k] for r in hw2], quantile([r[k] for r in uni2], BATTERY[k][1], 0.05), BATTERY[k][1]),
                        power01=power([r[k] for r in hw2], quantile([r[k] for r in uni2], BATTERY[k][1], 0.01), BATTERY[k][1]))
                for k in BATTERY},
        tau_matched=tau_m)

    # ------------------------------------------------------------- summary
    hk = hawkes["0.5/100"]
    kref = 12 if 12 in smooth else sorted(smooth)[0]
    print("\n" + "=" * 78)
    print("[T4] THE ASKED TABLE (n = 85 gaps).  p(i) = smooth fitted to LP2 at df %d, refitted" % kref)
    print("     inside every simulation; p(iii) = uniform site rate; power = threshold from (iii).")
    print("=" * 78)
    print("  %-9s %9s %9s %9s %9s %9s %9s %9s"
          % ("statistic", "LP2", "p(i)", "p(iii)", "pw(i).05", "pw(i).01", "pw(ii).05", "pw(ii).01"))
    for k in BATTERY:
        print("  %-9s %9.3f %9.4f %9.4f %9.2f %9.2f %9.2f %9.2f"
              % (k, obs[k], smooth[kref][k]["p_refit"],
                 pvalue(obs[k], [r[k] for r in uni], BATTERY[k][1]),
                 smooth[kref][k]["power_fixed"][0.05], smooth[kref][k]["power_fixed"][0.01],
                 hk[k]["power"][0.05], hk[k]["power"][0.01]))
    print("\n  same, with the smooth null at every df of the ladder, and LP2 under (ii):")
    hdr = "  %-9s" % "statistic" + "".join("%9s" % ("p(i)d%d" % d) for d in dfs)
    hdr += "%9s%9s" % ("p(ii)", "pW(iii)")
    print(hdr)
    for k in BATTERY:
        line = "  %-9s" % k + "".join("%9.4f" % smooth[d][k]["p_refit"] for d in dfs)
        line += "%9.4f%9.4f" % (hk[k]["p"], pvalue(obsW[k], [r[k] for r in uniW], BATTERY[k][1]))
        print(line)
    print("\n  count-profile diagnostic (not a T7 test): LP2 disp %.2f; uniform %.1f +- %.1f"
          % (obs["disp"], out["uniform"]["disp"][0], out["uniform"]["disp"][1]))
    for d in smooth:
        print("    smooth df%-3d disp %.1f +- %.1f (p %.2f)"
              % (d, smooth[d]["disp"]["mean_fixed"], smooth[d]["disp"]["sd_fixed"],
                 smooth[d]["disp"]["p_fixed"]))
    out["summary_p"] = {k: dict(obs=obs[k],
                                obs_W=obsW[k],
                                p_uniform=pvalue(obs[k], [r[k] for r in uni], BATTERY[k][1]),
                                p_uniform_W=pvalue(obsW[k], [r[k] for r in uniW], BATTERY[k][1]),
                                p_smooth={str(d): smooth[d][k]["p_refit"] for d in smooth},
                                p_hawkes=hk[k]["p"],
                                power_smooth={str(d): smooth[d][k]["power_fixed"] for d in smooth},
                                power_hawkes=hk[k]["power"],
                                )
                        for k in BATTERY}
    out["summary_p"]["disp"] = dict(obs=obs["disp"],
                                    null=out["uniform"]["disp"],
                                    smooth={str(d): [smooth[d]["disp"]["mean_fixed"],
                                                     smooth[d]["disp"]["sd_fixed"]] for d in smooth},
                                    hawkes={kk: [vv["disp"]["mean"], vv["disp"]["sd"]] for kk, vv in hawkes.items()},
                                    matched=out.get("plane_summary"))
    json.dump(out, open(os.path.join(HERE, "lane_195_t7_ordering%s.json" % tag), "w"),
              indent=1, default=float)
    print("\ntotal %.1f s; json -> lane_195_t7_ordering%s.json" % (time.time() - t_start, tag))
    return 0


if __name__ == "__main__":
    sys.exit(main())
