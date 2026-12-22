"""Build letter-wise word-length arrays for every register (no T7 involved). -> texts.npz, texts.json"""
import json, numpy as np, t1lib as T
rng = np.random.default_rng(1)
P = T.corpus_paths(); arrs = {}; info = {}
for k, p in P.items():
    L = T.letter_lengths(p)
    if len(L) < 300:
        continue
    arrs[k] = L
    ws = T.window_starts(L, min(T.NLP2, int(L.sum()) - 10) if L.sum() > T.NLP2 else T.NLP2, rng)
    info[k] = dict(words=int(len(L)), letters=int(L.sum()), mean_len=float(L.mean()), sd_len=float(L.std()),
                   f1=float((L == 1).mean()), f2=float((L == 2).mean()), tiled=bool(L.sum() < 1.2 * T.NLP2),
                   cv1000_one_window=T.density_cv(ws, 1000))
np.savez_compressed("texts.npz", **arrs)
json.dump(info, open("texts.json", "w"), indent=1)
for k in sorted(info, key=lambda k: info[k]["mean_len"]):
    print("%-40s %7d %.2f %.2f tiled=%s" % (k, info[k]["words"], info[k]["mean_len"], info[k]["cv1000_one_window"], info[k]["tiled"]))
