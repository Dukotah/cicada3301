"""Lane 451c: the fair control and the per-class ceiling.

Two numbers are needed before lane 451's corpus result can be stated.

First, the control must be run with the same effort as the corpus: lane 451 used three random starts
for the shuffled blocks and six for the corpus, and the L=40 comparison (+88 nats for the corpus) means
nothing unless both sides were given the same chance to overfit.

Second, the ceiling has to be a measured curve and not an adjective.  A unigram model decides one of 29
shifts from a class of n runes; sweeping n on the book's own English says how many runes per class the
model needs, and dividing a block's length by that number says the longest period a single block can
carry.  That is the arithmetic behind the ladder's overfit floor (K-INST-62), stated as a length.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_451_em_shared_key as l451  # noqa: E402

N = l451.N
logq = l451.model()
q = np.exp(logq)
lex = l451.lexicon()
PATH = os.path.join(HERE, "lane_451c_curve.json")


def curve():
    rng = np.random.default_rng(1)
    idx = np.arange(N)
    rows = []
    for n in (8, 12, 16, 24, 32, 48, 72):
        hits = []
        for _ in range(400):
            k = int(rng.integers(0, N))
            p = rng.choice(N, size=n, p=q)
            ct = (p + k) % N
            cnts = np.bincount(ct, minlength=N).astype(float)
            ll = np.array([np.dot(cnts, logq[(idx - j) % N]) for j in idx])
            hits.append(int(np.argmax(ll)) == k)
        rows.append(dict(runes_per_class=n, recovery=round(float(np.mean(hits)), 3)))
        print("%3d runes per class -> single-class recovery %.3f" % (n, np.mean(hits)), flush=True)
    return dict(kl_nats=round(float(np.log(N) + (q * logq).sum()), 4), rows=rows)


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    if "curve" not in out:
        out["curve"] = curve()
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")

    pages = l451.unsolved()
    blocks = [l451.block(p) for p in pages]
    out.setdefault("shuffled6", {})
    for L in (20, 40):
        if str(L) in out["shuffled6"]:
            continue
        rng = np.random.default_rng(4520 + L)
        sh = []
        for b in blocks:
            c = b.copy()
            rng.shuffle(c)
            sh.append(c)
        out["shuffled6"][str(L)] = l451.run("shuffled6", sh, L, logq, lex, 6,
                                           "each block shuffled on its own, six starts to match the corpus")
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
