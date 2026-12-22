"""T4b: correct-seed unshuffle z for Cicada-register plaintext (letter counts, true order), with its sampling error.
z at 2,896 words is estimated as excess MI (observed - own permutation mean) / sd0(2,896 words, L1's value);
1-sigma error = own permutation sd at the text's own size / sd0."""
import json, os, re
import numpy as np
import corpus_lib as C
rng = np.random.default_rng(5106)
SD0 = 0.0017387190169980051
K = C.LP + "/data/keys/"
def toks(f):
    raw = open(f, encoding="utf-8", errors="ignore").read().upper()
    return [t.replace("'", "") for t in re.findall(r"[A-Z]+(?:'[A-Z]+)?", raw)]
def mi(c):
    j = np.zeros((8, 8)); np.add.at(j, (c[:-1], c[1:]), 1); m = len(c) - 1
    A = j.sum(1, keepdims=True); B = j.sum(0, keepdims=True); nz = j > 0
    return float(np.sum(j[nz] / m * np.log(j[nz] * m / (A @ B)[nz])))
out = {}
sets = {"LP1_plaintext": toks(K + "armada18/lp1_english_forward.txt"),
        "cicada_2012_2013_texts": toks(K + "armada18/cicada_2012_2013_puzzle_texts.txt")}
sets["LP1+2012_13"] = sets["LP1_plaintext"] + sets["cicada_2012_2013_texts"]
for nm, t in sets.items():
    c = np.minimum(np.array([len(w) for w in t]), 8) - 1
    nv = np.array([mi(rng.permutation(c)) for _ in range(3000)])
    ex = mi(c) - nv.mean()
    out[nm] = dict(words=len(t), z_own=float(ex / nv.std()), z_at_2896=float(ex / SD0), sigma_at_2896=float(nv.std() / SD0),
                   upper95_one_sided=float((ex + 1.645 * nv.std()) / SD0))
    print(nm, {k: round(v, 2) for k, v in out[nm].items()})
json.dump(out, open(os.path.join(C.HERE, "t4b_cicada_register.json"), "w"), indent=1)
