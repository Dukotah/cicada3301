// c23_word_beam.hpp - Stage 2: Order-7 + Word-Trigram + Mid-Word Key-Start Coupled Word-Lattice Beam
#pragma once

#include "c23_char_beam.hpp"

struct KMicro {
    uint64_t kctx6;
    int32_t trie;
    uint32_t prev_kwid;
    float sc;
};

static inline void step_trie_letter(
    const C23Models &M,
    const KeyTrie22 &KT,
    bool backward,
    bool allow_prefix_cut,
    int32_t u,
    uint32_t prev_kwid,
    uint8_t a,
    float base_sc,
    uint64_t kctx6,
    float w_trie,
    KMicro *out_buf,
    int &out_n,
    int max_cap
) {
    if (out_n + 4 > max_cap) return;
    const int start_n = out_n;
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
            float kw_bg_bonus = 0.0f;
            if (prev_kwid < M.num_words && kw < M.num_words) {
                if (!backward) {
                    kw_bg_bonus = 0.56f * (M.word_bigram_logp(prev_kwid, kw) - M.ug_logp[kw]);
                } else {
                    kw_bg_bonus = 0.56f * (M.word_bigram_logp(kw, prev_kwid) - M.ug_logp[prev_kwid]);
                }
            }
            float dl = (KT.word_logp[u] - KT.logZ[u]) + kw_bg_bonus + (KT.logZ[c0] - rootZ);
            out_buf[out_n++] = {kctx6, c0, kw, base_sc + w_trie * dl};
        }
    } else if (allow_prefix_cut && u != 0) {
        // Key stream starts/ends at random rune offset k0 (~80% mid-word!): allow closing truncated prefix once near edge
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

static inline void step_trie_rune_dir(
    const C23Models &M,
    const KeyTrie22 &KT,
    bool backward,
    bool allow_prefix_cut,
    const KMicro &in_st,
    uint8_t krune,
    float add_char_lp,
    uint64_t next_kctx6,
    float w_trie,
    KMicro *out_buf,
    int &out_n,
    int max_cap
) {
    const auto &rl = M.rune_let[krune];
    if (rl.n == 1) {
        step_trie_letter(M, KT, backward, allow_prefix_cut, in_st.trie, in_st.prev_kwid, rl.l0, in_st.sc + add_char_lp, next_kctx6, w_trie, out_buf, out_n, max_cap);
    } else {
        uint8_t first_let = backward ? rl.l1 : rl.l0;
        uint8_t second_let = backward ? rl.l0 : rl.l1;
        KMicro mid[24];
        int mid_n = 0;
        step_trie_letter(M, KT, backward, allow_prefix_cut, in_st.trie, in_st.prev_kwid, first_let, in_st.sc + add_char_lp, next_kctx6, w_trie, mid, mid_n, 24);
        for (int i = 0; i < mid_n; i++) {
            step_trie_letter(M, KT, backward, allow_prefix_cut, mid[i].trie, mid[i].prev_kwid, second_let, mid[i].sc, next_kctx6, w_trie, out_buf, out_n, max_cap);
        }
    }
}

struct WordBeamState {
    uint64_t dedup_key;
    uint32_t prev2_wid;
    uint32_t prev_wid;
    uint32_t prev_kwid;
    uint64_t pctx6;
    uint64_t kctx6;
    int32_t ktrie;
    float sc;
    int32_t parent;
    uint16_t cand_idx;
    uint8_t prev_was_ss;
};

static inline void prune_word_beam(
    std::vector<std::vector<WordBeamState>> &tls_w,
    int word_beam_w,
    std::vector<WordBeamState> &wbeam,
    std::vector<int32_t> &par_out,
    std::vector<uint16_t> &cand_out
) {
    size_t tot = 0;
    for (const auto &v : tls_w) tot += v.size();
    std::vector<WordBeamState> all;
    all.reserve(tot);
    for (auto &v : tls_w) all.insert(all.end(), v.begin(), v.end());

    if (static_cast<int>(all.size()) > word_beam_w * 3) {
        std::nth_element(all.begin(), all.begin() + word_beam_w * 3, all.end(),
            [](const WordBeamState &a, const WordBeamState &b) { return a.sc > b.sc; });
        all.resize(word_beam_w * 3);
    }
    std::sort(all.begin(), all.end(), [](const WordBeamState &a, const WordBeamState &b) {
        if (a.dedup_key != b.dedup_key) return a.dedup_key < b.dedup_key;
        return a.sc > b.sc;
    });
    std::vector<WordBeamState> dedup;
    dedup.reserve(all.size());
    for (const auto &s_item : all) {
        if (dedup.empty() || dedup.back().dedup_key != s_item.dedup_key) dedup.push_back(s_item);
    }
    if (static_cast<int>(dedup.size()) > word_beam_w) {
        std::nth_element(dedup.begin(), dedup.begin() + word_beam_w, dedup.end(),
            [](const WordBeamState &a, const WordBeamState &b) { return a.sc > b.sc; });
        dedup.resize(word_beam_w);
    }
    std::sort(dedup.begin(), dedup.end(),
        [](const WordBeamState &a, const WordBeamState &b) { return a.sc > b.sc; });
    float best_sc = dedup.empty() ? 0.0f : dedup[0].sc;
    par_out.resize(dedup.size());
    cand_out.resize(dedup.size());
    wbeam.resize(dedup.size());
    for (size_t j = 0; j < dedup.size(); j++) {
        wbeam[j] = dedup[j];
        wbeam[j].sc -= best_sc;
        par_out[j] = dedup[j].parent;
        cand_out[j] = dedup[j].cand_idx;
    }
}

static void run_coupled_word_beam(
    const C23Models &M,
    const CipherInput &ci,
    const std::vector<std::vector<C23SlotCand>> &slot_cands,
    const std::vector<std::array<float, 29>> &alpha,
    const std::vector<std::array<float, 29>> &beta,
    const std::vector<std::vector<float>> *opp_word_guide,
    bool backward,
    int word_beam_w,
    std::vector<std::vector<float>> &slot_rel_scores,
    std::vector<uint16_t> &best_cand_idx
) {
    const int NW = static_cast<int>(ci.words.size());
    slot_rel_scores.assign(NW, {});
    const bool use_skip = (ci.supp > 1e-6f);
    const float log_supp = use_skip ? std::log(ci.supp) : -1e9f;
    const float log_keep = use_skip ? std::log(1.0f - ci.supp) : 0.0f;

    const auto &lmp5 = backward ? M.lm_plain5_rev : M.lm_plain5;
    const auto &lmk5 = backward ? M.lm_key5_rev : M.lm_key5;
    const auto &lmp7 = backward ? M.plain7_rev : M.plain7_fwd;
    const auto &lmk7 = backward ? M.key7_rev : M.key7_fwd;
    const auto &KT = backward ? M.trie_rev : M.trie_fwd;

    constexpr float W_PW = 0.82f;
    constexpr float W_PC = 0.43f;
    constexpr float W_KC = 0.74f;
    constexpr float W_KT = 0.55f;
    constexpr float W_BI = 0.10f;

    constexpr uint64_t ALL_SP6 = C23Models::MP6 - 1ULL;
    std::vector<WordBeamState> wbeam = {{0ULL, M.sent_id, M.sent_id, M.sent_id, ALL_SP6, 0ULL, 0, 0.0f, -1, 0, 1}};
    std::vector<std::vector<int32_t>> w_parents(NW);
    std::vector<std::vector<uint16_t>> w_cands(NW);
    const int max_threads = omp_get_max_threads();
    std::vector<std::vector<WordBeamState>> tls_w(max_threads);

    for (int step = 0; step < NW; step++) {
        const int m = backward ? (NW - 1 - step) : step;
        const int s = ci.words[m].start;
        const int L = ci.words[m].len;
        const bool is_ss = (ci.words[m].sent_start != 0);
        const bool next_is_ss = (m + 1 < NW) ? (ci.words[m + 1].sent_start != 0) : true;
        const bool next2_is_ss = (m + 2 < NW) ? (ci.words[m + 2].sent_start != 0) : true;
        const auto &cands = slot_cands[m];
        const int NC = static_cast<int>(cands.size());
        const int NB = static_cast<int>(wbeam.size());
        const float parent_cut = (NB >= word_beam_w) ? (wbeam[word_beam_w - 1].sc - 2.0f) : -1e25f;

        std::vector<std::vector<float>> tls_cbest(max_threads, std::vector<float>(NC, -1e30f));
        for (int th = 0; th < max_threads; th++) tls_w[th].clear();

        #pragma omp parallel
        {
            int tid = omp_get_thread_num();
            auto &out = tls_w[tid];
            auto &cbest = tls_cbest[tid];

            #pragma omp for schedule(dynamic, 16)
            for (int bi = 0; bi < NB; bi++) {
                const auto &bst = wbeam[bi];
                if (bi > 0 && bst.sc < parent_cut) continue;
                uint64_t pc_base = bst.pctx6;
                float sp_lp = 0.0f;
                if (step > 0) {
                    sp_lp = lmp7.logp_plain(pc_base, 29, lmp5);
                    pc_base = (pc_base * 30ULL + 29ULL) % C23Models::MP6;
                }

                for (int ci_idx = 0; ci_idx < NC; ci_idx++) {
                    const auto &cand = cands[ci_idx];
                    float pw_lp = 0.0f;
                    if (!backward) {
                        if (cand.wid < M.num_words) {
                            if (is_ss) {
                                pw_lp = 0.65f * M.ss_logp[cand.wid] + 0.35f * M.word_bigram_logp(M.sent_id, cand.wid);
                            } else if (bst.prev_wid < M.num_words) {
                                pw_lp = M.word_bigram_logp(bst.prev_wid, cand.wid);
                                if (!bst.prev_was_ss && bst.prev2_wid < M.num_words) {
                                    pw_lp += M.word_trigram_bonus(bst.prev2_wid, bst.prev_wid, cand.wid);
                                }
                            } else {
                                pw_lp = M.ug_logp[cand.wid] - 0.5f;
                            }
                        } else {
                            float bo = (bst.prev_wid <= M.num_words) ? M.alpha_logp[bst.prev_wid] : -1.0f;
                            pw_lp = bo + cand.oov_ug_lp;
                        }
                    } else {
                        if (cand.wid < M.num_words) {
                            if (step == 0 || next_is_ss || bst.prev_wid >= M.num_words) {
                                pw_lp = M.ug_logp[cand.wid];
                            } else {
                                pw_lp = M.word_bigram_logp(cand.wid, bst.prev_wid) + M.ug_logp[cand.wid] - M.ug_logp[bst.prev_wid];
                                if (step >= 2 && !next2_is_ss && bst.prev2_wid < M.num_words) {
                                    pw_lp += M.word_trigram_bonus(cand.wid, bst.prev_wid, bst.prev2_wid);
                                }
                            }
                            if (is_ss) pw_lp += 0.45f * (M.ss_logp[cand.wid] - M.ug_logp[cand.wid]);
                        } else {
                            pw_lp = -1.2f + cand.oov_ug_lp;
                        }
                    }

                    uint64_t pc = pc_base;
                    float pc_lp = sp_lp;
                    float bi_lp = 0.0f;
                    for (int jj = 0; jj < L; jj++) {
                        int j = backward ? (L - 1 - jj) : jj;
                        uint8_t p = cand.runes[j];
                        pc_lp += lmp7.logp_plain(pc, p, lmp5);
                        pc = (pc * 30ULL + p) % C23Models::MP6;
                        bi_lp += (alpha[s + j][p] + beta[s + j][p]);
                    }
                    float end_sp_lp = lmp7.logp_plain(pc, 29, lmp5);
                    float guide_bonus = (opp_word_guide != nullptr) ? (0.34f * std::max((*opp_word_guide)[m][ci_idx], -16.0f)) : 0.0f;
                    float plain_total = bst.sc + W_PW * pw_lp + W_PC * (pc_lp + 0.25f * end_sp_lp) + W_BI * bi_lp + guide_bonus;

                    KMicro cur_k[4];
                    int cur_n = 1;
                    cur_k[0] = {bst.kctx6, bst.ktrie, bst.prev_kwid, plain_total};

                    for (int jj = 0; jj < L; jj++) {
                        int j = backward ? (L - 1 - jj) : jj;
                        int t = s + j;
                        int rune_depth = backward ? (ci.T - 1 - t) : t;
                        bool allow_prefix_cut = (rune_depth < 6);
                        uint8_t p = cand.runes[j];
                        uint8_t ct = ci.C[t];
                        uint8_t cprev = (t > 0) ? ci.C[t - 1] : 255;
                        uint8_t k_used = static_cast<uint8_t>((ct + 29 - p) % 29);

                        KMicro nxt_k[84];
                        int nxt_n = 0;

                        for (int ki = 0; ki < cur_n; ki++) {
                            const auto &km = cur_k[ki];
                            uint64_t kc = km.kctx6;
                            float extra = (use_skip && t > 0 && ct == cprev) ? log_keep : 0.0f;
                            float klp0 = lmk7.logp_key(kc, k_used, rune_depth, lmk5) + extra;
                            uint64_t nkc0 = (rune_depth == 0) ? k_used : ((kc * 29ULL + k_used) % C23Models::MK6);
                            step_trie_rune_dir(M, KT, backward, allow_prefix_cut, km, k_used, W_KC * klp0, nkc0, W_KT, nxt_k, nxt_n, 84);

                            if (use_skip && t > 0 && nxt_n <= 52) {
                                uint8_t k_clash = static_cast<uint8_t>((cprev + 29 - p) % 29);
                                KMicro mid_k[20];
                                int mid_n = 0;
                                if (!backward) {
                                    uint64_t kmid = (rune_depth == 0) ? k_clash : ((kc * 29ULL + k_clash) % C23Models::MK6);
                                    float klp1_a = lmk7.logp_key(kc, k_clash, rune_depth, lmk5) + log_supp;
                                    step_trie_rune_dir(M, KT, false, allow_prefix_cut, km, k_clash, W_KC * klp1_a, kmid, W_KT, mid_k, mid_n, 20);
                                    if (mid_n > 2) {
                                        std::partial_sort(mid_k, mid_k + 2, mid_k + mid_n,
                                            [](const KMicro &a, const KMicro &b) { return a.sc > b.sc; });
                                        mid_n = 2;
                                    }
                                    float klp1_b = lmk7.logp_key(kmid, k_used, rune_depth + 1, lmk5) + extra;
                                    uint64_t nkc1 = (kmid * 29ULL + k_used) % C23Models::MK6;
                                    for (int mi = 0; mi < mid_n; mi++) {
                                        step_trie_rune_dir(M, KT, false, allow_prefix_cut, mid_k[mi], k_used, W_KC * klp1_b, nkc1, W_KT, nxt_k, nxt_n, 84);
                                    }
                                } else {
                                    float klp1_a = lmk7.logp_key(kc, k_used, rune_depth, lmk5) + log_supp + extra;
                                    step_trie_rune_dir(M, KT, true, allow_prefix_cut, km, k_used, W_KC * klp1_a, nkc0, W_KT, mid_k, mid_n, 20);
                                    if (mid_n > 2) {
                                        std::partial_sort(mid_k, mid_k + 2, mid_k + mid_n,
                                            [](const KMicro &a, const KMicro &b) { return a.sc > b.sc; });
                                        mid_n = 2;
                                    }
                                    float klp1_b = lmk7.logp_key(nkc0, k_clash, rune_depth + 1, lmk5);
                                    uint64_t nkc1 = (nkc0 * 29ULL + k_clash) % C23Models::MK6;
                                    for (int mi = 0; mi < mid_n; mi++) {
                                        step_trie_rune_dir(M, KT, true, allow_prefix_cut, mid_k[mi], k_clash, W_KC * klp1_b, nkc1, W_KT, nxt_k, nxt_n, 84);
                                    }
                                }
                            }
                        }

                        if (nxt_n > 3) {
                            std::sort(nxt_k, nxt_k + nxt_n, [](const KMicro &a, const KMicro &b) { return a.sc > b.sc; });
                            cur_n = 0;
                            for (int ni = 0; ni < nxt_n && cur_n < 3; ni++) {
                                bool dup = false;
                                for (int ci2 = 0; ci2 < cur_n; ci2++) {
                                    if (cur_k[ci2].trie == nxt_k[ni].trie && (cur_k[ci2].kctx6 % 841ULL) == (nxt_k[ni].kctx6 % 841ULL)) {
                                        dup = true;
                                        break;
                                    }
                                }
                                if (!dup) cur_k[cur_n++] = nxt_k[ni];
                            }
                        } else {
                            for (int ni = 0; ni < nxt_n; ni++) cur_k[ni] = nxt_k[ni];
                            cur_n = nxt_n;
                        }
                    }

                    uint32_t next_wid_state = (cand.wid < M.num_words) ? cand.wid : M.num_words;
                    float local_best_cand = -1e30f;
                    for (int ci_k = 0; ci_k < NC; ci_k++) if (cbest[ci_k] > local_best_cand) local_best_cand = cbest[ci_k];
                    for (int ki = 0; ki < cur_n && ki < 2; ki++) {
                        const auto &km = cur_k[ki];
                        if (km.sc > cbest[ci_idx]) cbest[ci_idx] = km.sc;
                        if (bi == 0 || km.sc >= local_best_cand - 16.0f) {
                            uint64_t dkey = (static_cast<uint64_t>(next_wid_state & 0xFFFFFu) << 44)
                                          | (static_cast<uint64_t>(bst.prev_wid & 0x3FFFu) << 30)
                                          | (static_cast<uint64_t>(km.kctx6 % 841ULL) << 20)
                                          | static_cast<uint64_t>(km.trie & 0xFFFFF);
                            out.push_back({
                                dkey, bst.prev_wid, next_wid_state, km.prev_kwid,
                                pc, km.kctx6, km.trie, km.sc, bi,
                                static_cast<uint16_t>(ci_idx), static_cast<uint8_t>(is_ss ? 1 : 0)
                            });
                        }
                    }
                }
            }
        }

        slot_rel_scores[m].assign(NC, -30.0f);
        float max_c = -1e30f;
        for (int ci_idx = 0; ci_idx < NC; ci_idx++) {
            for (int th = 0; th < max_threads; th++) {
                if (tls_cbest[th][ci_idx] > slot_rel_scores[m][ci_idx]) {
                    slot_rel_scores[m][ci_idx] = tls_cbest[th][ci_idx];
                }
            }
            if (slot_rel_scores[m][ci_idx] > max_c) max_c = slot_rel_scores[m][ci_idx];
        }
        for (int ci_idx = 0; ci_idx < NC; ci_idx++) slot_rel_scores[m][ci_idx] -= max_c;

        prune_word_beam(tls_w, word_beam_w, wbeam, w_parents[step], w_cands[step]);
    }

    best_cand_idx.resize(NW);
    int cur = 0;
    for (int step = NW - 1; step >= 0; step--) {
        int m = backward ? (NW - 1 - step) : step;
        best_cand_idx[m] = w_cands[step][cur];
        cur = w_parents[step][cur];
    }
}

static inline void build_slot_candidates(
    const C23Models &M,
    const CipherInput &ci,
    const std::vector<std::array<float, 29>> &gamma,
    const std::vector<uint8_t> &p_a,
    const std::vector<uint8_t> &p_b,
    int max_dict_cand,
    std::vector<std::vector<C23SlotCand>> &slot_cands
) {
    const int NW = static_cast<int>(ci.words.size());
    slot_cands.assign(NW, {});
    #pragma omp parallel for schedule(dynamic)
    for (int m = 0; m < NW; m++) {
        int s = ci.words[m].start;
        int L = ci.words[m].len;
        auto &sc_out = slot_cands[m];

        if (L >= 1 && L <= 24) {
            const auto &bucket = M.words_by_len[L];
            std::vector<std::pair<float, uint32_t>> scored;
            scored.reserve(bucket.size());
            for (uint32_t wid : bucket) {
                const uint8_t *wp = M.word_ptr(wid);
                float g = 0.80f * M.ug_logp[wid];
                for (int j = 0; j < L; j++) g += gamma[s + j][wp[j]];
                scored.push_back({g, wid});
            }
            int cap_for_len = (L <= 8) ? max_dict_cand : std::min(max_dict_cand, 128);
            int keep = std::min(static_cast<int>(scored.size()), cap_for_len);
            if (static_cast<int>(scored.size()) > keep) {
                std::nth_element(scored.begin(), scored.begin() + keep, scored.end(),
                    [](const auto &a, const auto &b) { return a.first > b.first; });
                scored.resize(keep);
            }
            std::sort(scored.begin(), scored.end(),
                [](const auto &a, const auto &b) { return a.first > b.first; });
            for (const auto &pr : scored) {
                const uint8_t *wp = M.word_ptr(pr.second);
                sc_out.push_back({pr.second, std::vector<uint8_t>(wp, wp + L), 0.0f});
            }
        }

        std::vector<uint8_t> c_gam(L), c_a(L), c_b(L);
        for (int j = 0; j < L; j++) {
            int best_p = 0;
            for (int p = 1; p < 29; p++) if (gamma[s + j][p] > gamma[s + j][best_p]) best_p = p;
            c_gam[j] = static_cast<uint8_t>(best_p);
            c_a[j] = p_a[s + j];
            c_b[j] = p_b[s + j];
        }
        uint32_t oov_id = M.num_words + 10;
        for (const auto &vec : {c_gam, c_a, c_b}) {
            bool exists = false;
            for (const auto &ec : sc_out) {
                if (ec.runes == vec) { exists = true; break; }
            }
            if (!exists) sc_out.push_back({oov_id++, vec, -19.6f - 0.65f * L});
        }
    }
}
