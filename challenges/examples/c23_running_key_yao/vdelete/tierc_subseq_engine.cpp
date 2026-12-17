// C23 Tier-C (V-DELETE): Bidirectional Joint Subsequence Dual-Word-Trie Fusion + Self-Cache + 32-Core Exact-_strict Polisher
#include "tierc_joint_rev.hpp"
#include "tierc_local_strict.hpp"
#include <chrono>
#include <iomanip>

static SlotCand make_cand_from_wid_mask(
    const ModelBundle& mb, const std::vector<float>& uni_P, const PWordSlot& sl, uint32_t wid, uint16_t mask, float post_est)
{
    const float LP_KEEP = std::log(0.813f), LP_DEL = std::log(0.187f);
    SlotCand sc{};
    sc.wid = wid;
    sc.mask_bits = mask;
    sc.plen = (uint8_t)sl.len;
    sc.post_prob = post_est;
    if (wid < mb.words.size()) {
        const auto& we = mb.words[wid];
        sc.orig_len = we.len;
        int cur_g = 0, seen = 0;
        for (int pos = 0; pos < we.len; ++pos) {
            if (mask & (1u << pos)) {
                if (seen < sl.len) {
                    sc.p_surv[seen] = we.runes[pos];
                    sc.g_int[seen] = (uint8_t)std::min(G_MAX, cur_g);
                    if (seen == 0) sc.g_head = sc.g_int[0];
                    seen++;
                }
                cur_g = 0;
            } else {
                cur_g++;
            }
        }
        sc.g_tail = (uint8_t)std::min(G_MAX, cur_g);
        sc.log_uni_p = uni_P[wid] + (sl.is_period ? we.log_period_bonus : we.log_hyphen_bonus);
        sc.log_del_prior = (we.len - sl.len) * LP_DEL + sl.len * LP_KEEP;
    }
    return sc;
}

int main(int argc, char** argv) {
    if (argc < 5) {
        std::cerr << "Usage: " << argv[0]
                  << " <wfst_en.bin> <cipher.txt> <out_survivor.txt> <out_lattice.json>"
                  << " [--extra-lex <extra_185k_gp.txt>] [--ext-prior <prior.txt>] [--beam 5120] [--hole-comp 1.05] [--atbash 0]\n";
        return 1;
    }
    std::string model_path = argv[1], cipher_path = argv[2], out_surv = argv[3], out_json = argv[4];
    std::string extra_lex = "NONE", ext_prior_path = "NONE";
    int beam_w = 5120;
    float hole_comp = 1.05f;
    bool atbash = false;
    for (int i = 5; i < argc; ++i) {
        std::string a = argv[i];
        if (a == "--extra-lex" && i + 1 < argc) extra_lex = argv[++i];
        else if (a == "--ext-prior" && i + 1 < argc) ext_prior_path = argv[++i];
        else if (a == "--beam" && i + 1 < argc) beam_w = std::stoi(argv[++i]);
        else if (a == "--rounds" && i + 1 < argc) { ++i; } // compatibility with ping-pong caller
        else if (a == "--hole-comp" && i + 1 < argc) hole_comp = std::stof(argv[++i]);
        else if (a == "--atbash" && i + 1 < argc) atbash = (std::stoi(argv[++i]) != 0);
    }

    auto t0_wall = std::chrono::steady_clock::now();
    ModelBundle mb; mb.load(model_path);
    const uint32_t base_NW = (uint32_t)mb.words.size();
    std::unordered_map<std::vector<uint8_t>, uint32_t, VecHashU8> wmap;
    wmap.reserve(190000);
    for (uint32_t i = 0; i < base_NW; ++i) {
        wmap.emplace(std::vector<uint8_t>(mb.words[i].runes, mb.words[i].runes + mb.words[i].len), i);
    }
    int n_extra = inject_extra_185k_lexicon(mb, wmap, extra_lex);
    const uint32_t full_NW = (uint32_t)mb.words.size();

    FastBigramHash bghash; bghash.build(mb);
    FastTrigramHash tghash; tghash.build(mb);
    ParsedCipher pc = parse_cipher_file(cipher_path, atbash);
    const int T = (int)pc.C.size(), M = (int)pc.slots.size();

    ExtNeuralPrior ext_prior;
    ext_prior.load(ext_prior_path, M, &wmap);

    // Stage 1: Bidirectional Exact-_strict 7-Gram CharLM Guide
    TopChar4 tpf, tpr, tkf, tkr;
    tpf.build(mb.char_p_fwd); tpr.build(mb.char_p_rev);
    tkf.build(mb.char_k_fwd); tkr.build(mb.char_k_rev);

    std::vector<std::array<float, N_RUNES>> F_c7, B_c7;
    {
        std::thread th([&]() { run_vdel_bidir_char7(mb, tpf, tkf, pc, false, 2048, F_c7); });
        run_vdel_bidir_char7(mb, tpr, tkr, pc, true, 2048, B_c7);
        th.join();
    }
    std::vector<std::array<float, N_RUNES>> L_guide1(T);
    for (int t = 0; t < T; ++t) {
        float mx = NEG_INF;
        for (int p = 0; p < N_RUNES; ++p) {
            L_guide1[t][p] = 0.52f * F_c7[t][p] + 0.48f * B_c7[t][p];
            mx = std::max(mx, L_guide1[t][p]);
        }
        for (int p = 0; p < N_RUNES; ++p) L_guide1[t][p] -= mx;
    }
    if (ext_prior.active) {
        std::vector<float> zero_uni(full_NW, 0.0f);
        for (int m = 0; m < M; ++m) {
            const auto& sl = pc.slots[m];
            for (const auto& e : ext_prior.slot_bonuses[m]) {
                if (e.bonus > 0.30f && e.wid < full_NW) {
                    SlotCand sc = make_cand_from_wid_mask(mb, zero_uni, sl, e.wid, e.mask, 0.35f);
                    for (int j = 0; j < sl.len; ++j) L_guide1[sl.start + j][sc.p_surv[j]] += 0.24f * e.bonus;
                }
            }
            for (int j = 0; j < sl.len; ++j) {
                float mx = NEG_INF;
                for (int p = 0; p < N_RUNES; ++p) mx = std::max(mx, L_guide1[sl.start + j][p]);
                for (int p = 0; p < N_RUNES; ++p) L_guide1[sl.start + j][p] -= mx;
            }
        }
    }

    std::vector<float> uni_P(full_NW), uni_K(full_NW);
    for (uint32_t i = 0; i < full_NW; ++i) {
        uni_P[i] = mb.words[i].log_uni;
        float uk = mb.words[i].log_uni;
        if (mb.words[i].len == 1 && mb.words[i].runes[0] != 24 && mb.words[i].runes[0] != 10 && mb.words[i].runes[0] != 3) uk -= 5.0f;
        uni_K[i] = (i < 115000u) ? uk : -1e25f;
    }

    // Build vanished bridge-word catalog
    std::vector<BridgeOption> bridges;
    bridges.push_back(BridgeOption{UINT32_MAX, 0, 0.0f});
    {
        const float LP_DEL = std::log(0.187f);
        int c1 = 0, c2 = 0;
        for (uint32_t wid = 0; wid < std::min(full_NW, 2500u); ++wid) {
            const auto& we = mb.words[wid];
            if (we.len == 1 && c1 < 3 && (we.runes[0] == 24 || we.runes[0] == 10 || we.runes[0] == 3)) {
                bridges.push_back(BridgeOption{wid, 1, LP_DEL + uni_P[wid]}); c1++;
            } else if (we.len == 2 && c2 < 26 && uni_P[wid] > -8.2f) {
                bridges.push_back(BridgeOption{wid, 2, 2.0f * LP_DEL + uni_P[wid]}); c2++;
            }
        }
    }

    // Stage 2: Round-1 Bidirectional Joint Subsequence Dual-Word-Trie WFST (Forward + Reverse in parallel!)
    PSubseqTriesFwd pt_f1;
    PSubseqTriesRev pt_r1;
    KWfstTries kt_f1;
    KWfstTriesRev kt_r1;
    TopKArcs tk_f1;
    TopKArcsRev tk_r1;
    {
        std::thread tb([&]() { pt_f1.build(mb, uni_P, 120000); kt_f1.build(mb, &uni_K); tk_f1.build(kt_f1); });
        pt_r1.build(mb, uni_P, 120000); kt_r1.build(mb, &uni_K); tk_r1.build(kt_r1);
        tb.join();
    }

    FwdSubseqOut out_f1, out_r1, out_f2, out_r2;
    std::vector<std::array<float, N_RUNES>> L_guide2 = L_guide1;
    if (!ext_prior.active) {
        int r1_beam = std::min(beam_w, 3584);
        std::thread tf([&]() {
            out_f1 = run_joint_subseq_wfst_fwd(mb, pt_f1, kt_f1, tk_f1, bridges, bghash, tghash, pc, L_guide1, ext_prior, r1_beam, 0.16f, hole_comp);
        });
        out_r1 = run_joint_subseq_wfst_rev(mb, pt_r1, kt_r1, tk_r1, bridges, bghash, tghash, pc, L_guide1, ext_prior, r1_beam, 0.16f, hole_comp);
        tf.join();

        std::vector<float> doc_P(full_NW, 0.0f);
        float tot_doc_P = 0.0f;
        for (int m = 0; m < M; ++m) {
            uint32_t wf = out_f1.slot_wids[m], wr = out_r1.slot_wids[m];
            if (wf == wr && wf < full_NW && mb.words[wf].len >= 4) { doc_P[wf] += 1.4f; tot_doc_P += 1.4f; }
            else {
                if (wf < full_NW && mb.words[wf].len >= 4) { doc_P[wf] += 0.45f; tot_doc_P += 0.45f; }
                if (wr < full_NW && mb.words[wr].len >= 4) { doc_P[wr] += 0.45f; tot_doc_P += 0.45f; }
            }
        }
        const double LAM_P = 0.16;
        for (uint32_t i = 0; i < full_NW; ++i) {
            if (mb.words[i].len >= 4 && tot_doc_P > 8.0f && doc_P[i] > 0.0f) {
                double bp = std::exp((double)mb.words[i].log_uni);
                double ap = (1.0 - LAM_P) * bp + LAM_P * ((double)doc_P[i] / (double)tot_doc_P);
                uni_P[i] = (float)std::log(std::max(ap, 1e-12));
            }
        }
        for (int t = 0; t < T; ++t) {
            float mx = NEG_INF;
            for (int p = 0; p < N_RUNES; ++p) {
                L_guide2[t][p] = 0.43f * out_f1.post_p[t][p] + 0.43f * out_r1.post_p[t][p] + 0.14f * L_guide1[t][p];
                mx = std::max(mx, L_guide2[t][p]);
            }
            for (int p = 0; p < N_RUNES; ++p) L_guide2[t][p] -= mx;
        }
    }

    {
        std::thread tf2([&]() {
            out_f2 = run_joint_subseq_wfst_fwd(mb, pt_f1, kt_f1, tk_f1, bridges, bghash, tghash, pc, L_guide2, ext_prior, beam_w, 0.12f, hole_comp);
        });
        out_r2 = run_joint_subseq_wfst_rev(mb, pt_r1, kt_r1, tk_r1, bridges, bghash, tghash, pc, L_guide2, ext_prior, beam_w, 0.12f, hole_comp);
        tf2.join();
    }
    pt_r1 = PSubseqTriesRev();

    // Stage 4: Build Fused Bilateral Guide + Global Consensus WFST Pass (P_cons)
    std::vector<std::array<float, N_RUNES>> L_fused(T);
    JointBelief E_guide_jb(T);
    for (int t = 0; t < T; ++t) {
        float mx = NEG_INF, mxe = NEG_INF;
        std::array<float, N_RUNES> ex_g{};
        for (int p = 0; p < N_RUNES; ++p) {
            L_fused[t][p] = 0.45f * out_f2.post_p[t][p] + 0.45f * out_r2.post_p[t][p] + 0.10f * L_guide1[t][p];
            mx = std::max(mx, L_fused[t][p]);
            ex_g[p] = 0.32f * out_f2.post_p[t][p] + 0.32f * out_r2.post_p[t][p] + 0.36f * L_guide1[t][p];
            mxe = std::max(mxe, ex_g[p]);
        }
        for (int p = 0; p < N_RUNES; ++p) {
            L_fused[t][p] -= mx;
            float soft_e = std::max(ex_g[p] - mxe, -6.5f);
            E_guide_jb[t][0][p] = (t >= 1 && pc.C[t] == pc.C[t - 1]) ? NEG_INF : soft_e;
            for (int g = 1; g < N_G; ++g) E_guide_jb[t][g][p] = soft_e - 0.22f * g;
        }
    }
    FwdSubseqOut out_cons = run_joint_subseq_wfst_fwd(mb, pt_f1, kt_f1, tk_f1, bridges, bghash, tghash, pc, L_fused, ext_prior, std::min(beam_w, 4096), 0.28f, hole_comp);
    pt_f1 = PSubseqTriesFwd();
    std::cerr << "[TierC-WFST] Bidir Fwd2+Rev2+Cons complete at "
              << std::chrono::duration<double>(std::chrono::steady_clock::now() - t0_wall).count() << "s\n";

    PSubseqIndex pidx;
    pidx.build(mb, uni_P, 130000);

    std::vector<std::vector<SlotCand>> slot_lattices(M);
    #pragma omp parallel for schedule(dynamic, 8)
    for (int m = 0; m < M; ++m) {
        const auto& sl = pc.slots[m];
        auto& vec = slot_lattices[m];
        auto add_unique = [&](const SlotCand& sc, bool force_keep) {
            int same_surv = 0;
            for (auto& ex : vec) {
                if (ex.wid == sc.wid && ex.mask_bits == sc.mask_bits && ex.wid != UINT32_MAX) {
                    ex.post_prob = std::max(ex.post_prob, sc.post_prob);
                    return;
                }
                if (std::memcmp(ex.p_surv, sc.p_surv, sl.len) == 0) same_surv++;
            }
            if (!force_keep && same_surv >= 2) return;
            vec.push_back(sc);
        };

        bool f2_r2_agree = (out_f2.slot_wids[m] == out_r2.slot_wids[m] && out_f2.slot_masks[m] == out_r2.slot_masks[m] && out_f2.slot_wids[m] < full_NW);
        if (out_cons.slot_wids[m] < full_NW)
            add_unique(make_cand_from_wid_mask(mb, uni_P, sl, out_cons.slot_wids[m], out_cons.slot_masks[m], f2_r2_agree ? 0.90f : 0.56f), true);
        if (out_f2.slot_wids[m] < full_NW)
            add_unique(make_cand_from_wid_mask(mb, uni_P, sl, out_f2.slot_wids[m], out_f2.slot_masks[m], f2_r2_agree ? 0.88f : 0.48f), true);
        if (out_r2.slot_wids[m] < full_NW)
            add_unique(make_cand_from_wid_mask(mb, uni_P, sl, out_r2.slot_wids[m], out_r2.slot_masks[m], f2_r2_agree ? 0.88f : 0.46f), true);
        if (!ext_prior.active && out_f1.slot_wids[m] < full_NW)
            add_unique(make_cand_from_wid_mask(mb, uni_P, sl, out_f1.slot_wids[m], out_f1.slot_masks[m], 0.24f), true);
        if (!ext_prior.active && out_r1.slot_wids[m] < full_NW)
            add_unique(make_cand_from_wid_mask(mb, uni_P, sl, out_r1.slot_wids[m], out_r1.slot_masks[m], 0.22f), true);
        if (ext_prior.active) {
            for (const auto& e : ext_prior.slot_bonuses[m]) {
                if (e.bonus > 0.15f && e.wid < full_NW)
                    add_unique(make_cand_from_wid_mask(mb, uni_P, sl, e.wid, e.mask, 0.38f), true);
            }
        }

        std::vector<SlotCand> extra_c;
        pidx.extract_slot_candidates(m, sl, mb, uni_P, E_guide_jb, ext_prior, 24, extra_c);
        for (int i = 0; i < (int)extra_c.size(); ++i) {
            extra_c[i].post_prob = std::max(0.01f, 0.30f * std::exp(-0.26f * i));
            add_unique(extra_c[i], false);
        }
        for (auto& c : vec) c.ext_neural_lp = ext_prior.lookup(m, c.wid, c.mask_bits);
    }

    // Stage 5: 32-Core OpenMP Exact Deleted-Plaintext-Rune Bilateral KWfstTries Polisher (3 sweeps!)
    std::vector<int> chosen_ci(M, 0);
    std::vector<uint8_t> P_surv = out_cons.P_surv;
    std::vector<uint8_t> cur_g(T, 0);
    std::vector<int8_t> cur_pdel(T, -1);

    auto extract_cand_pdel = [&](const SlotCand& c, int j_surv) -> int8_t {
        if (c.wid >= mb.words.size() || c.g_int[j_surv] != 1) return -1;
        const auto& we = mb.words[c.wid];
        int seen = 0;
        for (int pos = 0; pos < we.len; ++pos) {
            if (c.mask_bits & (1u << pos)) {
                if (seen == j_surv) return (pos >= 1) ? (int8_t)we.runes[pos - 1] : -1;
                seen++;
            }
        }
        return -1;
    };

    auto refresh_arrays = [&]() {
        for (int m = 0; m < M; ++m) {
            const auto& sl = pc.slots[m];
            const auto& c = slot_lattices[m][chosen_ci[m]];
            for (int j = 0; j < sl.len; ++j) P_surv[sl.start + j] = c.p_surv[j];
            if (m == 0) {
                cur_g[0] = std::min(G_MAX, (int)c.g_head);
                cur_pdel[0] = (c.g_head == 1) ? extract_cand_pdel(c, 0) : -1;
            } else {
                const auto& cp = slot_lattices[m - 1][chosen_ci[m - 1]];
                int gb = std::min(G_MAX, (int)cp.g_tail + (int)c.best_bridge_len + (int)c.g_head);
                if (pc.C[sl.start] == pc.C[sl.start - 1] && gb == 0) gb = 1;
                cur_g[sl.start] = (uint8_t)gb;
                int8_t pd = -1;
                if (gb == 1) {
                    if (cp.g_tail == 1 && cp.wid < mb.words.size()) pd = (int8_t)mb.words[cp.wid].runes[cp.orig_len - 1];
                    else if (c.best_bridge_len == 1 && c.best_bridge_wid < mb.words.size()) pd = (int8_t)mb.words[c.best_bridge_wid].runes[0];
                    else if (c.g_head == 1) pd = extract_cand_pdel(c, 0);
                }
                cur_pdel[sl.start] = pd;
            }
            for (int j = 1; j < sl.len; ++j) {
                cur_g[sl.start + j] = c.g_int[j];
                cur_pdel[sl.start + j] = extract_cand_pdel(c, j);
            }
        }
    };
    refresh_arrays();

    int polish_flips = 0;
    for (int sweep = 0; sweep < 6; ++sweep) {
        const int parity = sweep & 1;
        const bool is_last_sweep = (sweep >= 4);
        #pragma omp parallel for schedule(dynamic, 4) reduction(+:polish_flips)
        for (int m = parity; m < M; m += 2) {
            auto& cands = slot_lattices[m];
            if ((int)cands.size() <= 1) continue;

            const auto& sl = pc.slots[m];
            int win_l = std::max(0, sl.start - 10);
            int win_r = std::min(T, sl.start + sl.len + 11);
            int n_try = std::min((int)cands.size(), 14);

            uint32_t prev_wid = (m >= 1 && !pc.slots[m - 1].is_period) ? slot_lattices[m - 1][chosen_ci[m - 1]].wid : UINT32_MAX;
            uint32_t prev2_wid = (m >= 2 && !pc.slots[m - 1].is_period && !pc.slots[m - 2].is_period)
                                 ? slot_lattices[m - 2][chosen_ci[m - 2]].wid : UINT32_MAX;
            uint32_t nxt_wid = (m + 1 < M && !sl.is_period) ? slot_lattices[m + 1][chosen_ci[m + 1]].wid : UINT32_MAX;

            std::vector<uint8_t> pw(P_surv.begin() + win_l, P_surv.begin() + win_r);
            std::vector<uint8_t> gw(cur_g.begin() + win_l, cur_g.begin() + win_r);
            std::vector<int8_t> dw(cur_pdel.begin() + win_l, cur_pdel.begin() + win_r);

            float best_tot = NEG_INF;
            int best_k = chosen_ci[m];
            std::vector<float> cand_scores(n_try, NEG_INF);

            for (int ci = 0; ci < n_try; ++ci) {
                auto& c = cands[ci];
                for (int j = 0; j < sl.len; ++j) pw[sl.start - win_l + j] = c.p_surv[j];
                for (int j = 1; j < sl.len; ++j) {
                    gw[sl.start - win_l + j] = c.g_int[j];
                    dw[sl.start - win_l + j] = extract_cand_pdel(c, j);
                }
                if (m + 1 < M && sl.start + sl.len < win_r) {
                    const auto& cn = slot_lattices[m + 1][chosen_ci[m + 1]];
                    int gb_n = std::min(G_MAX, (int)c.g_tail + (int)cn.best_bridge_len + (int)cn.g_head);
                    if (pc.C[sl.start + sl.len] == pc.C[sl.start + sl.len - 1] && gb_n == 0) gb_n = 1;
                    int idx_n = sl.start + sl.len - win_l;
                    gw[idx_n] = (uint8_t)gb_n;
                    int8_t pd_n = -1;
                    if (gb_n == 1) {
                        if (c.g_tail == 1 && c.wid < mb.words.size()) pd_n = (int8_t)mb.words[c.wid].runes[c.orig_len - 1];
                        else if (cn.best_bridge_len == 1 && cn.best_bridge_wid < mb.words.size()) pd_n = (int8_t)mb.words[cn.best_bridge_wid].runes[0];
                        else if (cn.g_head == 1) pd_n = extract_cand_pdel(cn, 0);
                    }
                    dw[idx_n] = pd_n;
                }

                // Evaluate b_len=0 and top vanished 1-2 rune bridge words before slot m (expanded on doublets or top-3 cands)
                bool bnd_dbl = (sl.start >= 1 && pc.C[sl.start] == pc.C[sl.start - 1]);
                int max_br = (m >= 1 && !pc.slots[m - 1].is_period && (bnd_dbl || ci < 3)) ? std::min((int)bridges.size(), 5) : 1;
                float best_br_tot = NEG_INF;
                uint32_t best_bwid = UINT32_MAX;
                uint8_t best_blen = 0;

                for (int bi = 0; bi < max_br; ++bi) {
                    const auto& br = bridges[bi];
                    if (m == 0) {
                        gw[sl.start - win_l] = std::min(G_MAX, (int)c.g_head);
                        dw[sl.start - win_l] = (c.g_head == 1) ? extract_cand_pdel(c, 0) : -1;
                    } else {
                        const auto& cp = slot_lattices[m - 1][chosen_ci[m - 1]];
                        int gb = (int)cp.g_tail + (int)br.blen + (int)c.g_head;
                        if (gb > G_MAX) continue;
                        if (sl.start >= 1 && pc.C[sl.start] == pc.C[sl.start - 1] && gb == 0) continue;
                        gw[sl.start - win_l] = (uint8_t)gb;
                        int8_t pd = -1;
                        if (gb == 1) {
                            if (cp.g_tail == 1 && cp.wid < mb.words.size()) pd = (int8_t)mb.words[cp.wid].runes[cp.orig_len - 1];
                            else if (br.blen == 1 && br.wid < mb.words.size()) pd = (int8_t)mb.words[br.wid].runes[0];
                            else if (c.g_head == 1) pd = extract_cand_pdel(c, 0);
                        }
                        dw[sl.start - win_l] = pd;
                    }

                    float kf = score_local_exact_strict_kwfst(mb, kt_f1, bghash, tghash, pc.C, win_l, win_r, pw, gw, dw);
                    if (kf <= -1e20f) continue;
                    float kr = score_local_exact_strict_kwfst_rev(mb, kt_r1, bghash, tghash, pc.C, win_l, win_r, pw, gw, dw);
                    float k_exact = (kr > -1e20f) ? (0.52f * kf + 0.48f * kr) : kf;

                    float p_sc = c.log_uni_p + c.log_del_prior + c.ext_neural_lp;
                    int tot_c_holes = (int)c.g_head + (int)c.g_tail + (int)br.blen;
                    for (int j = 1; j < sl.len; ++j) tot_c_holes += c.g_int[j];
                    p_sc += hole_comp * tot_c_holes;

                    if (m == 0 || sl.is_sent_start) {
                        if (c.wid < mb.words.size()) p_sc += (mb.words[c.wid].log_sent_start - mb.words[c.wid].log_uni);
                    } else if (br.blen > 0) {
                        p_sc += br.log_del_uni
                              + word_lm_delta(mb, bghash, tghash, prev2_wid, prev_wid, br.wid)
                              + word_lm_delta(mb, bghash, tghash, prev_wid, br.wid, c.wid);
                    } else {
                        p_sc += word_lm_delta(mb, bghash, tghash, prev2_wid, prev_wid, c.wid);
                    }
                    if (nxt_wid != UINT32_MAX && c.wid != UINT32_MAX) {
                        p_sc += word_lm_delta(mb, bghash, tghash, (br.blen > 0 ? br.wid : prev_wid), c.wid, nxt_wid);
                    }
                    float guide_sum = 0.0f;
                    for (int j = 0; j < sl.len; ++j) guide_sum += L_fused[sl.start + j][c.p_surv[j]];
                    float tot = 0.92f * p_sc + 0.96f * k_exact + 0.16f * guide_sum;
                    if (tot > best_br_tot) {
                        best_br_tot = tot;
                        best_bwid = br.wid;
                        best_blen = br.blen;
                    }
                }
                cand_scores[ci] = best_br_tot;
                if (is_last_sweep) {
                    c.best_bridge_wid = best_bwid;
                    c.best_bridge_len = best_blen;
                }
                if (best_br_tot > best_tot) {
                    best_tot = best_br_tot;
                    best_k = ci;
                    c.best_bridge_wid = best_bwid;
                    c.best_bridge_len = best_blen;
                }
            }

            if (is_last_sweep && best_tot > -1e20f) {
                float z_loc = NEG_INF;
                for (int ci = 0; ci < n_try; ++ci) z_loc = logaddexp(z_loc, cand_scores[ci]);
                for (int ci = 0; ci < n_try; ++ci)
                    cands[ci].post_prob = (cand_scores[ci] > -1e20f) ? std::exp(std::max(cand_scores[ci] - z_loc, -15.0f)) : 0.0001f;
            }
            if (best_k != chosen_ci[m]) {
                chosen_ci[m] = best_k;
                polish_flips++;
            }
        }
        refresh_arrays();
    }

    // Export formatted survivor runes & JSON lattice
    std::ofstream fs(out_surv, std::ios::binary);
    for (int m = 0; m < M; ++m) {
        const auto& sl = pc.slots[m];
        for (int j = 0; j < sl.len; ++j) fs << gp_rune_utf8(P_surv[sl.start + j]);
        fs << (sl.is_period ? "." : "-");
        if ((m + 1) % 12 == 0) fs << "\n";
    }
    fs << "\n";

    double elapsed = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0_wall).count();
    std::ofstream fj(out_json, std::ios::binary);
    fj << std::fixed << std::setprecision(5);
    fj << "{\n  \"T\": " << T << ", \"M\": " << M << ", \"extra_lex_added\": " << n_extra
       << ", \"polish_flips\": " << polish_flips << ", \"elapsed_sec\": " << elapsed << ",\n";
    fj << "  \"C\": [";
    for (int t = 0; t < T; ++t) { if (t) fj << ","; fj << (int)pc.C[t]; }
    fj << "],\n  \"survivor_P\": [";
    for (int t = 0; t < T; ++t) { if (t) fj << ","; fj << (int)P_surv[t]; }
    fj << "],\n  \"P_cons\": [";
    for (int t = 0; t < T; ++t) { if (t) fj << ","; fj << (int)out_cons.P_surv[t]; }
    fj << "],\n  \"P_fwd2\": [";
    for (int t = 0; t < T; ++t) { if (t) fj << ","; fj << (int)out_f2.P_surv[t]; }
    fj << "],\n  \"P_rev2\": [";
    for (int t = 0; t < T; ++t) { if (t) fj << ","; fj << (int)out_r2.P_surv[t]; }
    fj << "],\n  \"viterbi_K_words\": [],\n  \"slots\": [\n";
    for (int m = 0; m < M; ++m) {
        const auto& sl = pc.slots[m];
        const auto& cands = slot_lattices[m];
        int ch = chosen_ci[m];
        int na = std::min((int)cands.size(), 18);
        int json_ch = (ch >= na) ? (na - 1) : ch;
        fj << "    {\"m\":" << m << ",\"start\":" << sl.start << ",\"len\":" << sl.len
           << ",\"ss\":" << (sl.is_sent_start ? 1 : 0) << ",\"per\":" << (sl.is_period ? 1 : 0)
           << ",\"chosen_idx\":" << json_ch << ",\"alts\":[";
        for (int ai = 0; ai < na; ++ai) {
            int idx = (ai == na - 1 && ch >= na) ? ch : ai;
            const auto& c = cands[idx];
            if (ai) fj << ",";
            fj << "{\"wid\":" << (c.wid == UINT32_MAX ? -1 : (int64_t)c.wid)
               << ",\"mask\":" << c.mask_bits
               << ",\"gh\":" << (int)c.g_head << ",\"gt\":" << (int)c.g_tail
               << ",\"bwid\":" << (c.best_bridge_wid == UINT32_MAX ? -1 : (int64_t)c.best_bridge_wid)
               << ",\"blen\":" << (int)c.best_bridge_len
               << ",\"post\":" << c.post_prob
               << ",\"surv\":[";
            for (int j = 0; j < sl.len; ++j) { if (j) fj << ","; fj << (int)c.p_surv[j]; }
            fj << "],\"full\":[";
            if (c.wid < mb.words.size()) {
                const auto& we = mb.words[c.wid];
                for (int j = 0; j < we.len; ++j) { if (j) fj << ","; fj << (int)we.runes[j]; }
            } else {
                for (int j = 0; j < sl.len; ++j) { if (j) fj << ","; fj << (int)c.p_surv[j]; }
            }
            fj << "]}";
        }
        fj << "]}" << (m + 1 < M ? "," : "") << "\n";
    }
    fj << "  ]\n}\n";
    return 0;
}
