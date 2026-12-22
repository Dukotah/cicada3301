"""R50-L3 AUTHOR-PROGRAM shared library.

LP2 facts, English->Gematria-Primus transliteration with word boundaries, generative 'author programs',
and the joint statistic vector.  Every program draws a uniform key, so the ciphertext law depends on the
plaintext only through WHERE the filter state is reset (word / punctuation / line boundaries); simulators exploit
that (vectorised increment form), and a literal reference encoder (encode_literal) is kept to check equivalence.
"""
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(LP, "analysis", "round49"))
sys.path.insert(0, os.path.join(LP, "src"))
N = 29

# ----------------------------------------------------------------- LP2 facts
_LP2 = None


def lp2():
    global _LP2
    if _LP2 is None:
        import r49lib as L
        s = L.lp2_structure()
        ct = s["ct"]; w = s["word_of"]
        # printed word lengths in order
        _, starts, counts = np.unique(w, return_index=True, return_counts=True)
        order = np.argsort(starts)
        lens = counts[order]
        s["lens"] = lens
        s["wstart"] = np.zeros(len(ct), bool)
        s["wstart"][starts] = True
        # line breaks
        txt = open(os.path.join(LP, "data", "krisyotam_runes.txt"), encoding="utf-8").read()
        from lp import gematria as gp
        lb, n, pg = [], 0, 0
        for seg in txt.split("%"):
            if not any(ch in gp.RUNE_TO_IDX for ch in seg):
                continue
            if pg >= 55:
                break
            pg += 1
            for ch in seg:
                if ch in gp.RUNE_TO_IDX:
                    n += 1
                elif ch == "\n":
                    lb.append(n)
        s["line_starts"] = sorted(set(x for x in lb if 0 < x < len(ct)))
        _LP2 = s
    return _LP2


# ----------------------------------------------------------------- statistics
def doublets(ct):
    return np.flatnonzero(ct[1:] == ct[:-1])          # index of first rune of each equal pair


def ac1(v):
    v = np.asarray(v, float)
    if len(v) < 3:
        return 0.0
    x, y = v[:-1], v[1:]
    if x.std() == 0 or y.std() == 0:
        return 0.0
    return float(np.corrcoef(x, y)[0, 1])


def t7(ct):
    return ac1(np.diff(doublets(ct)))


def len_mi(lens, K=8):
    c = np.minimum(np.asarray(lens), K) - 1
    j = np.zeros((K, K)); np.add.at(j, (c[:-1], c[1:]), 1)
    j /= j.sum(); a = j.sum(1); b = j.sum(0)
    m = j > 0
    return float((j[m] * np.log(j[m] / np.outer(a, b)[m])).sum())


def len_mi_z(lens, rng, R=200):
    obs = len_mi(lens)
    lens = np.array(lens)
    null = np.array([len_mi(rng.permutation(lens)) for _ in range(R)])
    return float((obs - null.mean()) / (null.std() + 1e-12))


def stat_vector(ct, wstart, lens=None, rng=None, mi=False):
    """Joint statistic vector. wstart[i] = True if a printed word starts at rune i."""
    d = doublets(ct)
    across = wstart[d + 1].sum()
    out = dict(D=int(len(d)), D_across=int(across),
               frac_across=float(across / max(len(d), 1)),
               T7=t7(ct), triples=int(((ct[2:] == ct[1:-1]) & (ct[1:-1] == ct[:-2])).sum()),
               uni_chi=float(((np.bincount(ct, minlength=N) - len(ct) / N) ** 2 / (len(ct) / N)).sum()))
    m = np.zeros((N, N)); np.add.at(m, (ct[:-1], ct[1:]), 1)
    off = ~np.eye(N, dtype=bool); e = m[off].sum() / off.sum()
    out["bi_chi_off"] = float(((m[off] - e) ** 2 / e).sum())
    if lens is not None:
        L = np.asarray(lens)
        out["n_words"] = int(len(L)); out["mean_len"] = float(L.mean())
        for k in (1, 2, 3, 4):
            out["f%d" % k] = float((L == k).mean())
        if mi:
            out["MIz"] = len_mi_z(L, rng)
    return out


# ----------------------------------------------------------------- transliteration
# Cicada convention: longest match first; ING and NG -> NG rune; Q -> C W; K -> C; Z -> S; V -> U.
DIG = {"ING": 21, "TH": 2, "EO": 12, "NG": 21, "OE": 22, "AE": 25, "IA": 27, "IO": 27, "EA": 28}
SING = {"F": 0, "U": 1, "V": 1, "O": 3, "R": 4, "C": 5, "K": 5, "G": 6, "W": 7, "H": 8, "N": 9, "I": 10, "J": 11,
        "P": 13, "X": 14, "S": 15, "Z": 15, "T": 16, "B": 17, "E": 18, "M": 19, "L": 20, "D": 23, "A": 24, "Y": 26}


def word_to_runes(w, digraphs=True):
    out, i = [], 0
    while i < len(w):
        if w[i] == "Q":
            out += [5, 7]; i += 1
            if i < len(w) and w[i] == "U":
                i += 1
            continue
        hit = False
        if digraphs:
            for L in (3, 2):
                g = w[i:i + L]
                if g in DIG:
                    out.append(DIG[g]); i += L; hit = True; break
        if not hit:
            if w[i] in SING:
                out.append(SING[w[i]])
            i += 1
    return out


def text_tokens(raw):
    """Upper-case tokens: words, and punctuation marks (.,;:!?) as separate tokens."""
    raw = raw.upper().replace("\u2019", "'")
    return re.findall(r"[A-Z]+(?:'[A-Z]+)?|[.,;:!?]", raw)


_CORP = {}


def corpus_words(name, digraphs=True, max_words=400000):
    """List of (rune list, punct_after) per word."""
    key = (name, digraphs)
    if key in _CORP:
        return _CORP[key]
    p = os.path.join(LP, "data", name + ".txt")
    raw = open(p, encoding="utf-8", errors="ignore").read()
    a = raw.find("*** START"); b = raw.find("*** END")
    if a >= 0:
        raw = raw[raw.find("\n", a):b if b > 0 else None]
    toks = text_tokens(raw)
    out = []
    for t in toks:
        if t in ".,;:!?":
            if out:
                out[-1] = (out[-1][0], out[-1][1] + t)
            continue
        r = word_to_runes(t.replace("'", ""), digraphs)
        if r:
            out.append((r, ""))
        if len(out) >= max_words:
            break
    _CORP[key] = out
    return out


def window(words, n_runes, rng):
    """Contiguous window of words totalling ~n_runes runes. Returns (runes, word_lens, punct flags)."""
    lens = np.array([len(r) for r, _ in words])
    cs = np.cumsum(lens)
    start = rng.integers(0, len(words) - int(n_runes / 2))
    tot = cs[start:] - (cs[start - 1] if start else 0)
    end = start + int(np.searchsorted(tot, n_runes)) + 1
    seg = words[start:end]
    runes = np.concatenate([np.array(r) for r, _ in seg])[:n_runes]
    wl = np.array([len(r) for r, _ in seg])
    pun = np.array([bool(p) for _, p in seg])
    # trim last word to fit
    over = wl.sum() - n_runes
    wl[-1] -= over
    if wl[-1] <= 0:
        wl = wl[:-1]; pun = pun[:-1]
    return runes, wl, pun


def starts_from_lens(lens, n):
    ws = np.zeros(n, bool)
    ws[np.concatenate([[0], np.cumsum(lens)[:-1]])] = True
    return ws


# ----------------------------------------------------------------- generators (increment form)
def gen_from_resets(reset, rng, p_keep_doublet=0.0):
    """Ciphertext under a uniform key: increment uniform over 29 at reset positions (filter state cleared),
    uniform over 1..28 elsewhere (strict no-repeat), except with prob p_keep_doublet a 0 increment is allowed
    (coin).  reset[0] ignored."""
    n = len(reset)
    inc = rng.integers(1, N, size=n)
    if p_keep_doublet > 0:
        z = rng.random(n) < p_keep_doublet
        inc[z] = 0
    r = reset & (rng.random(n) < 1.0 / N)
    inc[r] = 0
    inc[0] = rng.integers(N)
    return np.cumsum(inc) % N


def coin_p0(s=0.8075):
    # coin: doublet would occur w.p. 1/29 under no filter; kept w.p. (1-s)
    return (1 - s) / N


def encode_literal(pt, key, reset, last_init=-1):
    """Reference literal encoder: c = p - k, key-skip redraw when c == last; last cleared at reset."""
    c = np.empty(len(pt), np.int64); j = 0; last = last_init
    for i, p in enumerate(pt):
        if reset[i]:
            last = -1
        while True:
            v = (p - key[j]) % N; j += 1
            if v != last:
                break
        c[i] = v; last = v
    return c
