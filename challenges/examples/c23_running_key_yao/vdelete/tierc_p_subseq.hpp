#pragma once
// C23 Tier-C (V-DELETE): 185k Full-Word Subsequence Plaintext Lattice + Vanished Bridge-Word Forward-Backward
#include "../wfst_cpu/c23_wfst_helpers.hpp"
#ifdef _OPENMP
#include <omp.h>
#endif

static constexpr int G_MAX = 4;
static constexpr int N_G = G_MAX + 1; // gaps 0..4
static constexpr int N_PSYM = N_G * N_RUNES; // 5 * 29 = 145

using JointBelief = std::vector<std::array<std::array<float, N_RUNES>, N_G>>;

struct SlotCand {
    uint32_t wid = UINT32_MAX;
    uint16_t mask_bits = 0; // bit i == 1 iff runes[i] survived (for OOV wid==UINT32_MAX, low Lp bits = 1)
    uint8_t orig_len = 0;
    uint8_t plen = 0;
    uint8_t g_head = 0;
    uint8_t g_tail = 0;
    uint8_t p_surv[MAX_WORD_LEN]{};
    uint8_t g_int[MAX_WORD_LEN]{}; // g_int[0] = g_head, g_int[j] = internal gap before j (j>=1)
    float log_uni_p = 0.0f;
    float log_del_prior = 0.0f; // n_del * log(0.187) + plen * log(0.813)
    float int_k_emit = 0.0f;    // sum_{j=1..plen-1} E_K2P[start+j][g_int[j]][p_surv[j]]
    float ext_neural_lp = 0.0f; // external ping-pong neural prior delta
    float post_prob = 0.0f;
    uint32_t best_bridge_wid = UINT32_MAX;
    uint8_t best_bridge_len = 0;
};

struct BridgeOption {
    uint32_t wid;
    uint8_t blen; // 0, 1, or 2 GP runes vanished completely
    float log_del_uni; // blen * log(0.187) + log_uni(wid) (0.0 for blen==0)
};

struct ExtNeuralPrior {
    // Keyed by slot m -> map of (wid, mask_bits) -> bonus log-prob, plus optional rune+gap bonus
    struct Entry { uint32_t wid; uint16_t mask; uint32_t bridge_wid; float bonus; };
    std::vector<std::vector<Entry>> slot_bonuses;
    bool active = false;

    void load(const std::string& path, int M, const std::unordered_map<std::vector<uint8_t>, uint32_t, VecHashU8>* wmap = nullptr) {
        slot_bonuses.assign(M, {});
        active = false;
        if (path.empty() || path == "NONE") return;
        std::ifstream in(path);
        if (!in) return;
        int n_ent = 0;
        if (!(in >> n_ent)) return;
        for (int i = 0; i < n_ent; ++i) {
            int m = 0; uint32_t wid = 0, bwid = 0; uint32_t msk = 0; float bon = 0.0f;
            if (!(in >> m >> wid)) break;
            if (wid == 999999999u) {
                int rlen = 0;
                if (!(in >> rlen) || rlen < 1 || rlen > 24) break;
                std::vector<uint8_t> rw(rlen);
                for (int k = 0; k < rlen; ++k) { int rv = 0; in >> rv; rw[k] = (uint8_t)rv; }
                in >> msk >> bwid >> bon;
                if (wmap) {
                    auto it = wmap->find(rw);
                    wid = (it != wmap->end()) ? it->second : UINT32_MAX;
                } else wid = UINT32_MAX;
            } else {
                if (!(in >> msk >> bwid >> bon)) break;
            }
            if (m >= 0 && m < M && wid != UINT32_MAX) slot_bonuses[m].push_back(Entry{wid, (uint16_t)msk, bwid, bon});
        }
        active = true;
    }

    float lookup(int m, uint32_t wid, uint16_t mask) const {
        if (!active || m < 0 || m >= (int)slot_bonuses.size()) return 0.0f;
        float best = 0.0f;
        for (const auto& e : slot_bonuses[m]) {
            if (e.wid == wid && e.mask == mask) best = std::max(best, e.bonus);
        }
        return best;
    }

    float lookup_bridge(int m, uint32_t bwid) const {
        if (!active || m < 0 || m >= (int)slot_bonuses.size()) return 0.0f;
        for (const auto& e : slot_bonuses[m]) {
            if (e.wid == UINT32_MAX - 1u && e.bridge_wid == bwid) return e.bonus;
        }
        return 0.0f;
    }
};

static inline int inject_extra_185k_lexicon(
    ModelBundle& mb,
    std::unordered_map<std::vector<uint8_t>, uint32_t, VecHashU8>& wmap,
    const std::string& extra_path)
{
    if (extra_path.empty() || extra_path == "NONE") return 0;
    std::ifstream in(extra_path);
    if (!in) return 0;
    int added = 0, L = 0;
    float lu = -12.5f;
    while (in >> L >> lu) {
        std::vector<uint8_t> rw(L);
        for (int j = 0; j < L; ++j) { int r; in >> r; rw[j] = (uint8_t)r; }
        if (L < 1 || L > MAX_WORD_LEN) continue;
        if (wmap.find(rw) != wmap.end()) continue;
        uint32_t nid = (uint32_t)mb.words.size();
        WordEntry nwe{};
        nwe.len = (uint8_t)L;
        std::memcpy(nwe.runes, rw.data(), L);
        nwe.log_uni = lu;
        nwe.log_kn_ratio = -0.15f;
        nwe.log_sent_start = lu + 0.25f;
        nwe.log_period_bonus = 0.0f;
        nwe.log_hyphen_bonus = 0.0f;
        nwe.log_bo = 0.0f;
        mb.words.push_back(nwe);
        mb.words_by_len[L].push_back(nid);
        wmap.emplace(std::move(rw), nid);
        added++;
    }
    return added;
}

struct PSubseqIndex {
    struct Arc { uint8_t sym; int32_t dst; };
    struct Leaf {
        uint32_t wid;
        uint16_t mask_bits;
        uint8_t g_head;
        uint8_t g_tail;
        float log_del_prior;
    };
    struct Node {
        uint32_t arc_start = 0;
        uint16_t arc_count = 0;
        uint32_t leaf_start = 0;
        uint16_t leaf_count = 0;
        float max_sub_lp = NEG_INF;
    };
    struct LenSubTrie {
        std::vector<Node> nodes;
        std::vector<Arc> arcs;
        std::vector<Leaf> leaves;
    };

    LenSubTrie by_plen[MAX_WORD_LEN + 1];
    std::vector<BridgeOption> bridges;

    void build(const ModelBundle& mb, const std::vector<float>& uni_P, uint32_t max_words = 145000) {
        const float LP_KEEP = std::log(0.813f), LP_DEL = std::log(0.187f);
        const uint32_t NW = std::min((uint32_t)mb.words.size(), max_words);

        // 1. Build vanished bridge-word catalog (b_len = 0, top 3 len=1, top 28 len=2)
        bridges.clear();
        bridges.push_back(BridgeOption{UINT32_MAX, 0, 0.0f});
        int c1 = 0, c2 = 0;
        for (uint32_t wid = 0; wid < std::min(NW, 2500u); ++wid) {
            const auto& we = mb.words[wid];
            if (we.len == 1 && c1 < 3 && (we.runes[0] == 24 || we.runes[0] == 10 || we.runes[0] == 3)) {
                bridges.push_back(BridgeOption{wid, 1, LP_DEL + uni_P[wid]});
                c1++;
            } else if (we.len == 2 && c2 < 26 && uni_P[wid] > -8.2f) {
                bridges.push_back(BridgeOption{wid, 2, 2.0f * LP_DEL + uni_P[wid]});
                c2++;
            }
        }

        // 2. Build dynamic builder structures per surviving length Lp in 1..16
        struct TmpNode {
            std::vector<Arc> arcs;
            std::vector<Leaf> leaves;
            float max_lp = NEG_INF;
        };
        std::vector<std::vector<TmpNode>> tmp(MAX_WORD_LEN + 1);
        for (int L = 1; L <= MAX_WORD_LEN; ++L) tmp[L].emplace_back();

        auto find_or_add = [](std::vector<TmpNode>& tn, int u, uint8_t sym) -> int {
            for (const auto& a : tn[u].arcs) if (a.sym == sym) return a.dst;
            int nxt = (int)tn.size();
            tn[u].arcs.push_back(Arc{sym, nxt});
            tn.emplace_back();
            return nxt;
        };

        uint8_t path_syms[MAX_WORD_LEN];
        for (uint32_t wid = 0; wid < NW; ++wid) {
            const auto& we = mb.words[wid];
            if (we.len < 1 || we.len > 16) continue;
            float lu = uni_P[wid];
            if (lu <= -1e20f) continue;

            int max_d = 0;
            if (wid < 16000 && we.len <= 13) max_d = 3;
            else if (wid < 60000 && we.len <= 14) max_d = 2;
            else if (wid < 135000 && we.len <= 15) max_d = 1;
            else max_d = 0;
            max_d = std::min(max_d, (int)we.len - 1);

            auto dfs = [&](auto& self, int pos, int cur_gap, int plen, int dels_left,
                           uint16_t mask, uint8_t g_first) -> void {
                if (pos == we.len) {
                    if (plen >= 1 && plen <= MAX_WORD_LEN && cur_gap <= G_MAX) {
                        int n_del = we.len - plen;
                        float ldel = n_del * LP_DEL + plen * LP_KEEP;
                        float tot_est = lu + ldel;
                        auto& tn = tmp[plen];
                        int u = 0;
                        tn[0].max_lp = std::max(tn[0].max_lp, tot_est);
                        for (int j = 0; j < plen; ++j) {
                            u = find_or_add(tn, u, path_syms[j]);
                            tn[u].max_lp = std::max(tn[u].max_lp, tot_est);
                        }
                        auto& lv = tn[u].leaves;
                        if (lv.size() < 8) {
                            lv.push_back(Leaf{wid, mask, g_first, (uint8_t)cur_gap, ldel});
                        } else {
                            int worst = 0;
                            float w_sc = uni_P[lv[0].wid] + lv[0].log_del_prior;
                            for (int k = 1; k < (int)lv.size(); ++k) {
                                float sc = uni_P[lv[k].wid] + lv[k].log_del_prior;
                                if (sc < w_sc) { w_sc = sc; worst = k; }
                            }
                            if (tot_est > w_sc) lv[worst] = Leaf{wid, mask, g_first, (uint8_t)cur_gap, ldel};
                        }
                    }
                    return;
                }
                if (cur_gap <= G_MAX) {
                    uint8_t gh = (plen == 0) ? (uint8_t)cur_gap : g_first;
                    path_syms[plen] = (uint8_t)(cur_gap * N_RUNES + we.runes[pos]);
                    self(self, pos + 1, 0, plen + 1, dels_left, (uint16_t)(mask | (1u << pos)), gh);
                }
                if (dels_left > 0 && cur_gap + 1 <= G_MAX) {
                    self(self, pos + 1, cur_gap + 1, plen, dels_left - 1, mask, g_first);
                }
            };
            dfs(dfs, 0, 0, 0, max_d, 0, 0);
        }

        // Flatten into contiguous cache-friendly arrays
        for (int L = 1; L <= MAX_WORD_LEN; ++L) {
            auto& dst = by_plen[L];
            const auto& src = tmp[L];
            dst.nodes.resize(src.size());
            dst.arcs.clear();
            dst.leaves.clear();
            for (size_t u = 0; u < src.size(); ++u) {
                dst.nodes[u].arc_start = (uint32_t)dst.arcs.size();
                dst.nodes[u].arc_count = (uint16_t)src[u].arcs.size();
                dst.nodes[u].leaf_start = (uint32_t)dst.leaves.size();
                dst.nodes[u].leaf_count = (uint16_t)src[u].leaves.size();
                dst.nodes[u].max_sub_lp = src[u].max_lp;
                for (const auto& a : src[u].arcs) dst.arcs.push_back(a);
                for (const auto& lf : src[u].leaves) dst.leaves.push_back(lf);
            }
        }
    }

    void extract_slot_candidates(
        int m, const PWordSlot& sl, const ModelBundle& mb, const std::vector<float>& uni_P,
        const JointBelief& E_K2P, const ExtNeuralPrior& ext_prior,
        int max_cands, std::vector<SlotCand>& out_cands) const
    {
        out_cands.clear();
        const int Lp = sl.len;
        const int s0 = sl.start;
        const float LP_KEEP = std::log(0.813f);

        // Precompute optimistic upper-bound score at j=0 across boundary gaps g >= g_head
        std::array<std::array<float, N_RUNES>, N_G> best_j0{};
        for (int gh = 0; gh < N_G; ++gh) {
            for (int r = 0; r < N_RUNES; ++r) {
                float mx = NEG_INF;
                for (int gb = gh; gb < N_G; ++gb) mx = std::max(mx, E_K2P[s0][gb][r]);
                best_j0[gh][r] = mx;
            }
        }

        struct SearchFrame {
            int node;
            float k_int_sc;
            float rank_sc;
            uint8_t p_surv[MAX_WORD_LEN];
            uint8_t g_int[MAX_WORD_LEN];
        };

        if (Lp <= MAX_WORD_LEN && by_plen[Lp].nodes.size() > 1) {
            const auto& lt = by_plen[Lp];
            const int S_BEAM = 380;
            std::vector<SearchFrame> cur_b, nxt_b;
            SearchFrame f0{}; f0.node = 0; f0.k_int_sc = 0.0f; f0.rank_sc = lt.nodes[0].max_sub_lp;
            cur_b.push_back(f0);

            for (int j = 0; j < Lp && !cur_b.empty(); ++j) {
                nxt_b.clear();
                for (const auto& fr : cur_b) {
                    const auto& nd = lt.nodes[fr.node];
                    for (uint16_t ai = 0; ai < nd.arc_count; ++ai) {
                        const auto& arc = lt.arcs[nd.arc_start + ai];
                        int g = arc.sym / N_RUNES;
                        uint8_t r = (uint8_t)(arc.sym % N_RUNES);
                        float e_sc = (j == 0) ? best_j0[g][r] : E_K2P[s0 + j][g][r];
                        if (e_sc <= -1e20f) continue;
                        SearchFrame nf = fr;
                        nf.node = arc.dst;
                        if (j > 0) nf.k_int_sc += e_sc;
                        nf.p_surv[j] = r;
                        nf.g_int[j] = (uint8_t)g;
                        nf.rank_sc = ((j == 0) ? e_sc : (fr.rank_sc - nd.max_sub_lp + e_sc)) + lt.nodes[arc.dst].max_sub_lp;
                        nxt_b.push_back(nf);
                    }
                }
                if ((int)nxt_b.size() > S_BEAM) {
                    std::nth_element(nxt_b.begin(), nxt_b.begin() + S_BEAM, nxt_b.end(),
                        [](const SearchFrame& a, const SearchFrame& b) { return a.rank_sc > b.rank_sc; });
                    nxt_b.resize(S_BEAM);
                }
                cur_b.swap(nxt_b);
            }

            for (const auto& fr : cur_b) {
                const auto& nd = lt.nodes[fr.node];
                for (uint16_t li = 0; li < nd.leaf_count; ++li) {
                    const auto& lf = lt.leaves[nd.leaf_start + li];
                    const auto& we = mb.words[lf.wid];
                    SlotCand sc{};
                    sc.wid = lf.wid;
                    sc.mask_bits = lf.mask_bits;
                    sc.orig_len = we.len;
                    sc.plen = (uint8_t)Lp;
                    sc.g_head = lf.g_head;
                    sc.g_tail = lf.g_tail;
                    std::memcpy(sc.p_surv, fr.p_surv, Lp);
                    std::memcpy(sc.g_int, fr.g_int, Lp);
                    sc.log_uni_p = uni_P[lf.wid] + (sl.is_period ? we.log_period_bonus : we.log_hyphen_bonus);
                    sc.log_del_prior = lf.log_del_prior;
                    sc.int_k_emit = fr.k_int_sc;
                    sc.ext_neural_lp = ext_prior.lookup(m, lf.wid, lf.mask_bits);
                    out_cands.push_back(sc);
                }
            }
        }

        // Character-7-gram OOV synthesized fallback candidate (protects proper nouns not in 185k lexicon)
        {
            SlotCand oov{};
            oov.wid = UINT32_MAX;
            oov.mask_bits = (Lp < 16) ? (uint16_t)((1u << Lp) - 1u) : 0xFFFFu;
            oov.orig_len = (uint8_t)Lp;
            oov.plen = (uint8_t)Lp;
            oov.g_head = 0; oov.g_tail = 0;
            uint32_t st_c = mb.char_p_fwd.root_ctx_child[SP_SYM];
            float char_lp = 0.0f, k_int = 0.0f;
            for (int j = 0; j < Lp; ++j) {
                float lpp[30]; uint32_t nsp[30];
                mb.char_p_fwd.expand(st_c, lpp, nsp);
                int best_r = 0, best_g = 0;
                float best_v = NEG_INF;
                for (int g = 0; g <= (j == 0 ? 1 : 1); ++g) {
                    float gp = (g == 0) ? 0.0f : -1.67f;
                    for (int r = 0; r < N_RUNES; ++r) {
                        float ek = (j == 0) ? best_j0[g][r] : E_K2P[s0 + j][g][r];
                        float v = lpp[r] + ek + gp;
                        if (v > best_v) { best_v = v; best_r = r; best_g = g; }
                    }
                }
                oov.p_surv[j] = (uint8_t)best_r;
                oov.g_int[j] = (uint8_t)best_g;
                if (j == 0) oov.g_head = (uint8_t)best_g;
                else k_int += E_K2P[s0 + j][best_g][best_r];
                char_lp += lpp[best_r];
                st_c = nsp[best_r];
            }
            uint32_t dummy_ns;
            char_lp += mb.char_p_fwd.step(st_c, SP_SYM, dummy_ns);
            oov.log_uni_p = char_lp - 3.10f;
            oov.log_del_prior = Lp * LP_KEEP;
            oov.int_k_emit = k_int;
            out_cands.push_back(oov);
        }

        // Rank & keep top max_cands with diversity cap (at most 2 masks per identical p_surv!)
        auto rank_val = [&](const SlotCand& c) {
            return c.log_uni_p + c.log_del_prior + c.int_k_emit + best_j0[c.g_head][c.p_surv[0]] + c.ext_neural_lp;
        };
        std::sort(out_cands.begin(), out_cands.end(), [&](const SlotCand& a, const SlotCand& b) {
            return rank_val(a) > rank_val(b);
        });
        std::vector<SlotCand> div_cands;
        div_cands.reserve(max_cands);
        for (const auto& c : out_cands) {
            int same_surv = 0;
            for (const auto& ex : div_cands) {
                if (std::memcmp(ex.p_surv, c.p_surv, Lp) == 0) same_surv++;
            }
            if (same_surv < 2) {
                div_cands.push_back(c);
                if ((int)div_cands.size() >= max_cands) break;
            }
        }
        out_cands.swap(div_cands);
    }
};

static inline void run_p_subseq_lattice_fb(
    const ModelBundle& mb, const PSubseqIndex& pidx,
    const FastBigramHash& bghash, const FastTrigramHash& tghash,
    const ParsedCipher& pc, const std::vector<float>& uni_P,
    const JointBelief& E_K2P, const ExtNeuralPrior& ext_prior,
    int max_slot_cands,
    JointBelief& out_E_P2K,
    std::vector<std::vector<SlotCand>>& out_slot_lattices,
    std::vector<uint8_t>& out_map_P)
{
    const int T = (int)pc.C.size(), M = (int)pc.slots.size();
    out_slot_lattices.assign(M, {});

    #pragma omp parallel for schedule(dynamic, 8)
    for (int m = 0; m < M; ++m) {
        pidx.extract_slot_candidates(m, pc.slots[m], mb, uni_P, E_K2P, ext_prior, max_slot_cands, out_slot_lattices[m]);
    }

    // Forward-Backward over slot word+mask candidates with marginalized vanished bridge words
    std::vector<std::vector<float>> alpha(M), beta(M);
    std::vector<uint32_t> best_prev_top1(M, UINT32_MAX);

    for (int m = 0; m < M; ++m) {
        const auto& cands = out_slot_lattices[m];
        const auto& sl = pc.slots[m];
        int nc = (int)cands.size();
        alpha[m].assign(nc, NEG_INF);
        beta[m].assign(nc, 0.0f);

        if (m == 0) {
            float amx = NEG_INF;
            for (int ci = 0; ci < nc; ++ci) {
                const auto& c = cands[ci];
                float ss_bon = (c.wid < mb.words.size()) ? (mb.words[c.wid].log_sent_start - mb.words[c.wid].log_uni) : 0.0f;
                int g0 = std::min(G_MAX, (int)c.g_head);
                alpha[0][ci] = c.log_uni_p + ss_bon + c.log_del_prior + c.int_k_emit + E_K2P[0][g0][c.p_surv[0]] + c.ext_neural_lp;
                amx = std::max(amx, alpha[0][ci]);
            }
            for (float& v : alpha[0]) v -= amx;
        } else {
            const auto& pcands = out_slot_lattices[m - 1];
            const bool prev_per = pc.slots[m - 1].is_period;
            int npc = (int)pcands.size();
            uint32_t p2_wid = (m >= 2 && !pc.slots[m - 2].is_period) ? best_prev_top1[m - 2] : UINT32_MAX;
            float amx = NEG_INF;

            for (int ci = 0; ci < nc; ++ci) {
                const auto& c = cands[ci];
                float self_base = c.log_uni_p + c.log_del_prior + c.int_k_emit + c.ext_neural_lp;
                float ss_bon = (sl.is_sent_start && c.wid < mb.words.size())
                               ? (mb.words[c.wid].log_sent_start - mb.words[c.wid].log_uni) : 0.0f;
                float acc = NEG_INF;

                for (int pi = 0; pi < npc; ++pi) {
                    float ap = alpha[m - 1][pi];
                    if (ap < -14.5f) continue;
                    const auto& pc_prev = pcands[pi];

                    for (const auto& br : pidx.bridges) {
                        int gb = (int)pc_prev.g_tail + (int)br.blen + (int)c.g_head;
                        if (gb > G_MAX) continue;
                        float ek0 = E_K2P[sl.start][gb][c.p_surv[0]];
                        if (ek0 <= -1e20f) continue;

                        float lm_tr = 0.0f;
                        if (br.blen == 0) {
                            if (prev_per) lm_tr = ss_bon;
                            else lm_tr = word_lm_delta(mb, bghash, tghash, p2_wid, pc_prev.wid, c.wid);
                        } else {
                            float b1 = prev_per
                                       ? (mb.words[br.wid].log_sent_start - mb.words[br.wid].log_uni)
                                       : word_lm_delta(mb, bghash, tghash, p2_wid, pc_prev.wid, br.wid);
                            float b2 = word_lm_delta(mb, bghash, tghash, prev_per ? UINT32_MAX : pc_prev.wid, br.wid, c.wid);
                            lm_tr = br.log_del_uni + b1 + b2 + ext_prior.lookup_bridge(m, br.wid);
                        }
                        acc = logaddexp(acc, ap + lm_tr + ek0);
                    }
                }
                alpha[m][ci] = acc + self_base;
                amx = std::max(amx, alpha[m][ci]);
            }
            if (amx > -1e20f) for (float& v : alpha[m]) v -= amx;
        }

        int best_ci = 0;
        for (int ci = 1; ci < nc; ++ci) if (alpha[m][ci] > alpha[m][best_ci]) best_ci = ci;
        best_prev_top1[m] = cands[best_ci].wid;
    }

    // Backward pass + exact joint (g, p) posterior accumulation
    JointBelief Post_P(T);
    for (int t = 0; t < T; ++t)
        for (int g = 0; g < N_G; ++g) Post_P[t][g].fill(NEG_INF);

    for (int m = M - 1; m >= 1; --m) {
        const auto& cands = out_slot_lattices[m];
        const auto& pcands = out_slot_lattices[m - 1];
        const auto& sl = pc.slots[m];
        const bool prev_per = pc.slots[m - 1].is_period;
        int nc = (int)cands.size(), npc = (int)pcands.size();
        uint32_t p2_wid = (m >= 2 && !pc.slots[m - 2].is_period) ? best_prev_top1[m - 2] : UINT32_MAX;

        float bmx = NEG_INF;
        for (int pi = 0; pi < npc; ++pi) beta[m - 1][pi] = NEG_INF;

        for (int ci = 0; ci < nc; ++ci) {
            const auto& c = cands[ci];
            float bc = beta[m][ci];
            float self_base = c.log_uni_p + c.log_del_prior + c.int_k_emit + c.ext_neural_lp + bc;
            float ss_bon = (sl.is_sent_start && c.wid < mb.words.size())
                           ? (mb.words[c.wid].log_sent_start - mb.words[c.wid].log_uni) : 0.0f;

            float best_br_sc = NEG_INF;
            uint32_t best_bwid = UINT32_MAX;
            uint8_t best_blen = 0;

            for (int pi = 0; pi < npc; ++pi) {
                float ap = alpha[m - 1][pi];
                const auto& pc_prev = pcands[pi];
                for (const auto& br : pidx.bridges) {
                    int gb = (int)pc_prev.g_tail + (int)br.blen + (int)c.g_head;
                    if (gb > G_MAX) continue;
                    float ek0 = E_K2P[sl.start][gb][c.p_surv[0]];
                    if (ek0 <= -1e20f) continue;

                    float lm_tr = 0.0f;
                    if (br.blen == 0) {
                        lm_tr = prev_per ? ss_bon : word_lm_delta(mb, bghash, tghash, p2_wid, pc_prev.wid, c.wid);
                    } else {
                        float b1 = prev_per
                                   ? (mb.words[br.wid].log_sent_start - mb.words[br.wid].log_uni)
                                   : word_lm_delta(mb, bghash, tghash, p2_wid, pc_prev.wid, br.wid);
                        float b2 = word_lm_delta(mb, bghash, tghash, prev_per ? UINT32_MAX : pc_prev.wid, br.wid, c.wid);
                        lm_tr = br.log_del_uni + b1 + b2 + ext_prior.lookup_bridge(m, br.wid);
                    }
                    float edge_w = lm_tr + ek0 + self_base;
                    if (ap > -14.5f) {
                        float full_mass = ap + edge_w;
                        Post_P[sl.start][gb][c.p_surv[0]] = logaddexp(Post_P[sl.start][gb][c.p_surv[0]], full_mass);
                        if (full_mass > best_br_sc) {
                            best_br_sc = full_mass;
                            best_bwid = br.wid;
                            best_blen = br.blen;
                        }
                    }
                    beta[m - 1][pi] = logaddexp(beta[m - 1][pi], edge_w);
                }
            }
            out_slot_lattices[m][ci].best_bridge_wid = best_bwid;
            out_slot_lattices[m][ci].best_bridge_len = best_blen;
        }
        for (int pi = 0; pi < npc; ++pi) bmx = std::max(bmx, beta[m - 1][pi]);
        if (bmx > -1e20f) for (float& v : beta[m - 1]) if (v > -1e20f) v -= bmx;
    }

    // Slot 0 boundary (t=0) and internal positions (j >= 1) + slot candidate posteriors
    out_map_P.assign(T, 0);
    for (int m = 0; m < M; ++m) {
        auto& cands = out_slot_lattices[m];
        const auto& sl = pc.slots[m];
        int nc = (int)cands.size();
        float Z_m = NEG_INF;
        std::vector<float> tot_c(nc, NEG_INF);
        for (int ci = 0; ci < nc; ++ci) {
            tot_c[ci] = alpha[m][ci] + beta[m][ci];
            Z_m = logaddexp(Z_m, tot_c[ci]);
        }
        for (int ci = 0; ci < nc; ++ci) {
            float lp = tot_c[ci] - Z_m;
            cands[ci].post_prob = (lp > -20.0f) ? std::exp(lp) : 0.0f;
            if (m == 0) {
                int g0 = std::min(G_MAX, (int)cands[ci].g_head);
                Post_P[0][g0][cands[ci].p_surv[0]] = logaddexp(Post_P[0][g0][cands[ci].p_surv[0]], tot_c[ci]);
            }
            for (int j = 1; j < sl.len; ++j) {
                int g_j = std::min(G_MAX, (int)cands[ci].g_int[j]);
                Post_P[sl.start + j][g_j][cands[ci].p_surv[j]] =
                    logaddexp(Post_P[sl.start + j][g_j][cands[ci].p_surv[j]], tot_c[ci]);
            }
        }
        std::sort(cands.begin(), cands.end(), [](const SlotCand& a, const SlotCand& b) {
            return a.post_prob > b.post_prob;
        });
        for (int j = 0; j < sl.len; ++j) out_map_P[sl.start + j] = cands[0].p_surv[j];
    }

    // Compute pure extrinsic E_P2K[t][g][p] = Post_P[t][g][p] - E_K2P[t][g][p]
    out_E_P2K.assign(T, {});
    for (int t = 0; t < T; ++t) {
        float mx = NEG_INF;
        for (int g = 0; g < N_G; ++g) {
            for (int p = 0; p < N_RUNES; ++p) {
                float post = Post_P[t][g][p];
                float in_e = E_K2P[t][g][p];
                float ext = (post > -1e20f && in_e > -1e20f) ? (post - in_e) : -18.0f;
                out_E_P2K[t][g][p] = ext;
                mx = std::max(mx, ext);
            }
        }
        if (mx <= -1e20f) mx = 0.0f;
        for (int g = 0; g < N_G; ++g)
            for (int p = 0; p < N_RUNES; ++p)
                out_E_P2K[t][g][p] = std::max(out_E_P2K[t][g][p] - mx, -16.0f);
    }
}
