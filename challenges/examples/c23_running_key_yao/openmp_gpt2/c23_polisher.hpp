// c23_polisher.hpp - Stage 3 (v6): 32-Core Parallel Bidirectional (Fwd+Rev) Full-160k-Lexicon + OOV-Synth Polisher
#pragma once

#include "c23_word_beam.hpp"
#include "c23_oov_synth.hpp"

struct PolKMicro {
    uint64_t kctx6;
    int32_t trie;
    uint32_t prev_kwid;
    float sc;
};

static inline void pol_step_letter_dir(
    const C23Models &M,
    bool backward,
    bool allow_prefix_cut,
    int32_t u,
    uint32_t prev_kwid,
    uint8_t a,
    float base_sc,
    uint64_t kctx6,
    float w_trie,
    PolKMicro *out_buf,
    int &out_n,
    int max_cap
) {
    if (out_n + 4 > max_cap) return;
    const int start_n = out_n;
    const auto &KT = backward ? M.trie_rev : M.trie_fwd;
    const float rootZ = KT.logZ[0];
    int32_t ch = KT.child[u][a];
    if (ch >= 0) {
        float dl = KT.logZ[ch] - KT.logZ[u];
        out_buf[out_n++] = {kctx6, ch, prev_kwid, base_sc + w_trie * dl};
    }
    if (u != 0 && KT.word_logp[u] > -1e8f) {
        int32_t c0 = KT.child[0][a];
        if (c0 >= 0) {
            uint32_t kw = KT.word_wid[u];
            float kw_bg = 0.0f;
            if (prev_kwid < M.num_words && kw < M.num_words) {
                if (!backward) {
                    kw_bg = 0.56f * (M.word_bigram_logp(prev_kwid, kw) - M.ug_logp[kw]);
                } else {
                    kw_bg = 0.56f * (M.word_bigram_logp(kw, prev_kwid) - M.ug_logp[prev_kwid]);
                }
            }
            float dl = (KT.word_logp[u] - KT.logZ[u]) + kw_bg + (KT.logZ[c0] - rootZ);
            out_buf[out_n++] = {kctx6, c0, kw, base_sc + w_trie * dl};
        }
    } else if (allow_prefix_cut && u != 0) {
        int32_t c0 = KT.child[0][a];
        if (c0 >= 0) {
            float dl = -1.15f + (KT.logZ[c0] - rootZ);
            out_buf[out_n++] = {kctx6, c0, M.sent_id, base_sc + w_trie * dl};
        }
    }
    if (out_n == start_n) {
        int32_t c0 = KT.child[0][a];
        int32_t nxt = (c0 >= 0) ? c0 : 0;
        out_buf[out_n++] = {kctx6, nxt, M.sent_id, base_sc + w_trie * KT.fallback_logp[a]};
    }
}

static inline void pol_step_rune_dir(
    const C23Models &M,
    bool backward,
    bool allow_prefix_cut,
    const PolKMicro &in_st,
    uint8_t krune,
    float add_char_lp,
    uint64_t next_kctx6,
    float w_trie,
    PolKMicro *out_buf,
    int &out_n,
    int max_cap
) {
    const auto &rl = M.rune_let[krune];
    if (rl.n == 1) {
        pol_step_letter_dir(M, backward, allow_prefix_cut, in_st.trie, in_st.prev_kwid, rl.l0, in_st.sc + add_char_lp, next_kctx6, w_trie, out_buf, out_n, max_cap);
    } else {
        uint8_t first_let = backward ? rl.l1 : rl.l0;
        uint8_t second_let = backward ? rl.l0 : rl.l1;
        PolKMicro mid[24];
        int mid_n = 0;
        pol_step_letter_dir(M, backward, allow_prefix_cut, in_st.trie, in_st.prev_kwid, first_let, in_st.sc + add_char_lp, next_kctx6, w_trie, mid, mid_n, 24);
        for (int i = 0; i < mid_n; i++) {
            pol_step_letter_dir(M, backward, allow_prefix_cut, mid[i].trie, mid[i].prev_kwid, second_let, mid[i].sc, next_kctx6, w_trie, out_buf, out_n, max_cap);
        }
    }
}

// Pure const-override symmetric (Forward + Backward) two-sided window evaluation (100% thread-safe, zero P mutation!)
static inline float eval_two_sided_sym(
    const C23Models &M,
    const std::vector<uint8_t> &C,
    const std::vector<uint8_t> &mark,
    const std::vector<C23CipherWord> &words,
    float supp,
    const std::vector<uint8_t> &P,
    const std::vector<uint32_t> &wids,
    const std::vector<float> &oov_lps,
    int m0,
    int m1,
    int ov_m0,
    const C23SlotCand *ov_c0,
    int ov_m1 = -1,
    const C23SlotCand *ov_c1 = nullptr,
    int ov_m2 = -1,
    const C23SlotCand *ov_c2 = nullptr
) {
    const int T = static_cast<int>(C.size());
    const int NW = static_cast<int>(words.size());
    const bool use_skip = (supp > 1e-6f);
    const float log_supp = use_skip ? std::log(supp) : -1e9f;
    const float log_keep = use_skip ? std::log(1.0f - supp) : 0.0f;

    const int s_ov0 = (ov_m0 >= 0) ? words[ov_m0].start : -1;
    const int e_ov0 = (ov_m0 >= 0) ? (s_ov0 + words[ov_m0].len) : -1;
    const int s_ov1 = (ov_m1 >= 0) ? words[ov_m1].start : -1;
    const int e_ov1 = (ov_m1 >= 0) ? (s_ov1 + words[ov_m1].len) : -1;
    const int s_ov2 = (ov_m2 >= 0) ? words[ov_m2].start : -1;
    const int e_ov2 = (ov_m2 >= 0) ? (s_ov2 + words[ov_m2].len) : -1;

    auto get_wid = [&](int m) -> uint32_t {
        if (m == ov_m0) return ov_c0->wid;
        if (m == ov_m1) return ov_c1->wid;
        if (m == ov_m2) return ov_c2->wid;
        return wids[m];
    };
    auto get_oov = [&](int m) -> float {
        if (m == ov_m0) return ov_c0->oov_ug_lp;
        if (m == ov_m1) return ov_c1->oov_ug_lp;
        if (m == ov_m2) return ov_c2->oov_ug_lp;
        return oov_lps[m];
    };
    auto get_p = [&](int t) -> uint8_t {
        if (t >= s_ov0 && t < e_ov0) return ov_c0->runes[t - s_ov0];
        if (t >= s_ov1 && t < e_ov1) return ov_c1->runes[t - s_ov1];
        if (t >= s_ov2 && t < e_ov2) return ov_c2->runes[t - s_ov2];
        return P[t];
    };

    constexpr float W_PW = 0.85f;
    constexpr float W_PC = 0.46f;
    constexpr float W_KC = 0.77f;
    constexpr float W_KT = 0.58f;

    // 1. Exact Two-Sided Plaintext Word Bigram + Trigram Score across m = m0 .. min(NW-1, m1+2)
    float pw_tot = 0.0f;
    int mw_hi = std::min(NW - 1, m1 + 2);
    for (int m = m0; m <= mw_hi; m++) {
        uint32_t w = get_wid(m);
        bool is_ss = (words[m].sent_start != 0);
        if (w < M.num_words) {
            if (m == 0 || is_ss) {
                pw_tot += 0.65f * M.ss_logp[w] + 0.35f * M.word_bigram_logp(M.sent_id, w);
            } else {
                uint32_t wm1 = get_wid(m - 1);
                if (wm1 < M.num_words) {
                    pw_tot += M.word_bigram_logp(wm1, w);
                    if (m >= 2 && words[m - 1].sent_start == 0) {
                        uint32_t wm2 = get_wid(m - 2);
                        if (wm2 < M.num_words) pw_tot += M.word_trigram_bonus(wm2, wm1, w);
                    }
                } else {
                    pw_tot += M.ug_logp[w] - 0.5f;
                }
            }
        } else {
            uint32_t wm1 = (m > 0) ? get_wid(m - 1) : M.sent_id;
            uint32_t pw = (m > 0 && !is_ss && wm1 <= M.num_words) ? wm1 : M.sent_id;
            pw_tot += M.alpha_logp[pw] + get_oov(m);
        }
    }

    // 2. Symmetric Forward + Backward Order-7 Plaintext Char Score across [s0 - 10 .. s1_end + 10)
    int s0 = words[m0].start;
    int s1_end = words[m1].start + words[m1].len;
    int t_p0 = std::max(0, s0 - 10);
    int t_p1 = std::min(T, s1_end + 10);

    uint64_t pctx_f = C23Models::MP6 - 1ULL;
    float pc_fwd = 0.0f;
    for (int t = t_p0; t < t_p1; t++) {
        if (t > 0 && mark[t] != 0) {
            if (t >= s0 - 1) pc_fwd += M.plain7_fwd.logp_plain(pctx_f, 29, M.lm_plain5);
            pctx_f = (pctx_f * 30ULL + 29ULL) % C23Models::MP6;
        }
        uint8_t p = get_p(t);
        if (t >= s0 - 1) pc_fwd += M.plain7_fwd.logp_plain(pctx_f, p, M.lm_plain5);
        pctx_f = (pctx_f * 30ULL + p) % C23Models::MP6;
    }
    if (t_p1 == T || (t_p1 < T && mark[t_p1] != 0)) {
        pc_fwd += M.plain7_fwd.logp_plain(pctx_f, 29, M.lm_plain5);
    }

    uint64_t pctx_b = C23Models::MP6 - 1ULL;
    float pc_bwd = 0.0f;
    for (int t = t_p1 - 1; t >= t_p0; t--) {
        if (t < T - 1 && mark[t + 1] != 0) {
            if (t <= s1_end) pc_bwd += M.plain7_rev.logp_plain(pctx_b, 29, M.lm_plain5_rev);
            pctx_b = (pctx_b * 30ULL + 29ULL) % C23Models::MP6;
        }
        uint8_t p = get_p(t);
        if (t <= s1_end) pc_bwd += M.plain7_rev.logp_plain(pctx_b, p, M.lm_plain5_rev);
        pctx_b = (pctx_b * 30ULL + p) % C23Models::MP6;
    }
    if (t_p0 == 0 || mark[t_p0] != 0) {
        pc_bwd += M.plain7_rev.logp_plain(pctx_b, 29, M.lm_plain5_rev);
    }
    float pc_sym = 0.52f * pc_fwd + 0.48f * pc_bwd;

    // 3. Symmetric Forward + Backward Generative Order-7 Key Micro-Beam (dsk = 0, 1, 2) + 95k Key Tries
    int t_k0 = std::max(0, s0 - 18);
    int t_k1 = std::min(T, s1_end + 18);
    int n_steps = t_k1 - t_k0;

    auto eval_key_dir = [&](bool backward) -> float {
        const auto &lmk7 = backward ? M.key7_rev : M.key7_fwd;
        const auto &lmk5 = backward ? M.lm_key5_rev : M.lm_key5;
        PolKMicro cur_k[14];
        int cur_n = 1;
        cur_k[0] = {0ULL, 0, M.sent_id, 0.0f};

        for (int idx = 0; idx < n_steps; idx++) {
            int t = backward ? (t_k1 - 1 - idx) : (t_k0 + idx);
            bool allow_prefix_cut = (idx < 7);
            uint8_t ct = C[t];
            uint8_t pt = get_p(t);
            uint8_t k_used = static_cast<uint8_t>((ct + 29 - pt) % 29);
            uint8_t cprev = (t > 0) ? C[t - 1] : 255;
            float extra = (use_skip && t > 0 && ct == cprev) ? log_keep : 0.0f;

            PolKMicro nxt_k[208];
            int nxt_n = 0;

            for (int ki = 0; ki < cur_n; ki++) {
                const auto &km = cur_k[ki];
                uint64_t kc = km.kctx6;
                float klp0 = lmk7.logp_key(kc, k_used, idx, lmk5) + extra;
                uint64_t nkc0 = (idx == 0) ? k_used : ((kc * 29ULL + k_used) % C23Models::MK6);
                pol_step_rune_dir(M, backward, allow_prefix_cut, km, k_used, W_KC * klp0, nkc0, W_KT, nxt_k, nxt_n, 208);

                if (use_skip && t > 0 && nxt_n <= 148) {
                    uint8_t k_clash = static_cast<uint8_t>((cprev + 29 - pt) % 29);
                    PolKMicro mid_k[24];
                    int mid_n = 0;
                    if (!backward) {
                        uint64_t kmid = (idx == 0) ? k_clash : ((kc * 29ULL + k_clash) % C23Models::MK6);
                        float klp1_a = lmk7.logp_key(kc, k_clash, idx, lmk5) + log_supp;
                        pol_step_rune_dir(M, false, allow_prefix_cut, km, k_clash, W_KC * klp1_a, kmid, W_KT, mid_k, mid_n, 24);
                        if (mid_n > 4) {
                            std::partial_sort(mid_k, mid_k + 4, mid_k + mid_n,
                                [](const PolKMicro &a, const PolKMicro &b) { return a.sc > b.sc; });
                            mid_n = 4;
                        }
                        float klp1_b = lmk7.logp_key(kmid, k_used, idx + 1, lmk5) + extra;
                        uint64_t nkc1 = (kmid * 29ULL + k_used) % C23Models::MK6;
                        for (int mi = 0; mi < mid_n; mi++) {
                            pol_step_rune_dir(M, false, allow_prefix_cut, mid_k[mi], k_used, W_KC * klp1_b, nkc1, W_KT, nxt_k, nxt_n, 208);
                        }
                        if (nxt_n <= 176 && mid_n > 0) {
                            uint64_t kmid2 = (kmid * 29ULL + k_clash) % C23Models::MK6;
                            float klp2_a = lmk7.logp_key(kmid, k_clash, idx + 1, lmk5) + log_supp;
                            PolKMicro mid2_k[16];
                            int mid2_n = 0;
                            pol_step_rune_dir(M, false, allow_prefix_cut, mid_k[0], k_clash, W_KC * klp2_a, kmid2, W_KT, mid2_k, mid2_n, 16);
                            if (mid2_n > 0) {
                                int bm = 0;
                                for (int z = 1; z < mid2_n; z++) if (mid2_k[z].sc > mid2_k[bm].sc) bm = z;
                                float klp2_b = lmk7.logp_key(kmid2, k_used, idx + 2, lmk5) + extra;
                                uint64_t nkc2 = (kmid2 * 29ULL + k_used) % C23Models::MK6;
                                pol_step_rune_dir(M, false, allow_prefix_cut, mid2_k[bm], k_used, W_KC * klp2_b, nkc2, W_KT, nxt_k, nxt_n, 208);
                            }
                        }
                    } else {
                        float klp1_a = lmk7.logp_key(kc, k_used, idx, lmk5) + log_supp + extra;
                        pol_step_rune_dir(M, true, allow_prefix_cut, km, k_used, W_KC * klp1_a, nkc0, W_KT, mid_k, mid_n, 24);
                        if (mid_n > 4) {
                            std::partial_sort(mid_k, mid_k + 4, mid_k + mid_n,
                                [](const PolKMicro &a, const PolKMicro &b) { return a.sc > b.sc; });
                            mid_n = 4;
                        }
                        float klp1_b = lmk7.logp_key(nkc0, k_clash, idx + 1, lmk5);
                        uint64_t nkc1 = (nkc0 * 29ULL + k_clash) % C23Models::MK6;
                        for (int mi = 0; mi < mid_n; mi++) {
                            pol_step_rune_dir(M, true, allow_prefix_cut, mid_k[mi], k_clash, W_KC * klp1_b, nkc1, W_KT, nxt_k, nxt_n, 208);
                        }
                        if (nxt_n <= 176 && mid_n > 0) {
                            float klp2_b = lmk7.logp_key(nkc1, k_clash, idx + 2, lmk5) + log_supp;
                            uint64_t nkc2 = (nkc1 * 29ULL + k_clash) % C23Models::MK6;
                            pol_step_rune_dir(M, true, allow_prefix_cut, mid_k[0], k_clash, W_KC * klp2_b, nkc2, W_KT, nxt_k, nxt_n, 208);
                        }
                    }
                }
            }

            std::sort(nxt_k, nxt_k + nxt_n, [](const PolKMicro &a, const PolKMicro &b) { return a.sc > b.sc; });
            cur_n = 0;
            for (int ni = 0; ni < nxt_n && cur_n < 14; ni++) {
                bool dup = false;
                for (int ci2 = 0; ci2 < cur_n; ci2++) {
                    if (cur_k[ci2].trie == nxt_k[ni].trie && (cur_k[ci2].kctx6 % 841ULL) == (nxt_k[ni].kctx6 % 841ULL)) {
                        dup = true;
                        break;
                    }
                }
                if (!dup) cur_k[cur_n++] = nxt_k[ni];
            }
        }
        return (cur_n > 0) ? cur_k[0].sc : -1e30f;
    };

    float k_sym = 0.52f * eval_key_dir(false) + 0.48f * eval_key_dir(true);
    return W_PW * pw_tot + W_PC * pc_sym + k_sym;
}

static void polish_two_sided_exact(
    const C23Models &M,
    const std::vector<uint8_t> &C,
    const std::vector<uint8_t> &mark,
    const std::vector<C23CipherWord> &words,
    float supp,
    const std::vector<std::array<float, 29>> &gamma,
    const std::vector<std::vector<C23SlotCand>> &slot_cands,
    const std::vector<std::vector<float>> &fwd_scores,
    const std::vector<std::vector<float>> &bwd_scores,
    const std::vector<uint16_t> &bwd_idx,
    const std::vector<uint16_t> &fwd_idx,
    std::vector<C23SlotCand> &chosen_cands,
    std::vector<uint8_t> &P_out,
    std::vector<std::vector<C23SlotCand>> &final_pools,
    std::vector<std::vector<std::pair<uint16_t, float>>> &two_sided_alts
) {
    const int NW = static_cast<int>(words.size());
    chosen_cands.resize(NW);
    std::vector<uint32_t> cur_wids(NW);
    std::vector<float> cur_oov(NW, 0.0f);
    P_out.clear();
    P_out.reserve(C.size());

    for (int m = 0; m < NW; m++) {
        chosen_cands[m] = slot_cands[m][fwd_idx[m]];
        cur_wids[m] = chosen_cands[m].wid;
        cur_oov[m] = chosen_cands[m].oov_ug_lp;
        P_out.insert(P_out.end(), chosen_cands[m].runes.begin(), chosen_cands[m].runes.end());
    }

    // Build dynamic full-160k-lexicon context-aware candidate pool + synthesized local OOV words on 32 threads!
    auto rebuild_pools = [&]() {
        final_pools.assign(NW, {});
        #pragma omp parallel for schedule(dynamic, 4)
        for (int m = 0; m < NW; m++) {
            auto &pool = final_pools[m];
            auto add_cand = [&](const C23SlotCand &c) {
                for (const auto &ex : pool) {
                    if (ex.runes == c.runes) return;
                }
                pool.push_back(c);
            };
            add_cand(chosen_cands[m]);
            add_cand(slot_cands[m][bwd_idx[m]]);

            std::vector<std::pair<float, uint16_t>> rk;
            rk.reserve(slot_cands[m].size());
            for (uint16_t i = 0; i < static_cast<uint16_t>(slot_cands[m].size()); i++) {
                rk.push_back({0.55f * fwd_scores[m][i] + 0.45f * bwd_scores[m][i], i});
            }
            std::sort(rk.begin(), rk.end(), [](const auto &a, const auto &b) { return a.first > b.first; });
            for (int k = 0; k < std::min<int>(10, static_cast<int>(rk.size())); k++) {
                if (rk[k].first >= rk[0].first - 14.0f) add_cand(slot_cands[m][rk[k].second]);
            }

            // Full-bucket context scan across ALL 160,000 dictionary words of length L!
            int s = words[m].start;
            int L = words[m].len;
            bool is_ss = (words[m].sent_start != 0);
            bool next_is_ss = (m + 1 < NW) ? (words[m + 1].sent_start != 0) : true;
            uint32_t wm1 = (m > 0 && !is_ss) ? cur_wids[m - 1] : M.sent_id;
            uint32_t wm2 = (m >= 2 && !is_ss && words[m - 1].sent_start == 0) ? cur_wids[m - 2] : M.sent_id;
            uint32_t wp1 = (m + 1 < NW && !next_is_ss) ? cur_wids[m + 1] : M.sent_id;

            if (L >= 1 && L <= 24) {
                const auto &bucket = M.words_by_len[L];
                std::vector<std::pair<float, uint32_t>> full_sc;
                std::vector<std::pair<float, uint32_t>> ind_sc;
                full_sc.reserve(bucket.size());
                ind_sc.reserve(bucket.size());
                for (uint32_t wid : bucket) {
                    const uint8_t *wp = M.word_ptr(wid);
                    float lpl = (m == 0 || is_ss)
                        ? (0.65f * M.ss_logp[wid] + 0.35f * M.word_bigram_logp(M.sent_id, wid))
                        : ((wm1 < M.num_words) ? (M.word_bigram_logp(wm1, wid) + ((wm2 < M.num_words) ? M.word_trigram_bonus(wm2, wm1, wid) : 0.0f)) : M.ug_logp[wid]);
                    float lpr = (wp1 < M.num_words)
                        ? (M.word_bigram_logp(wid, wp1) - M.ug_logp[wp1] + ((wm1 < M.num_words) ? M.word_trigram_bonus(wm1, wid, wp1) : 0.0f))
                        : 0.0f;
                    float gch = 0.0f;
                    for (int j = 0; j < L; j++) gch += gamma[s + j][wp[j]];
                    full_sc.push_back({0.85f * (lpl + lpr) + gch, wid});
                    ind_sc.push_back({0.82f * M.ug_logp[wid] + gch, wid});
                }
                int keep = std::min<int>(42, static_cast<int>(full_sc.size()));
                if (static_cast<int>(full_sc.size()) > keep) {
                    std::nth_element(full_sc.begin(), full_sc.begin() + keep, full_sc.end(),
                        [](const auto &a, const auto &b) { return a.first > b.first; });
                    full_sc.resize(keep);
                }
                std::sort(full_sc.begin(), full_sc.end(), [](const auto &a, const auto &b) { return a.first > b.first; });
                for (const auto &pr : full_sc) {
                    if (pool.size() >= 54) break;
                    const uint8_t *wp = M.word_ptr(pr.second);
                    add_cand({pr.second, std::vector<uint8_t>(wp, wp + L), 0.0f});
                }
                // Neighbor-independent top-24 candidates (immune to wrong adjacent neighbor words!)
                int keep_ind = std::min<int>(24, static_cast<int>(ind_sc.size()));
                if (static_cast<int>(ind_sc.size()) > keep_ind) {
                    std::nth_element(ind_sc.begin(), ind_sc.begin() + keep_ind, ind_sc.end(),
                        [](const auto &a, const auto &b) { return a.first > b.first; });
                    ind_sc.resize(keep_ind);
                }
                std::sort(ind_sc.begin(), ind_sc.end(), [](const auto &a, const auto &b) { return a.first > b.first; });
                for (const auto &pr : ind_sc) {
                    if (pool.size() >= 76) break;
                    const uint8_t *wp = M.word_ptr(pr.second);
                    add_cand({pr.second, std::vector<uint8_t>(wp, wp + L), 0.0f});
                }
            }

            std::vector<std::vector<uint8_t>> oov_vecs;
            synth_local_oov_words(M, C, mark, P_out, supp, s, L, oov_vecs);
            uint32_t oov_id = M.num_words + 100 + static_cast<uint32_t>(m * 4);
            float oov_prior = -19.6f - 0.65f * L;
            for (const auto &ov : oov_vecs) {
                add_cand({oov_id++, ov, oov_prior});
            }
        }
    };

    // 3 Sweeps of 32-Core Parallel 1-Word Bidirectional Polish + 2 Sweeps of 2-Word Joint Polish
    for (int sw = 0; sw < 3; sw++) {
        rebuild_pools();
        int flips = 0;
        for (int m = 0; m < NW; m++) {
            const auto &pool = final_pools[m];
            const int nc = static_cast<int>(pool.size());
            if (nc <= 1) continue;

            std::vector<float> scs(nc, -1e30f);
            #pragma omp parallel for schedule(dynamic, 1)
            for (int i = 0; i < nc; i++) {
                scs[i] = eval_two_sided_sym(M, C, mark, words, supp, P_out, cur_wids, cur_oov, m, m, m, &pool[i], -1, nullptr);
            }
            int best_i = 0;
            for (int i = 1; i < nc; i++) if (scs[i] > scs[best_i]) best_i = i;
            if (pool[best_i].runes != chosen_cands[m].runes) {
                chosen_cands[m] = pool[best_i];
                std::copy(chosen_cands[m].runes.begin(), chosen_cands[m].runes.end(), P_out.begin() + words[m].start);
                cur_wids[m] = chosen_cands[m].wid;
                cur_oov[m] = chosen_cands[m].oov_ug_lp;
                flips++;
            }
        }
        if (flips == 0 && sw >= 1) break;
    }

    auto rank_all_slots = [&]() {
        two_sided_alts.assign(NW, {});
        for (int m = 0; m < NW; m++) {
            const auto &pool = final_pools[m];
            const int nc = static_cast<int>(pool.size());
            std::vector<float> scs(nc, -1e30f);
            #pragma omp parallel for schedule(dynamic, 1)
            for (int i = 0; i < nc; i++) {
                scs[i] = eval_two_sided_sym(M, C, mark, words, supp, P_out, cur_wids, cur_oov, m, m, m, &pool[i]);
            }
            float mx = -1e30f;
            for (int i = 0; i < nc; i++) if (scs[i] > mx) mx = scs[i];
            std::vector<std::pair<uint16_t, float>> ev;
            ev.reserve(nc);
            for (int i = 0; i < nc; i++) ev.push_back({static_cast<uint16_t>(i), scs[i] - mx});
            std::sort(ev.begin(), ev.end(), [](const auto &a, const auto &b) { return a.second > b.second; });
            two_sided_alts[m] = std::move(ev);
        }
    };

    for (int outer = 0; outer < 2; outer++) {
        rebuild_pools();
        rank_all_slots();

        // 10x10 2-word coupled pair polish on 32 threads!
        for (int m = 0; m < NW - 1; m++) {
            int n0 = std::min<int>(9, static_cast<int>(two_sided_alts[m].size()));
            int n1 = std::min<int>(9, static_cast<int>(two_sided_alts[m + 1].size()));
            if (n0 * n1 <= 1) continue;
            if ((n0 == 1 || two_sided_alts[m][1].second < -6.5f) && (n1 == 1 || two_sided_alts[m + 1][1].second < -6.5f)) {
                continue;
            }
            int tot_p = n0 * n1;
            std::vector<float> pscs(tot_p, -1e30f);
            #pragma omp parallel for schedule(dynamic, 1)
            for (int idx = 0; idx < tot_p; idx++) {
                const auto &c0 = final_pools[m][two_sided_alts[m][idx / n1].first];
                const auto &c1 = final_pools[m + 1][two_sided_alts[m + 1][idx % n1].first];
                pscs[idx] = eval_two_sided_sym(M, C, mark, words, supp, P_out, cur_wids, cur_oov, m, m + 1, m, &c0, m + 1, &c1);
            }
            int best_idx = 0;
            for (int idx = 1; idx < tot_p; idx++) if (pscs[idx] > pscs[best_idx]) best_idx = idx;
            const auto &w0 = final_pools[m][two_sided_alts[m][best_idx / n1].first];
            const auto &w1 = final_pools[m + 1][two_sided_alts[m + 1][best_idx % n1].first];
            chosen_cands[m] = w0;
            chosen_cands[m + 1] = w1;
            std::copy(w0.runes.begin(), w0.runes.end(), P_out.begin() + words[m].start);
            std::copy(w1.runes.begin(), w1.runes.end(), P_out.begin() + words[m + 1].start);
            cur_wids[m] = w0.wid;
            cur_oov[m] = w0.oov_ug_lp;
            cur_wids[m + 1] = w1.wid;
            cur_oov[m + 1] = w1.oov_ug_lp;
        }

        // 4x4x4 = 64 3-word coupled triple polish across uncertain short-word runs!
        if (outer == 0) {
            rank_all_slots();
            for (int m = 0; m < NW - 2; m++) {
                if (words[m].len + words[m + 1].len + words[m + 2].len > 20) continue;
                int n0 = std::min<int>(4, static_cast<int>(two_sided_alts[m].size()));
                int n1 = std::min<int>(4, static_cast<int>(two_sided_alts[m + 1].size()));
                int n2 = std::min<int>(4, static_cast<int>(two_sided_alts[m + 2].size()));
                if (n0 * n1 * n2 <= 1) continue;
                bool any_amb = (n0 > 1 && two_sided_alts[m][1].second >= -4.8f)
                            || (n1 > 1 && two_sided_alts[m + 1][1].second >= -4.8f)
                            || (n2 > 1 && two_sided_alts[m + 2][1].second >= -4.8f);
                if (!any_amb) continue;
                int tot_t = n0 * n1 * n2;
                std::vector<float> tscs(tot_t, -1e30f);
                #pragma omp parallel for schedule(dynamic, 1)
                for (int idx = 0; idx < tot_t; idx++) {
                    int i0 = idx / (n1 * n2);
                    int i1 = (idx / n2) % n1;
                    int i2 = idx % n2;
                    const auto &c0 = final_pools[m][two_sided_alts[m][i0].first];
                    const auto &c1 = final_pools[m + 1][two_sided_alts[m + 1][i1].first];
                    const auto &c2 = final_pools[m + 2][two_sided_alts[m + 2][i2].first];
                    tscs[idx] = eval_two_sided_sym(M, C, mark, words, supp, P_out, cur_wids, cur_oov, m, m + 2, m, &c0, m + 1, &c1, m + 2, &c2);
                }
                int bi = 0;
                for (int idx = 1; idx < tot_t; idx++) if (tscs[idx] > tscs[bi]) bi = idx;
                const auto &w0 = final_pools[m][two_sided_alts[m][bi / (n1 * n2)].first];
                const auto &w1 = final_pools[m + 1][two_sided_alts[m + 1][(bi / n2) % n1].first];
                const auto &w2 = final_pools[m + 2][two_sided_alts[m + 2][bi % n2].first];
                chosen_cands[m] = w0;
                chosen_cands[m + 1] = w1;
                chosen_cands[m + 2] = w2;
                std::copy(w0.runes.begin(), w0.runes.end(), P_out.begin() + words[m].start);
                std::copy(w1.runes.begin(), w1.runes.end(), P_out.begin() + words[m + 1].start);
                std::copy(w2.runes.begin(), w2.runes.end(), P_out.begin() + words[m + 2].start);
                cur_wids[m] = w0.wid; cur_oov[m] = w0.oov_ug_lp;
                cur_wids[m + 1] = w1.wid; cur_oov[m + 1] = w1.oov_ug_lp;
                cur_wids[m + 2] = w2.wid; cur_oov[m + 2] = w2.oov_ug_lp;
            }
        }
    }

    // Final exact post-polish two-sided relative scores export for Stage-4 neural tie-breaker
    for (int m = 0; m < NW; m++) {
        auto &pool = final_pools[m];
        bool has_chosen = false;
        for (const auto &c : pool) if (c.runes == chosen_cands[m].runes) { has_chosen = true; break; }
        if (!has_chosen) pool.insert(pool.begin(), chosen_cands[m]);

        const int nc = std::min<int>(12, static_cast<int>(pool.size()));
        std::vector<std::pair<uint16_t, float>> ev(nc);
        #pragma omp parallel for schedule(dynamic, 1)
        for (int i = 0; i < nc; i++) {
            float sc = eval_two_sided_sym(M, C, mark, words, supp, P_out, cur_wids, cur_oov, m, m, m, &pool[i], -1, nullptr);
            ev[i] = {static_cast<uint16_t>(i), sc};
        }
        std::sort(ev.begin(), ev.end(), [](const auto &a, const auto &b) { return a.second > b.second; });
        float top_s = ev.empty() ? 0.0f : ev[0].second;
        for (auto &pr : ev) pr.second -= top_s;
        two_sided_alts[m] = std::move(ev);
    }
}
