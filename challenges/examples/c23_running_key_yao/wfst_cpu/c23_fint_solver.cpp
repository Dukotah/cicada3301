// C23 F-Interrupter & Dual-Model (English-P / Classical-Latin-K) WFST Solver + Multithreaded Candidate Exporter
#include "c23_fint_wfst.hpp"
#include <atomic>
#include <chrono>
#include <iomanip>

static void write_u8_arr(std::ostream& out, const std::vector<uint8_t>& v) {
    out << "[";
    for (size_t i = 0; i < v.size(); ++i) { if (i) out << ","; out << (int)v[i]; }
    out << "]";
}

static void build_free_local_slice(
    const ParsedCipher& pc, int m_lo, int m_hi, const std::vector<uint8_t>& is_f_cand,
    int force_t, bool force_skip, ParsedCipher& sub, std::vector<uint8_t>& sub_fc, int& fixed_nulls)
{
    sub = ParsedCipher{};
    sub_fc.clear();
    fixed_nulls = 0;
    for (int m = m_lo; m < m_hi; ++m) {
        const auto& sl = pc.slots[m];
        int st = (int)sub.C.size(), ln = 0;
        for (int j = 0; j < sl.len; ++j) {
            int t = sl.start + j;
            if (t == force_t) {
                if (force_skip) { fixed_nulls++; continue; }
                sub.word_start_flag.push_back(ln == 0 ? 1 : 0);
                sub.C.push_back(pc.C[t]);
                sub_fc.push_back(0);
                ln++;
            } else {
                sub.word_start_flag.push_back(ln == 0 ? 1 : 0);
                sub.C.push_back(pc.C[t]);
                sub_fc.push_back(is_f_cand[t]);
                ln++;
            }
        }
        if (ln == 0) {
            sub.word_start_flag.push_back(1);
            sub.C.push_back(pc.C[sl.start]);
            sub_fc.push_back(0);
            ln = 1;
        }
        sub.slots.push_back(PWordSlot{st, ln, sl.is_sent_start, sl.is_period});
    }
}

static float eval_key_char7_window(
    const ModelBundle& mb_K, const std::vector<uint8_t>& C, const std::vector<uint8_t>& P,
    int t0, int t1, float supp)
{
    const bool has_skip = (supp > 1e-6f);
    const float log_supp = has_skip ? std::log(supp) : NEG_INF;
    const float log_1msupp = has_skip ? std::log(1.0f - supp) : 0.0f;

    uint32_t st_f = 0;
    float sc_f = 0.0f;
    for (int t = t0; t < t1; ++t) {
        uint8_t ka = (C[t] + N_RUNES - P[t]) % N_RUNES;
        uint32_t n0;
        float lp0 = mb_K.char_k_fwd.step(st_f, ka, n0);
        float dbl = (has_skip && t > 0 && C[t] == C[t - 1]) ? log_1msupp : 0.0f;
        if (has_skip && t > 0) {
            uint8_t kb = (C[t - 1] + N_RUNES - P[t]) % N_RUNES;
            uint32_t nb, n1;
            float lpb = mb_K.char_k_fwd.step(st_f, kb, nb);
            float lp1 = log_supp + lpb + mb_K.char_k_fwd.step(nb, ka, n1);
            if (lp1 > lp0 + 0.35f) { st_f = n1; sc_f += dbl + logaddexp(lp0, lp1); continue; }
            sc_f += dbl + logaddexp(lp0, lp1);
            st_f = n0;
        } else {
            sc_f += lp0;
            st_f = n0;
        }
    }

    uint32_t st_r = 0;
    float sc_r = 0.0f;
    for (int t = t1 - 1; t >= t0; --t) {
        uint8_t ka = (C[t] + N_RUNES - P[t]) % N_RUNES;
        uint32_t n0;
        float lp0 = mb_K.char_k_rev.step(st_r, ka, n0);
        float dbl = (has_skip && t > 0 && C[t] == C[t - 1]) ? log_1msupp : 0.0f;
        if (has_skip && t > 0) {
            uint8_t kb = (C[t - 1] + N_RUNES - P[t]) % N_RUNES;
            uint32_t n1;
            float lp1 = lp0 + log_supp + mb_K.char_k_rev.step(n0, kb, n1);
            sc_r += dbl + logaddexp(lp0, lp1);
            st_r = (lp1 > lp0 + 0.35f) ? n1 : n0;
        } else {
            sc_r += lp0;
            st_r = n0;
        }
    }
    return 0.5f * (sc_f + sc_r);
}

int main(int argc, char** argv) {
    if (argc < 4) {
        std::cerr << "Usage: " << argv[0]
                  << " <plain_model.bin> <cipher.txt> <out_plain_runes.txt>"
                  << " [--key-model <key_model.bin>] [--extra-lex <extra_185k_gp.txt>]"
                  << " [--supp 0.8074246] [--f-rate 0.020] [--allow-word-end-f 0] [--atbash 0] [--beam 5632]"
                  << " [--classifier-probe] [--export-f-cands <f_cands.json>]"
                  << " [--export-latin-lattice <lat_fusion.json>]"
                  << " [--out-deint-cipher <clean_cipher.txt>] [--out-meta <meta.json>]\n";
        return 1;
    }
    std::string p_model_path = argv[1], cipher_path = argv[2], out_plain = argv[3];
    std::string k_model_path = p_model_path, extra_lex_path, out_deint_cip, out_meta, out_fcands, out_lat_lat;
    float supp = 0.8074246f, f_rate = 0.020f;
    bool allow_word_end_f = false, atbash = false, classifier_probe = false;
    int beam_w = 5632;

    for (int i = 4; i < argc; ++i) {
        std::string a = argv[i];
        if (a == "--key-model" && i + 1 < argc) k_model_path = argv[++i];
        else if (a == "--extra-lex" && i + 1 < argc) extra_lex_path = argv[++i];
        else if (a == "--supp" && i + 1 < argc) supp = std::stof(argv[++i]);
        else if (a == "--f-rate" && i + 1 < argc) f_rate = std::stof(argv[++i]);
        else if (a == "--allow-word-end-f" && i + 1 < argc) allow_word_end_f = (std::stoi(argv[++i]) != 0);
        else if (a == "--atbash" && i + 1 < argc) atbash = (std::stoi(argv[++i]) != 0);
        else if (a == "--beam" && i + 1 < argc) beam_w = std::stoi(argv[++i]);
        else if (a == "--classifier-probe") classifier_probe = true;
        else if (a == "--export-f-cands" && i + 1 < argc) out_fcands = argv[++i];
        else if (a == "--export-latin-lattice" && i + 1 < argc) out_lat_lat = argv[++i];
        else if (a == "--out-deint-cipher" && i + 1 < argc) out_deint_cip = argv[++i];
        else if (a == "--out-meta" && i + 1 < argc) out_meta = argv[++i];
    }

    auto t0 = std::chrono::steady_clock::now();
    ModelBundle mb_P, mb_K_storage;
    mb_P.load(p_model_path);
    const bool same_model = (k_model_path == p_model_path);
    if (!same_model) mb_K_storage.load(k_model_path);
    ModelBundle& mb_K = same_model ? mb_P : mb_K_storage;

    std::unordered_map<std::vector<uint8_t>, uint32_t, VecHashU8> wmap_P;
    if (!classifier_probe) {
        wmap_P.reserve(mb_P.words.size() + 65536);
        for (uint32_t i = 0; i < (uint32_t)mb_P.words.size(); ++i)
            wmap_P.emplace(std::vector<uint8_t>(mb_P.words[i].runes, mb_P.words[i].runes + mb_P.words[i].len), i);

        if (!extra_lex_path.empty() && extra_lex_path != "NONE") {
            std::ifstream el(extra_lex_path);
            int wlen = 0; float lu = 0.0f;
            while (el >> wlen >> lu) {
                std::vector<uint8_t> rw(wlen);
                for (int k = 0; k < wlen; ++k) { int rv = 0; el >> rv; rw[k] = (uint8_t)rv; }
                if (wlen >= 3 && wlen <= MAX_WORD_LEN && wmap_P.find(rw) == wmap_P.end()) {
                    uint32_t nid = (uint32_t)mb_P.words.size();
                    WordEntry nwe{};
                    nwe.len = (uint8_t)wlen;
                    std::memcpy(nwe.runes, rw.data(), wlen);
                    nwe.log_uni = std::max(lu, -13.2f);
                    nwe.log_kn_ratio = 0.0f;
                    nwe.log_sent_start = nwe.log_uni + 0.25f;
                    mb_P.words.push_back(nwe);
                    mb_P.words_by_len[wlen].push_back(nid);
                    wmap_P.emplace(rw, nid);
                }
            }
        }
    }

    ParsedCipher pc = parse_cipher_file(cipher_path, atbash);
    const int T = (int)pc.C.size(), M = (int)pc.slots.size();

    std::vector<uint8_t> is_f_cand(T, 0);
    std::vector<int> f_cand_list;
    if (f_rate > 1e-6f) {
        for (int m = 0; m < M; ++m) {
            const auto& sl = pc.slots[m];
            if (sl.len <= 1 && !allow_word_end_f) continue;
            for (int j = 0; j < sl.len; ++j) {
                int t = sl.start + j;
                if (pc.C[t] != 0) continue;
                if (t == 0 && !allow_word_end_f) continue;
                if (t > 0 && pc.C[t - 1] == 0) continue;
                if (t + 1 < T && pc.C[t + 1] == 0) continue;
                if (!allow_word_end_f && j == sl.len - 1) continue;
                is_f_cand[t] = 1;
                f_cand_list.push_back(t);
            }
        }
    }
    const int n_fcands = (int)f_cand_list.size();

    std::vector<std::array<float, 30>> F_post30, B_post30;
    double fwd_ll = 0.0, bwd_ll = 0.0;
    {
        int p1_w = classifier_probe ? 1024 : 2048;
        std::thread th([&]() {
            run_fint_pair_beam_fb_dir(mb_P, mb_K, pc, is_f_cand, supp, f_rate, false, p1_w, F_post30, &fwd_ll);
        });
        run_fint_pair_beam_fb_dir(mb_P, mb_K, pc, is_f_cand, supp, f_rate, true, p1_w, B_post30, &bwd_ll);
        th.join();
    }
    std::vector<std::array<float, 30>> L_bidir30(T);
    int conf_f_skips = 0;
    double exp_f_skips = 0.0;
    for (int t = 0; t < T; ++t) {
        float mx = NEG_INF;
        for (int p = 0; p < 30; ++p) {
            L_bidir30[t][p] = 0.50f * (F_post30[t][p] + B_post30[t][p]);
            mx = std::max(mx, L_bidir30[t][p]);
        }
        double z_sum = 0.0;
        for (int p = 0; p < 30; ++p) {
            L_bidir30[t][p] -= mx;
            z_sum += std::exp((double)L_bidir30[t][p]);
        }
        if (is_f_cand[t]) {
            if (L_bidir30[t][F_NULL_SYM] >= -0.05f) conf_f_skips++;
            exp_f_skips += std::exp((double)L_bidir30[t][F_NULL_SYM]) / std::max(z_sum, 1e-12);
        }
    }
    std::vector<std::array<float, 30>>().swap(F_post30);
    std::vector<std::array<float, 30>>().swap(B_post30);

    if (classifier_probe) {
        if (!out_meta.empty()) {
            std::ofstream om(out_meta, std::ios::binary);
            om << std::fixed << std::setprecision(6)
               << "{\n  \"printed_runes\": " << T << ",\n  \"f_candidates\": " << n_fcands
               << ",\n  \"stage1_ll_per_rune\": " << (0.5 * (fwd_ll + bwd_ll) / std::max(1, T))
               << ",\n  \"stage1_confident_f_skips\": " << conf_f_skips
               << ",\n  \"stage1_expected_f_skips\": " << exp_f_skips << "\n}\n";
        }
        return 0;
    }

    FastBigramHash bg_P, bg_K_storage;
    FastTrigramHash tg_P, tg_K_storage;
    bg_P.build(mb_P); tg_P.build(mb_P);
    if (!same_model) { bg_K_storage.build(mb_K); tg_K_storage.build(mb_K); }
    const FastBigramHash& bg_K = same_model ? bg_P : bg_K_storage;
    const FastTrigramHash& tg_K = same_model ? tg_P : tg_K_storage;

    uint32_t nw_P = (uint32_t)mb_P.words.size();
    uint32_t nw_K = (uint32_t)mb_K.words.size();
    std::vector<float> base_uni_K(nw_K);
    for (uint32_t i = 0; i < nw_K; ++i) {
        float lu = mb_K.words[i].log_uni;
        if (mb_K.words[i].len == 1) {
            uint8_t r0 = mb_K.words[i].runes[0];
            if (r0 != 24 && r0 != 10 && r0 != 3 && r0 != 18) lu -= 4.5f;
        }
        base_uni_K[i] = lu;
    }

    PWfstTries pt1; pt1.build(mb_P);
    KWfstTries kt1; kt1.build(mb_K, &base_uni_K);
    std::vector<std::array<float, 30>> post_r1;
    std::vector<uint8_t> P_r1 = run_fint_wfst_fwd(
        mb_P, pt1, bg_P, tg_P, mb_K, kt1, bg_K, tg_K,
        pc, is_f_cand, supp, f_rate, L_bidir30, std::min(beam_w, 4096), 0.06f, &post_r1
    );

    std::vector<float> doc_P(nw_P, 0.0f), doc_K(nw_K, 0.0f);
    float tot_P = 0.0f, tot_K = 0.0f;
    std::vector<uint8_t> C_clean1;
    std::vector<std::array<float, N_RUNES>> E_clean1;
    C_clean1.reserve(T); E_clean1.reserve(T);

    for (int m = 0; m < M; ++m) {
        const auto& sl = pc.slots[m];
        std::vector<uint8_t> wr;
        for (int j = 0; j < sl.len; ++j) {
            int t = sl.start + j;
            if (P_r1[t] == F_NULL_SYM) continue;
            wr.push_back(P_r1[t]);
            C_clean1.push_back(pc.C[t]);
            std::array<float, N_RUNES> ep;
            float mx = NEG_INF;
            for (int p = 0; p < N_RUNES; ++p) {
                ep[p] = 0.55f * post_r1[t][p] + 0.45f * L_bidir30[t][p];
                mx = std::max(mx, ep[p]);
            }
            for (int p = 0; p < N_RUNES; ++p) ep[p] -= mx;
            E_clean1.push_back(ep);
        }
        auto it = wmap_P.find(wr);
        if (it != wmap_P.end() && wr.size() >= 4) { doc_P[it->second] += 1.0f; tot_P += 1.0f; }
    }

    KLexTrie kseg; kseg.build(mb_K, nw_K, &base_uni_K);
    {
        std::vector<std::array<float, N_RUNES>> dummy;
        std::vector<KWordEdge> kp;
        if (!C_clean1.empty()) {
            run_k_word_lattice_fb(mb_K, kseg, bg_K, C_clean1, supp, E_clean1, dummy, &kp);
            for (const auto& ke : kp) {
                if (ke.word_id != UINT32_MAX && ke.word_id < nw_K && mb_K.words[ke.word_id].len >= 4) {
                    doc_K[ke.word_id] += 1.0f; tot_K += 1.0f;
                }
            }
        }
    }

    std::vector<float> uni_P(nw_P), uni_K(nw_K);
    for (uint32_t i = 0; i < nw_P; ++i) {
        double ps = std::exp((double)mb_P.words[i].log_uni);
        double pp = (mb_P.words[i].len >= 4 && tot_P > 10.0f) ? (0.84 * ps + 0.16 * (doc_P[i] / tot_P)) : ps;
        uni_P[i] = (float)std::log(std::max(pp, 1e-12));
    }
    for (uint32_t i = 0; i < nw_K; ++i) {
        double ps = std::exp((double)base_uni_K[i]);
        double pk = (mb_K.words[i].len >= 4 && tot_K > 10.0f) ? (0.86 * ps + 0.14 * (doc_K[i] / tot_K)) : ps;
        uni_K[i] = (float)std::log(std::max(pk, 1e-12));
    }

    std::vector<std::array<float, 30>> L_cons30(T);
    for (int t = 0; t < T; ++t) {
        float mx = NEG_INF;
        for (int p = 0; p < 30; ++p) {
            L_cons30[t][p] = 0.62f * post_r1[t][p] + 0.38f * L_bidir30[t][p];
            mx = std::max(mx, L_cons30[t][p]);
        }
        for (int p = 0; p < 30; ++p) L_cons30[t][p] -= mx;
    }
    PWfstTries pt2; pt2.build(mb_P, &uni_P);
    KWfstTries kt2; kt2.build(mb_K, &uni_K);
    std::vector<uint8_t> P_fin = run_fint_wfst_fwd(
        mb_P, pt2, bg_P, tg_P, mb_K, kt2, bg_K, tg_K,
        pc, is_f_cand, supp, f_rate, L_cons30, beam_w, 0.22f, nullptr
    );

    if (!out_fcands.empty() && n_fcands > 0) {
        PWfstTriesRev ptr2; ptr2.build(mb_P, &uni_P);
        KWfstTriesRev ktr2; ktr2.build(mb_K, &uni_K);

        std::vector<uint8_t> skip_mask(T, 0);
        for (int t = 0; t < T; ++t) if (P_fin[t] == F_NULL_SYM) skip_mask[t] = 1;
        std::vector<int> t_to_m(T, 0);
        for (int m = 0; m < M; ++m)
            for (int j = 0; j < pc.slots[m].len; ++j) t_to_m[pc.slots[m].start + j] = m;

        struct FCandRec {
            bool valid = false;
            int t_f = 0, m_f = 0, m_lo = 0, m_hi = 0;
            bool wfst_skip = false;
            int n_null_keep = 0, n_null_skip = 1;
            float k_char7_keep = 0.0f, k_char7_skip = 0.0f;
            ParsedCipher pc_k, pc_s;
            std::vector<uint8_t> p_k, p_s;
        };
        std::vector<FCandRec> recs(n_fcands);
        std::atomic<int> next_idx{0};
        int n_th = (int)std::min<unsigned>(24u, std::max(2u, std::thread::hardware_concurrency()));
        std::vector<std::thread> pool;
        for (int ti = 0; ti < n_th; ++ti) {
            pool.emplace_back([&]() {
                while (true) {
                    int idx = next_idx.fetch_add(1);
                    if (idx >= n_fcands) break;
                    int tf = f_cand_list[idx];
                    int mf = t_to_m[tf];
                    if (pc.slots[mf].len <= 1) continue;

                    int mlo = std::max(0, mf - 9), mhi = std::min(M, mf + 11);
                    auto decode_branch = [&](bool force_skip, ParsedCipher& out_pc, std::vector<uint8_t>& out_p, int& out_nulls, float& out_k7) {
                        ParsedCipher sub_raw;
                        std::vector<uint8_t> sub_fc;
                        int fixed_nulls = 0;
                        build_free_local_slice(pc, mlo, mhi, is_f_cand, tf, force_skip, sub_raw, sub_fc, fixed_nulls);
                        int Ts = (int)sub_raw.C.size();
                        bool any_fc = false;
                        for (uint8_t f : sub_fc) if (f) { any_fc = true; break; }
                        float loc_fr = any_fc ? 0.026f : 0.0f;
                        std::vector<std::array<float, 30>> fp, bp, lg30(Ts);
                        run_fint_pair_beam_fb_dir(mb_P, mb_K, sub_raw, sub_fc, supp, loc_fr, false, 896, fp);
                        run_fint_pair_beam_fb_dir(mb_P, mb_K, sub_raw, sub_fc, supp, loc_fr, true, 896, bp);
                        for (int s = 0; s < Ts; ++s) {
                            float mx = NEG_INF;
                            for (int p = 0; p < 30; ++p) { lg30[s][p] = 0.5f * (fp[s][p] + bp[s][p]); mx = std::max(mx, lg30[s][p]); }
                            for (int p = 0; p < 30; ++p) lg30[s][p] -= mx;
                        }
                        std::vector<uint8_t> p_raw = run_fint_wfst_fwd(
                            mb_P, pt2, bg_P, tg_P, mb_K, kt2, bg_K, tg_K,
                            sub_raw, sub_fc, supp, loc_fr, lg30, 2048, 0.16f, nullptr, true
                        );

                        out_pc = ParsedCipher{};
                        std::vector<uint8_t> p_fwd;
                        int extra_nulls = 0;
                        for (size_t si = 0; si < sub_raw.slots.size(); ++si) {
                            const auto& sl = sub_raw.slots[si];
                            int st = (int)out_pc.C.size(), ln = 0;
                            for (int j = 0; j < sl.len; ++j) {
                                int pos = sl.start + j;
                                if (p_raw[pos] == F_NULL_SYM) { extra_nulls++; continue; }
                                out_pc.word_start_flag.push_back(ln == 0 ? 1 : 0);
                                out_pc.C.push_back(sub_raw.C[pos]);
                                p_fwd.push_back(p_raw[pos]);
                                ln++;
                            }
                            if (ln == 0) {
                                out_pc.word_start_flag.push_back(1);
                                out_pc.C.push_back(sub_raw.C[sl.start]);
                                p_fwd.push_back(0);
                                ln = 1;
                            }
                            out_pc.slots.push_back(PWordSlot{st, ln, sl.is_sent_start, sl.is_period});
                        }
                        out_nulls = fixed_nulls + extra_nulls;

                        if (same_model) {
                            int Tc = (int)out_pc.C.size();
                            std::vector<std::array<float, N_RUNES>> fp29, bp29, lg29(Tc);
                            run_pair_beam_fb_dir(mb_P, out_pc, supp, false, 768, fp29);
                            run_pair_beam_fb_dir(mb_P, out_pc, supp, true, 768, bp29);
                            for (int s = 0; s < Tc; ++s) {
                                float mx = NEG_INF;
                                for (int p = 0; p < N_RUNES; ++p) { lg29[s][p] = 0.5f * (fp29[s][p] + bp29[s][p]); mx = std::max(mx, lg29[s][p]); }
                                for (int p = 0; p < N_RUNES; ++p) lg29[s][p] -= mx;
                            }
                            std::vector<uint8_t> p_rev = run_joint_wfst_beam_rev(
                                mb_P, ptr2, ktr2, bg_P, tg_P, out_pc, supp, lg29, 1792, 0.14f, nullptr, true
                            );
                            out_p = p_fwd;
                            BilateralPolisher<ParsedCipher> pol(mb_P, kt2, ktr2, bg_P, tg_P, wmap_P, uni_P, out_pc, lg29, supp, true);
                            std::vector<const std::vector<uint8_t>*> alts = {&p_rev};
                            int fi = 0, fw1 = 0, fw2 = 0;
                            pol.polish(out_p, alts, fi, fw1, fw2);
                        } else {
                            out_p = std::move(p_fwd);
                        }
                        out_k7 = eval_key_char7_window(mb_K, out_pc.C, out_p, 0, (int)out_pc.C.size(), supp);
                    };

                    FCandRec r;
                    r.valid = true; r.t_f = tf; r.m_f = mf; r.m_lo = mlo; r.m_hi = mhi;
                    r.wfst_skip = (skip_mask[tf] != 0);
                    decode_branch(false, r.pc_k, r.p_k, r.n_null_keep, r.k_char7_keep);
                    decode_branch(true, r.pc_s, r.p_s, r.n_null_skip, r.k_char7_skip);
                    recs[idx] = std::move(r);
                }
            });
        }
        for (auto& th : pool) th.join();

        std::ofstream fc_out(out_fcands, std::ios::binary);
        fc_out << std::fixed << std::setprecision(4) << "{\n  \"cands\": [\n";
        bool first = true;
        auto write_slots = [&](const ParsedCipher& sub, int mlo) {
            fc_out << "[";
            for (size_t i = 0; i < sub.slots.size(); ++i) {
                if (i) fc_out << ",";
                const auto& s = sub.slots[i];
                fc_out << "{\"orig_m\":" << (mlo + (int)i) << ",\"start\":" << s.start << ",\"len\":" << s.len
                       << ",\"ss\":" << (s.is_sent_start ? 1 : 0) << ",\"per\":" << (s.is_period ? 1 : 0) << "}";
            }
            fc_out << "]";
        };
        for (const auto& r : recs) {
            if (!r.valid) continue;
            if (!first) fc_out << ",\n";
            first = false;
            fc_out << "    {\"t_f\":" << r.t_f << ",\"m_f\":" << r.m_f << ",\"m_lo\":" << r.m_lo << ",\"m_hi\":" << r.m_hi
                   << ",\"wfst_skip\":" << (r.wfst_skip ? 1 : 0)
                   << ",\"n_null_keep\":" << r.n_null_keep << ",\"n_null_skip\":" << r.n_null_skip
                   << ",\"k_char7_keep\":" << r.k_char7_keep << ",\"k_char7_skip\":" << r.k_char7_skip
                   << ",\"c_keep\":";
            write_u8_arr(fc_out, r.pc_k.C);
            fc_out << ",\"p_keep\":"; write_u8_arr(fc_out, r.p_k);
            fc_out << ",\"slots_keep\":"; write_slots(r.pc_k, r.m_lo);
            fc_out << ",\"c_skip\":"; write_u8_arr(fc_out, r.pc_s.C);
            fc_out << ",\"p_skip\":"; write_u8_arr(fc_out, r.p_s);
            fc_out << ",\"slots_skip\":"; write_slots(r.pc_s, r.m_lo);
            fc_out << "}";
        }
        fc_out << "\n  ]\n}\n";
    }

    std::ofstream out_p(out_plain, std::ios::binary);
    std::ofstream out_c;
    if (!out_deint_cip.empty()) out_c.open(out_deint_cip, std::ios::binary);

    std::vector<int> skipped_f_pos, clean_P_flat;
    int emitted_words = 0;
    for (int m = 0; m < M; ++m) {
        const auto& sl = pc.slots[m];
        std::vector<uint8_t> wp, wc;
        for (int j = 0; j < sl.len; ++j) {
            int t = sl.start + j;
            if (P_fin[t] == F_NULL_SYM) skipped_f_pos.push_back(t);
            else { wp.push_back(P_fin[t]); wc.push_back(pc.C[t]); clean_P_flat.push_back((int)P_fin[t]); }
        }
        if (!wp.empty()) {
            for (uint8_t r : wp) out_p << gp_rune_utf8(r);
            out_p << (sl.is_period ? "." : "-");
            if (out_c.is_open()) {
                for (uint8_t r : wc) out_c << gp_rune_utf8(r);
                out_c << (sl.is_period ? "." : "-");
            }
            emitted_words++;
            if (emitted_words % 12 == 0) { out_p << "\n"; if (out_c.is_open()) out_c << "\n"; }
        }
    }
    out_p << "\n";
    if (out_c.is_open()) out_c << "\n";

    if (!out_meta.empty()) {
        std::ofstream om(out_meta, std::ios::binary);
        om << "{\n  \"printed_runes\": " << T << ",\n  \"f_candidates\": " << n_fcands
           << ",\n  \"f_skipped_count\": " << skipped_f_pos.size()
           << ",\n  \"deinterrupted_runes\": " << clean_P_flat.size()
           << ",\n  \"elapsed_sec\": " << std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count()
           << ",\n  \"skipped_f_indices\": [";
        for (size_t i = 0; i < skipped_f_pos.size(); ++i) { if (i) om << ","; om << skipped_f_pos[i]; }
        om << "],\n  \"clean_P\": [";
        for (size_t i = 0; i < clean_P_flat.size(); ++i) { if (i) om << ","; om << clean_P_flat[i]; }
        om << "]\n}\n";
    }
    return 0;
}
