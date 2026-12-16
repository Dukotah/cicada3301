// c23_oov_synth.hpp - Two-Sided Local Order-7 (Plain + Key) OOV Word Synthesizer for Proper Nouns & Rare Words
#pragma once

#include "c23_model.hpp"

static inline void synth_local_oov_words(
    const C23Models &M,
    const std::vector<uint8_t> &C,
    const std::vector<uint8_t> &mark,
    const std::vector<uint8_t> &P,
    float supp,
    int s,
    int L,
    std::vector<std::vector<uint8_t>> &out_words
) {
    out_words.clear();
    if (L < 3 || L > 20) return;
    const bool use_skip = (supp > 1e-6f);
    const float log_supp = use_skip ? std::log(supp) : -1e9f;
    const float log_keep = use_skip ? std::log(1.0f - supp) : 0.0f;

    uint64_t pc0 = C23Models::MP6 - 1ULL;
    int tp0 = std::max(0, s - 8);
    for (int t = tp0; t < s; t++) {
        if (t > 0 && mark[t] != 0) pc0 = (pc0 * 30ULL + 29ULL) % C23Models::MP6;
        pc0 = (pc0 * 30ULL + P[t]) % C23Models::MP6;
    }
    if (s > 0) pc0 = (pc0 * 30ULL + 29ULL) % C23Models::MP6;

    uint64_t kc0 = 0ULL;
    int tk0 = std::max(0, s - 6);
    int k_depth = 0;
    for (int t = tk0; t < s; t++) {
        uint8_t ku = static_cast<uint8_t>((C[t] + 29 - P[t]) % 29);
        kc0 = (k_depth == 0) ? ku : ((kc0 * 29ULL + ku) % C23Models::MK6);
        k_depth++;
    }

    struct MiniNode {
        uint64_t pc;
        uint64_t kc;
        int kd;
        float sc;
        uint8_t runes[20];
    };
    std::vector<MiniNode> beam(1);
    beam[0].pc = pc0;
    beam[0].kc = kc0;
    beam[0].kd = k_depth;
    beam[0].sc = 0.0f;

    for (int j = 0; j < L; j++) {
        int t = s + j;
        uint8_t ct = C[t];
        uint8_t cprev = (t > 0) ? C[t - 1] : 255;
        float extra = (use_skip && t > 0 && ct == cprev) ? log_keep : 0.0f;
        std::vector<MiniNode> nxt;
        nxt.reserve(beam.size() * 29);
        for (const auto &b : beam) {
            for (uint8_t p = 0; p < 29; p++) {
                float plp = M.plain7_fwd.logp_plain(b.pc, p, M.lm_plain5);
                uint64_t npc = (b.pc * 30ULL + p) % C23Models::MP6;
                uint8_t ku = static_cast<uint8_t>((ct + 29 - p) % 29);
                float klp = M.key7_fwd.logp_key(b.kc, ku, b.kd, M.lm_key5) + extra;
                uint64_t nkc = (b.kd == 0) ? ku : ((b.kc * 29ULL + ku) % C23Models::MK6);
                int nkd = b.kd + 1;
                if (use_skip && t > 0) {
                    uint8_t kcl = static_cast<uint8_t>((cprev + 29 - p) % 29);
                    uint64_t kmid = (b.kd == 0) ? kcl : ((b.kc * 29ULL + kcl) % C23Models::MK6);
                    float klp1 = M.key7_fwd.logp_key(b.kc, kcl, b.kd, M.lm_key5) + log_supp
                               + M.key7_fwd.logp_key(kmid, ku, b.kd + 1, M.lm_key5) + extra;
                    if (klp1 > klp) {
                        klp = klp1;
                        nkc = (kmid * 29ULL + ku) % C23Models::MK6;
                        nkd = b.kd + 2;
                    }
                }
                MiniNode mn = b;
                mn.pc = npc;
                mn.kc = nkc;
                mn.kd = nkd;
                mn.sc = b.sc + 0.48f * plp + 0.78f * klp;
                mn.runes[j] = p;
                nxt.push_back(mn);
            }
        }
        if (nxt.size() > 16) {
            std::nth_element(nxt.begin(), nxt.begin() + 16, nxt.end(),
                [](const MiniNode &a, const MiniNode &b) { return a.sc > b.sc; });
            nxt.resize(16);
        }
        beam = std::move(nxt);
    }
    const int tr1 = std::min(static_cast<int>(C.size()), s + L + 5);
    for (auto &b : beam) {
        uint64_t pcr = (b.pc * 30ULL + 29ULL) % C23Models::MP6;
        float rsc = 0.48f * M.plain7_fwd.logp_plain(b.pc, 29, M.lm_plain5);
        uint64_t kcr = b.kc;
        int kdr = b.kd;
        for (int tr = s + L; tr < tr1; tr++) {
            if (tr > s + L && mark[tr] != 0) {
                rsc += 0.48f * M.plain7_fwd.logp_plain(pcr, 29, M.lm_plain5);
                pcr = (pcr * 30ULL + 29ULL) % C23Models::MP6;
            }
            rsc += 0.48f * M.plain7_fwd.logp_plain(pcr, P[tr], M.lm_plain5);
            pcr = (pcr * 30ULL + P[tr]) % C23Models::MP6;
            uint8_t kur = static_cast<uint8_t>((C[tr] + 29 - P[tr]) % 29);
            rsc += 0.78f * M.key7_fwd.logp_key(kcr, kur, kdr, M.lm_key5);
            kcr = (kcr * 29ULL + kur) % C23Models::MK6;
            kdr++;
        }
        b.sc += rsc;
    }
    std::sort(beam.begin(), beam.end(), [](const MiniNode &a, const MiniNode &b) { return a.sc > b.sc; });
    for (int i = 0; i < std::min<int>(2, static_cast<int>(beam.size())); i++) {
        out_words.emplace_back(beam[i].runes, beam[i].runes + L);
    }
}
