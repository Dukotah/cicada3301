"""R51 I1 shared library: letter-wise transliteration, letter-wise corpora, the 14-register panel, M3L plant encoder.

LETTER -> RUNE MAP (decided here, documented in RESULTS.md section 1):
  one Latin letter -> exactly one Gematria Primus rune, so a word's rune count == its Latin letter count
  (the R50-L3 convention that the printed lengths follow).  After upper-casing:
    F U O R C G W H N I J P X S T B E M L D A Y  -> their single-letter runes (22 runes used)
    K -> C,  Q -> C,  V -> U,  Z -> S            (the panel's own _FOLD_COMMON folds; all 1:1)
  The seven digraph runes (TH, EO, NG, OE, AE, IA/IO, EA) are NEVER produced.  This differs from
  R50-L3's l3lib.word_to_runes(digraphs=False) only in Q (l3lib: Q->C,W and swallows a following U;
  here Q->C and the U stays a U rune, so letter count is preserved: QUOD = C U O D = 4).
  Latin extra folds (before the map): J->I, Æ->A E, Œ->O E, macrons dropped (letters, not digraph runes).
  Every non-letter is a word break.
"""
import os, sys, re, json, hashlib, importlib.util, unicodedata, random
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
AN = os.path.join(LP, "analysis")
N = 29
SING = {"F": 0, "U": 1, "V": 1, "O": 3, "R": 4, "C": 5, "K": 5, "Q": 5, "G": 6, "W": 7, "H": 8, "N": 9, "I": 10,
        "J": 11, "P": 13, "X": 14, "S": 15, "Z": 15, "T": 16, "B": 17, "E": 18, "M": 19, "L": 20, "D": 23, "A": 24,
        "Y": 26}
assert len(set(SING.values())) == 22
P36 = os.path.join(LP, "data", "panels", "panel-r36.npz")
P36_SHA = "a0682f0c39978d75c4c9e6f491e3d046a1da5ee29501d3ec951c69ca3a5bbe6c"
MODELS = os.path.join(HERE, "models")
P14 = os.path.join(MODELS, "panel-r51-14.npz")
T14 = os.path.join(MODELS, "testhalves-r51-letter.npz")
NEW_REGS = ["EN_LETTER", "LA_LETTER"]


def _read(p):
    with open(p, encoding="utf-8", errors="ignore") as f:
        return f.read()


def _mid(t):  # build_models_r36 loader, verbatim
    return t[len(t) // 8: -len(t) // 8] if len(t) > 40000 else t


_LA_FOLD = {"Æ": "AE", "Œ": "OE", "J": "I"}


def tokens(text, lang="EN"):
    """upper-case A-Z word tokens after folds and accent stripping (shared by letter-wise and digraph twins)."""
    t = text.upper()
    if lang == "LA":
        for a, b in _LA_FOLD.items():
            t = t.replace(a, b)
    t = unicodedata.normalize("NFD", t)
    t = "".join(ch for ch in t if unicodedata.category(ch) != "Mn")
    return re.findall(r"[A-Z]+", t)


def words_lw(text, lang="EN"):
    """text -> list of words, each a list of rune indices (letter-wise)."""
    return [[SING[c] for c in w] for w in tokens(text, lang)]


def runes_lw(text, lang="EN"):
    ws = words_lw(text, lang)
    return np.array([r for w in ws for r in w], dtype=np.int64), np.array([len(w) for w in ws], dtype=np.int64)


def corpora_lw():
    """register -> (runes, word lengths) letter-wise, same source files/loaders as panel-R36 EN_MODERN / EN_KJV / LATIN."""
    f_self = os.path.join(LP, "data", "keys", "self_reliance.txt")
    f_mab = os.path.join(LP, "data", "keys", "mabinogion.txt")
    f_kjv = os.path.join(LP, "data", "kjv.txt")
    f_la1 = os.path.join(LP, "analysis", "latin", "latin_218.txt")
    f_la2 = os.path.join(LP, "analysis", "latin", "latin_28233.txt")
    C = {
        "EN_LETTER": (runes_lw(_mid(_read(f_self)) + " " + _mid(_read(f_mab)), "EN"), [f_self, f_mab]),
        "KJV_LETTER": (runes_lw(_mid(_read(f_kjv))[:900000], "EN"), [f_kjv]),
        "LA_LETTER": (runes_lw(_mid(_read(f_la1)) + " " + _mid(_read(f_la2)), "LA"), [f_la1, f_la2]),
    }
    return C


def split_words(runes, lens):
    """first half (by words) trains, second half held out; returns (train_runes, test_runes, test_lens)."""
    h = len(lens) // 2
    cut = int(lens[:h].sum())
    return runes[:cut], runes[cut:], lens[h:]


def load_mod(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp)
    sys.modules[name] = m; sp.loader.exec_module(m); return m


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


# ------------------------------------------------------------------ M3L encoder
def enc_m3l(P, K, wstart, rel, sign=-1):
    """M3L (R50-L3): strict anti-repeat key-skip filter INSIDE words, cleared at every true word start.
    keyskip1: a rejection advances the key by 1; keyskip2: by 2 (skip_by_two).  Decode relation p = c + sign*k."""
    C, j, last = [], 0, None
    step = 1 if rel == "keyskip1" else 2
    for i, p in enumerate(P):
        if wstart[i]:
            last = None
        while True:
            c = (p - sign * K[j]) % N
            if last is not None and c == last:
                j += step
                continue
            break
        C.append(c); j += 1; last = c
    return C


def wstarts(lens, n):
    ws = np.zeros(n, bool)
    s = np.concatenate([[0], np.cumsum(lens)[:-1]])
    ws[s[s < n]] = True
    return ws
