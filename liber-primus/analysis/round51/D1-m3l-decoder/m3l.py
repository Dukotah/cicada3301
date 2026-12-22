"""R51-D1 M3L-aware decoder library.

M3L (R50-L3): plaintext written ONE LATIN LETTER PER RUNE, enciphered c = p + s*k (mod 29) with a full-length
keystream; output-side anti-repeat filter (if the candidate cipher rune equals the previous cipher rune, reject and
advance the key) that is CLEARED at each true word start; printed spaces are the true lengths in shuffled order.

Letter -> rune map (one rune per letter; justified in PREREG.md):
  F U/V O R C/K/Q G W H N I J P X S/Z T B E M L D A Y  -> the 22 single-letter GP runes.
  The seven digraph runes (TH EO NG OE AE IA/IO EA) never occur in letter-wise plaintext.

Decoder (decode_m3l): beam over (key pointer j, LM context of the last 3 symbols incl. SPACE, current word length).
At each cipher rune i >= 1 the latent choice is
  boundary  : a plaintext word starts at i -> filter cleared -> NO key skip; LM scores SPACE then the rune;
  in-word   : no boundary -> key skip of m = 0..mmax keys allowed iff self-consistent with the filter
              (the m rejected keys satisfy c_{i-1} - s*k == p); a cipher DOUBLET (c_i == c_{i-1}) is impossible
              in-word under M3L, so a doublet FORCES a boundary.
Optional word-length hazard prior from the printed length multiset (lam_h weight).
mode 0 (baseline 'B1') = same beam, no boundaries, skips allowed anywhere (beam_v3's keyskip relation), LM without
spaces.  Scores are best-path log-probabilities (natural log); z-calibrated against a random-key null.
"""
import os
import re
import sys

import numpy as np
from numba import njit, prange

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
for p in (os.path.join(LP, "src"), os.path.join(LP, "analysis", "round49")):
    if p not in sys.path:
        sys.path.insert(0, p)

N = 29
SP = 29          # space symbol in the 30-symbol LM alphabet
V = 30
LET = {"F": 0, "U": 1, "V": 1, "O": 3, "R": 4, "C": 5, "K": 5, "Q": 5, "G": 6, "W": 7, "H": 8, "N": 9, "I": 10,
       "J": 11, "P": 13, "X": 14, "S": 15, "Z": 15, "T": 16, "B": 17, "E": 18, "M": 19, "L": 20, "D": 23, "A": 24,
       "Y": 26}
ATBASH = np.array([28 - i for i in range(N)], dtype=np.int64)
IDENT = np.arange(N, dtype=np.int64)


# ------------------------------------------------------------------ corpora
def _strip_gutenberg(raw):
    a = raw.find("*** START")
    b = raw.find("*** END")
    if a >= 0:
        raw = raw[raw.find("\n", a):b if b > 0 else None]
    return raw


def words_of(raw):
    raw = raw.upper().replace("\u2019", "").replace("'", "")
    out = []
    for w in re.findall(r"[A-Z]+", raw):
        r = [LET[ch] for ch in w if ch in LET]
        if r:
            out.append(r)
    return out


_W = {}


def corpus(name):
    """letter-wise word list (list of rune lists)."""
    if name in _W:
        return _W[name]
    if name == "latin":
        ws = []
        for f in ("latin_218.txt", "latin_28233.txt"):   # latin_12472 is French (checked)
            raw = open(os.path.join(LP, "analysis", "latin", f), encoding="utf-8", errors="ignore").read()
            ws += words_of(_strip_gutenberg(raw))
    else:
        raw = open(os.path.join(LP, "data", name + ".txt"), encoding="utf-8", errors="ignore").read()
        ws = words_of(_strip_gutenberg(raw))
    _W[name] = ws
    return ws


def split(ws, frac=0.8):
    k = int(len(ws) * frac)
    return ws[:k], ws[k:]


EN = ("moby", "pride", "war", "kjv")


def train_words(reg):
    if reg == "en":
        out = []
        for n in EN:
            out += split(corpus(n))[0]
        return out
    ws = corpus("latin")
    return [w for i, w in enumerate(ws) if (i // 2000) % 5 != 4]


def heldout_words(reg, name=None):
    if reg == "en":
        return split(corpus(name))[1]
    ws = corpus("latin")
    return [w for i, w in enumerate(ws) if (i // 2000) % 5 == 4]


# ------------------------------------------------------------------ Witten-Bell 4-gram over 30 symbols
def build_lm(words, spaces=True):
    """returns float32 log-prob table T[(a*V+b)*V+c, x] flattened to (V^4,) = log P(x | a b c)."""
    seq = []
    for w in words:
        seq += w
        if spaces:
            seq.append(SP)
    a = np.array(seq, dtype=np.int64)
    # unigram
    c1 = np.bincount(a, minlength=V).astype(np.float64) + 0.5
    if not spaces:
        c1[SP] = 1e-9
    P = c1 / c1.sum()                       # (V,)
    for n in (2, 3, 4):
        k = n - 1
        code = np.zeros(len(a) - k, dtype=np.int64)
        for t in range(k):
            code = code * V + a[t:len(a) - k + t]
        x = a[k:]
        cnt = np.zeros((V ** k, V))
        np.add.at(cnt, (code, x), 1.0)
        ch = cnt.sum(1, keepdims=True)
        T = (cnt > 0).sum(1, keepdims=True)
        lower = np.tile(P.reshape(-1, V), (V, 1)) if n > 2 else np.tile(P.reshape(1, V), (V, 1))
        # lower must be indexed by the context suffix (drop the oldest symbol)
        if n > 2:
            lower = P.reshape(V ** (k - 1), V)[np.arange(V ** k) % (V ** (k - 1))]
        P = (cnt + T * lower) / np.maximum(ch + T, 1e-12)
        nz = (ch[:, 0] + T[:, 0]) == 0
        P[nz] = lower[nz]
    return np.log(P.reshape(-1)).astype(np.float64)


_LM = {}
FLOOR = float(np.log(1e-4))


def lm(reg="en", spaces=True):
    key = (reg, spaces)
    if key not in _LM:
        cache = os.path.join(HERE, f"lm_{reg}_{'sp' if spaces else 'nosp'}.npy")
        if os.path.exists(cache):
            _LM[key] = np.load(cache)
        else:
            _LM[key] = build_lm(train_words(reg), spaces)
            np.save(cache, _LM[key])
    return np.maximum(_LM[key], FLOOR)


# ------------------------------------------------------------------ LP2 + hazard
def lp2():
    import r49lib as R
    s = R.lp2_structure()
    w = s["word_of"]
    _, st, cnt = np.unique(w, return_index=True, return_counts=True)
    s["lens"] = cnt[np.argsort(st)]
    return s


def hazard(lens, cap=20):
    """log h(l), log(1-h(l)) for l = 0..cap  (h(l) = P(len == l | len >= l)); l = 0 -> never end."""
    lens = np.minimum(np.asarray(lens), cap)
    cnt = np.bincount(lens, minlength=cap + 1).astype(float) + 0.5
    cnt[0] = 0
    surv = cnt[::-1].cumsum()[::-1]
    h = np.where(surv > 0, cnt / np.maximum(surv, 1e-12), 1.0)
    h[0] = 1e-9
    h[cap] = 0.5
    h = np.clip(h, 1e-6, 1 - 1e-6)
    return np.log(h), np.log(1 - h)


# ------------------------------------------------------------------ encryption (plants)
def encrypt_m3l(words, key, s=-1, j0=0):
    """letter-wise words -> cipher (c = p + s*k), filter cleared at each word start. Returns c, n_keys_used."""
    c = []
    j = j0
    for w in words:
        last = -1
        for p in w:
            while True:
                v = (p + s * key[j]) % N
                j += 1
                if v != last:
                    break
            c.append(v)
            last = v
    return np.array(c, dtype=np.int64), j - j0


def plant_words(ws, n, rng):
    """contiguous words from a random word start, totalling >= n runes."""
    st = int(rng.integers(0, len(ws) - n))
    out, tot = [], 0
    i = st
    while tot < n:
        out.append(ws[i]); tot += len(ws[i]); i += 1
    return out


# ------------------------------------------------------------------ the decoder
@njit(cache=True)
def decode_m3l(ct, key, j0, s, L, W, LMT, rmap, hzb, hzc, lam_h, mode, mmax, abort_at, abort_thr):
    """Returns (best score, keys consumed, aborted flag).  mode 1 = M3L, 0 = baseline keyskip (no boundaries)."""
    return decode_core(ct, key, j0, s, L, W, LMT, rmap, hzb, hzc, lam_h, mode, mmax,
                       np.array([abort_at], np.int64), np.array([abort_thr]))


@njit(cache=True)
def decode_core(ct, key, j0, s, L, W, LMT, rmap, hzb, hzc, lam_h, mode, mmax, ab_at, ab_thr):
    """ab_at/ab_thr: checkpoints -- after ab_at[q] runes, abort if the best raw score < ab_thr[q]."""
    V2 = V * V
    cap = len(hzb) - 1
    K = len(key)
    nc = W * (mmax + 2)
    bj = np.zeros(W, np.int64)
    bh = np.zeros(W, np.int64)
    bw = np.zeros(W, np.int64)
    bsc = np.zeros(W)
    cj = np.zeros(nc, np.int64)
    ch = np.zeros(nc, np.int64)
    cw = np.zeros(nc, np.int64)
    csc = np.zeros(nc)
    # i = 0 : window starts at a (presumed) word start; context = SP SP SP
    h0 = (SP * V + SP) * V + SP
    p = (ct[0] - s * key[j0]) % N
    x = rmap[p]
    bsc[0] = LMT[h0 * V + x]
    bh[0] = (h0 % V2) * V + x
    bj[0] = j0 + 1
    bw[0] = 1
    nb = 1
    for i in range(1, L):
        c = ct[i]
        cp = ct[i - 1]
        dbl = c == cp
        m_ = 0
        for b in range(nb):
            j = bj[b]
            h = bh[b]
            wl = bw[b]
            sc0 = bsc[b]
            if j + mmax + 1 >= K:
                continue
            if mode == 1:
                # boundary branch (always allowed; forced on doublets)
                p = (c - s * key[j]) % N
                x = rmap[p]
                h2 = (h % V2) * V + SP
                lb = LMT[h * V + SP] + LMT[h2 * V + x]
                if lam_h != 0.0:
                    lb += lam_h * hzb[min(wl, cap)]
                cj[m_] = j + 1
                ch[m_] = (h2 % V2) * V + x
                cw[m_] = 1
                csc[m_] = sc0 + lb
                m_ += 1
                if dbl:
                    continue
            for m in range(mmax + 1):
                p = (c - s * key[j + m]) % N
                ok = True
                for t in range(m):
                    if (cp - s * key[j + t]) % N != p:
                        ok = False
                        break
                if not ok:
                    continue
                x = rmap[p]
                lb = LMT[h * V + x]
                if mode == 1 and lam_h != 0.0:
                    lb += lam_h * hzc[min(wl, cap)]
                cj[m_] = j + m + 1
                ch[m_] = (h % V2) * V + x
                cw[m_] = wl + 1
                csc[m_] = sc0 + lb
                m_ += 1
        if m_ == 0:
            return -1e18, 0, 1
        order = np.argsort(-csc[:m_])
        nb = 0
        for r in range(m_):
            q = order[r]
            dup = False
            wq = min(cw[q], cap)
            for t in range(nb):
                if bj[t] == cj[q] and bh[t] == ch[q] and min(bw[t], cap) == wq:
                    dup = True
                    break
            if dup:
                continue
            bj[nb] = cj[q]
            bh[nb] = ch[q]
            bw[nb] = cw[q]
            bsc[nb] = csc[q]
            nb += 1
            if nb == W:
                break
        for q in range(len(ab_at)):
            if i + 1 == ab_at[q] and bsc[0] < ab_thr[q]:
                return bsc[0], bj[0] - j0, 1
    return bsc[0], bj[0] - j0, 0


@njit(parallel=True, cache=True)
def sweep_offsets(ct, key, offs, s, L, W, LMT, rmap, hzb, hzc, lam_h, mode, mmax, abort_at, abort_thr, out, ab):
    for k in prange(len(offs)):
        r = decode_m3l(ct, key, offs[k], s, L, W, LMT, rmap, hzb, hzc, lam_h, mode, mmax, abort_at, abort_thr)
        out[k] = r[0]
        ab[k] = r[2]


@njit(parallel=True, cache=True)
def sweep_keys(ct, keys, j0, s, L, W, LMT, rmap, hzb, hzc, lam_h, mode, mmax, abort_at, abort_thr, out, ab):
    for k in prange(keys.shape[0]):
        r = decode_m3l(ct, keys[k], j0, s, L, W, LMT, rmap, hzb, hzc, lam_h, mode, mmax, abort_at, abort_thr)
        out[k] = r[0]
        ab[k] = r[2]


@njit(parallel=True, cache=True)
def sweep_offsets2(ct, key, offs, s, L, W, LMT, rmap, hzb, hzc, lam_h, mode, mmax, ab_at, ab_thr, out, ab):
    for k in prange(len(offs)):
        r = decode_core(ct, key, offs[k], s, L, W, LMT, rmap, hzb, hzc, lam_h, mode, mmax, ab_at, ab_thr)
        out[k] = r[0]
        ab[k] = r[2]


@njit(parallel=True, cache=True)
def sweep_keys2(ct, keys, j0, s, L, W, LMT, rmap, hzb, hzc, lam_h, mode, mmax, ab_at, ab_thr, out, ab):
    for k in prange(keys.shape[0]):
        r = decode_core(ct, keys[k], j0, s, L, W, LMT, rmap, hzb, hzc, lam_h, mode, mmax, ab_at, ab_thr)
        out[k] = r[0]
        ab[k] = r[2]


@njit(cache=True)
def decode_path(ct, key, j0, s, L, W, LMT, rmap, hzb, hzc, lam_h, mode, mmax):
    """Same beam with back-pointers; returns plaintext runes and boundary flags of the best path (for display)."""
    V2 = V * V
    cap = len(hzb) - 1
    nc = W * (mmax + 2)
    bj = np.zeros(W, np.int64); bh = np.zeros(W, np.int64); bw = np.zeros(W, np.int64); bsc = np.zeros(W)
    cj = np.zeros(nc, np.int64); ch = np.zeros(nc, np.int64); cw = np.zeros(nc, np.int64); csc = np.zeros(nc)
    cpar = np.zeros(nc, np.int64); cx = np.zeros(nc, np.int64); cbd = np.zeros(nc, np.int64)
    par = np.zeros((L, W), np.int64); xr = np.zeros((L, W), np.int64); bd = np.zeros((L, W), np.int64)
    h0 = (SP * V + SP) * V + SP
    p = (ct[0] - s * key[j0]) % N
    bsc[0] = LMT[h0 * V + rmap[p]]; bh[0] = (h0 % V2) * V + rmap[p]; bj[0] = j0 + 1; bw[0] = 1
    xr[0, 0] = p; bd[0, 0] = 1
    nb = 1
    for i in range(1, L):
        c = ct[i]; cp = ct[i - 1]; dbl = c == cp
        m_ = 0
        for b in range(nb):
            j = bj[b]; h = bh[b]; wl = bw[b]; sc0 = bsc[b]
            if mode == 1:
                p = (c - s * key[j]) % N
                x = rmap[p]
                h2 = (h % V2) * V + SP
                lb = LMT[h * V + SP] + LMT[h2 * V + x] + lam_h * hzb[min(wl, cap)]
                cj[m_] = j + 1; ch[m_] = (h2 % V2) * V + x; cw[m_] = 1; csc[m_] = sc0 + lb
                cpar[m_] = b; cx[m_] = p; cbd[m_] = 1
                m_ += 1
                if dbl:
                    continue
            for m in range(mmax + 1):
                p = (c - s * key[j + m]) % N
                ok = True
                for t in range(m):
                    if (cp - s * key[j + t]) % N != p:
                        ok = False
                        break
                if not ok:
                    continue
                x = rmap[p]
                lb = LMT[h * V + x]
                if mode == 1:
                    lb += lam_h * hzc[min(wl, cap)]
                cj[m_] = j + m + 1; ch[m_] = (h % V2) * V + x; cw[m_] = wl + 1; csc[m_] = sc0 + lb
                cpar[m_] = b; cx[m_] = p; cbd[m_] = 0
                m_ += 1
        order = np.argsort(-csc[:m_])
        nb = 0
        for r in range(m_):
            q = order[r]
            dup = False
            for t in range(nb):
                if bj[t] == cj[q] and bh[t] == ch[q] and min(bw[t], cap) == min(cw[q], cap):
                    dup = True
                    break
            if dup:
                continue
            bj[nb] = cj[q]; bh[nb] = ch[q]; bw[nb] = cw[q]; bsc[nb] = csc[q]
            par[i, nb] = cpar[q]; xr[i, nb] = cx[q]; bd[i, nb] = cbd[q]
            nb += 1
            if nb == W:
                break
    outp = np.zeros(L, np.int64); outb = np.zeros(L, np.int64)
    node = 0
    for i in range(L - 1, -1, -1):
        outp[i] = xr[i, node]; outb[i] = bd[i, node]
        node = par[i, node]
    return outp, outb


TR = {v: k for k, v in LET.items() if k not in "VKQZ"}


def show(p, b):
    out = []
    for x, f in zip(p, b):
        if f and out:
            out.append(" ")
        out.append(TR.get(int(x), "[%d]" % int(x)))
    return "".join(out)
