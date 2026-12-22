"""EXPLORATORY (not pre-registered): most favourable single arrangement of LP2's own printed-length multiset under M3L --
put the LONGEST words into one contiguous stretch of S letters (rest in random order), and the K=2 segregated split.
Upper-bounds what word-density variation of ANY kind can do for T7 given the observed length multiset."""
import json, numpy as np, t1lib as T
rng = np.random.default_rng(5454); n = T.NLP2
L = np.array(T.X.lp2()["lens"]); out = {"multiset": dict(max=int(L.max()), n_ge8=int((L >= 8).sum()), letters_in_ge8=int(L[L >= 8].sum()))}
def run(f, R=4000):
    t7, D = [], []
    for _ in range(R):
        ws = f(); p = T.m3l_sites(ws, rng); t7.append(T.t7_from_sites(p)); D.append(len(p))
    t7 = np.array(t7); D = np.array(D)
    return dict(p_T7=float((t7 >= .38).mean()), p_J=float(((t7 >= .38) & (D >= 76) & (D <= 96)).mean()), D_mean=float(D.mean()))
def sparse(S):
    o = np.argsort(-L + rng.random(len(L)) * 0.5); cs = np.cumsum(L[o]); k = int(np.searchsorted(cs, S)) + 1
    longw = rng.permutation(L[o[:k]]); rest = rng.permutation(L[o[k:]]); cut = rng.integers(len(rest) + 1)
    seq = np.concatenate([rest[:cut], longw, rest[cut:]]); return T.starts_from_lenseq(seq, n), k
for S in (800, 1650, 2500, 4000, 6000):
    _, k = sparse(S); r = run(lambda: sparse(S)[0]); r["words_in_stretch"] = k; r["exp_doublets_in_stretch"] = k / 29
    out["sparse_S%d" % S] = r; print(S, r, flush=True)
json.dump(out, open("explore_sparse.json", "w"), indent=1)
