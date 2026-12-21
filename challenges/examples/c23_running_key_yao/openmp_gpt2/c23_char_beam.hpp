// c23_char_beam.hpp - Stage 1: Order-7 Bidirectional Keyskip-Aware Joint Pair Beam (32-Core OpenMP)
#pragma once

#include "c23_model.hpp"
#include <omp.h>

struct C23CipherWord {
    int start;
    int len;
    int sent_start;
};

struct C23SlotCand {
    uint32_t wid;
    std::vector<uint8_t> runes;
    float oov_ug_lp;
};

struct CipherInput {
    int T = 0;
    float supp = 0.0f;
    std::vector<uint8_t> C;
    std::vector<uint8_t> mark;
    std::vector<C23CipherWord> words;

    bool load(const std::string &path) {
        std::ifstream f(path);
        if (!f) return false;
        int M = 0;
        if (!(f >> T >> M >> supp)) return false;
        C.resize(T);
        mark.assign(T, 0);
        for (int i = 0; i < T; i++) {
            int c;
            f >> c;
            C[i] = static_cast<uint8_t>(c);
        }
        words.resize(M);
        for (int m = 0; m < M; m++) {
            f >> words[m].start >> words[m].len >> words[m].sent_start;
            if (words[m].start >= 0 && words[m].start < T) mark[words[m].start] = 1;
        }
        return true;
    }
};

struct PairState {
    uint64_t key; // (pctx6 * MK6) + kctx6 (< 4.34e17 < 2^59)
    float sc;
    int32_t parent;
    uint8_t emit_p;
};

static inline void prune_pair_beam(
    std::vector<std::vector<PairState>> &tls_cand,
    int beam_w,
    std::vector<PairState> &beam,
    std::vector<int32_t> &par_out,
    std::vector<uint8_t> &em_out
) {
    size_t tot = 0;
    for (const auto &v : tls_cand) tot += v.size();
    std::vector<PairState> all;
    all.reserve(tot);
    for (auto &v : tls_cand) all.insert(all.end(), v.begin(), v.end());

    if (static_cast<int>(all.size()) > beam_w * 3) {
        std::nth_element(all.begin(), all.begin() + beam_w * 3, all.end(),
            [](const PairState &a, const PairState &b) { return a.sc > b.sc; });
        all.resize(beam_w * 3);
    }
    std::sort(all.begin(), all.end(), [](const PairState &a, const PairState &b) {
        if (a.key != b.key) return a.key < b.key;
        return a.sc > b.sc;
    });
    std::vector<PairState> dedup;
    dedup.reserve(all.size());
    for (const auto &s : all) {
        if (dedup.empty() || dedup.back().key != s.key) dedup.push_back(s);
    }
    if (static_cast<int>(dedup.size()) > beam_w) {
        std::nth_element(dedup.begin(), dedup.begin() + beam_w, dedup.end(),
            [](const PairState &a, const PairState &b) { return a.sc > b.sc; });
        dedup.resize(beam_w);
    }
    std::sort(dedup.begin(), dedup.end(),
        [](const PairState &a, const PairState &b) { return a.sc > b.sc; });
    float best_sc = dedup.empty() ? 0.0f : dedup[0].sc;
    par_out.resize(dedup.size());
    em_out.resize(dedup.size());
    beam.resize(dedup.size());
    for (size_t j = 0; j < dedup.size(); j++) {
        beam[j] = {dedup[j].key, dedup[j].sc - best_sc, -1, 0};
        par_out[j] = dedup[j].parent;
        em_out[j] = dedup[j].emit_p;
    }
}

static void run_char_beams_o7(
    const C23Models &M,
    const CipherInput &ci,
    int beam_w,
    bool backward,
    std::vector<std::array<float, 29>> &marg,
    std::vector<uint8_t> &map_p
) {
    const int T = ci.T;
    marg.assign(T, {});
    const bool use_skip = (ci.supp > 1e-6f);
    const float log_supp = use_skip ? std::log(ci.supp) : -1e9f;
    const float log_keep = use_skip ? std::log(1.0f - ci.supp) : 0.0f;
    const auto &lmp5 = backward ? M.lm_plain5_rev : M.lm_plain5;
    const auto &lmk5 = backward ? M.lm_key5_rev : M.lm_key5;
    const auto &lmp7 = backward ? M.plain7_rev : M.plain7_fwd;
    const auto &lmk7 = backward ? M.key7_rev : M.key7_fwd;

    constexpr uint64_t ALL_SP6 = C23Models::MP6 - 1ULL;
    std::vector<PairState> beam = {{ALL_SP6 * C23Models::MK6 + 0ULL, 0.0f, -1, 0}};
    std::vector<std::vector<int32_t>> parents(T);
    std::vector<std::vector<uint8_t>> emits(T);

    const int max_threads = omp_get_max_threads();
    std::vector<std::vector<PairState>> tls_cand(max_threads);
    std::vector<std::array<float, 29>> tls_best_p(max_threads);

    for (int step = 0; step < T; step++) {
        const int t = backward ? (T - 1 - step) : step;
        const int L = static_cast<int>(beam.size());
        const uint8_t ct = ci.C[t];
        const uint8_t cprev = (t > 0) ? ci.C[t - 1] : 255;
        const bool add_sp = backward ? (t < T - 1 && ci.mark[t + 1] != 0) : (t > 0 && ci.mark[t] != 0);

        float sc_ref = -1e30f;
        {
            uint64_t pc0 = beam[0].key / C23Models::MK6;
            uint64_t kc0 = beam[0].key % C23Models::MK6;
            float v0 = beam[0].sc;
            if (add_sp) {
                v0 += lmp7.logp_plain(pc0, 29, lmp5);
                pc0 = (pc0 * 30ULL + 29ULL) % C23Models::MP6;
            }
            for (uint8_t p = 0; p < 29; p++) {
                uint8_t ku = static_cast<uint8_t>((ct + 29 - p) % 29);
                float kl = lmk7.logp_key(kc0, ku, step, lmk5);
                float s0 = v0 + lmp7.logp_plain(pc0, p, lmp5) + kl;
                if (s0 > sc_ref) sc_ref = s0;
            }
        }
        const float cutoff = (L >= 512) ? (sc_ref - 10.5f) : -1e25f;

        for (int th = 0; th < max_threads; th++) {
            tls_cand[th].clear();
            tls_best_p[th].fill(-1e30f);
        }

        #pragma omp parallel
        {
            int tid = omp_get_thread_num();
            auto &out = tls_cand[tid];
            auto &bp = tls_best_p[tid];

            #pragma omp for schedule(static)
            for (int i = 0; i < L; i++) {
                uint64_t pc = beam[i].key / C23Models::MK6;
                uint64_t kc = beam[i].key % C23Models::MK6;
                float v = beam[i].sc;
                if (add_sp) {
                    v += lmp7.logp_plain(pc, 29, lmp5);
                    pc = (pc * 30ULL + 29ULL) % C23Models::MP6;
                }
                if (i > 0 && v < cutoff) continue;

                for (uint8_t p = 0; p < 29; p++) {
                    float vp = v + lmp7.logp_plain(pc, p, lmp5);
                    if (i > 0 && vp < cutoff && vp <= bp[p]) continue;
                    uint64_t npc = (pc * 30ULL + p) % C23Models::MP6;
                    uint8_t k_used = static_cast<uint8_t>((ct + 29 - p) % 29);

                    if (step == 0) {
                        float sc0 = vp + lmk7.logp_key(0ULL, k_used, 0, lmk5);
                        if (sc0 > bp[p]) bp[p] = sc0;
                        out.push_back({npc * C23Models::MK6 + k_used, sc0, i, p});
                        continue;
                    }

                    float extra = (use_skip && t > 0 && ct == cprev) ? log_keep : 0.0f;
                    float sc0 = vp + lmk7.logp_key(kc, k_used, step, lmk5) + extra;
                    uint64_t nkc0 = (kc * 29ULL + k_used) % C23Models::MK6;
                    if (sc0 > bp[p]) bp[p] = sc0;
                    if (i == 0 || sc0 >= cutoff) {
                        out.push_back({npc * C23Models::MK6 + nkc0, sc0, i, p});
                    }

                    if (use_skip && t > 0) {
                        uint8_t k_clash = static_cast<uint8_t>((cprev + 29 - p) % 29);
                        float sc1;
                        uint64_t nkc1;
                        if (!backward) {
                            uint64_t kmid = (kc * 29ULL + k_clash) % C23Models::MK6;
                            sc1 = vp + lmk7.logp_key(kc, k_clash, step, lmk5) + log_supp
                                     + lmk7.logp_key(kmid, k_used, step + 1, lmk5) + extra;
                            nkc1 = (kmid * 29ULL + k_used) % C23Models::MK6;
                            uint64_t kmid2 = (kmid * 29ULL + k_clash) % C23Models::MK6;
                            float sc2 = vp + lmk7.logp_key(kc, k_clash, step, lmk5)
                                           + lmk7.logp_key(kmid, k_clash, step + 1, lmk5)
                                           + 2.0f * log_supp
                                           + lmk7.logp_key(kmid2, k_used, step + 2, lmk5) + extra;
                            if (sc2 > sc1) {
                                sc1 = sc2;
                                nkc1 = (kmid2 * 29ULL + k_used) % C23Models::MK6;
                            }
                        } else {
                            sc1 = vp + lmk7.logp_key(kc, k_used, step, lmk5) + log_supp
                                     + lmk7.logp_key(nkc0, k_clash, step + 1, lmk5) + extra;
                            nkc1 = (nkc0 * 29ULL + k_clash) % C23Models::MK6;
                            uint64_t nkc1_b = nkc1;
                            float sc2 = sc1 + log_supp + lmk7.logp_key(nkc1_b, k_clash, step + 2, lmk5);
                            if (sc2 > sc1) {
                                sc1 = sc2;
                                nkc1 = (nkc1_b * 29ULL + k_clash) % C23Models::MK6;
                            }
                        }
                        if (sc1 > bp[p]) bp[p] = sc1;
                        if (i == 0 || sc1 >= cutoff) {
                            out.push_back({npc * C23Models::MK6 + nkc1, sc1, i, p});
                        }
                    }
                }
            }
        }

        float max_m = -1e30f;
        for (int p = 0; p < 29; p++) {
            float mx = -1e30f;
            for (int th = 0; th < max_threads; th++) {
                if (tls_best_p[th][p] > mx) mx = tls_best_p[th][p];
            }
            marg[t][p] = mx;
            if (mx > max_m) max_m = mx;
        }
        for (int p = 0; p < 29; p++) marg[t][p] -= max_m;

        prune_pair_beam(tls_cand, beam_w, beam, parents[step], emits[step]);
    }

    map_p.resize(T);
    int cur = 0;
    for (int step = T - 1; step >= 0; step--) {
        int t = backward ? (T - 1 - step) : step;
        map_p[t] = emits[step][cur];
        cur = parents[step][cur];
    }
}
