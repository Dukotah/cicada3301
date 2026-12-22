"""R51-R1 shared helpers: LP2 printed lengths, length-histogram G-test (same form as R50-L3 p1_gof / L5 t6),
generic multilingual tokenisers and counting conventions.

Foreign corpora are fetched into a scratch dir by fetch_corpora.sh (URLs + sha256 recorded in corpora.json);
they are NOT committed."""
import json, os, re, sys, unicodedata
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(LP, "analysis", "round50", "L3-authorprogram"))
import l3lib as X  # noqa: E402

SCRATCH = os.environ.get("R1_CORPUS", r"C:/Users/dukot/AppData/Local/Temp/claude/s/464848423963/scratchpad/corp")
K = 12


def lp2_lens():
    return np.asarray(X.lp2()["lens"])


def hist(a):
    a = np.asarray(a); a = a[a > 0]
    return np.bincount(np.minimum(a, K), minlength=K + 1)[1:].astype(float)


def G(obs, p):
    """G of observed counts against model distribution p (same as L5 t6: tiny floor)."""
    p = np.asarray(p, float); p = (p + 1e-9) / (p + 1e-9).sum(); n = obs.sum(); m = obs > 0
    return float(2 * (obs[m] * np.log(obs[m] / (n * p[m]))).sum())


def summ(h):
    h = np.asarray(h, float)
    return dict(n=int(h.sum()), f1=h[0] / h.sum(), f2=h[1] / h.sum(), f3=h[2] / h.sum(),
                f7p=h[6:].sum() / h.sum(), mean=float((np.arange(1, K + 1) * h).sum() / h.sum()))


def strip_gutenberg(raw):
    a = raw.find("*** START"); b = raw.find("*** END")
    if a >= 0:
        raw = raw[raw.find("\n", a):b if b > a else None]
    return raw


WORD = re.compile(r"[^\W\d_]+(?:['\u2019][^\W\d_]+)*")


def words_native(raw, maxw=300000):
    """Words in native script; apostrophes joined (as L3 does: tokens like DON'T -> DONT)."""
    out = [w.replace("'", "").replace("\u2019", "") for w in WORD.findall(raw)]
    return out[:maxw]


FOLD = {"ß": "SS", "Æ": "AE", "Œ": "OE", "Ø": "O", "Þ": "TH", "Ð": "D", "Ł": "L", "Ŭ": "U", "Ĉ": "C", "Ĝ": "G",
        "Ĥ": "H", "Ĵ": "J", "Ŝ": "S", "Ȝ": "Y", "Ƿ": "W"}
GK = {"Α": "A", "Β": "B", "Γ": "G", "Δ": "D", "Ε": "E", "Ζ": "Z", "Η": "E", "Θ": "TH", "Ι": "I", "Κ": "K", "Λ": "L",
      "Μ": "M", "Ν": "N", "Ξ": "X", "Ο": "O", "Π": "P", "Ρ": "R", "Σ": "S", "Τ": "T", "Υ": "Y", "Φ": "PH", "Χ": "CH",
      "Ψ": "PS", "Ω": "O"}


def ascii_fold(w):
    w = w.upper()
    s = []
    for ch in w:
        if ch in FOLD:
            s.append(FOLD[ch]); continue
        d = unicodedata.normalize("NFKD", ch)
        base = "".join(c for c in d if not unicodedata.combining(c)).upper()
        if base in GK:
            s.append(GK[base])
        elif base.isascii() and base.isalpha():
            s.append(base)
    return "".join(s)


def runes(w, digraphs=True):
    return len(X.word_to_runes(ascii_fold(w), digraphs))


def letters(w):
    """Letter count in native script, ignoring combining marks."""
    return sum(1 for c in unicodedata.normalize("NFC", w) if not unicodedata.combining(c) and c.isalpha())


def fold_letters(w):
    return len(ascii_fold(w))
