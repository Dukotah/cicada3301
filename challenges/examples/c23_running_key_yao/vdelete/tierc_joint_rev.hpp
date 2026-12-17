#pragma once
// C23 Tier-C (V-DELETE): Exact Right-to-Left Reverse Joint Subsequence WFST (PSubseqTriesRev x KWfstTriesRev)
#include "tierc_joint_fwd.hpp"

struct TopKArcsRev {
    struct KArc { uint8_t r; int32_t nxt; float z; };
    struct NodeTop { uint8_t cnt = 0; KArc a[8]{}; };
    std::vector<NodeTop> sub[N_RTAIL];

    void build(const KWfstTriesRev& ktr) {
        for (int rtc = 0; rtc < N_RTAIL; ++rtc) {
            const auto& st = ktr.sub[rtc];
            sub[rtc].resize(st.nodes.size());
            for (size_t u = 0; u < st.nodes.size(); ++u) {
                uint32_t m = st.nodes[u].child_mask;
                KArc buf[N_RUNES];
                int n = 0;
                while (m) {
                    int r = ctz32(m); m &= (m - 1);
                    int c = st.nodes[u].child[r];
                    buf[n++] = KArc{(uint8_t)r, c, st.nodes[c].Z};
                }
                int keep = std::min(n, 8);
                if (n > keep) {
                    std::partial_sort(buf, buf + keep, buf + n, [](const KArc& x, const KArc& y) { return x.z > y.z; });
                }
                sub[rtc][u].cnt = (uint8_t)keep;
                for (int i = 0; i < keep; ++i) sub[rtc][u].a[i] = buf[i];
            }
        }
    }
};

struct PSubseqTriesRev {
    static constexpr int MAX_JG = 3;
    static constexpr int N_JSYM = (MAX_JG + 1) * N_RUNES;

    struct LeafTerm {
        uint32_t wid;
        uint16_t mask_bits;
        uint8_t g_head; // remaining deleted runes at word start (left edge)
        uint8_t g_tail; // deleted runes at word end (right edge, first arc in reverse)
        float log_w;
    };
    struct Arc { uint8_t sym; int32_t dst; };
    struct Node {
        uint32_t arc_start = 0;
        uint16_t arc_count = 0;
        uint32_t term_start = 0, term_count = 0;
        float Z = NEG_INF;
    };
    struct LenTrie {
        std::vector<Node> nodes;
        std::vector<Arc> arcs;
        std::vector<LeafTerm> terms;
    };

    LenTrie by_plen[MAX_WORD_LEN + 1];

    static float compute_Z(LenTrie& lt, int u) {
        float z = NEG_INF;
        for (uint32_t ti = 0; ti < lt.nodes[u].term_count; ++ti)
            z = logaddexp(z, lt.terms[lt.nodes[u].term_start + ti].log_w);
        for (uint16_t ai = 0; ai < lt.nodes[u].arc_count; ++ai) {
            int c = lt.arcs[lt.nodes[u].arc_start + ai].dst;
            z = logaddexp(z, compute_Z(lt, c));
        }
        lt.nodes[u].Z = z;
        return z;
    }

    void build(const ModelBundle& mb, const std::vector<float>& uni_P, uint32_t max_vocab = 100000) {
        const float LP_KEEP = std::log(0.813f), LP_DEL = std::log(0.187f);
        const uint32_t NW = std::min((uint32_t)mb.words.size(), max_vocab);
        struct TmpNode { std::vector<Arc> arcs; std::vector<LeafTerm> terms; };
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
            const WordEntry& we = mb.words[wid];
            if (we.len < 1 || we.len > 16) continue;
            float lu = uni_P[wid];
            if (lu <= -1e20f) continue;

            int max_d = 0;
            if (wid < 14000 && we.len <= 12) max_d = 3;
            else if (wid < 45000 && we.len <= 13) max_d = 2;
            else if (wid < 95000 && we.len <= 15) max_d = 1;
            max_d = std::min(max_d, (int)we.len - 1);

            auto dfs_rev = [&](auto& self, int pos, int cur_gap, int plen, int dels_left, uint16_t mask, uint8_t gt) -> void {
                if (pos < 0) {
                    if (plen >= 1 && plen <= MAX_WORD_LEN && cur_gap <= MAX_JG) {
                        int n_del = we.len - plen;
                        float lw = lu + n_del * LP_DEL + plen * LP_KEEP;
                        auto& tn = tmp[plen];
                        int u = 0;
                        for (int j = 0; j < plen; ++j) u = find_or_add(tn, u, path_syms[j]);
                        auto& tv = tn[u].terms;
                        for (auto& ex : tv) {
                            if (ex.wid == wid && ex.g_head == (uint8_t)cur_gap) {
                                if (lw > ex.log_w) { ex.log_w = lw; ex.mask_bits = mask; ex.g_tail = gt; }
                                return;
                            }
                        }
                        if (tv.size() < 7) tv.push_back(LeafTerm{wid, mask, (uint8_t)cur_gap, gt, lw});
                    }
                    return;
                }
                if (cur_gap <= MAX_JG) {
                    uint8_t ngt = (plen == 0) ? (uint8_t)cur_gap : gt;
                    path_syms[plen] = (uint8_t)(cur_gap * N_RUNES + we.runes[pos]);
                    self(self, pos - 1, 0, plen + 1, dels_left, (uint16_t)(mask | (1u << pos)), ngt);
                }
                if (dels_left > 0 && cur_gap + 1 <= MAX_JG) {
                    self(self, pos - 1, cur_gap + 1, plen, dels_left - 1, mask, gt);
                }
            };
            dfs_rev(dfs_rev, (int)we.len - 1, 0, 0, max_d, 0, 0);
        }

        for (int L = 1; L <= MAX_WORD_LEN; ++L) {
            auto& lt = by_plen[L];
            const auto& tn = tmp[L];
            lt.nodes.assign(tn.size(), Node{});
            lt.arcs.clear();
            lt.terms.clear();
            for (size_t u = 0; u < tn.size(); ++u) {
                lt.nodes[u].arc_start = (uint32_t)lt.arcs.size();
                lt.nodes[u].arc_count = (uint16_t)tn[u].arcs.size();
                for (const auto& a : tn[u].arcs) lt.arcs.push_back(a);
                lt.nodes[u].term_start = (uint32_t)lt.terms.size();
                lt.nodes[u].term_count = (uint32_t)tn[u].terms.size();
                for (const auto& tm : tn[u].terms) lt.terms.push_back(tm);
            }
            if (lt.nodes.size() > 1) compute_Z(lt, 0);
            else lt.nodes[0].Z = -12.0f;
        }
    }
};

static inline FwdSubseqOut run_joint_subseq_wfst_rev(
    const ModelBundle& mb,
    const PSubseqTriesRev& ptries_rev,
    const KWfstTriesRev& ktries_rev,
    const TopKArcsRev& topk_rev,
    const std::vector<BridgeOption>& bridges,
    const FastBigramHash& bghash,
    const FastTrigramHash& tghash,
    const ParsedCipher& pc,
    const std::vector<std::array<float, N_RUNES>>& L_guide,
    const ExtNeuralPrior& ext_prior,
    int beam_w,
    float w_guide,
    float hole_comp = 1.05f)
{
    const int T = (int)pc.C.size(), M = (int)pc.slots.size();
    const float WK_WORD = 0.78f, WK_CHAR = 0.22f;

    std::vector<int> slot_of_t(T, 0), rev_pos_in_slot(T, 0);
    for (int m = 0; m < M; ++m) {
        int Lp = pc.slots[m].len;
        for (int j = 0; j < Lp; ++j) {
            slot_of_t[pc.slots[m].start + j] = m;
            rev_pos_in_slot[pc.slots[m].start + j] = (Lp - 1 - j);
        }
    }

    auto emit_k_rev_eps = [&](const KStreamState& bks, float bsc, int nsub, uint32_t cwid, uint32_t old_r1, uint8_t mf,
                              std::vector<std::pair<KStreamState, float>>& out_ks) {
        KStreamState s1 = bks;
        s1.k_sub = (uint8_t)nsub; s1.k_node = 0; s1.prev2_k_wid = old_r1; s1.prev_k_wid = cwid; s1.forbid_tc = mf;
        out_ks.emplace_back(s1, bsc);
        if (nsub == 0) {
            const auto& rn = ktries_rev.sub[0].nodes[0];
            for (uint32_t ti = 0; ti < rn.term_count; ++ti) {
                const auto& tw = ktries_rev.sub[0].terms[rn.term_start + ti];
                if (tw.next_tc == 0) continue;
                float bg = rev_word_lm_delta(mb, bghash, tghash, tw.wid, cwid, old_r1);
                KStreamState se = s1;
                se.k_sub = tw.next_tc; se.prev2_k_wid = cwid; se.prev_k_wid = tw.wid;
                se.forbid_tc = (uint8_t)(tw.fuse_mask & 0x80u);
                out_ks.emplace_back(se, bsc + WK_WORD * (tw.log_uni + bg));
            }
        }
    };

    auto adv_k_rev_one = [&](const KStreamState& ks, float sc_in, uint8_t r_raw, int t_pos,
                             std::vector<std::pair<KStreamState, float>>& out) {
        uint32_t nck;
        float clp = mb.char_k_rev.step(ks.st_k_char, r_raw, nck);
        float c_add = WK_CHAR * clp;
        bool near_edge = (t_pos < 8 || t_pos >= T - 8);

        auto step_sub = [&](int sid, int nid, uint32_t r1_w, uint32_t r2_w, uint8_t forb, float bs) {
            const auto& st = ktries_rev.sub[sid];
            int nxt = st.nodes[nid].child[r_raw];
            if (nxt < 0) return;
            const auto& nnd = st.nodes[nxt];
            float sn = bs + WK_WORD * (nnd.Z - st.nodes[nid].Z) + c_add;
            if (nnd.child_mask != 0) out.emplace_back(KStreamState{nxt, r1_w, r2_w, nck, (uint8_t)sid, forb}, sn);
            for (uint32_t ti = 0; ti < nnd.term_count; ++ti) {
                const auto& tw = st.terms[nnd.term_start + ti];
                uint8_t rfm = (uint8_t)(tw.fuse_mask & 0x7Fu);
                uint8_t sp_mf = (uint8_t)(tw.fuse_mask & 0x80u);
                if ((forb & 0x80u) && sid == 0) continue;
                uint8_t f_rtc = (uint8_t)(forb & 0x7Fu);
                if (f_rtc > 0 && sid == 0 && (rfm & (1 << f_rtc))) continue;
                float comp = WK_WORD * ((tw.log_uni - nnd.Z + st.nodes[0].Z) + rev_word_lm_delta(mb, bghash, tghash, tw.wid, r1_w, r2_w));
                emit_k_rev_eps(KStreamState{0, tw.wid, r1_w, nck, 0, sp_mf}, sn + comp, tw.next_tc, tw.wid, r1_w, sp_mf, out);
            }
        };

        if (ks.k_sub == 0) {
            step_sub(0, ks.k_node, ks.prev_k_wid, ks.prev2_k_wid, ks.forbid_tc, sc_in);
            if (ks.k_node == 0 && !(ks.forbid_tc & 0x80u)) {
                float so = sc_in + (near_edge ? -0.25f : -2.45f) + clp;
                out.emplace_back(KStreamState{0, UINT32_MAX, ks.prev_k_wid, nck, 7, 0}, so);
                emit_k_rev_eps(KStreamState{0, UINT32_MAX, ks.prev_k_wid, nck, 0, 0}, so - 0.15f, 0, UINT32_MAX, ks.prev_k_wid, 0, out);
            }
        } else if (ks.k_sub >= 1 && ks.k_sub < N_RTAIL) {
            int rtc = ks.k_sub;
            if (ks.k_node > 0) step_sub(rtc, ks.k_node, ks.prev_k_wid, ks.prev2_k_wid, 0, sc_in);
            else {
                step_sub(rtc, 0, ks.prev_k_wid, ks.prev2_k_wid, 0, sc_in);
                if (!(ks.forbid_tc & 0x80u) && r_raw == RTAIL_TO_RUNE[rtc]) {
                    float sf = sc_in + c_add;
                    out.emplace_back(KStreamState{0, ks.prev_k_wid, ks.prev2_k_wid, nck, 0, (uint8_t)rtc}, sf);
                    const auto& rn = ktries_rev.sub[0].nodes[0];
                    for (uint32_t ti = 0; ti < rn.term_count; ++ti) {
                        const auto& tw = ktries_rev.sub[0].terms[rn.term_start + ti];
                        uint8_t rfm = (uint8_t)(tw.fuse_mask & 0x7Fu);
                        uint8_t sp_mf = (uint8_t)(tw.fuse_mask & 0x80u);
                        if (tw.next_tc == 0 || (rfm & (1 << rtc))) continue;
                        float bg = rev_word_lm_delta(mb, bghash, tghash, tw.wid, ks.prev_k_wid, ks.prev2_k_wid);
                        out.emplace_back(KStreamState{0, tw.wid, ks.prev_k_wid, nck, tw.next_tc, sp_mf}, sf + WK_WORD * (tw.log_uni + bg));
                    }
                }
            }
        } else {
            float so = sc_in + (near_edge ? -0.05f : -0.20f) + clp;
            out.emplace_back(KStreamState{0, UINT32_MAX, ks.prev2_k_wid, nck, 7, 0}, so);
            emit_k_rev_eps(KStreamState{0, UINT32_MAX, ks.prev2_k_wid, nck, 0, 0}, so, 0, UINT32_MAX, ks.prev2_k_wid, 0, out);
        }
    };

    std::vector<std::pair<KStreamState, float>> k_holes[5], h_nxt, k_mid, k_out;
    int built_k_holes = 0;
    auto reset_k_hole_cache = [&](const KStreamState& ks0) {
        k_holes[0].clear();
        k_holes[0].emplace_back(ks0, 0.0f);
        built_k_holes = 0;
    };
    auto ensure_k_holes = [&](int target_d, int t_pos) {
        while (built_k_holes < target_d) {
            int d = built_k_holes;
            h_nxt.clear();
            int n_expand = (d == 0) ? 5 : 3;
            for (const auto& kv : k_holes[d]) {
                const KStreamState& ks = kv.first;
                float sc = kv.second + hole_comp;
                if (ks.k_sub < N_RTAIL) {
                    const auto& nt = topk_rev.sub[ks.k_sub][ks.k_node];
                    int lim = std::min((int)nt.cnt, n_expand);
                    for (int i = 0; i < lim; ++i) adv_k_rev_one(ks, sc, nt.a[i].r, t_pos, h_nxt);
                    if (ks.k_sub >= 1 && ks.k_node == 0 && !(ks.forbid_tc & 0x80u))
                        adv_k_rev_one(ks, sc, RTAIL_TO_RUNE[ks.k_sub], t_pos, h_nxt);
                } else {
                    float lpk[30]; uint32_t nsk[30];
                    mb.char_k_rev.expand(ks.st_k_char, lpk, nsk);
                    int best_r = 0;
                    for (int r = 1; r < N_RUNES; ++r) if (lpk[r] > lpk[best_r]) best_r = r;
                    adv_k_rev_one(ks, sc, (uint8_t)best_r, t_pos, h_nxt);
                }
            }
            if ((int)h_nxt.size() > 5) {
                std::nth_element(h_nxt.begin(), h_nxt.begin() + 5, h_nxt.end(),
                    [](const auto& a, const auto& b) { return a.second > b.second; });
                h_nxt.resize(5);
            }
            k_holes[d + 1] = h_nxt;
            built_k_holes = d + 1;
        }
    };

    auto step_k_rev_holes_and_match = [&](const KStreamState& ks_in, float base_sc, int D_holes, int hi_rank,
                                          uint8_t ct, uint8_t c_right, bool has_right, uint8_t p_here, uint8_t p_right, int t_pos,
                                          std::vector<std::pair<KStreamState, float>>& dst) {
        dst.clear();
        uint8_t k_acc = (ct + N_RUNES - p_here) % N_RUNES;
        if (D_holes == 0) {
            if (has_right && ct == c_right) return;
            adv_k_rev_one(ks_in, base_sc, k_acc, t_pos, dst);
            if (has_right) {
                uint8_t k_bad = (ct + N_RUNES - p_right) % N_RUNES;
                k_mid.clear();
                adv_k_rev_one(ks_in, base_sc, k_bad, t_pos, k_mid);
                for (const auto& m : k_mid) adv_k_rev_one(m.first, m.second, k_acc, t_pos, dst);
            }
            return;
        }
        int d_lim = std::min(D_holes, 3);
        bool allow_clash_plus = (hi_rank < 320 && d_lim <= 2);
        ensure_k_holes(allow_clash_plus ? (d_lim + 1) : d_lim, t_pos);
        for (const auto& kv : k_holes[d_lim])
            adv_k_rev_one(kv.first, base_sc + kv.second, k_acc, t_pos, dst);
        if (allow_clash_plus) {
            float skip_adj = base_sc - hole_comp - 1.85f;
            for (const auto& kv : k_holes[d_lim + 1])
                adv_k_rev_one(kv.first, skip_adj + kv.second, k_acc, t_pos, dst);
        }
    };

    struct RevHyp {
        int32_t p_node;
        uint32_t right1_wid, right2_wid;
        KStreamState ks;
        float score;
        uint8_t right_g_head;
        uint8_t right_p;
    };

    std::vector<RevHyp> beam;
    beam.push_back(RevHyp{0, UINT32_MAX, UINT32_MAX, KStreamState{0, UINT32_MAX, UINT32_MAX, 0u, 0, 0}, 0.0f, 0, 0});

    std::vector<std::vector<uint16_t>> back_par(T);
    std::vector<std::vector<uint8_t>> back_p(T);
    std::vector<std::vector<uint32_t>> back_wid(T);
    std::vector<std::vector<uint16_t>> back_mask(T);

    uint32_t hcap = 1;
    while ((int)hcap < beam_w * 64) hcap <<= 1;
    const uint32_t hmask = hcap - 1;
    std::vector<uint64_t> h_key(hcap, UINT64_MAX);
    std::vector<uint32_t> h_idx(hcap, 0), touched;
    struct Cand { RevHyp h; int32_t par; uint8_t p; uint32_t wid; uint16_t mask; };
    std::vector<Cand> cands;
    cands.reserve(beam_w * 16);

    float step_best = NEG_INF;
    auto push_c = [&](const RevHyp& nh, int32_t par, uint8_t p, uint32_t wid, uint16_t mask) {
        if (nh.score < step_best - 13.0f) return;
        if (touched.size() * 2 >= hcap && nh.score < step_best - 5.5f) return;
        if (nh.score > step_best) step_best = nh.score;
        uint64_t key = ((uint64_t)(uint32_t)(nh.p_node + 2) * 1315423911ULL)
                     ^ ((uint64_t)(nh.right1_wid + 2) * 2654435761ULL)
                     ^ ((uint64_t)(uint32_t)(nh.ks.k_node + 2) * 11400714819323198485ULL)
                     ^ ((uint64_t)(nh.ks.prev_k_wid + 2) * 7046029254386353131ULL)
                     ^ ((uint64_t)nh.ks.k_sub << 48) ^ ((uint64_t)nh.right_g_head << 56);
        if (key == UINT64_MAX) key = 777ULL;
        uint32_t h = (uint32_t)((key * 11400714819323198485ULL) >> 32) & hmask;
        while (true) {
            if (h_key[h] == key) {
                uint32_t idx = h_idx[h];
                if (nh.score > cands[idx].h.score) cands[idx] = Cand{nh, par, p, wid, mask};
                return;
            }
            if (h_key[h] == UINT64_MAX) {
                if (touched.size() + 64 >= hcap) return;
                uint32_t idx = (uint32_t)cands.size();
                h_key[h] = key; h_idx[h] = idx; touched.push_back(h);
                cands.push_back(Cand{nh, par, p, wid, mask});
                return;
            }
            h = (h + 1) & hmask;
        }
    };

    FwdSubseqOut out;
    out.post_p.assign(T, {});
    for (int t = 0; t < T; ++t) out.post_p[t].fill(-8.5f);

    std::vector<int> ord;
    for (int s = 0; s < T; ++s) {
        const int t = T - 1 - s;
        const int m = slot_of_t[t], jr = rev_pos_in_slot[t];
        const auto& sl = pc.slots[m];
        const int Lp = sl.len;
        const bool is_leftmost = (jr == Lp - 1);
        const uint8_t ct = pc.C[t], c_right = (t + 1 < T) ? pc.C[t + 1] : 255;
        const bool has_right = (s >= 1);

        step_best = NEG_INF; cands.clear();
        for (uint32_t h : touched) h_key[h] = UINT64_MAX;
        touched.clear();

        const bool has_trie = (Lp <= MAX_WORD_LEN && ptries_rev.by_plen[Lp].nodes.size() > 1);
        const auto* lt = has_trie ? &ptries_rev.by_plen[Lp] : nullptr;

        const int max_hi = (jr == 0) ? std::min((int)beam.size(), 704) : (int)beam.size();
        const float guide_cut = (jr == 0) ? -7.8f : -9.8f;
        for (int hi = 0; hi < max_hi; ++hi) {
            const RevHyp& h = beam[hi];
            if (h.score < (jr == 0 ? -9.5f : -11.5f)) break;
            reset_k_hole_cache(h.ks);

            if (lt && h.p_node >= 0) {
                const auto& pnd = lt->nodes[h.p_node];
                for (uint16_t ai = 0; ai < pnd.arc_count; ++ai) {
                    const auto& parc = lt->arcs[pnd.arc_start + ai];
                    uint8_t sym = parc.sym;
                    int g_here = sym / N_RUNES;
                    if (g_here >= 2 && hi >= 256) continue;
                    uint8_t p = (uint8_t)(sym % N_RUNES);
                    if (L_guide[t][p] < guide_cut) continue;

                    int pnxt = parc.dst;
                    const auto& cnd = lt->nodes[pnxt];
                    float p_push = (jr == 0) ? cnd.Z : (cnd.Z - pnd.Z);
                    float g_bon = w_guide * L_guide[t][p];

                    int n_br = (jr == 0 && has_right && !sl.is_period && (hi < 128 || (has_right && ct == c_right))) ? std::min((int)bridges.size(), 4) : 1;
                    for (int bi = 0; bi < n_br; ++bi) {
                        const auto& br = bridges[bi];
                        int D_holes = (!has_right) ? 0 : ((jr == 0) ? (h.right_g_head + br.blen + g_here) : g_here);
                        if (has_right && ct == c_right && D_holes == 0) continue;
                        if (D_holes > 3 || (D_holes >= 2 && hi >= 320 && !(has_right && ct == c_right))) continue;

                        float br_sc = 0.0f;
                        uint32_t eff_r1 = sl.is_period ? UINT32_MAX : h.right1_wid;
                        uint32_t eff_r2 = sl.is_period ? UINT32_MAX : h.right2_wid;
                        if (br.blen > 0) {
                            float b_bg = (eff_r1 != UINT32_MAX) ? rev_word_lm_delta(mb, bghash, tghash, br.wid, eff_r1, eff_r2) : 0.0f;
                            br_sc = br.log_del_uni + b_bg;
                            if (br_sc < -6.4f && !(has_right && ct == c_right && (h.right_g_head + g_here == 0))) continue;
                            eff_r2 = eff_r1;
                            eff_r1 = br.wid;
                        }

                        step_k_rev_holes_and_match(h.ks, h.score + p_push + g_bon + br_sc, D_holes, hi, ct, c_right, has_right, p, h.right_p, t, k_out);
                        if (k_out.empty()) continue;

                        if (!is_leftmost) {
                            if (cnd.arc_count == 0) continue;
                            for (const auto& kv : k_out) {
                                push_c(RevHyp{pnxt, eff_r1, eff_r2, kv.first, kv.second, h.right_g_head, p}, hi, p, UINT32_MAX, 0);
                            }
                        } else {
                            for (uint32_t ti = 0; ti < cnd.term_count; ++ti) {
                                const auto& tm = lt->terms[cnd.term_start + ti];
                                const WordEntry& we = mb.words[tm.wid];
                                float comp = (tm.log_w - cnd.Z) + ext_prior.lookup(m, tm.wid, tm.mask_bits);
                                if (eff_r1 != UINT32_MAX) comp += rev_word_lm_delta(mb, bghash, tghash, tm.wid, eff_r1, eff_r2);
                                if (m == 0 || sl.is_sent_start) comp += (we.log_sent_start - we.log_uni);
                                comp += (sl.is_period ? we.log_period_bonus : we.log_hyphen_bonus);
                                uint32_t nr2 = sl.is_sent_start ? UINT32_MAX : eff_r1;
                                uint32_t nr1 = sl.is_sent_start ? UINT32_MAX : tm.wid;
                                for (const auto& kv : k_out) {
                                    push_c(RevHyp{0, nr1, nr2, kv.first, kv.second + comp, tm.g_head, p}, hi, p, tm.wid, tm.mask_bits);
                                }
                            }
                        }
                    }
                }
            }

            if ((jr == 0 && h.p_node == 0) || (jr > 0 && h.p_node == -1)) {
                for (int p = 0; p < N_RUNES; ++p) {
                    if (L_guide[t][p] < -3.5f) continue;
                    int D_holes = (has_right && ct == c_right) ? 1 : ((jr == 0 && has_right) ? h.right_g_head : 0);
                    step_k_rev_holes_and_match(h.ks, h.score - 3.70f + (w_guide + 0.15f) * L_guide[t][p], D_holes, hi, ct, c_right, has_right, (uint8_t)p, h.right_p, t, k_out);
                    for (const auto& kv : k_out) {
                        if (is_leftmost) {
                            uint32_t nr2 = sl.is_sent_start ? UINT32_MAX : (sl.is_period ? UINT32_MAX : h.right1_wid);
                            push_c(RevHyp{0, UINT32_MAX, nr2, kv.first, kv.second - 2.4f, 0, (uint8_t)p}, hi, (uint8_t)p, UINT32_MAX, 0);
                        } else {
                            push_c(RevHyp{-1, h.right1_wid, h.right2_wid, kv.first, kv.second, h.right_g_head, (uint8_t)p}, hi, (uint8_t)p, UINT32_MAX, 0);
                        }
                    }
                }
            }
        }

        if (cands.empty() && !beam.empty()) {
            const RevHyp& h0 = beam[0];
            int bp = 0;
            for (int r = 1; r < N_RUNES; ++r) if (L_guide[t][r] > L_guide[t][bp]) bp = r;
            reset_k_hole_cache(h0.ks);
            step_k_rev_holes_and_match(h0.ks, h0.score - 6.0f, (has_right && ct == c_right) ? 1 : 0, 0, ct, c_right, has_right, (uint8_t)bp, h0.right_p, t, k_out);
            KStreamState fb_ks = k_out.empty() ? KStreamState{0, UINT32_MAX, h0.ks.prev_k_wid, 0u, 0, 0} : k_out[0].first;
            cands.push_back(Cand{RevHyp{is_leftmost ? 0 : -1, is_leftmost ? UINT32_MAX : h0.right1_wid, h0.right2_wid, fb_ks, -6.0f, 0, (uint8_t)bp}, 0, (uint8_t)bp, UINT32_MAX, 0});
        }
        int nc = (int)cands.size(), keep = std::min(nc, beam_w);
        ord.resize(nc);
        for (int i = 0; i < nc; ++i) ord[i] = i;
        if (nc > beam_w)
            std::nth_element(ord.begin(), ord.begin() + beam_w, ord.end(), [&](int a, int b) { return cands[a].h.score > cands[b].h.score; });
        std::sort(ord.begin(), ord.begin() + keep, [&](int a, int b) { return cands[a].h.score > cands[b].h.score; });
        float bmx = (keep > 0) ? cands[ord[0]].h.score : 0.0f;

        std::array<float, N_RUNES> pm{}; pm.fill(NEG_INF);
        beam.resize(keep); back_par[s].resize(keep); back_p[s].resize(keep); back_wid[s].resize(keep); back_mask[s].resize(keep);
        for (int i = 0; i < keep; ++i) {
            const auto& c = cands[ord[i]];
            beam[i] = c.h; beam[i].score -= bmx;
            back_par[s][i] = (uint16_t)c.par; back_p[s][i] = c.p; back_wid[s][i] = c.wid; back_mask[s][i] = c.mask;
            pm[c.p] = logaddexp(pm[c.p], beam[i].score);
        }
        float pmx = NEG_INF;
        for (int r = 0; r < N_RUNES; ++r) pmx = std::max(pmx, pm[r]);
        if (pmx > -1e20f) {
            for (int r = 0; r < N_RUNES; ++r) out.post_p[t][r] = std::max(pm[r] - pmx, -8.5f);
        }
    }

    int best_i = 0;
    for (int i = 1; i < (int)beam.size(); ++i) if (beam[i].score > beam[best_i].score) best_i = i;
    out.P_surv.assign(T, 0);
    out.slot_wids.assign(M, UINT32_MAX);
    out.slot_masks.assign(M, 0);
    int cur = best_i;
    for (int s = T - 1; s >= 0; --s) {
        int t = T - 1 - s;
        out.P_surv[t] = back_p[s][cur];
        if (rev_pos_in_slot[t] == pc.slots[slot_of_t[t]].len - 1) {
            out.slot_wids[slot_of_t[t]] = back_wid[s][cur];
            out.slot_masks[slot_of_t[t]] = back_mask[s][cur];
        }
        cur = back_par[s][cur];
    }
    return out;
}
