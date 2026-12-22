"""T3: do the cited statistics (lag-2..8 bleed z; share of doublets crossing a printed line break) separate a coded
filter from a HAND process that checks 'the rune I just wrote' on a continuous worksheet, laid out into lines later,
with a session-varying miss rate? Power at 5% FPR of each statistic, real layout."""
import json
import numpy as np
import l5lib as L
N = 29
d = L.load(); n = len(d["ct"]); lb = d["line"][1:] != d["line"][:-1]
rng = np.random.default_rng(45)
def machine():
    return L.gen(n, supp=0.8075, rng=rng)
def hand():
    out = np.empty(n, dtype=np.int64); out[0] = rng.integers(N); i = 1
    while i < n:
        sess = int(rng.integers(300, 1500)); miss = float(np.clip(rng.choice([0.10, 0.30]) + rng.normal(0, 0.03), 0.01, 0.6))
        end = min(n, i + sess)
        while i < end:
            v = rng.integers(N)
            if v == out[i - 1] and rng.random() > miss: continue
            out[i] = v; i += 1
    return out
def stats(s):
    same = s[1:] == s[:-1]
    eq = np.array([(s[k:] == s[:-k]).mean() for k in range(2, 9)])
    m = np.array([n - k for k in range(2, 9)])
    z = (eq * m - m / N).sum() / np.sqrt((m / N * (1 - 1 / N)).sum())
    return z, same[lb].sum() / max(same.sum(), 1), same.sum()
M = np.array([stats(machine()) for _ in range(300)]); H = np.array([stats(hand()) for _ in range(300)])
out = {}
for j, nm in enumerate(["bleed28_z", "doublet_linecross_share"]):
    lo, hi = np.quantile(M[:, j], [0.025, 0.975])
    out[nm] = dict(machine_mean=float(M[:, j].mean()), machine_sd=float(M[:, j].std()), hand_mean=float(H[:, j].mean()),
                   hand_sd=float(H[:, j].std()), power_two_sided_5pct=float(((H[:, j] < lo) | (H[:, j] > hi)).mean()))
out["doublets"] = dict(machine=float(M[:, 2].mean()), hand=float(H[:, 2].mean()))
# per-page doublet-rate dispersion: the statistic that COULD separate them
def disp(s):
    same = s[1:] == s[:-1]; pg = d["page"][1:]
    k = np.bincount(pg, weights=same); m = np.bincount(pg); p = same.mean()
    return float((((k - m * p) ** 2) / (m * p * (1 - p))).sum() / (len(m) - 1))
Md = np.array([disp(machine()) for _ in range(300)]); Hd = np.array([disp(hand()) for _ in range(300)])
out["page_rate_dispersion"] = dict(machine_mean=float(Md.mean()), hand_mean=float(Hd.mean()),
                                   power_one_sided_5pct=float((Hd > np.quantile(Md, 0.95)).mean()), real=disp(d["ct"]))
print(json.dumps(out, indent=1))
json.dump(out, open("t3_handmodel.json", "w"), indent=1)
