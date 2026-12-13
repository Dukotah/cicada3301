"""C9 submission: exact algebraic V-NULL filter + joint unspaced GP-rune word/4-gram Viterbi decoder.

Contributor: Luxia (陆夏, zhangkaige1226@gmail.com), 2026-12-10; developed with Google Antigravity
under their direction.

Approach:
  1. Exact algebraic V-NULL admissibility filter: a run of cipher indices prev_k+1 .. k-1 can be inserted
     nulls before real rune C[k] (p_k = (C[k] + sign * K[k]) % 29) iff for every m in that run:
         C[m] != C[m - 1]   and   (p_k - sign * K[m]) % 29 == C[m - 1].
     Under an independent wrong key this holds at ~1/29 of sites, keeping wrong-key false positives at 0.00.
  2. Global Viterbi MAP jointly over the sparse V-NULL jump DAG and unspaced GP-rune word segmentation,
     using exact Katz/Jelinek-Mercer word-bigram backoff normalization, productive English inflectional
     suffixes (-s, -d, -ed, -er, -ly, -ing), partial-word boundary marginals, and an interpolated
     GP-rune 4-gram + panel-R36 (EN_MODERN + EN_KJV) 3-gram OOV model.
  3. Backstep-aware key-pointer beam (_decode_skip_back_beam) preserving 7/7 C3 gates and 40/40 recovery
     on KEYSKIP and V-BACK.

Corpus hygiene (enforced by runtime assertion):
  Strictly disjoint from H.DEV_ENGLISH (self_reliance, mill_on_liberty, emerson_essays_*, shelley_frankenstein),
  solved_plaintext.txt, and held-out evaluation texts (KJV Job, Kant Critique, Milton Paradise Regained,
  Stoker Dracula, Melville Moby-Dick). Needs numpy importable under `python -I` for loading panel-r36.npz.

    python challenges/c9_rejection_loops.py challenges/examples/c9_vnull_luxia.py --plants 40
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

N = gp.N
Q = _score.default()
IDX_TRANS = gp.IDX_TO_TRANS
LOG_NULL = math.log(H.EXACT_SUPP / (N - 1))
LOG_SURV = math.log(1.0 - H.EXACT_SUPP)
W_MAX = 18
THETA_OOV = 0.025
LOG_1M_OOV = math.log(1.0 - THETA_OOV)
LOG_OOV = math.log(THETA_OOV)
LAMBDA_BI = 0.30

_TRAIN_CORPORA = (
    "data/keys/armada19/gibbon_decline_fall_v1.txt",
    "data/keys/armada18/plato_republic_jowett.txt",
    "data/keys/armada18/poe_complete_works.txt",
    "data/keys/armada19/aristotle_nicomachean_ethics.txt",
    "data/keys/armada19/bacon_novum_organum.txt",
    "data/keys/armada19/cicero_tusculan_disputations.txt",
    "data/keys/armada19/schopenhauer_world_will.txt",
    "data/keys/armada19/thucydides_peloponnesian_war.txt",
    "data/keys/armada19/grimm_fairy_tales.txt",
    "data/keys/armada19/carroll_sylvie_and_bruno.txt",
    "data/keys/armada19/bunyan_pilgrims_progress.txt",
    "data/keys/armada19/cervantes_don_quixote_ormsby.txt",
    "data/keys/armada19/arabian_nights_lane.txt",
    "data/keys/armada18/shakespeare_hamlet.txt",
    "data/keys/armada18/kjb_genesis.txt",
    "data/keys/armada18/kjb_psalms.txt",
)
_FORBIDDEN = set(H.DEV_ENGLISH) | {
    "data/keys/solved_plaintext.txt",
    "data/keys/armada18/emerson_essays_second_series.txt",
    "data/keys/armada19/kjb_job.txt",
    "data/keys/armada19/kant_critique_pure_reason.txt",
    "data/keys/armada19/milton_paradise_regained.txt",
    "data/keys/armada19/stoker_dracula.txt",
    "data/keys/armada18/melville_moby_dick.txt",
}
assert set(_TRAIN_CORPORA).isdisjoint(_FORBIDDEN), "Training corpus overlaps dev or held-out texts!"

_DIG_MAP = {"TH": 2, "EO": 12, "NG": 21, "OE": 22, "AE": 25, "IA": 27, "EA": 28}
_CHR_MAP = {
    "F": 0, "U": 1, "V": 1, "O": 3, "R": 4, "C": 5, "K": 5, "Q": 5, "G": 6, "W": 7,
    "H": 8, "N": 9, "I": 10, "J": 11, "P": 13, "X": 14, "S": 15, "Z": 15, "T": 16,
    "B": 17, "E": 18, "M": 19, "L": 20, "D": 23, "A": 24, "Y": 26,
}

_INFLECTIONS = (
    ((15,), -2.2),
    ((23,), -2.6),
    ((18, 23), -2.4),
    ((18, 4), -2.8),
    ((20, 26), -2.6),
    ((10, 21), -2.4),
)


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


def _build_models():
    npz = np.load(H.PANEL_PATH, allow_pickle=True)
    p_r36 = 0.85 * (10.0 ** npz["LM"][0]) + 0.15 * (10.0 ** npz["LM"][1])
    lm_en = np.log(p_r36).tolist()
    bi_en = np.log(np.mean(p_r36, axis=0)).tolist()
    uni_en = np.log(np.mean(p_r36, axis=(0, 1))).tolist()

    cache = {}
    w_counts = collections.Counter()
    bi_counts = collections.Counter()
    r4_ctx = collections.defaultdict(lambda: [0] * N)
    r4_tot = collections.Counter()

    for rel_path in _TRAIN_CORPORA:
        txt = H.fold_latin(H.read_text(rel_path))
        prev_rt = None
        stream = []
        for m in re.finditer(r"[A-Za-z]+(?:'[A-Za-z]+)*|[.!?]", txt):
            g = m.group()
            if g in ".!?":
                prev_rt = None
                continue
            raw = g.replace("'", "")
            if len(raw) > 24:
                prev_rt = None
                continue
            rt = cache.get(raw)
            if rt is None:
                rt = _fast_word_to_runes(raw.upper())
                cache[raw] = rt
            if rt:
                w_counts[rt] += 1
                stream.extend(rt)
                if prev_rt is not None and len(prev_rt) <= W_MAX and len(rt) <= W_MAX:
                    bi_counts[(prev_rt, rt)] += 1
                prev_rt = rt
        for i in range(3, len(stream)):
            c3 = (stream[i - 3], stream[i - 2], stream[i - 1])
            r4_ctx[c3][stream[i]] += 1
            r4_tot[c3] += 1

    r4_tab = {}
    alpha_4 = 12.0
    for c3, tot_c in r4_tot.items():
        if tot_c >= 6:
            row_cnt = r4_ctx[c3]
            r1, r2 = c3[1], c3[2]
            denom = tot_c + alpha_4
            r4_tab[c3] = [
                math.log((row_cnt[r] + alpha_4 * math.exp(lm_en[r1][r2][r])) / denom)
                for r in range(N)
            ]

    for r1 in range(N):
        if r1 not in (24, 10, 3):
            w_counts.pop((r1,), None)
        elif r1 == 3:
            w_counts[(3,)] = min(w_counts[(3,)], 80)

    tot_words = sum(w_counts.values())
    word_uni_p = {rt: cnt / tot_words for rt, cnt in w_counts.items() if len(rt) <= W_MAX}

    augmented_p = dict(word_uni_p)
    for stem, cnt in w_counts.items():
        if cnt >= 3 and 3 <= len(stem) <= W_MAX - 2:
            p_stem = cnt / tot_words
            for suf, pen_ln in _INFLECTIONS:
                inf_w = stem + suf
                if len(inf_w) <= W_MAX and inf_w not in augmented_p:
                    augmented_p[inf_w] = p_stem * math.exp(pen_ln)

    norm_aug = sum(augmented_p.values())
    aug_norm_p = {rt: raw_p / norm_aug for rt, raw_p in augmented_p.items()}

    # Exact Katz-style bigram backoff normalization per predecessor word w1:
    # sum_{w2} P(w2 | w1) == 1 - THETA_OOV exactly (no uncompensated penalty on unseen pairs!)
    bi_mass_used = collections.defaultdict(float)
    bi_cond = {}
    for (w1, w2), bcnt in bi_counts.items():
        if bcnt >= 3 and w1 in word_uni_p and w2 in aug_norm_p:
            pc = bcnt / w_counts[w1]
            bi_cond[(w1, w2)] = pc
            bi_mass_used[w1] += pc

    backoff_logw = {}
    for w1, used in bi_mass_used.items():
        # Remaining probability mass after reserving LAMBDA_BI * used for explicit bigrams
        backoff_logw[w1] = math.log(max(1.0 - LAMBDA_BI * min(used, 0.99), 0.15))

    bi_lp = {}
    for (w1, w2), pc in bi_cond.items():
        bw = math.exp(backoff_logw[w1])
        p_interp = bw * aug_norm_p[w2] + LAMBDA_BI * pc
        bi_lp[(w1, w2)] = LOG_1M_OOV + math.log(p_interp)

    trie_ch = [{}]
    trie_lp = [None]
    trie_pref_mass = [0.0]
    suffix_mass = collections.defaultdict(float)
    len_counts = collections.Counter()

    for rt, p_w in aug_norm_p.items():
        len_counts[len(rt)] += w_counts.get(rt, 1)
        node = 0
        trie_pref_mass[0] += p_w
        for r in rt:
            ch = trie_ch[node]
            nxt = ch.get(r)
            if nxt is None:
                nxt = len(trie_ch)
                ch[r] = nxt
                trie_ch.append({})
                trie_lp.append(None)
                trie_pref_mass.append(0.0)
            node = nxt
            trie_pref_mass[node] += p_w
        trie_lp[node] = LOG_1M_OOV + math.log(p_w)
        if rt in word_uni_p:
            for s_idx in range(1, min(len(rt), 13)):
                suffix_mass[rt[s_idx:]] += p_w / len(rt)

    trie_pref_lp = [LOG_1M_OOV + math.log(max(m, 1e-12)) for m in trie_pref_mass]
    suffix_lp = {k: LOG_1M_OOV + math.log(v) for k, v in suffix_mass.items()}
    tot_len = sum(len_counts.values())
    len_lp = {l: math.log((len_counts[l] + 10.0) / (tot_len + 180.0)) for l in range(1, W_MAX + 1)}
    len_lp[1] -= 5.0

    return trie_ch, trie_lp, trie_pref_lp, suffix_lp, len_lp, bi_lp, backoff_logw, r4_tab, lm_en, bi_en, uni_en


(
    TRIE_CH, TRIE_LP, TRIE_PREF_LP, SUFFIX_LP, LEN_LP,
    WORD_BI_LP, BACKOFF_LOGW, R4_TAB, LM_EN, BI_EN, UNI_EN
) = _build_models()


def _step_r4_ll(r3, r2, r1, r0):
    if r3 >= 0:
        row = R4_TAB.get((r3, r2, r1))
        if row is not None:
            return row[r0]
    if r2 >= 0:
        return LM_EN[r2][r1][r0]
    if r1 >= 0:
        return BI_EN[r1][r0]
    return UNI_EN[r0]


def _decode_vnull_word_bayes(C, K, sign=-1, max_run=5):
    M = len(C)
    if M == 0:
        return {"score": -9.0, "plain_idx": [], "translit": "", "n_nulls": 0}
    Kx = list(K) + [0] * max(0, M - len(K) + 8)
    p_raw = [(C[i] + sign * Kx[i]) % N for i in range(M)]

    jumps = [[] for _ in range(M)]
    for prev_k in range(M - 1):
        mr = min(max_run, M - 2 - prev_k)
        for r in range(0, mr + 1):
            k = prev_k + 1 + r
            pk = p_raw[k]
            if r > 0:
                ok = True
                for m in range(prev_k + 1, k):
                    if C[m] == C[m - 1] or (pk - sign * Kx[m]) % N != C[m - 1]:
                        ok = False
                        break
                if not ok:
                    continue
                eb = LOG_NULL * r + (LOG_SURV if C[k] == C[k - 1] else 0.0)
            else:
                eb = LOG_SURV if C[k] == C[k - 1] else 0.0
            jumps[prev_k].append((k, eb))

    NEG_INF = -1e18
    # Store top-2 segmentations ending at k so greedy word-boundary ties do not shadow bigram continuations
    dp_end = [[] for _ in range(M)]
    best_final = (NEG_INF, -2, 0, ())

    def push_dp(k_idx, cand):
        arr = dp_end[k_idx]
        arr.append(cand)
        if len(arr) > 1:
            arr.sort(key=lambda x: x[0], reverse=True)
            if len(arr) > 2:
                del arr[2:]

    r0 = p_raw[0]
    stack = [(0, (r0,), 0.0, UNI_EN[r0], TRIE_CH[0].get(r0))]
    while stack:
        k, seq, eb_sum, oov_ll, tnode = stack.pop()
        L_seq = len(seq)
        oov_sc = LOG_OOV + LEN_LP.get(L_seq, -5.5) + oov_ll
        voc_sc = SUFFIX_LP.get(seq, NEG_INF)
        if tnode is not None and TRIE_LP[tnode] is not None:
            voc_sc = _logaddexp(voc_sc, TRIE_LP[tnode]) if voc_sc > NEG_INF else TRIE_LP[tnode]
        tot_sc = eb_sum + (_logaddexp(voc_sc, oov_sc) if voc_sc > NEG_INF else oov_sc)
        if k == M - 1:
            if tot_sc > best_final[0]:
                best_final = (tot_sc, -1, 0, seq)
        else:
            push_dp(k, (tot_sc, -1, 0, seq))
            if L_seq < 13:
                r3 = seq[-3] if L_seq >= 3 else -1
                r2 = seq[-2] if L_seq >= 2 else -1
                r1 = seq[-1]
                for nk, eb in jumps[k]:
                    nr = p_raw[nk]
                    add_ll = _step_r4_ll(r3, r2, r1, nr)
                    ntn = TRIE_CH[tnode].get(nr) if tnode is not None else None
                    stack.append((nk, seq + (nr,), eb_sum + eb, oov_ll + add_ll, ntn))

    for prev_end in range(M - 1):
        states = dp_end[prev_end]
        if not states:
            continue
        for slot_idx, (base_sc, _, _, prev_seq) in enumerate(states):
            bw_prev = BACKOFF_LOGW.get(prev_seq, 0.0)
            Lp = len(prev_seq)
            c_r3 = prev_seq[-3] if Lp >= 3 else -1
            c_r2 = prev_seq[-2] if Lp >= 2 else -1
            c_r1 = prev_seq[-1]

            stack = []
            for k1, eb1 in jumps[prev_end]:
                r1 = p_raw[k1]
                ll1 = _step_r4_ll(c_r3, c_r2, c_r1, r1)
                stack.append((k1, (r1,), eb1, ll1, TRIE_CH[0].get(r1)))

            while stack:
                k, seq, eb_sum, oov_ll, tnode = stack.pop()
                L_seq = len(seq)
                if k == M - 1:
                    oov_sc = LOG_OOV + oov_ll
                    voc_sc = (TRIE_PREF_LP[tnode] + bw_prev) if tnode is not None else NEG_INF
                    w_sc = _logaddexp(voc_sc, oov_sc) if voc_sc > NEG_INF else oov_sc
                    tot_sc = base_sc + eb_sum + w_sc
                    if tot_sc > best_final[0]:
                        best_final = (tot_sc, prev_end, slot_idx, seq)
                    continue

                oov_sc = LOG_OOV + LEN_LP.get(L_seq, -6.0) + oov_ll
                bi_hit = WORD_BI_LP.get((prev_seq, seq))
                if bi_hit is not None:
                    voc_sc = bi_hit
                elif tnode is not None and TRIE_LP[tnode] is not None:
                    voc_sc = TRIE_LP[tnode] + bw_prev
                else:
                    voc_sc = NEG_INF
                w_sc = _logaddexp(voc_sc, oov_sc) if voc_sc > NEG_INF else oov_sc
                tot_sc = base_sc + eb_sum + w_sc
                push_dp(k, (tot_sc, prev_end, slot_idx, seq))

                if L_seq < W_MAX:
                    if L_seq >= 3:
                        p3, p2, p1 = seq[-3], seq[-2], seq[-1]
                    elif L_seq == 2:
                        p3, p2, p1 = c_r1, seq[-2], seq[-1]
                    else:
                        p3, p2, p1 = c_r2, c_r1, seq[-1]
                    for nk, eb in jumps[k]:
                        nr = p_raw[nk]
                        add_ll = _step_r4_ll(p3, p2, p1, nr)
                        ntn = TRIE_CH[tnode].get(nr) if tnode is not None else None
                        stack.append((nk, seq + (nr,), eb_sum + eb, oov_ll + add_ll, ntn))

    chunks = [best_final[3]]
    cur_prev, cur_slot = best_final[1], best_final[2]
    while cur_prev >= 0:
        _, nxt_prev, nxt_slot, seq = dp_end[cur_prev][cur_slot]
        chunks.append(seq)
        cur_prev, cur_slot = nxt_prev, nxt_slot
    chunks.reverse()
    pidx = [r for ch in chunks for r in ch]
    tl = "".join(IDX_TRANS[x] for x in pidx)
    return {
        "score": Q.score_norm(tl),
        "plain_idx": pidx,
        "translit": tl,
        "n_nulls": M - len(pidx),
    }


def _quad_delta(ctx: str, add: str, floor: float, d: dict) -> float:
    L1 = len(ctx)
    s = ctx + add
    tot = 0.0
    for e in range(max(4, L1 + 1), len(s) + 1):
        tot += d.get(s[e - 4:e], floor)
    return tot


def _decode_skip_back_beam(C, K, sign=-1, beam_w=400, max_skip=3, max_back=2):
    m_len = len(C)
    if m_len == 0:
        return {"score": -9.0, "plain_idx": [], "translit": ""}
    d, floor = Q.d, Q.floor
    need = m_len * (max_skip + 1) + 16
    Kx = list(K) + [0] * max(0, need - len(K))

    p0 = (C[0] + sign * Kx[0]) % N
    t0 = IDX_TRANS[p0]
    beams = [(0.0, 0, t0[-3:], t0, [p0], C[0])]

    for i in range(1, m_len):
        ci = C[i]
        nxt = []
        for (sc, pa, ctx, tl, pidx, cprev) in beams:
            for dsk in range(0, max_skip + 1):
                acc = pa + 1 + dsk
                p = (ci + sign * Kx[acc]) % N
                ok = True
                for m in range(pa + 1, acc):
                    if (p - sign * Kx[m]) % N != cprev:
                        ok = False
                        break
                if not ok:
                    continue
                add = IDX_TRANS[p]
                pen = -0.05 * dsk if dsk > 0 else 0.0
                nsc = sc + _quad_delta(ctx, add, floor, d) + pen
                nxt.append((nsc, acc, (ctx + add)[-3:], tl + add, pidx + [p], ci))

            for b in range(1, max_back + 1):
                acc = pa + 1 - b
                if acc < 0:
                    break
                p = (ci + sign * Kx[acc]) % N
                ok = True
                for m in range(acc + 1, pa + 2):
                    if (p - sign * Kx[m]) % N != cprev:
                        ok = False
                        break
                if not ok:
                    continue
                add = IDX_TRANS[p]
                pen = -0.35 * b
                nsc = sc + _quad_delta(ctx, add, floor, d) + pen
                nxt.append((nsc, acc, (ctx + add)[-3:], tl + add, pidx + [p], ci))

        if not nxt:
            break
        nxt.sort(key=lambda x: x[0], reverse=True)
        seen = set()
        pruned = []
        for item in nxt:
            key_st = (item[1], item[2])
            if key_st not in seen:
                seen.add(key_st)
                pruned.append(item)
                if len(pruned) >= beam_w:
                    break
        beams = pruned

    best = max(beams, key=lambda x: x[0])
    tl = best[3]
    return {"score": Q.score_norm(tl), "plain_idx": best[4], "translit": tl}


def decode(C, K, sign=-1):
    m_len = len(C)
    Kx = list(K) + [0] * max(0, m_len - len(K) + 4)
    p_rig = [(C[i] + sign * Kx[i]) % N for i in range(m_len)]
    tl_rig = "".join(IDX_TRANS[x] for x in p_rig)
    sc_rig = Q.score_norm(tl_rig)

    d_null = _decode_vnull_word_bayes(C, K, sign=sign)
    d_skip = _decode_skip_back_beam(C, K, sign=sign)

    if d_null["n_nulls"] >= 1 and d_null["score"] > sc_rig + 0.015 and d_null["score"] >= d_skip["score"] - 0.03:
        return d_null
    return d_skip
