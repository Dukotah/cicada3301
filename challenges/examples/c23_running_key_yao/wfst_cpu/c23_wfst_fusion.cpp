// C23 Dual-Engine (WFST + OpenMP-185k) Lattice Union, Cross-Seeded Self-Cache & Island Exporter
#include "c23_wfst_helpers.hpp"
#include <chrono>
#include <iomanip>
#include <sstream>
#ifdef _OPENMP
#include <omp.h>
#endif

static void write_vec_json(std::ostream& out, const uint8_t* ptr, int n) {
    out << "[";
    for (int i = 0; i < n; ++i) {
        if (i) out << ",";
        out << (int)ptr[i];
    }
    out << "]";
}

int main(int argc, char** argv) {
    if (argc < 5) {
        std::cerr << "Usage: " << argv[0]
                  << " <wfst_en.bin> <cipher.txt> <openmp_prior.txt|NONE> <out_fusion.json>"
                  << " [--key-model <wfst_k.bin>] [--extra-lex <extra_185k_gp.txt>]"
                  << " [--supp 0.8074246] [--beam 6144] [--atbash 0] [--skip-export]\n";
        return 1;
    }
    std::string model_path = argv[1], cipher_path = argv[2], omp_path = argv[3], out_json = argv[4];
    std::string key_model_path, extra_lex_path;
    float supp = 0.0f;
    int wfst_beam_w = 6144;
    bool atbash = false;
    bool skip_export = false;
    for (int i = 5; i < argc; ++i) {
        std::string a = argv[i];
        if (a == "--key-model" && i + 1 < argc) key_model_path = argv[++i];
        else if (a == "--extra-lex" && i + 1 < argc) extra_lex_path = argv[++i];
        else if (a == "--supp" && i + 1 < argc) supp = std::stof(argv[++i]);
        else if (a == "--beam" && i + 1 < argc) wfst_beam_w = std::stoi(argv[++i]);
        else if (a == "--atbash" && i + 1 < argc) atbash = (std::stoi(argv[++i]) != 0);
        else if (a == "--skip-export") skip_export = true;
    }
    const bool cross_lang = (!key_model_path.empty() && key_model_path != model_path);

    auto t0 = std::chrono::steady_clock::now();
    ModelBundle mb;
    mb.load(model_path);

    ParsedCipher pc = parse_cipher_file(cipher_path, atbash);
    const int T = (int)pc.C.size(), M = (int)pc.slots.size();
    OpenMPPrior op = load_openmp_prior(omp_path, pc);

    uint32_t base_eng_NW = (uint32_t)mb.words.size();
    std::unordered_map<std::vector<uint8_t>, uint32_t, VecHashU8> wmap;
    wmap.reserve(base_eng_NW + 65536);
    for (uint32_t i = 0; i < base_eng_NW; ++i) {
        wmap.emplace(std::vector<uint8_t>(mb.words[i].runes, mb.words[i].runes + mb.words[i].len), i);
    }

    if (!extra_lex_path.empty() && extra_lex_path != "NONE") {
        std::ifstream el(extra_lex_path);
        int wlen = 0; float lu = 0.0f;
        while (el >> wlen >> lu) {
            std::vector<uint8_t> rw(wlen);
            for (int k = 0; k < wlen; ++k) { int rv = 0; el >> rv; rw[k] = (uint8_t)rv; }
            if (wlen >= 3 && wlen <= MAX_WORD_LEN && wmap.find(rw) == wmap.end()) {
                uint32_t nid = (uint32_t)mb.words.size();
                WordEntry nwe{};
                nwe.len = (uint8_t)wlen;
                std::memcpy(nwe.runes, rw.data(), wlen);
                nwe.log_uni = std::max(lu, -13.2f);
                nwe.log_kn_ratio = 0.0f;
                nwe.log_sent_start = nwe.log_uni + 0.25f;
                nwe.log_bo = 0.0f;
                mb.words.push_back(nwe);
                mb.words_by_len[wlen].push_back(nid);
                wmap.emplace(rw, nid);
            }
        }
    }

    int injected_omp = 0;
    if (op.valid) {
        auto try_inject = [&](const std::vector<uint8_t>& rw, float lu) {
            if ((int)rw.size() < 3 || (int)rw.size() > MAX_WORD_LEN) return;
            if (wmap.find(rw) != wmap.end()) return;
            uint32_t nid = (uint32_t)mb.words.size();
            WordEntry nwe{};
            nwe.len = (uint8_t)rw.size();
            std::memcpy(nwe.runes, rw.data(), nwe.len);
            nwe.log_uni = lu; nwe.log_kn_ratio = 0.05f; nwe.log_sent_start = lu + 0.4f; nwe.log_bo = 0.0f;
            mb.words.push_back(nwe);
            mb.words_by_len[nwe.len].push_back(nid);
            wmap.emplace(rw, nid);
            injected_omp++;
        };
        for (int m = 0; m < M; ++m) {
            const auto& sl = pc.slots[m];
            try_inject(std::vector<uint8_t>(op.final_P.begin() + sl.start, op.final_P.begin() + sl.start + sl.len), -11.5f);
            for (const auto& alt : op.slot_alts[m]) {
                if (alt.rel >= -1.25f) try_inject(alt.r, -12.0f);
            }
        }
    }
    const uint32_t eng_NW = (uint32_t)mb.words.size();
    uint32_t k_lo = 0, k_hi = base_eng_NW;
    if (cross_lang) {
        ModelBundle mb_K;
        mb_K.load(key_model_path);
        mb.char_k_fwd = std::move(mb_K.char_k_fwd);
        mb.char_k_rev = std::move(mb_K.char_k_rev);
        k_lo = (uint32_t)mb.words.size();
        uint32_t bg_off = (uint32_t)mb.bigrams.size();
        mb.words.reserve(k_lo + mb_K.words.size() + 2048);
        for (auto we : mb_K.words) {
            we.bg_start += bg_off;
            mb.words.push_back(we);
        }
        mb.bigrams.reserve(bg_off + mb_K.bigrams.size());
        for (auto be : mb_K.bigrams) {
            be.target += k_lo;
            mb.bigrams.push_back(be);
        }
        k_hi = (uint32_t)mb.words.size();
    }

    FastBigramHash bghash; bghash.build(mb);
    FastTrigramHash tghash; tghash.build(mb);

    std::vector<std::array<float, N_RUNES>> F_post, B_post;
    {
        int p1_w = (supp > 1e-6f) ? 2048 : 2304;
        std::thread th1([&]() { run_pair_beam_fb_dir(mb, pc, supp, false, p1_w, F_post); });
        run_pair_beam_fb_dir(mb, pc, supp, true, p1_w, B_post);
        th1.join();
    }
    std::vector<std::array<float, N_RUNES>> L_bidir7(T), L_guide1(T);
    std::vector<uint8_t> P_diag(T);
    for (int t = 0; t < T; ++t) {
        float mx7 = NEG_INF, mxg = NEG_INF;
        int bp = 0;
        for (int p = 0; p < N_RUNES; ++p) {
            L_bidir7[t][p] = 0.50f * (F_post[t][p] + B_post[t][p]);
            if (L_bidir7[t][p] > mx7) { mx7 = L_bidir7[t][p]; bp = p; }
        }
        for (int p = 0; p < N_RUNES; ++p) {
            L_bidir7[t][p] -= mx7;
            L_guide1[t][p] = op.valid ? (0.74f * L_bidir7[t][p] + 0.26f * op.L_openmp[t][p]) : L_bidir7[t][p];
            mxg = std::max(mxg, L_guide1[t][p]);
        }
        for (int p = 0; p < N_RUNES; ++p) L_guide1[t][p] -= mxg;
        P_diag[t] = (uint8_t)bp;
    }
    std::vector<std::array<float, N_RUNES>>().swap(F_post);
    std::vector<std::array<float, N_RUNES>>().swap(B_post);

    uint32_t cur_NW = (uint32_t)mb.words.size();
    std::vector<float> base_uni_P(cur_NW, -1e25f), base_uni_K(cur_NW, -1e25f);
    for (uint32_t i = 0; i < eng_NW; ++i) base_uni_P[i] = mb.words[i].log_uni;
    for (uint32_t i = k_lo; i < k_hi; ++i) {
        float lu = mb.words[i].log_uni;
        if (mb.words[i].len == 1) {
            uint8_t r0 = mb.words[i].runes[0];
            bool ok1 = cross_lang ? (r0 == 24 || r0 == 18 || r0 == 3 || r0 == 10) : (r0 == 24 || r0 == 10 || r0 == 3);
            if (!ok1) lu -= (cross_lang ? 4.5f : 5.0f);
        }
        base_uni_K[i] = lu;
    }

    std::vector<std::array<float, N_RUNES>> post_fwd1, post_rev1;
    std::vector<uint8_t> P_fwd1, P_rev1;
    {
        PWfstTries pt1; pt1.build(mb, &base_uni_P);
        KWfstTries kt1; kt1.build(mb, &base_uni_K);
        PWfstTriesRev ptr1; ptr1.build(mb, &base_uni_P);
        KWfstTriesRev ktr1; ktr1.build(mb, &base_uni_K);
        int r1_w = std::min(wfst_beam_w, 4096);
        std::thread th([&]() {
            P_fwd1 = run_joint_wfst_beam(mb, pt1, kt1, bghash, tghash, pc, supp, L_guide1, r1_w, 0.06f, &post_fwd1, cross_lang);
        });
        P_rev1 = run_joint_wfst_beam_rev(mb, ptr1, ktr1, bghash, tghash, pc, supp, L_guide1, r1_w, 0.06f, &post_rev1, cross_lang);
        th.join();
    }

    std::unordered_map<std::vector<uint8_t>, int, VecHashU8> oov_votes;
    for (int m = 0; m < M; ++m) {
        const auto& sl = pc.slots[m];
        if (sl.len < 4 || sl.len > MAX_WORD_LEN) continue;
        std::vector<uint8_t> wf(P_fwd1.begin() + sl.start, P_fwd1.begin() + sl.start + sl.len);
        std::vector<uint8_t> wr(P_rev1.begin() + sl.start, P_rev1.begin() + sl.start + sl.len);
        if (wf == wr && wmap.find(wf) == wmap.end()) oov_votes[wf] += 2;
        else {
            if (wmap.find(wf) == wmap.end()) oov_votes[wf] += 1;
            if (wr != wf && wmap.find(wr) == wmap.end()) oov_votes[wr] += 1;
        }
    }
    for (const auto& kv : oov_votes) {
        if (kv.second >= 2 && wmap.find(kv.first) == wmap.end()) {
            uint32_t nid = (uint32_t)mb.words.size();
            WordEntry nwe{}; nwe.len = (uint8_t)kv.first.size();
            std::memcpy(nwe.runes, kv.first.data(), nwe.len);
            nwe.log_uni = -11.6f; nwe.log_kn_ratio = 0.1f; nwe.log_sent_start = -11.0f;
            mb.words.push_back(nwe);
            mb.words_by_len[nwe.len].push_back(nid);
            wmap.emplace(kv.first, nid);
            base_uni_P.push_back(-11.6f);
            base_uni_K.push_back(-1e25f);
        }
    }

    const uint32_t total_NW = (uint32_t)mb.words.size();
    std::vector<float> doc_cnt_P(total_NW, 0.0f), doc_cnt_K(total_NW, 0.0f);
    float tot_doc_P = 0.0f, tot_doc_K = 0.0f;
    for (int m = 0; m < M; ++m) {
        const auto& sl = pc.slots[m];
        std::vector<uint8_t> wf(P_fwd1.begin() + sl.start, P_fwd1.begin() + sl.start + sl.len);
        std::vector<uint8_t> wr(P_rev1.begin() + sl.start, P_rev1.begin() + sl.start + sl.len);
        bool fr_eq = (wf == wr);
        if (op.valid) {
            std::vector<uint8_t> wo(op.final_P.begin() + sl.start, op.final_P.begin() + sl.start + sl.len);
            if (fr_eq && wf == wo) {
                auto it = wmap.find(wf);
                if (it != wmap.end()) { doc_cnt_P[it->second] += 1.6f; tot_doc_P += 1.6f; }
            } else if (fr_eq || wf == wo) {
                auto it = wmap.find(wf);
                if (it != wmap.end()) { doc_cnt_P[it->second] += 1.0f; tot_doc_P += 1.0f; }
            } else if (wr == wo) {
                auto it = wmap.find(wr);
                if (it != wmap.end()) { doc_cnt_P[it->second] += 1.0f; tot_doc_P += 1.0f; }
            } else {
                for (const auto* vp : {&wf, &wr, &wo}) {
                    auto it = wmap.find(*vp);
                    if (it != wmap.end()) { doc_cnt_P[it->second] += 0.25f; tot_doc_P += 0.25f; }
                }
            }
        } else {
            auto it = wmap.find(wf);
            if (it != wmap.end()) { doc_cnt_P[it->second] += fr_eq ? 1.0f : 0.4f; tot_doc_P += fr_eq ? 1.0f : 0.4f; }
            if (!fr_eq) {
                auto it2 = wmap.find(wr);
                if (it2 != wmap.end()) { doc_cnt_P[it2->second] += 0.4f; tot_doc_P += 0.4f; }
            }
        }
    }

    KLexTrie kseg_trie;
    kseg_trie.build(mb, k_hi, &base_uni_K);
    {
        std::vector<std::array<float, N_RUNES>> E_r1(T), dummy_ext;
        for (int t = 0; t < T; ++t) {
            float mx = NEG_INF;
            for (int p = 0; p < N_RUNES; ++p) {
                E_r1[t][p] = op.valid
                    ? (0.37f * post_fwd1[t][p] + 0.37f * post_rev1[t][p] + 0.20f * op.L_openmp[t][p] + 0.06f * L_bidir7[t][p])
                    : (0.45f * post_fwd1[t][p] + 0.45f * post_rev1[t][p] + 0.10f * L_bidir7[t][p]);
                mx = std::max(mx, E_r1[t][p]);
            }
            for (int p = 0; p < N_RUNES; ++p) E_r1[t][p] -= mx;
        }
        std::vector<KWordEdge> kpath1;
        run_k_word_lattice_fb(mb, kseg_trie, bghash, pc.C, supp, E_r1, dummy_ext, &kpath1);
        for (const auto& ke : kpath1) {
            if (ke.word_id != UINT32_MAX && ke.word_id >= k_lo && ke.word_id < k_hi && mb.words[ke.word_id].len >= 4) {
                doc_cnt_K[ke.word_id] += 1.0f; tot_doc_K += 1.0f;
            }
        }
    }
    std::vector<std::array<float, N_RUNES>>().swap(post_fwd1);
    std::vector<std::array<float, N_RUNES>>().swap(post_rev1);

    std::vector<float> uni_P(total_NW, -1e25f), uni_K(total_NW, -1e25f);
    const double LAM_P = 0.17, LAM_K = 0.14;
    for (uint32_t i = 0; i < total_NW; ++i) {
        if (i < eng_NW) {
            double ps_p = std::exp((double)mb.words[i].log_uni);
            double pp = (mb.words[i].len >= 4 && tot_doc_P > 10.0f)
                        ? ((1.0 - LAM_P) * ps_p + LAM_P * ((double)doc_cnt_P[i] / (double)tot_doc_P)) : ps_p;
            uni_P[i] = (float)std::log(std::max(pp, 1e-12));
        } else if (!cross_lang || i >= k_hi) {
            double pp = LAM_P * (std::max((double)doc_cnt_P[i], 0.8) / std::max((double)tot_doc_P, 100.0));
            uni_P[i] = (float)std::log(std::max(pp, 1e-9));
        }
        if (i >= k_lo && i < k_hi) {
            double ps_k = std::exp((double)base_uni_K[i]);
            double pk = (mb.words[i].len >= 4 && tot_doc_K > 10.0f)
                        ? ((1.0 - LAM_K) * ps_k + LAM_K * ((double)doc_cnt_K[i] / (double)tot_doc_K)) : ps_k;
            uni_K[i] = (float)std::log(std::max(pk, 1e-12));
        }
    }

    PWfstTries pt2; pt2.build(mb, &uni_P);
    KWfstTries kt2; kt2.build(mb, &uni_K);
    PWfstTriesRev ptr2; ptr2.build(mb, &uni_P);
    KWfstTriesRev ktr2; ktr2.build(mb, &uni_K);

    std::vector<std::array<float, N_RUNES>> post_fwd2, post_rev2;
    std::vector<uint8_t> P_fwd2, P_rev2;
    {
        int r2_w = std::min(wfst_beam_w, 5120);
        std::thread th2([&]() {
            P_fwd2 = run_joint_wfst_beam(mb, pt2, kt2, bghash, tghash, pc, supp, L_guide1, r2_w, 0.05f, &post_fwd2, cross_lang);
        });
        P_rev2 = run_joint_wfst_beam_rev(mb, ptr2, ktr2, bghash, tghash, pc, supp, L_guide1, r2_w, 0.05f, &post_rev2, cross_lang);
        th2.join();
    }

    std::vector<std::array<float, N_RUNES>> L_cons2(T);
    for (int t = 0; t < T; ++t) {
        float mx = NEG_INF;
        for (int p = 0; p < N_RUNES; ++p) {
            L_cons2[t][p] = op.valid
                ? (0.39f * post_fwd2[t][p] + 0.39f * post_rev2[t][p] + 0.16f * op.L_openmp[t][p] + 0.06f * L_bidir7[t][p])
                : (0.45f * post_fwd2[t][p] + 0.45f * post_rev2[t][p] + 0.10f * L_bidir7[t][p]);
            mx = std::max(mx, L_cons2[t][p]);
        }
        for (int p = 0; p < N_RUNES; ++p) L_cons2[t][p] -= mx;
    }
    std::vector<std::array<float, N_RUNES>>().swap(post_fwd2);
    std::vector<std::array<float, N_RUNES>>().swap(post_rev2);

    std::vector<uint8_t> P_cons = run_joint_wfst_beam(mb, pt2, kt2, bghash, tghash, pc, supp, L_cons2, wfst_beam_w, 0.24f, nullptr, cross_lang);

    BilateralPolisher<ParsedCipher> pol(mb, kt2, ktr2, bghash, tghash, wmap, uni_P, pc, L_guide1, supp, cross_lang);
    std::vector<uint8_t> P_pol = P_cons;
    {
        std::vector<const std::vector<uint8_t>*> alts = {&P_fwd2, &P_rev2, &P_fwd1, &P_rev1, &P_diag};
        if (op.valid) alts.insert(alts.begin(), &op.final_P);
        int f_isl = 0, f_w1 = 0, f_w2 = 0;
        pol.polish(P_pol, alts, f_isl, f_w1, f_w2);
    }

    std::vector<uint8_t> P_base = (supp <= 1e-6f || cross_lang) ? P_pol : P_cons;
    std::vector<const std::vector<uint8_t>*> trajs = {&P_base, &P_cons, &P_pol, &P_fwd2, &P_rev2, &P_fwd1, &P_rev1};
    if (op.valid) trajs.push_back(&op.final_P);

    std::ofstream out(out_json, std::ios::binary);
    out << std::fixed << std::setprecision(4);
    out << "{\n  \"T\": " << T << ", \"M\": " << M << ", \"supp\": " << supp
        << ", \"injected_omp_words\": " << injected_omp << ",\n";
    out << "  \"C\": "; write_vec_json(out, pc.C.data(), T); out << ",\n";
    out << "  \"P_base\": "; write_vec_json(out, P_base.data(), T); out << ",\n";
    out << "  \"P_cons\": "; write_vec_json(out, P_cons.data(), T); out << ",\n";
    out << "  \"P_pol\": "; write_vec_json(out, P_pol.data(), T); out << ",\n";
    if (op.valid) { out << "  \"P_openmp\": "; write_vec_json(out, op.final_P.data(), T); out << ",\n"; }

    if (skip_export) {
        out << "  \"islands\": [],\n";
        out << "  \"slots\": [\n";
        for (int m = 0; m < M; ++m) {
            const auto& sl = pc.slots[m];
            if (m > 0) out << ",\n";
            out << "    {\"start\": " << sl.start << ", \"len\": " << sl.len
                << ", \"ss\": " << (sl.is_sent_start ? 1 : 0)
                << ", \"per\": " << (sl.is_period ? 1 : 0) << ", \"alts\": []}";
        }
        out << "\n  ],\n";
        out << "  \"elapsed_sec\": " << std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count() << "\n}\n";
        return 0;
    }

    out << "  \"islands\": [\n";
    bool first_isl = true;
    int m_idx = 0;
    while (m_idx < M) {
        const auto& sl = pc.slots[m_idx];
        bool same = true;
        for (const auto* tr : trajs) {
            if (std::memcmp(&P_base[sl.start], &(*tr)[sl.start], sl.len) != 0) { same = false; break; }
        }
        if (same) { m_idx++; continue; }
        int m_lo = m_idx, m_hi = m_idx;
        while (m_hi + 1 < M && m_hi - m_lo < 6) {
            const auto& sn = pc.slots[m_hi + 1];
            bool nxt_same = true;
            for (const auto* tr : trajs) {
                if (std::memcmp(&P_base[sn.start], &(*tr)[sn.start], sn.len) != 0) { nxt_same = false; break; }
            }
            if (nxt_same) break;
            m_hi++;
        }
        int sp_s = pc.slots[m_lo].start, sp_e = pc.slots[m_hi].start + pc.slots[m_hi].len, sp_l = sp_e - sp_s;
        std::vector<std::vector<uint8_t>> cands;
        for (const auto* tr : trajs) {
            std::vector<uint8_t> v(tr->begin() + sp_s, tr->begin() + sp_e);
            bool dup = false;
            for (const auto& ex : cands) if (ex == v) { dup = true; break; }
            if (!dup) cands.push_back(std::move(v));
        }
        if (cands.size() > 1) {
            int win_l, win_r;
            std::vector<BilateralPolisher<ParsedCipher>::KPair> fe, re;
            std::vector<uint8_t> P_work = P_base;
            pol.init_window_k_beams(P_work, sp_s, sp_e, win_l, win_r, fe, re);
            std::vector<float> scs(cands.size(), 0.0f);
            float mx_sc = NEG_INF;
            for (size_t ci = 0; ci < cands.size(); ++ci) {
                std::memcpy(&P_work[sp_s], cands[ci].data(), sp_l);
                scs[ci] = pol.eval_span_with_cached_k(P_work, m_lo, m_hi, sp_s, sp_e, win_l, win_r, fe, re);
                mx_sc = std::max(mx_sc, scs[ci]);
            }
            if (!first_isl) out << ",\n";
            first_isl = false;
            out << "    {\"m_lo\": " << m_lo << ", \"m_hi\": " << m_hi
                << ", \"span_s\": " << sp_s << ", \"span_e\": " << sp_e << ", \"cands\": [";
            for (size_t ci = 0; ci < cands.size(); ++ci) {
                if (ci) out << ", ";
                out << "{\"wfst_rel\": " << (scs[ci] - mx_sc) << ", \"r\": ";
                write_vec_json(out, cands[ci].data(), sp_l);
                out << "}";
            }
            out << "]}";
        }
        m_idx = m_hi + 1;
    }
    out << "\n  ],\n";

    out << "  \"slots\": [\n";
    std::vector<std::string> slot_lines(M);
#ifdef _OPENMP
#pragma omp parallel for schedule(dynamic)
#endif
    for (int m = 0; m < M; ++m) {
        const auto& sl = pc.slots[m];
        struct Cand { std::vector<uint8_t> r; float omp_rel; float wfst_rel; };
        std::vector<Cand> cands;
        auto add_c = [&](const std::vector<uint8_t>& rv, float orel) {
            for (auto& ex : cands) {
                if (ex.r == rv) { ex.omp_rel = std::max(ex.omp_rel, orel); return; }
            }
            if ((int)cands.size() < 14) cands.push_back(Cand{rv, orel, 0.0f});
        };
        for (const auto* tr : trajs) {
            add_c(std::vector<uint8_t>(tr->begin() + sl.start, tr->begin() + sl.start + sl.len), -2.5f);
        }
        if (op.valid) {
            for (const auto& alt : op.slot_alts[m]) {
                if (alt.rel >= -4.2f) add_c(alt.r, alt.rel);
            }
        }
        std::vector<uint32_t> top_wids;
        if ((int)cands.size() > 1 || cross_lang || (op.valid && op.slot_alts[m].size() > 1 && op.slot_alts[m][1].rel >= -2.8f)) {
            pol.top_dict_words_for_slot(P_base, m, cross_lang ? 10 : 8, top_wids);
            for (uint32_t wid : top_wids) {
                add_c(std::vector<uint8_t>(mb.words[wid].runes, mb.words[wid].runes + mb.words[wid].len), -3.5f);
            }
        }

        if (cands.size() > 1 && sl.len <= 18) {
            int sp_s = sl.start, sp_e = sl.start + sl.len;
            int win_l, win_r;
            std::vector<BilateralPolisher<ParsedCipher>::KPair> fe, re;
            std::vector<uint8_t> P_work = P_base;
            pol.init_window_k_beams(P_work, sp_s, sp_e, win_l, win_r, fe, re);
            float mx_sc = NEG_INF;
            for (auto& c : cands) {
                std::memcpy(&P_work[sp_s], c.r.data(), sl.len);
                c.wfst_rel = pol.eval_span_with_cached_k(P_work, m, m, sp_s, sp_e, win_l, win_r, fe, re);
                mx_sc = std::max(mx_sc, c.wfst_rel);
            }
            for (auto& c : cands) c.wfst_rel -= mx_sc;
        }

        std::ostringstream oss;
        oss << std::fixed << std::setprecision(4);
        oss << "    {\"start\": " << sl.start << ", \"len\": " << sl.len
            << ", \"ss\": " << (sl.is_sent_start ? 1 : 0)
            << ", \"per\": " << (sl.is_period ? 1 : 0) << ", \"alts\": [";
        for (size_t ci = 0; ci < cands.size(); ++ci) {
            if (ci) oss << ", ";
            oss << "{\"wfst_rel\": " << cands[ci].wfst_rel << ", \"omp_rel\": " << cands[ci].omp_rel << ", \"r\": ";
            write_vec_json(oss, cands[ci].r.data(), sl.len);
            oss << "}";
        }
        oss << "]}";
        slot_lines[m] = oss.str();
    }
    for (int m = 0; m < M; ++m) {
        if (m > 0) out << ",\n";
        out << slot_lines[m];
    }
    out << "\n  ],\n";
    out << "  \"elapsed_sec\": " << std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count() << "\n}\n";
    return 0;
}
