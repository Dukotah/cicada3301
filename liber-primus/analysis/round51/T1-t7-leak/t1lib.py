"""R51-T1 shared library: letter-wise word-length streams for many registers, the T7 statistic (exactly
round44 b3lib.battery_stats 'T7_gap_ac1' == round50 l3lib.t7), and the M3L doublet process.

Under M3L with a uniform key the ciphertext law depends on the plaintext ONLY through the true word starts
(l3lib.gen_from_resets; literal-encoder equivalence checked in round50/L3 sim.py positive control and again in
check_equiv() here).  A doublet occurs at a true word start with prob 1/29, never inside a word.  So T7 and D for a
plaintext are functions of its word-start positions plus Bernoulli(1/29) coins.
"""
import glob
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(LP, "analysis", "round50", "L3-authorprogram"))
import l3lib as X  # noqa: E402

N = 29
NLP2 = 12956
T7_REAL = 0.380


def t7_from_sites(p):
    """b3lib T7: Pearson lag-1 autocorrelation of the gaps between doublet sites (0 if degenerate)."""
    g = np.diff(p).astype(float)
    if len(g) > 2 and g.std() > 0:
        return float(np.corrcoef(g[:-1], g[1:])[0, 1])
    return 0.0


def letter_lengths(path, strip_gutenberg=True):
    raw = open(path, encoding="utf-8", errors="ignore").read()
    if strip_gutenberg:
        a = raw.find("*** START"); b = raw.find("*** END")
        if a >= 0:
            raw = raw[raw.find("\n", a):b if b > 0 else None]
    raw = raw.upper().replace("\u2019", "'")
    toks = re.findall(r"[A-Z]+(?:'[A-Z]+)?", raw)
    # letter-wise transliteration exactly as l3lib.word_to_runes(digraphs=False): one rune per letter, Q -> CW
    L = [len(X.word_to_runes(t.replace("'", ""), digraphs=False)) for t in toks]
    return np.array([l for l in L if l > 0], dtype=np.int64)


def window_starts(lens, n, rng, tile=False):
    """Random contiguous window of n letters: returns bool array of true word starts (index 0 always True).
    If the text is shorter than ~1.2 n it is tiled (concatenated with itself) from a random rotation."""
    lens = np.asarray(lens)
    if tile or lens.sum() < 1.2 * n:
        rot = rng.integers(len(lens))
        base = np.concatenate([lens[rot:], lens[:rot]])
        reps = int(np.ceil(1.3 * n / base.sum())) + 1
        lens = np.tile(base, reps)
        start = 0
    else:
        cs = np.cumsum(lens)
        hi = np.searchsorted(cs, cs[-1] - n - 50)
        start = rng.integers(0, max(hi, 1))
    cs = np.cumsum(lens[start:])
    st = np.concatenate([[0], cs[cs < n]])
    ws = np.zeros(n, bool); ws[st] = True
    return ws


def starts_from_lenseq(lens, n):
    cs = np.cumsum(lens)
    st = np.concatenate([[0], cs[cs < n]])
    ws = np.zeros(n, bool); ws[st] = True
    return ws


def m3l_sites(ws, rng, leak_q=0.0, reset_rho=1.0):
    """Doublet sites (index of first rune of the pair) under M3L-family law:
    at a true word start (i>0) the filter is reset w.p. reset_rho -> doublet w.p. 1/29;
    elsewhere a doublet leaks w.p. leak_q/29 (coin leak inside words; leak_q=0 = strict)."""
    n = len(ws)
    p = np.where(ws, reset_rho / N + (1 - reset_rho) * leak_q / N, leak_q / N)
    p[0] = 0.0
    hit = rng.random(n) < p
    return np.flatnonzero(hit) - 1        # doublet between rune i-1 and i -> site i-1


def density_cv(ws, win=1000):
    """CV of word-start counts in non-overlapping windows of `win` letters (local word-density variability)."""
    n = len(ws) // win * win
    c = ws[:n].reshape(-1, win).sum(1).astype(float)
    return float(c.std() / c.mean())


def corpus_paths():
    D = os.path.join(LP, "data")
    P = {}
    for nm in ["moby", "pride", "war", "kjv"]:
        P[nm] = os.path.join(D, nm + ".txt")
    for f in ["agrippa", "book_of_the_law", "king_in_yellow", "mabinogion", "self_reliance"]:
        P[f] = os.path.join(D, "keys", f + ".txt")
    for f in sorted(glob.glob(os.path.join(D, "keys", "armada18", "*.txt")) + glob.glob(os.path.join(D, "keys", "armada19", "*.txt"))):
        b = os.path.basename(f)[:-4]
        if "runes_as_key" in b or "reversed" in b or "pgp" in b:
            continue
        P[b] = f
    return P
