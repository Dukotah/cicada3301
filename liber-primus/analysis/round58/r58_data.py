"""Round 58 shared data builder: exact LP2 canon, panel-R51-14, and R51-D1 F1/F2/F3 families (no numba needed)."""
from __future__ import annotations

import hashlib
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.abspath(os.path.join(HERE, "..", ".."))
ROOT = os.path.dirname(LP)
for p in (os.path.join(LP, "src"), os.path.join(ROOT, "challenges"), os.path.join(ROOT, "challenges", "examples"),
          os.path.join(LP, "analysis", "round49"), os.path.join(LP, "analysis", "campaign18_skip")):
    if p not in sys.path:
        sys.path.insert(0, p)

import r49lib as R49  # noqa: E402
import skipdecode as sk  # noqa: E402

N = 29
L = 240
STREAM_N = 16800
GP_PRIMES = np.array([
    2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53,
    59, 61, 67, 71, 73, 79, 83, 89, 97, 101, 103, 107, 109,
], dtype=np.int64)

_LETTERS = "FUORCWHNIJPXSTBEMLDAY"
# Exact R51-D1 / R51-I1 single-letter rune mapping (Q->C/K, V->U, Z->S)
LET_MAP = {
    "F": 0, "U": 1, "V": 1, "O": 3, "R": 4, "C": 5, "K": 5, "Q": 5,
    "G": 6, "W": 7, "H": 8, "N": 9, "I": 10, "J": 11, "P": 13, "X": 14,
    "S": 15, "Z": 15, "T": 16, "B": 17, "E": 18, "M": 19, "L": 20,
    "D": 23, "A": 24, "Y": 26,
}

WORD_LIST = [
    "DIVINITY", "FIRFUMFERENFE", "CIRCUMFERENCE", "PRIMES", "SACRED", "INSTAR", "EMERGENCE", "CICADA",
    "LIBERPRIMUS", "PRIMUS", "LIBER", "WISDOM", "KOAN", "PARABLE", "WELCOME", "PILGRIM", "MOBIUS",
    "TOTIENT", "TUNNELING", "SURFACE", "DEEPWEB", "SELF", "SHADOWS", "INTERCONNECTEDNESS", "ENLIGHTENMENT",
    "CONSUMPTION", "PRESERVATION", "ADHERENCE", "CONSCIOUSNESS", "DIVINE", "ANEND", "THEEND", "MASTER",
    "STUDENT", "INNOCENCE", "WARNING", "TRUTH", "CIRCLE", "MOBIUSSTRIP", "THELOSS", "OURSELVES",
    "ANINSTRUCTION", "QUESTIONALLTHINGS", "THEPRIMESARESACRED", "THETOTIENTFUNCTIONISSACRED",
    "ALLTHINGSSHOULDBEENCRYPTED", "KNOWTHIS", "IAM", "3301", "CICADATHREETHREEZEROONE", "FIBONACCI",
    "LIBERPRIMUSISTHEWAY", "AMASSTHEWISDOM", "ENCRYPTED", "UNREASONABLE", "BELIEVENOTHING",
    "DOTHEWORK", "ANDNOTHINGSHOULDBE", "SPIRAL", "GEMATRIA", "RUNES", "FUTHORC", "ODIN", "BOOKOFTHELAW",
    "AGRIPPA", "THELEMA", "CROWLEY", "BLAKE", "MABINOGION", "KING", "JESTER", "LIGHT", "DARKNESS",
]


def _primes_upto(lim: int) -> np.ndarray:
    sieve = np.ones(lim + 1, dtype=bool)
    sieve[:2] = False
    for p in range(2, int(lim ** 0.5) + 1):
        if sieve[p]:
            sieve[p * p::p] = False
    return np.nonzero(sieve)[0].astype(np.int64)


def _totients(n: int) -> np.ndarray:
    phi = np.arange(n + 1, dtype=np.int64)
    for i in range(2, n + 1):
        if phi[i] == i:
            phi[i::i] -= phi[i::i] // i
    return phi


def _digits(const: str, n: int) -> np.ndarray:
    """High-precision decimal digits (matching t1lib.digits using mpmath or decimal)."""
    from decimal import Decimal, getcontext
    getcontext().prec = n + 40
    if const == "pi":
        # Chudnovsky algorithm
        C = 426880 * Decimal(10005).sqrt()
        K, M, X, Lc, S = 6, Decimal(1), Decimal(1), 13591409, Decimal(13591409)
        for k in range(1, n // 14 + 5):
            M = (M * (K ** 3 - 16 * K)) / (k ** 3)
            Lc += 545140134
            X *= -262537412640768000
            S += Decimal(M * Lc) / X
            K += 12
        s = str(C / S).replace(".", "")[:n]
    elif const == "e":
        # e = sum 1/k!
        s_val = Decimal(1)
        term = Decimal(1)
        for k in range(1, n + 20):
            term /= k
            s_val += term
            if term == 0:
                break
        s = str(s_val).replace(".", "")[:n]
    elif const == "sqrt2":
        s = str(Decimal(2).sqrt()).replace(".", "")[:n]
    elif const == "phi":
        s = str((Decimal(1) + Decimal(5).sqrt()) / Decimal(2)).replace(".", "")[:n]
    else:
        raise ValueError(const)
    return np.array([int(ch) for ch in s[:n]], dtype=np.int64)


def numeric_streams(n: int = STREAM_N, mod: int = N) -> dict[str, np.ndarray]:
    """Exact replica of R49-T1 / R51-D1 17 numeric streams (34 with _m1)."""
    # Reuse t1lib digit files if available, else decimal Chudnovsky
    P = _primes_upto(20 * n + 1000)[:n + 2]
    phi = _totients(n + 2)
    fib = np.zeros(n, np.int64)
    a, b = 0, 1
    for i in range(n):
        fib[i] = a
        a, b = b, (a + b) % mod
    luc = np.zeros(n, np.int64)
    a, b = 2, 1
    for i in range(n):
        luc[i] = a
        a, b = b, (a + b) % mod
    idx = np.arange(n, dtype=np.int64)
    S = {
        "primes": P[:n],
        "phi_primes": P[:n] - 1,
        "phi_n": phi[1:n + 1],
        "naturals": idx + 1,
        "fibonacci": fib,
        "lucas": luc,
        "prime_gaps": np.diff(P[:n + 1]),
        "squares": (idx + 1) ** 2,
        "triangular": (idx + 1) * (idx + 2) // 2,
        "prime_index_primes": P[np.minimum(P[:n] - 1, len(P) - 1)],
        "gp_prime_cycle": GP_PRIMES[idx % 29],
        "primes_div2": P[:n] // 2,
        "phi_primes_rev_digits": np.array([int(str(int(x))[::-1]) for x in P[:n] - 1], dtype=np.int64),
    }
    for c in ("pi", "e", "sqrt2", "phi"):
        S["digits_" + c] = _digits(c, n)
    out = {}
    for k, v in S.items():
        vm = np.asarray(v, np.int64) % mod
        out[k] = vm
        out[k + "_m1"] = (vm - 1) % mod
    return out


def word_families(n: int = STREAM_N) -> dict[str, tuple[np.ndarray, int]]:
    """Exact replica of R51-D1 F2 word families (GP + letter-wise + const 0..28)."""
    out = {}
    for w in WORD_LIST:
        if any(ch.isdigit() for ch in w):
            continue
        k = np.array(sk.eng_to_idx(w), dtype=np.int64)
        if len(k) == 0:
            continue
        out["gp_" + w] = (np.tile(k, n // len(k) + 1)[:n], int(len(k)))
        lw = np.array([LET_MAP[ch] for ch in w if ch in LET_MAP], dtype=np.int64)
        out["lw_" + w] = (np.tile(lw, n // len(lw) + 1)[:n], int(len(lw)))
    for c in range(N):
        out[f"const_{c}"] = (np.full(n, c, dtype=np.int64), 1)
    return out


def phrases() -> list[str]:
    """Exact replica of R49-T1d hashphrase.phrases() (14,096 forms)."""
    ref = open(os.path.join(LP, "analysis", "round45", "W1-spaces", "inputs", "lp1-plaintext-reference.txt"),
               encoding="utf-8").read()
    out = set()
    for line in ref.split("\n"):
        if line.startswith("#") or not line.strip():
            continue
        w = re.findall(r"[A-Z]+", line.upper())
        for nn in range(1, 7):
            for i in range(len(w) - nn + 1):
                out.add(" ".join(w[i:i + nn]))
    kb = os.path.join(LP, "analysis", "round29", "L1-onion3-crack", "keys_big.txt")
    for line in open(kb, encoding="utf-8", errors="ignore"):
        if line.strip():
            out.add(line.strip())
    out.add(open(os.path.join(LP, "analysis", "armada20", "key_anend_hash.txt"), encoding="utf-8").read().strip())
    forms = set()
    for p in out:
        forms.add(p)
        forms.add(p.replace(" ", ""))
        forms.add(p.lower())
    return sorted(forms)


def expand_hash(data: bytes, hname: str, nb: int = 600) -> bytes:
    H = lambda b: hashlib.new(hname, b).digest()
    buf = bytearray()
    h = H(data)
    while len(buf) < nb:
        buf.extend(h)
        h = H(h)
    return bytes(buf[:nb])


def lp2_starts() -> tuple[np.ndarray, list[int], list[int]]:
    S = R49.lp2_structure()
    ct = S["ct"]
    nct = len(ct)
    sts = sorted(set(S["page_starts"]) | set(S["sect_starts"]) | set(S["para_starts"]))
    sts = [int(s) for s in sts if s + L <= nct]
    sect_sts = sorted(set([0] + [int(s) for s in S["sect_starts"] if s + L <= nct]))
    return ct, sts, sect_sts


def f1_offsets(st: int) -> np.ndarray:
    a = set(range(256)) | set(range(st, int(math.ceil(1.08 * st)) + 256))
    return np.array(sorted(o for o in a if o + 5 * L < STREAM_N), dtype=np.int64)


def heldout_letter_texts() -> dict[str, np.ndarray]:
    """Held-out second halves of EN_LETTER and LA_LETTER matching R51-I1 lw.py."""
    import unicodedata
    def _read(p):
        with open(p, encoding="utf-8", errors="ignore") as f:
            t = f.read()
        i = t.find("*** START OF")
        j = t.find("*** END OF")
        if i != -1:
            t = t[t.find("\n", i) + 1:]
        if j != -1:
            t = t[:j]
        return t
    def _mid(t):
        return t[len(t) // 8:-len(t) // 8] if len(t) > 40000 else t
    def _runes_lw(text, lang="EN"):
        t = text.upper()
        if lang == "LA":
            for a, b in (("Æ", "AE"), ("Œ", "OE"), ("J", "I")):
                t = t.replace(a, b)
        t = "".join(c for c in unicodedata.normalize("NFKD", t) if not unicodedata.combining(c))
        toks = re.findall(r"[A-Z]+", t)
        ru, ln = [], []
        for w in toks:
            ws = [LET_MAP[c] for c in w if c in LET_MAP]
            if ws:
                ru.extend(ws)
                ln.append(len(ws))
        ru = np.array(ru, dtype=np.int16)
        ln = np.array(ln, dtype=np.int16)
        cut = int(ln[:len(ln) // 2].sum())
        return ru[cut:]

    f_self = os.path.join(LP, "data", "keys", "self_reliance.txt")
    f_mab = "/root/cicada_extra_checks/corpora/pg5160_mabinogion.txt"
    f_la1 = os.path.join(LP, "analysis", "latin", "latin_218.txt")
    f_la2 = os.path.join(LP, "analysis", "latin", "latin_28233.txt")
    en_src = _mid(_read(f_self)) + (" " + _mid(_read(f_mab)) if os.path.isfile(f_mab) else "")
    la_src = _mid(_read(f_la1)) + " " + _mid(_read(f_la2))
    return {"EN_LETTER": _runes_lw(en_src, "EN"), "LA_LETTER": _runes_lw(la_src, "LA")}
