// c23_turbo_32core.cpp - v6 32-Core C++17 OpenMP Order-7 + 160k-Lexicon + 95k-Key-Trie + Bidirectional Full-Pool Solver
// Compile: cl /nologo /utf-8 /O2 /openmp /arch:AVX2 /std:c++17 /EHsc c23_turbo_32core.cpp /Fe:c23_turbo_32core.exe

#include "c23_polisher.hpp"
#include <chrono>

int main(int argc, char **argv) {
    if (argc < 4) {
        std::cerr << "Usage: c23_turbo_32core <models_v4.bin> <cipher.in> <out.json> [char_beam=16384] [word_beam=4096]\n";
        return 1;
    }
    auto t0 = std::chrono::high_resolution_clock::now();
    std::string model_path = argv[1];
    std::string cipher_path = argv[2];
    std::string out_path = argv[3];
    int char_beam_w = (argc > 4) ? std::stoi(argv[4]) : 16384;
    int word_beam_w = (argc > 5) ? std::stoi(argv[5]) : 4096;

    C23Models M;
    if (!M.load(model_path)) return 2;
    CipherInput ci;
    if (!ci.load(cipher_path)) return 3;

    auto t1 = std::chrono::high_resolution_clock::now();
    std::vector<std::array<float, 29>> alpha, beta;
    std::vector<uint8_t> map_fwd, map_bwd;
    run_char_beams_o7(M, ci, char_beam_w, false, alpha, map_fwd);
    run_char_beams_o7(M, ci, char_beam_w, true, beta, map_bwd);
    auto t2 = std::chrono::high_resolution_clock::now();

    std::vector<std::array<float, 29>> gamma(ci.T);
    for (int t = 0; t < ci.T; t++) {
        float mx = -1e30f;
        for (int p = 0; p < 29; p++) {
            gamma[t][p] = 0.50f * (alpha[t][p] + beta[t][p]);
            if (gamma[t][p] > mx) mx = gamma[t][p];
        }
        for (int p = 0; p < 29; p++) gamma[t][p] -= mx;
    }

    const int NW = static_cast<int>(ci.words.size());
    std::vector<std::vector<C23SlotCand>> slot_cands;
    std::vector<uint8_t> cur_pf = map_fwd, cur_pb = map_bwd;
    std::vector<std::vector<float>> bwd_scores, fwd_scores;
    std::vector<uint16_t> bwd_idx, fwd_idx;
    std::vector<uint8_t> r1_P;

    // 2-Round Fast Bidirectional Coupled Word-Lattice Turbo + Full-160k-Lexicon 32-Core Bidirectional Polisher
    for (int rnd = 0; rnd < 2; rnd++) {
        build_slot_candidates(M, ci, gamma, cur_pf, cur_pb, 192, slot_cands);
        run_coupled_word_beam(M, ci, slot_cands, alpha, beta, nullptr, true, word_beam_w, bwd_scores, bwd_idx);
        run_coupled_word_beam(M, ci, slot_cands, alpha, beta, &bwd_scores, false, word_beam_w, fwd_scores, fwd_idx);

        cur_pf.clear();
        cur_pb.clear();
        cur_pf.reserve(ci.T);
        cur_pb.reserve(ci.T);
        for (int m = 0; m < NW; m++) {
            const int s = ci.words[m].start;
            const int L = ci.words[m].len;
            const auto &rf = slot_cands[m][fwd_idx[m]].runes;
            const auto &rb = slot_cands[m][bwd_idx[m]].runes;
            cur_pf.insert(cur_pf.end(), rf.begin(), rf.end());
            cur_pb.insert(cur_pb.end(), rb.begin(), rb.end());

            std::vector<std::array<float, 29>> w_marg(L);
            for (int j = 0; j < L; j++) w_marg[j].fill(-15.0f);
            for (size_t ci_idx = 0; ci_idx < slot_cands[m].size(); ci_idx++) {
                float sc = 0.55f * fwd_scores[m][ci_idx] + 0.45f * bwd_scores[m][ci_idx];
                if (sc < -15.0f) continue;
                const auto &alt = slot_cands[m][ci_idx];
                for (int j = 0; j < L; j++) {
                    if (sc > w_marg[j][alt.runes[j]]) w_marg[j][alt.runes[j]] = sc;
                }
            }
            for (int j = 0; j < L; j++) {
                float mx = -1e30f;
                for (int p = 0; p < 29; p++) {
                    gamma[s + j][p] = 0.35f * gamma[s + j][p] + 0.65f * w_marg[j][p];
                    if (gamma[s + j][p] > mx) mx = gamma[s + j][p];
                }
                for (int p = 0; p < 29; p++) gamma[s + j][p] -= mx;
            }
        }
        if (rnd == 0) r1_P = cur_pf;
    }

    auto t2b = std::chrono::high_resolution_clock::now();
    std::vector<C23SlotCand> chosen_cands;
    std::vector<uint8_t> polished_P;
    std::vector<std::vector<C23SlotCand>> final_pools;
    std::vector<std::vector<std::pair<uint16_t, float>>> two_sided_alts;
    polish_two_sided_exact(
        M, ci.C, ci.mark, ci.words, ci.supp, gamma,
        slot_cands, fwd_scores, bwd_scores, bwd_idx, fwd_idx,
        chosen_cands, polished_P, final_pools, two_sided_alts
    );

    auto t3 = std::chrono::high_resolution_clock::now();
    std::cerr << "[C23-v6-32Core] load=" << std::chrono::duration<double>(t1 - t0).count()
              << "s char7=" << std::chrono::duration<double>(t2 - t1).count()
              << "s word_turbo=" << std::chrono::duration<double>(t2b - t2).count()
              << "s full160k_bi_polish=" << std::chrono::duration<double>(t3 - t2b).count()
              << "s total=" << std::chrono::duration<double>(t3 - t0).count() << "s\n";

    std::ofstream out(out_path);
    out << "{\n  \"T\": " << ci.T << ",\n  \"NW\": " << NW << ",\n  \"supp\": " << ci.supp << ",\n";
    auto dump_vec = [&](const char *name, const std::vector<uint8_t> &v, bool comma) {
        out << "  \"" << name << "\": [";
        for (size_t i = 0; i < v.size(); i++) {
            if (i) out << ",";
            out << static_cast<int>(v[i]);
        }
        out << "]" << (comma ? "," : "") << "\n";
    };
    dump_vec("stage1_fwd_P", map_fwd, true);
    dump_vec("stage1_bwd_P", map_bwd, true);
    dump_vec("r1_P", r1_P, true);
    dump_vec("final_P", polished_P, true);

    out << "  \"slots\": [\n";
    for (int m = 0; m < NW; m++) {
        const auto &chosen = chosen_cands[m];
        out << "    {\"m\":" << m << ",\"s\":" << ci.words[m].start << ",\"L\":" << ci.words[m].len
            << ",\"ss\":" << ci.words[m].sent_start
            << ",\"chosen_wid\":" << chosen.wid << ",\"alts\":[";
        int written = 0;
        for (const auto &pr : two_sided_alts[m]) {
            if (written >= 8) break;
            if (written++) out << ",";
            const auto &alt = final_pools[m][pr.first];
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
