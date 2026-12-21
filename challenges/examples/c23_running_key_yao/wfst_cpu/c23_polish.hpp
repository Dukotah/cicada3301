#pragma once
#include "c23_wfst_rev.hpp"
#include <unordered_map>

namespace c23 {

struct VecHashU8 {
    size_t operator()(const std::vector<uint8_t>& v) const noexcept {
        uint64_t h = 14695981039346656037ULL;
        for (uint8_t x : v) { h ^= x; h *= 1099511628211ULL; }
        return (size_t)h;
    }
};

template <typename CipherT>
struct BilateralPolisher {
    const ModelBundle& mb;
    const KWfstTries& ktries;
    const KWfstTriesRev& ktries_rev;
    const FastBigramHash& bghash;
    const FastTrigramHash& tghash;
    const std::unordered_map<std::vector<uint8_t>, uint32_t, VecHashU8>& wmap;
    const std::vector<float>& uni_P;
    const CipherT& pc;
    const std::vector<std::array<float, N_RUNES>>& L_bidir7;
    float supp;
    bool has_skip;
    float log_supp;
    float log_1msupp;

    static constexpr float WP_WORD = 0.93f;
    static constexpr float WP_CHAR = 0.07f;
    float WK_WORD = 0.76f;
    float WK_CHAR = 0.24f;
    float K_OOV_PEN = -2.45f;
    static constexpr int K_LOC_BEAM = 28;

    using KPair = std::pair<KStreamState, float>;

    BilateralPolisher(
        const ModelBundle& mb_,
        const KWfstTries& kt_,
        const KWfstTriesRev& ktr_,
        const FastBigramHash& bg_,
        const FastTrigramHash& tg_,
        const std::unordered_map<std::vector<uint8_t>, uint32_t, VecHashU8>& wm_,
        const std::vector<float>& up_,
        const CipherT& pc_,
        const std::vector<std::array<float, N_RUNES>>& l7_,
        float supp_,
        bool cross_lang_key_ = false)
        : mb(mb_), ktries(kt_), ktries_rev(ktr_), bghash(bg_), tghash(tg_),
          wmap(wm_), uni_P(up_), pc(pc_), L_bidir7(l7_), supp(supp_)
    {
        has_skip = (supp > 1e-6f);
        log_supp = has_skip ? std::log(supp) : NEG_INF;
        log_1msupp = has_skip ? std::log(1.0f - supp) : 0.0f;
        if (cross_lang_key_) { WK_WORD = 0.34f; WK_CHAR = 0.66f; K_OOV_PEN = -0.90f; }
    }

    inline uint32_t lookup_slot_wid(const std::vector<uint8_t>& P, int m) const {
        if (m < 0 || m >= (int)pc.slots.size()) return UINT32_MAX;
        const auto& sl = pc.slots[m];
        std::vector<uint8_t> rw(P.begin() + sl.start, P.begin() + sl.start + sl.len);
        auto it = wmap.find(rw);
        if (it != wmap.end() && uni_P[it->second] > -1e20f) return it->second;
        return UINT32_MAX;
    }

    float score_p_bilateral(const std::vector<uint8_t>& P, int m_lo, int m_hi) const {
        const int M = (int)pc.slots.size();
        int eval_lo = std::max(0, m_lo - 1);
        int eval_hi = std::min(M - 1, m_hi + 2);

        uint32_t p2 = UINT32_MAX, p1 = UINT32_MAX;
        if (m_lo >= 1 && !pc.slots[m_lo - 1].is_period) {
            p1 = lookup_slot_wid(P, m_lo - 1);
            if (m_lo >= 2 && !pc.slots[m_lo - 2].is_period) p2 = lookup_slot_wid(P, m_lo - 2);
        }

        uint32_t st_c = mb.char_p_fwd.root_ctx_child[SP_SYM];
        float p_word_sc = 0.0f, p_char_sc = 0.0f;

        for (int m = eval_lo; m <= eval_hi; ++m) {
            const auto& sl = pc.slots[m];
            float w_cp = 0.0f;
            for (int j = 0; j < sl.len; ++j) w_cp += mb.char_p_fwd.step(st_c, P[sl.start + j], st_c);
            w_cp += mb.char_p_fwd.step(st_c, SP_SYM, st_c);
            if (m < m_lo) continue;

            p_char_sc += w_cp;
            uint32_t wid = lookup_slot_wid(P, m);
            if (wid != UINT32_MAX) {
                const auto& we = mb.words[wid];
                float lu = uni_P[wid];
                if (m == 0 || sl.is_sent_start) p_word_sc += lu + (we.log_sent_start - we.log_uni);
                else if (p1 != UINT32_MAX) p_word_sc += lu + word_lm_delta(mb, bghash, tghash, p2, p1, wid);
                else p_word_sc += lu;
                p_word_sc += (sl.is_period ? we.log_period_bonus : we.log_hyphen_bonus);
                p2 = sl.is_period ? UINT32_MAX : p1;
                p1 = sl.is_period ? UINT32_MAX : wid;
            } else {
                float oov_w = (-2.25f - 0.04f * (sl.len - 1) + w_cp - WP_CHAR * w_cp) / WP_WORD;
                p_word_sc += oov_w;
                p2 = sl.is_period ? UINT32_MAX : p1;
                p1 = UINT32_MAX;
            }
        }
        return WP_WORD * p_word_sc + WP_CHAR * p_char_sc;
    }

    static void prune_k_beam(std::vector<KPair>& cands, std::vector<KPair>& out) {
        if (cands.empty()) { out.clear(); return; }
        float best = NEG_INF;
        for (const auto& kv : cands) best = std::max(best, kv.second);

        std::sort(cands.begin(), cands.end(), [](const KPair& a, const KPair& b) {
            if (a.first.k_sub != b.first.k_sub) return a.first.k_sub < b.first.k_sub;
            if (a.first.k_node != b.first.k_node) return a.first.k_node < b.first.k_node;
            if (a.first.prev_k_wid != b.first.prev_k_wid) return a.first.prev_k_wid < b.first.prev_k_wid;
            if (a.first.forbid_tc != b.first.forbid_tc) return a.first.forbid_tc < b.first.forbid_tc;
            return a.second > b.second;
        });
        out.clear();
        for (const auto& kv : cands) {
            if (kv.second < best - 11.5f) continue;
            if (!out.empty() &&
                out.back().first.k_sub == kv.first.k_sub &&
                out.back().first.k_node == kv.first.k_node &&
                out.back().first.prev_k_wid == kv.first.prev_k_wid &&
                out.back().first.forbid_tc == kv.first.forbid_tc) continue;
            out.push_back(kv);
        }
        if ((int)out.size() > K_LOC_BEAM) {
            std::nth_element(out.begin(), out.begin() + K_LOC_BEAM, out.end(),
                [](const KPair& a, const KPair& b) { return a.second > b.second; });
            out.resize(K_LOC_BEAM);
        }
    }

    void step_k_fwd_pos(const std::vector<KPair>& in_b, uint8_t p, int t, int win_l, int win_r,
                        std::vector<KPair>& out_b) const {
        const int T = (int)pc.C.size();
        uint8_t ct = pc.C[t], k_acc = (ct + N_RUNES - p) % N_RUNES;
        bool csk = has_skip && (t >= 1);
        uint8_t k_bad = csk ? ((pc.C[t - 1] + N_RUNES - p) % N_RUNES) : 0;
        float dbl = (csk && ct == pc.C[t - 1]) ? log_1msupp : 0.0f;
        bool near_win_edge = (t < win_l + 6 || t >= win_r - 5 || t < 8 || t >= T - 8);

        auto emit_eps = [&](const KStreamState& base_ks, float base_sc, int nsub,
                            uint32_t cwid, uint32_t old_p, std::vector<KPair>& dst) {
            KStreamState s1 = base_ks;
            s1.k_sub = (uint8_t)nsub; s1.k_node = 0;
            s1.prev2_k_wid = old_p; s1.prev_k_wid = cwid; s1.forbid_tc = 0;
            dst.emplace_back(s1, base_sc);
            if (nsub == 0) {
                const auto& rn = ktries.sub[0].nodes[0];
                for (uint32_t ti = 0; ti < rn.term_count; ++ti) {
                    const auto& tw = ktries.sub[0].terms[rn.term_start + ti];
                    if (tw.next_tc == 0) continue;
                    float bg = word_lm_delta(mb, bghash, tghash, old_p, cwid, tw.wid);
                    KStreamState se = s1;
                    se.k_sub = tw.next_tc; se.prev2_k_wid = cwid; se.prev_k_wid = tw.wid;
                    dst.emplace_back(se, base_sc + WK_WORD * (tw.log_uni + bg));
                }
            }
        };

        auto adv_one = [&](const KStreamState& ks, float sc_in, uint8_t r_raw, std::vector<KPair>& dst) {
            uint32_t nck;
            float clp = mb.char_k_fwd.step(ks.st_k_char, r_raw, nck);
            float c_add = WK_CHAR * clp;
            auto step_sub = [&](int sid, int nid, uint32_t p2, uint32_t p1, uint8_t forb, float bs) {
                const auto& st = ktries.sub[sid];
                int nxt = st.nodes[nid].child[r_raw];
                if (nxt < 0) return;
                const auto& nnd = st.nodes[nxt];
                float sn = bs + WK_WORD * (nnd.Z - st.nodes[nid].Z) + c_add;
                if (nnd.child_mask != 0) dst.emplace_back(KStreamState{nxt, p1, p2, nck, (uint8_t)sid, forb}, sn);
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
                    float so = sc_in + (near_win_edge ? -0.20f : K_OOV_PEN) + clp;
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
                float so = sc_in + (near_win_edge ? -0.03f : -0.16f) + clp;
                dst.emplace_back(KStreamState{0, UINT32_MAX, ks.prev2_k_wid, nck, 7, 0}, so);
                emit_eps(KStreamState{0, UINT32_MAX, ks.prev2_k_wid, nck, 0, 0}, so, 0, UINT32_MAX, ks.prev2_k_wid, dst);
            }
        };

        std::vector<KPair> raw_cands, mid_b;
        raw_cands.reserve(in_b.size() * 8);
        for (const auto& kv : in_b) {
            float bs = kv.second + dbl;
            adv_one(kv.first, bs, k_acc, raw_cands);
            if (csk) {
                mid_b.clear();
                adv_one(kv.first, bs + log_supp, k_bad, mid_b);
                for (const auto& m : mid_b) adv_one(m.first, m.second, k_acc, raw_cands);
            }
        }
        prune_k_beam(raw_cands, out_b);
    }

    void step_k_rev_pos(const std::vector<KPair>& in_b, uint8_t p, int t, int win_l, int win_r,
                        std::vector<KPair>& out_b) const {
        const int T = (int)pc.C.size();
        uint8_t ct = pc.C[t], k_acc = (ct + N_RUNES - p) % N_RUNES;
        bool csk = has_skip && (t >= 1);
        uint8_t k_bad = csk ? ((pc.C[t - 1] + N_RUNES - p) % N_RUNES) : 0;
        float dbl = (csk && ct == pc.C[t - 1]) ? log_1msupp : 0.0f;
        bool near_win_edge = (t < win_l + 5 || t >= win_r - 6 || t < 8 || t >= T - 8);

        auto emit_eps = [&](const KStreamState& base_ks, float base_sc, int nsub,
                            uint32_t cwid, uint32_t old_r1, uint8_t mf, std::vector<KPair>& dst) {
            KStreamState s1 = base_ks;
            s1.k_sub = (uint8_t)nsub; s1.k_node = 0;
            s1.prev2_k_wid = old_r1; s1.prev_k_wid = cwid; s1.forbid_tc = mf;
            dst.emplace_back(s1, base_sc);
            if (nsub == 0) {
                const auto& rn = ktries_rev.sub[0].nodes[0];
                for (uint32_t ti = 0; ti < rn.term_count; ++ti) {
                    const auto& tw = ktries_rev.sub[0].terms[rn.term_start + ti];
                    if (tw.next_tc == 0) continue;
                    float bg = rev_word_lm_delta(mb, bghash, tghash, tw.wid, cwid, old_r1);
                    KStreamState se = s1;
                    se.k_sub = tw.next_tc; se.prev2_k_wid = cwid; se.prev_k_wid = tw.wid;
                    se.forbid_tc = (uint8_t)(tw.fuse_mask & 0x80u);
                    dst.emplace_back(se, base_sc + WK_WORD * (tw.log_uni + bg));
                }
            }
        };

        auto adv_one = [&](const KStreamState& ks, float sc_in, uint8_t r_raw, std::vector<KPair>& dst) {
            uint32_t nck;
            float clp = mb.char_k_rev.step(ks.st_k_char, r_raw, nck);
            float c_add = WK_CHAR * clp;
            auto step_sub = [&](int sid, int nid, uint32_t r1, uint32_t r2, uint8_t forb, float bs) {
                const auto& st = ktries_rev.sub[sid];
                int nxt = st.nodes[nid].child[r_raw];
                if (nxt < 0) return;
                const auto& nnd = st.nodes[nxt];
                float sn = bs + WK_WORD * (nnd.Z - st.nodes[nid].Z) + c_add;
                if (nnd.child_mask != 0) dst.emplace_back(KStreamState{nxt, r1, r2, nck, (uint8_t)sid, forb}, sn);
                for (uint32_t ti = 0; ti < nnd.term_count; ++ti) {
                    const auto& tw = st.terms[nnd.term_start + ti];
                    uint8_t cf = (uint8_t)(tw.fuse_mask & 0x7Fu), cfb = (uint8_t)(forb & 0x7Fu);
                    if (cfb > 0 && sid == 0 && (cf & (1 << cfb))) continue;
                    float comp = WK_WORD * ((tw.log_uni - nnd.Z + st.nodes[0].Z) + rev_word_lm_delta(mb, bghash, tghash, tw.wid, r1, r2));
                    emit_eps(KStreamState{0, tw.wid, r1, nck, 0, 0}, sn + comp, tw.next_tc, tw.wid, r1, (uint8_t)(tw.fuse_mask & 0x80u), dst);
                }
            };
            if (ks.k_sub == 0) {
                step_sub(0, ks.k_node, ks.prev_k_wid, ks.prev2_k_wid, ks.forbid_tc, sc_in);
                if (ks.k_node == 0) {
                    float so = sc_in + (near_win_edge ? -0.20f : K_OOV_PEN) + clp;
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
                        const auto& rn = ktries_rev.sub[0].nodes[0];
                        for (uint32_t ti = 0; ti < rn.term_count; ++ti) {
                            const auto& tw = ktries_rev.sub[0].terms[rn.term_start + ti];
                            uint8_t cf = (uint8_t)(tw.fuse_mask & 0x7Fu);
                            if (tw.next_tc == 0 || (cf & (1 << rtc))) continue;
                            float bg = rev_word_lm_delta(mb, bghash, tghash, tw.wid, ks.prev_k_wid, ks.prev2_k_wid);
                            dst.emplace_back(KStreamState{0, tw.wid, ks.prev_k_wid, nck, tw.next_tc, (uint8_t)(tw.fuse_mask & 0x80u)}, sf + WK_WORD * (tw.log_uni + bg));
                        }
                    }
                }
            } else {
                float so = sc_in + (near_win_edge ? -0.03f : -0.16f) + clp;
                dst.emplace_back(KStreamState{0, UINT32_MAX, ks.prev2_k_wid, nck, 7, 0}, so);
                emit_eps(KStreamState{0, UINT32_MAX, ks.prev2_k_wid, nck, 0, 0}, so, 0, UINT32_MAX, ks.prev2_k_wid, 0, dst);
            }
        };

        std::vector<KPair> raw_cands, mid_b;
        raw_cands.reserve(in_b.size() * 8);
        for (const auto& kv : in_b) {
            float bs = kv.second + dbl;
            mid_b.clear();
            adv_one(kv.first, bs, k_acc, mid_b);
            for (const auto& m : mid_b) raw_cands.push_back(m);
            if (csk) for (const auto& m : mid_b) adv_one(m.first, m.second + log_supp, k_bad, raw_cands);
        }
        prune_k_beam(raw_cands, out_b);
    }

    void init_window_k_beams(const std::vector<uint8_t>& P, int span_s, int span_e,
                             int& win_l, int& win_r,
                             std::vector<KPair>& fwd_enter, std::vector<KPair>& rev_enter) const {
        const int T = (int)pc.C.size();
        win_l = std::max(0, span_s - 20);
        win_r = std::min(T, span_e + 20);

        fwd_enter.clear();
        fwd_enter.emplace_back(KStreamState{0, UINT32_MAX, UINT32_MAX, 0u, 7, 0}, 0.0f);
        fwd_enter.emplace_back(KStreamState{0, UINT32_MAX, UINT32_MAX, 0u, 0, 0}, -0.15f);
        std::vector<KPair> nxt;
        for (int t = win_l; t < span_s; ++t) { step_k_fwd_pos(fwd_enter, P[t], t, win_l, win_r, nxt); fwd_enter.swap(nxt); }

        rev_enter.clear();
        rev_enter.emplace_back(KStreamState{0, UINT32_MAX, UINT32_MAX, 0u, 7, 0}, 0.0f);
        rev_enter.emplace_back(KStreamState{0, UINT32_MAX, UINT32_MAX, 0u, 0, 0}, -0.15f);
        for (int t = win_r - 1; t >= span_e; --t) { step_k_rev_pos(rev_enter, P[t], t, win_l, win_r, nxt); rev_enter.swap(nxt); }
    }

    float eval_span_with_cached_k(const std::vector<uint8_t>& P, int m_lo, int m_hi,
                                  int span_s, int span_e, int win_l, int win_r,
                                  const std::vector<KPair>& fwd_enter,
                                  const std::vector<KPair>& rev_enter) const {
        float p_sc = score_p_bilateral(P, m_lo, m_hi);
        std::vector<KPair> cur = fwd_enter, nxt;
        for (int t = span_s; t < win_r; ++t) { step_k_fwd_pos(cur, P[t], t, win_l, win_r, nxt); cur.swap(nxt); }
        float kf = NEG_INF;
        for (const auto& kv : cur) kf = std::max(kf, kv.second);

        cur = rev_enter;
        for (int t = span_e - 1; t >= win_l; --t) { step_k_rev_pos(cur, P[t], t, win_l, win_r, nxt); cur.swap(nxt); }
        float kr = NEG_INF;
        for (const auto& kv : cur) kr = std::max(kr, kv.second);

        return p_sc + 0.50f * (kf + kr);
    }

    void top_dict_words_for_slot(const std::vector<uint8_t>& P, int m, int top_k, std::vector<uint32_t>& out_wids) const {
        const auto& sl = pc.slots[m];
        const int L = sl.len;
        out_wids.clear();
        if (L > MAX_WORD_LEN) return;
        const auto& pool = mb.words_by_len[L];
        if (pool.empty()) return;

        uint32_t p2 = UINT32_MAX, p1 = UINT32_MAX, n1 = UINT32_MAX, n2 = UINT32_MAX;
        if (m >= 1 && !pc.slots[m - 1].is_period) {
            p1 = lookup_slot_wid(P, m - 1);
            if (m >= 2 && !pc.slots[m - 2].is_period) p2 = lookup_slot_wid(P, m - 2);
        }
        if (!sl.is_period && m + 1 < (int)pc.slots.size()) {
            n1 = lookup_slot_wid(P, m + 1);
            if (!pc.slots[m + 1].is_period && m + 2 < (int)pc.slots.size()) n2 = lookup_slot_wid(P, m + 2);
        }

        std::vector<std::pair<float, uint32_t>> scored;
        scored.reserve(pool.size());
        for (uint32_t wid : pool) {
            float lu = uni_P[wid];
            if (lu <= -1e20f) continue;
            float g_sum = 0.0f;
            const auto& we = mb.words[wid];
            for (int j = 0; j < L; ++j) g_sum += L_bidir7[sl.start + j][we.runes[j]];
            if (g_sum < -8.0f * L) continue;

            float sc = lu + 0.50f * g_sum + (sl.is_period ? we.log_period_bonus : we.log_hyphen_bonus);
            if (m == 0 || sl.is_sent_start) sc += (we.log_sent_start - we.log_uni);
            else if (p1 != UINT32_MAX) sc += word_lm_delta(mb, bghash, tghash, p2, p1, wid);
            if (n1 != UINT32_MAX) {
                sc += word_lm_delta(mb, bghash, tghash, p1, wid, n1);
                if (n2 != UINT32_MAX) sc += word_lm_delta(mb, bghash, tghash, wid, n1, n2);
            }
            scored.emplace_back(sc, wid);
        }
        int keep = std::min((int)scored.size(), top_k);
        if ((int)scored.size() > keep) {
            std::nth_element(scored.begin(), scored.begin() + keep, scored.end(),
                [](const auto& a, const auto& b) { return a.first > b.first; });
        }
        out_wids.resize(keep);
        for (int i = 0; i < keep; ++i) out_wids[i] = scored[i].second;
    }

    void polish(std::vector<uint8_t>& P_dec,
                const std::vector<const std::vector<uint8_t>*>& alt_decodings,
                int& out_islands_flipped, int& out_w1_flipped, int& out_w2_flipped) const {
        const int M = (int)pc.slots.size();
        out_islands_flipped = 0; out_w1_flipped = 0; out_w2_flipped = 0;

        // 1) Multi-Word Disagreement Island Arbitration across Fwd1, Rev1, Fwd2, Rev2 (first 4 entries in alt_decodings)
        int n_wfst_alts = std::min((int)alt_decodings.size(), 4);
        int m_idx = 0;
        while (m_idx < M) {
            const auto& sl = pc.slots[m_idx];
            bool all_same = true;
            for (int ai = 0; ai < n_wfst_alts; ++ai) {
                if (std::memcmp(&P_dec[sl.start], &(*alt_decodings[ai])[sl.start], sl.len) != 0) { all_same = false; break; }
            }
            if (all_same) { m_idx++; continue; }

            int m_lo = m_idx, m_hi = m_idx;
            while (m_hi + 1 < M && m_hi - m_lo < 12) {
                const auto& sn = pc.slots[m_hi + 1];
                bool nxt_same = true;
                for (int ai = 0; ai < n_wfst_alts; ++ai) {
                    if (std::memcmp(&P_dec[sn.start], &(*alt_decodings[ai])[sn.start], sn.len) != 0) { nxt_same = false; break; }
                }
                if (nxt_same) break;
                m_hi++;
            }

            int span_s = pc.slots[m_lo].start, span_e = pc.slots[m_hi].start + pc.slots[m_hi].len;
            int span_len = span_e - span_s;

            std::vector<std::vector<uint8_t>> cands;
            cands.emplace_back(P_dec.begin() + span_s, P_dec.begin() + span_e);
            for (int ai = 0; ai < n_wfst_alts; ++ai) {
                std::vector<uint8_t> sp(alt_decodings[ai]->begin() + span_s, alt_decodings[ai]->begin() + span_e);
                bool dup = false;
                for (const auto& ex : cands) if (ex == sp) { dup = true; break; }
                if (!dup) cands.push_back(std::move(sp));
            }
            if (cands.size() > 1) {
                int win_l, win_r;
                std::vector<KPair> fwd_ent, rev_ent;
                init_window_k_beams(P_dec, span_s, span_e, win_l, win_r, fwd_ent, rev_ent);
                float best_sc = eval_span_with_cached_k(P_dec, m_lo, m_hi, span_s, span_e, win_l, win_r, fwd_ent, rev_ent);
                int best_ci = 0;
                for (size_t ci = 1; ci < cands.size(); ++ci) {
                    std::memcpy(&P_dec[span_s], cands[ci].data(), span_len);
                    float sc = eval_span_with_cached_k(P_dec, m_lo, m_hi, span_s, span_e, win_l, win_r, fwd_ent, rev_ent);
                    if (sc > best_sc + 0.15f) { best_sc = sc; best_ci = (int)ci; }
                }
                std::memcpy(&P_dec[span_s], cands[best_ci].data(), span_len);
                if (best_ci != 0) out_islands_flipped++;
            }
            m_idx = m_hi + 1;
        }

        // 2) Fast Targeted 1-Word & 2-Word Bilateral Polish ONLY on uncertain / rare / disputed regions (< 1.2s!)
        std::vector<uint8_t> slot_uncertain(M, 0);
        for (int m = 0; m < M; ++m) {
            const auto& sl = pc.slots[m];
            bool diff = false;
            for (const auto* alt : alt_decodings) {
                if (std::memcmp(&P_dec[sl.start], &(*alt)[sl.start], sl.len) != 0) { diff = true; break; }
            }
            uint32_t wid = lookup_slot_wid(P_dec, m);
            bool rare_or_oov = (wid == UINT32_MAX || uni_P[wid] < -13.5f);
            if (diff || rare_or_oov) {
                for (int d = -1; d <= 1; ++d) if (m + d >= 0 && m + d < M) slot_uncertain[m + d] = 1;
            }
        }

        std::vector<uint32_t> top_wids;
        for (int m = 0; m < M; ++m) {
            if (!slot_uncertain[m]) continue;
            const auto& sl = pc.slots[m];
            if (sl.len > 16) continue;
            int span_s = sl.start, span_e = sl.start + sl.len;

            std::vector<std::vector<uint8_t>> cands;
            cands.emplace_back(P_dec.begin() + span_s, P_dec.begin() + span_e);
            auto add_cand = [&](const uint8_t* ptr) {
                std::vector<uint8_t> v(ptr, ptr + sl.len);
                for (const auto& ex : cands) if (ex == v) return;
                cands.push_back(std::move(v));
            };
            for (const auto* alt : alt_decodings) add_cand(&(*alt)[span_s]);
            top_dict_words_for_slot(P_dec, m, 18, top_wids);
            for (uint32_t wid : top_wids) add_cand(mb.words[wid].runes);
            if (cands.size() <= 1) continue;

            int win_l, win_r;
            std::vector<KPair> fwd_ent, rev_ent;
            init_window_k_beams(P_dec, span_s, span_e, win_l, win_r, fwd_ent, rev_ent);
            float best_sc = eval_span_with_cached_k(P_dec, m, m, span_s, span_e, win_l, win_r, fwd_ent, rev_ent);
            int best_ci = 0;
            for (size_t ci = 1; ci < cands.size(); ++ci) {
                std::memcpy(&P_dec[span_s], cands[ci].data(), sl.len);
                float sc = eval_span_with_cached_k(P_dec, m, m, span_s, span_e, win_l, win_r, fwd_ent, rev_ent);
                if (sc > best_sc + 0.75f) { best_sc = sc; best_ci = (int)ci; }
            }
            std::memcpy(&P_dec[span_s], cands[best_ci].data(), sl.len);
            if (best_ci != 0) out_w1_flipped++;
        }

        std::vector<uint32_t> w1_list, w2_list;
        for (int m = 0; m + 1 < M; ++m) {
            if (!slot_uncertain[m] && !slot_uncertain[m + 1]) continue;
            const auto& sl1 = pc.slots[m];
            const auto& sl2 = pc.slots[m + 1];
            int L1 = sl1.len, L2 = sl2.len;
            if (L1 + L2 > 9) continue;

            int span_s = sl1.start, span_e = sl2.start + L2, span_len = L1 + L2;
            top_dict_words_for_slot(P_dec, m, 6, w1_list);
            top_dict_words_for_slot(P_dec, m + 1, 6, w2_list);

            std::vector<std::vector<uint8_t>> cands;
            cands.emplace_back(P_dec.begin() + span_s, P_dec.begin() + span_e);
            auto add_pair = [&](const uint8_t* p1_ptr, const uint8_t* p2_ptr) {
                std::vector<uint8_t> v(span_len);
                std::memcpy(v.data(), p1_ptr, L1);
                std::memcpy(v.data() + L1, p2_ptr, L2);
                for (const auto& ex : cands) if (ex == v) return;
                cands.push_back(std::move(v));
            };
            for (const auto* alt : alt_decodings) add_pair(&(*alt)[sl1.start], &(*alt)[sl2.start]);

            struct PairCand { float sc; uint32_t u, v; };
            std::vector<PairCand> p_ranked;
            uint32_t prev1 = (m >= 1 && !pc.slots[m - 1].is_period) ? lookup_slot_wid(P_dec, m - 1) : UINT32_MAX;
            uint32_t prev2 = (prev1 != UINT32_MAX && m >= 2 && !pc.slots[m - 2].is_period) ? lookup_slot_wid(P_dec, m - 2) : UINT32_MAX;
            uint32_t next1 = (!sl2.is_period && m + 2 < M) ? lookup_slot_wid(P_dec, m + 2) : UINT32_MAX;
            for (uint32_t u : w1_list) {
                for (uint32_t v : w2_list) {
                    float sc = uni_P[u] + uni_P[v];
                    if (prev1 != UINT32_MAX) sc += word_lm_delta(mb, bghash, tghash, prev2, prev1, u);
                    if (!sl1.is_period) sc += word_lm_delta(mb, bghash, tghash, prev1, u, v);
                    if (next1 != UINT32_MAX) sc += word_lm_delta(mb, bghash, tghash, sl1.is_period ? UINT32_MAX : u, v, next1);
                    p_ranked.push_back(PairCand{sc, u, v});
                }
            }
            int keep_p = std::min((int)p_ranked.size(), 16);
            if ((int)p_ranked.size() > keep_p) {
                std::nth_element(p_ranked.begin(), p_ranked.begin() + keep_p, p_ranked.end(),
                    [](const PairCand& a, const PairCand& b) { return a.sc > b.sc; });
            }
            for (int i = 0; i < keep_p; ++i) add_pair(mb.words[p_ranked[i].u].runes, mb.words[p_ranked[i].v].runes);
            if (cands.size() <= 1) continue;

            int win_l, win_r;
            std::vector<KPair> fwd_ent, rev_ent;
            init_window_k_beams(P_dec, span_s, span_e, win_l, win_r, fwd_ent, rev_ent);
            float best_sc = eval_span_with_cached_k(P_dec, m, m + 1, span_s, span_e, win_l, win_r, fwd_ent, rev_ent);
            int best_ci = 0;
            for (size_t ci = 1; ci < cands.size(); ++ci) {
                std::memcpy(&P_dec[span_s], cands[ci].data(), span_len);
                float sc = eval_span_with_cached_k(P_dec, m, m + 1, span_s, span_e, win_l, win_r, fwd_ent, rev_ent);
                if (sc > best_sc + 0.75f) { best_sc = sc; best_ci = (int)ci; }
            }
            std::memcpy(&P_dec[span_s], cands[best_ci].data(), span_len);
            if (best_ci != 0) out_w2_flipped++;
        }
    }
};

} // namespace c23
