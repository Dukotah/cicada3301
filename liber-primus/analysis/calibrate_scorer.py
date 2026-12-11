"""Calibrate the book-length scorer and look for the lexicon K-STAT-10 rests on."""
import glob
import os
import sys

import numpy as np

sys.path.insert(0, "analysis")
sys.path.insert(0, "src")
import lp.gematria as gp
import lp.score as _score
import lane_205_corpus_segmentation as L205

sc = _score.default()

# 1. readable end: the documented plaintext of the solved pages, transliterated
from lp import corpus

vals = []
for label in ("05.jpg", "06.jpg", "03.jpg", "14.jpg", "73.jpg"):
    p = corpus.page_by_label(label)
    if p and p["runes"]:
        idx = gp.runes_to_indices("".join(c for c in p["runes"] if c in set(gp.RUNES)))
        txt = gp.indices_to_translit(idx)
        vals.append(sc.score_norm(txt))
print("scorer on solved-page ciphertext (should be noise): %s"
      % ["%.3f" % v for v in vals])

# the documented English of page 73 is in the corpus; score the plaintext itself
p73 = corpus.page_by_label("73.jpg")
eng = (p73 or {}).get("plaintext") or ""
print("page 73 documented plaintext, first 60 chars: %r" % eng[:60])
if eng:
    pass
    print("score_norm of that English: %.3f" % sc.score_norm(eng))

# KJV English transliterated into runes: the rig's own readable reference
kjv = open("data/kjv.txt", encoding="utf-8", errors="ignore").read()[20000:23000].upper()
idx = []
i = 0
trans = {t: k for k, (_i, _r, t, _p) in enumerate(gp.GEMATRIA)}
while i < len(kjv):
    for L in (2, 1):
        piece = kjv[i:i + L]
        if piece in trans:
            idx.append(trans[piece])
            i += L
            break
    else:
        i += 1
kjv_rune = gp.indices_to_translit(idx)
print("KJV-in-runes (%d runes) score_norm: %.3f" % (len(idx), sc.score_norm(kjv_rune)))

# 2. noise end: random streams
rng = np.random.default_rng(1337)
noise = [sc.score_norm(gp.indices_to_translit(list(rng.integers(0, gp.N, size=len(idx)))))
         for _ in range(40)]
noise = np.array(noise)
print("random rune streams, same length: mean %.3f sd %.3f max %.3f"
      % (noise.mean(), noise.std(ddof=1), noise.max()))

# 3. the lexicon K-STAT-10 needs
cands = []
for pat in ("**/*lexicon*", "**/*valid*word*", "**/*rune*word*", "data/*word*"):
    cands.extend(glob.glob(pat, recursive=True))
print("\nfiles matching a word lexicon: %s" % (cands[:6] if cands else "NONE"))
