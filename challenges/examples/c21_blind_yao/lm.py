"""Generic public-domain Gematria Primus language model, shift stage, and stream stage.

Loads plain-ASCII GP-rune 1..4-gram tables (gp_ngrams.txt) and English word forms
(gp_words.txt), provides interpolated 4-gram + Viterbi word-segmentation scoring,
Caesar/Atbash shift solver, and unknown-offset arithmetic keystream Viterbi/beam solver.
"""
import collections
import math
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))

TRANS = [
    "F", "U", "TH", "O", "R", "C", "G", "W", "H", "N", "I", "J", "EO", "P", "X",
    "S", "T", "B", "E", "M", "L", "NG", "OE", "D", "A", "AE", "Y", "IA", "EA",
]
T2I = {t: i for i, t in enumerate(TRANS)}

LOADED = False
LOG_R1 = None
LOG_R2 = None
LOG_R3 = None
LOG_R4_1D = None
W_LOGP = None
PREF_LOGP = None
SUFF_LOGP = None
PREF1_WORDS = None
SUFF1_WORDS = None
SUFF2_WORDS = None


def load_lm():
    global LOADED, LOG_R1, LOG_R2, LOG_R3, LOG_R4_1D
    global W_LOGP, PREF_LOGP, SUFF_LOGP, PREF1_WORDS, SUFF1_WORDS, SUFF2_WORDS
    if LOADED:
        return

    r1 = np.ones(29, dtype=np.float64)
    r2 = np.zeros((29, 29), dtype=np.float64)
    r3 = np.zeros((29, 29, 29), dtype=np.float64)
    r4 = np.zeros(29 ** 4, dtype=np.float64)

    with open(os.path.join(HERE, "gp_ngrams.txt"), encoding="ascii") as f:
        for line in f:
            tok, cs = line.split()
            cnt = float(cs)
            ps = tok.split(".")
            ln = len(ps)
            if ln == 4:
                idx = ((T2I[ps[0]] * 29 + T2I[ps[1]]) * 29 + T2I[ps[2]]) * 29 + T2I[ps[3]]
                r4[idx] = cnt
            elif ln == 3:
                r3[T2I[ps[0]], T2I[ps[1]], T2I[ps[2]]] = cnt
            elif ln == 2:
                r2[T2I[ps[0]], T2I[ps[1]]] = cnt
            elif ln == 1:
                r1[T2I[ps[0]]] = cnt

    p1 = r1 / r1.sum()
    p2 = (r2 + 0.5 * p1[None, :]) / (r2.sum(axis=1, keepdims=True) + 0.5)
    p3 = (r3 + 1.5 * p2[None, :, :]) / (r3.sum(axis=2, keepdims=True) + 1.5)
    r4_4d = r4.reshape(29, 29, 29, 29)
    p4 = (r4_4d + 2.5 * p3[None, :, :, :]) / (r4_4d.sum(axis=3, keepdims=True) + 2.5)

    LOG_R1 = np.log(p1).astype(np.float64)
    LOG_R2 = np.log(p2).astype(np.float64)
    LOG_R3 = np.log(p3).astype(np.float64)
    LOG_R4_1D = np.log(p4).ravel().astype(np.float64)

    w_counts = {}
    word_list = []
    tot_w = 0.0
    with open(os.path.join(HERE, "gp_words.txt"), encoding="ascii") as f:
        for line in f:
            tok, cs = line.split()
            cnt = float(cs)
            rw = tuple(T2I[x] for x in tok.split("."))
            w_counts[rw] = cnt
            word_list.append(rw)
            tot_w += cnt

    W_LOGP = {w: math.log(c / tot_w) for w, c in w_counts.items()}
    pref, suff = {}, {}
    for w, c in w_counts.items():
        prb = c / tot_w
        for k in range(1, min(len(w), 9)):
            pref[w[:k]] = pref.get(w[:k], 0.0) + prb
            suff[w[-k:]] = suff.get(w[-k:], 0.0) + prb
    PREF_LOGP = {k: math.log(v) for k, v in pref.items()}
    SUFF_LOGP = {k: math.log(v) for k, v in suff.items()}

    p1w = collections.defaultdict(list)
    s1w = collections.defaultdict(list)
    s2w = collections.defaultdict(list)
    for idx_w, rw in enumerate(word_list[:5000]):
        wl = len(rw)
        arr = np.array(rw, dtype=np.int64)
        if 3 <= wl <= 10 and idx_w < 1800:
            if len(p1w[(wl, rw[0])]) < 45:
                p1w[(wl, rw[0])].append(arr)
            if len(s1w[(wl, rw[-1])]) < 45:
                s1w[(wl, rw[-1])].append(arr)
        if 4 <= wl <= 11:
            if len(s2w[(wl, rw[-2], rw[-1])]) < 80:
                s2w[(wl, rw[-2], rw[-1])].append(arr)
    PREF1_WORDS = p1w
    SUFF1_WORDS = s1w
    SUFF2_WORDS = s2w
    LOADED = True


def word_seg_score(plain_tuple):
    """Viterbi word-segmentation log-likelihood per rune with boundary partial-word support."""
    n = len(plain_tuple)
    if n == 0:
        return -99.0
    dp = [-1e18] * (n + 1)
    dp[0] = 0.0
    suff = SUFF_LOGP
    pref = PREF_LOGP
    wlog = W_LOGP
    lr1 = LOG_R1
    for k in range(1, min(9, n + 1)):
        sc = suff.get(plain_tuple[:k])
        if sc is not None and sc > dp[k]:
            dp[k] = sc
    for i in range(n):
        base = dp[i]
        if base <= -1e17:
            continue
        lim = min(n, i + 15)
        for j in range(i + 1, lim + 1):
            sub = plain_tuple[i:j]
            sc = wlog.get(sub)
            if sc is not None:
                v = base + sc
                if v > dp[j]:
                    dp[j] = v
            elif j == n and (n - i) <= 8:
                psc = pref.get(sub)
                if psc is not None:
                    v = base + psc
                    if v > dp[n]:
                        dp[n] = v
        v_unk = base + float(lr1[plain_tuple[i]]) - 6.5
        if v_unk > dp[i + 1]:
            dp[i + 1] = v_unk
    return dp[n] / n


def r4_total_1d(p):
    n = len(p)
    if n == 0:
        return -999.0
    if n == 1:
        return float(LOG_R1[p[0]])
    if n == 2:
        return float(LOG_R1[p[0]] + LOG_R2[p[0], p[1]])
    if n == 3:
        return float(LOG_R1[p[0]] + LOG_R2[p[0], p[1]] + LOG_R3[p[0], p[1], p[2]])
    idx = ((p[:-3] * 29 + p[1:-2]) * 29 + p[2:-1]) * 29 + p[3:]
    return float(LOG_R1[p[0]] + LOG_R2[p[0], p[1]] + LOG_R3[p[0], p[1], p[2]] + LOG_R4_1D[idx].sum())


def full_score(p):
    n = len(p)
    if n < 4:
        return -99.0
    return 0.50 * (r4_total_1d(p) / n) + 0.50 * word_seg_score(tuple(p.tolist()))


def stage_shift(c):
    best_sc = -1e18
    second_sc = -1e18
    best_p = None
    for atb in (0, 1):
        x = (28 - c) if atb else c
        for s in range(29):
            p = (x + s) % 29
            sc = full_score(p)
            if sc > best_sc:
                second_sc = best_sc
                best_sc = sc
                best_p = p
            elif sc > second_sc:
                second_sc = sc
    return best_sc, second_sc, best_p


def _primes(n):
    lim = max(60, int(n * (math.log(n + 2) + math.log(math.log(n + 3))) * 1.3) + 60)
    s = np.ones(lim + 1, dtype=bool)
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


def _stream_families(max_len):
    pr = _primes(max_len + 4)
    tt = _totients(max_len + 4)
    j = np.arange(max_len, dtype=np.int64)
    fib = [1, 1]
    while len(fib) < max_len + 2:
        fib.append((fib[-1] + fib[-2]) % 29)
    return [
        ("prime", pr[:max_len] % 29, max_len),
        ("prime-1", (pr[:max_len] - 1) % 29, max_len),
        ("prime+1", (pr[:max_len] + 1) % 29, max_len),
        ("totient", tt[1:max_len + 1] % 29, max_len),
        ("n", j % 29, 29),
        ("n^2", (j * j) % 29, 29),
        ("tri", (j * (j + 1) // 2) % 29, 29),
        ("fib", np.array(fib[:max_len], dtype=np.int64) % 29, 14),
        ("2^n", np.array([pow(2, int(i), 29) for i in range(max_len)], dtype=np.int64), 28),
    ]


def beam_interrupters_stream(c, st_slice, sign=-1, atb=0, bw=32):
    """Exact beam search over F-interrupter decisions for a given keystream slice.
    Scores plaintext with unencrypted F (0) retained in place; returns mask for output stripping.
    """
    n = len(c)
    lr1, lr2, lr3, lr4 = LOG_R1, LOG_R2, LOG_R3, LOG_R4_1D
    beams = [(0.0, 0, [], [])]
    for i in range(n):
        ci = int(c[i])
        xi = (28 - ci) if atb else ci
        new_b = []
        for sc, j, pl, mk in beams:
            pi = int((xi + sign * int(st_slice[j])) % 29)
            pl1 = pl + [pi]
            ln = len(pl1)
            if ln == 1:
                dsc = float(lr1[pi])
            elif ln == 2:
                dsc = float(lr2[pl1[0], pi])
            elif ln == 3:
                dsc = float(lr3[pl1[0], pl1[1], pi])
            else:
                dsc = float(lr4[((pl1[-4] * 29 + pl1[-3]) * 29 + pl1[-2]) * 29 + pi])
            new_b.append((sc + dsc, j + 1, pl1, mk + [False]))

            if ci == 0:
                pl2 = pl + [0]
                if ln == 1:
                    dsc2 = float(lr1[0])
                elif ln == 2:
                    dsc2 = float(lr2[pl2[0], 0])
                elif ln == 3:
                    dsc2 = float(lr3[pl2[0], pl2[1], 0])
                else:
                    dsc2 = float(lr4[((pl2[-4] * 29 + pl2[-3]) * 29 + pl2[-2]) * 29 + 0])
                new_b.append((sc + dsc2, j, pl2, mk + [True]))
        if ci == 0 and len(new_b) > bw:
            new_b.sort(key=lambda x: x[0], reverse=True)
            beams = new_b[:bw]
        else:
            beams = new_b

    beams.sort(key=lambda x: x[0], reverse=True)
    best_sc, best_p, best_m = -1e18, None, None
    for _, _, pl, mk in beams[:16]:
        arr = np.array(pl, dtype=np.int64)
        sc = full_score(arr)
        if sc > best_sc:
            best_sc = sc
            best_p = arr
            best_m = np.array(mk, dtype=bool)
    return best_sc, best_p, best_m


def stage_stream(c, max_offset=5000):
    n = len(c)
    fams = _stream_families(max_offset + n + 8)
    lr1, lr2 = LOG_R1, LOG_R2
    top_peaks = []

    for name, st_full, fam_max_off in fams:
        eff_off = min(max_offset, fam_max_off)
        M = eff_off + n + 2
        st = st_full[:M]
        for sign in (-1, 1):
            for atb in (0, 1):
                c0 = int(c[0])
                x0 = (28 - c0) if atb else c0
                p0 = (x0 + sign * st[:-1]) % 29
                dp = np.full(M, -1e18, dtype=np.float64)
                prev_r = np.zeros(M, dtype=np.int64)
                dp[1:] = lr1[p0]
                prev_r[1:] = p0
                if c0 == 0:
                    sc_sk = float(lr1[0])
                    bet = sc_sk > dp
                    dp = np.where(bet, sc_sk, dp)
                    prev_r = np.where(bet, 0, prev_r)

                for i in range(1, n):
                    ci = int(c[i])
                    xi = (28 - ci) if atb else ci
                    pi = (xi + sign * st[:-1]) % 29
                    adv_sc = dp[:-1] + lr2[prev_r[:-1], pi]
                    if ci != 0:
                        new_dp = np.full(M, -1e18, dtype=np.float64)
                        new_dp[1:] = adv_sc
                        new_prev = np.zeros(M, dtype=np.int64)
                        new_prev[1:] = pi
                        dp, prev_r = new_dp, new_prev
                    else:
                        new_dp = dp + lr2[prev_r, 0]
                        new_prev = np.zeros(M, dtype=np.int64)
                        bet = adv_sc > new_dp[1:]
                        new_dp[1:] = np.where(bet, adv_sc, new_dp[1:])
                        new_prev[1:] = np.where(bet, pi, new_prev[1:])
                        dp, prev_r = new_dp, new_prev

                valid_end = min(M, eff_off + n + 1)
                k_keep = min(3, valid_end)
                t_idx = np.argpartition(dp[:valid_end], -k_keep)[-k_keep:]
                for ep in t_idx:
                    ep = int(ep)
                    top_peaks.append((float(dp[ep]), st_full, ep, sign, atb, name))

    top_peaks.sort(key=lambda x: x[0], reverse=True)
    nz = int(np.sum(c == 0))
    tested = set()
    best = (-1e18, None, None)
    for _, st_full, ep, sign, atb, name in top_peaks[:16]:
        lo = max(0, ep - n)
        hi = max(0, ep - (n - nz))
        for start_off in range(lo, hi + 1):
            kid = (name, sign, atb, start_off)
            if kid in tested:
                continue
            tested.add(kid)
            sc, pl, mk = beam_interrupters_stream(c, st_full[start_off:start_off + n + 4], sign, atb)
            if sc > best[0]:
                best = (sc, pl, mk)
    return best
