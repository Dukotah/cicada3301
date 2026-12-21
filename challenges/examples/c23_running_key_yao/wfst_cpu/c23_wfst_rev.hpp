#pragma once
#include "c23_wfst_beam.hpp"

namespace c23 {

static constexpr int N_RTAIL = 6; // 0=NONE, 1=H(8), 2=O(3), 3=G(6), 4=E(18), 5=A(24)
static constexpr uint8_t RTAIL_TO_RUNE[N_RTAIL] = {255, 8, 3, 6, 18, 24};

static inline int rune_to_rev_head_tc(uint8_t r0) {
    switch (r0) {
        case 8:  return 1;
        case 3:  return 2;
        case 6:  return 3;
        case 18: return 4;
        case 24: return 5;
        default: return 0;
    }
}

static inline bool digraph_rev_head_split(uint8_t r0, int& out_nrtc, uint8_t& out_rem_rune) {
    switch (r0) {
        case 22: out_nrtc = 2; out_rem_rune = 18; return true; // OE -> 'o' + E
        case 12: out_nrtc = 4; out_rem_rune = 3;  return true; // EO -> 'e' + O
        case 28: out_nrtc = 4; out_rem_rune = 24; return true; // EA -> 'e' + A
        case 25: out_nrtc = 5; out_rem_rune = 18; return true; // AE -> 'a' + E
        default: return false;
    }
}

static inline int rev_fuse_pair(uint8_t left_last_r, int rtc) {
    if (rtc == 1 && left_last_r == 16) return 2;
    if (rtc == 2 && left_last_r == 18) return 12;
    if (rtc == 3 && left_last_r == 9)  return 21;
    if (rtc == 4 && left_last_r == 3)  return 22;
    if (rtc == 4 && left_last_r == 24) return 25;
    if (rtc == 5 && left_last_r == 18) return 28;
    if (rtc == 5 && left_last_r == 10) return 27;
    return -1;
}

static inline uint8_t compute_rev_fuse_mask(uint8_t left_last_r) {
    uint8_t m = 0;
    for (int rtc = 1; rtc < N_RTAIL; ++rtc) if (rev_fuse_pair(left_last_r, rtc) >= 0) m |= (1 << rtc);
    return m;
}

struct PWfstTriesRev {
    PWfstTries::LenTrie by_len[MAX_WORD_LEN + 1];

    void build(const ModelBundle& mb, const std::vector<float>* custom_uni = nullptr) {
        for (int L = 1; L <= MAX_WORD_LEN; ++L) {
            auto& lt = by_len[L];
            lt.nodes.clear();
            lt.nodes.emplace_back();
            for (uint32_t wid : mb.words_by_len[L]) {
                const WordEntry& we = mb.words[wid];
                float lu = custom_uni ? (*custom_uni)[wid] : we.log_uni;
                if (lu <= -1e20f) continue;
                int cur = 0;
                for (int j = L - 1; j >= 0; --j) {
                    uint8_t r = we.runes[j];
                    int nxt = lt.nodes[cur].child[r];
                    if (nxt < 0) {
                        nxt = (int)lt.nodes.size();
                        lt.nodes[cur].child[r] = nxt;
                        lt.nodes[cur].child_mask |= (1u << r);
                        lt.nodes.emplace_back();
                    }
                    cur = nxt;
                }
                lt.nodes[cur].leaf_wid = wid;
                lt.nodes[cur].Z = lu;
            }
            if (lt.nodes.size() > 1) PWfstTries::compute_Z(lt, 0);
            else lt.nodes[0].Z = -10.0f;
        }
    }
};

struct KWfstTriesRev {
    KWfstTries::SubTrie sub[N_RTAIL];

    void build(const ModelBundle& mb, const std::vector<float>* custom_uni = nullptr) {
        const uint32_t NW = (uint32_t)mb.words.size();
        for (int rtc = 0; rtc < N_RTAIL; ++rtc) {
            auto& st = sub[rtc];
            st.nodes.clear();
            st.nodes.emplace_back();
            std::vector<std::vector<KWfstTries::Term>> nterms(1);
            uint8_t emit[MAX_WORD_LEN + 4];

            auto insert_seq = [&](const uint8_t* seq, int elen, uint32_t wid, int nrtc, uint8_t fmask, float lu) {
                int cur = 0;
                for (int i = 0; i < elen; ++i) {
                    uint8_t r = seq[i];
                    int nxt = st.nodes[cur].child[r];
                    if (nxt < 0) {
                        nxt = (int)st.nodes.size();
                        st.nodes[cur].child[r] = nxt;
                        st.nodes[cur].child_mask |= (1u << r);
                        st.nodes.emplace_back();
                        nterms.emplace_back();
                    }
                    cur = nxt;
                }
                nterms[cur].push_back(KWfstTries::Term{wid, (uint8_t)nrtc, fmask, lu});
            };

            for (uint32_t wid = 0; wid < NW; ++wid) {
                const WordEntry& we = mb.words[wid];
                float lu = custom_uni ? (*custom_uni)[wid] : we.log_uni;
                if (lu <= -1e20f) continue;
                int L = we.len;
                uint8_t last_r = we.runes[L - 1];
                uint8_t rfmask = compute_rev_fuse_mask(last_r);
                if (rtc > 0 && !(rfmask & (1 << rtc))) continue;

                int elen = 0, nrtc = 0;
                if (rtc == 0) {
                    nrtc = rune_to_rev_head_tc(we.runes[0]);
                    int stop_idx = (nrtc > 0) ? 1 : 0;
                    for (int i = L - 1; i >= stop_idx; --i) emit[elen++] = we.runes[i];
                    insert_seq(emit, elen, wid, nrtc, rfmask, lu);

                    int sp_nrtc = 0; uint8_t rem_r = 0;
                    if (digraph_rev_head_split(we.runes[0], sp_nrtc, rem_r)) {
                        int el2 = 0;
                        for (int i = L - 1; i >= 1; --i) emit[el2++] = we.runes[i];
                        emit[el2++] = rem_r;
                        insert_seq(emit, el2, wid, sp_nrtc, (uint8_t)(rfmask | 0x80u), lu);
                    }
                } else {
                    int fd = rev_fuse_pair(last_r, rtc);
                    emit[elen++] = (uint8_t)fd;
                    if (L == 1) {
                        insert_seq(emit, elen, wid, 0, rfmask, lu);
                    } else {
                        nrtc = rune_to_rev_head_tc(we.runes[0]);
                        int stop_idx = (nrtc > 0) ? 1 : 0;
                        for (int i = L - 2; i >= stop_idx; --i) emit[elen++] = we.runes[i];
                        insert_seq(emit, elen, wid, nrtc, rfmask, lu);

                        int sp_nrtc = 0; uint8_t rem_r = 0;
                        if (digraph_rev_head_split(we.runes[0], sp_nrtc, rem_r)) {
                            int el2 = 1;
                            for (int i = L - 2; i >= 1; --i) emit[el2++] = we.runes[i];
                            emit[el2++] = rem_r;
                            insert_seq(emit, el2, wid, sp_nrtc, (uint8_t)(rfmask | 0x80u), lu);
                        }
                    }
                }
            }
            st.terms.clear();
            for (size_t u = 0; u < st.nodes.size(); ++u) {
                st.nodes[u].term_start = (uint32_t)st.terms.size();
                st.nodes[u].term_count = (uint32_t)nterms[u].size();
                for (const auto& tw : nterms[u]) st.terms.push_back(tw);
            }
            KWfstTries::compute_Z(st, 0);
        }
    }
};

template <typename CipherT>
static std::vector<uint8_t> run_joint_wfst_beam_rev(
    const ModelBundle& mb,
    const PWfstTriesRev& ptries_rev,
    const KWfstTriesRev& ktries_rev,
    const FastBigramHash& bghash,
    const FastTrigramHash& tghash,
    const CipherT& pc,
    float supp,
    const std::vector<std::array<float, N_RUNES>>& L_guide,
    int beam_w,
    float w_guide,
    std::vector<std::array<float, N_RUNES>>* out_path_post = nullptr,
    bool cross_lang_key = false)
{
    const int T = (int)pc.C.size();
    const int M = (int)pc.slots.size();
    const bool has_skip = (supp > 1e-6f);
    const float log_supp = has_skip ? std::log(supp) : NEG_INF;
    const float log_1msupp = has_skip ? std::log(1.0f - supp) : 0.0f;

    const float WP_WORD = 0.93f;
    const float WP_CHAR = 0.07f;
    const float WK_WORD = cross_lang_key ? 0.34f : 0.76f;
    const float WK_CHAR = cross_lang_key ? 0.66f : 0.24f;
    const float K_OOV_PEN = cross_lang_key ? -0.90f : -2.45f;

    std::vector<int> slot_of_t(T, 0), pos_in_slot(T, 0);
    for (int m = 0; m < M; ++m) {
        for (int j = 0; j < pc.slots[m].len; ++j) {
            slot_of_t[pc.slots[m].start + j] = m;
            pos_in_slot[pc.slots[m].start + j] = j;
        }
    }

    auto emit_k_rev_completions_and_eps = [&](const KStreamState& base_ks, float base_sc,
                                              int next_sub, uint32_t completed_wid, uint32_t old_right1_k,
                                              uint8_t must_fuse_flag,
                                              std::vector<std::pair<KStreamState, float>>& out_ks) {
        KStreamState s1 = base_ks;
        s1.k_sub = (uint8_t)next_sub;
        s1.k_node = 0;
        s1.prev2_k_wid = old_right1_k;
        s1.prev_k_wid = completed_wid;
        s1.forbid_tc = must_fuse_flag;
        out_ks.emplace_back(s1, base_sc);

        if (next_sub == 0) {
            const auto& rnode = ktries_rev.sub[0].nodes[0];
            for (uint32_t ti = 0; ti < rnode.term_count; ++ti) {
                const auto& tw = ktries_rev.sub[0].terms[rnode.term_start + ti];
                if (tw.next_tc == 0) continue;
                float bg = rev_word_lm_delta(mb, bghash, tghash, tw.wid, completed_wid, old_right1_k);
                float sc_eps = base_sc + WK_WORD * (tw.log_uni + bg);
                KStreamState se = s1;
                se.k_sub = tw.next_tc;
                se.k_node = 0;
                se.prev2_k_wid = completed_wid;
                se.prev_k_wid = tw.wid;
                se.forbid_tc = (uint8_t)(tw.fuse_mask & 0x80u);
                out_ks.emplace_back(se, sc_eps);
            }
        }
    };

    std::vector<std::pair<KStreamState, float>> k_mid_buf, k_out_buf;
    k_mid_buf.reserve(16);
    k_out_buf.reserve(32);

    auto advance_k_rev_one_raw = [&](const KStreamState& ks, float sc_in, uint8_t r_raw, int t_pos,
                                     std::vector<std::pair<KStreamState, float>>& out) {
        uint32_t next_ck;
        float char_lp = mb.char_k_rev.step(ks.st_k_char, r_raw, next_ck);
        float c_add = WK_CHAR * char_lp;
        bool near_edge = (t_pos < 8 || t_pos >= T - 8);

        auto step_in_subtrie = [&](int sub_id, int node_id, uint32_t right1_w, uint32_t right2_w, uint8_t forb, float base_s) {
            const auto& st = ktries_rev.sub[sub_id];
            int nxt = st.nodes[node_id].child[r_raw];
            if (nxt < 0) return;
            const auto& nnd = st.nodes[nxt];
            float w_push = WK_WORD * (nnd.Z - st.nodes[node_id].Z);
            float sc_nxt = base_s + w_push + c_add;

            if (nnd.child_mask != 0) {
                KStreamState kn{nxt, right1_w, right2_w, next_ck, (uint8_t)sub_id, forb};
                out.emplace_back(kn, sc_nxt);
            }
            for (uint32_t ti = 0; ti < nnd.term_count; ++ti) {
                const auto& tw = st.terms[nnd.term_start + ti];
                uint8_t clean_fmask = (uint8_t)(tw.fuse_mask & 0x7Fu);
                uint8_t clean_forb  = (uint8_t)(forb & 0x7Fu);
                if (clean_forb > 0 && sub_id == 0 && (clean_fmask & (1 << clean_forb))) continue;
                float comp = WK_WORD * ((tw.log_uni - nnd.Z + st.nodes[0].Z)
                             + rev_word_lm_delta(mb, bghash, tghash, tw.wid, right1_w, right2_w));
                KStreamState kb{0, tw.wid, right1_w, next_ck, 0, 0};
                emit_k_rev_completions_and_eps(kb, sc_nxt + comp, tw.next_tc, tw.wid, right1_w,
                                               (uint8_t)(tw.fuse_mask & 0x80u), out);
            }
        };

        if (ks.k_sub == 0) {
            step_in_subtrie(0, ks.k_node, ks.prev_k_wid, ks.prev2_k_wid, ks.forbid_tc, sc_in);
            if (ks.k_node == 0) {
                float entry_pen = near_edge ? -0.25f : K_OOV_PEN;
                float sc_oov = sc_in + entry_pen + char_lp;
                KStreamState ko{0, UINT32_MAX, ks.prev_k_wid, next_ck, 7, 0};
                out.emplace_back(ko, sc_oov);
                KStreamState kb{0, UINT32_MAX, ks.prev_k_wid, next_ck, 0, 0};
                emit_k_rev_completions_and_eps(kb, sc_oov - 0.15f, 0, UINT32_MAX, ks.prev_k_wid, 0, out);
            }
        } else if (ks.k_sub >= 1 && ks.k_sub < N_RTAIL) {
            int rtc = ks.k_sub;
            if (ks.k_node > 0) {
                step_in_subtrie(rtc, ks.k_node, ks.prev_k_wid, ks.prev2_k_wid, 0, sc_in);
            } else {
                step_in_subtrie(rtc, 0, ks.prev_k_wid, ks.prev2_k_wid, 0, sc_in);
                if (!(ks.forbid_tc & 0x80u) && r_raw == RTAIL_TO_RUNE[rtc]) {
                    float sc_fl = sc_in + c_add;
                    KStreamState kf{0, ks.prev_k_wid, ks.prev2_k_wid, next_ck, 0, (uint8_t)rtc};
                    out.emplace_back(kf, sc_fl);
                    const auto& rnode = ktries_rev.sub[0].nodes[0];
                    for (uint32_t ti = 0; ti < rnode.term_count; ++ti) {
                        const auto& tw = ktries_rev.sub[0].terms[rnode.term_start + ti];
                        uint8_t clean_fmask = (uint8_t)(tw.fuse_mask & 0x7Fu);
                        if (tw.next_tc == 0 || (clean_fmask & (1 << rtc))) continue;
                        float bg = rev_word_lm_delta(mb, bghash, tghash, tw.wid, ks.prev_k_wid, ks.prev2_k_wid);
                        KStreamState ke{0, tw.wid, ks.prev_k_wid, next_ck, tw.next_tc, (uint8_t)(tw.fuse_mask & 0x80u)};
                        out.emplace_back(ke, sc_fl + WK_WORD * (tw.log_uni + bg));
                    }
                }
            }
        } else {
            float cont_pen = near_edge ? -0.04f : -0.16f;
            float sc_oov = sc_in + cont_pen + char_lp;
            KStreamState ko{0, UINT32_MAX, ks.prev2_k_wid, next_ck, 7, 0};
            out.emplace_back(ko, sc_oov);
            KStreamState kb{0, UINT32_MAX, ks.prev2_k_wid, next_ck, 0, 0};
            emit_k_rev_completions_and_eps(kb, sc_oov, 0, UINT32_MAX, ks.prev2_k_wid, 0, out);
        }
    };

    std::vector<JointHyp> beam;
    beam.reserve(beam_w);
    {
        JointHyp init{};
        init.p_node = 0;
        init.prev_p_wid = UINT32_MAX;
        init.prev2_p_wid = UINT32_MAX;
        init.st_p_char = mb.char_p_rev.root_ctx_child[SP_SYM];
        init.ks = KStreamState{0, UINT32_MAX, UINT32_MAX, 0u, 7, 0};
        init.score = 0.0f;
        beam.push_back(init);

        std::vector<std::pair<KStreamState, float>> init_ks;
        emit_k_rev_completions_and_eps(KStreamState{0, UINT32_MAX, UINT32_MAX, 0u, 0, 0},
                                       0.0f, 0, UINT32_MAX, UINT32_MAX, 0, init_ks);
        for (const auto& kv : init_ks) {
            JointHyp h = init;
            h.ks = kv.first;
            h.score = kv.second;
            beam.push_back(h);
        }
    }

    std::vector<std::vector<uint16_t>> back_parent(T);
    std::vector<std::vector<uint8_t>> back_emit(T);

    uint32_t hcap = 1;
    while ((int)hcap < std::max(262144, beam_w * 64)) hcap <<= 1;
    const uint32_t hmask = hcap - 1;
    std::vector<uint64_t> h_key(hcap, UINT64_MAX);
    std::vector<uint32_t> h_idx(hcap, 0);
    std::vector<uint32_t> touched;
    touched.reserve(beam_w * 16);

    struct CandHyp {
        JointHyp hyp;
        int32_t parent;
        uint8_t emit_p;
    };
    std::vector<CandHyp> cands;
    cands.reserve(beam_w * 16);

    float step_best = NEG_INF;
    auto push_cand = [&](const JointHyp& nh, int32_t par, uint8_t emp) {
        if (nh.score < step_best - 14.5f) return;
        if (nh.score > step_best) step_best = nh.score;

        uint64_t key = (uint64_t)(uint32_t)(nh.p_node + 2);
        key = key * 1315423911ULL + ((uint64_t)nh.prev_p_wid + 2ULL);
        key = key * 2654435761ULL + (((uint64_t)nh.ks.forbid_tc << 28) | ((uint64_t)nh.ks.k_sub << 24) | (uint32_t)nh.ks.k_node);
        key = key * 11400714819323198485ULL + ((uint64_t)nh.ks.prev_k_wid + 2ULL);
        if (nh.p_node < 0) key ^= ((uint64_t)nh.st_p_char * 0x9E3779B97F4A7C15ULL);
        if (nh.ks.k_sub == 7) key ^= ((uint64_t)nh.ks.st_k_char * 0xBF58476D1CE4E5B9ULL);
        if (key == UINT64_MAX) key = 1234567ULL;

        uint32_t h = (uint32_t)((key * 11400714819323198485ULL) >> 32) & hmask;
        while (true) {
            if (h_key[h] == key) {
                uint32_t idx = h_idx[h];
                if (nh.score > cands[idx].hyp.score) {
                    cands[idx].hyp = nh;
                    cands[idx].parent = par;
                    cands[idx].emit_p = emp;
                }
                return;
            }
            if (h_key[h] == UINT64_MAX) {
                if (touched.size() + 64 >= hcap) return;
                uint32_t idx = (uint32_t)cands.size();
                h_key[h] = key;
                h_idx[h] = idx;
                touched.push_back(h);
                cands.push_back(CandHyp{nh, par, emp});
                return;
            }
            h = (h + 1) & hmask;
        }
    };

    float lpp_buf[30];
    uint32_t nsp_buf[30];
    std::vector<int> ord;
    ord.reserve(beam_w * 16);

    for (int s = 0; s < T; ++s) {
        const int t = T - 1 - s;
        const int m = slot_of_t[t];
        const int j = pos_in_slot[t];
        const auto& sl = pc.slots[m];
        const int L = sl.len;
        const bool is_first_rev = (j == L - 1);
        const bool is_last_rev  = (j == 0);
        const uint8_t ct = pc.C[t];
        const bool can_skip = has_skip && (t >= 1);
        const uint8_t cprev = (t >= 1) ? pc.C[t - 1] : 255;
        const float dbl_pen = (can_skip && ct == cprev) ? log_1msupp : 0.0f;
        const auto& guide = L_guide[t];

        float g_clamped[N_RUNES];
        for (int p = 0; p < N_RUNES; ++p) g_clamped[p] = w_guide * std::max(guide[p], -5.5f);

        step_best = NEG_INF;
        cands.clear();
        for (uint32_t h : touched) h_key[h] = UINT64_MAX;
        touched.clear();

        const bool has_ptrie = (L <= MAX_WORD_LEN && ptries_rev.by_len[L].nodes.size() > 1);
        const auto* lt = has_ptrie ? &ptries_rev.by_len[L] : nullptr;

        for (int hi = 0; hi < (int)beam.size(); ++hi) {
            const JointHyp& h = beam[hi];
            if (h.score < -13.5f) continue;

            mb.char_p_rev.expand(h.st_p_char, lpp_buf, nsp_buf);

            if (lt && h.p_node >= 0) {
                const auto& pnd = lt->nodes[h.p_node];
                uint32_t pm = pnd.child_mask;
                while (pm) {
                    int p = ctz32(pm);
                    pm &= (pm - 1);
                    int pnxt = pnd.child[p];
                    const auto& cnd = lt->nodes[pnxt];

                    uint32_t next_sp_st = nsp_buf[p];
                    float p_word_part = is_first_rev ? cnd.Z : (cnd.Z - pnd.Z);
                    float p_char_part = lpp_buf[p];
                    int32_t next_p_node = pnxt;
                    uint32_t next_right1_p = h.prev_p_wid;
                    uint32_t next_right2_p = h.prev2_p_wid;

                    if (is_last_rev) {
                        uint32_t wid = cnd.leaf_wid;
                        const WordEntry& we = mb.words[wid];
                        if (m == 0 || sl.is_sent_start) {
                            p_word_part += (we.log_sent_start - we.log_uni);
                        }
                        if (!sl.is_period && h.prev_p_wid != UINT32_MAX) {
                            p_word_part += rev_word_lm_delta(mb, bghash, tghash, wid, h.prev_p_wid, h.prev2_p_wid);
                        }
                        p_word_part += (sl.is_period ? we.log_period_bonus : we.log_hyphen_bonus);
                        if (t > 0) p_char_part += mb.char_p_rev.step(next_sp_st, SP_SYM, next_sp_st);
                        next_p_node = 0;
                        next_right2_p = sl.is_sent_start ? UINT32_MAX : (sl.is_period ? UINT32_MAX : h.prev_p_wid);
                        next_right1_p = sl.is_sent_start ? UINT32_MAX : wid;
                    }

                    float p_add = WP_WORD * p_word_part + WP_CHAR * p_char_part + g_clamped[p] + dbl_pen;
                    float base_sc = h.score + p_add;
                    if (base_sc < step_best - 11.5f) continue;

                    uint8_t k_acc = (ct + N_RUNES - p) % N_RUNES;
                    k_out_buf.clear();
                    advance_k_rev_one_raw(h.ks, base_sc, k_acc, t, k_out_buf);
                    for (const auto& kv : k_out_buf) {
                        JointHyp nh{next_p_node, next_right1_p, next_right2_p, next_sp_st, kv.first, kv.second};
                        push_cand(nh, hi, (uint8_t)p);
                    }

                    if (can_skip && base_sc + log_supp >= step_best - 11.5f) {
                        uint8_t k_bad = (cprev + N_RUNES - p) % N_RUNES;
                        k_mid_buf.swap(k_out_buf);
                        k_out_buf.clear();
                        for (const auto& mid : k_mid_buf) {
                            if (mid.second + log_supp < step_best - 13.5f) continue;
                            advance_k_rev_one_raw(mid.first, mid.second + log_supp, k_bad, t, k_out_buf);
                        }
                        for (const auto& kv : k_out_buf) {
                            JointHyp nh{next_p_node, next_right1_p, next_right2_p, next_sp_st, kv.first, kv.second};
                            push_cand(nh, hi, (uint8_t)p);
                        }
                    }
                }
            }

            if ((is_first_rev && h.p_node == 0) || (!is_first_rev && h.p_node == -1)) {
                float best_cp = NEG_INF;
                for (int p = 0; p < N_RUNES; ++p) best_cp = std::max(best_cp, lpp_buf[p]);

                for (int p = 0; p < N_RUNES; ++p) {
                    if (lpp_buf[p] < best_cp - 6.5f && guide[p] < -4.0f) continue;

                    uint32_t next_sp_st = nsp_buf[p];
                    float p_add = lpp_buf[p] + g_clamped[p] + dbl_pen;
                    int32_t next_p_node = -1;
                    uint32_t next_right1_p = h.prev_p_wid;
                    uint32_t next_right2_p = h.prev2_p_wid;

                    if (is_last_rev) {
                        p_add += (-2.30f - 0.04f * (L - 1));
                        if (t > 0) p_add += mb.char_p_rev.step(next_sp_st, SP_SYM, next_sp_st);
                        next_p_node = 0;
                        next_right2_p = sl.is_sent_start ? UINT32_MAX : (sl.is_period ? UINT32_MAX : h.prev_p_wid);
                        next_right1_p = UINT32_MAX;
                    }

                    float base_sc = h.score + p_add;
                    if (base_sc < step_best - 11.5f) continue;

                    uint8_t k_acc = (ct + N_RUNES - p) % N_RUNES;
                    k_out_buf.clear();
                    advance_k_rev_one_raw(h.ks, base_sc, k_acc, t, k_out_buf);
                    for (const auto& kv : k_out_buf) {
                        JointHyp nh{next_p_node, next_right1_p, next_right2_p, next_sp_st, kv.first, kv.second};
                        push_cand(nh, hi, (uint8_t)p);
                    }
                    if (can_skip && base_sc + log_supp >= step_best - 11.5f) {
                        uint8_t k_bad = (cprev + N_RUNES - p) % N_RUNES;
                        k_mid_buf.swap(k_out_buf);
                        k_out_buf.clear();
                        for (const auto& mid : k_mid_buf) {
                            if (mid.second + log_supp < step_best - 13.5f) continue;
                            advance_k_rev_one_raw(mid.first, mid.second + log_supp, k_bad, t, k_out_buf);
                        }
                        for (const auto& kv : k_out_buf) {
                            JointHyp nh{next_p_node, next_right1_p, next_right2_p, next_sp_st, kv.first, kv.second};
                            push_cand(nh, hi, (uint8_t)p);
                        }
                    }
                }
            }
        }

        if (cands.empty() && !beam.empty()) {
            const JointHyp& hb = beam[0];
            uint32_t next_sp_st = 0;
            mb.char_p_rev.step(hb.st_p_char, 0, next_sp_st);
            if (is_last_rev && t > 0) mb.char_p_rev.step(next_sp_st, SP_SYM, next_sp_st);
            int32_t next_p_node = is_last_rev ? 0 : -1;
            KStreamState ko{0, UINT32_MAX, hb.ks.prev2_k_wid, 0u, 7, 0};
            JointHyp nh{next_p_node, UINT32_MAX, is_last_rev ? hb.prev_p_wid : hb.prev2_p_wid, next_sp_st, ko, hb.score - 20.0f};
            cands.push_back(CandHyp{nh, 0, 0});
        }

        int nc = (int)cands.size();
        int keep = std::min(nc, beam_w);
        ord.resize(nc);
        for (int i = 0; i < nc; ++i) ord[i] = i;
        if (nc > beam_w) {
            std::nth_element(ord.begin(), ord.begin() + beam_w, ord.end(), [&](int a, int b) {
                return cands[a].hyp.score > cands[b].hyp.score;
            });
        }
        float bmx = NEG_INF;
        for (int i = 0; i < keep; ++i) bmx = std::max(bmx, cands[ord[i]].hyp.score);

        beam.resize(keep);
        back_parent[s].resize(keep);
        back_emit[s].resize(keep);
        for (int i = 0; i < keep; ++i) {
            const auto& ch = cands[ord[i]];
            beam[i] = ch.hyp;
            beam[i].score -= bmx;
            back_parent[s][i] = (uint16_t)ch.parent;
            back_emit[s][i] = ch.emit_p;
        }
    }

    int nb_final = (int)beam.size();
    std::vector<int> f_ord(nb_final);
    for (int i = 0; i < nb_final; ++i) f_ord[i] = i;
    std::sort(f_ord.begin(), f_ord.end(), [&](int a, int b) { return beam[a].score > beam[b].score; });

    int best_i = f_ord[0];
    std::vector<uint8_t> P_out(T, 0);
    int cur = best_i;
    for (int s = T - 1; s >= 0; --s) {
        int t = T - 1 - s;
        P_out[t] = back_emit[s][cur];
        cur = back_parent[s][cur];
    }

    if (out_path_post) {
        out_path_post->assign(T, std::array<float, N_RUNES>{});
        for (int t = 0; t < T; ++t) (*out_path_post)[t].fill(NEG_INF);
        int K_paths = std::min(nb_final, 512);
        std::vector<int> curs(K_paths);
        std::vector<float> weights(K_paths);
        for (int k = 0; k < K_paths; ++k) {
            curs[k] = f_ord[k];
            weights[k] = beam[f_ord[k]].score - beam[best_i].score;
        }
        for (int s = T - 1; s >= 0; --s) {
            int t = T - 1 - s;
            auto& post_t = (*out_path_post)[t];
            for (int k = 0; k < K_paths; ++k) {
                if (weights[k] < -16.0f) continue;
                int cidx = curs[k];
                uint8_t emp = back_emit[s][cidx];
                post_t[emp] = logaddexp(post_t[emp], weights[k]);
                curs[k] = back_parent[s][cidx];
            }
            float mx = NEG_INF;
            for (int p = 0; p < N_RUNES; ++p) mx = std::max(mx, post_t[p]);
            for (int p = 0; p < N_RUNES; ++p) {
                post_t[p] = (post_t[p] > -1e28f) ? std::max(post_t[p] - mx, -7.5f) : -7.5f;
            }
        }
    }
    return P_out;
}

} // namespace c23
