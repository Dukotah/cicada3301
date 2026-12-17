#pragma once
// C23 Native Exact F-Interrupter Epsilon WFST (Forward + Reverse 30-Symbol Posterior) + Dual-Model (P/K) Support
#include "c23_wfst_helpers.hpp"

static constexpr uint8_t F_NULL_SYM = 29;

static inline void run_fint_pair_beam_fb_dir(
    const ModelBundle& mb_P, const ModelBundle& mb_K, const ParsedCipher& pc,
    const std::vector<uint8_t>& is_f_cand, float supp, float f_rate,
    bool reverse_dir, int beam_w, std::vector<std::array<float, 30>>& out_post30,
    double* out_total_ll = nullptr)
{
    const int T = (int)pc.C.size();
    const CharTrieLM& lmp = reverse_dir ? mb_P.char_p_rev : mb_P.char_p_fwd;
    const CharTrieLM& lmk = reverse_dir ? mb_K.char_k_rev : mb_K.char_k_fwd;
    const bool has_skip = (supp > 1e-6f);
    const float log_supp = has_skip ? std::log(supp) : NEG_INF;
    const float log_1msupp = has_skip ? std::log(1.0f - supp) : 0.0f;
    const bool has_f = (f_rate > 1e-6f);
    const float log_pf = has_f ? (std::log(f_rate) - 1.32f) : NEG_INF;
    const float log_1mpf = has_f ? std::log(1.0f - f_rate) : 0.0f;

    std::vector<uint64_t> states((size_t)(T + 1) * beam_w, 0ULL);
    std::vector<float> alphas((size_t)(T + 1) * beam_w, NEG_INF);
    std::vector<int> counts(T + 1, 0);
    states[0] = ((uint64_t)lmp.root_ctx_child[SP_SYM] << 32) | 0ULL;
    alphas[0] = 0.0f; counts[0] = 1;

    uint32_t hcap = 1;
    while ((int)hcap < beam_w * 256) hcap <<= 1;
    const uint32_t hmask = hcap - 1;
    std::vector<uint64_t> h_key(hcap, UINT64_MAX), cand_keys;
    std::vector<uint32_t> h_idx(hcap, 0), touched;
    std::vector<float> cand_scores;
    touched.reserve(beam_w * 16); cand_keys.reserve(beam_w * 16); cand_scores.reserve(beam_w * 16);

    float step_best = NEG_INF;
    auto add_hyp = [&](uint32_t sp, uint32_t sk, float sc) {
        if (sc < step_best - 13.5f) return;
        if (touched.size() * 2 >= hcap && sc < step_best - 6.0f) return;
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

    float lpp[30], lpk[30];
    uint32_t nsp[30], nsk[30];
    std::vector<int> ord;
    double acc_ll = 0.0;
    for (int s = 0; s < T; ++s) {
        int t = reverse_dir ? (T - 1 - s) : s;
        uint8_t ct = pc.C[t], cprev = (t >= 1) ? pc.C[t - 1] : 255;
        bool f_here = has_f && (is_f_cand[t] != 0);
        bool f_prev = has_f && (t >= 2) && (is_f_cand[t - 1] != 0);
        uint8_t cprev2 = f_prev ? pc.C[t - 2] : cprev;
        bool can_skip = has_skip && (t >= 1);
        float dbl_pen = ((can_skip && ct == cprev) ? log_1msupp : 0.0f) + (f_here ? log_1mpf : 0.0f);
        bool emit_sp = (!reverse_dir) ? (t > 0 && pc.word_start_flag[t]) : (s > 0 && pc.word_start_flag[t + 1]);

        step_best = NEG_INF; cand_keys.clear(); cand_scores.clear();
        for (uint32_t h : touched) h_key[h] = UINT64_MAX;
        touched.clear();

        int nw = counts[s];
        const uint64_t* st_s = &states[(size_t)s * beam_w];
        const float* al_s = &alphas[(size_t)s * beam_w];
        for (int bi = 0; bi < nw; ++bi) {
            uint32_t sp0 = (uint32_t)(st_s[bi] >> 32), sk0 = (uint32_t)(st_s[bi] & 0xFFFFFFFFULL);
            float a0 = al_s[bi];
            if (a0 < -12.5f) continue;
            if (emit_sp) { uint32_t sp_m; a0 += lmp.step(sp0, SP_SYM, sp_m); sp0 = sp_m; }
            if (f_here) add_hyp(sp0, sk0, a0 + log_pf);

            lmp.expand(sp0, lpp, nsp); lmk.expand(sk0, lpk, nsk);
            if (!reverse_dir) {
                for (int p = 0; p < N_RUNES; ++p) {
                    int ka = (ct + N_RUNES - p) % N_RUNES;
                    float base = a0 + lpp[p] + dbl_pen;
                    add_hyp(nsp[p], nsk[ka], base + lpk[ka]);
                    if (can_skip) {
                        int kb = (cprev + N_RUNES - p) % N_RUNES;
                        float s1p = base + log_supp + lpk[kb];
                        if (s1p >= step_best - 12.5f) {
                            uint32_t ska1;
                            add_hyp(nsp[p], ska1, s1p + lmk.step(nsk[kb], ka, ska1));
                        }
                        if (f_prev && cprev2 != cprev) {
                            int kb2 = (cprev2 + N_RUNES - p) % N_RUNES;
                            float s2p = base + log_supp + lpk[kb2] - 0.5f;
                            if (s2p >= step_best - 12.5f) {
                                uint32_t ska2;
                                add_hyp(nsp[p], ska2, s2p + lmk.step(nsk[kb2], ka, ska2));
                            }
                        }
                    }
                }
            } else {
                for (int p = 0; p < N_RUNES; ++p) {
                    int ka = (ct + N_RUNES - p) % N_RUNES;
                    float sc0 = a0 + lpp[p] + dbl_pen + lpk[ka];
                    add_hyp(nsp[p], nsk[ka], sc0);
                    if (can_skip && sc0 + log_supp >= step_best - 12.5f) {
                        int kb = (cprev + N_RUNES - p) % N_RUNES;
                        uint32_t sk1;
                        add_hyp(nsp[p], sk1, sc0 + log_supp + lmk.step(nsk[ka], kb, sk1));
                        if (f_prev && cprev2 != cprev) {
                            int kb2 = (cprev2 + N_RUNES - p) % N_RUNES;
                            uint32_t sk2;
                            add_hyp(nsp[p], sk2, sc0 + log_supp - 0.5f + lmk.step(nsk[ka], kb2, sk2));
                        }
                    }
                }
            }
        }
        int ncand = (int)cand_keys.size(), keep = std::min(ncand, beam_w);
        ord.resize(ncand);
        for (int i = 0; i < ncand; ++i) ord[i] = i;
        if (ncand > beam_w)
            std::nth_element(ord.begin(), ord.begin() + beam_w, ord.end(), [&](int a, int b) { return cand_scores[a] > cand_scores[b]; });
        float mx = NEG_INF;
        for (int i = 0; i < keep; ++i) mx = std::max(mx, cand_scores[ord[i]]);
        if (mx > -1e28f) acc_ll += (double)mx;
        for (int i = 0; i < keep; ++i) {
            states[(size_t)(s + 1) * beam_w + i] = cand_keys[ord[i]];
            alphas[(size_t)(s + 1) * beam_w + i] = cand_scores[ord[i]] - mx;
        }
        counts[s + 1] = keep;
    }
    if (out_total_ll) *out_total_ll = acc_ll;

    std::vector<float> beta_nxt(counts[T], 0.0f), beta_cur;
    out_post30.assign(T, std::array<float, 30>{});
    for (int s = T - 1; s >= 0; --s) {
        int t = reverse_dir ? (T - 1 - s) : s;
        uint8_t ct = pc.C[t], cprev = (t >= 1) ? pc.C[t - 1] : 255;
        bool f_here = has_f && (is_f_cand[t] != 0);
        bool can_skip = has_skip && (t >= 1);
        float dbl_pen = ((can_skip && ct == cprev) ? log_1msupp : 0.0f) + (f_here ? log_1mpf : 0.0f);
        bool emit_sp = (!reverse_dir) ? (t > 0 && pc.word_start_flag[t]) : (s > 0 && pc.word_start_flag[t + 1]);

        for (uint32_t h : touched) h_key[h] = UINT64_MAX;
        touched.clear();
        int nw_nxt = counts[s + 1];
        const uint64_t* st_nxt = &states[(size_t)(s + 1) * beam_w];
        for (int j = 0; j < nw_nxt; ++j) {
            uint64_t key = st_nxt[j];
            uint32_t h = (uint32_t)((key * 11400714819323198485ULL) >> 32) & hmask;
            while (h_key[h] != UINT64_MAX) h = (h + 1) & hmask;
            h_key[h] = key; h_idx[h] = j; touched.push_back(h);
        }
        auto lookup_beta = [&](uint32_t sp, uint32_t sk) -> float {
            uint64_t key = ((uint64_t)sp << 32) | sk;
            uint32_t h = (uint32_t)((key * 11400714819323198485ULL) >> 32) & hmask;
            while (true) {
                if (h_key[h] == key) return beta_nxt[h_idx[h]];
                if (h_key[h] == UINT64_MAX) return NEG_INF;
                h = (h + 1) & hmask;
            }
        };

        int nw = counts[s];
        beta_cur.assign(nw, NEG_INF);
        std::array<float, 30> post_p; post_p.fill(NEG_INF);
        const uint64_t* st_s = &states[(size_t)s * beam_w];
        const float* al_s = &alphas[(size_t)s * beam_w];

        for (int bi = 0; bi < nw; ++bi) {
            uint32_t sp0 = (uint32_t)(st_s[bi] >> 32), sk0 = (uint32_t)(st_s[bi] & 0xFFFFFFFFULL);
            float a0 = al_s[bi];
            if (a0 < -13.0f) continue;
            float sp_w = 0.0f;
            if (emit_sp) { uint32_t sp_m; sp_w = lmp.step(sp0, SP_SYM, sp_m); sp0 = sp_m; }
            float b_acc = NEG_INF;
            if (f_here) {
                float bnf = lookup_beta(sp0, sk0);
                if (bnf > -1e28f) {
                    float tf = sp_w + log_pf + bnf;
                    b_acc = logaddexp(b_acc, tf);
                    post_p[F_NULL_SYM] = logaddexp(post_p[F_NULL_SYM], a0 + tf);
                }
            }
            lmp.expand(sp0, lpp, nsp); lmk.expand(sk0, lpk, nsk);
            for (int p = 0; p < N_RUNES; ++p) {
                int ka = (ct + N_RUNES - p) % N_RUNES;
                float tb = NEG_INF;
                if (!reverse_dir) {
                    float wb = sp_w + lpp[p] + dbl_pen;
                    float bn0 = lookup_beta(nsp[p], nsk[ka]);
                    if (bn0 > -1e28f) tb = logaddexp(tb, wb + lpk[ka] + bn0);
                    if (can_skip) {
                        int kb = (cprev + N_RUNES - p) % N_RUNES;
                        float w1p = wb + log_supp + lpk[kb];
                        if (a0 + w1p >= -17.0f) {
                            uint32_t ska1;
                            float lpk1 = lmk.step(nsk[kb], ka, ska1), bn1 = lookup_beta(nsp[p], ska1);
                            if (bn1 > -1e28f) tb = logaddexp(tb, w1p + lpk1 + bn1);
                        }
                    }
                } else {
                    float w0 = sp_w + lpp[p] + dbl_pen + lpk[ka];
                    float bn0 = lookup_beta(nsp[p], nsk[ka]);
                    if (bn0 > -1e28f) tb = logaddexp(tb, w0 + bn0);
                    if (can_skip && a0 + w0 + log_supp >= -17.0f) {
                        int kb = (cprev + N_RUNES - p) % N_RUNES;
                        uint32_t sk1;
                        float lpk1 = lmk.step(nsk[ka], kb, sk1), bn1 = lookup_beta(nsp[p], sk1);
                        if (bn1 > -1e28f) tb = logaddexp(tb, w0 + log_supp + lpk1 + bn1);
                    }
                }
                if (tb > -1e28f) { b_acc = logaddexp(b_acc, tb); post_p[p] = logaddexp(post_p[p], a0 + tb); }
            }
            beta_cur[bi] = b_acc;
        }
        float bmax = NEG_INF;
        for (float v : beta_cur) bmax = std::max(bmax, v);
        if (bmax > -1e28f) for (float& v : beta_cur) if (v > -1e28f) v -= bmax;
        beta_nxt.swap(beta_cur);
        float pmx = NEG_INF;
        for (int p = 0; p < 30; ++p) pmx = std::max(pmx, post_p[p]);
        if (pmx <= -1e28f) pmx = 0.0f;
        for (int p = 0; p < 30; ++p)
            out_post30[t][p] = (post_p[p] > -1e28f) ? std::max(post_p[p] - pmx, -18.0f) : -18.0f;
    }
}

struct JointHypF {
    int32_t p_node;
    uint32_t prev_p_wid, prev2_p_wid, st_p_char;
    KStreamState ks;
    float score;
    uint8_t target_len, rem_enc, prev_enc_c;
};

static inline std::vector<uint8_t> run_fint_wfst_fwd(
    const ModelBundle& mb_P, const PWfstTries& ptries, const FastBigramHash& bg_P, const FastTrigramHash& tg_P,
    const ModelBundle& mb_K, const KWfstTries& ktries, const FastBigramHash& bg_K, const FastTrigramHash& tg_K,
    const ParsedCipher& pc, const std::vector<uint8_t>& is_f_cand,
    float supp, float f_rate, const std::vector<std::array<float, 30>>& L_guide30,
    int beam_w, float w_guide, std::vector<std::array<float, 30>>* out_path_post = nullptr,
    bool gentle_k_oov = false)
{
    const int T = (int)pc.C.size(), M = (int)pc.slots.size();
    const bool has_skip = (supp > 1e-6f), has_f = (f_rate > 1e-6f);
    const bool cross_lang_key = (&mb_P != &mb_K);
    const bool soft_k = (!cross_lang_key) && (has_f || gentle_k_oov);
    const float log_supp = has_skip ? std::log(supp) : NEG_INF;
    const float log_1msupp = has_skip ? std::log(1.0f - supp) : 0.0f;
    const float log_pf = has_f ? (std::log(f_rate) - 1.78f) : NEG_INF;
    const float log_1mpf = has_f ? std::log(1.0f - f_rate) : 0.0f;
    const float WP_WORD = 0.93f, WP_CHAR = 0.07f;
    const float WK_WORD = cross_lang_key ? 0.34f : (soft_k ? 0.46f : 0.76f);
    const float WK_CHAR = cross_lang_key ? 0.66f : (soft_k ? 0.54f : 0.24f);
    const float K_OOV_PEN = cross_lang_key ? -0.90f : (soft_k ? -1.05f : -2.45f);

    std::vector<int> slot_of_t(T, 0), pos_in_slot(T, 0), rem_print(T, 0), rem_fcand(T, 0);
    for (int m = 0; m < M; ++m) {
        const auto& sl = pc.slots[m];
        int fc = 0;
        for (int j = sl.len - 1; j >= 0; --j) {
            int t = sl.start + j;
            if (has_f && is_f_cand[t]) fc++;
            slot_of_t[t] = m; pos_in_slot[t] = j;
            rem_print[t] = sl.len - j; rem_fcand[t] = fc;
        }
    }

    auto emit_k_eps = [&](const KStreamState& base_ks, float base_sc, int next_sub, uint32_t cwid, uint32_t old_pk,
                          std::vector<std::pair<KStreamState, float>>& out_ks) {
        KStreamState s1 = base_ks;
        s1.k_sub = (uint8_t)next_sub; s1.k_node = 0; s1.prev2_k_wid = old_pk; s1.prev_k_wid = cwid; s1.forbid_tc = 0;
        out_ks.emplace_back(s1, base_sc);
        if (next_sub == 0) {
            const auto& rn = ktries.sub[0].nodes[0];
            for (uint32_t ti = 0; ti < rn.term_count; ++ti) {
                const auto& tw = ktries.sub[0].terms[rn.term_start + ti];
                if (tw.next_tc == 0) continue;
                float bg = word_lm_delta(mb_K, bg_K, tg_K, old_pk, cwid, tw.wid);
                KStreamState se = s1; se.k_sub = tw.next_tc; se.prev2_k_wid = cwid; se.prev_k_wid = tw.wid;
                out_ks.emplace_back(se, base_sc + WK_WORD * (tw.log_uni + bg));
            }
        }
    };

    std::vector<std::pair<KStreamState, float>> k_mid_buf, k_out_buf;
    k_mid_buf.reserve(16); k_out_buf.reserve(32);

    auto adv_k_one = [&](const KStreamState& ks, float sc_in, uint8_t r_raw, int t_pos,
                         std::vector<std::pair<KStreamState, float>>& out) {
        uint32_t next_ck;
        float char_lp = mb_K.char_k_fwd.step(ks.st_k_char, r_raw, next_ck);
        float c_add = WK_CHAR * char_lp;
        bool near_edge = (t_pos < 8 || t_pos >= T - 8);
        auto step_sub = [&](int sub_id, int node_id, uint32_t p2_w, uint32_t prev_w, uint8_t forb, float base_s) {
            const auto& st = ktries.sub[sub_id];
            int nxt = st.nodes[node_id].child[r_raw];
            if (nxt < 0) return;
            const auto& nnd = st.nodes[nxt];
            float sc_nxt = base_s + WK_WORD * (nnd.Z - st.nodes[node_id].Z) + c_add;
            if (nnd.child_mask != 0) out.emplace_back(KStreamState{nxt, prev_w, p2_w, next_ck, (uint8_t)sub_id, forb}, sc_nxt);
            for (uint32_t ti = 0; ti < nnd.term_count; ++ti) {
                const auto& tw = st.terms[nnd.term_start + ti];
                if (forb > 0 && sub_id == 0 && (tw.fuse_mask & (1 << forb))) continue;
                float comp = WK_WORD * ((tw.log_uni - nnd.Z + st.nodes[0].Z) + word_lm_delta(mb_K, bg_K, tg_K, p2_w, prev_w, tw.wid));
                emit_k_eps(KStreamState{0, tw.wid, prev_w, next_ck, 0, 0}, sc_nxt + comp, tw.next_tc, tw.wid, prev_w, out);
            }
        };
        if (ks.k_sub == 0) {
            step_sub(0, ks.k_node, ks.prev2_k_wid, ks.prev_k_wid, ks.forbid_tc, sc_in);
            if (ks.k_node == 0) {
                float sc_oov = sc_in + (near_edge ? -0.25f : K_OOV_PEN) + char_lp;
                out.emplace_back(KStreamState{0, UINT32_MAX, ks.prev_k_wid, next_ck, 7, 0}, sc_oov);
                emit_k_eps(KStreamState{0, UINT32_MAX, ks.prev_k_wid, next_ck, 0, 0}, sc_oov - 0.15f, 0, UINT32_MAX, ks.prev_k_wid, out);
            }
        } else if (ks.k_sub >= 1 && ks.k_sub <= 6) {
            int tc = ks.k_sub;
            if (ks.k_node > 0) step_sub(tc, ks.k_node, ks.prev2_k_wid, ks.prev_k_wid, 0, sc_in);
            else {
                step_sub(tc, 0, ks.prev2_k_wid, ks.prev_k_wid, 0, sc_in);
                if (r_raw == TAIL_TO_RUNE[tc]) {
                    float sc_fl = sc_in + c_add;
                    out.emplace_back(KStreamState{0, ks.prev_k_wid, ks.prev2_k_wid, next_ck, 0, (uint8_t)tc}, sc_fl);
                    const auto& rn = ktries.sub[0].nodes[0];
                    for (uint32_t ti = 0; ti < rn.term_count; ++ti) {
                        const auto& tw = ktries.sub[0].terms[rn.term_start + ti];
                        if (tw.next_tc == 0 || (tw.fuse_mask & (1 << tc))) continue;
                        float bg = word_lm_delta(mb_K, bg_K, tg_K, ks.prev2_k_wid, ks.prev_k_wid, tw.wid);
                        out.emplace_back(KStreamState{0, tw.wid, ks.prev_k_wid, next_ck, tw.next_tc, 0}, sc_fl + WK_WORD * (tw.log_uni + bg));
                    }
                }
            }
        } else {
            float sc_oov = sc_in + (near_edge ? -0.04f : -0.16f) + char_lp;
            out.emplace_back(KStreamState{0, UINT32_MAX, ks.prev2_k_wid, next_ck, 7, 0}, sc_oov);
            emit_k_eps(KStreamState{0, UINT32_MAX, ks.prev2_k_wid, next_ck, 0, 0}, sc_oov, 0, UINT32_MAX, ks.prev2_k_wid, out);
        }
    };

    std::vector<JointHypF> beam;
    beam.reserve(beam_w);
    {
        JointHypF init{0, UINT32_MAX, UINT32_MAX, mb_P.char_p_fwd.root_ctx_child[SP_SYM],
                       KStreamState{0, UINT32_MAX, UINT32_MAX, 0u, 7, 0}, 0.0f, 0, 0, 255};
        beam.push_back(init);
        std::vector<std::pair<KStreamState, float>> init_ks;
        emit_k_eps(KStreamState{0, UINT32_MAX, UINT32_MAX, 0u, 0, 0}, 0.0f, 0, UINT32_MAX, UINT32_MAX, init_ks);
        for (const auto& kv : init_ks) { JointHypF h = init; h.ks = kv.first; h.score = kv.second; beam.push_back(h); }
    }

    std::vector<std::vector<uint16_t>> back_parent(T);
    std::vector<std::vector<uint8_t>> back_emit(T);
    uint32_t hcap = 1;
    while ((int)hcap < beam_w * 256) hcap <<= 1;
    const uint32_t hmask = hcap - 1;
    std::vector<uint64_t> h_key(hcap, UINT64_MAX);
    std::vector<uint32_t> h_idx(hcap, 0), touched;
    touched.reserve(beam_w * 16);

    struct CandHyp { JointHypF hyp; int32_t parent; uint8_t emit_p; };
    std::vector<CandHyp> cands;
    cands.reserve(beam_w * 16);

    float step_best = NEG_INF;
    auto push_cand = [&](const JointHypF& nh, int32_t par, uint8_t emp) {
        if (nh.score < step_best - 14.5f) return;
        if (touched.size() * 2 >= hcap && nh.score < step_best - 6.5f) return;
        if (nh.score > step_best) step_best = nh.score;
        uint64_t key = (uint64_t)(uint32_t)(nh.p_node + 2);
        key = key * 1315423911ULL + ((uint64_t)nh.prev_p_wid + 2ULL);
        key = key * 2654435761ULL + (((uint64_t)nh.ks.forbid_tc << 28) | ((uint64_t)nh.ks.k_sub << 24) | (uint32_t)nh.ks.k_node);
        key = key * 11400714819323198485ULL + ((uint64_t)nh.ks.prev_k_wid + 2ULL);
        key ^= (((uint64_t)nh.target_len << 40) | ((uint64_t)nh.rem_enc << 32) | (uint64_t)nh.prev_enc_c) * 0x94D049BB133111EBULL;
        if (nh.p_node < 0) key ^= ((uint64_t)nh.st_p_char * 0x9E3779B97F4A7C15ULL);
        if (nh.ks.k_sub == 7) key ^= ((uint64_t)nh.ks.st_k_char * 0xBF58476D1CE4E5B9ULL);
        if (key == UINT64_MAX) key = 1234567ULL;

        uint32_t h = (uint32_t)((key * 11400714819323198485ULL) >> 32) & hmask;
        while (true) {
            if (h_key[h] == key) {
                uint32_t idx = h_idx[h];
                if (nh.score > cands[idx].hyp.score) { cands[idx] = CandHyp{nh, par, emp}; }
                return;
            }
            if (h_key[h] == UINT64_MAX) {
                if (touched.size() + 64 >= hcap) return;
                uint32_t idx = (uint32_t)cands.size();
                h_key[h] = key; h_idx[h] = idx; touched.push_back(h);
                cands.push_back(CandHyp{nh, par, emp});
                return;
            }
            h = (h + 1) & hmask;
        }
    };

    float lpp_buf[30];
    uint32_t nsp_buf[30];
    std::vector<int> ord;

    for (int t = 0; t < T; ++t) {
        const int m = slot_of_t[t], j = pos_in_slot[t], rp = rem_print[t], rf = rem_fcand[t];
        const auto& sl = pc.slots[m];
        const uint8_t ct = pc.C[t];
        const bool f_here = has_f && (is_f_cand[t] != 0);
        const int rf_after = rf - (f_here ? 1 : 0);
        const auto& guide = L_guide30[t];
        float g_clamped[30];
        for (int p = 0; p < 30; ++p) g_clamped[p] = w_guide * std::max(guide[p], -5.5f);

        step_best = NEG_INF; cands.clear();
        for (uint32_t h : touched) h_key[h] = UINT64_MAX;
        touched.clear();

        auto expand_active_hyp = [&](const JointHypF& h, int32_t orig_par) {
            const int need_enc = h.rem_enc;
            const int need_fskip = rp - need_enc;

            if (f_here && need_fskip >= 1) {
                JointHypF nh = h;
                nh.score += log_pf + g_clamped[F_NULL_SYM];
                if (rp == 1) {
                    if (nh.p_node > 0) {
                        uint32_t wid = ptries.by_len[nh.target_len].nodes[nh.p_node].leaf_wid;
                        const WordEntry& we = mb_P.words[wid];
                        float pw = (m == 0 || sl.is_sent_start) ? (we.log_sent_start - we.log_uni)
                                 : (nh.prev_p_wid != UINT32_MAX ? word_lm_delta(mb_P, bg_P, tg_P, nh.prev2_p_wid, nh.prev_p_wid, wid) : 0.0f);
                        pw += (sl.is_period ? we.log_period_bonus : we.log_hyphen_bonus);
                        float pc_sp = mb_P.char_p_fwd.step(nh.st_p_char, SP_SYM, nh.st_p_char);
                        nh.score += WP_WORD * pw + WP_CHAR * pc_sp;
                        nh.p_node = 0; nh.target_len = 0; nh.rem_enc = 0;
                        nh.prev2_p_wid = sl.is_period ? UINT32_MAX : h.prev_p_wid;
                        nh.prev_p_wid  = sl.is_period ? UINT32_MAX : wid;
                        push_cand(nh, orig_par, F_NULL_SYM);
                    } else if (nh.p_node == -1) {
                        nh.score += (-2.25f - 0.04f * (nh.target_len - 1)) + mb_P.char_p_fwd.step(nh.st_p_char, SP_SYM, nh.st_p_char);
                        nh.p_node = 0; nh.target_len = 0; nh.rem_enc = 0;
                        nh.prev2_p_wid = sl.is_period ? UINT32_MAX : h.prev_p_wid;
                        nh.prev_p_wid  = UINT32_MAX;
                        push_cand(nh, orig_par, F_NULL_SYM);
                    }
                } else {
                    push_cand(nh, orig_par, F_NULL_SYM);
                }
            }

            if (need_enc < 1 || need_fskip > rf_after) return;
            const bool can_skip = has_skip && (h.prev_enc_c < N_RUNES);
            const float dbl_pen = ((can_skip && ct == h.prev_enc_c) ? log_1msupp : 0.0f) + (f_here ? log_1mpf : 0.0f);
            mb_P.char_p_fwd.expand(h.st_p_char, lpp_buf, nsp_buf);

            if (h.p_node >= 0) {
                const auto& lt = ptries.by_len[h.target_len];
                const auto& pnd = lt.nodes[h.p_node];
                uint32_t pm = pnd.child_mask;
                while (pm) {
                    int p = ctz32(pm);
                    pm &= (pm - 1);
                    int pnxt = pnd.child[p];
                    const auto& cnd = lt.nodes[pnxt];
                    uint32_t next_sp_st = nsp_buf[p];
                    float p_word_part = (h.p_node == 0) ? cnd.Z : (cnd.Z - pnd.Z);
                    float p_char_part = lpp_buf[p];
                    int32_t next_p_node = pnxt;
                    uint32_t next_p1 = h.prev_p_wid, next_p2 = h.prev2_p_wid;
                    uint8_t next_tl = h.target_len, next_re = (uint8_t)(need_enc - 1);

                    if (rp == 1) {
                        uint32_t wid = cnd.leaf_wid;
                        const WordEntry& we = mb_P.words[wid];
                        if (m == 0 || sl.is_sent_start) p_word_part += (we.log_sent_start - we.log_uni);
                        else if (h.prev_p_wid != UINT32_MAX) p_word_part += word_lm_delta(mb_P, bg_P, tg_P, h.prev2_p_wid, h.prev_p_wid, wid);
                        p_word_part += (sl.is_period ? we.log_period_bonus : we.log_hyphen_bonus);
                        p_char_part += mb_P.char_p_fwd.step(next_sp_st, SP_SYM, next_sp_st);
                        next_p_node = 0; next_tl = 0; next_re = 0;
                        next_p2 = sl.is_period ? UINT32_MAX : h.prev_p_wid;
                        next_p1 = sl.is_period ? UINT32_MAX : wid;
                    }

                    float base_sc = h.score + WP_WORD * p_word_part + WP_CHAR * p_char_part + g_clamped[p] + dbl_pen;
                    if (base_sc < step_best - 11.5f) continue;

                    uint8_t k_acc = (ct + N_RUNES - p) % N_RUNES;
                    k_out_buf.clear();
                    adv_k_one(h.ks, base_sc, k_acc, t, k_out_buf);
                    for (const auto& kv : k_out_buf) {
                        push_cand(JointHypF{next_p_node, next_p1, next_p2, next_sp_st, kv.first, kv.second, next_tl, next_re, ct}, orig_par, (uint8_t)p);
                    }
                    if (can_skip && base_sc + log_supp >= step_best - 11.5f) {
                        uint8_t k_bad = (h.prev_enc_c + N_RUNES - p) % N_RUNES;
                        k_mid_buf.clear();
                        adv_k_one(h.ks, base_sc + log_supp, k_bad, t, k_mid_buf);
                        k_out_buf.clear();
                        for (const auto& mid : k_mid_buf) {
                            if (mid.second >= step_best - 13.5f) adv_k_one(mid.first, mid.second, k_acc, t, k_out_buf);
                        }
                        for (const auto& kv : k_out_buf) {
                            push_cand(JointHypF{next_p_node, next_p1, next_p2, next_sp_st, kv.first, kv.second, next_tl, next_re, ct}, orig_par, (uint8_t)p);
                        }
                    }
                }
            } else {
                float best_cp = NEG_INF;
                for (int p = 0; p < N_RUNES; ++p) best_cp = std::max(best_cp, lpp_buf[p]);
                for (int p = 0; p < N_RUNES; ++p) {
                    if (lpp_buf[p] < best_cp - 6.5f && guide[p] < -4.0f) continue;
                    uint32_t next_sp_st = nsp_buf[p];
                    float p_add = lpp_buf[p] + g_clamped[p] + dbl_pen;
                    int32_t next_p_node = -1;
                    uint32_t next_p1 = h.prev_p_wid, next_p2 = h.prev2_p_wid;
                    uint8_t next_tl = h.target_len, next_re = (uint8_t)(need_enc - 1);
                    if (rp == 1) {
                        p_add += (-2.25f - 0.04f * (h.target_len - 1)) + mb_P.char_p_fwd.step(next_sp_st, SP_SYM, next_sp_st);
                        next_p_node = 0; next_tl = 0; next_re = 0;
                        next_p2 = sl.is_period ? UINT32_MAX : h.prev_p_wid;
                        next_p1 = UINT32_MAX;
                    }
                    float base_sc = h.score + p_add;
                    if (base_sc < step_best - 11.5f) continue;
                    uint8_t k_acc = (ct + N_RUNES - p) % N_RUNES;
                    k_out_buf.clear();
                    adv_k_one(h.ks, base_sc, k_acc, t, k_out_buf);
                    for (const auto& kv : k_out_buf)
                        push_cand(JointHypF{next_p_node, next_p1, next_p2, next_sp_st, kv.first, kv.second, next_tl, next_re, ct}, orig_par, (uint8_t)p);
                    if (can_skip && base_sc + log_supp >= step_best - 11.5f) {
                        uint8_t k_bad = (h.prev_enc_c + N_RUNES - p) % N_RUNES;
                        k_mid_buf.clear();
                        adv_k_one(h.ks, base_sc + log_supp, k_bad, t, k_mid_buf);
                        k_out_buf.clear();
                        for (const auto& mid : k_mid_buf) if (mid.second >= step_best - 13.5f) adv_k_one(mid.first, mid.second, k_acc, t, k_out_buf);
                        for (const auto& kv : k_out_buf)
                            push_cand(JointHypF{next_p_node, next_p1, next_p2, next_sp_st, kv.first, kv.second, next_tl, next_re, ct}, orig_par, (uint8_t)p);
                    }
                }
            }
        };

        for (int hi = 0; hi < (int)beam.size(); ++hi) {
            const JointHypF& bh = beam[hi];
            if (bh.score < -13.5f) continue;
            if (j == 0) {
                const int Lp = sl.len;
                const int min_L = std::max(1, Lp - std::min(rf, 3));
                for (int Lt = min_L; Lt <= Lp; ++Lt) {
                    if (Lt <= MAX_WORD_LEN && ptries.by_len[Lt].nodes.size() > 1) {
                        JointHypF eh = bh; eh.p_node = 0; eh.target_len = (uint8_t)Lt; eh.rem_enc = (uint8_t)Lt;
                        expand_active_hyp(eh, hi);
                    }
                    if (Lt >= 3 || Lp > MAX_WORD_LEN || Lt == Lp) {
                        JointHypF oh = bh; oh.p_node = -1; oh.target_len = (uint8_t)Lt; oh.rem_enc = (uint8_t)Lt;
                        expand_active_hyp(oh, hi);
                    }
                }
            } else {
                expand_active_hyp(bh, hi);
            }
        }

        int nc = (int)cands.size(), keep = std::min(nc, beam_w);
        ord.resize(nc);
        for (int i = 0; i < nc; ++i) ord[i] = i;
        if (nc > beam_w)
            std::nth_element(ord.begin(), ord.begin() + beam_w, ord.end(), [&](int a, int b) { return cands[a].hyp.score > cands[b].hyp.score; });
        float bmx = NEG_INF;
        for (int i = 0; i < keep; ++i) bmx = std::max(bmx, cands[ord[i]].hyp.score);
        beam.resize(keep); back_parent[t].resize(keep); back_emit[t].resize(keep);
        for (int i = 0; i < keep; ++i) {
            const auto& ch = cands[ord[i]];
            beam[i] = ch.hyp; beam[i].score -= bmx;
            back_parent[t][i] = (uint16_t)ch.parent; back_emit[t][i] = ch.emit_p;
        }
    }

    int nbf = (int)beam.size();
    std::vector<int> f_ord(nbf);
    for (int i = 0; i < nbf; ++i) f_ord[i] = i;
    std::sort(f_ord.begin(), f_ord.end(), [&](int a, int b) { return beam[a].score > beam[b].score; });
    int best_i = f_ord[0], cur = best_i;
    std::vector<uint8_t> P_out(T, 0);
    for (int t = T - 1; t >= 0; --t) { P_out[t] = back_emit[t][cur]; cur = back_parent[t][cur]; }

    if (out_path_post) {
        out_path_post->assign(T, std::array<float, 30>{});
        for (int t = 0; t < T; ++t) (*out_path_post)[t].fill(NEG_INF);
        int Kp = std::min(nbf, 512);
        std::vector<int> curs(Kp); std::vector<float> wts(Kp);
        for (int k = 0; k < Kp; ++k) { curs[k] = f_ord[k]; wts[k] = beam[f_ord[k]].score - beam[best_i].score; }
        for (int t = T - 1; t >= 0; --t) {
            auto& pt = (*out_path_post)[t];
            for (int k = 0; k < Kp; ++k) {
                if (wts[k] < -16.0f) continue;
                int cidx = curs[k];
                uint8_t emp = back_emit[t][cidx];
                if (emp < 30) pt[emp] = logaddexp(pt[emp], wts[k]);
                curs[k] = back_parent[t][cidx];
            }
            float mx = NEG_INF;
            for (int p = 0; p < 30; ++p) mx = std::max(mx, pt[p]);
            for (int p = 0; p < 30; ++p) pt[p] = (pt[p] > -1e28f) ? std::max(pt[p] - mx, -7.5f) : -7.5f;
        }
    }
    return P_out;
}
