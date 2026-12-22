"""T5: R50 abstract: 'exactly one zero-parameter program out of ten fits every statistic but T7'. In L3's sim the
rivals M1 (coin), M5 (picker), M7 (delete) were simulated with DIGRAPH-transliterated plaintext, so their spacing
(shuffled digraph-rune lengths) failed f2 and mean length.  Re-run them like-for-like with letter-wise plaintext
(L3's own draw(), corpora and statistics; only digraphs=False) and report the same band percentiles."""
import json, os, sys
import numpy as np
import corpus_lib as C
X = C.X
R = int(sys.argv[1]) if len(sys.argv) > 1 else 200
rng = np.random.default_rng(5105)
s = X.lp2(); n = len(s["ct"])
LP2 = X.stat_vector(s["ct"], s["wstart"], s["lens"], rng, mi=False)
CORP = ["moby", "pride", "war", "kjv"]
def draw(mech):
    W = X.corpus_words(CORP[rng.integers(4)], digraphs=False)
    pt, wl, _ = X.window(W, n, rng)
    true_ws = X.starts_from_lens(wl, n); shuf = rng.permutation(wl); sh_ws = X.starts_from_lens(shuf, n)
    if mech == "M1L": c = X.gen_from_resets(np.zeros(n, bool), rng, X.coin_p0())
    elif mech == "M5L":
        m = 36; c = X.gen_from_resets(np.zeros(n, bool), rng, (m - 29) / ((m - 1) * 29))
    elif mech == "M7L":
        m = int(n / (1 - 0.187)) + 50; c0 = X.gen_from_resets(np.zeros(m, bool), rng)
        c = c0[np.sort(rng.choice(m, n, replace=False))]
    else: c = X.gen_from_resets(true_ws, rng)
    return c, sh_ws, shuf
out = dict(R=R, LP2={k: LP2[k] for k in ("D", "frac_across", "T7", "f2", "mean_len", "triples", "uni_chi", "bi_chi_off")})
for mech in ("M3L", "M1L", "M5L", "M7L"):
    V = [X.stat_vector(*draw(mech), rng=rng, mi=False) for _ in range(R)]
    row = {}
    for k in ("D", "frac_across", "T7", "f2", "mean_len", "triples", "uni_chi", "bi_chi_off"):
        v = np.array([x[k] for x in V]); p = float((v < LP2[k]).mean() + 0.5 * (v == LP2[k]).mean())
        row[k] = dict(mean=float(v.mean()), lo=float(np.quantile(v, .005)), hi=float(np.quantile(v, .995)), p=p,
                      outside=bool(p < 0.005 or p > 0.995))
    row["outside_99"] = [k for k in row if isinstance(row[k], dict) and row[k]["outside"]]
    out[mech] = row
    print(mech, row["outside_99"], {k: round(row[k]["p"], 3) for k in ("D", "f2", "mean_len", "T7")}, flush=True)
json.dump(out, open(os.path.join(C.HERE, "t5_letterwise_rivals.json"), "w"), indent=1)
