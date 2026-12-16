#pragma once
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cmath>
#include <vector>
#include <string>
#include <algorithm>
#include <cassert>

namespace c23 {

#ifdef _MSC_VER
#include <intrin.h>
static inline int ctz32(uint32_t x) {
    unsigned long idx = 0;
    _BitScanForward(&idx, x);
    return (int)idx;
}
static inline uint32_t popcnt32(uint32_t x) {
    return (uint32_t)__popcnt(x);
}
#else
static inline int ctz32(uint32_t x) { return __builtin_ctz(x); }
static inline uint32_t popcnt32(uint32_t x) { return (uint32_t)__builtin_popcount(x); }
#endif


static constexpr int N_RUNES = 29;
static constexpr int SP_SYM  = 29; // word boundary space in P CharLM (V=30)
static constexpr int MAX_WORD_LEN = 24;

// Gematria Primus transliteration tokens (0..28)
static inline const char* gp_trans(int idx) {
    static const char* T[29] = {
        "F","U","TH","O","R","C","G","W","H","N","I","J","EO","P","X",
        "S","T","B","E","M","L","NG","OE","D","A","AE","Y","IA","EA"
    };
    return T[idx];
}

// UTF-8 rune strings (0..28), each Anglo-Saxon rune is 3 UTF-8 bytes (U+16A0..U+16EA)
static inline const char* gp_rune_utf8(int idx) {
    static const char* R[29] = {
        "ᚠ","ᚢ","ᚦ","ᚩ","ᚱ","ᚳ","ᚷ","ᚹ","ᚻ","ᚾ","ᛁ","ᛄ","ᛇ","ᛈ","ᛉ",
        "ᛋ","ᛏ","ᛒ","ᛖ","ᛗ","ᛚ","ᛝ","ᛟ","ᛞ","ᚪ","ᚫ","ᚣ","ᛡ","ᛠ"
    };
    return R[idx];
}

// Cross-word GP digraph fusion classes:
// Trailing unconsumed single-letter classes:
// 0=NONE, 1='t'(16), 2='e'(18), 3='n'(9), 4='o'(3), 5='a'(24), 6='i'(10)
static constexpr int N_TAIL = 7;
static constexpr uint8_t TAIL_TO_RUNE[N_TAIL] = {255, 16, 18, 9, 3, 24, 10};

static inline int rune_to_tail_class(uint8_t r) {
    switch (r) {
        case 16: return 1; // t
        case 18: return 2; // e
        case 9:  return 3; // n
        case 3:  return 4; // o
        case 24: return 5; // a
        case 10: return 6; // i
        default: return 0;
    }
}

// Greedy GP transliteration of lowercase ASCII [a-z] string
static inline void eng_to_idx_ascii(const char* s, int len, std::vector<uint8_t>& out) {
    out.clear();
    int i = 0;
    while (i < len) {
        char c0 = s[i];
        if (i + 1 < len) {
            char c1 = s[i + 1];
            if (c0 == 't' && c1 == 'h') { out.push_back(2);  i += 2; continue; }
            if (c0 == 'e' && c1 == 'o') { out.push_back(12); i += 2; continue; }
            if (c0 == 'n' && c1 == 'g') { out.push_back(21); i += 2; continue; }
            if (c0 == 'o' && c1 == 'e') { out.push_back(22); i += 2; continue; }
            if (c0 == 'a' && c1 == 'e') { out.push_back(25); i += 2; continue; }
            if (c0 == 'i' && c1 == 'a') { out.push_back(27); i += 2; continue; }
            if (c0 == 'e' && c1 == 'a') { out.push_back(28); i += 2; continue; }
        }
        switch (c0) {
            case 'f': out.push_back(0); break;
            case 'u': case 'v': out.push_back(1); break;
            case 'o': out.push_back(3); break;
            case 'r': out.push_back(4); break;
            case 'c': case 'k': case 'q': out.push_back(5); break;
            case 'g': out.push_back(6); break;
            case 'w': out.push_back(7); break;
            case 'h': out.push_back(8); break;
            case 'n': out.push_back(9); break;
            case 'i': out.push_back(10); break;
            case 'j': out.push_back(11); break;
            case 'p': out.push_back(13); break;
            case 'x': out.push_back(14); break;
            case 's': case 'z': out.push_back(15); break;
            case 't': out.push_back(16); break;
            case 'b': out.push_back(17); break;
            case 'e': out.push_back(18); break;
            case 'm': out.push_back(19); break;
            case 'l': out.push_back(20); break;
            case 'd': out.push_back(23); break;
            case 'a': out.push_back(24); break;
            case 'y': out.push_back(26); break;
            default: break;
        }
        i++;
    }
}

// Given GP rune sequence R[0..L-1] and incoming tail_class tc in 0..6:
// Computes exact emitted runes (holding back the new final single-letter tail if in {t,e,n,o,a,i})
// and returns new tail_class in 0..6.
static inline int compute_k_word_fst(int tc, const uint8_t* R, int L, uint8_t* out_emit, int& out_len) {
    uint8_t buf[MAX_WORD_LEN + 4];
    int blen = 0;
    if (tc == 0) {
        for (int i = 0; i < L; ++i) buf[blen++] = R[i];
    } else {
        uint8_t r0 = R[0];
        char fc = 0;
        uint8_t tail_buf[MAX_WORD_LEN + 2];
        int tlen = 0;
        if (r0 == 8)       { fc = 'h'; for (int i = 1; i < L; ++i) tail_buf[tlen++] = R[i]; }
        else if (r0 == 6)  { fc = 'g'; for (int i = 1; i < L; ++i) tail_buf[tlen++] = R[i]; }
        else if (r0 == 3)  { fc = 'o'; for (int i = 1; i < L; ++i) tail_buf[tlen++] = R[i]; }
        else if (r0 == 18) { fc = 'e'; for (int i = 1; i < L; ++i) tail_buf[tlen++] = R[i]; }
        else if (r0 == 24) { fc = 'a'; for (int i = 1; i < L; ++i) tail_buf[tlen++] = R[i]; }
        else if (r0 == 22 || r0 == 12 || r0 == 28 || r0 == 25) {
            fc = (r0 == 22) ? 'o' : (r0 == 25 ? 'a' : 'e');
            int rem_tc = (r0 == 22 || r0 == 25) ? 2 : (r0 == 12 ? 4 : 5);
            if (L == 1) {
                tail_buf[tlen++] = TAIL_TO_RUNE[rem_tc];
            } else {
                uint8_t sub_emit[MAX_WORD_LEN + 2];
                int sub_len = 0;
                int sub_ntc = compute_k_word_fst(rem_tc, R + 1, L - 1, sub_emit, sub_len);
                for (int i = 0; i < sub_len; ++i) tail_buf[tlen++] = sub_emit[i];
                if (sub_ntc > 0) tail_buf[tlen++] = TAIL_TO_RUNE[sub_ntc];
            }
        }
        int fused = -1;
        if (tc == 1 && fc == 'h') fused = 2;       // th
        else if (tc == 2 && fc == 'o') fused = 12; // eo
        else if (tc == 3 && fc == 'g') fused = 21; // ng
        else if (tc == 4 && fc == 'e') fused = 22; // oe
        else if (tc == 5 && fc == 'e') fused = 25; // ae
        else if (tc == 6 && fc == 'a') fused = 27; // ia
        else if (tc == 2 && fc == 'a') fused = 28; // ea

        if (fused >= 0) {
            buf[blen++] = (uint8_t)fused;
            for (int i = 0; i < tlen; ++i) buf[blen++] = tail_buf[i];
        } else {
            buf[blen++] = TAIL_TO_RUNE[tc];
            for (int i = 0; i < L; ++i) buf[blen++] = R[i];
        }
    }
    int ntc = (blen > 0) ? rune_to_tail_class(buf[blen - 1]) : 0;
    if (ntc > 0) {
        out_len = blen - 1;
        for (int i = 0; i < out_len; ++i) out_emit[i] = buf[i];
    } else {
        out_len = blen;
        for (int i = 0; i < out_len; ++i) out_emit[i] = buf[i];
    }
    return ntc;
}

static inline uint64_t pack_trigram_key(uint32_t u, uint32_t v, uint32_t w) {
    return ((uint64_t)(u + 1u) << 34) | ((uint64_t)(v & 0x1FFFFu) << 17) | (uint64_t)(w & 0x1FFFFu);
}

struct WordEntry {
    uint8_t len;
    uint8_t runes[MAX_WORD_LEN];
    float log_uni;
    float log_kn_ratio;     // log P_cont(w) - log P_uni(w) for exact Interpolated Kneser-Ney
    float log_sent_start;
    float log_period_bonus; // log P(period | w) - log P(period)
    float log_hyphen_bonus; // log P(hyphen | w) - log P(hyphen)
    float log_bo;           // Kneser-Ney log lambda(w) backoff factor
    uint32_t bg_start;
    uint32_t bg_count;
};

struct BigramEdge {
    uint32_t target;
    float log_boost; // log P_KN(target | src) - log_uni(target)
    float log_tg_bo; // log(1 - lam_kept(src, target)) for exact normalized trigram backoff
};

struct TrigramEdge {
    uint64_t key_uvw;   // pack_trigram_key(u, v, w)
    float log_tg_delta; // log P_3(w | u, v) - log P_KN(w | v)
};

// Bitmask-Trie Node for Variable-Order Interpolated Witten-Bell N-gram LM (up to 7-gram)
struct CharTrieNode {
    uint32_t fail_link;
    float log_bow;
    uint32_t prob_mask;
    uint32_t prob_base;
    uint32_t ctx_mask;
    uint32_t ctx_base;
};

struct CharTrieLM {
    uint32_t V = 0;
    uint32_t max_order = 0;
    std::vector<float> root_logp;
    std::vector<uint32_t> root_ctx_child;
    std::vector<CharTrieNode> nodes;
    std::vector<float> child_logp;
    std::vector<uint32_t> ctx_children;

    inline void expand(uint32_t s, float* __restrict out_lp, uint32_t* __restrict out_ns) const {
        uint32_t chain[8];
        int d = 0;
        uint32_t cur = s;
        while (cur != 0) {
            chain[d++] = cur;
            cur = nodes[cur].fail_link;
        }
        for (uint32_t w = 0; w < V; ++w) {
            out_lp[w] = root_logp[w];
            out_ns[w] = root_ctx_child[w];
        }
        for (int i = d - 1; i >= 0; --i) {
            const CharTrieNode& nd = nodes[chain[i]];
            const float bow = nd.log_bow;
            for (uint32_t w = 0; w < V; ++w) out_lp[w] += bow;

            uint32_t pm = nd.prob_mask;
            uint32_t p_idx = nd.prob_base;
            while (pm) {
                int w = ctz32(pm);
                out_lp[w] = child_logp[p_idx++];
                pm &= (pm - 1);
            }
            uint32_t cm = nd.ctx_mask;
            uint32_t c_idx = nd.ctx_base;
            while (cm) {
                int w = ctz32(cm);
                out_ns[w] = ctx_children[c_idx++];
                cm &= (cm - 1);
            }
        }
    }

    inline float step(uint32_t s, uint32_t w, uint32_t& next_s) const {
        uint32_t chain[8];
        int d = 0;
        uint32_t cur = s;
        while (cur != 0) {
            chain[d++] = cur;
            cur = nodes[cur].fail_link;
        }
        float lp = root_logp[w];
        uint32_t ns = root_ctx_child[w];
        const uint32_t bit = 1u << w;
        for (int i = d - 1; i >= 0; --i) {
            const CharTrieNode& nd = nodes[chain[i]];
            if (nd.prob_mask & bit) {
                uint32_t off = popcnt32(nd.prob_mask & (bit - 1u));
                lp = child_logp[nd.prob_base + off];
            } else {
                lp += nd.log_bow;
            }
            if (nd.ctx_mask & bit) {
                uint32_t off = popcnt32(nd.ctx_mask & (bit - 1u));
                ns = ctx_children[nd.ctx_base + off];
            }
        }
        next_s = ns;
        return lp;
    }

    void save(FILE* fp) const {
        fwrite(&V, sizeof(uint32_t), 1, fp);
        fwrite(&max_order, sizeof(uint32_t), 1, fp);
        auto write_vec = [&](const auto& v) {
            uint64_t sz = v.size();
            fwrite(&sz, sizeof(uint64_t), 1, fp);
            if (sz) fwrite(v.data(), sizeof(v[0]), sz, fp);
        };
        write_vec(root_logp);
        write_vec(root_ctx_child);
        write_vec(nodes);
        write_vec(child_logp);
        write_vec(ctx_children);
    }

    void load(FILE* fp) {
        if (fread(&V, sizeof(uint32_t), 1, fp) != 1) abort();
        if (fread(&max_order, sizeof(uint32_t), 1, fp) != 1) abort();
        auto read_vec = [&](auto& v) {
            uint64_t sz = 0;
            if (fread(&sz, sizeof(uint64_t), 1, fp) != 1) abort();
            v.resize(sz);
            if (sz && fread(v.data(), sizeof(v[0]), sz, fp) != sz) abort();
        };
        read_vec(root_logp);
        read_vec(root_ctx_child);
        read_vec(nodes);
        read_vec(child_logp);
        read_vec(ctx_children);
    }
};

struct ModelBundle {
    std::vector<WordEntry> words;
    std::vector<uint32_t> words_by_len[MAX_WORD_LEN + 1];
    std::vector<BigramEdge> bigrams;
    std::vector<TrigramEdge> trigrams;
    CharTrieLM char_p_fwd;
    CharTrieLM char_p_rev;
    CharTrieLM char_k_fwd;
    CharTrieLM char_k_rev;

    void save(const std::string& path) const {
        FILE* fp = fopen(path.c_str(), "wb");
        if (!fp) { perror("fopen save"); abort(); }
        uint32_t magic = 0x4332334E;
        fwrite(&magic, sizeof(uint32_t), 1, fp);
        uint64_t nw = words.size();
        fwrite(&nw, sizeof(uint64_t), 1, fp);
        if (nw) fwrite(words.data(), sizeof(WordEntry), nw, fp);
        uint64_t nb = bigrams.size();
        fwrite(&nb, sizeof(uint64_t), 1, fp);
        if (nb) fwrite(bigrams.data(), sizeof(BigramEdge), nb, fp);
        uint64_t ntg = trigrams.size();
        fwrite(&ntg, sizeof(uint64_t), 1, fp);
        if (ntg) fwrite(trigrams.data(), sizeof(TrigramEdge), ntg, fp);
        char_p_fwd.save(fp);
        char_p_rev.save(fp);
        char_k_fwd.save(fp);
        char_k_rev.save(fp);
        fclose(fp);
    }

    void load(const std::string& path) {
        FILE* fp = fopen(path.c_str(), "rb");
        if (!fp) { perror("fopen load"); abort(); }
        uint32_t magic = 0;
        if (fread(&magic, sizeof(uint32_t), 1, fp) != 1 || magic != 0x4332334E) abort();
        uint64_t nw = 0;
        if (fread(&nw, sizeof(uint64_t), 1, fp) != 1) abort();
        words.resize(nw);
        if (nw && fread(words.data(), sizeof(WordEntry), nw, fp) != nw) abort();
        for (int L = 0; L <= MAX_WORD_LEN; ++L) words_by_len[L].clear();
        for (uint32_t i = 0; i < nw; ++i) {
            if (words[i].len <= MAX_WORD_LEN) words_by_len[words[i].len].push_back(i);
        }
        uint64_t nb = 0;
        if (fread(&nb, sizeof(uint64_t), 1, fp) != 1) abort();
        bigrams.resize(nb);
        if (nb && fread(bigrams.data(), sizeof(BigramEdge), nb, fp) != nb) abort();
        uint64_t ntg = 0;
        if (fread(&ntg, sizeof(uint64_t), 1, fp) != 1) abort();
        trigrams.resize(ntg);
        if (ntg && fread(trigrams.data(), sizeof(TrigramEdge), ntg, fp) != ntg) abort();
        char_p_fwd.load(fp);
        char_p_rev.load(fp);
        char_k_fwd.load(fp);
        char_k_rev.load(fp);
        fclose(fp);
    }
};


static constexpr float NEG_INF = -1e30f;

struct FastLogAddExpLUT {
    float tab[2049];
    FastLogAddExpLUT() {
        for (int i = 0; i <= 2048; ++i) {
            double x = -16.0 * (double)i / 2048.0;
            tab[i] = (float)std::log1p(std::exp(x));
        }
    }
};
static const FastLogAddExpLUT G_LAE_LUT;

static inline float logaddexp(float a, float b) {
    if (a < b) { float t = a; a = b; b = t; }
    float d = b - a;
    if (d <= -16.0f) return a;
    float fidx = d * (-128.0f);
    int idx = (int)fidx;
    float frac = fidx - (float)idx;
    return a + G_LAE_LUT.tab[idx] + frac * (G_LAE_LUT.tab[idx + 1] - G_LAE_LUT.tab[idx]);
}

struct FastBigramHash {
    struct Slot {
        uint64_t key;
        float log_boost;
        float log_tg_bo;
    };
    std::vector<Slot> table;
    uint32_t mask = 0;

    void build(const ModelBundle& mb) {
        size_t nb = mb.bigrams.size();
        uint32_t cap = 1;
        while (cap < nb * 2 + 1024) cap <<= 1;
        mask = cap - 1;
        table.assign(cap, Slot{0ULL, 0.0f, 0.0f});
        for (uint32_t u = 0; u < (uint32_t)mb.words.size(); ++u) {
            uint32_t s = mb.words[u].bg_start;
            uint32_t c = mb.words[u].bg_count;
            for (uint32_t j = 0; j < c; ++j) {
                uint32_t v = mb.bigrams[s + j].target;
                uint64_t k = ((uint64_t)(u + 1u) << 32) | v;
                uint32_t idx = (uint32_t)((k * 11400714819323198485ULL) >> 32) & mask;
                while (table[idx].key != 0ULL) idx = (idx + 1) & mask;
                table[idx] = Slot{k, mb.bigrams[s + j].log_boost, mb.bigrams[s + j].log_tg_bo};
            }
        }
    }

    inline bool find(uint32_t u, uint32_t v, float& out_boost) const {
        uint64_t k = ((uint64_t)(u + 1u) << 32) | v;
        uint32_t idx = (uint32_t)((k * 11400714819323198485ULL) >> 32) & mask;
        while (true) {
            uint64_t tk = table[idx].key;
            if (tk == k) { out_boost = table[idx].log_boost; return true; }
            if (tk == 0ULL) return false;
            idx = (idx + 1) & mask;
        }
    }

    inline bool find_ex(uint32_t u, uint32_t v, float& out_boost, float& out_tg_bo) const {
        uint64_t k = ((uint64_t)(u + 1u) << 32) | v;
        uint32_t idx = (uint32_t)((k * 11400714819323198485ULL) >> 32) & mask;
        while (true) {
            uint64_t tk = table[idx].key;
            if (tk == k) {
                out_boost = table[idx].log_boost;
                out_tg_bo = table[idx].log_tg_bo;
                return true;
            }
            if (tk == 0ULL) return false;
            idx = (idx + 1) & mask;
        }
    }
};

} // namespace c23
