"""R51 I1 part 3 rerun: R45-W1-LENGTH-MULTISET M2 (LP2 multiset vs English, leave-own-corpus-out 2,896-word window null)
and the R45/R46 2-length share, each under R45-W1's own GP rule R-A (rune counts, = the recorded rows) and rule R-C
(no digraphs = Latin-letter counts).  Same corpora (w1lib.CORPORA), same 9-class G, same 60 windows/corpus.
Control: the rule R-A run must reproduce R45-W1's recorded M2 min G (122) to within window-sampling noise (same seed).
-> rerun_multiset.json"""
import os, sys, json, math, random
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
W1 = os.path.join(HERE, "..", "..", "round45", "W1-spaces"); sys.path.insert(0, W1)
import w1lib as w
import importlib.util
sp = importlib.util.spec_from_file_location("q2m", os.path.join(W1, "q2_multiset.py")); Q2 = importlib.util.module_from_spec(sp); sp.loader.exec_module(Q2)

_, w2 = w.load_lp2(); L = [x["len"] for x in w2]; n = len(L)
out = {"LP2": {"n_words": n, "share2": round(sum(x == 2 for x in L) / n, 4), "mean": round(sum(L) / n, 3)}}
for rule in ("R-A", "R-C"):
    rng = random.Random(4502)
    corp = {fn: [x[0] for x in w.load_corpus(fn, rule)] for fn in w.CORPORA}
    Q = {fn: Q2.dist_of(Q2.counts(c)) for fn, c in corp.items()}

    def mind(sample, exclude=None):
        cc = Q2.counts(sample); d = {fn: Q2.Gfit(cc, q) for fn, q in Q.items() if fn != exclude}
        k = min(d, key=d.get); return d[k], k, d
    dl, kl, dall = mind(L)
    nulld, sh2 = [], []
    for fn, c in corp.items():
        if len(c) < n + 10: continue
        for t in range(60):
            a = rng.randrange(0, len(c) - n); win = c[a:a + n]
            nulld.append(mind(win, exclude=fn)[0]); sh2.append(sum(x == 2 for x in win) / n)
    nulld.sort(); sh2.sort()
    s2 = out["LP2"]["share2"]
    out[rule] = {"M2_min_G": round(dl, 2), "nearest": kl, "all_G": {k: round(v, 2) for k, v in dall.items()},
                 "english_window_null": {"n": len(nulld), "median": round(nulld[len(nulld) // 2], 2), "q99": round(nulld[int(.99 * len(nulld))], 2), "max": round(nulld[-1], 2)},
                 "p_M2": (sum(v >= dl for v in nulld) + 1) / (len(nulld) + 1),
                 "english_share2_windows": {"min": round(sh2[0], 4), "q01": round(sh2[int(.01 * len(sh2))], 4), "median": round(sh2[len(sh2) // 2], 4), "max": round(sh2[-1], 4)},
                 "p_share2_low": (sum(v <= s2 for v in sh2) + 1) / (len(sh2) + 1),
                 "corpus_mean_len": {fn: round(sum(c) / len(c), 3) for fn, c in corp.items()},
                 "corpus_share2": {fn: round(sum(x == 2 for x in c) / len(c), 4) for fn, c in corp.items()}}
    print(rule, out[rule]["M2_min_G"], out[rule]["english_window_null"], out[rule]["p_M2"], out[rule]["english_share2_windows"], out[rule]["p_share2_low"], flush=True)
json.dump(out, open(os.path.join(HERE, "rerun_multiset.json"), "w"), indent=1)
