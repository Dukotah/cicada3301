"""C23 Tier-C (V-DELETE): Co-Resident FP16 (roberta-large + gpt2-xl) <-> C++17 Subsequence WFST Ping-Pong Engine."""
import json, math, os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
JUDGE_DIR = os.path.join(os.path.dirname(HERE), "neural_judge")
for p in (HERE, JUDGE_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

import c23_heavy_judge as HJ  # noqa: E402
import tierc_island_helper as TIH  # noqa: E402
import tierc_mlm_proposer as TMP  # noqa: E402

DIGRAPH_SPLIT = {2: (16, 8), 12: (18, 3), 21: (9, 6), 22: (3, 18), 25: (24, 18), 27: (10, 24), 28: (18, 24)}


class SubseqKeyReconstructor:
    """Fast GP-29 Subsequence Key-Lexicon Viterbi Reconstructor across deletion holes + _strict clash skips."""

    def __init__(self, homo_data: dict, max_words: int = 48000):
        # Build compact array-based GP-29 trie
        self.children: list[dict[int, int]] = [{}]
        self.term_word: list[tuple[str, float] | None] = [None]
        self.max_sub_lp: list[float] = [-30.0]

        tot = sum(sum(f[1] for f in e["forms"]) for e in homo_data["gp_words"]) + 1.0
        for e in homo_data["gp_words"][:max_words]:
            rseq = e["runes"]
            forms = e.get("forms", [])
            if not rseq or not forms or len(rseq) > 18:
                continue
            surf = forms[0][0]
            cnt = max(1, sum(x[1] for x in forms))
            lu = math.log(cnt / tot)
            if len(rseq) == 1 and rseq[0] not in (24, 10, 3):
                lu -= 4.8
            u = 0
            if lu > self.max_sub_lp[0]:
                self.max_sub_lp[0] = lu
            for r in rseq:
                nxt = self.children[u].get(r)
                if nxt is None:
                    nxt = len(self.children)
                    self.children[u][r] = nxt
                    self.children.append({})
                    self.term_word.append(None)
                    self.max_sub_lp.append(lu)
                else:
                    if lu > self.max_sub_lp[nxt]:
                        self.max_sub_lp[nxt] = lu
                u = nxt
            prev_tw = self.term_word[u]
            if prev_tw is None or lu > prev_tw[1]:
                self.term_word[u] = (surf, lu)

    def reconstruct_window(
        self,
        C: list[int],
        P_surv: list[int],
        G_arr: list[int],
        P_del1: list[int],
        t0: int,
        t1: int,
        foc_s: int,
        foc_e: int,
    ) -> tuple[str, str, str, str, float]:
        """Reconstructs unbroken English key words K_full on [t0, t1) given surviving P_surv and hole counts G_arr."""
        children = self.children
        term_word = self.term_word
        BEAM = 24

        # State: (trie_node, score, words_tuple, spans_tuple, cur_word_start_t)
        beam: list[tuple[int, float, tuple[str, ...], tuple[tuple[int, int], ...], int]] = [(0, 0.0, (), (), t0)]

        def step_one_raw(states, r_sym: int, t_cur: int, is_edge: bool):
            out_map: dict[int, tuple[int, float, tuple[str, ...], tuple[tuple[int, int], ...], int]] = {}
            for u, sc, ws, sps, wst in states:
                nxt = children[u].get(r_sym)
                if nxt is not None:
                    prev = out_map.get(nxt)
                    if prev is None or sc > prev[1]:
                        out_map[nxt] = (nxt, sc, ws, sps, wst)
                    tw = term_word[nxt]
                    if tw is not None:
                        w_sc = sc + tw[1]
                        prev0 = out_map.get(0)
                        if prev0 is None or w_sc > prev0[1]:
                            out_map[0] = (0, w_sc, ws + (tw[0],), sps + ((wst, t_cur + 1),), t_cur + 1)
                elif u == 0:
                    # 1-rune OOV fallback at root
                    oov_sc = sc - (1.8 if is_edge else 5.0)
                    tok = HJ.GP_TOKENS[r_sym].lower()
                    prev0 = out_map.get(0)
                    if prev0 is None or oov_sc > prev0[1]:
                        out_map[0] = (0, oov_sc, ws + (tok,), sps + ((t_cur, t_cur + 1),), t_cur + 1)
                # Cross-word GP digraph fusion: word1 ends with r_a and word2 begins with r_b!
                if u > 0 and r_sym in DIGRAPH_SPLIT:
                    ra, rb = DIGRAPH_SPLIT[r_sym]
                    na = children[u].get(ra)
                    nb = children[0].get(rb)
                    if na is not None and nb is not None and term_word[na] is not None:
                        twa = term_word[na]
                        f_sc = sc + twa[1]
                        prev_b = out_map.get(nb)
                        if prev_b is None or f_sc > prev_b[1]:
                            out_map[nb] = (nb, f_sc, ws + (twa[0],), sps + ((wst, t_cur + 1),), t_cur)
            res = list(out_map.values())
            if len(res) > BEAM:
                res.sort(key=lambda x: x[1] + (self.max_sub_lp[x[0]] if x[0] > 0 else 0.0), reverse=True)
                res = res[:BEAM]
            return res

        def step_wildcard_hole(states, forb1: int, forb2: int, t_cur: int):
            out_map: dict[int, tuple[int, float, tuple[str, ...], tuple[tuple[int, int], ...], int]] = {}
            for u, sc, ws, sps, wst in states:
                sc_h = sc - 1.95  # neutral per-hole entropy debit so extra deletions gain 0 free score!
                for r_sym, nxt in children[u].items():
                    if r_sym == forb1 or r_sym == forb2:
                        continue
                    if self.max_sub_lp[nxt] < -12.2:
                        continue
                    prev = out_map.get(nxt)
                    if prev is None or sc_h > prev[1]:
                        out_map[nxt] = (nxt, sc_h, ws, sps, wst)
                    tw = term_word[nxt]
                    if tw is not None:
                        w_sc = sc_h + tw[1]
                        prev0 = out_map.get(0)
                        if prev0 is None or w_sc > prev0[1]:
                            out_map[0] = (0, w_sc, ws + (tw[0],), sps + ((wst, t_cur),), t_cur)
            res = list(out_map.values())
            if len(res) > BEAM:
                res.sort(key=lambda x: x[1] + (self.max_sub_lp[x[0]] if x[0] > 0 else 0.0), reverse=True)
                res = res[:BEAM]
            return res

        for t in range(t0, t1):
            ct = C[t]
            pt = P_surv[t]
            k_acc = (ct - pt) % 29
            g = 0 if t == t0 else G_arr[t]
            is_edge = (t < t0 + 4) or (t >= t1 - 4)

            if g == 0:
                if t > t0 and ct == C[t - 1]:
                    return "", "", "", "", -1e9
                b_direct = step_one_raw(beam, k_acc, t, is_edge)
                if t > t0:
                    k_bad = (C[t - 1] - pt) % 29
                    b_mid = step_one_raw(beam, k_bad, t, is_edge)
                    b_skip = step_one_raw(b_mid, k_acc, t, is_edge) if b_mid else []
                    merged = {x[0]: x for x in b_direct}
                    for x in b_skip:
                        if x[0] not in merged or x[1] > merged[x[0]][1]:
                            merged[x[0]] = x
                    beam = sorted(merged.values(), key=lambda x: x[1], reverse=True)[:BEAM]
                else:
                    beam = b_direct
            elif g == 1 and P_del1[t] >= 0:
                pd = P_del1[t]
                forb_prev = ((C[t - 1] - pd) % 29) if t > t0 else -1
                forb_curr = (ct - pd) % 29
                b_hole = step_wildcard_hole(beam, forb_prev, forb_curr, t)
                beam = step_one_raw(b_hole, k_acc, t, is_edge) if b_hole else step_one_raw(beam, k_acc, t, is_edge)
            else:
                cur_w = beam
                for _ in range(min(g, 3)):
                    nh = step_wildcard_hole(cur_w, -1, -1, t)
                    if nh:
                        cur_w = nh
                beam = step_one_raw(cur_w, k_acc, t, is_edge)
            if not beam:
                return "", "", "", "", -1e9

        # Pick best end state (credit partial right-edge prefix using max_sub_lp * 0.55)
        best_st = max(beam, key=lambda x: x[1] + (0.55 * self.max_sub_lp[x[0]] if x[0] > 0 else 0.0))
        u_end, sc_end, ws, sps, _ = best_st
        final_sc = sc_end + (0.55 * self.max_sub_lp[u_end] if u_end > 0 else 0.0)
        if not ws:
            return "", "", "", "", final_sc

        w_lo, w_hi = len(ws), 0
        for wi, (s_a, s_b) in enumerate(sps):
            if s_b > foc_s and s_a < foc_e:
                w_lo = min(w_lo, wi)
                w_hi = max(w_hi, wi + 1)
        if w_lo >= w_hi:
            w_lo = min(len(ws) - 1, max(0, len(ws) // 2))
            w_hi = w_lo + 1
        return (
            " ".join(ws),
            " ".join(ws[:w_lo]),
            " ".join(ws[w_lo:w_hi]),
            " ".join(ws[w_hi:]),
            final_sc,
        )


def build_wid_and_rune_surfaces(homo_data: dict) -> tuple[dict[tuple[int, ...], list[str]], dict[str, tuple[int, ...]]]:
    r2s: dict[tuple[int, ...], list[str]] = {}
    s2r: dict[str, tuple[int, ...]] = {}
    for entry in homo_data["gp_words"]:
        r_tup = tuple(entry["runes"])
        forms = [f[0] for f in entry.get("forms", []) if f and f[0]]
        if forms:
            r2s[r_tup] = forms[:3]
            for fm in forms[:2]:
                s2r.setdefault(fm, r_tup)
    return r2s, s2r


def extract_internal_gaps_and_pdel(full_runes: list[int], mask_bits: int, plen: int) -> tuple[list[int], list[int]]:
    """From full word runes and surviving bitmask, returns (g_int[0..plen-1], p_del1[0..plen-1])."""
    if not full_runes or mask_bits <= 0:
        return [0] * plen, [-1] * plen
    g_int = []
    p_del1 = []
    cur_g = 0
    last_del = -1
    for pos, r in enumerate(full_runes):
        if mask_bits & (1 << pos):
            g_int.append(min(4, cur_g))
            p_del1.append(last_del if cur_g == 1 else -1)
            cur_g = 0
            last_del = -1
        else:
            cur_g += 1
            last_del = r
    while len(g_int) < plen:
        g_int.append(0)
        p_del1.append(-1)
    return g_int[:plen], p_del1[:plen]


def adjudicate_subseq_round(
    lat: dict,
    judge: HJ.HeavyDualStreamJudge,
    krec: SubseqKeyReconstructor,
    r2s: dict[tuple[int, ...], list[str]],
    bridge_table: list[tuple[int, str, tuple[int, ...], float]],
    proposer: TMP.MaskedSubseqProposer | None = None,
) -> dict:
    """Runs 2 bidirectional Dual-Stream (gpt2-xl + roberta-large) full-sentence sweeps on a C++ Subsequence Lattice."""
    t0_wall = time.time()
    C = list(lat["C"])
    T = len(C)
    slots = lat["slots"]
    M = len(slots)

    bwid_to_info: dict[int, tuple[str, tuple[int, ...]]] = {}
    for bwid, bsurf, brunes, _ in bridge_table:
        bwid_to_info[bwid] = (bsurf, brunes)

    # Current state per slot
    chosen_ai = [int(sl["chosen_idx"]) for sl in slots]
    cur_surf: list[str] = []
    cur_br_surf: list[str] = []
    cur_br_wid: list[int] = []
    cur_br_runes: list[tuple[int, ...]] = []

    for m, sl in enumerate(slots):
        alt = sl["alts"][chosen_ai[m]]
        surfs = r2s.get(tuple(alt["full"])) or ["".join(HJ.GP_TOKENS[x].lower() for x in alt["full"])]
        cur_surf.append(surfs[0])
        bw = int(alt["bwid"])
        if bw >= 0 and bw in bwid_to_info and int(alt["blen"]) > 0:
            bs, br = bwid_to_info[bw]
            cur_br_surf.append(bs)
            cur_br_wid.append(bw)
            cur_br_runes.append(br)
        else:
            cur_br_surf.append("")
            cur_br_wid.append(-1)
            cur_br_runes.append(())

    P_surv = list(lat["survivor_P"])
    G_arr = [0] * T
    P_del1 = [-1] * T

    def sync_global_arrays():
        for m, sl in enumerate(slots):
            alt = sl["alts"][chosen_ai[m]]
            s0, Lp = sl["start"], sl["len"]
            for j in range(Lp):
                P_surv[s0 + j] = alt["surv"][j]
            g_int, pd_int = extract_internal_gaps_and_pdel(alt["full"], int(alt["mask"]), Lp)
            if m == 0:
                G_arr[0] = g_int[0]
                P_del1[0] = pd_int[0]
            else:
                prev_alt = slots[m - 1]["alts"][chosen_ai[m - 1]]
                br_r = cur_br_runes[m]
                gb = min(4, int(prev_alt["gt"]) + len(br_r) + int(alt["gh"]))
                G_arr[s0] = gb
                pd = -1
                if gb == 1:
                    if int(prev_alt["gt"]) == 1 and prev_alt["full"]:
                        pd = prev_alt["full"][-1]
                    elif len(br_r) == 1:
                        pd = br_r[0]
                    elif int(alt["gh"]) == 1:
                        pd = pd_int[0]
                P_del1[s0] = pd
            for j in range(1, Lp):
                G_arr[s0 + j] = g_int[j]
                P_del1[s0 + j] = pd_int[j]

    sync_global_arrays()

    def render_p_window(m_idx: int, win_lo: int, win_hi: int, cand_surf: str, cand_br: str) -> tuple[str, str, str, str]:
        lp, mp, rp = [], [], []
        for idx in range(win_lo, win_hi):
            w = cand_surf if idx == m_idx else cur_surf[idx]
            br = cand_br if idx == m_idx else cur_br_surf[idx]
            ss = slots[idx]["ss"] == 1
            per = slots[idx]["per"] == 1
            if br:
                tok1 = br.capitalize() if ss else br
                tok2 = w + ("." if per else "")
                piece = f"{tok1} {tok2}"
            else:
                tok = w.capitalize() if ss else w
                if per:
                    tok += "."
                piece = tok
            if idx < m_idx:
                lp.append(piece)
            elif idx == m_idx:
                mp.append(piece)
            else:
                rp.append(piece)
        l_s, m_s, r_s = " ".join(lp), " ".join(mp), " ".join(rp)
        full_s = " ".join(x for x in (l_s, m_s, r_s) if x)
        return full_s, l_s, m_s, r_s

    slot_neural_bonuses: list[list[tuple[int, tuple[int, ...], int, int, float]]] = [[] for _ in range(M)]
    slot_flips = TIH.adjudicate_multiword_islands(
        lat, slots, chosen_ai, cur_surf, cur_br_surf, P_surv, G_arr, P_del1, sync_global_arrays, judge, krec, r2s, HJ.GP_TOKENS
    )

    for sweep in range(2):
        if proposer is not None:
            proposer.inject_proposals(C, slots, cur_surf, cur_br_surf, P_surv, judge, top_k_toks=80, max_inject_per_slot=3)
        order = range(M) if sweep == 0 else range(M - 1, -1, -1)
        for phase in range(3):
            target_slots = [m for m in order if (m % 3 == phase)]
            slot_jobs = []
            all_p_full, all_p_trip = [], []
            all_k_full, all_k_trip = [], []

            for m in target_slots:
                sl = slots[m]
                alts = sl["alts"]
                cur_a = alts[chosen_ai[m]]
                top_post = float(alts[0]["post"])
                top_surfs = r2s.get(tuple(cur_a["full"])) or [""]
                need_check = (top_post < 0.955) or (len(alts) > 1 and float(alts[1]["post"]) > 0.03) or (len(top_surfs) > 1)
                if not need_check:
                    continue

                s0, Lp = sl["start"], sl["len"]
                win_lo, win_hi = max(0, m - 10), min(M, m + 11)
                kt0, kt1 = max(0, s0 - 14), min(T, s0 + Lp + 15)

                cand_specs = []
                seen_keys = set()
                must_have_hole = (m >= 1 and s0 >= 1 and C[s0] == C[s0 - 1])
                prev_gt = int(slots[m - 1]["alts"][chosen_ai[m - 1]]["gt"]) if m >= 1 else 0

                # Always include top-10 WFST alts PLUS any RoBERTa-<mask> injected alts (wid == 999999999)
                alt_iter = [(ai, alts[ai]) for ai in range(len(alts)) if ai < 10 or ai == chosen_ai[m] or int(alts[ai]["wid"]) == 999999999]
                for ai, a in alt_iter:
                    if ai > 0 and int(a["wid"]) != 999999999 and float(a["post"]) < 0.002 and ai != chosen_ai[m]:
                        continue
                    f_tup = tuple(a["full"])
                    surfs = (r2s.get(f_tup) or ["".join(HJ.GP_TOKENS[x].lower() for x in f_tup)])[:2]
                    wfst_lp = math.log(max(float(a["post"]), 1e-4))

                    # Option 1: C++ chosen bridge (or empty bridge)
                    bw0 = int(a["bwid"]) if int(a["blen"]) > 0 else -1
                    br_opts = [(-1, "", (), 0.0)]
                    if bw0 >= 0 and bw0 in bwid_to_info:
                        bs0, br0 = bwid_to_info[bw0]
                        br_opts.append((bw0, bs0, br0, -0.35))
                    # If printed doublet across word boundary and prev_gt + gh == 0, test top vanished bridge words!
                    if m >= 1 and must_have_hole and (prev_gt + int(a["gh"]) == 0):
                        for bwid, bsurf, brunes, bprior in bridge_table[:5]:
                            br_opts.append((bwid, bsurf, brunes, bprior * 0.55))

                    for sf in surfs:
                        for bwid, bsurf, brunes, b_adj in br_opts:
                            if m == 0 and bwid >= 0:
                                continue
                            if must_have_hole and (prev_gt + len(brunes) + int(a["gh"]) == 0):
                                continue
                            ck = (ai, sf, bwid)
                            if ck in seen_keys:
                                continue
                            seen_keys.add(ck)
                            cand_specs.append((ai, sf, bwid, bsurf, brunes, wfst_lp + b_adj))
                            if len(cand_specs) >= 14:
                                break
                        if len(cand_specs) >= 14:
                            break
                    if len(cand_specs) >= 14:
                        break

                if len(cand_specs) <= 1:
                    continue

                base_idx = len(all_p_full)
                k_seg_scores = []
                saved_ps = P_surv[s0 : s0 + Lp]
                saved_g = G_arr[s0 : min(T, s0 + Lp + 1)]
                saved_pd = P_del1[s0 : min(T, s0 + Lp + 1)]

                for ai, sf, bwid, bsurf, brunes, _ in cand_specs:
                    a = alts[ai]
                    p_f, p_l, p_m, p_r = render_p_window(m, win_lo, win_hi, sf, bsurf)
                    all_p_full.append(p_f)
                    all_p_trip.append((p_l, p_m, p_r))

                    # Temporarily patch P_surv, G_arr, P_del1 around slot m for exact K_full reconstruction
                    for j in range(Lp):
                        P_surv[s0 + j] = a["surv"][j]
                    g_int, pd_int = extract_internal_gaps_and_pdel(a["full"], int(a["mask"]), Lp)
                    if m == 0:
                        G_arr[0], P_del1[0] = g_int[0], pd_int[0]
                    else:
                        gb = min(4, prev_gt + len(brunes) + int(a["gh"]))
                        G_arr[s0] = gb
                        pd = -1
                        if gb == 1:
                            pa = slots[m - 1]["alts"][chosen_ai[m - 1]]
                            if prev_gt == 1 and pa["full"]:
                                pd = pa["full"][-1]
                            elif len(brunes) == 1:
                                pd = brunes[0]
                            elif int(a["gh"]) == 1:
                                pd = pd_int[0]
                        P_del1[s0] = pd
                    for j in range(1, Lp):
                        G_arr[s0 + j], P_del1[s0 + j] = g_int[j], pd_int[j]
                    if m + 1 < M and s0 + Lp < T:
                        na = slots[m + 1]["alts"][chosen_ai[m + 1]]
                        nbr = cur_br_runes[m + 1]
                        gb_n = min(4, int(a["gt"]) + len(nbr) + int(na["gh"]))
                        G_arr[s0 + Lp] = gb_n

                    kf, kl, km, kr, ksc = krec.reconstruct_window(C, P_surv, G_arr, P_del1, kt0, kt1, s0, s0 + Lp)
                    all_k_full.append(kf)
                    all_k_trip.append((kl, km, kr))
                    k_seg_scores.append(ksc)

                P_surv[s0 : s0 + Lp] = saved_ps
                G_arr[s0 : min(T, s0 + Lp + 1)] = saved_g
                P_del1[s0 : min(T, s0 + Lp + 1)] = saved_pd
                slot_jobs.append((m, base_idx, len(cand_specs), cand_specs, k_seg_scores))

            if not slot_jobs:
                continue

            # Batched FP16 Dual-Stream GPU scoring across all non-overlapping slots in this wave!
            c_p_all = judge.score_causal(all_p_full, batch_size=64)
            m_p_all = judge.score_masked_spans(all_p_trip, batch_size=96)
            c_k_all = judge.score_causal(all_k_full, batch_size=64)
            m_k_all = judge.score_masked_spans(all_k_trip, batch_size=96)

            for m, b0, n_c, cand_specs, k_seg_scores in slot_jobs:
                sl = slots[m]
                alts = sl["alts"]
                best_i = 0
                best_sc = -1e30
                neural_only_scores = []

                for i in range(n_c):
                    _, _, _, _, _, wfst_lp = cand_specs[i]
                    n_sc = (
                        0.26 * c_p_all[b0 + i]
                        + 0.23 * m_p_all[b0 + i]
                        + 0.20 * c_k_all[b0 + i]
                        + 0.14 * m_k_all[b0 + i]
                        + 0.12 * k_seg_scores[i]
                    )
                    neural_only_scores.append(n_sc)
                    tot = n_sc + 1.15 * wfst_lp
                    if tot > best_sc:
                        best_sc = tot
                        best_i = i

                ai_win, sf_win, bwid_win, bsurf_win, brunes_win, _ = cand_specs[best_i]
                if ai_win != chosen_ai[m] or sf_win != cur_surf[m] or bwid_win != cur_br_wid[m]:
                    if ai_win != chosen_ai[m]:
                        slot_flips += 1
                    chosen_ai[m] = ai_win
                    cur_surf[m] = sf_win
                    cur_br_wid[m] = bwid_win
                    cur_br_surf[m] = bsurf_win
                    cur_br_runes[m] = brunes_win

                if sweep == 1:
                    mx_n = max(neural_only_scores)
                    best_by_alt: dict[tuple[int, tuple[int, ...], int], tuple[int, float]] = {}
                    for i, (ai, _, bwid, _, _, _) in enumerate(cand_specs):
                        a = alts[ai]
                        wid, msk = int(a["wid"]), int(a["mask"])
                        if wid < 0:
                            continue
                        ftup = tuple(a["full"]) if wid == 999999999 else ()
                        rel = max(-5.5, 0.38 * (neural_only_scores[i] - mx_n))
                        key = (wid, ftup, msk)
                        if key not in best_by_alt or rel > best_by_alt[key][1]:
                            best_by_alt[key] = (bwid, rel)
                    slot_neural_bonuses[m] = [
                        (wid, ftup, msk, bw if bw >= 0 else 4294967295, bon) for (wid, ftup, msk), (bw, bon) in best_by_alt.items()
                    ]

            sync_global_arrays()

    # Format full restored English plaintext P_full
    restored_words = []
    for m, sl in enumerate(slots):
        br = cur_br_surf[m]
        w = cur_surf[m]
        if br:
            restored_words.append((br.capitalize() if sl["ss"] == 1 else br))
            restored_words.append(w + ("." if sl["per"] == 1 else ""))
        else:
            tok = w.capitalize() if sl["ss"] == 1 else w
            if sl["per"] == 1:
                tok += "."
            restored_words.append(tok)

    # Reconstruct full key text K_full in 120-rune segments
    k_chunks = []
    for t_s in range(0, T, 120):
        t_e = min(T, t_s + 120)
        kf, _, _, _, _ = krec.reconstruct_window(C, P_surv, G_arr, P_del1, t_s, t_e, t_s, t_e)
        if kf:
            k_chunks.append(kf)

    return {
        "survivor_P": P_surv,
        "restored_P_full_text": " ".join(restored_words),
        "restored_K_full_text": " ".join(k_chunks),
        "slot_flips": slot_flips,
        "slot_neural_bonuses": slot_neural_bonuses,
        "elapsed_sec": round(time.time() - t0_wall, 2),
    }


def write_ext_prior_file(path: str, accumulated_bonuses: dict[tuple[int, tuple[int, ...], int], tuple[int, float]]):
    with open(path, "w", encoding="utf-8") as f:
        f.write(f"{len(accumulated_bonuses)}\n")
        for (m, wid, ftup, msk), (bwid, bon) in sorted(accumulated_bonuses.items()):
            if wid == 999999999 and ftup:
                r_str = " ".join(map(str, ftup))
                f.write(f"{m} 999999999 {len(ftup)} {r_str} {msk} {bwid} {bon:.4f}\n")
            else:
                f.write(f"{m} {wid} {msk} {bwid} {bon:.4f}\n")


def solve_tierc_pingpong(
    tag: str, cipher_text: str, work_dir: str, extra_lex_path: str,
    judge: HJ.HeavyDualStreamJudge | None, krec: SubseqKeyReconstructor,
    r2s: dict[tuple[int, ...], list[str]], bridge_table: list[tuple[int, str, tuple[int, ...], float]],
    engine_exe: str, wfst_model_path: str,
    pingpong_rounds: int = 2, cpp_rounds: int = 10, proposer: TMP.MaskedSubseqProposer | None = None,
) -> dict:
    """Runs R rounds of C++17 Subsequence Turbo WFST <-> 8GB GDDR6 Dual-Stream LLM Ping-Pong."""
    os.makedirs(work_dir, exist_ok=True)
    cip_p = os.path.join(work_dir, f"{tag}_cipher.txt")
    open(cip_p, "w", encoding="utf-8").write(cipher_text)

    acc_bonuses: dict[tuple[int, tuple[int, ...], int], tuple[int, float]] = {}
    prior_p = "NONE"
    round_history = []
    final_res = None

    for pr in range(pingpong_rounds):
        surv_p = os.path.join(work_dir, f"{tag}_r{pr}_surv.txt")
        lat_p = os.path.join(work_dir, f"{tag}_r{pr}_lat.json")
        n_cpp = cpp_rounds if pr == 0 else max(6, cpp_rounds - 2)

        cmd = [engine_exe, wfst_model_path, cip_p, surv_p, lat_p, "--extra-lex", extra_lex_path, "--rounds", str(n_cpp)]
        if prior_p != "NONE":
            cmd.extend(["--ext-prior", prior_p])
        if not (os.path.isfile(lat_p) and os.path.getsize(lat_p) > 50000):
            subprocess.run(cmd, check=True)

        lat = json.load(open(lat_p, "r", encoding="utf-8"))
        if judge is None:
            judge = HJ.HeavyDualStreamJudge("roberta-large", "gpt2-xl")
        adj = adjudicate_subseq_round(lat, judge, krec, r2s, bridge_table, proposer=proposer)

        round_history.append({
            "pingpong_round": pr,
            "cpp_survivor_P": lat["survivor_P"],
            "gpu_survivor_P": adj["survivor_P"],
            "cpp_sec": round(float(lat["elapsed_sec"]), 2),
            "gpu_sec": adj["elapsed_sec"],
            "cpp_polish_flips": lat["polish_flips"],
            "gpu_slot_flips": adj["slot_flips"],
        })
        final_res = adj

        if pr + 1 < pingpong_rounds:
            # Damped accumulation of neural slot+mask log-priors for next C++ WFST round
            new_acc: dict[tuple[int, int, int], tuple[int, float]] = {}
            for k, (bw, old_b) in acc_bonuses.items():
                new_acc[k] = (bw, 0.45 * old_b)
            for m, entries in enumerate(adj["slot_neural_bonuses"]):
                for wid, ftup, msk, bwid, bon in entries:
                    key = (m, wid, ftup, msk)
                    prev_b = new_acc.get(key, (bwid, 0.0))[1]
                    shifted = bon + 1.85
                    new_acc[key] = (bwid, max(-4.0, min(4.5, prev_b + 0.70 * shifted)))
            acc_bonuses = new_acc
            prior_p = os.path.join(work_dir, f"{tag}_prior_next_r{pr+1}.txt")
            write_ext_prior_file(prior_p, acc_bonuses)

    assert final_res is not None
    return {
        "tag": tag,
        "final_survivor_P": final_res["survivor_P"],
        "restored_P_full_text": final_res["restored_P_full_text"],
        "restored_K_full_text": final_res["restored_K_full_text"],
        "round_history": round_history,
    }
