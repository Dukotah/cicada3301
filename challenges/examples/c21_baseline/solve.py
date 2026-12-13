"""C21 in-house baseline: an honest BLIND pipeline built from generic methods only.

It is given 12 unlabelled ciphertext sections and nothing else. It knows the 29-rune alphabet's transliteration (the
public Gematria Primus) and an English quadgram table built from public-domain text (english_quadgrams.txt, shipped in
this directory so the checker's plaintext-overlap scan can read it). Stages, cheapest first, each accepted only above a
quadgram-score gate, and each section stops at the first stage that clears it:

  1. SHIFT      direct or atbash reflection of the rune index, then a Caesar shift (58 candidates).
  2. STREAM     an additive keystream from a family of generic number-theoretic sequences (primes, primes -/+ 1,
                Euler totient, the integers, squares, triangulars, Fibonacci, powers of 2), either sign, optional atbash,
                with F-rune interrupters decided greedily (an F may be a null that does not consume the keystream).
  3. VIGENERE   unknown key of length L: candidate L from the lag-L coincidence rate, then random restarts of
                (column-frequency initial key, quadgram hill-climb on the key, greedy F-interrupter toggles).
  4. KEY REUSE  a Vigenere key found on one section is tried, at every phase, on the sections still unsolved.

The family list in stage 2 is the author's choice and was chosen knowing Cicada's lore (the book says the primes and
the totient function are sacred); a stricter blind reading would not have it. That is a caveat on the number, stated in
CHALLENGES.md. Nothing here names an LP1 key, page or word.
"""
import os
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DEBUG = False                      # set True to trace the stages
TRANS = ["F", "U", "TH", "O", "R", "C", "G", "W", "H", "N", "I", "J", "EO", "P", "X", "S", "T", "B", "E", "M", "L",
         "NG", "OE", "D", "A", "AE", "Y", "IA", "EA"]
LET = np.full((29, 2), -1, np.int64)
for _i, _t in enumerate(TRANS):
    for _j, _ch in enumerate(_t):
        LET[_i, _j] = ord(_ch) - 65
_TAB = None
_FREQ = None

GATE_SHIFT = -5.6
GATE_STREAM = -5.2
GATE_VIG = -5.2
GATE_REUSE = -5.2


def _load():
    global _TAB, _FREQ
    if _TAB is not None:
        return
    tab = np.zeros(26 ** 4, np.float64)
    uni = np.zeros(26, np.float64)
    with open(os.path.join(HERE, "english_quadgrams.txt"), encoding="ascii") as f:
        for line in f:
            q, c = line.split()
            c = int(c)
            i = ((ord(q[0]) - 65) * 26 + ord(q[1]) - 65) * 26 + ord(q[2]) - 65
            tab[i * 26 + ord(q[3]) - 65] = c
            uni[ord(q[0]) - 65] += c
    tot = tab.sum()
    floor = np.log10(0.01 / tot)
    with np.errstate(divide="ignore"):
        _TAB = np.where(tab > 0, np.log10(np.maximum(tab, 1) / tot), floor)
    uni /= uni.sum()
    fr = np.full(29, 0.004)
    for i, t in enumerate(TRANS):
        if len(t) == 1:
            fr[i] = max(uni[ord(t) - 65], 0.0005)
    _FREQ = np.log(fr / fr.sum())


def qscore(plain):
    """Mean quadgram log10-probability of a rune-index array, read as transliterated letters."""
    l = LET[plain].ravel()
    l = l[l >= 0]
    n = len(l) - 3
    if n <= 0:
        return -99.0
    idx = ((l[:-3] * 26 + l[1:-2]) * 26 + l[2:-1]) * 26 + l[3:]
    return float(_TAB[idx].sum() / n)


# ------------------------------------------------------------------ stage 1
def stage_shift(c):
    best = (-99.0, None)
    for atb in (0, 1):
        x = (28 - c) if atb else c
        for s in range(29):
            p = (x + s) % 29
            sc = qscore(p)
            if sc > best[0]:
                best = (sc, p)
    return best


# ------------------------------------------------------------------ interrupters
def greedy_nulls(c, decode, passes=3):
    """decode(mask) -> plain array, where mask[i] True = the F at position i is a null. Left-to-right greedy toggles."""
    fpos = np.nonzero(c == 0)[0]
    mask = np.zeros(len(c), bool)
    best = qscore(decode(mask))
    for _ in range(passes):
        changed = False
        for p in fpos:
            mask[p] = not mask[p]
            sc = qscore(decode(mask))
            if sc > best + 1e-9:
                best, changed = sc, True
            else:
                mask[p] = not mask[p]
        if not changed:
            break
    return best, mask


# ------------------------------------------------------------------ stage 2
def _primes(n):
    lim = max(30, int(n * (np.log(n + 2) + np.log(np.log(n + 3))) * 1.3) + 30)
    s = np.ones(lim + 1, bool)
    s[:2] = False
    for i in range(2, int(lim ** 0.5) + 1):
        if s[i]:
            s[i * i::i] = False
    return np.nonzero(s)[0][:n].astype(np.int64)


def _totients(n):
    t = np.arange(n + 2, dtype=np.int64)
    for p in range(2, n + 2):
        if t[p] == p:
            t[p::p] -= t[p::p] // p
    return t


def families(m):
    pr = _primes(m + 4)
    tt = _totients(m + 4)
    j = np.arange(m, dtype=np.int64)
    fib = [1, 1]
    while len(fib) < m + 2:
        fib.append(fib[-1] + fib[-2])
    out = {
        "prime": pr[:m], "prime-1": pr[:m] - 1, "prime+1": pr[:m] + 1,
        "totient(n)": tt[1:m + 1], "totient(n+1)": tt[2:m + 2],
        "n": j, "n+1": j + 1, "n^2": j * j, "(n+1)^2": (j + 1) ** 2, "triangular": j * (j + 1) // 2,
        "fib": np.array([x % 29 for x in fib[:m]], np.int64), "2^n": np.array([pow(2, int(i), 29) for i in j], np.int64),
    }
    return {k: (v % 29).astype(np.int64) for k, v in out.items()}


def stage_stream(c):
    fam = families(len(c))
    best = (-99.0, None, "")
    for name, st in fam.items():
        for sign in (-1, 1):
            for atb in (0, 1):
                def dec(mask, st=st, sign=sign, atb=atb):
                    k = c[~mask]
                    x = (28 - k) if atb else k
                    return (x + sign * st[:len(k)]) % 29
                sc0 = qscore(dec(np.zeros(len(c), bool)))
                if len(np.nonzero(c == 0)[0]) == 0 and sc0 <= best[0]:
                    continue
                sc, mask = greedy_nulls(c, dec, passes=2)
                if sc > best[0]:
                    best = (sc, dec(mask), f"{name} sign{sign} atbash{atb} nulls{int(mask.sum())}")
    return best


# ------------------------------------------------------------------ stage 3
def lag_candidates(c, lo=2, hi=26, top=6):
    rates = []
    for L in range(lo, min(hi, len(c) // 4) + 1):
        rates.append((float(np.mean(c[:-L] == c[L:])), L))
    rates.sort(reverse=True)
    return [L for _, L in rates[:top]]


def vig_decode(c, key, phase, mask):
    k = c[~mask]
    return (k - key[(phase + np.arange(len(k))) % len(key)]) % 29


def column_key(c, mask, L, phase=0):
    k = c[~mask]
    cols = (phase + np.arange(len(k))) % L
    key = np.zeros(L, np.int64)
    for j in range(L):
        x = k[cols == j]
        if len(x) == 0:
            continue
        # key value s maximising sum log f_en((x - s) mod 29)
        sc = [_FREQ[(x - s) % 29].sum() for s in range(29)]
        key[j] = int(np.argmax(sc))
    return key


def climb(c, key, mask, phase, rng, sweeps=5):
    L = len(key)
    key = key.copy()
    mask = mask.copy()
    best = qscore(vig_decode(c, key, phase, mask))
    for _ in range(sweeps):
        changed = False
        for j in rng.permutation(L):
            cur = key[j]
            for s in range(29):
                if s == cur:
                    continue
                key[j] = s
                sc = qscore(vig_decode(c, key, phase, mask))
                if sc > best + 1e-9:
                    best, cur, changed = sc, s, True
            key[j] = cur
        fpos = np.nonzero(c == 0)[0]
        for p in fpos:
            mask[p] = not mask[p]
            sc = qscore(vig_decode(c, key, phase, mask))
            if sc > best + 1e-9:
                best, changed = sc, True
            else:
                mask[p] = not mask[p]
        if not changed:
            break
    return best, key, mask


def stage_vigenere(c, deadline, trials=30):
    rng = np.random.RandomState(len(c))
    fpos = np.nonzero(c == 0)[0]
    best = (-99.0, None, None, 0)
    for L in lag_candidates(c):
        for t in range(trials):
            if time.time() > deadline:
                return best
            mask = np.zeros(len(c), bool)
            if t:
                mask[fpos] = rng.rand(len(fpos)) < 0.35
            key = column_key(c, mask, L)
            sc, key, mask = climb(c, key, mask, 0, rng)
            if sc > best[0]:
                best = (sc, key, mask, L)
        if DEBUG:
            print(f"    L={L} best so far {best[0]:.3f} (L {best[3]})")
        if best[0] > -4.6:
            break
    return best


def stage_reuse(c, key, deadline):
    rng = np.random.RandomState(7)
    best = (-99.0, None)
    for ph in range(len(key)):
        sc, mask = greedy_nulls(c, lambda m, ph=ph: vig_decode(c, key, ph, m), passes=3)
        if sc > best[0]:
            best = (sc, vig_decode(c, key, ph, mask))
    return best


# ------------------------------------------------------------------ driver
def solve(sections, budget=600):
    _load()
    t0 = time.time()
    cs = [np.array(s, np.int64) for s in sections]
    out = [None] * len(cs)
    how = [""] * len(cs)
    for i, c in enumerate(cs):
        sc, p = stage_shift(c)
        if DEBUG:
            print(f"#{i} n={len(c)} shift {sc:.3f}")
        if sc >= GATE_SHIFT:
            out[i], how[i] = [int(x) for x in p], f"shift {sc:.2f}"
    for i, c in enumerate(cs):
        if out[i] is None:
            sc, p, name = stage_stream(c)
            if DEBUG:
                print(f"#{i} n={len(c)} stream {sc:.3f} {name}")
            if sc >= GATE_STREAM:
                out[i], how[i] = [int(x) for x in p], f"stream {name} {sc:.2f}"
    keys = []
    for i in sorted((i for i in range(len(cs)) if out[i] is None), key=lambda i: -len(cs[i])):
        if out[i] is not None:
            continue
        deadline = t0 + budget * (0.35 + 0.5 * (1 - len(cs[i]) / 1000.0))
        for key in keys:                                  # a key already found elsewhere
            sc, p = stage_reuse(cs[i], key, deadline)
            if DEBUG:
                print(f"#{i} reuse {sc:.3f}")
            if sc >= GATE_REUSE:
                out[i], how[i] = [int(x) for x in p], f"key reuse {sc:.2f}"
                break
        if out[i] is not None:
            continue
        sc, key, mask, L = stage_vigenere(cs[i], t0 + budget)
        if DEBUG:
            print(f"#{i} n={len(cs[i])} vigenere {sc:.3f} L={L}")
        if key is not None and sc >= GATE_VIG:
            out[i], how[i] = [int(x) for x in vig_decode(cs[i], key, 0, mask)], f"vigenere L={L} {sc:.2f}"
            keys.append(key)
            # retry the sections that failed before this key existed
            for j in range(len(cs)):
                if out[j] is None and j != i:
                    s2, p2 = stage_reuse(cs[j], key, t0 + budget)
                    if DEBUG:
                        print(f"#{j} reuse {s2:.3f}")
                    if s2 >= GATE_REUSE:
                        out[j], how[j] = [int(x) for x in p2], f"key reuse {s2:.2f}"
    if DEBUG:
        for i, h in enumerate(how):
            print(f"#{i} {len(cs[i])}: {h or 'unsolved'}")
        print(f"time {time.time() - t0:.1f}s")
    return out
