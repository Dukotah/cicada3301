"""T3 helper: EN_MODERN source text (self_reliance + mabinogion, R36 loader) rendered two ways from the SAME words:
digraph GP runes (Cicada convention, l3lib) and letter-wise runes (one rune per Latin letter, M3L's plaintext).
Second half of each stream = held-out region (as R36 split_half). Saved to scratch npz for t3_power.py."""
import os, sys, numpy as np
import corpus_lib as C
sys.path.insert(0, os.path.join(C.LP, "analysis", "round36", "I1-new-registers"))
import build_models_r36 as B
f_self = os.path.join(C.LP, "data", "keys", "self_reliance.txt"); f_mab = os.path.join(C.LP, "data", "keys", "mabinogion.txt")
txt = B._mid(B._read(f_self)) + B._mid(B._read(f_mab))
toks = [t.replace("'", "") for t in C.X.text_tokens(txt) if t not in ".,;:!?"]
dig = np.concatenate([C.X.word_to_runes(t, True) for t in toks]).astype(np.int8)
let = np.concatenate([C.X.word_to_runes(t, False) for t in toks]).astype(np.int8)
np.savez(os.path.join(C.SCRATCH, "t3_plants.npz"), EN_DIG_ho=dig[len(dig) // 2:], EN_LET_ho=let[len(let) // 2:])
print(len(dig), len(let))
