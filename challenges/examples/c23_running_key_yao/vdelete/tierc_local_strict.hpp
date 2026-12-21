#pragma once
// C23 Tier-C (V-DELETE): Bidirectional Exact-_strict 7-Gram CharLM Initializer & Deleted-Rune KWfstTries Local Verifier
#include "tierc_p_subseq.hpp"

struct TopChar4 {
    struct Arc { uint8_t sym; float lp; uint32_t nxt; };
    std::vector<std::array<Arc, 4>> top4;
    void build(const CharTrieLM& lm) {
        size_t nn = lm.nodes.size();
        top4.resize(nn);
        float lpb[30]; uint32_t nsb[30];
        for (size_t u = 0; u < nn; ++u) {
            lm.expand((uint32_t)u, lpb, nsb);
            int ord[N_RUNES];
            for (int r = 0; r < N_RUNES; ++r) ord[r] = r;
            std::partial_sort(ord, ord + 4, ord + N_RUNES, [&](int a, int b) { return lpb[a] > lpb[b]; });
            for (int k = 0; k < 4; ++k) {
                int r = ord[k];
                top4[u][k] = Arc{(uint8_t)r, lpb[r], nsb[r]};
            }
        }
    }
};

// Fast Exact-_strict (0.0f clash-skip penalty in BOTH Fwd & Rev!) Bidirectional 7-gram CharLM initializer
static inline void run_vdel_bidir_char7(
    const ModelBundle& mb, const TopChar4& top_p, const TopChar4& top_k,
    const ParsedCipher& pc, bool rev, int beam_w,
    std::vector<std::array<float, N_RUNES>>& out_p_post)
{
    const int T = (int)pc.C.size();
    const CharTrieLM& lmp = rev ? mb.char_p_rev : mb.char_p_fwd;
    const CharTrieLM& lmk = rev ? mb.char_k_rev : mb.char_k_fwd;
    const float LP_KEEP = std::log(0.813f), LP_DEL = std::log(0.187f);

    std::vector<uint64_t> states((size_t)(T + 1) * beam_w, 0ULL);
    std::vector<float> alphas((size_t)(T + 1) * beam_w, NEG_INF);
    std::vector<int> counts(T + 1, 0);
    states[0] = ((uint64_t)lmp.root_ctx_child[SP_SYM] << 32) | 0ULL;
    alphas[0] = 0.0f; counts[0] = 1;

    uint32_t hcap = 1;
    while ((int)hcap < beam_w * 64) hcap <<= 1;
    const uint32_t hmask = hcap - 1;
    std::vector<uint64_t> h_key(hcap, UINT64_MAX), cand_keys;
    std::vector<uint32_t> h_idx(hcap, 0), touched;
    std::vector<float> cand_scores;
    touched.reserve(beam_w * 16); cand_keys.reserve(beam_w * 16); cand_scores.reserve(beam_w * 16);

    float step_best = NEG_INF;
    auto add_hyp = [&](uint32_t sp, uint32_t sk, float sc) {
        if (sc < step_best - 12.5f) return;
        if (touched.size() * 2 >= hcap && sc < step_best - 5.5f) return;
        if (sc > step_best) step_best = sc;
        uint64_t key = ((uint64_t)sp << 32) | sk;
        uint32_t h = (uint32_t)((key * 11400714819323198485ULL) >> 32) & hmask;
        while (true) {
            if (h_key[h] == key) { cand_scores[h_idx[h]] = logaddexp(cand_scores[h_idx[h]], sc); return; }
            if (h_key[h] == UINT64_MAX) {
                if (touched.size() + 64 >= hcap) return;
                uint32_t idx = (uint32_t)cand_keys.size();
                h_key[h] = key; h_idx[h] = idx;
                touched.push_back(h); cand_keys.push_back(key); cand_scores.push_back(sc);
                return;
            }
            h = (h + 1) & hmask;
        }
    };

    out_p_post.assign(T, {});
    for (int t = 0; t < T; ++t) out_p_post[t].fill(-12.0f);

    float lpp[30], lpk[30];
    uint32_t nsp[30], nsk[30];
    std::vector<int> ord;

    for (int s = 0; s < T; ++s) {
        int t = rev ? (T - 1 - s) : s;
        uint8_t ct = pc.C[t];
        bool has_adj = (!rev) ? (t >= 1) : (t + 1 < T);
        uint8_t c_adj = (!rev) ? (t >= 1 ? pc.C[t - 1] : 255) : (t + 1 < T ? pc.C[t + 1] : 255);
        bool is_dbl = has_adj && (ct == c_adj);
        bool emit_sp = (!rev) ? (t > 0 && pc.word_start_flag[t]) : (s > 0 && pc.word_start_flag[t + 1]);

        step_best = NEG_INF; cand_keys.clear(); cand_scores.clear();
        for (uint32_t h : touched) h_key[h] = UINT64_MAX;
        touched.clear();

        std::array<float, N_RUNES> acc{}; acc.fill(NEG_INF);
        int nw = counts[s];
        const uint64_t* st_s = &states[(size_t)s * beam_w];
        const float* al_s = &alphas[(size_t)s * beam_w];

        for (int bi = 0; bi < nw; ++bi) {
            uint32_t sp0 = (uint32_t)(st_s[bi] >> 32), sk0 = (uint32_t)(st_s[bi] & 0xFFFFFFFFULL);
            float a0 = al_s[bi];
            if (a0 < -11.5f) continue;
            if (emit_sp) { uint32_t sp_m; a0 += lmp.step(sp0, SP_SYM, sp_m); sp0 = sp_m; }

            if (!is_dbl) {
                lmp.expand(sp0, lpp, nsp);
                lmk.expand(sk0, lpk, nsk);
                float b0 = a0 + LP_KEEP;
                for (int p = 0; p < N_RUNES; ++p) {
                    int ka = (ct + N_RUNES - p) % N_RUNES;
                    float sc0 = b0 + lpp[p] + lpk[ka];
                    add_hyp(nsp[p], nsk[ka], sc0);
                    acc[p] = logaddexp(acc[p], sc0);
                    if (!rev && has_adj && sc0 >= step_best - 10.5f) {
                        int kb = (c_adj + N_RUNES - p) % N_RUNES;
                        uint32_t ska1;
                        float sc1 = b0 + lpp[p] + lpk[kb] + lmk.step(nsk[kb], ka, ska1);
                        add_hyp(nsp[p], ska1, sc1);
                        acc[p] = logaddexp(acc[p], sc1);
                    } else if (rev && t >= 1 && ct != pc.C[t - 1] && sc0 >= step_best - 10.5f) {
                        int kb = (pc.C[t - 1] + N_RUNES - p) % N_RUNES;
                        uint32_t skb1;
                        float sc1 = b0 + lpp[p] + lpk[ka] + lmk.step(nsk[ka], kb, skb1);
                        add_hyp(nsp[p], skb1, sc1);
                        acc[p] = logaddexp(acc[p], sc1);
                    }
                }
            }

            if (a0 + LP_DEL + LP_KEEP >= -13.5f) {
                float b1 = a0 + LP_DEL + LP_KEEP + 0.88f;
                const auto& tp = top_p.top4[sp0];
                const auto& tk = top_k.top4[sk0];
                for (int ip = 0; ip < 3; ++ip) {
                    uint32_t sp1 = tp[ip].nxt;
                    float sp1_lp = b1 + tp[ip].lp;
                    if (sp1_lp < step_best - 10.0f) continue;
                    lmp.expand(sp1, lpp, nsp);
                    for (int ik = 0; ik < 3; ++ik) {
                        uint32_t sk1 = tk[ik].nxt;
                        float j1 = sp1_lp + tk[ik].lp;
                        if (j1 < step_best - 8.8f) continue;
                        lmk.expand(sk1, lpk, nsk);
                        for (int p = 0; p < N_RUNES; ++p) {
                            int ka = (ct + N_RUNES - p) % N_RUNES;
                            float sc = j1 + lpp[p] + lpk[ka];
                            add_hyp(nsp[p], nsk[ka], sc);
                            if (ip == 0 && ik == 0) acc[p] = logaddexp(acc[p], sc);
                        }
                    }
                }
            }

            if (a0 + 2.0f * LP_DEL + LP_KEEP >= -14.0f) {
                uint32_t sp2 = top_p.top4[top_p.top4[sp0][0].nxt][0].nxt;
                uint32_t sk2 = top_k.top4[top_k.top4[sk0][0].nxt][0].nxt;
                float b2 = a0 + 2.0f * LP_DEL + LP_KEEP + 1.80f
                         + top_p.top4[sp0][0].lp + top_p.top4[top_p.top4[sp0][0].nxt][0].lp
                         + top_k.top4[sk0][0].lp + top_k.top4[top_k.top4[sk0][0].nxt][0].lp;
                if (b2 >= step_best - 8.2f) {
                    lmp.expand(sp2, lpp, nsp);
                    lmk.expand(sk2, lpk, nsk);
                    for (int p = 0; p < N_RUNES; ++p) {
                        int ka = (ct + N_RUNES - p) % N_RUNES;
                        add_hyp(nsp[p], nsk[ka], b2 + lpp[p] + lpk[ka]);
                    }
                }
            }
        }

        float mx = NEG_INF;
        for (int p = 0; p < N_RUNES; ++p) mx = std::max(mx, acc[p]);
        if (mx > -1e20f) {
            for (int p = 0; p < N_RUNES; ++p) out_p_post[t][p] = std::max(acc[p] - mx, -12.0f);
        }

        int nc = (int)cand_keys.size(), keep = std::min(nc, beam_w);
        ord.resize(nc);
        for (int i = 0; i < nc; ++i) ord[i] = i;
        if (nc > beam_w)
            std::nth_element(ord.begin(), ord.begin() + beam_w, ord.end(), [&](int a, int b) { return cand_scores[a] > cand_scores[b]; });
        float bmx = NEG_INF;
        for (int i = 0; i < keep; ++i) bmx = std::max(bmx, cand_scores[ord[i]]);
        for (int i = 0; i < keep; ++i) {
            states[(size_t)(s + 1) * beam_w + i] = cand_keys[ord[i]];
            alphas[(size_t)(s + 1) * beam_w + i] = cand_scores[ord[i]] - bmx;
        }
        counts[s + 1] = keep;
    }
}

// Exact local KWfstTries subsequence verifier enforcing deleted-plaintext-rune strict non-doublet invariants
static inline float score_local_exact_strict_kwfst(
    const ModelBundle& mb, const KWfstTries& ktries, const FastBigramHash& bghash, const FastTrigramHash& tghash,
    const std::vector<uint8_t>& C, int win_l, int win_r,
    const std::vector<uint8_t>& p_surv_win,
    const std::vector<uint8_t>& g_win,
    const std::vector<int8_t>& single_p_del_win)
{
    using KPair = std::pair<KStreamState, float>;
    const int K_BEAM = 36;
    const float WK_WORD = 0.78f, WK_CHAR = 0.22f;

    std::vector<KPair> beam, nxt, mid1, mid2;
    for (int sub = 0; sub < N_TAIL; ++sub) {
        beam.emplace_back(KStreamState{0, UINT32_MAX, UINT32_MAX, 0u, (uint8_t)sub, 0}, (sub == 0) ? 0.0f : -1.8f);
    }

    auto emit_eps = [&](const KStreamState& bks, float bsc, int nsub, uint32_t cwid, uint32_t old_p, std::vector<KPair>& dst) {
        KStreamState s1 = bks;
        s1.k_sub = (uint8_t)nsub; s1.k_node = 0; s1.prev2_k_wid = old_p; s1.prev_k_wid = cwid; s1.forbid_tc = 0;
        dst.emplace_back(s1, bsc);
        if (nsub == 0) {
            const auto& rn = ktries.sub[0].nodes[0];
            for (uint32_t ti = 0; ti < rn.term_count; ++ti) {
                const auto& tw = ktries.sub[0].terms[rn.term_start + ti];
                if (tw.next_tc == 0) continue;
                float bg = word_lm_delta(mb, bghash, tghash, old_p, cwid, tw.wid);
                KStreamState se = s1;
                se.k_sub = tw.next_tc; se.prev2_k_wid = cwid; se.prev_k_wid = tw.wid;
                dst.emplace_back(se, bsc + WK_WORD * (tw.log_uni + bg));
            }
        }
    };

    auto adv_raw = [&](const KStreamState& ks, float sc_in, uint8_t r_raw, bool edge_pos, std::vector<KPair>& dst) {
        uint32_t nck;
        float clp = mb.char_k_fwd.step(ks.st_k_char, r_raw, nck);
        float c_add = WK_CHAR * clp;
        auto step_sub = [&](int sid, int nid, uint32_t p2, uint32_t p1, uint8_t forb, float bs) {
            const auto& st = ktries.sub[sid];
            int nx = st.nodes[nid].child[r_raw];
            if (nx < 0) return;
            const auto& nnd = st.nodes[nx];
            float sn = bs + WK_WORD * (nnd.Z - st.nodes[nid].Z) + c_add;
            if (nnd.child_mask != 0) dst.emplace_back(KStreamState{nx, p1, p2, nck, (uint8_t)sid, forb}, sn);
            for (uint32_t ti = 0; ti < nnd.term_count; ++ti) {
                const auto& tw = st.terms[nnd.term_start + ti];
                if (forb > 0 && sid == 0 && (tw.fuse_mask & (1 << forb))) continue;
                float comp = WK_WORD * ((tw.log_uni - nnd.Z + st.nodes[0].Z) + word_lm_delta(mb, bghash, tghash, p2, p1, tw.wid));
                emit_eps(KStreamState{0, tw.wid, p1, nck, 0, 0}, sn + comp, tw.next_tc, tw.wid, p1, dst);
            }
        };
        if (ks.k_sub == 0) {
            step_sub(0, ks.k_node, ks.prev2_k_wid, ks.prev_k_wid, ks.forbid_tc, sc_in);
            if (ks.k_node == 0) {
                float so = sc_in + (edge_pos ? -0.25f : -2.35f) + clp;
                dst.emplace_back(KStreamState{0, UINT32_MAX, ks.prev_k_wid, nck, 7, 0}, so);
                emit_eps(KStreamState{0, UINT32_MAX, ks.prev_k_wid, nck, 0, 0}, so - 0.15f, 0, UINT32_MAX, ks.prev_k_wid, dst);
            }
        } else if (ks.k_sub >= 1 && ks.k_sub <= 6) {
            int tc = ks.k_sub;
            if (ks.k_node > 0) step_sub(tc, ks.k_node, ks.prev2_k_wid, ks.prev_k_wid, 0, sc_in);
            else {
                step_sub(tc, 0, ks.prev2_k_wid, ks.prev_k_wid, 0, sc_in);
                if (r_raw == TAIL_TO_RUNE[tc]) {
                    float sf = sc_in + c_add;
                    dst.emplace_back(KStreamState{0, ks.prev_k_wid, ks.prev2_k_wid, nck, 0, (uint8_t)tc}, sf);
                    const auto& rn = ktries.sub[0].nodes[0];
                    for (uint32_t ti = 0; ti < rn.term_count; ++ti) {
                        const auto& tw = ktries.sub[0].terms[rn.term_start + ti];
                        if (tw.next_tc == 0 || (tw.fuse_mask & (1 << tc))) continue;
                        float bg = word_lm_delta(mb, bghash, tghash, ks.prev2_k_wid, ks.prev_k_wid, tw.wid);
                        dst.emplace_back(KStreamState{0, tw.wid, ks.prev_k_wid, nck, tw.next_tc, 0}, sf + WK_WORD * (tw.log_uni + bg));
                    }
                }
            }
        } else {
            float so = sc_in + (edge_pos ? -0.05f : -0.20f) + clp;
            dst.emplace_back(KStreamState{0, UINT32_MAX, ks.prev2_k_wid, nck, 7, 0}, so);
            emit_eps(KStreamState{0, UINT32_MAX, ks.prev2_k_wid, nck, 0, 0}, so, 0, UINT32_MAX, ks.prev2_k_wid, dst);
        }
    };

    auto prune = [&](std::vector<KPair>& raw, std::vector<KPair>& out) {
        if (raw.empty()) { out.clear(); return; }
        float best = NEG_INF;
        for (const auto& kv : raw) best = std::max(best, kv.second);
        std::sort(raw.begin(), raw.end(), [](const KPair& a, const KPair& b) {
            if (a.first.k_sub != b.first.k_sub) return a.first.k_sub < b.first.k_sub;
            if (a.first.k_node != b.first.k_node) return a.first.k_node < b.first.k_node;
            if (a.first.prev_k_wid != b.first.prev_k_wid) return a.first.prev_k_wid < b.first.prev_k_wid;
            return a.second > b.second;
        });
        out.clear();
        for (const auto& kv : raw) {
            if (kv.second < best - 10.5f) continue;
            if (!out.empty() && out.back().first.k_sub == kv.first.k_sub
                && out.back().first.k_node == kv.first.k_node
                && out.back().first.prev_k_wid == kv.first.prev_k_wid) {
                out.back().second = logaddexp(out.back().second, kv.second);
                continue;
            }
            out.push_back(kv);
        }
        if ((int)out.size() > K_BEAM) {
            std::nth_element(out.begin(), out.begin() + K_BEAM, out.end(),
                [](const KPair& a, const KPair& b) { return a.second > b.second; });
            out.resize(K_BEAM);
        }
    };

    for (int t = win_l; t < win_r; ++t) {
        int idx = t - win_l;
        uint8_t ct = C[t];
        uint8_t pt = p_surv_win[idx];
        uint8_t k_acc = (ct + N_RUNES - pt) % N_RUNES;
        int g = (idx == 0) ? 0 : g_win[idx];
        bool edge_pos = (t < win_l + 5 || t >= win_r - 5);

        if (g == 0) {
            if (t > win_l && ct == C[t - 1]) return NEG_INF;
            nxt.clear();
            for (const auto& kv : beam) {
                adv_raw(kv.first, kv.second, k_acc, edge_pos, nxt);
                if (t > win_l) {
                    uint8_t k_bad = (C[t - 1] + N_RUNES - pt) % N_RUNES;
                    mid1.clear();
                    adv_raw(kv.first, kv.second, k_bad, edge_pos, mid1);
                    for (const auto& m : mid1) adv_raw(m.first, m.second, k_acc, edge_pos, nxt);
                }
            }
            prune(nxt, beam);
        } else if (g == 1 && single_p_del_win[idx] >= 0) {
            uint8_t p_del = (uint8_t)single_p_del_win[idx];
            int k_forb_prev = (t > win_l) ? ((C[t - 1] + N_RUNES - p_del) % N_RUNES) : -1;
            int k_forb_curr = (ct + N_RUNES - p_del) % N_RUNES;

            nxt.clear();
            for (const auto& kv : beam) {
                for (int kd = 0; kd < N_RUNES; ++kd) {
                    if (kd == k_forb_curr || kd == k_forb_prev) continue;
                    mid1.clear();
                    adv_raw(kv.first, kv.second, (uint8_t)kd, edge_pos, mid1);
                    if (mid1.empty()) continue;
                    uint8_t a_del = (p_del + kd) % N_RUNES;
                    uint8_t k_bad_t = (a_del + N_RUNES - pt) % N_RUNES;
                    for (const auto& m : mid1) {
                        adv_raw(m.first, m.second, k_acc, edge_pos, nxt);
                        if (m.second >= kv.second - 4.0f) {
                            mid2.clear();
                            adv_raw(m.first, m.second, k_bad_t, edge_pos, mid2);
                            for (const auto& m2 : mid2) adv_raw(m2.first, m2.second, k_acc, edge_pos, nxt);
                        }
                    }
                }
            }
            prune(nxt, beam);
        } else {
            std::vector<KPair> cur_w = beam;
            for (int d = 0; d < g; ++d) {
                mid1.clear();
                for (const auto& kv : cur_w) {
                    for (int kd = 0; kd < N_RUNES; ++kd) adv_raw(kv.first, kv.second, (uint8_t)kd, edge_pos, mid1);
                }
                prune(mid1, cur_w);
                if (cur_w.empty()) return NEG_INF;
            }
            nxt.clear();
            for (const auto& kv : cur_w) adv_raw(kv.first, kv.second, k_acc, edge_pos, nxt);
            prune(nxt, beam);
        }
        if (beam.empty()) return NEG_INF;
    }

    float z = NEG_INF;
    for (const auto& kv : beam) z = logaddexp(z, kv.second);
    return z;
}

// Exact Right-to-Left Reverse KWfstTriesRev local subsequence verifier enforcing deleted-plaintext-rune strict invariants
static inline float score_local_exact_strict_kwfst_rev(
    const ModelBundle& mb, const KWfstTriesRev& ktr, const FastBigramHash& bghash, const FastTrigramHash& tghash,
    const std::vector<uint8_t>& C, int win_l, int win_r,
    const std::vector<uint8_t>& p_surv_win,
    const std::vector<uint8_t>& g_win,
    const std::vector<int8_t>& single_p_del_win)
{
    using KPair = std::pair<KStreamState, float>;
    const int K_BEAM = 36;
    const float WK_WORD = 0.78f, WK_CHAR = 0.22f;

    std::vector<KPair> beam, nxt, mid1, mid2;
    for (int sub = 0; sub < N_RTAIL; ++sub) {
        beam.emplace_back(KStreamState{0, UINT32_MAX, UINT32_MAX, 0u, (uint8_t)sub, 0}, (sub == 0) ? 0.0f : -1.8f);
    }

    auto emit_eps = [&](const KStreamState& bks, float bsc, int nsub, uint32_t cwid, uint32_t old_r1, uint8_t mf, std::vector<KPair>& dst) {
        KStreamState s1 = bks;
        s1.k_sub = (uint8_t)nsub; s1.k_node = 0; s1.prev2_k_wid = old_r1; s1.prev_k_wid = cwid; s1.forbid_tc = mf;
        dst.emplace_back(s1, bsc);
        if (nsub == 0) {
            const auto& rn = ktr.sub[0].nodes[0];
            for (uint32_t ti = 0; ti < rn.term_count; ++ti) {
                const auto& tw = ktr.sub[0].terms[rn.term_start + ti];
                if (tw.next_tc == 0) continue;
                float bg = rev_word_lm_delta(mb, bghash, tghash, tw.wid, cwid, old_r1);
                KStreamState se = s1;
                se.k_sub = tw.next_tc; se.prev2_k_wid = cwid; se.prev_k_wid = tw.wid;
                se.forbid_tc = (uint8_t)(tw.fuse_mask & 0x80u);
                dst.emplace_back(se, bsc + WK_WORD * (tw.log_uni + bg));
            }
        }
    };

    auto adv_raw = [&](const KStreamState& ks, float sc_in, uint8_t r_raw, bool edge_pos, std::vector<KPair>& dst) {
        uint32_t nck;
        float clp = mb.char_k_rev.step(ks.st_k_char, r_raw, nck);
        float c_add = WK_CHAR * clp;
        auto step_sub = [&](int sid, int nid, uint32_t r1_w, uint32_t r2_w, uint8_t forb, float bs) {
            const auto& st = ktr.sub[sid];
            int nx = st.nodes[nid].child[r_raw];
            if (nx < 0) return;
            const auto& nnd = st.nodes[nx];
            float sn = bs + WK_WORD * (nnd.Z - st.nodes[nid].Z) + c_add;
            if (nnd.child_mask != 0) dst.emplace_back(KStreamState{nx, r1_w, r2_w, nck, (uint8_t)sid, forb}, sn);
            for (uint32_t ti = 0; ti < nnd.term_count; ++ti) {
                const auto& tw = st.terms[nnd.term_start + ti];
                uint8_t rfm = (uint8_t)(tw.fuse_mask & 0x7Fu);
                uint8_t sp_mf = (uint8_t)(tw.fuse_mask & 0x80u);
                if ((forb & 0x80u) && sid == 0) continue;
                uint8_t f_rtc = (uint8_t)(forb & 0x7Fu);
                if (f_rtc > 0 && sid == 0 && (rfm & (1 << f_rtc))) continue;
                float comp = WK_WORD * ((tw.log_uni - nnd.Z + st.nodes[0].Z) + rev_word_lm_delta(mb, bghash, tghash, tw.wid, r1_w, r2_w));
                emit_eps(KStreamState{0, tw.wid, r1_w, nck, 0, sp_mf}, sn + comp, tw.next_tc, tw.wid, r1_w, sp_mf, dst);
            }
        };
        if (ks.k_sub == 0) {
            step_sub(0, ks.k_node, ks.prev_k_wid, ks.prev2_k_wid, ks.forbid_tc, sc_in);
            if (ks.k_node == 0 && !(ks.forbid_tc & 0x80u)) {
                float so = sc_in + (edge_pos ? -0.25f : -2.35f) + clp;
                dst.emplace_back(KStreamState{0, UINT32_MAX, ks.prev_k_wid, nck, 7, 0}, so);
                emit_eps(KStreamState{0, UINT32_MAX, ks.prev_k_wid, nck, 0, 0}, so - 0.15f, 0, UINT32_MAX, ks.prev_k_wid, 0, dst);
            }
        } else if (ks.k_sub >= 1 && ks.k_sub < N_RTAIL) {
            int rtc = ks.k_sub;
            if (ks.k_node > 0) step_sub(rtc, ks.k_node, ks.prev_k_wid, ks.prev2_k_wid, 0, sc_in);
            else {
                step_sub(rtc, 0, ks.prev_k_wid, ks.prev2_k_wid, 0, sc_in);
                if (!(ks.forbid_tc & 0x80u) && r_raw == RTAIL_TO_RUNE[rtc]) {
                    float sf = sc_in + c_add;
                    dst.emplace_back(KStreamState{0, ks.prev_k_wid, ks.prev2_k_wid, nck, 0, (uint8_t)rtc}, sf);
                    const auto& rn = ktr.sub[0].nodes[0];
                    for (uint32_t ti = 0; ti < rn.term_count; ++ti) {
                        const auto& tw = ktr.sub[0].terms[rn.term_start + ti];
                        uint8_t rfm = (uint8_t)(tw.fuse_mask & 0x7Fu);
                        uint8_t sp_mf = (uint8_t)(tw.fuse_mask & 0x80u);
                        if (tw.next_tc == 0 || (rfm & (1 << rtc))) continue;
                        float bg = rev_word_lm_delta(mb, bghash, tghash, tw.wid, ks.prev_k_wid, ks.prev2_k_wid);
                        dst.emplace_back(KStreamState{0, tw.wid, ks.prev_k_wid, nck, tw.next_tc, sp_mf}, sf + WK_WORD * (tw.log_uni + bg));
                    }
                }
            }
        } else {
            float so = sc_in + (edge_pos ? -0.05f : -0.20f) + clp;
            dst.emplace_back(KStreamState{0, UINT32_MAX, ks.prev2_k_wid, nck, 7, 0}, so);
            emit_eps(KStreamState{0, UINT32_MAX, ks.prev2_k_wid, nck, 0, 0}, so, 0, UINT32_MAX, ks.prev2_k_wid, 0, dst);
        }
    };

    auto prune = [&](std::vector<KPair>& raw, std::vector<KPair>& out) {
        if (raw.empty()) { out.clear(); return; }
        float best = NEG_INF;
        for (const auto& kv : raw) best = std::max(best, kv.second);
        std::sort(raw.begin(), raw.end(), [](const KPair& a, const KPair& b) {
            if (a.first.k_sub != b.first.k_sub) return a.first.k_sub < b.first.k_sub;
            if (a.first.k_node != b.first.k_node) return a.first.k_node < b.first.k_node;
            if (a.first.prev_k_wid != b.first.prev_k_wid) return a.first.prev_k_wid < b.first.prev_k_wid;
            return a.second > b.second;
        });
        out.clear();
        for (const auto& kv : raw) {
            if (kv.second < best - 10.5f) continue;
            if (!out.empty() && out.back().first.k_sub == kv.first.k_sub
                && out.back().first.k_node == kv.first.k_node
                && out.back().first.prev_k_wid == kv.first.prev_k_wid) {
                out.back().second = logaddexp(out.back().second, kv.second);
                continue;
            }
            out.push_back(kv);
        }
        if ((int)out.size() > K_BEAM) {
            std::nth_element(out.begin(), out.begin() + K_BEAM, out.end(),
                [](const KPair& a, const KPair& b) { return a.second > b.second; });
            out.resize(K_BEAM);
        }
    };

    // Traverse right-to-left: at index t, first consume k_acc[t], then consume gap g[t] (between t-1 and t)!
    for (int t = win_r - 1; t >= win_l; --t) {
        int idx = t - win_l;
        uint8_t ct = C[t];
        uint8_t pt = p_surv_win[idx];
        uint8_t k_acc = (ct + N_RUNES - pt) % N_RUNES;
        int g = (idx == 0) ? 0 : g_win[idx];
        bool edge_pos = (t < win_l + 5 || t >= win_r - 5);

        if (idx == 0) {
            nxt.clear();
            for (const auto& kv : beam) adv_raw(kv.first, kv.second, k_acc, edge_pos, nxt);
            prune(nxt, beam);
        } else if (g == 0) {
            if (ct == C[t - 1]) return NEG_INF;
            nxt.clear();
            uint8_t k_bad = (C[t - 1] + N_RUNES - pt) % N_RUNES;
            for (const auto& kv : beam) {
                mid1.clear();
                adv_raw(kv.first, kv.second, k_acc, edge_pos, mid1);
                for (const auto& m : mid1) {
                    nxt.push_back(m);
                    adv_raw(m.first, m.second, k_bad, edge_pos, nxt);
                }
            }
            prune(nxt, beam);
        } else if (g == 1 && single_p_del_win[idx] >= 0) {
            uint8_t p_del = (uint8_t)single_p_del_win[idx];
            int k_forb_prev = (C[t - 1] + N_RUNES - p_del) % N_RUNES;
            int k_forb_curr = (ct + N_RUNES - p_del) % N_RUNES;

            mid1.clear();
            for (const auto& kv : beam) adv_raw(kv.first, kv.second, k_acc, edge_pos, mid1);
            prune(mid1, beam);
            if (beam.empty()) return NEG_INF;

            nxt.clear();
            for (const auto& kv : beam) {
                for (int kd = 0; kd < N_RUNES; ++kd) {
                    if (kd == k_forb_curr || kd == k_forb_prev) continue;
                    uint8_t a_del = (p_del + kd) % N_RUNES;
                    uint8_t k_bad_t = (a_del + N_RUNES - pt) % N_RUNES;
                    // Direct: k_acc -> kd
                    adv_raw(kv.first, kv.second, (uint8_t)kd, edge_pos, nxt);
                    // With clash skip at t: k_acc -> k_bad_t -> kd
                    if (kv.second >= beam[0].second - 4.0f) {
                        mid2.clear();
                        adv_raw(kv.first, kv.second, k_bad_t, edge_pos, mid2);
                        for (const auto& m2 : mid2) adv_raw(m2.first, m2.second, (uint8_t)kd, edge_pos, nxt);
                    }
                }
            }
            prune(nxt, beam);
        } else {
            mid1.clear();
            for (const auto& kv : beam) adv_raw(kv.first, kv.second, k_acc, edge_pos, mid1);
            prune(mid1, beam);
            for (int d = 0; d < g && !beam.empty(); ++d) {
                nxt.clear();
                for (const auto& kv : beam) {
                    for (int kd = 0; kd < N_RUNES; ++kd) adv_raw(kv.first, kv.second, (uint8_t)kd, edge_pos, nxt);
                }
                prune(nxt, beam);
            }
        }
        if (beam.empty()) return NEG_INF;
    }

    float z = NEG_INF;
    for (const auto& kv : beam) z = logaddexp(z, kv.second);
    return z;
}
