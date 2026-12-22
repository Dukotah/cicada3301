"""P5 (new, follows from P1): R49-W2's in-order exact-run search, redone with LATIN LETTER COUNTS (len(word), the
natural 2013 program) instead of GP rune counts. Every 14-gram of LP2's printed lengths vs every 14-gram of every
library text. Positive control: 45 letter-count lengths of a library text spliced into a copy of LP2's sequence
must be found as one run."""
import glob, json, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); LP = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(LP, "analysis", "round45", "W1-spaces")); import w1lib as W
K = 14
a0 = np.array([w["len"] for w in W.load_lp2()[1]])
D = os.path.join(LP, "data")
fs = sorted(glob.glob(os.path.join(D, "keys", "*.txt")) + glob.glob(os.path.join(D, "keys", "armada18", "*.txt"))
            + glob.glob(os.path.join(D, "keys", "armada19", "*.txt")) + glob.glob(os.path.join(D, "*.txt"))
            + glob.glob(os.path.join(LP, "analysis", "bookcipher", "books", "*.txt"))
            + glob.glob(os.path.join(LP, "analysis", "latin", "*.txt")))
fs = [f for f in fs if "quadgram" not in f]
def lens_of(f):
    t = W.clean_text(open(f, encoding="utf-8", errors="ignore").read())
    return np.array([len(re.sub("[^A-Za-z]", "", m.group())) for m in re.finditer(r"[A-Za-z]+(?:'[A-Za-z]+)*", t)])
def search(a, b):
    grams = {}
    for i in range(len(a) - K + 1): grams.setdefault(tuple(a[i:i + K]), []).append(i)
    best, hits = (0, None, None), 0
    for j in range(len(b) - K + 1):
        g = tuple(b[j:j + K])
        if g in grams:
            for i in grams[g]:
                hits += 1; s, e = 0, K
                while i - s - 1 >= 0 and j - s - 1 >= 0 and a[i - s - 1] == b[j - s - 1]: s += 1
                while i + e < len(a) and j + e < len(b) and a[i + e] == b[j + e]: e += 1
                if s + e > best[0]: best = (s + e, i - s, j - s)
    return hits, best
p = np.bincount(a0) / len(a0); q = float((p ** 2).sum())
ctl_b = lens_of([f for f in fs if "king_in_yellow" in f][0])
a_ctl = a0.copy(); a_ctl[1000:1045] = ctl_b[5000:5045]
h, best = search(a_ctl, ctl_b)
res = dict(K=K, q=q, control=dict(hits=h, longest=best[0], passed=bool(best[0] >= 45)), texts=[])
print("control", res["control"], flush=True)
tot = 0.0
for f in fs:
    b = lens_of(f); b = b[b > 0]
    h, best = search(a0, b); exp = (len(a0) - K + 1) * max(0, len(b) - K + 1) * q ** K; tot += exp
    res["texts"].append(dict(text=os.path.relpath(f, LP).replace("\\", "/"), words=int(len(b)), hits14=h,
                             expected14=exp, longest_run=best[0]))
    print(os.path.basename(f), len(b), h, best[0], flush=True)
res["total_hits14"] = sum(t["hits14"] for t in res["texts"]); res["total_expected14"] = tot
res["max_longest_run"] = max(t["longest_run"] for t in res["texts"])
json.dump(res, open(os.path.join(HERE, "lenmatch_letters.json"), "w"), indent=1)
print("TOTAL", res["total_hits14"], "exp", tot, "max run", res["max_longest_run"])
