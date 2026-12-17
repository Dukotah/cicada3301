"""Multi-word disagreement island adjudicator for Tier-C Subsequence WFST trajectories ({Pol, Cons, Fwd2, Rev2})."""
import math


def adjudicate_multiword_islands(
    lat: dict,
    slots: list[dict],
    chosen_ai: list[int],
    cur_surf: list[str],
    cur_br_surf: list[str],
    P_surv: list[int],
    G_arr: list[int],
    P_del1: list[int],
    sync_fn,
    judge,
    krec,
    r2s: dict[tuple[int, ...], list[str]],
    gp_tokens: list[str],
) -> int:
    """Adjudicates contiguous 1..5-slot disagreement islands across {survivor_P, P_cons, P_fwd2, P_rev2}."""
    C = list(lat["C"])
    T, M = len(C), len(slots)
    trajs = [lat["survivor_P"]]
    for k in ("P_cons", "P_fwd2", "P_rev2"):
        if k in lat and len(lat[k]) == T:
            trajs.append(lat[k])
    if len(trajs) <= 1:
        return 0

    def match_slot_alt(m: int, target_surv: list[int]) -> tuple[int, str]:
        alts = slots[m]["alts"]
        for ai, a in enumerate(alts):
            if a["surv"] == target_surv:
                sf = (r2s.get(tuple(a["full"])) or ["".join(gp_tokens[x].lower() for x in a["full"])])[0]
                return ai, sf
        sf = (r2s.get(tuple(target_surv)) or ["".join(gp_tokens[x].lower() for x in target_surv)])[0]
        return -1, sf

    islands = []
    m_idx = 0
    while m_idx < M:
        sl = slots[m_idx]
        s0, L0 = sl["start"], sl["len"]
        base_s = P_surv[s0 : s0 + L0]
        if all(tr[s0 : s0 + L0] == base_s for tr in trajs[1:]):
            m_idx += 1
            continue
        m_lo, m_hi = m_idx, m_idx
        while m_hi + 1 < M and m_hi - m_lo < 5:
            sn = slots[m_hi + 1]
            sn0, Ln = sn["start"], sn["len"]
            bsn = P_surv[sn0 : sn0 + Ln]
            if all(tr[sn0 : sn0 + Ln] == bsn for tr in trajs[1:]):
                break
            m_hi += 1
        sp_s = slots[m_lo]["start"]
        sp_e = slots[m_hi]["start"] + slots[m_hi]["len"]
        uniq_spans = []
        for tr in trajs:
            sp = list(tr[sp_s:sp_e])
            if sp not in uniq_spans:
                uniq_spans.append(sp)
        if len(uniq_spans) > 1:
            islands.append((m_lo, m_hi, sp_s, sp_e, uniq_spans))
        m_idx = m_hi + 1

    if not islands:
        return 0

    all_pf, all_pt, all_kf, all_kt = [], [], [], []
    isl_jobs = []

    for m_lo, m_hi, sp_s, sp_e, uniq_spans in islands:
        win_lo, win_hi = max(0, m_lo - 12), min(M, m_hi + 13)
        kt0, kt1 = max(0, sp_s - 18), min(T, sp_e + 18)
        b0 = len(all_pf)
        cand_meta = []
        saved_ps = P_surv[sp_s:sp_e]

        for sp in uniq_spans:
            ais, surfs = [], []
            wfst_sum = 0.0
            off = 0
            for m in range(m_lo, m_hi + 1):
                Lp = slots[m]["len"]
                sub = sp[off : off + Lp]
                off += Lp
                ai, sf = match_slot_alt(m, sub)
                ais.append(ai)
                surfs.append(sf)
                p_val = float(slots[m]["alts"][ai]["post"]) if ai >= 0 else 0.02
                wfst_sum += math.log(max(p_val, 1e-3))

            lp, mp, rp = [], [], []
            for idx in range(win_lo, win_hi):
                w = surfs[idx - m_lo] if (m_lo <= idx <= m_hi) else cur_surf[idx]
                br = "" if (m_lo <= idx <= m_hi and ais[idx - m_lo] < 0) else cur_br_surf[idx]
                ss, per = (slots[idx]["ss"] == 1), (slots[idx]["per"] == 1)
                piece = f"{br.capitalize() if ss else br} {w}{'.' if per else ''}" if br else f"{w.capitalize() if ss else w}{'.' if per else ''}"
                if idx < m_lo:
                    lp.append(piece)
                elif idx <= m_hi:
                    mp.append(piece)
                else:
                    rp.append(piece)
            l_s, m_s, r_s = " ".join(lp), " ".join(mp), " ".join(rp)
            all_pf.append(" ".join(x for x in (l_s, m_s, r_s) if x))
            all_pt.append((l_s, m_s, r_s))

            P_surv[sp_s:sp_e] = sp
            kf, kl, km, kr, ksc = krec.reconstruct_window(C, P_surv, G_arr, P_del1, kt0, kt1, sp_s, sp_e)
            all_kf.append(kf)
            all_kt.append((kl, km, kr))
            cand_meta.append((ais, surfs, wfst_sum, ksc))

        P_surv[sp_s:sp_e] = saved_ps
        isl_jobs.append((m_lo, m_hi, b0, len(cand_meta), cand_meta))

    cp_a = judge.score_causal(all_pf, batch_size=64)
    mp_a = judge.score_masked_spans(all_pt, batch_size=96)
    ck_a = judge.score_causal(all_kf, batch_size=64)
    mk_a = judge.score_masked_spans(all_kt, batch_size=96)

    isl_flips = 0
    for m_lo, m_hi, b0, nc, cand_meta in isl_jobs:
        best_i, best_v = 0, -1e30
        for i, (ais, surfs, wfst_sum, ksc) in enumerate(cand_meta):
            if any(a < 0 for a in ais):
                continue
            v = (
                0.26 * cp_a[b0 + i]
                + 0.24 * mp_a[b0 + i]
                + 0.22 * ck_a[b0 + i]
                + 0.15 * mk_a[b0 + i]
                + 0.12 * ksc
                + 0.95 * wfst_sum
            )
            if v > best_v:
                best_v, best_i = v, i
        if best_i > 0:
            ais, surfs, _, _ = cand_meta[best_i]
            for idx, m in enumerate(range(m_lo, m_hi + 1)):
                if ais[idx] >= 0 and ais[idx] != chosen_ai[m]:
                    chosen_ai[m] = ais[idx]
                    cur_surf[m] = surfs[idx]
                    isl_flips += 1
    if isl_flips > 0:
        sync_fn()
    return isl_flips
