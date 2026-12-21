#pragma once
#include "c23_model.hpp"
#include <cmath>
#include <limits>
#include <array>
#include <thread>

namespace c23 {


struct FastTrigramHash {
    struct Slot {
        uint64_t key;
        float delta;
    };
    std::vector<Slot> table;
    uint32_t mask = 0;

    void build(const ModelBundle& mb) {
        size_t nt = mb.trigrams.size();
        uint32_t cap = 1;
        while (cap < nt * 2 + 1024) cap <<= 1;
        mask = cap - 1;
        table.assign(cap, Slot{0ULL, 0.0f});
        for (const auto& te : mb.trigrams) {
            uint64_t k = te.key_uvw;
            uint32_t idx = (uint32_t)((k * 11400714819323198485ULL) >> 32) & mask;
            while (table[idx].key != 0ULL) idx = (idx + 1) & mask;
            table[idx] = Slot{k, te.log_tg_delta};
        }
    }

    inline bool find(uint32_t u, uint32_t v, uint32_t w, float& out_delta) const {
        uint64_t k = pack_trigram_key(u, v, w);
        uint32_t idx = (uint32_t)((k * 11400714819323198485ULL) >> 32) & mask;
        while (true) {
            uint64_t tk = table[idx].key;
            if (tk == k) { out_delta = table[idx].delta; return true; }
            if (tk == 0ULL) return false;
            idx = (idx + 1) & mask;
        }
    }
};

// Exact Interpolated Kneser-Ney + light_edit Trigram forward delta: log P_3(cur | prev2, prev) - log P_uni_static(cur)
static inline float word_lm_delta(
    const ModelBundle& mb,
    const FastBigramHash& bghash,
    const FastTrigramHash& tghash,
    uint32_t prev2_w,
    uint32_t prev_w,
    uint32_t cur_w)
{
    const uint32_t NW = (uint32_t)mb.words.size();
    if (prev_w >= NW || cur_w >= NW) return 0.0f;
    float bst;
    float d = bghash.find(prev_w, cur_w, bst)
              ? bst
              : (mb.words[prev_w].log_bo + mb.words[cur_w].log_kn_ratio);
    if (prev2_w < 20000u && prev_w < 20000u && cur_w < 45000u) {
        float tgd;
        if (tghash.find(prev2_w, prev_w, cur_w, tgd)) {
            d += tgd;
        } else {
            float dbst, tg_bo;
            if (bghash.find_ex(prev2_w, prev_w, dbst, tg_bo)) d += tg_bo;
        }
    }
    return d;
}

// Exact Telescoping Right-to-Left Kneser-Ney + Trigram delta when completing `left_w` before `(right1_w, right2_w)`!
static inline float rev_word_lm_delta(
    const ModelBundle& mb,
    const FastBigramHash& bghash,
    const FastTrigramHash& tghash,
    uint32_t left_w,
    uint32_t right1_w,
    uint32_t right2_w)
{
    const uint32_t NW = (uint32_t)mb.words.size();
    if (left_w >= NW || right1_w >= NW) return 0.0f;
    float bst, tg_bo = 0.0f;
    bool has_bg = bghash.find_ex(left_w, right1_w, bst, tg_bo);
    float d = has_bg ? bst : (mb.words[left_w].log_bo + mb.words[right1_w].log_kn_ratio);
    if (has_bg && left_w < 20000u && right1_w < 20000u && right2_w < 45000u) {
        float tgd;
        if (tghash.find(left_w, right1_w, right2_w, tgd)) d += tgd;
        else d += tg_bo;
    }
    return d;
}

struct KLexTrie {
    struct TermWord {
        uint32_t word_id;
        uint8_t next_tc;
        uint8_t fuse_mask;
        float log_uni;
    };
    struct Node {
        int32_t child[N_RUNES];
        uint32_t child_mask = 0;
        uint32_t term_start = 0;
        uint32_t term_count = 0;
        float max_sub_uni = NEG_INF;
        Node() { std::fill(child, child + N_RUNES, -1); }
    };
    struct SubTrie {
        std::vector<Node> nodes;
        std::vector<TermWord> terms;
    };

    SubTrie normal_trie;
    SubTrie fused_trie[N_TAIL];

    static uint8_t compute_fuse_mask(const uint8_t* R) {
        uint8_t r0 = R[0];
        char fc = 0;
        if (r0 == 8) fc = 'h';
        else if (r0 == 6) fc = 'g';
        else if (r0 == 3 || r0 == 22) fc = 'o';
        else if (r0 == 18 || r0 == 12 || r0 == 28) fc = 'e';
        else if (r0 == 24 || r0 == 25) fc = 'a';
        uint8_t mask = 0;
        if (fc == 'h') mask |= (1 << 1);
        if (fc == 'o') mask |= (1 << 2);
        if (fc == 'g') mask |= (1 << 3);
        if (fc == 'e') mask |= (1 << 4) | (1 << 5);
        if (fc == 'a') mask |= (1 << 6) | (1 << 2);
        return mask;
    }

    void build(const ModelBundle& mb, uint32_t max_words = 88070, const std::vector<float>* custom_uni = nullptr) {
        uint32_t NW = std::min((uint32_t)mb.words.size(), max_words);
        auto build_sub = [&](SubTrie& st, int tc) {
            st.nodes.clear();
            st.nodes.emplace_back();
            std::vector<std::vector<TermWord>> node_terms(1);

            uint8_t emit[MAX_WORD_LEN + 4];
            for (uint32_t wid = 0; wid < NW; ++wid) {
                const WordEntry& we = mb.words[wid];
                float lu = custom_uni ? (*custom_uni)[wid] : we.log_uni;
                if (lu <= -1e20f) continue;
                uint8_t fmask = compute_fuse_mask(we.runes);
                if (tc > 0 && !(fmask & (1 << tc))) continue;

                int elen = 0;
                int ntc = compute_k_word_fst(tc, we.runes, we.len, emit, elen);
                int cur = 0;
                st.nodes[0].max_sub_uni = std::max(st.nodes[0].max_sub_uni, lu);
                for (int i = 0; i < elen; ++i) {
                    uint8_t r = emit[i];
                    int nxt = st.nodes[cur].child[r];
                    if (nxt < 0) {
                        nxt = (int)st.nodes.size();
                        st.nodes[cur].child[r] = nxt;
                        st.nodes[cur].child_mask |= (1u << r);
                        st.nodes.emplace_back();
                        node_terms.emplace_back();
                    }
                    cur = nxt;
                    st.nodes[cur].max_sub_uni = std::max(st.nodes[cur].max_sub_uni, lu);
                }
                node_terms[cur].push_back(TermWord{wid, (uint8_t)ntc, fmask, lu});
            }

            st.terms.clear();
            for (size_t u = 0; u < st.nodes.size(); ++u) {
                st.nodes[u].term_start = (uint32_t)st.terms.size();
                st.nodes[u].term_count = (uint32_t)node_terms[u].size();
                for (const auto& tw : node_terms[u]) st.terms.push_back(tw);
            }
        };

        build_sub(normal_trie, 0);
        for (int tc = 1; tc < N_TAIL; ++tc) build_sub(fused_trie[tc], tc);
    }
};

struct KWordEdge {
    int16_t t0, t1;
    uint8_t tc_in, tc_out;
    int8_t req_in;
    int8_t req_out;
    uint8_t fuse_mask;
    uint32_t word_id;
    float emit_score;
    float word_uni;
    uint8_t p_forced[MAX_WORD_LEN + 2];
};

static void run_k_word_lattice_fb(
    const ModelBundle& mb,
    const KLexTrie& ktrie,
    const FastBigramHash& bghash,
    const std::vector<uint8_t>& C,
    float supp,
    const std::vector<std::array<float, N_RUNES>>& E_P2K,
    std::vector<std::array<float, N_RUNES>>& out_ext,
    std::vector<KWordEdge>* out_viterbi_path = nullptr)
{
    const int T = (int)C.size();
    const bool has_skip = (supp > 1e-6f);
    const float log_supp = has_skip ? std::log(supp) : NEG_INF;
    const float log_1msupp = has_skip ? std::log(1.0f - supp) : 0.0f;

    std::vector<float> dbl_pen(T, 0.0f);
    if (has_skip) {
        for (int t = 1; t < T; ++t) if (C[t] == C[t - 1]) dbl_pen[t] = log_1msupp;
    }
    std::vector<uint32_t> active_k_mask(T, 0);
    for (int t = 0; t < T; ++t) {
        float mx = NEG_INF;
        for (int p = 0; p < N_RUNES; ++p) mx = std::max(mx, E_P2K[t][p]);
        uint32_t msk = 0;
        for (int r = 0; r < N_RUNES; ++r) {
            int p = (C[t] + N_RUNES - r) % N_RUNES;
            if (E_P2K[t][p] >= mx - 11.5f) msk |= (1u << r);
        }
        active_k_mask[t] = msk;
    }

    struct BeamFrame {
        int node;
        bool used_skip;
        int8_t first_rune;
        float emit_sc;
        float rank_sc;
        uint8_t pseq[MAX_WORD_LEN + 2];
    };

    const int TRIE_BEAM_W = 80;
    const int TOP_PER_START = 56;
    std::vector<BeamFrame> cur_b, nxt_b;
    cur_b.reserve(TRIE_BEAM_W * 32);
    nxt_b.reserve(TRIE_BEAM_W * 32);
    std::vector<KWordEdge> local_cands;
    local_cands.reserve(512);

    auto search_subtrie_beam = [&](const KLexTrie::SubTrie& st, int t0, int tc_in) {
        local_cands.clear();
        cur_b.clear();
        BeamFrame f0{};
        f0.node = 0; f0.used_skip = false; f0.first_rune = -1;
        f0.emit_sc = 0.0f; f0.rank_sc = st.nodes[0].max_sub_uni;
        cur_b.push_back(f0);

        for (int plen = 0; plen <= MAX_WORD_LEN && !cur_b.empty(); ++plen) {
            int tc_pos = t0 + plen;
            for (const auto& cur : cur_b) {
                const auto& nd = st.nodes[cur.node];
                for (uint32_t ti = 0; ti < nd.term_count; ++ti) {
                    const auto& tw = st.terms[nd.term_start + ti];
                    if (plen == 0 && tc_in != 0) continue;

                    KWordEdge e{};
                    e.t0 = (int16_t)t0; e.t1 = (int16_t)tc_pos;
                    e.tc_in = (uint8_t)tc_in; e.tc_out = tw.next_tc;
                    e.req_in = (has_skip && t0 >= 1 && cur.first_rune >= 0 && plen >= 1) ? cur.first_rune : -1;
                    e.req_out = -1;
                    e.fuse_mask = tw.fuse_mask;
                    e.word_id = tw.word_id;
                    e.emit_score = cur.emit_sc;
                    e.word_uni = tw.log_uni;
                    if (plen > 0) std::memcpy(e.p_forced, cur.pseq, plen);
                    local_cands.push_back(e);
                }
            }
            if (tc_pos >= T || plen == MAX_WORD_LEN) break;

            nxt_b.clear();
            uint8_t ct = C[tc_pos];
            int dc = (tc_pos >= 1) ? ((ct + N_RUNES - C[tc_pos - 1]) % N_RUNES) : 0;

            for (const auto& cur : cur_b) {
                const auto& nd = st.nodes[cur.node];
                uint32_t mp = nd.child_mask & active_k_mask[tc_pos];
                while (mp) {
                    int r = ctz32(mp);
                    mp &= (mp - 1);
                    int nxt = nd.child[r];
                    uint8_t p = (ct + N_RUNES - r) % N_RUNES;
                    float sc1 = cur.emit_sc + E_P2K[tc_pos][p] + dbl_pen[tc_pos];
                    BeamFrame fn = cur;
                    fn.node = nxt;
                    if (plen == 0) fn.first_rune = (int8_t)r;
                    fn.emit_sc = sc1;
                    fn.rank_sc = sc1 + st.nodes[nxt].max_sub_uni;
                    fn.pseq[plen] = p;
                    nxt_b.push_back(fn);
                }

                if (has_skip && !cur.used_skip && tc_pos >= 1) {
                    uint32_t ms = nd.child_mask;
                    while (ms) {
                        int r = ctz32(ms);
                        ms &= (ms - 1);
                        int r2 = (r + dc) % N_RUNES;
                        if (!(active_k_mask[tc_pos] & (1u << r2))) continue;
                        int nxt = nd.child[r];
                        uint8_t p2 = (ct + N_RUNES - r2) % N_RUNES;

                        if (st.nodes[nxt].term_count > 0) {
                            const auto& nnd = st.nodes[nxt];
                            for (uint32_t ti = 0; ti < nnd.term_count; ++ti) {
                                const auto& tw = st.terms[nnd.term_start + ti];
                                if (tw.next_tc == 0 && plen >= 1) {
                                    KWordEdge ek{};
                                    ek.t0 = (int16_t)t0; ek.t1 = (int16_t)tc_pos;
                                    ek.tc_in = (uint8_t)tc_in; ek.tc_out = 0;
                                    ek.req_in = -1; ek.req_out = (int8_t)r2;
                                    ek.fuse_mask = tw.fuse_mask;
                                    ek.word_id = tw.word_id;
                                    ek.emit_score = cur.emit_sc + log_supp;
                                    ek.word_uni = tw.log_uni;
                                    std::memcpy(ek.p_forced, cur.pseq, plen);
                                    local_cands.push_back(ek);
                                } else if (tw.next_tc > 0 && TAIL_TO_RUNE[tw.next_tc] == r2) {
                                    KWordEdge ek{};
                                    ek.t0 = (int16_t)t0; ek.t1 = (int16_t)(tc_pos + 1);
                                    ek.tc_in = (uint8_t)tc_in; ek.tc_out = 0;
                                    ek.req_in = -1; ek.req_out = -1;
                                    ek.fuse_mask = tw.fuse_mask;
                                    ek.word_id = tw.word_id;
                                    ek.emit_score = cur.emit_sc + log_supp + E_P2K[tc_pos][p2] + dbl_pen[tc_pos];
                                    ek.word_uni = tw.log_uni;
                                    if (plen > 0) std::memcpy(ek.p_forced, cur.pseq, plen);
                                    ek.p_forced[plen] = p2;
                                    local_cands.push_back(ek);
                                }
                            }
                        }
                        int nxt2 = st.nodes[nxt].child[r2];
                        if (nxt2 >= 0) {
                            float sc2 = cur.emit_sc + log_supp + E_P2K[tc_pos][p2] + dbl_pen[tc_pos];
                            BeamFrame fn2 = cur;
                            fn2.node = nxt2;
                            fn2.used_skip = true;
                            fn2.first_rune = -1;
                            fn2.emit_sc = sc2;
                            fn2.rank_sc = sc2 + st.nodes[nxt2].max_sub_uni;
                            fn2.pseq[plen] = p2;
                            nxt_b.push_back(fn2);
                        }
                    }
                }
            }
            if ((int)nxt_b.size() > TRIE_BEAM_W) {
                std::nth_element(nxt_b.begin(), nxt_b.begin() + TRIE_BEAM_W, nxt_b.end(),
                    [](const BeamFrame& a, const BeamFrame& b) { return a.rank_sc > b.rank_sc; });
                nxt_b.resize(TRIE_BEAM_W);
            }
            cur_b.swap(nxt_b);
        }
    };

    std::vector<std::vector<KWordEdge>> norm_at(T + 1);
    for (int t0 = 0; t0 < T; ++t0) {
        search_subtrie_beam(ktrie.normal_trie, t0, 0);
        if ((int)local_cands.size() > TOP_PER_START) {
            std::nth_element(local_cands.begin(), local_cands.begin() + TOP_PER_START, local_cands.end(),
                [](const KWordEdge& a, const KWordEdge& b) { return (a.emit_score + a.word_uni) > (b.emit_score + b.word_uni); });
            local_cands.resize(TOP_PER_START);
        }
        norm_at[t0] = std::move(local_cands);
    }

    std::vector<KWordEdge> edges;
    edges.reserve(T * 260);

    for (int t0 = 0; t0 < T; ++t0) {
        float oov_pen = (t0 < 7 || t0 >= T - 7) ? -0.20f : -1.45f;
        for (int p = 0; p < N_RUNES; ++p) {
            int k = (C[t0] + N_RUNES - p) % N_RUNES;
            KWordEdge eo{};
            eo.t0 = (int16_t)t0; eo.t1 = (int16_t)(t0 + 1);
            eo.tc_in = 0; eo.tc_out = 0;
            eo.req_in = -1; eo.req_out = -1;
            eo.word_id = UINT32_MAX;
            eo.emit_score = E_P2K[t0][p] + dbl_pen[t0];
            eo.word_uni = mb.char_k_fwd.root_logp[k] + oov_pen;
            eo.p_forced[0] = (uint8_t)p;
            edges.push_back(eo);
            if (has_skip && t0 >= 1) { eo.req_in = (int8_t)k; edges.push_back(eo); }
        }
        for (int tc = 1; tc < N_TAIL; ++tc) {
            uint8_t tr = TAIL_TO_RUNE[tc];
            uint8_t p = (C[t0] + N_RUNES - tr) % N_RUNES;
            KWordEdge ef{};
            ef.t0 = (int16_t)t0; ef.t1 = (int16_t)(t0 + 1);
            ef.tc_in = (uint8_t)tc; ef.tc_out = 0;
            ef.req_in = -1; ef.req_out = -1;
            ef.word_id = UINT32_MAX;
            ef.emit_score = E_P2K[t0][p] + dbl_pen[t0];
            ef.word_uni = -0.15f;
            ef.p_forced[0] = p;
            edges.push_back(ef);
        }
        for (auto e : norm_at[t0]) {
            int8_t fr = e.req_in;
            e.req_in = -1;
            edges.push_back(e);
            if (fr >= 0) { e.req_in = fr; edges.push_back(e); }
        }
        for (int tc = 1; tc < N_TAIL; ++tc) {
            uint8_t tr = TAIL_TO_RUNE[tc];
            uint8_t p_tr = (C[t0] + N_RUNES - tr) % N_RUNES;
            float sc_tr = E_P2K[t0][p_tr] + dbl_pen[t0];

            search_subtrie_beam(ktrie.fused_trie[tc], t0, tc);
            std::vector<KWordEdge> merged = std::move(local_cands);

            if (t0 + 1 <= T) {
                for (const auto& ne : norm_at[t0 + 1]) {
                    if (ne.fuse_mask & (1 << tc)) continue;
                    int span = ne.t1 - (t0 + 1);
                    if (span + 1 > MAX_WORD_LEN) continue;
                    KWordEdge e = ne;
                    e.t0 = (int16_t)t0; e.tc_in = (uint8_t)tc; e.req_in = -1;
                    e.emit_score = sc_tr + ne.emit_score;
                    if (span > 0) std::memmove(e.p_forced + 1, ne.p_forced, span);
                    e.p_forced[0] = p_tr;
                    merged.push_back(e);
                    if (has_skip && t0 >= 1) { e.req_in = (int8_t)tr; merged.push_back(e); }
                }
                if (t0 + 1 == T) {
                    const auto& rnode = ktrie.normal_trie.nodes[0];
                    for (uint32_t ti = 0; ti < rnode.term_count; ++ti) {
                        const auto& tw = ktrie.normal_trie.terms[rnode.term_start + ti];
                        if (tw.fuse_mask & (1 << tc)) continue;
                        KWordEdge e{};
                        e.t0 = (int16_t)t0; e.t1 = (int16_t)T;
                        e.tc_in = (uint8_t)tc; e.tc_out = tw.next_tc;
                        e.req_in = -1; e.req_out = -1;
                        e.word_id = tw.word_id; e.emit_score = sc_tr; e.word_uni = tw.log_uni;
                        e.p_forced[0] = p_tr;
                        merged.push_back(e);
                    }
                }
            }
            if (has_skip && t0 >= 1) {
                int r1_req = (tr + C[t0] + N_RUNES - C[t0 - 1]) % N_RUNES;
                for (const auto& ne : norm_at[t0]) {
                    if (ne.req_in != r1_req || (ne.fuse_mask & (1 << tc))) continue;
                    KWordEdge e = ne;
                    e.tc_in = (uint8_t)tc; e.req_in = -1;
                    e.emit_score = ne.emit_score + log_supp;
                    merged.push_back(e);
                }
            }
            int cap = 36;
            if ((int)merged.size() > cap) {
                std::nth_element(merged.begin(), merged.begin() + cap, merged.end(),
                    [](const KWordEdge& a, const KWordEdge& b) { return (a.emit_score + a.word_uni) > (b.emit_score + b.word_uni); });
                merged.resize(cap);
            }
            for (auto e : merged) {
                int8_t fr = e.req_in;
                e.req_in = -1;
                edges.push_back(e);
                if (fr >= 0) { e.req_in = fr; edges.push_back(e); }
            }
        }
    }
    std::vector<std::vector<KWordEdge>>().swap(norm_at);

    const int N_NODES = (T + 1) * N_TAIL;
    auto node_id = [](int t, int tc) { return t * N_TAIL + tc; };

    std::vector<std::vector<uint32_t>> out_edges(N_NODES), in_edges(N_NODES);
    for (uint32_t ei = 0; ei < (uint32_t)edges.size(); ++ei) {
        const auto& e = edges[ei];
        out_edges[node_id(e.t0, e.tc_in)].push_back(ei);
        in_edges[node_id(e.t1, e.tc_out)].push_back(ei);
    }

    const uint32_t NE = (uint32_t)edges.size();
    std::vector<float> alpha_e(NE, NEG_INF);
    std::vector<int32_t> vit_prev(out_viterbi_path ? NE : 0, -1);
    std::vector<float> vit_e(out_viterbi_path ? NE : 0, NEG_INF);

    struct TopIn { uint32_t ei; uint32_t wid; float al; float bo; int8_t req_out; };
    std::vector<TopIn> cand_in;
    cand_in.reserve(256);

    for (int t = 0; t <= T; ++t) {
        for (int tc = 0; tc < N_TAIL; ++tc) {
            int nid = node_id(t, tc);
            const auto& outs = out_edges[nid];
            if (outs.empty()) continue;

            if (t == 0 && tc == 0) {
                for (uint32_t ei : outs) {
                    const auto& e = edges[ei];
                    if (e.req_in >= 0) continue;
                    alpha_e[ei] = e.word_uni + e.emit_score;
                    if (out_viterbi_path) vit_e[ei] = alpha_e[ei];
                }
                continue;
            }

            const auto& ins = in_edges[nid];
            if (ins.empty()) continue;

            float bo_normal = NEG_INF;
            float bo_skip[N_RUNES];
            std::fill(bo_skip, bo_skip + N_RUNES, NEG_INF);
            cand_in.clear();

            for (uint32_t i_ei : ins) {
                float al = alpha_e[i_ei];
                if (al <= -1e28f) continue;
                const auto& ie = edges[i_ei];
                float wbo = (ie.word_id != UINT32_MAX) ? mb.words[ie.word_id].log_bo : 0.0f;
                if (ie.word_id != UINT32_MAX) cand_in.push_back(TopIn{i_ei, ie.word_id, al, wbo, ie.req_out});
                else {
                    if (ie.req_out < 0) bo_normal = logaddexp(bo_normal, al + wbo);
                    else bo_skip[(int)ie.req_out] = logaddexp(bo_skip[(int)ie.req_out], al + wbo);
                }
            }

            const int K_TOP_BG = 24;
            if ((int)cand_in.size() > K_TOP_BG) {
                std::nth_element(cand_in.begin(), cand_in.begin() + K_TOP_BG, cand_in.end(),
                    [](const TopIn& a, const TopIn& b) { return a.al > b.al; });
                for (size_t k = K_TOP_BG; k < cand_in.size(); ++k) {
                    if (cand_in[k].req_out < 0) bo_normal = logaddexp(bo_normal, cand_in[k].al + cand_in[k].bo);
                    else bo_skip[(int)cand_in[k].req_out] = logaddexp(bo_skip[(int)cand_in[k].req_out], cand_in[k].al + cand_in[k].bo);
                }
                cand_in.resize(K_TOP_BG);
            }

            for (uint32_t o_ei : outs) {
                const auto& oe = edges[o_ei];
                int8_t rin = oe.req_in;
                float kn_r = (oe.word_id != UINT32_MAX) ? mb.words[oe.word_id].log_kn_ratio : 0.0f;
                float acc = ((rin < 0) ? bo_normal : bo_skip[(int)rin]) + kn_r;
                float best_v = NEG_INF;
                int32_t best_p = -1;

                for (const auto& ti : cand_in) {
                    if (ti.req_out != rin) continue;
                    float tr = ti.bo + kn_r;
                    if (oe.word_id != UINT32_MAX) {
                        float bst;
                        if (bghash.find(ti.wid, oe.word_id, bst)) tr = bst;
                    }
                    acc = logaddexp(acc, ti.al + tr);
                    if (out_viterbi_path) {
                        float cv = vit_e[ti.ei] + tr;
                        if (cv > best_v) { best_v = cv; best_p = (int32_t)ti.ei; }
                    }
                }
                if (out_viterbi_path && best_p < 0) {
                    for (uint32_t i_ei : ins) {
                        const auto& ie = edges[i_ei];
                        if (ie.req_out != rin || vit_e[i_ei] <= -1e28f) continue;
                        float wbo = ((ie.word_id != UINT32_MAX) ? mb.words[ie.word_id].log_bo : 0.0f) + kn_r;
                        if (vit_e[i_ei] + wbo > best_v) { best_v = vit_e[i_ei] + wbo; best_p = (int32_t)i_ei; }
                    }
                }
                if (acc > -1e28f) alpha_e[o_ei] = acc + oe.word_uni + oe.emit_score;
                if (out_viterbi_path && best_v > -1e28f) {
                    vit_e[o_ei] = best_v + oe.word_uni + oe.emit_score;
                    vit_prev[o_ei] = best_p;
                }
            }
        }
    }

    int32_t best_final_ei = -1;
    float best_final_v = NEG_INF;
    for (int tc = 0; tc < N_TAIL; ++tc) {
        for (uint32_t ei : in_edges[node_id(T, tc)]) {
            if (edges[ei].req_out < 0 && out_viterbi_path && vit_e[ei] > best_final_v) {
                best_final_v = vit_e[ei];
                best_final_ei = (int32_t)ei;
            }
        }
    }

    if (out_viterbi_path) {
        out_viterbi_path->clear();
        int32_t cur = best_final_ei;
        while (cur >= 0) {
            out_viterbi_path->push_back(edges[cur]);
            cur = vit_prev[cur];
        }
        std::reverse(out_viterbi_path->begin(), out_viterbi_path->end());
    }
}

} // namespace c23
