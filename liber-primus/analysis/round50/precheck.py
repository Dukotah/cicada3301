"""Round 50 coordinator pre-checks: doublet rate within words vs across word gaps; over-uniformity vs filtered null."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "round49"))
import numpy as np
import r49lib as L

rng = np.random.default_rng(1)
s = L.lp2_structure(); ct = s["ct"]; w = s["word_of"]; n = len(ct)
same = ct[1:] == ct[:-1]; inword = w[1:] == w[:-1]
print("within-word pairs %d, equal %d (%.3f%%)" % (inword.sum(), same[inword].sum(), 100 * same[inword].mean()))
print("across-gap pairs %d, equal %d (%.3f%%)" % ((~inword).sum(), same[~inword].sum(), 100 * same[~inword].mean()))

def chi(a):
    c = np.bincount(a, minlength=29); e = len(a) / 29; return ((c - e) ** 2 / e).sum()

def bichi(a):
    m = np.zeros((29, 29)); np.add.at(m, (a[:-1], a[1:]), 1)
    mask = ~np.eye(29, dtype=bool); e = m[mask].sum() / mask.sum(); return ((m[mask] - e) ** 2 / e).sum()

def gen(n):
    out = [rng.integers(29)]
    while len(out) < n:
        x = rng.integers(29)
        if x == out[-1] and rng.random() < 0.8075:
            continue
        out.append(x)
    return np.array(out)

nul = [(chi(g), bichi(g)) for g in (gen(n) for _ in range(300))]
u = np.array([a for a, b in nul]); b = np.array([b for a, b in nul])
print("unigram chi2 %.1f; null %.1f +- %.1f; pct %.3f" % (chi(ct), u.mean(), u.std(), (u <= chi(ct)).mean()))
print("bigram offdiag chi2 %.1f; null %.1f +- %.1f; pct %.3f" % (bichi(ct), b.mean(), b.std(), (b <= bichi(ct)).mean()))
