"""Round 49 shared glue: LP2 canon (pages, sections, word boundaries) and the panel-R36 register corpora.

Corpora come from the standing loader (round36/I1-new-registers/build_models_r36.load_corpora), split the standing way:
first half TRAINS models, second half is reserved for plants. Cached to r49_cache.npz (gitignored, rebuildable).
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.abspath(os.path.join(HERE, "..", ".."))
for p in (os.path.join(LP, "src"),
          os.path.join(LP, "analysis", "round44", "R1-key-resets"),
          os.path.join(LP, "analysis", "round36", "I1-new-registers")):
    if p not in sys.path:
        sys.path.insert(0, p)

N = 29
CACHE = os.path.join(HERE, "r49_cache.npz")
REGISTERS = ["EN_MODERN", "EN_KJV", "LP1_REAL", "LATIN", "OE", "DE", "CY",
             "EN_HALFVOWEL", "EN_NOVOWEL", "GREEK", "HEBREW", "NORSE"]


def pages():
    """57 canon pages as int arrays (0..54 unsolved)."""
    import resets as R
    return [np.array(pg["idx"], dtype=np.int64) for pg in R.parse_pages()]


def lp2_structure():
    """Unsolved stream with section ($) and paragraph (&) starts, page starts, word ids."""
    from lp import gematria as gp
    txt = open(os.path.join(LP, "data", "krisyotam_runes.txt"), encoding="utf-8").read()
    pages_txt = txt.split("%")
    idx, page_of, sect_starts, para_starts, word_of = [], [], [0], [0], []
    w = 0
    pg = -1
    for seg in pages_txt:
        if not any(ch in gp.RUNE_TO_IDX for ch in seg):
            continue
        pg += 1
        if pg >= 55:
            break
        for ch in seg:
            if ch in gp.RUNE_TO_IDX:
                idx.append(gp.RUNE_TO_IDX[ch]); page_of.append(pg); word_of.append(w)
            elif ch == "$":
                sect_starts.append(len(idx)); w += 1
            elif ch == "&":
                para_starts.append(len(idx)); w += 1
            elif ch in "-./\n":
                if ch != "\n" and ch != "/":
                    w += 1
    idx = np.array(idx, dtype=np.int64)
    page_of = np.array(page_of)
    page_starts = [0] + [i for i in range(1, len(idx)) if page_of[i] != page_of[i - 1]]
    return dict(ct=idx, page_of=page_of, page_starts=sorted(set(page_starts)),
                sect_starts=sorted(set(s for s in sect_starts if s < len(idx))),
                para_starts=sorted(set(s for s in para_starts if s < len(idx))),
                word_of=np.array(word_of))


def corpora():
    """register -> (train, heldout) rune arrays."""
    if os.path.exists(CACHE):
        z = np.load(CACHE)
        return {r: (z[r + "_tr"], z[r + "_ho"]) for r in REGISTERS}
    import build_models_r36 as B
    P, _ = B.load_corpora()
    out, save = {}, {}
    for r in REGISTERS:
        a = np.asarray(P[r], dtype=np.int64)
        tr, ho = B.split_half(a)
        out[r] = (tr, ho)
        save[r + "_tr"] = tr.astype(np.int8)
        save[r + "_ho"] = ho.astype(np.int8)
    np.savez_compressed(CACHE, **save)
    return out


def unigram(a):
    c = np.bincount(a, minlength=N).astype(np.float64) + 0.5
    return c / c.sum()


def ngram_counts(a, n):
    f = np.zeros(N ** n, dtype=np.float64)
    code = np.zeros(len(a) - n + 1, dtype=np.int64)
    for k in range(n):
        code = code * N + a[k:len(a) - n + 1 + k]
    np.add.at(f, code, 1.0)
    return (f + 0.1).reshape((N,) * n) / (f.sum() + 0.1 * N ** n)


def encrypt_keyskip(pt, key, sign=-1, prev=None):
    """Cicada-style: c = pt - k (sign -1, i.e. decrypt p = c + k) with the output-side
    key-skip doublet filter (redraw key when c would equal the previous c). Returns c, keys used."""
    c = np.empty(len(pt), dtype=np.int64)
    j = 0
    last = -1 if prev is None else prev
    for i, p in enumerate(pt):
        while True:
            v = (p + sign * key[j]) % N
            j += 1
            if v != last:
                break
        c[i] = v
        last = v
    return c, j
