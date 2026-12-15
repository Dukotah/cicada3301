"""C21 blind solver for 29-rune Gematria Primus classical cipher sections.

Recovers plaintext rune indices (with null F-interrupters stripped per C21 convention)
from unlabelled ciphertext windows (including 60-rune short windows) with zero prior key
material, using a generic public-domain Gematria Primus 4-gram + word-segmentation LM
(gp_ngrams.txt, gp_words.txt, loaded by lm.py):

  1. SHIFT / ATBASH : All 58 affine reflections/shifts ((c + s) % 29, (28 - c + s) % 29).
  2. STREAM + F-DP  : Generic number-theoretic keystream families across unknown start
                      offsets (0..5000), both signs, optional atbash, via vectorized
                      forward Viterbi DP over F-interrupter branches + beam refinement.
  3. VIGENERE + F   : Unknown period L in 2..16 with unencrypted F-rune interrupters:
                        (a) Exact treewidth-2 cycle dynamic programming over GP-rune bigrams
                            to screen interrupter masks and extract diverse multi-root keys;
                        (b) Vectorized 1D-delta 1-column and 2-column GP-rune 4-gram ascent;
                        (c) Joint 4-gram + Viterbi word-segmentation polish (1/2/3-column
                            delta moves + anchor-hashed dictionary word-snap basin hopping);
                        (d) Minimum Description Length (MDL) period selection + cross-section
                            pooled log-likelihood consensus key refinement across shared-key
                            sections.
"""
import math
import time

import numpy as np

import lm

KS = np.arange(29, dtype=np.int64)
PAIRS_A = np.repeat(KS, 29)
PAIRS_B = np.tile(KS, 29)
TRI_A = np.repeat(KS, 841)
TRI_B = np.tile(np.repeat(KS, 29), 29)
TRI_C = np.tile(KS, 841)

GATE_SHIFT = -5.20
GATE_STREAM = -4.60
GATE_REUSE = -4.20
GATE_VIG_RAW = -4.60
ALPHA_MDL = 0.50
LN29 = math.log(29.0)

def _build_col_map(c, mask, L, phase=0):
    cols = np.full(len(c), -1, dtype=np.int64)
    j = 0
    for i in range(len(c)):
        if not mask[i]:
            cols[i] = (phase + j) % L
            j += 1
    return cols

def _decode_cols(c, cols, key):
    p = np.zeros(len(c), dtype=np.int64)
    nm = cols >= 0
    p[nm] = (c[nm] - key[cols[nm]]) % 29
    return p

def _cycle_dp_screen(c, cols, L):
    n = len(c)
    lr1, lr2 = lm.LOG_R1, lm.LOG_R2
    U = np.zeros((L, 29), dtype=np.float64)
    E = np.zeros((L, 29, 29), dtype=np.float64)
    for i in range(n):
        ci = int(cols[i])
        if ci >= 0:
            p_i = (c[i] - KS) % 29
            if i == 0:
                U[ci] += lr1[p_i]
            elif cols[i - 1] == -1:
                U[ci] += lr2[0, p_i]
        if i + 1 < n:
            ca, cb = int(cols[i]), int(cols[i + 1])
            if ca >= 0 and cb == -1:
                U[ca] += lr2[(c[i] - KS) % 29, 0]
            elif ca >= 0 and cb == (ca + 1) % L:
                E[ca] += lr2[((c[i] - KS) % 29)[:, None], ((c[i + 1] - KS) % 29)[None, :]]

    dp0 = np.full((29, 29), -1e18, dtype=np.float64)
    back0 = np.zeros((L - 1, 29, 29), dtype=np.int64)
    dp0[KS, KS] = U[0, KS]
    for step in range(L - 1):
        cand = dp0[:, :, None] + E[step][None, :, :] + U[step + 1][None, None, :]
        back0[step] = np.argmax(cand, axis=1)
        dp0 = np.max(cand, axis=1)
    tot0 = dp0 + E[L - 1].T
    return float(np.max(tot0)), U, E, tot0, back0

def _extract_diverse_seeds(L, U, E, tot0, back0, per_root=5):
    seeds, seen = [], set()
    for r in sorted(set([0, L // 4, L // 2, (3 * L) // 4])):
        if r == 0:
            tot, back = tot0, back0
        else:
            dp = np.full((29, 29), -1e18, dtype=np.float64)
            back = np.zeros((L - 1, 29, 29), dtype=np.int64)
            dp[KS, KS] = U[r, KS]
            for step in range(L - 1):
                col = (r + step) % L
                nxt = (col + 1) % L
                cand = dp[:, :, None] + E[col][None, :, :] + U[nxt][None, None, :]
                back[step] = np.argmax(cand, axis=1)
                dp = np.max(cand, axis=1)
            tot = dp + E[(r + L - 1) % L].T
        best_kl = np.argmax(tot, axis=1)
        best_sc = tot[KS, best_kl]
        for kr in np.argsort(best_sc)[::-1][:per_root]:
            kl = int(best_kl[kr])
            key = np.zeros(L, dtype=np.int64)
            key[r] = kr
            cur = kl
            for step in range(L - 2, 0, -1):
                key[(r + step + 1) % L] = cur
                cur = back[step, kr, cur]
            if L > 1:
                key[(r + 1) % L] = cur
            kt = tuple(key.tolist())
            if kt not in seen:
                seen.add(kt)
                seeds.append(key)
    return seeds

def _precompute_col_delta(cols, L, n):
    pos_by_col = [np.nonzero(cols == j)[0] for j in range(L)]
    aff1, head1 = [], []
    for j in range(L):
        idx = pos_by_col[j]
        qset = set()
        for p in idx:
            p_i = int(p)
            for q in range(max(0, p_i - 3), min(n - 3, p_i + 1)):
                qset.add(q)
        aff1.append(np.array(sorted(qset), dtype=np.int64))
        head1.append(any(int(p) < 3 for p in idx))
    return pos_by_col, aff1, head1

def _fast_delta_eval(P_batch, aff_q, need_head):
    sc = np.zeros(P_batch.shape[0], dtype=np.float64)
    if need_head:
        n = P_batch.shape[1]
        sc += lm.LOG_R1[P_batch[:, 0]]
        if n >= 2:
            sc += lm.LOG_R2[P_batch[:, 0], P_batch[:, 1]]
        if n >= 3:
            sc += lm.LOG_R3[P_batch[:, 0], P_batch[:, 1], P_batch[:, 2]]
    if len(aff_q):
        idx = ((P_batch[:, aff_q] * 29 + P_batch[:, aff_q + 1]) * 29 + P_batch[:, aff_q + 2]) * 29 + P_batch[:, aff_q + 3]
        sc += lm.LOG_R4_1D[idx].sum(axis=1)
    return sc

def _climb_1col_r4(c, cols, key, pos_by_col, aff1, head1, sweeps=4):
    L = len(key)
    key = key.copy()
    p = _decode_cols(c, cols, key)
    P29 = np.empty((29, len(c)), dtype=np.int64)
    for _ in range(sweeps):
        changed = False
        for j in range(L):
            idx = pos_by_col[j]
            if not len(idx):
                continue
            P29[:] = p[None, :]
            P29[:, idx] = (c[idx][None, :] - KS[:, None]) % 29
            scs = _fast_delta_eval(P29, aff1[j], head1[j])
            bi = int(np.argmax(scs))
            if bi != key[j] and scs[bi] > scs[key[j]] + 1e-9:
                key[j] = bi
                p = P29[bi].copy()
                changed = True
        if not changed:
            break
    return lm.r4_total_1d(p) / len(c), key

def _climb_2col_r4(c, cols, key, pos_by_col, aff1, head1, sweeps=2):
    L = len(key)
    key = key.copy()
    p = _decode_cols(c, cols, key)
    P841 = np.empty((841, len(c)), dtype=np.int64)
    for _ in range(sweeps):
        changed = False
        for stride in (1, 2):
            if stride >= L:
                continue
            for j0 in range(L):
                j1 = (j0 + stride) % L
                idx0, idx1 = pos_by_col[j0], pos_by_col[j1]
                if not len(idx0) and not len(idx1):
                    continue
                aff = np.union1d(aff1[j0], aff1[j1])
                hd = head1[j0] or head1[j1]
                P841[:] = p[None, :]
                if len(idx0):
                    P841[:, idx0] = (c[idx0][None, :] - PAIRS_A[:, None]) % 29
                if len(idx1):
                    P841[:, idx1] = (c[idx1][None, :] - PAIRS_B[:, None]) % 29
                scs = _fast_delta_eval(P841, aff, hd)
                cur_bi = int(key[j0] * 29 + key[j1])
                bi = int(np.argmax(scs))
                if bi != cur_bi and scs[bi] > scs[cur_bi] + 1e-9:
                    key[j0] = int(PAIRS_A[bi])
                    key[j1] = int(PAIRS_B[bi])
                    p = P841[bi].copy()
                    changed = True
        if not changed:
            break
    return lm.r4_total_1d(p) / len(c), key

def _quick_1col_full(c, cols, key, pos_by_col, aff1, head1, sweeps=3, top_k=8):
    L = len(key)
    n = len(c)
    key = key.copy()
    p = _decode_cols(c, cols, key)
    best = lm.full_score(p)
    P29 = np.empty((29, n), dtype=np.int64)
    for _ in range(sweeps):
        changed = False
        for j in range(L):
            idx = pos_by_col[j]
            if not len(idx):
                continue
            base_r4 = lm.r4_total_1d(p)
            P29[:] = p[None, :]
            P29[:, idx] = (c[idx][None, :] - KS[:, None]) % 29
            dsc = _fast_delta_eval(P29, aff1[j], head1[j])
            r4s = (base_r4 - dsc[key[j]] + dsc) / n
            for s in np.argsort(r4s)[::-1][:top_k]:
                s = int(s)
                if s == key[j]:
                    continue
                sc = 0.50 * float(r4s[s]) + 0.50 * lm.word_seg_score(tuple(P29[s].tolist()))
                if sc > best + 1e-9:
                    best = sc
                    key[j] = s
                    p = P29[s].copy()
                    changed = True
        if not changed:
            break
    return best, key

def _word_snap_escape(c, cols, key, pos_by_col, aff1, head1):
    """Exact full_score-ranked partial-word snap to escape 3..6-column local optima."""
    L = len(key)
    n = len(c)
    key = key.copy()
    p = _decode_cols(c, cols, key)
    best = lm.full_score(p)
    p1w, s1w, s2w = lm.PREF1_WORDS, lm.SUFF1_WORDS, lm.SUFF2_WORDS
    scan_lim = min(n - 3, 95)

    for _ in range(3):
        improved = False
        proposals = []
        seen_k = set()
        for i in range(scan_lim):
            max_wl = min(11, L, n - i)
            for wl in range(4, max_wl + 1):
                cands = (
                    p1w.get((wl, int(p[i])), [])
                    + s1w.get((wl, int(p[i + wl - 1])), [])
                    + s2w.get((wl, int(p[i + wl - 2]), int(p[i + wl - 1])), [])
                )
                if not cands:
                    continue
                sub_cols = cols[i:i + wl]
                sub_c = c[i:i + wl]
                for w_arr in cands:
                    ok = True
                    n_diff = 0
                    k_try = key.copy()
                    for t in range(wl):
                        scol = int(sub_cols[t])
                        if scol < 0:
                            if int(w_arr[t]) != 0:
                                ok = False
                                break
                        else:
                            need_k = int((sub_c[t] - w_arr[t]) % 29)
                            if need_k != int(key[scol]):
                                n_diff += 1
                                k_try[scol] = need_k
                    if not ok or n_diff < 2 or n_diff > 6:
                        continue
                    kt = tuple(k_try.tolist())
                    if kt in seen_k:
                        continue
                    seen_k.add(kt)
                    sc_try = lm.full_score(_decode_cols(c, cols, k_try))
                    if sc_try > best - 0.32:
                        proposals.append((sc_try, k_try))

        proposals.sort(key=lambda x: x[0], reverse=True)
        for _, k_try in proposals[:25]:
            sc_pol, k_pol = _quick_1col_full(c, cols, k_try, pos_by_col, aff1, head1, sweeps=3, top_k=8)
            if sc_pol > best + 1e-9:
                best = sc_pol
                key = k_pol
                p = _decode_cols(c, cols, key)
                improved = True
                break
        if not improved:
            break
    return best, key

def _polish_123_key(c, cols, key, pos_by_col, aff1, head1):
    """Fast 1/2/3-column delta polish under full_score."""
    L = len(key)
    n = len(c)
    key = key.copy()
    p = _decode_cols(c, cols, key)
    best = lm.full_score(p)
    P841 = np.empty((841, n), dtype=np.int64)
    P24K = np.empty((24389, n), dtype=np.int64)

    for _ in range(2):
        changed = False
        sc1, k1 = _quick_1col_full(c, cols, key, pos_by_col, aff1, head1, sweeps=2, top_k=7)
        if sc1 > best + 1e-9:
            best, key, changed = sc1, k1, True
            p = _decode_cols(c, cols, key)

        for stride in (1, 2):
            if stride >= L:
                continue
            for j0 in range(L):
                j1 = (j0 + stride) % L
                idx0, idx1 = pos_by_col[j0], pos_by_col[j1]
                aff = np.union1d(aff1[j0], aff1[j1])
                hd = head1[j0] or head1[j1]
                base_r4 = lm.r4_total_1d(p)
                P841[:] = p[None, :]
                if len(idx0):
                    P841[:, idx0] = (c[idx0][None, :] - PAIRS_A[:, None]) % 29
                if len(idx1):
                    P841[:, idx1] = (c[idx1][None, :] - PAIRS_B[:, None]) % 29
                dsc = _fast_delta_eval(P841, aff, hd)
                cur_bi = int(key[j0] * 29 + key[j1])
                r4s = (base_r4 - dsc[cur_bi] + dsc) / n
                for bi in np.argsort(r4s)[::-1][:10]:
                    bi = int(bi)
                    if bi == cur_bi:
                        continue
                    sc = 0.50 * float(r4s[bi]) + 0.50 * lm.word_seg_score(tuple(P841[bi].tolist()))
                    if sc > best + 1e-9:
                        best = sc
                        key[j0] = int(PAIRS_A[bi])
                        key[j1] = int(PAIRS_B[bi])
                        p = P841[bi].copy()
                        changed = True
                        cur_bi = bi

        if L >= 3:
            for j0 in range(L):
                j1, j2 = (j0 + 1) % L, (j0 + 2) % L
                idx0, idx1, idx2 = pos_by_col[j0], pos_by_col[j1], pos_by_col[j2]
                aff = np.union1d(np.union1d(aff1[j0], aff1[j1]), aff1[j2])
                hd = head1[j0] or head1[j1] or head1[j2]
                base_r4 = lm.r4_total_1d(p)
                P24K[:] = p[None, :]
                if len(idx0):
                    P24K[:, idx0] = (c[idx0][None, :] - TRI_A[:, None]) % 29
                if len(idx1):
                    P24K[:, idx1] = (c[idx1][None, :] - TRI_B[:, None]) % 29
                if len(idx2):
                    P24K[:, idx2] = (c[idx2][None, :] - TRI_C[:, None]) % 29
                dsc = _fast_delta_eval(P24K, aff, hd)
                cur_ti = int((key[j0] * 29 + key[j1]) * 29 + key[j2])
                r4s = (base_r4 - dsc[cur_ti] + dsc) / n
                for ti in np.argsort(r4s)[::-1][:8]:
                    ti = int(ti)
                    if ti == cur_ti:
                        continue
                    sc = 0.50 * float(r4s[ti]) + 0.50 * lm.word_seg_score(tuple(P24K[ti].tolist()))
                    if sc > best + 1e-9:
                        best = sc
                        key[j0] = int(TRI_A[ti])
                        key[j1] = int(TRI_B[ti])
                        key[j2] = int(TRI_C[ti])
                        p = P24K[ti].copy()
                        changed = True
                        cur_ti = ti

        if not changed:
            break
    return best, key

def stage_reuse_key(c, key):
    """Test an already-discovered Vigenere key at every phase using exact F-interrupter beam search."""
    L = len(key)
    n = len(c)
    best = (-1e18, None, None, 0)
    reps = (n // L) + 3
    for ph in range(L):
        k_rot = np.roll(key, -ph)
        st = np.tile(k_rot, reps)[:n + 4]
        sc, pl, mk = lm.beam_interrupters_stream(c, st, sign=-1, atb=0, bw=32)
        if sc > best[0]:
            best = (sc, pl, mk, ph)
    return best

def _pooled_consensus_polish(cs_list, key_init):
    """Jointly refine a shared Vigenere key across 2+ sections sharing that key (pooling log-likelihoods)."""
    L = len(key_init)
    key = key_init.copy()
    for _ in range(2):
        # Align each section's phase and F-interrupter mask to current consensus key
        aligned = []
        tot_len = 0
        cur_sum = 0.0
        for c in cs_list:
            sc_r, _, mk_r, ph = stage_reuse_key(c, key)
            cols = _build_col_map(c, mk_r, L, phase=ph)
            aligned.append((c, cols, mk_r, ph))
            tot_len += len(c)
            cur_sum += sc_r * len(c)

        # Optimize each key column j in 0..L-1 across the pooled sections jointly
        for _ in range(2):
            changed = False
            for j in range(L):
                cur_kj = int(key[j])
                best_s, best_sum = cur_kj, cur_sum
                for s in range(29):
                    if s == cur_kj:
                        continue
                    key[j] = s
                    cand_sum = 0.0
                    for c, cols, _, _ in aligned:
                        cand_sum += lm.full_score(_decode_cols(c, cols, key)) * len(c)
                    if cand_sum > best_sum + 1e-9:
                        best_sum = cand_sum
                        best_s = s
                if best_s != cur_kj:
                    key[j] = best_s
                    cur_sum = best_sum
                    changed = True
                else:
                    key[j] = cur_kj
            if not changed:
                break
    return key

def _solve_vig_window(c_win, L_min=2, L_max=16):
    """Blind Vigenere + F-interrupter solver on a window with <= 6 zeros."""
    n = len(c_win)
    fpos = np.nonzero(c_win == 0)[0]
    all_masks = []
    for mbits in range(1 << len(fpos)):
        m = np.zeros(n, dtype=bool)
        for b in range(len(fpos)):
            if (mbits >> b) & 1:
                m[fpos[b]] = True
        all_masks.append(m)

    max_L = min(L_max, max(2, int(n * 0.27)))
    period_results = []
    for L in range(L_min, max_L + 1):
        mask_info = []
        for mi, mask in enumerate(all_masks):
            cols = _build_col_map(c_win, mask, L)
            max_bi, U, E, tot0, back0 = _cycle_dp_screen(c_win, cols, L)
            mask_info.append((max_bi, mi, mask, cols, U, E, tot0, back0))
        mask_info.sort(key=lambda x: x[0], reverse=True)

        cands_1col, seen_mk = [], set()
        for _, mi, mask, cols, U, E, tot0, back0 in mask_info[:6]:
            pos_by_col, aff1, head1 = _precompute_col_delta(cols, L, n)
            for k0 in _extract_diverse_seeds(L, U, E, tot0, back0, per_root=5):
                sc1, k1 = _climb_1col_r4(c_win, cols, k0, pos_by_col, aff1, head1)
                sig = (mi, tuple(k1.tolist()))
                if sig not in seen_mk:
                    seen_mk.add(sig)
                    cands_1col.append((sc1, k1, mi, mask, cols, pos_by_col, aff1, head1))
        cands_1col.sort(key=lambda x: x[0], reverse=True)

        cands_2col, seen_2 = [], set()
        for _, k1, mi, mask, cols, pos_by_col, aff1, head1 in cands_1col[:8]:
            sc2, k2 = _climb_2col_r4(c_win, cols, k1, pos_by_col, aff1, head1)
            sig = (mi, tuple(k2.tolist()))
            if sig not in seen_2:
                seen_2.add(sig)
                cands_2col.append((sc2, k2, mask, cols, pos_by_col, aff1, head1))
        cands_2col.sort(key=lambda x: x[0], reverse=True)

        top_quick = []
        for _, k2, mask, cols, pos_by_col, aff1, head1 in cands_2col[:4]:
            sc_q = lm.full_score(_decode_cols(c_win, cols, k2))
            top_quick.append((sc_q, k2, mask, cols, pos_by_col, aff1, head1))
        top_quick.sort(key=lambda x: x[0], reverse=True)
        mdl_q = top_quick[0][0] - ALPHA_MDL * (L * LN29 / n)
        period_results.append((mdl_q, L, top_quick))

    period_results.sort(key=lambda x: x[0], reverse=True)
    polished = []
    for _, L, top_quick in period_results[:3]:
        for _, k2, mask, cols, pos_by_col, aff1, head1 in top_quick[:2]:
            sc_f, k3 = _polish_123_key(c_win, cols, k2, pos_by_col, aff1, head1)
            mdl_sc = sc_f - ALPHA_MDL * (L * LN29 / n)
            polished.append((mdl_sc, sc_f, k3, mask, L, cols, pos_by_col, aff1, head1))
    polished.sort(key=lambda x: x[0], reverse=True)

    top_candidates = []
    for idx_p, (mdl_sc, sc_f, k3, mask, L, cols, pos_by_col, aff1, head1) in enumerate(polished):
        if idx_p < 2 and sc_f < -2.28:
            sc_ws, k_ws = _word_snap_escape(c_win, cols, k3, pos_by_col, aff1, head1)
            if sc_ws > sc_f + 1e-9:
                sc_f, k3 = _polish_123_key(c_win, cols, k_ws, pos_by_col, aff1, head1)
                mdl_sc = sc_f - ALPHA_MDL * (L * LN29 / n)
        top_candidates.append((mdl_sc, sc_f, k3, mask, L))
    top_candidates.sort(key=lambda x: x[0], reverse=True)
    return top_candidates

def stage_vigenere(c):
    """Solve periodic Vigenere + F-interrupters on arbitrary window length (60, 120, or full section)."""
    n = len(c)
    fpos = np.nonzero(c == 0)[0]
    if len(fpos) <= 6:
        top_cands = _solve_vig_window(c)
        mdl_sc, raw_sc, key, mask, L = top_cands[0]
        p_full = _decode_cols(c, _build_col_map(c, mask, L), key)
        return mdl_sc, raw_sc, key, mask, p_full

    w_len = min(n, 85)
    best_a, min_z = 0, len(fpos) + 1
    z_cum = np.concatenate(([0], np.cumsum(c == 0)))
    for a in range(0, n - w_len + 1):
        z = int(z_cum[a + w_len] - z_cum[a])
        if z < min_z:
            min_z = z
            best_a = a
    c_sub = c[best_a:best_a + w_len]
    if min_z > 6:
        top_cands = []
        for L in range(2, min(16, max(2, int(w_len * 0.27))) + 1):
            m0 = np.zeros(w_len, dtype=bool)
            cols0 = _build_col_map(c_sub, m0, L)
            _, U, E, tot0, back0 = _cycle_dp_screen(c_sub, cols0, L)
            pbc, af1, hd1 = _precompute_col_delta(cols0, L, w_len)
            for k0 in _extract_diverse_seeds(L, U, E, tot0, back0, per_root=3)[:4]:
                _, k1 = _climb_2col_r4(c_sub, cols0, k0, pbc, af1, hd1)
                sc_f, k2 = _quick_1col_full(c_sub, cols0, k1, pbc, af1, hd1)
                top_cands.append((sc_f - ALPHA_MDL * (L * LN29 / w_len), sc_f, k2, m0, L))
        top_cands.sort(key=lambda x: x[0], reverse=True)
    else:
        top_cands = _solve_vig_window(c_sub)

    best_full = (-1e18, -1e18, None, None, None)
    for _, _, k_sub, _, L in top_cands[:3]:
        sc_r, pl_r, mk_r, ph = stage_reuse_key(c, k_sub)
        k_aligned = np.roll(k_sub, -ph)
        for _ in range(2):
            cols_f = _build_col_map(c, mk_r, L)
            pbc, af1, hd1 = _precompute_col_delta(cols_f, L, n)
            _, k_aligned = _quick_1col_full(c, cols_f, k_aligned, pbc, af1, hd1, sweeps=2, top_k=7)
            sc_r, pl_r, mk_r, ph2 = stage_reuse_key(c, k_aligned)
            k_aligned = np.roll(k_aligned, -ph2)
        mdl_f = sc_r - ALPHA_MDL * (L * LN29 / n)
        if mdl_f > best_full[0]:
            best_full = (mdl_f, sc_r, k_aligned, mk_r, pl_r)
    return best_full

def solve(sections):
    lm.load_lm()
    t0 = time.time()
    cs = [np.array(s, dtype=np.int64) for s in sections]
    n_sec = len(cs)
    out = [None] * n_sec
    stage_tag = [""] * n_sec
    best_mdl = [-1e18] * n_sec

    # 1. Plain shift & Atbash + shift (58 candidates, requiring both absolute score and isolation over runner-up)
    for i, c in enumerate(cs):
        if len(c) == 0:
            out[i] = []
            stage_tag[i] = "empty"
            continue
        sc, sc2, p = lm.stage_shift(c)
        if sc >= GATE_SHIFT and (sc - sc2) >= 1.50:
            out[i] = [int(x) for x in p]
            stage_tag[i] = "shift"
            best_mdl[i] = sc - ALPHA_MDL * (LN29 / len(c))

    # 2. Unknown-offset generic arithmetic keystreams + F-interrupter Viterbi/beam
    for i, c in enumerate(cs):
        if out[i] is not None:
            continue
        sc, pl, mk = lm.stage_stream(c, max_offset=5000)
        if sc >= GATE_STREAM and pl is not None:
            out[i] = [int(x) for x in pl[~mk]]
            stage_tag[i] = "stream"
            best_mdl[i] = sc - ALPHA_MDL * (3.4 * LN29 / len(c))

    # 3. Periodic Vigenere + F-interrupters + pooled cross-section consensus key refinement
    vig_indices = [i for i in range(n_sec) if out[i] is None]
    vig_indices.sort(key=lambda idx: (min(7, int(np.sum(cs[idx] == 0))), -len(cs[idx])))

    discovered_keys = []

    def _apply_shared_key(key_cand):
        # Find all non-shift sections compatible with key_cand
        matched = []
        for idx in range(n_sec):
            if stage_tag[idx] in ("shift", "empty"):
                continue
            sc_r, _, _, _ = stage_reuse_key(cs[idx], key_cand)
            if sc_r >= GATE_REUSE:
                matched.append(idx)
        if len(matched) >= 2:
            # Jointly refine consensus key across all sections sharing it (defeats single-window typos/overfits!)
            k_cons = _pooled_consensus_polish([cs[m] for m in matched], key_cand)
            tot_m_len = sum(len(cs[m]) for m in matched)
            for m in matched:
                sc_r, pl_r, mk_r, _ = stage_reuse_key(cs[m], k_cons)
                # Shared across tot_m_len runes -> amortized MDL per rune is L * ln(29) / tot_m_len!
                mdl_cons = sc_r - ALPHA_MDL * (len(k_cons) * LN29 / tot_m_len)
                if mdl_cons > best_mdl[m] - 0.15:
                    out[m] = [int(x) for x in pl_r[~mk_r]]
                    stage_tag[m] = "vig_consensus"
                    best_mdl[m] = max(best_mdl[m], mdl_cons)
            return k_cons
        return key_cand

    for i in vig_indices:
        for idx_k, k_prev in enumerate(list(discovered_keys)):
            sc_r, _, _, _ = stage_reuse_key(cs[i], k_prev)
            if sc_r >= GATE_REUSE:
                discovered_keys[idx_k] = _apply_shared_key(k_prev)
        if stage_tag[i] == "vig_consensus" and best_mdl[i] >= -3.10:
            continue
        if time.time() - t0 > 850:
            break
        mdl_sc, raw_sc, key, mask, p_full = stage_vigenere(cs[i])
        if key is not None and raw_sc >= GATE_VIG_RAW and mdl_sc > best_mdl[i]:
            out[i] = [int(x) for x in p_full[~mask]]
            stage_tag[i] = "vig"
            best_mdl[i] = mdl_sc
            k_refined = _apply_shared_key(key)
            discovered_keys.append(k_refined)

    return out
