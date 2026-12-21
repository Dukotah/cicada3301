#pragma once
// C23 WFST Helpers: Cipher Parser, Bidirectional 7-Gram Pair-Beam FB, and OpenMP Prior Loader
#include "c23_polish.hpp"
#include <fstream>
#include <iostream>
#include <sstream>

using namespace c23;

struct PWordSlot {
    int start;
    int len;
    bool is_sent_start;
    bool is_period;
};

struct ParsedCipher {
    std::vector<uint8_t> C;
    std::vector<uint8_t> word_start_flag;
    std::vector<PWordSlot> slots;
};

struct OpenMPSlotAlt {
    float rel;
    std::vector<uint8_t> r;
};

struct OpenMPPrior {
    bool valid = false;
    std::vector<uint8_t> final_P;
    std::vector<uint8_t> s1_fwd_P;
    std::vector<uint8_t> s1_bwd_P;
    std::vector<std::vector<OpenMPSlotAlt>> slot_alts;
    std::vector<std::array<float, N_RUNES>> L_openmp;
};

static inline ParsedCipher parse_cipher_file(const std::string& path, bool atbash = false) {
    std::ifstream in(path, std::ios::binary);
    if (!in) { std::cerr << "Cannot open cipher: " << path << "\n"; std::exit(1); }

    ParsedCipher pc;
    std::string line;
    int cur_start = 0, cur_len = 0;
    bool next_sent_start = true;

    auto match_rune = [](const unsigned char* p, size_t rem, uint8_t& idx_out) -> size_t {
        if (rem >= 3) {
            for (int r = 0; r < N_RUNES; ++r) {
                const unsigned char* ru = (const unsigned char*)gp_rune_utf8(r);
                if (p[0] == ru[0] && p[1] == ru[1] && p[2] == ru[2]) { idx_out = (uint8_t)r; return 3; }
            }
        }
        return 0;
    };

    while (std::getline(in, line)) {
        if (!line.empty() && line[0] == '#') continue;
        const unsigned char* p = (const unsigned char*)line.data();
        size_t n = line.size(), i = 0;
        while (i < n) {
            uint8_t ridx = 0;
            size_t step = match_rune(p + i, n - i, ridx);
            if (step > 0) {
                if (atbash) ridx = (uint8_t)(28 - ridx);
                if (cur_len == 0) cur_start = (int)pc.C.size();
                pc.word_start_flag.push_back(cur_len == 0 ? 1 : 0);
                pc.C.push_back(ridx);
                cur_len++;
                i += step;
            } else {
                char ch = (char)p[i];
                if ((ch == '-' || ch == '.') && cur_len > 0) {
                    bool per = (ch == '.');
                    pc.slots.push_back(PWordSlot{cur_start, cur_len, next_sent_start, per});
                    cur_len = 0;
                    next_sent_start = per;
                }
                i++;
            }
        }
    }
    if (cur_len > 0) pc.slots.push_back(PWordSlot{cur_start, cur_len, next_sent_start, true});
    return pc;
}

static inline OpenMPPrior load_openmp_prior(const std::string& path, const ParsedCipher& pc) {
    OpenMPPrior op;
    if (path.empty() || path == "NONE") return op;
    std::ifstream in(path);
    if (!in) return op;
    int T_in = 0, M_in = 0;
    if (!(in >> T_in >> M_in)) return op;
    if (T_in != (int)pc.C.size() || M_in != (int)pc.slots.size()) return op;

    op.final_P.resize(T_in);
    op.s1_fwd_P.resize(T_in);
    op.s1_bwd_P.resize(T_in);
    for (int i = 0; i < T_in; ++i) { int v; in >> v; op.final_P[i] = (uint8_t)v; }
    for (int i = 0; i < T_in; ++i) { int v; in >> v; op.s1_fwd_P[i] = (uint8_t)v; }
    for (int i = 0; i < T_in; ++i) { int v; in >> v; op.s1_bwd_P[i] = (uint8_t)v; }

    op.slot_alts.resize(M_in);
    op.L_openmp.assign(T_in, std::array<float, N_RUNES>{});
    for (int t = 0; t < T_in; ++t) op.L_openmp[t].fill(-10.0f);

    for (int m = 0; m < M_in; ++m) {
        int na = 0;
        in >> na;
        const auto& sl = pc.slots[m];
        std::vector<std::array<float, N_RUNES>> acc(sl.len);
        for (int j = 0; j < sl.len; ++j) acc[j].fill(NEG_INF);

        for (int a = 0; a < na; ++a) {
            OpenMPSlotAlt alt;
            in >> alt.rel;
            alt.r.resize(sl.len);
            for (int j = 0; j < sl.len; ++j) {
                int rv; in >> rv;
                alt.r[j] = (uint8_t)rv;
                acc[j][rv] = logaddexp(acc[j][rv], alt.rel);
            }
            op.slot_alts[m].push_back(std::move(alt));
        }
        for (int j = 0; j < sl.len; ++j) {
            float mx = NEG_INF;
            for (int r = 0; r < N_RUNES; ++r) mx = std::max(mx, acc[j][r]);
            if (mx > -1e20f) {
                for (int r = 0; r < N_RUNES; ++r)
                    op.L_openmp[sl.start + j][r] = (acc[j][r] > -1e20f) ? std::max(acc[j][r] - mx, -10.0f) : -10.0f;
            } else {
                op.L_openmp[sl.start + j][op.final_P[sl.start + j]] = 0.0f;
            }
        }
    }
    op.valid = true;
    return op;
}

static inline void run_pair_beam_fb_dir(
    const ModelBundle& mb, const ParsedCipher& pc, float supp, bool reverse_dir, int beam_w,
    std::vector<std::array<float, N_RUNES>>& out_post)
{
    const int T = (int)pc.C.size();
    const CharTrieLM& lmp = reverse_dir ? mb.char_p_rev : mb.char_p_fwd;
    const CharTrieLM& lmk = reverse_dir ? mb.char_k_rev : mb.char_k_fwd;
    const bool has_skip = (supp > 1e-6f);
    const float log_supp = has_skip ? std::log(supp) : NEG_INF;
    const float log_1msupp = has_skip ? std::log(1.0f - supp) : 0.0f;

    std::vector<uint64_t> states((size_t)(T + 1) * beam_w, 0ULL);
    std::vector<float> alphas((size_t)(T + 1) * beam_w, NEG_INF);
    std::vector<int> counts(T + 1, 0);
    states[0] = ((uint64_t)lmp.root_ctx_child[SP_SYM] << 32) | 0ULL;
    alphas[0] = 0.0f; counts[0] = 1;

    uint32_t hcap = 1;
    while ((int)hcap < std::max(262144, beam_w * 64)) hcap <<= 1;
    const uint32_t hmask = hcap - 1;
    std::vector<uint64_t> h_key(hcap, UINT64_MAX), cand_keys;
    std::vector<uint32_t> h_idx(hcap, 0), touched;
    std::vector<float> cand_scores;
    touched.reserve(beam_w * 16); cand_keys.reserve(beam_w * 16); cand_scores.reserve(beam_w * 16);

    float step_best = NEG_INF;
    auto add_hyp = [&](uint32_t sp, uint32_t sk, float sc) {
        if (sc < step_best - 13.5f) return;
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
    for (int s = 0; s < T; ++s) {
        int t = reverse_dir ? (T - 1 - s) : s;
        uint8_t ct = pc.C[t], cprev = (t >= 1) ? pc.C[t - 1] : 255;
        bool can_skip = has_skip && (t >= 1);
        float dbl_pen = (has_skip && t >= 1 && ct == cprev) ? log_1msupp : 0.0f;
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
                            uint32_t sk1 = nsk[kb], ska1;
                            float s1 = s1p + lmk.step(sk1, ka, ska1);
                            add_hyp(nsp[p], ska1, s1);
                            if (s1 >= step_best - 6.0f) {
                                uint32_t sk2, ska2;
                                float b2 = lmk.step(sk1, kb, sk2), k2 = lmk.step(sk2, ka, ska2);
                                add_hyp(nsp[p], ska2, s1p + log_supp + b2 + k2);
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
                        float sc1 = sc0 + log_supp + lmk.step(nsk[ka], kb, sk1);
                        add_hyp(nsp[p], sk1, sc1);
                        if (sc1 >= step_best - 6.0f) {
                            uint32_t sk2;
                            add_hyp(nsp[p], sk2, sc1 + log_supp + lmk.step(sk1, kb, sk2));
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
        for (int i = 0; i < keep; ++i) {
            states[(size_t)(s + 1) * beam_w + i] = cand_keys[ord[i]];
            alphas[(size_t)(s + 1) * beam_w + i] = cand_scores[ord[i]] - mx;
        }
        counts[s + 1] = keep;
    }

    std::vector<float> beta_nxt(counts[T], 0.0f), beta_cur;
    out_post.assign(T, std::array<float, N_RUNES>{});
    for (int s = T - 1; s >= 0; --s) {
        int t = reverse_dir ? (T - 1 - s) : s;
        uint8_t ct = pc.C[t], cprev = (t >= 1) ? pc.C[t - 1] : 255;
        bool can_skip = has_skip && (t >= 1);
        float dbl_pen = (has_skip && t >= 1 && ct == cprev) ? log_1msupp : 0.0f;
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
        std::array<float, N_RUNES> post_p; post_p.fill(NEG_INF);
        const uint64_t* st_s = &states[(size_t)s * beam_w];
        const float* al_s = &alphas[(size_t)s * beam_w];

        for (int bi = 0; bi < nw; ++bi) {
            uint32_t sp0 = (uint32_t)(st_s[bi] >> 32), sk0 = (uint32_t)(st_s[bi] & 0xFFFFFFFFULL);
            float a0 = al_s[bi];
            if (a0 < -13.0f) continue;
            float sp_w = 0.0f;
            if (emit_sp) { uint32_t sp_m; sp_w = lmp.step(sp0, SP_SYM, sp_m); sp0 = sp_m; }
            lmp.expand(sp0, lpp, nsp); lmk.expand(sk0, lpk, nsk);
            float b_acc = NEG_INF;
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
        for (int p = 0; p < N_RUNES; ++p) pmx = std::max(pmx, post_p[p]);
        if (pmx <= -1e28f) pmx = 0.0f;
        for (int p = 0; p < N_RUNES; ++p)
            out_post[t][p] = (post_p[p] > -1e28f) ? std::max(post_p[p] - pmx, -18.0f) : -18.0f;
    }
}
