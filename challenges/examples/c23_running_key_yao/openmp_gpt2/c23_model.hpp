// c23_model.hpp - v5 C23 Binary Models (Order-7 Bit-Packed Hash LMs + Word Trigrams + Dual 22-Letter Key Tries)
#pragma once

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <iostream>
#include <string>
#include <vector>

struct PackedU64Table {
    static constexpr uint64_t MULT = 0x9E3779B97F4A7C15ULL;
    static constexpr uint64_t KEY_MASK = 0xFFFFFFFFFFFFULL;

    uint64_t mask = 0;
    int shift = 64;
    std::vector<uint64_t> slots;

    static int log2_pow2_u32(uint32_t n) {
        int b = 0;
        while ((1u << b) < n) b++;
        return b;
    }

    bool read_from(std::ifstream &f) {
        uint32_t cap = 0;
        f.read(reinterpret_cast<char *>(&cap), 4);
        if (!f || cap == 0 || (cap & (cap - 1u)) != 0) return false;
        mask = static_cast<uint64_t>(cap - 1u);
        shift = 64 - log2_pow2_u32(cap);
        slots.resize(cap);
        f.read(reinterpret_cast<char *>(slots.data()), static_cast<std::streamsize>(cap) * sizeof(uint64_t));
        return static_cast<bool>(f);
    }

    inline bool lookup(uint64_t k1, float &out_val) const {
        uint64_t h = (k1 * MULT) >> shift;
        while (true) {
            uint64_t e = slots[h];
            if (e == 0ULL) return false;
            if ((e & KEY_MASK) == k1) {
                int16_t qi = static_cast<int16_t>(static_cast<uint16_t>(e >> 48));
                out_val = static_cast<float>(qi) * (1.0f / 1024.0f);
                return true;
            }
            h = (h + 1ULL) & mask;
        }
    }
};

struct Order7PackedLM {
    uint64_t V = 29;
    uint64_t V2 = 841;
    uint64_t V3 = 24389;
    uint64_t V4 = 707281;
    uint64_t V5 = 20511149;
    uint64_t V6 = 594823321;

    PackedU64Table val6, bo6, val7, bo7;
    std::vector<float> lm1, lm2, lm3, lm4;

    bool read_from(std::ifstream &f, uint64_t vocab) {
        V = vocab;
        V2 = V * V;
        V3 = V2 * V;
        V4 = V3 * V;
        V5 = V4 * V;
        V6 = V5 * V;
        if (!val6.read_from(f)) return false;
        if (!bo6.read_from(f)) return false;
        if (!val7.read_from(f)) return false;
        if (!bo7.read_from(f)) return false;
        return true;
    }

    // Build exact stationary lower-order marginals lm1..lm4 from lm5 so depth < 4 has zero 'FFFF' prefix bias
    void build_lower_orders(const std::vector<float> &lm5) {
        std::vector<double> p1(V, 1.0 / static_cast<double>(V));
        // Estimate stationary rune unigram from uniform-context average over lm5
        std::vector<double> avg_trans(V * V, 0.0);
        const int n3 = static_cast<int>(V3);
        const double inv_n3 = 1.0 / static_cast<double>(n3);
        #pragma omp parallel
        {
            std::vector<double> loc_trans(V * V, 0.0);
            #pragma omp for schedule(static)
            for (int abc = 0; abc < n3; abc++) {
                const float *base = lm5.data() + static_cast<size_t>(abc) * static_cast<size_t>(V2);
                for (size_t d = 0; d < V; d++) {
                    const float *row = base + d * static_cast<size_t>(V);
                    for (size_t w = 0; w < V; w++) {
                        loc_trans[d * V + w] += std::exp(static_cast<double>(row[w])) * inv_n3;
                    }
                }
            }
            #pragma omp critical
            {
                for (size_t idx = 0; idx < V * V; idx++) avg_trans[idx] += loc_trans[idx];
            }
        }
        for (int it = 0; it < 16; it++) {
            std::vector<double> nxt(V, 0.0);
            double s = 0.0;
            for (size_t d = 0; d < V; d++) {
                for (size_t w = 0; w < V; w++) nxt[w] += p1[d] * avg_trans[d * V + w];
            }
            for (size_t w = 0; w < V; w++) s += nxt[w];
            for (size_t w = 0; w < V; w++) p1[w] = nxt[w] / std::max(s, 1e-15);
        }

        std::vector<double> p4(static_cast<size_t>(V4), 0.0);
        const int v4_i = static_cast<int>(V4);
        #pragma omp parallel for schedule(static)
        for (int idx = 0; idx < v4_i; idx++) {
            double s = 0.0;
            for (size_t a = 0; a < V; a++) {
                s += p1[a] * std::exp(static_cast<double>(lm5[a * static_cast<size_t>(V4) + static_cast<size_t>(idx)]));
            }
            p4[static_cast<size_t>(idx)] = s;
        }
        std::vector<double> p3(static_cast<size_t>(V3), 0.0);
        for (size_t b = 0; b < V; b++) {
            const double pb = p1[b];
            const double *src = p4.data() + b * static_cast<size_t>(V3);
            for (size_t idx = 0; idx < static_cast<size_t>(V3); idx++) p3[idx] += pb * src[idx];
        }
        std::vector<double> p2(static_cast<size_t>(V2), 0.0);
        for (size_t c = 0; c < V; c++) {
            const double pc = p1[c];
            const double *src = p3.data() + c * static_cast<size_t>(V2);
            for (size_t idx = 0; idx < static_cast<size_t>(V2); idx++) p2[idx] += pc * src[idx];
        }

        lm1.resize(V);
        lm2.resize(static_cast<size_t>(V2));
        lm3.resize(static_cast<size_t>(V3));
        lm4.resize(static_cast<size_t>(V4));
        for (size_t i = 0; i < V; i++) lm1[i] = static_cast<float>(std::log(std::max(p1[i], 1e-12)));
        for (size_t i = 0; i < p2.size(); i++) lm2[i] = static_cast<float>(std::log(std::max(p2[i], 1e-12)));
        for (size_t i = 0; i < p3.size(); i++) lm3[i] = static_cast<float>(std::log(std::max(p3[i], 1e-12)));
        for (size_t i = 0; i < p4.size(); i++) lm4[i] = static_cast<float>(std::log(std::max(p4[i], 1e-12)));
    }

    inline float logp6(uint64_t ctx5, uint8_t w, const std::vector<float> &lm5) const {
        float v6 = 0.0f;
        if (val6.lookup(ctx5 * V + w + 1ULL, v6)) return v6;
        float lp5 = lm5[static_cast<size_t>(ctx5 % V4) * static_cast<size_t>(V) + w];
        float b6 = 0.0f;
        if (bo6.lookup(ctx5 + 1ULL, b6)) return lp5 + b6;
        return lp5;
    }

    inline float logp_plain(uint64_t ctx6, uint8_t w, const std::vector<float> &lm5) const {
        float v7 = 0.0f;
        if (val7.lookup(ctx6 * V + w + 1ULL, v7)) return v7;
        float lp6 = logp6(ctx6 % V5, w, lm5);
        float b7 = 0.0f;
        if (bo7.lookup(ctx6 + 1ULL, b7)) return lp6 + b7;
        return lp6;
    }

    inline float logp_key(uint64_t ctx6, uint8_t w, int depth, const std::vector<float> &lm5) const {
        if (depth >= 6) return logp_plain(ctx6, w, lm5);
        if (depth == 5) return logp6(ctx6 % V5, w, lm5);
        if (depth == 4) return lm5[static_cast<size_t>(ctx6 % V4) * static_cast<size_t>(V) + w];
        if (depth == 3) return lm4[static_cast<size_t>(ctx6 % V3) * static_cast<size_t>(V) + w];
        if (depth == 2) return lm3[static_cast<size_t>(ctx6 % V2) * static_cast<size_t>(V) + w];
        if (depth == 1) return lm2[static_cast<size_t>(ctx6 % V) * static_cast<size_t>(V) + w];
        return lm1[w];
    }
};

struct KeyTrie22 {
    uint32_t num_nodes = 0;
    std::vector<std::array<int32_t, 22>> child;
    std::vector<float> word_logp;
    std::vector<uint32_t> word_wid;
    std::vector<float> logZ;
    std::array<float, 22> fallback_logp{};

    static inline float logaddexp_f(float a, float b) {
        if (a < -1e8f) return b;
        if (b < -1e8f) return a;
        float m = (a > b) ? a : b;
        return m + std::log1pf(std::exp(-std::fabs(a - b)));
    }

    void build_potentials() {
        logZ.assign(num_nodes, -1e9f);
        for (int32_t u = static_cast<int32_t>(num_nodes) - 1; u >= 0; u--) {
            float lz = word_logp[u];
            for (int c = 0; c < 22; c++) {
                int32_t ch = child[u][c];
                if (ch >= 0) lz = logaddexp_f(lz, logZ[ch]);
            }
            logZ[u] = lz;
        }
        float rootZ = logZ[0];
        for (int c = 0; c < 22; c++) {
            int32_t ch = child[0][c];
            fallback_logp[c] = (ch >= 0) ? (logZ[ch] - rootZ - 6.8f) : -12.5f;
        }
    }
};

struct C23Models {
    static constexpr int N = 29;
    static constexpr int VP = 30;
    static constexpr uint64_t MP4 = 30ULL * 30ULL * 30ULL * 30ULL;
    static constexpr uint64_t MK4 = 29ULL * 29ULL * 29ULL * 29ULL;
    static constexpr uint64_t MP5 = MP4 * 30ULL; // 24,300,000
    static constexpr uint64_t MK5 = MK4 * 29ULL; // 20,511,149
    static constexpr uint64_t MP6 = MP5 * 30ULL; // 729,000,000
    static constexpr uint64_t MK6 = MK5 * 29ULL; // 594,823,321

    uint32_t num_words = 0;
    uint32_t sent_id = 0;
    uint32_t num_csr_edges = 0;

    struct RuneLet {
        uint8_t n;
        uint8_t l0;
        uint8_t l1;
    };
    std::array<RuneLet, 29> rune_let{};

    std::vector<uint8_t> word_lens;
    std::vector<uint32_t> word_rune_off;
    std::vector<uint8_t> flat_word_runes;
    std::vector<float> ug_logp;
    std::vector<float> ss_logp;
    std::array<std::vector<uint32_t>, 25> words_by_len;

    std::vector<float> alpha_logp;
    std::vector<int32_t> csr_offsets;
    std::vector<uint32_t> csr_v;
    std::vector<float> csr_delta;
    PackedU64Table tri_bonus_tab;

    KeyTrie22 trie_fwd;
    KeyTrie22 trie_rev;

    std::vector<float> lm_plain5;
    std::vector<float> lm_plain5_rev;
    std::vector<float> lm_key5;
    std::vector<float> lm_key5_rev;

    Order7PackedLM plain7_fwd;
    Order7PackedLM plain7_rev;
    Order7PackedLM key7_fwd;
    Order7PackedLM key7_rev;

    bool load(const std::string &path) {
        std::ifstream f(path, std::ios::binary);
        if (!f) {
            std::cerr << "Cannot open model file: " << path << "\n";
            return false;
        }
        char magic[4];
        uint32_t ver = 0;
        f.read(magic, 4);
        f.read(reinterpret_cast<char *>(&ver), 4);
        f.read(reinterpret_cast<char *>(&num_words), 4);
        f.read(reinterpret_cast<char *>(&num_csr_edges), 4);
        f.read(reinterpret_cast<char *>(&trie_fwd.num_nodes), 4);
        f.read(reinterpret_cast<char *>(&trie_rev.num_nodes), 4);
        if (std::memcmp(magic, "C23M", 4) != 0 || ver != 4) {
            std::cerr << "Expected C23M v4 model file: " << path << "\n";
            return false;
        }
        sent_id = num_words;

        for (int r = 0; r < 29; r++) {
            uint8_t buf[3];
            f.read(reinterpret_cast<char *>(buf), 3);
            rune_let[r] = {buf[0], buf[1], buf[2]};
        }

        word_lens.resize(num_words);
        f.read(reinterpret_cast<char *>(word_lens.data()), num_words);
        word_rune_off.resize(num_words + 1, 0);
        for (uint32_t i = 0; i < num_words; i++) {
            word_rune_off[i + 1] = word_rune_off[i] + word_lens[i];
            if (word_lens[i] <= 24) words_by_len[word_lens[i]].push_back(i);
        }
        flat_word_runes.resize(word_rune_off[num_words]);
        f.read(reinterpret_cast<char *>(flat_word_runes.data()), flat_word_runes.size());

        ug_logp.resize(num_words);
        ss_logp.resize(num_words);
        f.read(reinterpret_cast<char *>(ug_logp.data()), num_words * sizeof(float));
        f.read(reinterpret_cast<char *>(ss_logp.data()), num_words * sizeof(float));

        uint32_t num_states = num_words + 1;
        alpha_logp.resize(num_states);
        csr_offsets.resize(num_states + 1);
        csr_v.resize(num_csr_edges);
        csr_delta.resize(num_csr_edges);
        f.read(reinterpret_cast<char *>(alpha_logp.data()), num_states * sizeof(float));
        f.read(reinterpret_cast<char *>(csr_offsets.data()), (num_states + 1) * sizeof(int32_t));
        f.read(reinterpret_cast<char *>(csr_v.data()), static_cast<std::streamsize>(num_csr_edges) * sizeof(uint32_t));
        f.read(reinterpret_cast<char *>(csr_delta.data()), num_csr_edges * sizeof(float));

        if (!tri_bonus_tab.read_from(f)) return false;

        trie_fwd.child.resize(trie_fwd.num_nodes);
        trie_fwd.word_logp.resize(trie_fwd.num_nodes);
        f.read(reinterpret_cast<char *>(trie_fwd.child.data()), trie_fwd.num_nodes * 22 * sizeof(int32_t));
        f.read(reinterpret_cast<char *>(trie_fwd.word_logp.data()), trie_fwd.num_nodes * sizeof(float));

        trie_rev.child.resize(trie_rev.num_nodes);
        trie_rev.word_logp.resize(trie_rev.num_nodes);
        f.read(reinterpret_cast<char *>(trie_rev.child.data()), trie_rev.num_nodes * 22 * sizeof(int32_t));
        f.read(reinterpret_cast<char *>(trie_rev.word_logp.data()), trie_rev.num_nodes * sizeof(float));

        lm_plain5.resize(static_cast<size_t>(MP4) * VP);
        lm_plain5_rev.resize(static_cast<size_t>(MP4) * VP);
        lm_key5.resize(static_cast<size_t>(MK4) * N);
        lm_key5_rev.resize(static_cast<size_t>(MK4) * N);
        f.read(reinterpret_cast<char *>(lm_plain5.data()), lm_plain5.size() * sizeof(float));
        f.read(reinterpret_cast<char *>(lm_plain5_rev.data()), lm_plain5_rev.size() * sizeof(float));
        f.read(reinterpret_cast<char *>(lm_key5.data()), lm_key5.size() * sizeof(float));
        f.read(reinterpret_cast<char *>(lm_key5_rev.data()), lm_key5_rev.size() * sizeof(float));

        if (!plain7_fwd.read_from(f, 30)) return false;
        if (!plain7_rev.read_from(f, 30)) return false;
        if (!key7_fwd.read_from(f, 29)) return false;
        if (!key7_rev.read_from(f, 29)) return false;

        key7_fwd.build_lower_orders(lm_key5);
        key7_rev.build_lower_orders(lm_key5_rev);

        trie_fwd.build_potentials();
        trie_rev.build_potentials();

        trie_fwd.word_wid.assign(trie_fwd.num_nodes, sent_id);
        trie_rev.word_wid.assign(trie_rev.num_nodes, sent_id);
        for (uint32_t wid = 0; wid < num_words; wid++) {
            const uint8_t *wp = word_ptr(wid);
            int L = word_lens[wid];
            uint8_t lets[64];
            int nl = 0;
            for (int j = 0; j < L && nl <= 60; j++) {
                const auto &rl = rune_let[wp[j]];
                lets[nl++] = rl.l0;
                if (rl.n == 2) lets[nl++] = rl.l1;
            }
            int32_t uf = 0;
            for (int i = 0; i < nl && uf >= 0; i++) uf = trie_fwd.child[uf][lets[i]];
            if (uf > 0 && trie_fwd.word_logp[uf] > -1e8f && trie_fwd.word_wid[uf] == sent_id) {
                trie_fwd.word_wid[uf] = wid;
            }
            int32_t ur = 0;
            for (int i = nl - 1; i >= 0 && ur >= 0; i--) ur = trie_rev.child[ur][lets[i]];
            if (ur > 0 && trie_rev.word_logp[ur] > -1e8f && trie_rev.word_wid[ur] == sent_id) {
                trie_rev.word_wid[ur] = wid;
            }
        }
        return true;
    }

    inline const uint8_t *word_ptr(uint32_t wid) const {
        return flat_word_runes.data() + word_rune_off[wid];
    }

    inline float word_bigram_logp(uint32_t u, uint32_t v) const {
        float base = alpha_logp[u] + ug_logp[v];
        int32_t lo = csr_offsets[u];
        int32_t hi = csr_offsets[u + 1] - 1;
        while (lo <= hi) {
            int32_t mid = (lo + hi) >> 1;
            uint32_t mv = csr_v[mid];
            if (mv == v) return base + csr_delta[mid];
            if (mv < v) lo = mid + 1;
            else hi = mid - 1;
        }
        return base;
    }

    inline float word_trigram_bonus(uint32_t u, uint32_t v, uint32_t w) const {
        if (u >= 32768u || v >= 32768u || w >= 65536u) return 0.0f;
        uint64_t k1 = ((static_cast<uint64_t>(u) << 31) | (static_cast<uint64_t>(v) << 16) | static_cast<uint64_t>(w)) + 1ULL;
        float val = 0.0f;
        return tri_bonus_tab.lookup(k1, val) ? val : 0.0f;
    }
};
