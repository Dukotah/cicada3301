"""Position-based T7 lab: the strict battery (PREREG-T7.md) from doublet-site positions alone.
The repo root is found by walking up from this file; set T7LAB_REPO to override."""
import math, os, sys
import numpy as np

def _find_repo():
    d = os.path.dirname(os.path.abspath(__file__))
    while d != os.path.dirname(d):
        if os.path.isdir(os.path.join(d, "challenges")) and os.path.isdir(os.path.join(d, "liber-primus")):
            return d
        d = os.path.dirname(d)
    raise SystemExit("repo root not found; set T7LAB_REPO")


REPO = os.environ.get("T7LAB_REPO") or _find_repo()
sys.path.insert(0, os.path.join(REPO, "challenges"))
_cwd = os.getcwd(); os.chdir(REPO)
import _common as C  # noqa
sys.path.insert(0, os.path.join(C.LP, "analysis", "round44", "W2-B3-doublet-sites"))
sys.path.insert(0, os.path.join(C.LP, "analysis", "round45", "T1-t7-mechanism"))
import b3lib as B  # noqa
import t1lib as T1  # noqa
X, PAGE = C.unsolved_stream()
S = T1.Struct(T1.load())
os.chdir(_cwd)
NRUNE = len(X); NPAIR = NRUNE - 1
NPG = B.N_PAGES_U
MM = np.bincount(PAGE[:-1][PAGE[:-1] == PAGE[1:]], minlength=NPG)[:NPG].astype(float)
C5 = ["n_sites", "T1_ks", "T2_gapcv2", "T3_chi2_mod29", "T4_chi2_mod60", "T6_dispersion", "T7_gap_ac1"]
EXTRA = ["S3", "S2", "F250", "F500", "F1000", "F2000", "H1", "H2", "H5"]
REAL_SITES = np.flatnonzero(X[1:] == X[:-1])
FLAT_P = (1 / 29) * (86 / 447)


def stats(s):
    s = np.sort(np.asarray(s, dtype=np.int64))
    out = {"n_sites": float(len(s))}
    if len(s) < 4:
        return None
    g = np.diff(s).astype(float)
    cnt = np.bincount(PAGE[s], minlength=NPG)[:NPG].astype(float)
    phat = cnt.sum() / MM.sum(); var = MM * phat * (1 - phat); keep = var > 0
    out["T6_dispersion"] = float((((cnt - MM * phat) ** 2 / var)[keep]).sum() / (keep.sum() - 1))
    out["T1_ks"] = B.ks_uniform(s, NRUNE)
    out["T2_gapcv2"] = float(g.var() / g.mean() ** 2)
    out["T3_chi2_mod29"] = B._chi2_uniform(s % 29, 29)
    out["T4_chi2_mod60"] = B._chi2_uniform(s % 60, 60)
    out["T7_gap_ac1"] = float(np.corrcoef(g[:-1], g[1:])[0, 1]) if len(g) > 2 and g.std() > 0 else 0.0
    h = T1.hmm_ll_all(T1.emissions(T1.bin_counts(s, S), S))
    out["S3"] = float(h.max() - h[0])
    out["S2"] = T1.ac1(T1.rank(g))
    f = T1.fano_vec(s, S.T)
    out["F250"], out["F500"], out["F1000"], out["F2000"] = map(float, f)
    out["H1"] = float((g <= 15).sum())
    out["H2"] = float(np.std(np.diff(np.log(np.maximum(g, 1)))))
    out["H5"] = float((g < g.mean() / 5).mean())
    return out


def flat_sites(rng):
    return np.flatnonzero(rng.random(NPAIR) < FLAT_P)


def to_array(rows):
    keys = C5 + EXTRA
    return np.array([[r[k] for k in keys] for r in rows if r is not None])


def evaluate(sims, obs, flat):
    """sims, flat: arrays (draws, 16) in C5+EXTRA order; obs: dict. Returns (passes, ratio, pvals, failing)."""
    keys = C5 + EXTRA
    o = np.array([obs[k] for k in keys])
    p = np.minimum(1.0, 2 * np.minimum((sims >= o).sum(0) + 1, (sims <= o).sum(0) + 1) / (len(sims) + 1))
    scale = flat[:, :7].std(0)
    ker = lambda A: float(np.mean(np.exp(-(((A[:, :7] - o[:7]) / scale) ** 2).sum(1) / 2)))
    ef = ker(flat); ratio = ker(sims) / ef if ef > 0 else float("inf")
    fail = [k for k, pv in zip(keys[:7], p[:7]) if pv < 0.05] + [k for k, pv in zip(keys[7:], p[7:]) if pv < 0.05 / 9]
    return (not fail and ratio >= 3), ratio, dict(zip(keys, p)), fail
