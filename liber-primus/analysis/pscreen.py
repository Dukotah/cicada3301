"""pscreen: the corrected coarse screen - two windows, every phase of the key, book-register plaintext model.

K-INST-41's configuration, as a module.  The rig's own screen scores a hundred-rune prefix at a fixed phase, which is wrong
from a page's first interrupter onward (K-COR-81) and leaves such a page's key outside any pool worth keeping (K-INST-40).
This one scores two twenty-five-rune windows and lets each take whichever phase of the key reads best, on a plaintext model
that is half the KJV table and half the book's own prose (K-INST-38).  It costs 264 quadgram lookups per key against 97, and
holds z 6 to 14 on plantings whose first interrupter is in the opening, where the rigid screen gives 0.6 to 9.8.

Usage:
    import pscreen
    QLOG = pscreen.mixture()                 # cached mixture table
    sc = pscreen.coarse(ct, keys, QLOG)      # keys: (n, L) int array
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

N = 29
W = 25
WINDOWS = 2
_CACHE = {}


def mixture(lam=0.5, alpha=0.5):
    """log plaintext quadgram table: (1 - lam) * KJV + lam * the book's own prose"""
    key = ("mix", lam, alpha)
    if key in _CACHE:
        return _CACHE[key]
    import lane_384_phrase_keys as l384
    import qscreen
    kjv = np.exp(qscreen.quad_table())
    kjv /= kjv.sum()
    seq = []
    pages = l384.m277.parse_master()
    for n in sorted(l384.CLEARTEXT):
        if n <= len(pages):
            seq += [l384.IDX[c] for c in pages[n - 1] if c in l384.IDX]
    from lp import corpus
    for label in ("03.jpg", "04.jpg", "14.jpg", "16.jpg", "05.jpg", "10.jpg"):
        try:
            txt = (corpus.page_by_label(label).get("plaintext") or "").upper()
        except Exception:
            continue
        seq += [int(x) for x in l384.names_to_idx("".join(ch for ch in txt if ch.isalpha()))]
    seq = np.array(seq, dtype=np.int64)
    tab = np.full(N ** 4, alpha)
    if len(seq) >= 4:
        idx = seq[:-3] * N ** 3 + seq[1:-2] * N ** 2 + seq[2:-1] * N + seq[3:]
        np.add.at(tab, idx, 1.0)
    book = tab / tab.sum()
    out = np.log((1 - lam) * kjv + lam * book)
    _CACHE[key] = out
    return out


def coarse(ct, keys, QLOG, windows=WINDOWS, window=W, spans=None):
    """sum over windows of the best standardised quadgram among the key's phases"""
    import qscreen
    qm, qs = qscreen.QUAD_NULL
    c = np.asarray(ct, dtype=np.int64)
    L = keys.shape[1]
    total = np.zeros(keys.shape[0])
    chunks = []
    used = 0
    for start in range(0, max(1, len(c) - window + 1), window):
        seg = c[start:start + window]
        if len(seg) < 4:
            break
        best = np.full(keys.shape[0], -1e18)
        for ph in range(L):
            pos = (ph + np.arange(len(seg))) % L
            p = (seg[None, :] - keys[:, pos]) % N
            q = QLOG[p[:, :-3] * N ** 3 + p[:, 1:-2] * N ** 2 + p[:, 2:-1] * N + p[:, 3:]].mean(axis=1)
            best = np.maximum(best, (q - qm) / qs)
        chunks.append(best)
        used += 1
        if used >= windows:
            break
    if spans and chunks:
        mat = np.stack(chunks)
        vals = [mat[a:b].mean(axis=0) for a, b in spans if a < mat.shape[0]]
        return np.max(np.stack(vals), axis=0)
    return np.sum(np.stack(chunks), axis=0)
