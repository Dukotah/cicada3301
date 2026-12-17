#include "c23_model.hpp"
#include <iostream>
#include <fstream>
#include <unordered_map>
#include <chrono>

using namespace c23;

static std::string strip_gutenberg(const std::string& raw) {
    size_t start_idx = 0;
    for (const char* sm : {"*** START OF", "***START OF", "START OF THIS PROJECT GUTENBERG", "START OF THE PROJECT GUTENBERG"}) {
        size_t s = raw.find(sm);
        if (s != std::string::npos) {
            size_t nl = raw.find('\n', s);
            if (nl != std::string::npos) start_idx = std::max(start_idx, nl + 1);
        }
    }
    size_t end_idx = raw.size();
    for (const char* em : {"*** END OF", "***END OF", "End of the Project Gutenberg", "End of Project Gutenberg", "END OF THIS PROJECT GUTENBERG", "END OF THE PROJECT GUTENBERG"}) {
        size_t e = raw.find(em, start_idx);
        if (e != std::string::npos) end_idx = std::min(end_idx, e);
    }
    return (end_idx > start_idx) ? raw.substr(start_idx, end_idx - start_idx) : std::string();
}

static std::string fold_text_clean(const std::string& raw) {
    std::string t = strip_gutenberg(raw);
    std::string out;
    out.reserve(t.size());
    const unsigned char* p = (const unsigned char*)t.data();
    size_t n = t.size(), i = 0;
    while (i < n) {
        unsigned char c = p[i];
        if (c < 128) {
            if (c >= 'A' && c <= 'Z') out.push_back((char)(c + 32));
            else out.push_back((char)c);
            i++;
        } else if ((c & 0xE0) == 0xC0 && i + 1 < n) {
            uint32_t cp = ((c & 0x1F) << 6) | (p[i + 1] & 0x3F);
            i += 2;
            if (cp == 0xDF) { out += "ss"; }
            else if (cp == 0xE6 || cp == 0xC6) { out += "ae"; }
            else if (cp == 0xFE || cp == 0xDE || cp == 0xF0 || cp == 0xD0) { out += "th"; }
            else if (cp == 0xF8 || cp == 0xD8) { out += "oe"; }
            else if ((cp >= 0xC0 && cp <= 0xC5) || (cp >= 0xE0 && cp <= 0xE5)) out.push_back('a');
            else if (cp == 0xC7 || cp == 0xE7) out.push_back('c');
            else if ((cp >= 0xC8 && cp <= 0xCB) || (cp >= 0xE8 && cp <= 0xEB)) out.push_back('e');
            else if ((cp >= 0xCC && cp <= 0xCF) || (cp >= 0xEC && cp <= 0xEF)) out.push_back('i');
            else if (cp == 0xD1 || cp == 0xF1) out.push_back('n');
            else if ((cp >= 0xD2 && cp <= 0xD6) || (cp >= 0xF2 && cp <= 0xF6)) out.push_back('o');
            else if ((cp >= 0xD9 && cp <= 0xDC) || (cp >= 0xF9 && cp <= 0xFC)) out.push_back('u');
            else if (cp == 0xDD || cp == 0xFD || cp == 0xFF) out.push_back('y');
            else if (cp == 0x152 || cp == 0x153) out += "oe";
            else out.push_back(' ');
        } else if ((c & 0xF0) == 0xE0 && i + 2 < n) {
            uint32_t cp = ((c & 0x0F) << 12) | ((p[i + 1] & 0x3F) << 6) | (p[i + 2] & 0x3F);
            i += 3;
            if (cp == 0x2018 || cp == 0x2019) out.push_back('\'');
            else out.push_back(' ');
        } else {
            i += ((c & 0xF8) == 0xF0 && i + 3 < n) ? 4 : 1;
            out.push_back(' ');
        }
    }
    return out;
}

struct RuneVecHash {
    size_t operator()(const std::vector<uint8_t>& v) const noexcept {
        uint64_t h = 14695981039346656037ULL;
        for (uint8_t x : v) { h ^= x; h *= 1099511628211ULL; }
        return (size_t)h;
    }
};

static CharTrieLM build_char_trie(const std::vector<uint8_t>& seq, uint32_t V, uint32_t max_order) {
    const uint32_t min_prob_cnt[8] = {0, 1, 1, 1, 2, 3, 6, 10};
    const uint32_t min_ctx_cnt[8]  = {0, 1, 1, 2, 3, 6, 10, 999999999u};

    CharTrieLM lm;
    lm.V = V;
    lm.max_order = max_order;
    lm.root_logp.assign(V, 0.0f);
    lm.root_ctx_child.assign(V, 0);

    CharTrieNode root{};
    lm.nodes.push_back(root);

    std::vector<uint64_t> c1(V, 0);
    for (uint8_t x : seq) if (x < V) c1[x]++;
    double tot1 = (double)seq.size() + (double)V;
    std::vector<std::vector<float>> node_probs;
    node_probs.emplace_back(V, 0.0f);

    for (uint32_t w = 0; w < V; ++w) {
        double p = ((double)c1[w] + 1.0) / tot1;
        node_probs[0][w] = (float)p;
        lm.root_logp[w] = (float)std::log(p);
        if (max_order > 1 && c1[w] >= min_ctx_cnt[1]) {
            uint32_t id = (uint32_t)lm.nodes.size();
            lm.root_ctx_child[w] = id;
            CharTrieNode nd{};
            nd.fail_link = 0;
            lm.nodes.push_back(nd);
        }
    }

    uint32_t level_start = 1, level_end = (uint32_t)lm.nodes.size(), prev_level_start = 0;
    for (uint32_t d = 1; d < max_order && level_start < level_end; ++d) {
        uint32_t n_lvl = level_end - level_start;
        std::vector<uint32_t> trans((size_t)level_end * V, 0);
        for (uint32_t w = 0; w < V; ++w) trans[w] = lm.root_ctx_child[w];
        for (uint32_t u = 1; u < level_start; ++u) {
            uint32_t b = lm.nodes[u].fail_link;
            std::memcpy(&trans[(size_t)u * V], &trans[(size_t)b * V], V * sizeof(uint32_t));
            uint32_t cm = lm.nodes[u].ctx_mask, cb = lm.nodes[u].ctx_base;
            while (cm) {
                int w = ctz32(cm);
                trans[(size_t)u * V + w] = lm.ctx_children[cb++];
                cm &= (cm - 1);
            }
        }
        for (uint32_t u = level_start; u < level_end; ++u) {
            uint32_t b = lm.nodes[u].fail_link;
            std::memcpy(&trans[(size_t)u * V], &trans[(size_t)b * V], V * sizeof(uint32_t));
        }

        std::vector<uint32_t> counts((size_t)n_lvl * V, 0);
        uint32_t state = 0;
        const size_t N = seq.size();
        for (size_t i = 0; i < N; ++i) {
            uint8_t sym = seq[i];
            if (state >= level_start) counts[(size_t)(state - level_start) * V + sym]++;
            state = trans[(size_t)state * V + sym];
        }
        std::vector<uint32_t>().swap(trans);

        bool make_children = (d + 1 < max_order);
        node_probs.resize(level_end);

        for (uint32_t u = level_start; u < level_end; ++u) {
            const uint32_t* cu = &counts[(size_t)(u - level_start) * V];
            uint64_t C_tot = 0;
            uint32_t T_uniq = 0;
            for (uint32_t w = 0; w < V; ++w) if (cu[w] > 0) { C_tot += cu[w]; T_uniq++; }
            uint32_t b = lm.nodes[u].fail_link;
            const std::vector<float>& low = node_probs[b];
            if (make_children) node_probs[u].resize(V);

            if (C_tot == 0) {
                lm.nodes[u].log_bow = 0.0f;
                lm.nodes[u].prob_mask = 0;
                lm.nodes[u].prob_base = (uint32_t)lm.child_logp.size();
                if (make_children) node_probs[u] = low;
                continue;
            }

            uint32_t pmask = 0;
            uint64_t S_kept = 0;
            double B_kept = 0.0;
            uint32_t mp = min_prob_cnt[d + 1];
            for (uint32_t w = 0; w < V; ++w) {
                if (cu[w] >= mp) { pmask |= (1u << w); S_kept += cu[w]; B_kept += low[w]; }
            }
            double denom = (double)C_tot + (double)T_uniq;
            double C_rem = (double)(C_tot - S_kept);
            double one_minus_B = std::max(1.0 - B_kept, 1e-12);
            double bow = std::max((C_rem + (double)T_uniq * (1.0 - B_kept)) / (denom * one_minus_B), 1e-12);

            lm.nodes[u].log_bow = (float)std::log(bow);
            lm.nodes[u].prob_mask = pmask;
            lm.nodes[u].prob_base = (uint32_t)lm.child_logp.size();

            for (uint32_t w = 0; w < V; ++w) {
                double pw;
                if (pmask & (1u << w)) {
                    pw = std::max(((double)cu[w] + (double)T_uniq * (double)low[w]) / denom, 1e-12);
                    lm.child_logp.push_back((float)std::log(pw));
                } else {
                    pw = std::max(bow * (double)low[w], 1e-12);
                }
                if (make_children) node_probs[u][w] = (float)pw;
            }

            if (make_children) {
                uint32_t cmask = 0, cbase = (uint32_t)lm.ctx_children.size(), mc = min_ctx_cnt[d + 1];
                for (uint32_t w = 0; w < V; ++w) {
                    if (cu[w] >= mc) {
                        uint32_t b_child = 0;
                        if (b == 0) b_child = lm.root_ctx_child[w];
                        else if (lm.nodes[b].ctx_mask & (1u << w)) {
                            uint32_t off = popcnt32(lm.nodes[b].ctx_mask & ((1u << w) - 1u));
                            b_child = lm.ctx_children[lm.nodes[b].ctx_base + off];
                        }
                        if (b_child != 0) {
                            cmask |= (1u << w);
                            uint32_t child_id = (uint32_t)lm.nodes.size();
                            lm.ctx_children.push_back(child_id);
                            CharTrieNode cnd{};
                            cnd.fail_link = b_child;
                            lm.nodes.push_back(cnd);
                        }
                    }
                }
                lm.nodes[u].ctx_mask = cmask;
                lm.nodes[u].ctx_base = cbase;
            }
        }
        for (uint32_t u = prev_level_start; u < level_start; ++u) std::vector<float>().swap(node_probs[u]);
        prev_level_start = level_start;
        level_start = level_end;
        level_end = (uint32_t)lm.nodes.size();
    }
    return lm;
}

int main(int argc, char** argv) {
    std::string list_path = (argc > 1) ? argv[1] : "train_files.txt";
    std::string out_path  = (argc > 2) ? argv[2] : "c23_wfst_repo61.bin";

    auto t0 = std::chrono::steady_clock::now();
    std::ifstream lf(list_path);
    if (!lf) { std::cerr << "Cannot open " << list_path << "\n"; return 1; }

    const char* forbidden[] = {
        "self_reliance", "mill_on_liberty", "emerson_essays",
        "shelley_frankenstein", "virgil_aeneid_latin", "kjv.txt"
    };

    std::vector<std::string> files;
    std::string line;
    while (std::getline(lf, line)) {
        if (line.empty()) continue;
        for (const char* fb : forbidden) {
            if (line.find(fb) != std::string::npos) {
                std::cerr << "ANTI-CHEAT VIOLATION: forbidden dev/test file " << line << "\n";
                return 2;
            }
        }
        files.push_back(line);
    }

    std::vector<uint8_t> sp_fwd, ks_fwd;
    sp_fwd.reserve(41000000);
    ks_fwd.reserve(33000000);

    struct RawWordStat {
        std::vector<uint8_t> runes;
        uint64_t total_cnt = 0, sent_start_cnt = 0, period_cnt = 0, hyphen_cnt = 0;
        uint32_t doc_freq = 0, last_doc = UINT32_MAX;
    };
    std::unordered_map<std::vector<uint8_t>, uint32_t, RuneVecHash> w2id;
    std::vector<RawWordStat> raw_words;
    std::vector<uint32_t> sent_tokens;
    sent_tokens.reserve(8500000);
    const uint32_t SENT_SEP = UINT32_MAX - 1u;

    std::vector<uint8_t> rbuf, doc_k_runes;
    std::string doc_letters;
    uint64_t total_word_tokens = 0, total_sents = 0;

    for (uint32_t doc_idx = 0; doc_idx < (uint32_t)files.size(); ++doc_idx) {
        std::ifstream in(files[doc_idx], std::ios::binary);
        if (!in) { std::cerr << "Missing file: " << files[doc_idx] << "\n"; return 1; }
        std::string raw((std::istreambuf_iterator<char>(in)), std::istreambuf_iterator<char>());
        std::string clean = fold_text_clean(raw);

        doc_letters.clear();
        doc_letters.reserve(clean.size());
        std::vector<uint32_t> cur_sent;
        std::string cur_w;

        auto flush_word = [&]() {
            if (cur_w.empty()) return;
            eng_to_idx_ascii(cur_w.data(), (int)cur_w.size(), rbuf);
            if (!rbuf.empty()) {
                for (uint8_t r : rbuf) sp_fwd.push_back(r);
                sp_fwd.push_back(SP_SYM);
                doc_letters += cur_w;
                total_word_tokens++;
                if ((int)rbuf.size() <= MAX_WORD_LEN) {
                    auto it = w2id.find(rbuf);
                    uint32_t id;
                    if (it == w2id.end()) {
                        id = (uint32_t)raw_words.size();
                        w2id.emplace(rbuf, id);
                        RawWordStat st; st.runes = rbuf;
                        raw_words.push_back(std::move(st));
                    } else id = it->second;
                    raw_words[id].total_cnt++;
                    if (raw_words[id].last_doc != doc_idx) { raw_words[id].last_doc = doc_idx; raw_words[id].doc_freq++; }
                    cur_sent.push_back(id);
                } else cur_sent.push_back(UINT32_MAX);
            }
            cur_w.clear();
        };

        auto flush_sent = [&]() {
            if (cur_sent.empty()) return;
            if (cur_sent.front() != UINT32_MAX) raw_words[cur_sent.front()].sent_start_cnt++;
            for (size_t j = 0; j + 1 < cur_sent.size(); ++j)
                if (cur_sent[j] != UINT32_MAX) raw_words[cur_sent[j]].hyphen_cnt++;
            if (cur_sent.back() != UINT32_MAX) raw_words[cur_sent.back()].period_cnt++;
            for (uint32_t tok : cur_sent) sent_tokens.push_back(tok);
            sent_tokens.push_back(SENT_SEP);
            total_sents++;
            cur_sent.clear();
        };

        const size_t n = clean.size();
        size_t i = 0;
        while (i < n) {
            char c = clean[i];
            if (c >= 'a' && c <= 'z') { cur_w.push_back(c); i++; }
            else if (c == '\'' && !cur_w.empty() && i + 1 < n && clean[i + 1] >= 'a' && clean[i + 1] <= 'z') { i++; }
            else { flush_word(); if (c == '.' || c == '!' || c == '?') flush_sent(); i++; }
        }
        flush_word();
        flush_sent();

        eng_to_idx_ascii(doc_letters.data(), (int)doc_letters.size(), doc_k_runes);
        ks_fwd.insert(ks_fwd.end(), doc_k_runes.begin(), doc_k_runes.end());
    }

    uint32_t raw_NW = (uint32_t)raw_words.size();
    std::vector<uint32_t> perm;
    perm.reserve(raw_NW);
    for (uint32_t i = 0; i < raw_NW; ++i) {
        const auto& rw = raw_words[i];
        if (rw.runes.size() == 1) {
            uint8_t r0 = rw.runes[0];
            if (r0 != 24 && r0 != 10 && r0 != 3 && rw.total_cnt < 50) continue;
        }
        if (rw.total_cnt >= 2 || rw.doc_freq >= 2) {
            perm.push_back(i);
        } else {
            int L = (int)rw.runes.size();
            if (L <= 3) continue;
            bool classical_hapax = false;
            if (L >= 5 && rw.runes[L-3] == 10 && rw.runes[L-2] == 1 && rw.runes[L-1] == 15) classical_hapax = true;
            if (L >= 5 && rw.runes[L-2] == 25) classical_hapax = true;
            if (L >= 5 && rw.runes[L-1] == 25) classical_hapax = true;
            if (!classical_hapax) perm.push_back(i);
        }
    }
    std::sort(perm.begin(), perm.end(), [&](uint32_t a, uint32_t b) {
        if (raw_words[a].total_cnt != raw_words[b].total_cnt) return raw_words[a].total_cnt > raw_words[b].total_cnt;
        return raw_words[a].runes < raw_words[b].runes;
    });
    uint32_t NW = (uint32_t)perm.size();
    std::vector<uint32_t> old2new(raw_NW, UINT32_MAX);
    for (uint32_t i = 0; i < NW; ++i) old2new[perm[i]] = i;

    ModelBundle bundle;
    bundle.words.resize(NW);

    double gt_sum = 0.0;
    std::vector<double> eff_uni_cnt(NW, 0.0);
    for (uint32_t ni = 0; ni < NW; ++ni) {
        uint64_t c = raw_words[perm[ni]].total_cnt;
        double ec = (c == 1) ? 0.42 : ((c == 2) ? 1.40 : ((double)c - 0.25));
        eff_uni_cnt[ni] = ec;
        gt_sum += ec;
    }

    double tot_sents_smooth = (double)total_sents + 0.05 * (double)NW;
    uint64_t tot_periods = 0, tot_hyphens = 0;
    for (const auto& rw : raw_words) { tot_periods += rw.period_cnt; tot_hyphens += rw.hyphen_cnt; }
    double base_p_period = (double)tot_periods / (double)(tot_periods + tot_hyphens);
    double base_p_hyphen = 1.0 - base_p_period;

    std::vector<double> p_uni(NW, 0.0);
    for (uint32_t ni = 0; ni < NW; ++ni) {
        const auto& rw = raw_words[perm[ni]];
        WordEntry& we = bundle.words[ni];
        std::memset(&we, 0, sizeof(WordEntry));
        we.len = (uint8_t)rw.runes.size();
        std::memcpy(we.runes, rw.runes.data(), we.len);

        double pu = eff_uni_cnt[ni] / gt_sum;
        p_uni[ni] = pu;
        we.log_uni = (float)std::log(pu);

        double ps_emp = ((double)rw.sent_start_cnt + 0.05) / tot_sents_smooth;
        we.log_sent_start = (float)std::log(0.85 * ps_emp + 0.15 * pu);

        double w_per = ((double)rw.period_cnt + 4.0 * base_p_period) / ((double)(rw.period_cnt + rw.hyphen_cnt) + 4.0);
        w_per = 0.88 * w_per + 0.12 * base_p_period;
        we.log_period_bonus = (float)std::log(w_per / base_p_period);
        we.log_hyphen_bonus = (float)std::log((1.0 - w_per) / base_p_hyphen);
    }
    std::vector<double>().swap(eff_uni_cnt);
    std::vector<RawWordStat>().swap(raw_words);
    w2id.clear();

    // 1) Calibrated Kneser-Ney Bigram Pass (caps rare-word continuation inflation <= 1.15x p_uni!)
    const uint32_t N_BUCKETS = 16;
    std::vector<double> C_eff(NW, 0.0), left_ctx_w(NW, 0.0);
    std::vector<std::vector<BigramEdge>> per_word_edges(NW);

    for (uint32_t b = 0; b < N_BUCKETS; ++b) {
        std::vector<uint64_t> raw_edges;
        raw_edges.reserve(1900000);
        size_t s0 = 0;
        const size_t ST = sent_tokens.size();
        while (s0 < ST) {
            size_t s1 = s0;
            while (s1 < ST && sent_tokens[s1] != SENT_SEP) s1++;
            for (size_t i = s0; i + 1 < s1; ++i) {
                if (sent_tokens[i] == UINT32_MAX || sent_tokens[i + 1] == UINT32_MAX) continue;
                uint32_t u = old2new[sent_tokens[i]], v = old2new[sent_tokens[i + 1]];
                if (u == UINT32_MAX || v == UINT32_MAX) continue;
                if ((u & 15u) == b) raw_edges.push_back(((uint64_t)u << 32) | ((uint64_t)v << 8) | 80ULL);
                if ((v & 15u) == b) raw_edges.push_back(((uint64_t)v << 32) | ((uint64_t)u << 8) | 8ULL);
                if (i + 2 < s1 && sent_tokens[i + 2] != UINT32_MAX) {
                    uint32_t w2 = old2new[sent_tokens[i + 2]];
                    if (w2 != UINT32_MAX && (u & 15u) == b) raw_edges.push_back(((uint64_t)u << 32) | ((uint64_t)w2 << 8) | 10ULL);
                }
                if (i + 3 < s1 && sent_tokens[i + 3] != UINT32_MAX) {
                    uint32_t w3 = old2new[sent_tokens[i + 3]];
                    if (w3 != UINT32_MAX && (u & 15u) == b) raw_edges.push_back(((uint64_t)u << 32) | ((uint64_t)w3 << 8) | 2ULL);
                }
            }
            s0 = s1 + 1;
        }
        std::sort(raw_edges.begin(), raw_edges.end());

        size_t i = 0, m = raw_edges.size();
        while (i < m) {
            uint64_t uv = raw_edges[i] >> 8, wsum = 0;
            while (i < m && (raw_edges[i] >> 8) == uv) { wsum += (raw_edges[i] & 0xFFULL); i++; }
            uint32_t u = (uint32_t)(uv >> 24), v = (uint32_t)(uv & 0xFFFFFFULL);
            double w_eff = 0.01 * (double)wsum;
            C_eff[u] += w_eff;
            if (w_eff >= 0.78) {
                left_ctx_w[v] += std::min(w_eff, 1.0);
                per_word_edges[u].push_back(BigramEdge{v, (float)w_eff, 0.0f});
            }
        }
    }

    double sum_left_ctx = 0.0;
    for (uint32_t v = 0; v < NW; ++v) sum_left_ctx += left_ctx_w[v];
    std::vector<double> p_cont(NW, 0.0);
    double p_cont_sum = 0.0;
    for (uint32_t v = 0; v < NW; ++v) {
        double raw_pc = (left_ctx_w[v] > 0.0) ? (left_ctx_w[v] / sum_left_ctx) : p_uni[v];
        // Blend with unigram and cap rare-word continuation inflation <= 1.15x p_uni[v] (zero hapax inflation!)
        double blended = 0.80 * raw_pc + 0.20 * p_uni[v];
        p_cont[v] = std::min(blended, 1.15 * p_uni[v]);
        p_cont_sum += p_cont[v];
    }
    for (uint32_t v = 0; v < NW; ++v) {
        p_cont[v] /= p_cont_sum;
        bundle.words[v].log_kn_ratio = (float)std::log(std::max(p_cont[v] / p_uni[v], 1e-12));
    }
    std::vector<double>().swap(left_ctx_w);

    size_t total_bg_kept = 0;
    for (uint32_t u = 0; u < NW; ++u) total_bg_kept += per_word_edges[u].size();
    bundle.bigrams.reserve(total_bg_kept);

    for (uint32_t u = 0; u < NW; ++u) {
        WordEntry& we = bundle.words[u];
        we.bg_start = (uint32_t)bundle.bigrams.size();
        we.bg_count = (uint32_t)per_word_edges[u].size();
        if (C_eff[u] < 1e-9) { we.log_bo = 0.0f; continue; }

        double S_disc = 0.0;
        for (const auto& e : per_word_edges[u]) {
            double wf = (double)e.log_boost;
            double D = (wf < 1.5) ? 0.42 : 0.65;
            S_disc += std::max(wf - D, 0.05);
        }
        double denom = C_eff[u] + 2.0;
        double lam_bo = std::max((C_eff[u] - S_disc + 2.0) / denom, 1e-8);
        we.log_bo = (float)std::log(lam_bo);

        for (auto e : per_word_edges[u]) {
            double wf = (double)e.log_boost;
            double D = (wf < 1.5) ? 0.42 : 0.65;
            double disc = std::max(wf - D, 0.05);
            double p_cond = (disc / denom) + lam_bo * p_cont[e.target];
            e.log_boost = (float)std::log(std::max(p_cond / p_uni[e.target], 1e-12));
            e.log_tg_bo = 0.0f;
            bundle.bigrams.push_back(e);
        }
        std::vector<BigramEdge>().swap(per_word_edges[u]);
    }

    // 2) Light-Edit Damped Jelinek-Mercer Trigrams (lam_tot <= 0.26 so drop/swap pairs never get slammed!)
    const uint32_t TG_MAX_UV = std::min(NW, 20000u);
    const uint32_t TG_MAX_W  = std::min(NW, 45000u);
    uint32_t bg_hcap = 1;
    while (bg_hcap < bundle.bigrams.size() * 2 + 1024) bg_hcap <<= 1;
    uint32_t bg_hmask = bg_hcap - 1;
    std::vector<uint64_t> bg_hkey(bg_hcap, 0ULL);
    std::vector<uint32_t> bg_hval(bg_hcap, 0u);
    for (uint32_t u = 0; u < NW; ++u) {
        uint32_t s = bundle.words[u].bg_start, c = bundle.words[u].bg_count;
        for (uint32_t j = 0; j < c; ++j) {
            uint32_t v = bundle.bigrams[s + j].target;
            uint64_t k = ((uint64_t)(u + 1u) << 32) | v;
            uint32_t h = (uint32_t)((k * 11400714819323198485ULL) >> 32) & bg_hmask;
            while (bg_hkey[h] != 0ULL) h = (h + 1) & bg_hmask;
            bg_hkey[h] = k; bg_hval[h] = s + j;
        }
    }
    auto find_bg_idx = [&](uint32_t u, uint32_t v) -> int32_t {
        uint64_t k = ((uint64_t)(u + 1u) << 32) | v;
        uint32_t h = (uint32_t)((k * 11400714819323198485ULL) >> 32) & bg_hmask;
        while (true) {
            if (bg_hkey[h] == k) return (int32_t)bg_hval[h];
            if (bg_hkey[h] == 0ULL) return -1;
            h = (h + 1) & bg_hmask;
        }
    };

    bundle.trigrams.reserve(2200000);
    for (uint32_t tb = 0; tb < 8; ++tb) {
        std::vector<uint64_t> raw_tg;
        raw_tg.reserve(2400000);
        auto emit_tg = [&](uint32_t u, uint32_t v, uint32_t w, uint64_t wt) {
            if (u >= TG_MAX_UV || v >= TG_MAX_UV || w >= TG_MAX_W || (u & 7u) != tb) return;
            if (find_bg_idx(u, v) < 0) return;
            uint64_t uvw = ((uint64_t)u << 34) | ((uint64_t)v << 17) | (uint64_t)w;
            raw_tg.push_back((uvw << 8) | wt);
        };

        size_t s0 = 0;
        const size_t ST = sent_tokens.size();
        while (s0 < ST) {
            size_t s1 = s0;
            while (s1 < ST && sent_tokens[s1] != SENT_SEP) s1++;
            for (size_t i = s0; i + 2 < s1; ++i) {
                uint32_t r0 = sent_tokens[i], r1 = sent_tokens[i+1], r2 = sent_tokens[i+2];
                if (r0 == UINT32_MAX || r1 == UINT32_MAX || r2 == UINT32_MAX) continue;
                uint32_t a = old2new[r0], b = old2new[r1], c = old2new[r2];
                if (a == UINT32_MAX || b == UINT32_MAX || c == UINT32_MAX) continue;
                emit_tg(a, b, c, 74ULL);
                emit_tg(a, c, b, 8ULL);
                emit_tg(b, a, c, 8ULL);
                if (i + 3 < s1 && sent_tokens[i+3] != UINT32_MAX) {
                    uint32_t d = old2new[sent_tokens[i+3]];
                    if (d != UINT32_MAX) { emit_tg(a, b, d, 5ULL); emit_tg(a, c, d, 5ULL); }
                }
            }
            s0 = s1 + 1;
        }
        std::sort(raw_tg.begin(), raw_tg.end());

        size_t i = 0, m = raw_tg.size();
        while (i < m) {
            uint64_t uv_prefix = (raw_tg[i] >> 25);
            uint32_t u = (uint32_t)(uv_prefix >> 17), v = (uint32_t)(uv_prefix & 0x1FFFFULL);
            int32_t bg_idx = find_bg_idx(u, v);

            double C_tg = 0.0, S_tg_kept = 0.0;
            std::vector<std::pair<uint32_t, double>> kept_w;
            while (i < m && (raw_tg[i] >> 25) == uv_prefix) {
                uint64_t uvw = (raw_tg[i] >> 8), wsum = 0;
                while (i < m && (raw_tg[i] >> 8) == uvw) { wsum += (raw_tg[i] & 0xFFULL); i++; }
                double wf = 0.01 * (double)wsum;
                C_tg += wf;
                uint32_t w = (uint32_t)(uvw & 0x1FFFFULL);
                if (wf >= 1.15 || (wf >= 0.72 && w < 18000u)) {
                    S_tg_kept += wf;
                    kept_w.emplace_back(w, wf);
                }
            }
            if (bg_idx >= 0 && !kept_w.empty() && C_tg > 1e-6) {
                // Damped Jelinek-Mercer trigram weight <= 0.26 (preserves >= 74% mass for light_edit drops/swaps!)
                double lam_tot = 0.26 * (C_tg / (C_tg + 15.0));
                double lam_kept = lam_tot * (S_tg_kept / C_tg);
                double one_minus_lam = std::max(1.0 - lam_kept, 0.72);
                bundle.bigrams[bg_idx].log_tg_bo = (float)std::log(one_minus_lam);
                for (const auto& kw : kept_w) {
                    uint32_t w = kw.first;
                    int32_t vw_idx = find_bg_idx(v, w);
                    double p_kn_vw = (vw_idx >= 0)
                        ? (p_uni[w] * std::exp((double)bundle.bigrams[vw_idx].log_boost))
                        : (std::exp((double)bundle.words[v].log_bo) * p_cont[w]);
                    p_kn_vw = std::max(p_kn_vw, 1e-12);
                    double p3 = one_minus_lam * p_kn_vw + lam_tot * (kw.second / C_tg);
                    float tg_delta = (float)std::log(std::max(p3 / p_kn_vw, 1e-6));
                    bundle.trigrams.push_back(TrigramEdge{pack_trigram_key(u, v, w), tg_delta});
                }
            }
        }
    }
    std::vector<uint32_t>().swap(sent_tokens);
    std::vector<uint64_t>().swap(bg_hkey);
    std::vector<uint32_t>().swap(bg_hval);

    std::cout << "Built Calibrated KN + Damped-Trigram WordLM: " << NW << " words, "
              << bundle.bigrams.size() << " KN bigrams, "
              << bundle.trigrams.size() << " light_edit trigrams.\n";

    bundle.char_p_fwd = build_char_trie(sp_fwd, 30, 7);
    std::reverse(sp_fwd.begin(), sp_fwd.end());
    bundle.char_p_rev = build_char_trie(sp_fwd, 30, 7);
    std::vector<uint8_t>().swap(sp_fwd);

    bundle.char_k_fwd = build_char_trie(ks_fwd, 29, 7);
    std::reverse(ks_fwd.begin(), ks_fwd.end());
    bundle.char_k_rev = build_char_trie(ks_fwd, 29, 7);
    std::vector<uint8_t>().swap(ks_fwd);

    bundle.save(out_path);
    std::cout << "Saved model bundle to " << out_path << " in "
              << std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count() << " s.\n";
    return 0;
}
