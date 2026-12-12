"""C2 submission: short-window plaintext recognizer via exact Neyman-Pearson log-likelihood ratio.

Contributor: Luxia (陆夏, zhangkaige1226@gmail.com), 2026-12-10; developed with Google Antigravity
under their direction.

Approach:
  Models P(w | H1: unspaced English GP-rune slice) against the C2 composite null
  P(w | H0) = 0.5 * 29^(-L) + 0.5 * prod_{t=1}^L P_uni(w_t):
    1. Exact forward-algorithm marginal probability over all unspaced GP-rune word segmentations
       (summing opening partial-word suffixes, interior complete words, closing partial-word
       prefixes, and single-word infixes for L <= 12);
    2. Interpolated rune 4-gram + panel-R36 (EN_MODERN + EN_KJV) rune 3-gram Markov chain;
    3. Normalized character 4-gram conditional log-likelihood ratio from lp.score.
  Subtracting ln P(w | H0) cancels permutation-invariant unigram frequency variance so common-letter
  shuffled windows do not inflate false positives.

Corpus hygiene (zero overlap with DEV_TEXTS):
  Excludes solved_plaintext.txt, self_reliance.txt, thematic.txt, and all Emerson files, as well as
  held-out test texts (Milton, Paine, Dryden, Stoker, Melville). Needs numpy importable under `python -I`
  for loading panel-r36.npz.

    python challenges/c2_short_recognizer.py challenges/examples/c2_llr_luxia.py --seed 20261210
"""
import collections
import math
import os
import re
import sys

import numpy as np


def _ensure_paths():
    cur = os.path.dirname(os.path.abspath(__file__))
    for _ in range(4):
        ch = os.path.join(cur, "challenges")
        if os.path.isfile(os.path.join(ch, "_common.py")):
            if ch not in sys.path:
                sys.path.insert(0, ch)
            return
        if os.path.isfile(os.path.join(cur, "_common.py")):
            if cur not in sys.path:
                sys.path.insert(0, cur)
            return
        cur = os.path.dirname(cur)


_ensure_paths()
import _common  # noqa: E402,F401
import _heavy as H  # noqa: E402
from lp import gematria as gp  # noqa: E402
from lp import score as _score  # noqa: E402

N = 29
Q = _score.default()
TR = [gp.IDX_TO_TRANS[i] for i in range(N)]
AL26 = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
LOG_05 = math.log(0.5)
LOG_U29 = -math.log(29.0)

_TRAIN_CORPORA = (
    "data/keys/armada18/kjb_genesis.txt",
    "data/keys/armada18/kjb_psalms.txt",
    "data/keys/armada18/kjb_gospel_john.txt",
    "data/keys/armada19/kjb_isaiah.txt",
    "data/keys/armada18/agrippa_occult_philosophy_book1_1651jf.txt",
    "data/keys/armada18/shakespeare_hamlet.txt",
    "data/keys/armada18/shakespeare_tempest.txt",
    "data/keys/armada19/bunyan_pilgrims_progress.txt",
    "data/keys/armada19/bacon_novum_organum.txt",
    "data/keys/armada19/gibbon_decline_fall_v1.txt",
    "data/keys/armada18/plato_republic_jowett.txt",
    "data/keys/armada18/poe_tales_vol2.txt",
    "data/keys/armada19/grimm_fairy_tales.txt",
    "data/keys/armada19/cervantes_don_quixote_ormsby.txt",
)
_C2_DEV_BASENAMES = {"solved_plaintext.txt", "self_reliance.txt", "thematic.txt"}
assert _C2_DEV_BASENAMES.isdisjoint({os.path.basename(p) for p in _TRAIN_CORPORA}), "C2 dev-text overlap!"

_DIG_MAP = {"TH": 2, "EO": 12, "NG": 21, "OE": 22, "AE": 25, "IA": 27, "EA": 28}
_CHR_MAP = {
    "F": 0, "U": 1, "V": 1, "O": 3, "R": 4, "C": 5, "K": 5, "Q": 5, "G": 6, "W": 7,
    "H": 8, "N": 9, "I": 10, "J": 11, "P": 13, "X": 14, "S": 15, "Z": 15, "T": 16,
    "B": 17, "E": 18, "M": 19, "L": 20, "D": 23, "A": 24, "Y": 26,
}


def _fast_word_to_runes(w_upper: str):
    out = []
    i, n = 0, len(w_upper)
    while i < n:
        if i + 1 < n:
            d = _DIG_MAP.get(w_upper[i:i + 2])
            if d is not None:
                out.append(d)
                i += 2
                continue
        c = _CHR_MAP.get(w_upper[i])
        if c is not None:
            out.append(c)
        i += 1
    return tuple(out)


def _logaddexp(a: float, b: float) -> float:
    if a < b:
        a, b = b, a
    return a + math.log1p(math.exp(b - a)) if b > -1e15 else a


def _build_all():
    npz = np.load(H.PANEL_PATH, allow_pickle=True)
    p_r36 = 0.55 * (10.0 ** npz["LM"][0]) + 0.45 * (10.0 ** npz["LM"][1])
    lm3 = np.log(p_r36).tolist()
    bi2 = np.log(np.mean(p_r36, axis=0)).tolist()

    w_counts = collections.Counter()
    r_uni = [1.0] * N
    r4_ctx = collections.defaultdict(lambda: [0] * N)
    r4_tot = collections.Counter()
    cache = {}

    for rel_path in _TRAIN_CORPORA:
        txt = H.fold_latin(H.read_text(rel_path))
        stream = []
        for m in re.finditer(r"[A-Za-z]+(?:'[A-Za-z]+)*", txt):
            raw = m.group().replace("'", "")
            if len(raw) > 24:
                continue
            rt = cache.get(raw)
            if rt is None:
                rt = _fast_word_to_runes(raw.upper())
                cache[raw] = rt
            if rt:
                w_counts[rt] += 1
                stream.extend(rt)
        for r in stream:
            r_uni[r] += 1.0
        for i in range(3, len(stream)):
            c3 = (stream[i - 3], stream[i - 2], stream[i - 1])
            r4_ctx[c3][stream[i]] += 1
            r4_tot[c3] += 1

    for r1 in range(N):
        if r1 not in (24, 10, 3):
            w_counts.pop((r1,), None)
        elif r1 == 3:
            w_counts[(3,)] = min(w_counts[(3,)], 120)

    tot_r = sum(r_uni)
    uni_lp = [math.log(c / tot_r) for c in r_uni]

    r4_table = {}
    alpha_4 = 12.0
    for c3, tot_c in r4_tot.items():
        if tot_c >= 5:
            row_cnt = r4_ctx[c3]
            r1, r2 = c3[1], c3[2]
            denom = tot_c + alpha_4
            r4_table[c3] = [
                math.log((row_cnt[r] + alpha_4 * math.exp(lm3[r1][r2][r])) / denom)
                for r in range(N)
            ]

    tot_w = sum(w_counts.values())
    THETA = 0.03
    L1M = math.log(1.0 - THETA)
    word_lp = {}
    pref_mass = collections.defaultdict(float)
    suff_mass = collections.defaultdict(float)
    infix_mass = collections.defaultdict(float)

    for rt, cnt in w_counts.items():
        pw = cnt / tot_w
        L_w = len(rt)
        if L_w <= 14:
            word_lp[rt] = L1M + math.log(pw)
        for k in range(1, min(L_w, 13)):
            pref_mass[rt[:k]] += pw
            suff_mass[rt[L_w - k:]] += pw / L_w
        if cnt >= 2 and L_w >= 7:
            for win_l in (6, 8, 10, 12):
                if L_w > win_l + 1:
                    for st in range(1, L_w - win_l):
                        infix_mass[rt[st:st + win_l]] += pw / L_w

    pref_lp = {k: L1M + math.log(v) for k, v in pref_mass.items()}
    suff_lp = {k: L1M + math.log(v) for k, v in suff_mass.items()}
    infix_lp = {k: L1M + math.log(v) for k, v in infix_mass.items()}

    d, floor = Q.d, Q.floor
    eps_p = 10.0 ** floor
    c3_sums = {}
    c_uni = {c: 1e-9 for c in AL26}
    c_bi_sums = collections.defaultdict(lambda: {c: 1e-9 for c in AL26})
    for quad, l10p in d.items():
        if len(quad) == 4:
            p = 10.0 ** l10p
            c3 = quad[:3]
            c3_sums[c3] = c3_sums.get(c3, 0.0) + p
            c_uni[quad[3]] += p
            c_bi_sums[quad[2]][quad[3]] += p
    tot_cu = sum(c_uni.values())
    c_uni_lp = {c: math.log(c_uni[c] / tot_cu) for c in AL26}
    c_bi_lp = {}
    for prev_c, mp in c_bi_sums.items():
        s_b = sum(mp.values())
        c_bi_lp[prev_c] = {c: math.log(v / s_b) for c, v in mp.items()}

    cond_char = {}
    for c3, s3 in c3_sums.items():
        denom = s3 + 26.0 * eps_p
        cond_char[c3] = {
            ch: math.log((((10.0 ** d[c3 + ch]) if (c3 + ch) in d else 0.0) + eps_p) / denom)
            for ch in AL26
        }

    return uni_lp, bi2, lm3, r4_table, word_lp, pref_lp, suff_lp, infix_lp, c_uni_lp, c_bi_lp, cond_char


(
    UNI_LP, BI2, LM3, R4_TAB, WORD_LP, PREF_LP, SUFF_LP, INFIX_LP,
    C_UNI_LP, C_BI_LP, COND_CHAR
) = _build_all()
LOG_OOV_WORD = math.log(0.03)


def _word_seg_forward_ll(w: tuple, L: int, r4_prefix_cum: list) -> float:
    NEG = -1e18
    dp = [NEG] * (L + 1)
    for e in range(1, L + 1):
        sub = w[0:e]
        sc = LOG_OOV_WORD - 0.35 * e + r4_prefix_cum[e]
        s_lp = SUFF_LP.get(sub)
        if s_lp is not None:
            sc = _logaddexp(sc, s_lp)
        w_lp = WORD_LP.get(sub)
        if w_lp is not None:
            sc = _logaddexp(sc, w_lp)
        if e == L:
            p_lp = PREF_LP.get(sub)
            if p_lp is not None:
                sc = _logaddexp(sc, p_lp)
            inf_lp = INFIX_LP.get(sub)
            if inf_lp is not None:
                sc = _logaddexp(sc, inf_lp)
        dp[e] = sc

    total_final = dp[L]
    for i in range(1, L):
        bi = dp[i]
        if bi <= NEG / 2:
            continue
        for e in range(i + 1, L + 1):
            sub = w[i:e]
            seg_r4 = r4_prefix_cum[e] - r4_prefix_cum[i]
            if e < L:
                oov = LOG_OOV_WORD - 0.55 * (e - i) - (3.5 if (e - i) == 1 else 0.0) + seg_r4
                w_lp = WORD_LP.get(sub)
                seg_sc = _logaddexp(w_lp, oov) if w_lp is not None else oov
                dp[e] = _logaddexp(dp[e], bi + seg_sc) if dp[e] > NEG / 2 else (bi + seg_sc)
            else:
                seg_sc = LOG_OOV_WORD - 0.25 * (L - i) + seg_r4
                p_lp = PREF_LP.get(sub)
                if p_lp is not None:
                    seg_sc = _logaddexp(seg_sc, p_lp)
                w_lp = WORD_LP.get(sub)
                if w_lp is not None:
                    seg_sc = _logaddexp(seg_sc, w_lp)
                total_final = _logaddexp(total_final, bi + seg_sc)

    return total_final


def _char_cond_llr(w: tuple) -> float:
    s = "".join(TR[r] for r in w)
    n = len(s)
    if n <= 1:
        return 0.0
    seq_ll = C_UNI_LP[s[0]]
    uni_ll = C_UNI_LP[s[0]]
    if n >= 2:
        seq_ll += C_BI_LP[s[0]][s[1]]
        uni_ll += C_UNI_LP[s[1]]
    if n >= 3:
        seq_ll += C_BI_LP[s[1]][s[2]]
        uni_ll += C_UNI_LP[s[2]]
    for i in range(3, n):
        ch = s[i]
        uni_ll += C_UNI_LP[ch]
        row = COND_CHAR.get(s[i - 3:i])
        seq_ll += row[ch] if row is not None else C_BI_LP[s[i - 1]][ch]
    return seq_ll - uni_ll


def score(idx) -> float:
    w = tuple(idx)
    L = len(w)
    if L == 0:
        return -99.0
    cum = [0.0] * (L + 1)
    cum[1] = UNI_LP[w[0]]
    if L >= 2:
        cum[2] = cum[1] + BI2[w[0]][w[1]]
    if L >= 3:
        cum[3] = cum[2] + LM3[w[0]][w[1]][w[2]]
    for i in range(3, L):
        row = R4_TAB.get((w[i - 3], w[i - 2], w[i - 1]))
        step = row[w[i]] if row is not None else LM3[w[i - 2]][w[i - 1]][w[i]]
        cum[i + 1] = cum[i] + step

    ll_r4 = cum[L]
    ll_wseg = _word_seg_forward_ll(w, L, cum)
    llr_char = _char_cond_llr(w)

    ll_shuf_null = sum(UNI_LP[r] for r in w)
    ll_uni_null = L * LOG_U29
    ll_h0 = _logaddexp(LOG_05 + ll_uni_null, LOG_05 + ll_shuf_null)
    ll_h1 = _logaddexp(math.log(0.55) + ll_wseg, math.log(0.45) + ll_r4)
    return (ll_h1 - ll_h0 + 0.30 * llr_char) / L
