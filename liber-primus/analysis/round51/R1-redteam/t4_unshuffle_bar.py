"""T4: L1's unshuffle bar (z >= 10; best real 8.59 over 6.58e7 py27 seeds).
(a) null of the max: a wrong seed's unshuffle is a uniform permutation of LP2's lengths, so z = (MI - mu0)/sd0
    with L1's mu0/sd0. Simulate 4e5 permutations (exact statistic, 8 classes), check against the chi2_49 law of
    2m*MI, and compute the distribution of the max over 6.5837e7 seeds (and over 3 generators).
(b) planted-seed z depends only on the TRUE plaintext order: z of letter-count lengths in true order for 2,896-word
    windows of every library text (and LP1's plaintext, scaled), i.e. what a correct seed would score."""
import glob, json, os, re
import numpy as np
from scipy import stats
import corpus_lib as C
rng = np.random.default_rng(5104)
MU0, SD0 = 0.008555094369545529, 0.0017387190169980051
L = np.minimum(C.lp2_lens(), 8) - 1; m = len(L) - 1


def mi_batch(P):
    """P: (B, n) class sequences -> MI for each row."""
    B, nn = P.shape
    code = (P[:, :-1] * 8 + P[:, 1:]) + 64 * np.arange(B)[:, None]
    J = np.bincount(code.ravel(), minlength=64 * B).reshape(B, 8, 8).astype(float); A = J.sum(2, keepdims=True); Bm = J.sum(1, keepdims=True)
    with np.errstate(divide="ignore", invalid="ignore"):
        t = J / m * np.log(J * m / (A * Bm))
    return np.nansum(t, axis=(1, 2))


def mi1(c):
    return float(mi_batch(np.asarray(c)[None, :])[0]) if len(c) - 1 == m else None


zs = []
for _ in range(200):
    P = rng.permuted(np.tile(L, (1000, 1)), axis=1)
    zs.append((mi_batch(P) - MU0) / SD0)
zs = np.concatenate(zs)
# chi2 approx: 2 m MI ~ chi2(df_eff); fit df_eff by matching mean, and a scaled fit (a*chi2_df) by mean+var
mi_v = zs * SD0 + MU0; X2 = 2 * m * mi_v
df_m = X2.mean(); a = X2.var() / (2 * X2.mean()); dfs = X2.mean() / a
NS = 65836800
def zq(p, which):
    if which == "chi2_49": x = stats.chi2.isf(p, 49)
    elif which == "chi2_meanfit": x = stats.chi2.isf(p, df_m)
    else: x = a * stats.chi2.isf(p, dfs)
    return (x / (2 * m) - MU0) / SD0
def sf_z(z, which):
    x = (z * SD0 + MU0) * 2 * m
    if which == "chi2_49": return stats.chi2.sf(x, 49)
    if which == "chi2_meanfit": return stats.chi2.sf(x, df_m)
    return stats.chi2.sf(x / a, dfs)
emp = {str(t): float((zs >= t).mean()) for t in (3, 4, 5, 6)}
res = dict(n_perm=len(zs), z_mean=float(zs.mean()), z_sd=float(zs.std()), z_max=float(zs.max()),
           emp_tail=emp, df_meanfit=float(df_m), scaled_fit=dict(a=float(a), df=float(dfs)),
           model_tail={w: {str(t): float(sf_z(t, w)) for t in (3, 4, 5, 6)} for w in ("chi2_49", "chi2_meanfit", "scaled")})
for w in ("chi2_49", "chi2_meanfit", "scaled"):
    # distribution of the max over NS seeds: median, 95th, P(max>=8.59), P(max>=10), and over 3 generators
    med = zq(np.log(2) / NS, w); q95 = zq(-np.log(0.95) / NS, w); q05 = zq(-np.log(0.05) / NS, w)
    p859 = 1 - np.exp(-NS * sf_z(8.59, w)); p10 = 1 - np.exp(-NS * sf_z(10, w)); p10x3 = 1 - np.exp(-3 * NS * sf_z(10, w))
    res["max_over_seeds_" + w] = dict(median=float(med), q05=float(q05), q95=float(q95), P_max_ge_8p59=float(p859),
                                      P_max_ge_10=float(p10), P_any_of_3gens_ge_10=float(p10x3),
                                      z_at_FW_alpha_0p05=float(zq(0.05 / NS, w)), z_at_FW_alpha_0p05_3gens=float(zq(0.05 / (3 * NS), w)))
print(json.dumps(res, indent=1), flush=True)

# (b) true-order z on 2,896-word windows of library texts (letter counts)
def toks(f):
    raw = C.strip_gutenberg(open(f, encoding="utf-8", errors="ignore").read()).upper().replace("\u2019", "'")
    return [t.replace("'", "") for t in re.findall(r"[A-Z]+(?:'[A-Z]+)?", raw)]
LP = C.LP
fs = sorted(set(glob.glob(LP + "/data/keys/armada18/*.txt") + glob.glob(LP + "/data/keys/armada19/*.txt")
                + glob.glob(LP + "/data/keys/campaign13/*.txt") + glob.glob(LP + "/analysis/skeleton/corpus/*.txt")
                + glob.glob(LP + "/data/*.txt") + glob.glob(LP + "/data/keys/*.txt")))
fs = [f for f in fs if "quadgram" not in f and "runes" not in f and "words_expanded" not in f]
rows = []
for f in fs:
    t = toks(f)
    if len(t) < 2897 * 2:
        continue
    cls = np.minimum(np.array([len(w) for w in t]), 8) - 1
    st = rng.integers(0, len(cls) - 2897, size=20)
    zz = []
    for s0 in st:
        w = cls[s0:s0 + 2896]
        # their z uses LP2's mu0/sd0; for a fair per-window z use the window's own permutation null (60 perms)
        P = np.array([rng.permutation(w) for _ in range(60)]); nv = mi_batch(P)
        zz.append(((mi_batch(w[None, :])[0] - nv.mean()) / nv.std(), (mi_batch(w[None, :])[0] - MU0) / SD0))
    zz = np.array(zz)
    rows.append(dict(text=os.path.relpath(f, LP).replace("\\", "/"), words=len(t), z_own_median=float(np.median(zz[:, 0])),
                     z_own_min=float(zz[:, 0].min()), z_L1scale_median=float(np.median(zz[:, 1])),
                     frac_lt_10=float((zz[:, 0] < 10).mean())))
    print(rows[-1]["text"], round(rows[-1]["z_own_median"], 1), round(rows[-1]["z_own_min"], 1), rows[-1]["frac_lt_10"], flush=True)
# LP1 plaintext (short): z at its own size and scaled to 2,896 words (z ~ linear in n for fixed true MI)
lp1 = toks(LP + "/data/keys/armada18/lp1_english_forward.txt")
c1 = np.minimum(np.array([len(w) for w in lp1]), 8) - 1
def miN(c):
    j = np.zeros((8, 8)); np.add.at(j, (c[:-1], c[1:]), 1); mm = len(c) - 1
    A = j.sum(1, keepdims=True); B = j.sum(0, keepdims=True); nz = j > 0
    return float(np.sum(j[nz] / mm * np.log(j[nz] * mm / (A @ B)[nz])))
nv = np.array([miN(rng.permutation(c1)) for _ in range(4000)])
z1 = (miN(c1) - nv.mean()) / nv.std()
res["LP1_plaintext"] = dict(words=len(lp1), z_own=float(z1), excess_MI=float(miN(c1) - nv.mean()),
                            z_scaled_to_2896=float((miN(c1) - nv.mean()) / SD0))
koan = toks(LP + "/data/keys/armada18/cicada_koans_and_lp_sections.txt")
ck = np.minimum(np.array([len(w) for w in koan]), 8) - 1
nv = np.array([miN(rng.permutation(ck)) for _ in range(4000)])
res["cicada_koans_lp_sections"] = dict(words=len(koan), z_own=float((miN(ck) - nv.mean()) / nv.std()),
                                       z_scaled_to_2896=float((miN(ck) - nv.mean()) / SD0))
zm = np.array([r["z_own_median"] for r in rows]); zmin = np.array([r["z_own_min"] for r in rows])
res["library"] = dict(n_texts=len(rows), median_of_medians=float(np.median(zm)),
                      n_texts_median_lt_10=int((zm < 10).sum()), n_texts_any_window_lt_10=int((zmin < 10).sum()),
                      frac_windows_lt_10=float(np.mean([r["frac_lt_10"] for r in rows])),
                      lowest=sorted(rows, key=lambda r: r["z_own_median"])[:12])
print(json.dumps({k: res[k] for k in ("LP1_plaintext", "cicada_koans_lp_sections")}, indent=1))
print(json.dumps({k: v for k, v in res["library"].items() if k != "lowest"}, indent=1))
json.dump(dict(res, library_all=rows), open(os.path.join(C.HERE, "t4_unshuffle_bar.json"), "w"), indent=1)
