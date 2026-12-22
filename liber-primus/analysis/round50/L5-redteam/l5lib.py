"""L5 loader: unsolved LP2 stream (pages 0..54) with page/line/col/charcol/word ids, independent of r49lib."""
import os, sys
import numpy as np
LP = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(LP, "src"))
from lp import gematria as gp
R = gp.RUNE_TO_IDX
PRIMES = np.array(gp.PRIMES)
N = 29

def load(break_on_page=True):
    txt = open(os.path.join(LP, "data", "krisyotam_runes.txt"), encoding="utf-8").read()
    segs = [s for s in txt.split("%") if any(c in R for c in s)][:55]
    ct, page, line, col, ccol, word, sect, para, wpos = [], [], [], [], [], [], [], [], []
    w = 0; ln = -1; sc = 0; pa = 0
    for pg, seg in enumerate(segs):
        if break_on_page: w += 1
        for li, L in enumerate(seg.replace("\n", "/").split("/")):
            if not any(c in R for c in L):
                # markers on rune-free lines still matter
                for ch in L:
                    if ch == "$": sc += 1; w += 1
                    elif ch == "&": pa += 1; w += 1
                continue
            ln += 1; c_ = 0; cc = 0
            for ch in L.strip("\n"):
                if ch in R:
                    ct.append(R[ch]); page.append(pg); line.append(ln); col.append(c_); ccol.append(cc)
                    word.append(w); sect.append(sc); para.append(pa); c_ += 1
                elif ch in "-.":
                    w += 1
                elif ch == "$": sc += 1; w += 1
                elif ch == "&": pa += 1; w += 1
                elif ch.isdigit() or ch == "§": w += 1
                if ch != "\n": cc += 1
    d = dict(ct=np.array(ct), page=np.array(page), line=np.array(line), col=np.array(col), ccol=np.array(ccol),
             word=np.array(word), sect=np.array(sect), para=np.array(para))
    # position in word
    wd = d["word"]; n = len(wd)
    first = np.r_[True, wd[1:] != wd[:-1]]; last = np.r_[wd[1:] != wd[:-1], True]
    d["wfirst"], d["wlast"] = first, last
    _, inv, cnt = np.unique(wd, return_inverse=True, return_counts=True)
    d["wlen"] = cnt[inv]
    return d

_rng = np.random.default_rng(3301)
def gen(n, supp=0.8075, rng=_rng):
    """filtered random stream: soft anti-repeat (redraw with prob supp when equal to previous)."""
    x = rng.integers(0, N, size=n * 2)
    out = np.empty(n, dtype=np.int64); out[0] = x[0]; j = 1; i = 1
    u = rng.random(n * 2)
    while i < n:
        if j >= len(x):
            x = rng.integers(0, N, size=n); u = rng.random(n); j = 0
        v = x[j]
        if v == out[i - 1] and u[j] < supp:
            j += 1; continue
        out[i] = v; i += 1; j += 1
    return out
