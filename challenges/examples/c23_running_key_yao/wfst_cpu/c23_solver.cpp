#include "c23_polish.hpp"
#include <iostream>
#include <fstream>
#include <sstream>
#include <chrono>
#include <iomanip>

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

static ParsedCipher parse_cipher_file(const std::string& path) {
    std::ifstream in(path, std::ios::binary);
    if (!in) { std::cerr << "Cannot open cipher: " << path << "\n"; exit(1); }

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

static void report_truth(const char* tag, const std::vector<uint8_t>& P, const std::vector<uint8_t>& truth) {
    if (truth.empty() || truth.size() != P.size()) return;
    int hit = 0, b_hit = 0, b_tot = 0;
    const int N = (int)P.size();
    for (int i = 0; i < N; ++i) if (P[i] == truth[i]) hit++;
    for (int i = 0; i < N; i += 25) {
        b_tot++;
        bool ok = true;
        for (int j = i; j < std::min(N, i + 25); ++j) if (P[j] != truth[j]) { ok = false; break; }
        if (ok) b_hit++;
    }
    std::cout << "  [Diag " << tag << "] rune_acc=" << std::fixed << std::setprecision(4)
              << (double)hit / N << " | blocks=" << b_hit << "/" << b_tot
              << " (" << std::setprecision(1) << (100.0 * b_hit / b_tot) << "%)\n" << std::flush;
}

static void run_pair_beam_fb_dir(
    const ModelBundle& mb,
    const ParsedCipher& pc,
    float supp,
    bool reverse_dir,
    int beam_w,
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
    alphas[0] = 0.0f;
    counts[0] = 1;

    uint32_t hcap = 1;
    while ((int)hcap < std::max(262144, beam_w * 64)) hcap <<= 1;
    const uint32_t hmask = hcap - 1;
    std::vector<uint64_t> h_key(hcap, UINT64_MAX);
    std::vector<uint32_t> h_idx(hcap, 0);
    std::vector<uint32_t> touched;
    touched.reserve(beam_w * 16);
    std::vector<uint64_t> cand_keys;
    std::vector<float> cand_scores;
    cand_keys.reserve(beam_w * 16);
    cand_scores.reserve(beam_w * 16);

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
    ord.reserve(beam_w * 16);

    for (int s = 0; s < T; ++s) {
        int t = reverse_dir ? (T - 1 - s) : s;
        uint8_t ct = pc.C[t];
        bool can_skip = has_skip && (t >= 1);
        uint8_t cprev = (t >= 1) ? pc.C[t - 1] : 255;
        float dbl_pen = (has_skip && t >= 1 && ct == cprev) ? log_1msupp : 0.0f;
        bool emit_sp_before = (!reverse_dir) ? (t > 0 && pc.word_start_flag[t])
                                             : (s > 0 && pc.word_start_flag[t + 1]);

        step_best = NEG_INF;
        cand_keys.clear(); cand_scores.clear();
        for (uint32_t h : touched) h_key[h] = UINT64_MAX;
        touched.clear();

        int nw = counts[s];
        const uint64_t* st_s = &states[(size_t)s * beam_w];
        const float* al_s = &alphas[(size_t)s * beam_w];

        for (int bi = 0; bi < nw; ++bi) {
            uint32_t sp0 = (uint32_t)(st_s[bi] >> 32);
            uint32_t sk0 = (uint32_t)(st_s[bi] & 0xFFFFFFFFULL);
            float a0 = al_s[bi];
            if (a0 < -12.5f) continue;

            if (emit_sp_before) { uint32_t sp_mid; a0 += lmp.step(sp0, SP_SYM, sp_mid); sp0 = sp_mid; }
            lmp.expand(sp0, lpp, nsp);
            lmk.expand(sk0, lpk, nsk);

            if (!reverse_dir) {
                for (int p = 0; p < N_RUNES; ++p) {
                    int k_acc = (ct + N_RUNES - p) % N_RUNES;
                    uint32_t sp_next = nsp[p];
                    float base = a0 + lpp[p] + dbl_pen;
                    add_hyp(sp_next, nsk[k_acc], base + lpk[k_acc]);
                    if (can_skip) {
                        int k_bad = (cprev + N_RUNES - p) % N_RUNES;
                        float sc1_pre = base + log_supp + lpk[k_bad];
                        if (sc1_pre >= step_best - 12.5f) {
                            uint32_t sk1 = nsk[k_bad], sk_acc1;
                            float sc1 = sc1_pre + lmk.step(sk1, k_acc, sk_acc1);
                            add_hyp(sp_next, sk_acc1, sc1);
                            if (sc1 >= step_best - 6.0f) {
                                uint32_t sk2, sk_acc2;
                                float lpb2 = lmk.step(sk1, k_bad, sk2);
                                float lpk2 = lmk.step(sk2, k_acc, sk_acc2);
                                add_hyp(sp_next, sk_acc2, sc1_pre + log_supp + lpb2 + lpk2);
                            }
                        }
                    }
                }
            } else {
                for (int p = 0; p < N_RUNES; ++p) {
                    int k_acc = (ct + N_RUNES - p) % N_RUNES;
                    uint32_t sp_next = nsp[p], sk_after = nsk[k_acc];
                    float sc0 = a0 + lpp[p] + dbl_pen + lpk[k_acc];
                    add_hyp(sp_next, sk_after, sc0);
                    if (can_skip && sc0 + log_supp >= step_best - 12.5f) {
                        int k_bad = (cprev + N_RUNES - p) % N_RUNES;
                        uint32_t sk1;
                        float sc1 = sc0 + log_supp + lmk.step(sk_after, k_bad, sk1);
                        add_hyp(sp_next, sk1, sc1);
                        if (sc1 >= step_best - 6.0f) {
                            uint32_t sk2;
                            add_hyp(sp_next, sk2, sc1 + log_supp + lmk.step(sk1, k_bad, sk2));
                        }
                    }
                }
            }
        }

        int ncand = (int)cand_keys.size(), keep = std::min(ncand, beam_w);
        ord.resize(ncand);
        for (int i = 0; i < ncand; ++i) ord[i] = i;
        if (ncand > beam_w) {
            std::nth_element(ord.begin(), ord.begin() + beam_w, ord.end(), [&](int a, int b) {
                return cand_scores[a] > cand_scores[b];
            });
        }
        float mx = NEG_INF;
        for (int i = 0; i < keep; ++i) mx = std::max(mx, cand_scores[ord[i]]);
        uint64_t* st_nxt = &states[(size_t)(s + 1) * beam_w];
        float* al_nxt = &alphas[(size_t)(s + 1) * beam_w];
        for (int i = 0; i < keep; ++i) { st_nxt[i] = cand_keys[ord[i]]; al_nxt[i] = cand_scores[ord[i]] - mx; }
        counts[s + 1] = keep;
    }

    std::vector<float> beta_nxt(counts[T], 0.0f), beta_cur;
    out_post.assign(T, std::array<float, N_RUNES>{});

    for (int s = T - 1; s >= 0; --s) {
        int t = reverse_dir ? (T - 1 - s) : s;
        uint8_t ct = pc.C[t];
        bool can_skip = has_skip && (t >= 1);
        uint8_t cprev = (t >= 1) ? pc.C[t - 1] : 255;
        float dbl_pen = (has_skip && t >= 1 && ct == cprev) ? log_1msupp : 0.0f;
        bool emit_sp_before = (!reverse_dir) ? (t > 0 && pc.word_start_flag[t])
                                             : (s > 0 && pc.word_start_flag[t + 1]);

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
        std::array<float, N_RUNES> post_p;
        post_p.fill(NEG_INF);
        const uint64_t* st_s = &states[(size_t)s * beam_w];
        const float* al_s = &alphas[(size_t)s * beam_w];

        for (int bi = 0; bi < nw; ++bi) {
            uint32_t sp0 = (uint32_t)(st_s[bi] >> 32);
            uint32_t sk0 = (uint32_t)(st_s[bi] & 0xFFFFFFFFULL);
            float a0 = al_s[bi];
            if (a0 < -13.0f) continue;

            float sp_w = 0.0f;
            if (emit_sp_before) { uint32_t sp_mid; sp_w = lmp.step(sp0, SP_SYM, sp_mid); sp0 = sp_mid; }
            lmp.expand(sp0, lpp, nsp);
            lmk.expand(sk0, lpk, nsk);
            float b_acc_state = NEG_INF;

            if (!reverse_dir) {
                for (int p = 0; p < N_RUNES; ++p) {
                    int k_acc = (ct + N_RUNES - p) % N_RUNES;
                    uint32_t sp_next = nsp[p];
                    float w_base = sp_w + lpp[p] + dbl_pen, trans_b = NEG_INF;
                    float bn0 = lookup_beta(sp_next, nsk[k_acc]);
                    if (bn0 > -1e28f) trans_b = logaddexp(trans_b, w_base + lpk[k_acc] + bn0);
                    if (can_skip) {
                        int k_bad = (cprev + N_RUNES - p) % N_RUNES;
                        float w1_pre = w_base + log_supp + lpk[k_bad];
                        if (a0 + w1_pre >= -17.0f) {
                            uint32_t sk1 = nsk[k_bad], sk_acc1;
                            float lpk1 = lmk.step(sk1, k_acc, sk_acc1);
                            float bn1 = lookup_beta(sp_next, sk_acc1);
                            if (bn1 > -1e28f) trans_b = logaddexp(trans_b, w1_pre + lpk1 + bn1);
                        }
                    }
                    if (trans_b > -1e28f) { b_acc_state = logaddexp(b_acc_state, trans_b); post_p[p] = logaddexp(post_p[p], a0 + trans_b); }
                }
            } else {
                for (int p = 0; p < N_RUNES; ++p) {
                    int k_acc = (ct + N_RUNES - p) % N_RUNES;
                    uint32_t sp_next = nsp[p], sk_after = nsk[k_acc];
                    float w0 = sp_w + lpp[p] + dbl_pen + lpk[k_acc], trans_b = NEG_INF;
                    float bn0 = lookup_beta(sp_next, sk_after);
                    if (bn0 > -1e28f) trans_b = logaddexp(trans_b, w0 + bn0);
                    if (can_skip && a0 + w0 + log_supp >= -17.0f) {
                        int k_bad = (cprev + N_RUNES - p) % N_RUNES;
                        uint32_t sk1;
                        float lpk1 = lmk.step(sk_after, k_bad, sk1);
                        float bn1 = lookup_beta(sp_next, sk1);
                        if (bn1 > -1e28f) trans_b = logaddexp(trans_b, w0 + log_supp + lpk1 + bn1);
                    }
                    if (trans_b > -1e28f) { b_acc_state = logaddexp(b_acc_state, trans_b); post_p[p] = logaddexp(post_p[p], a0 + trans_b); }
                }
            }
            beta_cur[bi] = b_acc_state;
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

int main(int argc, char** argv) {
    if (argc < 4) {
        std::cerr << "Usage: " << argv[0] << " <model.bin> <cipher.txt> <out_plain_runes.txt> [--supp 0.8074246] [--beam 4352] [--out-key key.txt] [--truth plain.txt]\n";
        return 1;
    }
    std::string model_path = argv[1], cipher_path = argv[2], out_path = argv[3];
    float supp = 0.0f;
    std::string out_key_path, truth_path;
    int wfst_beam_w = 6144;

    for (int i = 4; i < argc; ++i) {
        std::string arg = argv[i];
        if (arg == "--supp" && i + 1 < argc) supp = std::stof(argv[++i]);
        else if (arg == "--out-key" && i + 1 < argc) out_key_path = argv[++i];
        else if (arg == "--truth" && i + 1 < argc) truth_path = argv[++i];
        else if (arg == "--beam" && i + 1 < argc) wfst_beam_w = std::stoi(argv[++i]);
    }

    std::vector<uint8_t> truth_runes;
    if (!truth_path.empty()) { std::ifstream tf(truth_path); int v; while (tf >> v) truth_runes.push_back((uint8_t)v); }

    auto t_start = std::chrono::steady_clock::now();
    ModelBundle mb;
    mb.load(model_path);

    FastBigramHash bghash;
    bghash.build(mb);
    FastTrigramHash tghash;
    tghash.build(mb);

    ParsedCipher pc = parse_cipher_file(cipher_path);
    const int T = (int)pc.C.size();
    const int M = (int)pc.slots.size();
    std::cout << "[C23-Solver] Loaded KN+Trigram model & cipher (" << T << " runes, " << M
              << " printed words, supp=" << supp << ") in "
              << std::chrono::duration<double>(std::chrono::steady_clock::now() - t_start).count() << "s\n" << std::flush;

    // ---------------- STAGE 1: 2-Thread Bidirectional 7-Gram FB Skip-Pair Trellis ----------------
    auto t_p1 = std::chrono::steady_clock::now();
    std::vector<std::array<float, N_RUNES>> F_post, B_post;
    {
        int p1_w = (supp > 1e-6f) ? 1920 : 2176;
        std::thread th1([&]() { run_pair_beam_fb_dir(mb, pc, supp, false, p1_w, F_post); });
        run_pair_beam_fb_dir(mb, pc, supp, true, p1_w, B_post);
        th1.join();
    }

    std::vector<std::array<float, N_RUNES>> L_bidir7(T);
    std::vector<uint8_t> P_diag(T);
    for (int t = 0; t < T; ++t) {
        float mx = NEG_INF;
        int best_p = 0;
        for (int p = 0; p < N_RUNES; ++p) {
            L_bidir7[t][p] = 0.50f * (F_post[t][p] + B_post[t][p]);
            if (L_bidir7[t][p] > mx) { mx = L_bidir7[t][p]; best_p = p; }
        }
        for (int p = 0; p < N_RUNES; ++p) L_bidir7[t][p] -= mx;
        P_diag[t] = (uint8_t)best_p;
    }
    std::vector<std::array<float, N_RUNES>>().swap(F_post);
    std::vector<std::array<float, N_RUNES>>().swap(B_post);

    std::cout << "[Stage 1] Bidirectional 7-gram FB skip-pair trellis finished in "
              << std::chrono::duration<double>(std::chrono::steady_clock::now() - t_p1).count() << "s\n" << std::flush;
    report_truth("Stage1-SmoothedChar7", P_diag, truth_runes);

    uint32_t base_NW = (uint32_t)mb.words.size();
    std::vector<float> base_uni_K(base_NW);
    for (uint32_t i = 0; i < base_NW; ++i) {
        float lu = mb.words[i].log_uni;
        if (mb.words[i].len == 1) {
            uint8_t r0 = mb.words[i].runes[0];
            if (r0 != 24 && r0 != 10 && r0 != 3) lu -= 5.0f;
        }
        base_uni_K[i] = lu;
    }

    // ---------------- STAGE 2: Round-1 Parallel Bidirectional (Fwd + Rev) KN+Trigram WFST ----------------
    auto t_p2 = std::chrono::steady_clock::now();
    std::vector<std::array<float, N_RUNES>> post_fwd1, post_rev1;
    std::vector<uint8_t> P_fwd1, P_rev1;
    {
        PWfstTries pt1; pt1.build(mb);
        KWfstTries kt1; kt1.build(mb, &base_uni_K);
        PWfstTriesRev ptr1; ptr1.build(mb);
        KWfstTriesRev ktr1; ktr1.build(mb, &base_uni_K);

        int r1_w = std::min(wfst_beam_w, 4096);
        std::thread th_fwd([&]() {
            P_fwd1 = run_joint_wfst_beam(mb, pt1, kt1, bghash, tghash, pc, supp, L_bidir7, r1_w, 0.05f, &post_fwd1);
        });
        P_rev1 = run_joint_wfst_beam_rev(mb, ptr1, ktr1, bghash, tghash, pc, supp, L_bidir7, r1_w, 0.05f, &post_rev1);
        th_fwd.join();
    }
    report_truth("Round1-WFST-Fwd", P_fwd1, truth_runes);
    report_truth("Round1-WFST-Rev", P_rev1, truth_runes);

    // ---------------- STAGE 3: Unsupervised Document Cache-LM & Consensus/Repeating OOV Proper-Name Discovery ----------------
    std::unordered_map<std::vector<uint8_t>, uint32_t, VecHashU8> wmap;
    wmap.reserve(base_NW + 256);
    for (uint32_t i = 0; i < base_NW; ++i) {
        wmap.emplace(std::vector<uint8_t>(mb.words[i].runes, mb.words[i].runes + mb.words[i].len), i);
    }

    // Discover OOV proper names in P: either (P_fwd1 == P_rev1) OR same >=4-rune OOV string repeats >=2x across {P_fwd1, P_rev1, P_diag}!
    std::unordered_map<std::vector<uint8_t>, int, VecHashU8> oov_votes;
    for (int m = 0; m < M; ++m) {
        const auto& sl = pc.slots[m];
        if (sl.len < 4 || sl.len > MAX_WORD_LEN) continue;
        std::vector<uint8_t> wf(P_fwd1.begin() + sl.start, P_fwd1.begin() + sl.start + sl.len);
        std::vector<uint8_t> wr(P_rev1.begin() + sl.start, P_rev1.begin() + sl.start + sl.len);
        std::vector<uint8_t> wd(P_diag.begin() + sl.start, P_diag.begin() + sl.start + sl.len);
        if (wf == wr && wmap.find(wf) == wmap.end()) oov_votes[wf] += 2;
        else {
            if (wmap.find(wf) == wmap.end()) oov_votes[wf] += 1;
            if (wr != wf && wmap.find(wr) == wmap.end()) oov_votes[wr] += 1;
            if (wd != wf && wd != wr && wmap.find(wd) == wmap.end()) oov_votes[wd] += 1;
        }
    }

    std::vector<float> doc_cnt_P(base_NW, 0.0f);
    float tot_doc_P = 0.0f;
    int new_oov_P = 0;
    for (const auto& kv : oov_votes) {
        if (kv.second >= 2) {
            uint32_t nid = (uint32_t)mb.words.size();
            WordEntry nwe{};
            nwe.len = (uint8_t)kv.first.size();
            std::memcpy(nwe.runes, kv.first.data(), nwe.len);
            nwe.log_uni = -11.8f;
            nwe.log_kn_ratio = 0.1f;
            nwe.log_sent_start = -11.2f;
            nwe.log_bo = 0.0f;
            mb.words.push_back(nwe);
            mb.words_by_len[nwe.len].push_back(nid);
            wmap.emplace(kv.first, nid);
            doc_cnt_P.push_back(0.0f);
            new_oov_P++;
        }
    }

    for (int m = 0; m < M; ++m) {
        const auto& sl = pc.slots[m];
        bool agree = (std::memcmp(&P_fwd1[sl.start], &P_rev1[sl.start], sl.len) == 0);
        std::vector<uint8_t> wf(P_fwd1.begin() + sl.start, P_fwd1.begin() + sl.start + sl.len);
        auto it = wmap.find(wf);
        if (it != wmap.end()) { doc_cnt_P[it->second] += agree ? 1.0f : 0.4f; tot_doc_P += agree ? 1.0f : 0.4f; }
        if (!agree) {
            std::vector<uint8_t> wr(P_rev1.begin() + sl.start, P_rev1.begin() + sl.start + sl.len);
            auto it2 = wmap.find(wr);
            if (it2 != wmap.end()) { doc_cnt_P[it2->second] += 0.4f; tot_doc_P += 0.4f; }
        }
    }

    KLexTrie kseg_trie;
    kseg_trie.build(mb, base_NW, &base_uni_K);
    std::vector<float> doc_cnt_K(mb.words.size(), 0.0f);
    float tot_doc_K = 0.0f;
    {
        std::vector<std::array<float, N_RUNES>> E_r1(T), dummy_ext;
        for (int t = 0; t < T; ++t) {
            float mx = NEG_INF;
            for (int p = 0; p < N_RUNES; ++p) {
                E_r1[t][p] = 0.45f * post_fwd1[t][p] + 0.45f * post_rev1[t][p] + 0.10f * L_bidir7[t][p];
                mx = std::max(mx, E_r1[t][p]);
            }
            for (int p = 0; p < N_RUNES; ++p) E_r1[t][p] -= mx;
        }
        std::vector<KWordEdge> kpath1;
        run_k_word_lattice_fb(mb, kseg_trie, bghash, pc.C, supp, E_r1, dummy_ext, &kpath1);
        for (const auto& ke : kpath1) {
            if (ke.word_id != UINT32_MAX && ke.word_id < base_NW) {
                if (mb.words[ke.word_id].len >= 4) doc_cnt_K[ke.word_id] += 1.0f;
                tot_doc_K += 1.0f;
            }
        }
    }
    std::vector<std::array<float, N_RUNES>>().swap(post_fwd1);
    std::vector<std::array<float, N_RUNES>>().swap(post_rev1);

    const uint32_t total_NW = (uint32_t)mb.words.size();
    std::vector<float> uni_P(total_NW, -1e25f), uni_K(total_NW, -1e25f);
    const double LAM_P = 0.16, LAM_K = 0.14;
    for (uint32_t i = 0; i < total_NW; ++i) {
        if (i < base_NW) {
            double ps_p = std::exp((double)mb.words[i].log_uni);
            double ps_k = std::exp((double)base_uni_K[i]);
            double pp = (mb.words[i].len >= 4 && tot_doc_P > 10.0f)
                        ? ((1.0 - LAM_P) * ps_p + LAM_P * ((double)doc_cnt_P[i] / (double)tot_doc_P)) : ps_p;
            double pk = (mb.words[i].len >= 4 && tot_doc_K > 10.0f)
                        ? ((1.0 - LAM_K) * ps_k + LAM_K * ((double)doc_cnt_K[i] / (double)tot_doc_K)) : ps_k;
            uni_P[i] = (float)std::log(std::max(pp, 1e-12));
            uni_K[i] = (float)std::log(std::max(pk, 1e-12));
        } else {
            double pp = LAM_P * (std::max((double)doc_cnt_P[i], 1.0) / std::max((double)tot_doc_P, 100.0));
            uni_P[i] = (float)std::log(std::max(pp, 1e-9));
            uni_K[i] = -1e25f;
        }
    }

    // ---------------- STAGE 4: Unbiased Cache-Adapted Bidirectional WFST + Consensus ----------------
    PWfstTries pt2; pt2.build(mb, &uni_P);
    KWfstTries kt2; kt2.build(mb, &uni_K);
    PWfstTriesRev ptr2; ptr2.build(mb, &uni_P);
    KWfstTriesRev ktr2; ktr2.build(mb, &uni_K);

    std::vector<std::array<float, N_RUNES>> post_fwd2, post_rev2;
    std::vector<uint8_t> P_fwd2, P_rev2;
    {
        int r2_w = std::min(wfst_beam_w, 5120);
        std::thread th_fwd2([&]() {
            P_fwd2 = run_joint_wfst_beam(mb, pt2, kt2, bghash, tghash, pc, supp, L_bidir7, r2_w, 0.05f, &post_fwd2);
        });
        P_rev2 = run_joint_wfst_beam_rev(mb, ptr2, ktr2, bghash, tghash, pc, supp, L_bidir7, r2_w, 0.05f, &post_rev2);
        th_fwd2.join();
    }
    report_truth("Round2-CacheWFST-Fwd", P_fwd2, truth_runes);
    report_truth("Round2-CacheWFST-Rev", P_rev2, truth_runes);

    std::vector<std::array<float, N_RUNES>> L_cons2(T);
    for (int t = 0; t < T; ++t) {
        float mx = NEG_INF;
        for (int p = 0; p < N_RUNES; ++p) {
            L_cons2[t][p] = 0.45f * post_fwd2[t][p] + 0.45f * post_rev2[t][p] + 0.10f * L_bidir7[t][p];
            mx = std::max(mx, L_cons2[t][p]);
        }
        for (int p = 0; p < N_RUNES; ++p) L_cons2[t][p] -= mx;
    }
    std::vector<std::array<float, N_RUNES>>().swap(post_fwd2);
    std::vector<std::array<float, N_RUNES>>().swap(post_rev2);

    std::vector<uint8_t> P_dec = run_joint_wfst_beam(mb, pt2, kt2, bghash, tghash, pc, supp, L_cons2, wfst_beam_w, 0.24f, nullptr);
    report_truth("Round2-CacheWFST-Cons", P_dec, truth_runes);

    // ---------------- STAGE 5: Fast Bilateral Island Arbitration + Uncertain-Region Polish ----------------
    auto t_pol = std::chrono::steady_clock::now();
    BilateralPolisher<ParsedCipher> polisher(mb, kt2, ktr2, bghash, tghash, wmap, uni_P, pc, L_bidir7, supp);
    std::vector<const std::vector<uint8_t>*> alt_decs = {&P_fwd2, &P_rev2, &P_fwd1, &P_rev1, &P_diag};
    int isl_flips = 0, w1_flips = 0, w2_flips = 0;
    if (supp <= 1e-6f) {
        polisher.polish(P_dec, alt_decs, isl_flips, w1_flips, w2_flips);
    }

    std::cout << "[Stages 2-5] Cache-WFST (" << new_oov_P << " OOV names) + Bilateral Polish ("
              << isl_flips << " islands, " << w1_flips << " 1-word, " << w2_flips << " 2-word flips in "
              << std::chrono::duration<double>(std::chrono::steady_clock::now() - t_pol).count() << "s) finished in "
              << std::chrono::duration<double>(std::chrono::steady_clock::now() - t_p2).count() << "s\n" << std::flush;
    report_truth("Final-Polished", P_dec, truth_runes);

    {
        std::ofstream out(out_path, std::ios::binary);
        for (int m = 0; m < M; ++m) {
            const auto& sl = pc.slots[m];
            for (int j = 0; j < sl.len; ++j) out << gp_rune_utf8(P_dec[sl.start + j]);
            out << (sl.is_period ? "." : "-");
            if ((m + 1) % 12 == 0) out << "\n";
        }
        out << "\n";
    }

    if (!out_key_path.empty()) {
        std::vector<std::array<float, N_RUNES>> E_locked(T), dummy_ext;
        for (int t = 0; t < T; ++t) { E_locked[t].fill(-35.0f); E_locked[t][P_dec[t]] = 0.0f; }
        std::vector<KWordEdge> kpath;
        run_k_word_lattice_fb(mb, kseg_trie, bghash, pc.C, supp, E_locked, dummy_ext, &kpath);

        std::ofstream kout(out_key_path, std::ios::binary);
        kout << "# Recovered Plaintext (GP Transliteration):\n";
        for (int m = 0; m < M; ++m) {
            const auto& sl = pc.slots[m];
            for (int j = 0; j < sl.len; ++j) kout << gp_trans(P_dec[sl.start + j]);
            kout << (sl.is_period ? ". " : " ");
        }
        kout << "\n\n# Recovered Segmented Raw Key Text (with skipped letters restored):\n";
        for (const auto& ke : kpath) {
            if (ke.word_id != UINT32_MAX) {
                const auto& we = mb.words[ke.word_id];
                for (int j = 0; j < we.len; ++j) kout << gp_trans(we.runes[j]);
                kout << " ";
            } else {
                for (int t = ke.t0; t < ke.t1; ++t)
                    kout << "[" << gp_trans((pc.C[t] + N_RUNES - P_dec[t]) % N_RUNES) << "] ";
            }
        }
        kout << "\n\n# Aligned Used Key Runes (1-to-1 with printed cipher runes):\n";
        for (int t = 0; t < T; ++t) kout << gp_rune_utf8((pc.C[t] + N_RUNES - P_dec[t]) % N_RUNES);
        kout << "\n";
    }

    std::cout << "[Done] Total runtime: "
              << std::chrono::duration<double>(std::chrono::steady_clock::now() - t_start).count()
              << "s -> " << out_path << "\n" << std::flush;
    return 0;
}
