// c23_pingpong_polish.cpp - 11E Branch-B v2: Zero-Bias L2-Key-Trigram Full-185k Pool + 1-Edit Proper-Name Consensus + 1W/2W/3W GPU<->C++ Ping-Pong
// Strictly zero external lookup, <= 450 lines.

#include "c23_polisher.hpp"
#include <chrono>
#include <map>
#include <unordered_map>

struct PairPriorEntry {
    uint32_t w0;
    uint32_t w1;
    float bonus;
};

struct PingPongInput {
    std::vector<uint8_t> P_init;
    std::vector<uint32_t> wids_init;
    std::vector<uint8_t> high_conf_p;
    std::unordered_map<uint32_t, std::vector<int>> k_cache_pos;
    std::vector<std::vector<std::pair<uint32_t, float>>> slot_neural;
    std::vector<std::vector<PairPriorEntry>> pair_neural;

    bool load(const std::string &path, int T, int NW) {
        std::ifstream f(path);
        if (!f) return false;
        P_init.resize(T);
        for (int t = 0; t < T; t++) {
            int x;
            if (!(f >> x)) return false;
            P_init[t] = static_cast<uint8_t>(x);
        }
        wids_init.resize(NW);
        high_conf_p.resize(NW);
        for (int m = 0; m < NW; m++) {
            int hc = 0;
            if (!(f >> wids_init[m] >> hc)) return false;
            high_conf_p[m] = static_cast<uint8_t>(hc);
        }
        int n_kc = 0;
        if (!(f >> n_kc)) return false;
        for (int i = 0; i < n_kc; i++) {
            uint32_t kw;
            int pos;
            f >> kw >> pos;
            k_cache_pos[kw].push_back(pos);
        }
        slot_neural.assign(NW, {});
        int n_sn = 0;
        if (!(f >> n_sn)) return false;
        for (int i = 0; i < n_sn; i++) {
            int m, cnt;
            f >> m >> cnt;
            for (int j = 0; j < cnt; j++) {
                uint32_t wid;
                float b;
                f >> wid >> b;
                if (m >= 0 && m < NW) slot_neural[m].push_back({wid, b});
            }
        }
        pair_neural.assign(NW, {});
        int n_pn = 0;
        if (f >> n_pn) {
            for (int i = 0; i < n_pn; i++) {
                int m, cnt;
                f >> m >> cnt;
                for (int j = 0; j < cnt; j++) {
                    uint32_t w0, w1;
                    float b;
                    f >> w0 >> w1 >> b;
                    if (m >= 0 && m < NW - 1) pair_neural[m].push_back({w0, w1, b});
                }
            }
        }
        return true;
    }
};

static inline float lookup_neural_bonus(const std::vector<std::pair<uint32_t, float>> &vec, uint32_t wid) {
    for (const auto &pr : vec) {
        if (pr.first == wid) return pr.second;
    }
    return 0.0f;
}

static inline float lookup_pair_neural_bonus(
    const std::vector<PairPriorEntry> &pvec,
    const std::vector<std::pair<uint32_t, float>> &s0,
    const std::vector<std::pair<uint32_t, float>> &s1,
    uint32_t w0,
    uint32_t w1
) {
    for (const auto &e : pvec) {
        if (e.w0 == w0 && e.w1 == w1) return e.bonus;
    }
    return lookup_neural_bonus(s0, w0) + lookup_neural_bonus(s1, w1);
}

// Zero-bias L2-cache key-bigram/trigram cipher compatibility pre-filter (handles keyskip dsk=0,1 without favoring P_cur!)
static inline float fast_cipher_key_compat(
    const C23Models &M,
    const std::vector<uint8_t> &C,
    const std::vector<uint8_t> &P_cur,
    int s,
    int L,
    const uint8_t *wp,
    bool use_skip,
    float log_supp,
    float log_keep
) {
    const int T = static_cast<int>(C.size());
    const auto &lm1 = M.key7_fwd.lm1;
    const auto &lm2 = M.key7_fwd.lm2;
    const auto &lm3 = M.key7_fwd.lm3;

    float sc = 0.0f;
    int k_prev = (s > 0) ? static_cast<int>((C[s - 1] + 29 - P_cur[s - 1]) % 29) : -1;
    int k_prev2 = (s > 1) ? static_cast<int>((C[s - 2] + 29 - P_cur[s - 2]) % 29) : -1;

    for (int j = 0; j < L; j++) {
        int t = s + j;
        uint8_t ct = C[t];
        int ku = static_cast<int>((ct + 29 - wp[j]) % 29);
        if (k_prev < 0) {
            sc += lm1[ku];
            k_prev = ku;
            continue;
        }
        float extra = (use_skip && t > 0 && ct == C[t - 1]) ? log_keep : 0.0f;
        float lp0 = ((k_prev2 >= 0) ? lm3[(k_prev2 * 29 + k_prev) * 29 + ku] : lm2[k_prev * 29 + ku]) + extra;
        if (use_skip && t > 0) {
            int kcl = static_cast<int>((C[t - 1] + 29 - wp[j]) % 29);
            float lp1_a = (k_prev2 >= 0) ? lm3[(k_prev2 * 29 + k_prev) * 29 + kcl] : lm2[k_prev * 29 + kcl];
            float lp1 = log_supp + lp1_a + lm3[(k_prev * 29 + kcl) * 29 + ku] + extra;
            if (lp1 > lp0) {
                sc += lp1;
                k_prev2 = kcl;
                k_prev = ku;
                continue;
            }
        }
        sc += lp0;
        k_prev2 = k_prev;
        k_prev = ku;
    }
    if (s + L < T && k_prev >= 0) {
        int t = s + L;
        uint8_t ct = C[t];
        int kr = static_cast<int>((ct + 29 - P_cur[t]) % 29);
        float extra = (use_skip && ct == C[t - 1]) ? log_keep : 0.0f;
        float lp0 = ((k_prev2 >= 0) ? lm3[(k_prev2 * 29 + k_prev) * 29 + kr] : lm2[k_prev * 29 + kr]) + extra;
        if (use_skip) {
            int kcl = static_cast<int>((C[t - 1] + 29 - P_cur[t]) % 29);
            float lp1 = log_supp + lm2[k_prev * 29 + kcl] + lm3[(k_prev * 29 + kcl) * 29 + kr] + extra;
            if (lp1 > lp0) lp0 = lp1;
        }
        sc += lp0;
    }
    return sc;
}

int main(int argc, char **argv) {
    if (argc < 5) {
        std::cerr << "Usage: c23_pingpong_polish <models_v5.bin> <cipher.in> <pingpong.in> <out.json>\n";
        return 1;
    }
    auto t0 = std::chrono::high_resolution_clock::now();
    C23Models M;
    if (!M.load(argv[1])) return 2;
    CipherInput ci;
    if (!ci.load(argv[2])) return 3;
    PingPongInput ppi;
    if (!ppi.load(argv[3], ci.T, static_cast<int>(ci.words.size()))) return 4;

    const int NW = static_cast<int>(ci.words.size());
    const bool use_skip = (ci.supp > 1e-6f);
    const float log_supp = use_skip ? std::log(ci.supp) : -1e9f;
    const float log_keep = use_skip ? std::log(1.0f - ci.supp) : 0.0f;

    std::vector<uint8_t> P_cur = ppi.P_init;
    std::vector<uint32_t> cur_wids = ppi.wids_init;
    std::vector<float> cur_oov(NW, 0.0f);
    std::vector<C23SlotCand> chosen_cands(NW);
    for (int m = 0; m < NW; m++) {
        int s = ci.words[m].start, L = ci.words[m].len;
        cur_oov[m] = (cur_wids[m] >= M.num_words) ? (-17.5f - 0.50f * L) : 0.0f;
        chosen_cands[m] = {cur_wids[m], std::vector<uint8_t>(P_cur.begin() + s, P_cur.begin() + s + L), cur_oov[m]};
    }

    // 1. Leave-One-Out Isolated P-Cache
    std::unordered_map<uint32_t, int> p_doc_cnt;
    for (int m = 0; m < NW; m++) {
        uint32_t w = cur_wids[m];
        if (w < M.num_words && ci.words[m].len >= 5 && ppi.high_conf_p[m]) p_doc_cnt[w]++;
    }
    auto p_self_cache_bonus = [&](int m, uint32_t cand_wid) -> float {
        if (cand_wid >= M.num_words || ci.words[m].len < 5) return 0.0f;
        auto it = p_doc_cnt.find(cand_wid);
        if (it == p_doc_cnt.end()) return 0.0f;
        int other_cnt = it->second - ((ppi.wids_init[m] == cand_wid && ppi.high_conf_p[m]) ? 1 : 0);
        return (other_cnt >= 1) ? std::min(2.45f, 1.85f + 0.35f * (other_cnt - 1)) : 0.0f;
    };

    // 2. Document-Internal 1-Edit Fuzzy Proper-Name Consensus (L >= 6, birthday-bound FP < 1e-6!)
    std::vector<std::vector<std::vector<uint8_t>>> slot_oovs(NW);
    #pragma omp parallel for schedule(dynamic, 4)
    for (int m = 0; m < NW; m++) {
        int s = ci.words[m].start, L = ci.words[m].len;
        if (L >= 6 && L <= 20) synth_local_oov_words(M, ci.C, ci.mark, P_cur, ci.supp, s, L, slot_oovs[m]);
    }
    std::map<std::vector<uint8_t>, int> promoted_map;
    for (int m1 = 0; m1 < NW; m1++) {
        if (slot_oovs[m1].empty() || ci.words[m1].len < 6) continue;
        int L = ci.words[m1].len;
        const auto &v1 = slot_oovs[m1][0];
        for (int m2 = m1 + 3; m2 < NW; m2++) {
            if (slot_oovs[m2].empty() || ci.words[m2].len != L) continue;
            const auto &v2 = slot_oovs[m2][0];
            int diff = 0;
            for (int j = 0; j < L; j++) if (v1[j] != v2[j]) diff++;
            int max_d = (L >= 8) ? 1 : 0;
            if (diff <= max_d) {
                promoted_map[v1]++;
                promoted_map[v2]++;
            }
        }
    }

    // 3. Leave-Window-Out Isolated K-Cache
    auto k_self_cache_bonus = [&](int s0, int s1_end, const C23SlotCand *c0, int m0, const C23SlotCand *c1 = nullptr, int m1 = -1, const C23SlotCand *c2 = nullptr, int m2 = -1) -> float {
        int w_lo = std::max(0, s0 - 12), w_hi = std::min(ci.T, s1_end + 12);
        int s_ov0 = (m0 >= 0) ? ci.words[m0].start : -1, e_ov0 = (m0 >= 0) ? (s_ov0 + ci.words[m0].len) : -1;
        int s_ov1 = (m1 >= 0) ? ci.words[m1].start : -1, e_ov1 = (m1 >= 0) ? (s_ov1 + ci.words[m1].len) : -1;
        int s_ov2 = (m2 >= 0) ? ci.words[m2].start : -1, e_ov2 = (m2 >= 0) ? (s_ov2 + ci.words[m2].len) : -1;
        uint8_t lets[112];
        int nl = 0;
        for (int t = w_lo; t < w_hi && nl <= 104; t++) {
            uint8_t pt = (t >= s_ov0 && t < e_ov0) ? c0->runes[t - s_ov0]
                       : ((t >= s_ov1 && t < e_ov1) ? c1->runes[t - s_ov1]
                       : ((t >= s_ov2 && t < e_ov2) ? c2->runes[t - s_ov2] : P_cur[t]));
            uint8_t ku = static_cast<uint8_t>((ci.C[t] + 29 - pt) % 29);
            const auto &rl = M.rune_let[ku];
            lets[nl++] = rl.l0;
            if (rl.n == 2) lets[nl++] = rl.l1;
        }
        float bonus = 0.0f;
        for (int i = 0; i < nl; i++) {
            int32_t u = 0;
            for (int j = i; j < std::min(nl, i + 18); j++) {
                u = M.trie_fwd.child[u][lets[j]];
                if (u < 0) break;
                if (j - i + 1 >= 6 && M.trie_fwd.word_logp[u] > -1e8f) {
                    uint32_t kw = M.trie_fwd.word_wid[u];
                    auto it = ppi.k_cache_pos.find(kw);
                    if (it != ppi.k_cache_pos.end()) {
                        for (int pos : it->second) {
                            if (std::abs(pos - s0) >= 45) { bonus += 1.45f; break; }
                        }
                    }
                }
            }
        }
        return std::min(bonus, 3.2f);
    };

    std::vector<std::vector<C23SlotCand>> pools(NW);
    auto rebuild_pools_zero_bias = [&]() {
        pools.assign(NW, {});
        #pragma omp parallel for schedule(dynamic, 4)
        for (int m = 0; m < NW; m++) {
            int s = ci.words[m].start, L = ci.words[m].len;
            bool is_ss = (ci.words[m].sent_start != 0);
            bool next_is_ss = (m + 1 < NW) ? (ci.words[m + 1].sent_start != 0) : true;
            uint32_t wm1 = (m > 0 && !is_ss) ? cur_wids[m - 1] : M.sent_id;
            uint32_t wm2 = (m >= 2 && !is_ss && ci.words[m - 1].sent_start == 0) ? cur_wids[m - 2] : M.sent_id;
            uint32_t wp1 = (m + 1 < NW && !next_is_ss) ? cur_wids[m + 1] : M.sent_id;

            auto &pool = pools[m];
            auto add_c = [&](const C23SlotCand &c) {
                for (const auto &ex : pool) if (ex.runes == c.runes) return;
                pool.push_back(c);
            };
            add_c(chosen_cands[m]);
            for (const auto &np : ppi.slot_neural[m]) {
                if (np.first < M.num_words && M.word_lens[np.first] == L) {
                    const uint8_t *wp = M.word_ptr(np.first);
                    add_c({np.first, std::vector<uint8_t>(wp, wp + L), 0.0f});
                }
            }
            for (const auto &pe : ppi.pair_neural[m]) {
                if (pe.w0 < M.num_words && M.word_lens[pe.w0] == L) {
                    const uint8_t *wp = M.word_ptr(pe.w0);
                    add_c({pe.w0, std::vector<uint8_t>(wp, wp + L), 0.0f});
                }
            }
            if (m > 0) {
                for (const auto &pe : ppi.pair_neural[m - 1]) {
                    if (pe.w1 < M.num_words && M.word_lens[pe.w1] == L) {
                        const uint8_t *wp = M.word_ptr(pe.w1);
                        add_c({pe.w1, std::vector<uint8_t>(wp, wp + L), 0.0f});
                    }
                }
            }

            if (L >= 1 && L <= 24) {
                const auto &bucket = M.words_by_len[L];
                std::vector<std::pair<float, uint32_t>> rk_ctx, rk_ind;
                rk_ctx.reserve(bucket.size());
                rk_ind.reserve(bucket.size());
                for (uint32_t wid : bucket) {
                    const uint8_t *wp = M.word_ptr(wid);
                    float kc = fast_cipher_key_compat(M, ci.C, P_cur, s, L, wp, use_skip, log_supp, log_keep);
                    float lpl = (m == 0 || is_ss)
                        ? (0.65f * M.ss_logp[wid] + 0.35f * M.word_bigram_logp(M.sent_id, wid))
                        : ((wm1 < M.num_words) ? (M.word_bigram_logp(wm1, wid) + ((wm2 < M.num_words) ? M.word_trigram_bonus(wm2, wm1, wid) : 0.0f)) : M.ug_logp[wid]);
                    float lpr = (wp1 < M.num_words) ? (M.word_bigram_logp(wid, wp1) - M.ug_logp[wp1]) : 0.0f;
                    float nb = lookup_neural_bonus(ppi.slot_neural[m], wid) + p_self_cache_bonus(m, wid);
                    rk_ctx.push_back({0.84f * (lpl + lpr) + 0.78f * kc + nb, wid});
                    rk_ind.push_back({0.84f * M.ug_logp[wid] + 0.80f * kc + nb, wid});
                }
                int k1 = std::min<int>(54, static_cast<int>(rk_ctx.size()));
                if (static_cast<int>(rk_ctx.size()) > k1) {
                    std::nth_element(rk_ctx.begin(), rk_ctx.begin() + k1, rk_ctx.end(), [](const auto &a, const auto &b) { return a.first > b.first; });
                    rk_ctx.resize(k1);
                }
                std::sort(rk_ctx.begin(), rk_ctx.end(), [](const auto &a, const auto &b) { return a.first > b.first; });
                for (const auto &pr : rk_ctx) {
                    const uint8_t *wp = M.word_ptr(pr.second);
                    add_c({pr.second, std::vector<uint8_t>(wp, wp + L), 0.0f});
                }
                int k2 = std::min<int>(28, static_cast<int>(rk_ind.size()));
                if (static_cast<int>(rk_ind.size()) > k2) {
                    std::nth_element(rk_ind.begin(), rk_ind.begin() + k2, rk_ind.end(), [](const auto &a, const auto &b) { return a.first > b.first; });
                    rk_ind.resize(k2);
                }
                std::sort(rk_ind.begin(), rk_ind.end(), [](const auto &a, const auto &b) { return a.first > b.first; });
                for (const auto &pr : rk_ind) {
                    if (pool.size() >= 86) break;
                    const uint8_t *wp = M.word_ptr(pr.second);
                    add_c({pr.second, std::vector<uint8_t>(wp, wp + L), 0.0f});
                }
            }

            uint32_t oov_id = M.num_words + 100 + static_cast<uint32_t>(m * 12);
            for (const auto &pn : promoted_map) {
                if (static_cast<int>(pn.first.size()) == L && !slot_oovs[m].empty()) {
                    int diff = 0;
                    for (int j = 0; j < L; j++) if (pn.first[j] != slot_oovs[m][0][j]) diff++;
                    if (diff <= 2) {
                        add_c({oov_id++, pn.first, -12.6f - 0.33f * L + 0.35f * std::min(pn.second, 6)});
                    }
                }
            }
            if (L >= 7) {
                for (const auto &ov : slot_oovs[m]) {
                    add_c({oov_id++, ov, -16.6f - 0.47f * L});
                }
            }
        }
    };

    for (int sw = 0; sw < 2; sw++) {
        rebuild_pools_zero_bias();
        for (int m = 0; m < NW; m++) {
            const auto &pool = pools[m];
            const int nc = static_cast<int>(pool.size());
            if (nc <= 1) continue;
            int s0 = ci.words[m].start, s1e = s0 + ci.words[m].len;
            std::vector<float> scs(nc, -1e30f);
            #pragma omp parallel for schedule(dynamic, 1)
            for (int i = 0; i < nc; i++) {
                scs[i] = eval_two_sided_sym(M, ci.C, ci.mark, ci.words, ci.supp, P_cur, cur_wids, cur_oov, m, m, m, &pool[i])
                       + p_self_cache_bonus(m, pool[i].wid)
                       + k_self_cache_bonus(s0, s1e, &pool[i], m)
                       + lookup_neural_bonus(ppi.slot_neural[m], pool[i].wid);
            }
            int bi = static_cast<int>(std::max_element(scs.begin(), scs.end()) - scs.begin());
            if (pool[bi].runes != chosen_cands[m].runes) {
                chosen_cands[m] = pool[bi];
                std::copy(pool[bi].runes.begin(), pool[bi].runes.end(), P_cur.begin() + s0);
                cur_wids[m] = pool[bi].wid;
                cur_oov[m] = pool[bi].oov_ug_lp;
            }
        }
    }

    std::vector<std::vector<std::pair<uint16_t, float>>> alts(NW);
    auto refresh_alts = [&]() {
        for (int m = 0; m < NW; m++) {
            const auto &pool = pools[m];
            const int nc = static_cast<int>(pool.size());
            int s0 = ci.words[m].start, s1e = s0 + ci.words[m].len;
            std::vector<float> scs(nc);
            #pragma omp parallel for schedule(dynamic, 1)
            for (int i = 0; i < nc; i++) {
                scs[i] = eval_two_sided_sym(M, ci.C, ci.mark, ci.words, ci.supp, P_cur, cur_wids, cur_oov, m, m, m, &pool[i])
                       + p_self_cache_bonus(m, pool[i].wid)
                       + k_self_cache_bonus(s0, s1e, &pool[i], m)
                       + lookup_neural_bonus(ppi.slot_neural[m], pool[i].wid);
            }
            float mx = *std::max_element(scs.begin(), scs.end());
            alts[m].clear();
            for (int i = 0; i < nc; i++) alts[m].push_back({static_cast<uint16_t>(i), scs[i] - mx});
            std::sort(alts[m].begin(), alts[m].end(), [](const auto &a, const auto &b) { return a.second > b.second; });
        }
    };
    refresh_alts();

    for (int m = 0; m < NW - 1; m++) {
        int n0 = std::min<int>(10, static_cast<int>(alts[m].size()));
        int n1 = std::min<int>(10, static_cast<int>(alts[m + 1].size()));
        if (n0 * n1 <= 1) continue;
        if (ppi.pair_neural[m].empty() && (n0 == 1 || alts[m][1].second < -7.0f) && (n1 == 1 || alts[m + 1][1].second < -7.0f)) continue;
        int tot_p = n0 * n1;
        int s0 = ci.words[m].start, s1e = ci.words[m + 1].start + ci.words[m + 1].len;
        std::vector<float> pscs(tot_p);
        #pragma omp parallel for schedule(dynamic, 1)
        for (int idx = 0; idx < tot_p; idx++) {
            const auto &c0 = pools[m][alts[m][idx / n1].first];
            const auto &c1 = pools[m + 1][alts[m + 1][idx % n1].first];
            pscs[idx] = eval_two_sided_sym(M, ci.C, ci.mark, ci.words, ci.supp, P_cur, cur_wids, cur_oov, m, m + 1, m, &c0, m + 1, &c1)
                      + p_self_cache_bonus(m, c0.wid) + p_self_cache_bonus(m + 1, c1.wid)
                      + k_self_cache_bonus(s0, s1e, &c0, m, &c1, m + 1)
                      + lookup_pair_neural_bonus(ppi.pair_neural[m], ppi.slot_neural[m], ppi.slot_neural[m + 1], c0.wid, c1.wid);
        }
        int bi = static_cast<int>(std::max_element(pscs.begin(), pscs.end()) - pscs.begin());
        const auto &w0 = pools[m][alts[m][bi / n1].first];
        const auto &w1 = pools[m + 1][alts[m + 1][bi % n1].first];
        chosen_cands[m] = w0; chosen_cands[m + 1] = w1;
        std::copy(w0.runes.begin(), w0.runes.end(), P_cur.begin() + ci.words[m].start);
        std::copy(w1.runes.begin(), w1.runes.end(), P_cur.begin() + ci.words[m + 1].start);
        cur_wids[m] = w0.wid; cur_oov[m] = w0.oov_ug_lp;
        cur_wids[m + 1] = w1.wid; cur_oov[m + 1] = w1.oov_ug_lp;
    }

    refresh_alts();
    for (int m = 0; m < NW - 2; m++) {
        if (ci.words[m].len + ci.words[m + 1].len + ci.words[m + 2].len > 21) continue;
        int n0 = std::min<int>(5, static_cast<int>(alts[m].size()));
        int n1 = std::min<int>(5, static_cast<int>(alts[m + 1].size()));
        int n2 = std::min<int>(5, static_cast<int>(alts[m + 2].size()));
        if (n0 * n1 * n2 <= 1) continue;
        bool amb = (n0 > 1 && alts[m][1].second >= -5.5f) || (n1 > 1 && alts[m + 1][1].second >= -5.5f) || (n2 > 1 && alts[m + 2][1].second >= -5.5f);
        if (!amb) continue;
        int tot_t = n0 * n1 * n2;
        int s0 = ci.words[m].start, s2e = ci.words[m + 2].start + ci.words[m + 2].len;
        std::vector<float> tscs(tot_t);
        #pragma omp parallel for schedule(dynamic, 1)
        for (int idx = 0; idx < tot_t; idx++) {
            const auto &c0 = pools[m][alts[m][idx / (n1 * n2)].first];
            const auto &c1 = pools[m + 1][alts[m + 1][(idx / n2) % n1].first];
            const auto &c2 = pools[m + 2][alts[m + 2][idx % n2].first];
            tscs[idx] = eval_two_sided_sym(M, ci.C, ci.mark, ci.words, ci.supp, P_cur, cur_wids, cur_oov, m, m + 2, m, &c0, m + 1, &c1, m + 2, &c2)
                      + p_self_cache_bonus(m, c0.wid) + p_self_cache_bonus(m + 1, c1.wid) + p_self_cache_bonus(m + 2, c2.wid)
                      + k_self_cache_bonus(s0, s2e, &c0, m, &c1, m + 1, &c2, m + 2)
                      + lookup_pair_neural_bonus(ppi.pair_neural[m], ppi.slot_neural[m], ppi.slot_neural[m + 1], c0.wid, c1.wid)
                      + lookup_neural_bonus(ppi.slot_neural[m + 2], c2.wid);
        }
        int bi = static_cast<int>(std::max_element(tscs.begin(), tscs.end()) - tscs.begin());
        const auto &w0 = pools[m][alts[m][bi / (n1 * n2)].first];
        const auto &w1 = pools[m + 1][alts[m + 1][(bi / n2) % n1].first];
        const auto &w2 = pools[m + 2][alts[m + 2][bi % n2].first];
        chosen_cands[m] = w0; chosen_cands[m + 1] = w1; chosen_cands[m + 2] = w2;
        std::copy(w0.runes.begin(), w0.runes.end(), P_cur.begin() + ci.words[m].start);
        std::copy(w1.runes.begin(), w1.runes.end(), P_cur.begin() + ci.words[m + 1].start);
        std::copy(w2.runes.begin(), w2.runes.end(), P_cur.begin() + ci.words[m + 2].start);
        cur_wids[m] = w0.wid; cur_oov[m] = w0.oov_ug_lp;
        cur_wids[m + 1] = w1.wid; cur_oov[m + 1] = w1.oov_ug_lp;
        cur_wids[m + 2] = w2.wid; cur_oov[m + 2] = w2.oov_ug_lp;
    }
    refresh_alts();

    auto t1 = std::chrono::high_resolution_clock::now();
    std::cerr << "[C23-PingPong-v2] fuzzy_names=" << promoted_map.size()
              << " p_cache=" << p_doc_cnt.size() << " k_cache=" << ppi.k_cache_pos.size()
              << " elapsed=" << std::chrono::duration<double>(t1 - t0).count() << "s\n";

    std::ofstream out(argv[4]);
    out << "{\n  \"T\": " << ci.T << ",\n  \"NW\": " << NW << ",\n  \"supp\": " << ci.supp << ",\n  \"final_P\": [";
    for (size_t i = 0; i < P_cur.size(); i++) {
        if (i) out << ",";
        out << static_cast<int>(P_cur[i]);
    }
    out << "],\n  \"slots\": [\n";
    for (int m = 0; m < NW; m++) {
        out << "    {\"m\":" << m << ",\"s\":" << ci.words[m].start << ",\"L\":" << ci.words[m].len
            << ",\"ss\":" << ci.words[m].sent_start << ",\"chosen_wid\":" << chosen_cands[m].wid << ",\"alts\":[";
        int wr = 0;
        for (const auto &pr : alts[m]) {
            if (wr >= 12) break;
            if (wr++) out << ",";
            const auto &alt = pools[m][pr.first];
            out << "{\"wid\":" << alt.wid << ",\"rel\":" << pr.second << ",\"r\":[";
            for (size_t j = 0; j < alt.runes.size(); j++) {
                if (j) out << ",";
                out << static_cast<int>(alt.runes[j]);
            }
            out << "]}";
        }
        out << "]}" << (m + 1 < NW ? "," : "") << "\n";
    }
    out << "  ]\n}\n";
    return 0;
}
