"""Self-contained builder for C23 OpenMP+GPT-2 binary language model (C23M v4 format)
and homograph lexicon JSON (`c23_models_en_v5.bin` + `c23_lexicon_homographs.json`).

Builds from scratch in a single pass with zero intermediate files:
  - Defaults to the repository's 61 non-dev prose texts (`../wfst_cpu/train_files.txt`),
    plus any optional extra public-domain `.txt` directory passed via `--corpus-dir`.
  - Programmatically enforces 0 15-word shingle overlap against `_heavy.DEV_ENGLISH`.
  - Augments lexicon with regular English morphological inflections and (if `transformers`
    is installed) clean alphabetic `gpt2-medium` vocabulary words.
"""
import argparse
import collections
import glob
import json
import math
import os
import struct
import sys
import time

import numpy as np

WORK = os.path.dirname(os.path.abspath(__file__))


def find_repo_root(start: str) -> str:
    env_root = os.environ.get("CICADA3301_ROOT")
    if env_root and os.path.exists(os.path.join(env_root, "challenges", "c23_running_key.py")):
        return os.path.abspath(env_root)
    cur = os.path.abspath(start)
    for _ in range(8):
        if os.path.exists(os.path.join(cur, "challenges", "c23_running_key.py")):
            return cur
        cur = os.path.dirname(cur)
    raise RuntimeError("Could not locate cicada3301 root; set CICADA3301_ROOT.")


REPO = find_repo_root(WORK)
sys.path.insert(0, os.path.join(REPO, "challenges"))
import _heavy as H  # noqa: E402
import c23_running_key as C23  # noqa: E402
import skipdecode as sk  # noqa: E402

N, SP = 29, 29
SINGLE_TOKENS = [t for t in H.GP_TOKENS if len(t) == 1]
LET22_STR = "".join(SINGLE_TOKENS)
LET22_IDX = {ch: i for i, ch in enumerate(LET22_STR)}
RUNE_TO_LET22 = [[LET22_IDX[ch] for ch in H.GP_TOKENS[r]] for r in range(N)]
FORBIDDEN_KEY_BIGRAMS = [(16, 8), (18, 3), (9, 6), (3, 18), (24, 18), (10, 24), (18, 24)]

VALID_1LET_22 = {"A", "I", "O"}
VALID_1RUNE_GP = {(24,), (10,), (3,)}
VOWELS_22 = set("AEIOUY")
VOWELS_EN = set("aeiouy")
ALLOWED_CONSONANT_SHORT = {"MR", "MRS", "DR", "ST"}
ROMAN_NOISE_22 = {
    "II", "III", "IU", "UI", "UII", "UIII", "IX", "XI", "XII", "XIII", "XIU", "XU", "XUI", "XUII",
    "XX", "XXI", "XXII", "XXU", "XXX", "XL", "LX", "LXX", "XC", "CC", "CCC", "CD", "DC", "CM", "MC", "MM",
}
EXCLUDE_SUBSTR = (
    "self_reliance", "emerson", "on_liberty", "mill_", "frankenstein", "shelley",
    "cicada", "lp1_", "lp2_", "solved", "virgil", "aeneid", "latin_", "welsh", "mabinogion",
    "kjv", "douay", "rheims",
)


def strip_gutenberg_strict(raw: str) -> str:
    start_idx = 0
    for sm in ("*** START OF", "***START OF", "START OF THIS PROJECT GUTENBERG", "START OF THE PROJECT GUTENBERG"):
        pos = raw.find(sm)
        if pos >= 0:
            nl = raw.find("\n", pos)
            if nl >= 0:
                start_idx = max(start_idx, nl + 1)
    end_idx = len(raw)
    for em in ("*** END OF", "***END OF", "End of the Project Gutenberg", "End of Project Gutenberg", "END OF THIS PROJECT GUTENBERG", "END OF THE PROJECT GUTENBERG"):
        pos = raw.find(em, start_idx)
        if pos >= 0:
            end_idx = min(end_idx, pos)
    return raw[start_idx:end_idx] if end_idx > start_idx else ""


def build_forbidden_15shingles() -> set[tuple[str, ...]]:
    forb: set[tuple[str, ...]] = set()
    sources = list(H.DEV_ENGLISH) + [C23.DEV_LATIN, C23.DEV_KJV]
    for rel in sources:
        fp = H.repo_path(rel)
        if os.path.exists(fp):
            txt = strip_gutenberg_strict(H.read_text(rel))
            ws = [w.replace("'", "") for s in C23.sentences(txt) for w in s]
            for i in range(max(0, len(ws) - 14)):
                forb.add(tuple(ws[i : i + 15]))
    sp_json = os.path.join(REPO, "liber-primus", "SOLVED-PAGES.json")
    if os.path.exists(sp_json):
        raw_sp = open(sp_json, "r", encoding="utf-8", errors="ignore").read()
        ws = [w.replace("'", "") for s in C23.sentences(raw_sp) for w in s]
        for i in range(max(0, len(ws) - 14)):
            forb.add(tuple(ws[i : i + 15]))
    return forb


def scrub_clean_sentences(raw_text: str, forb: set[tuple[str, ...]]) -> list[list[str]]:
    sents = [[w for w in s if w] for s in C23.sentences(strip_gutenberg_strict(raw_text))]
    for _ in range(4):
        flat, s_idx = [], []
        for si, s in enumerate(sents):
            for w in s:
                flat.append(w.replace("'", ""))
                s_idx.append(si)
        bad = set()
        for i in range(max(0, len(flat) - 14)):
            if tuple(flat[i : i + 15]) in forb:
                bad.update(s_idx[i : i + 15])
        if not bad:
            break
        sents = [s for si, s in enumerate(sents) if si not in bad]
    return sents


def fold_word_22(w: str) -> str:
    s = w.replace("'", "").upper().replace("V", "U").replace("K", "C").replace("Q", "C").replace("Z", "S")
    return "".join(ch for ch in s if ch in LET22_IDX)


def generate_regular_inflections(stem: str) -> list[str]:
    if len(stem) < 4 or not stem.isalpha():
        return []
    forms = [stem + "s", stem + "ly", stem + "er", stem + "ers"]
    if stem.endswith("y") and stem[-2] not in "aeiou":
        b = stem[:-1]
        forms.extend([b + "ies", b + "ied", b + "ier", b + "iest", stem + "ing"])
    elif stem.endswith("e"):
        forms.extend([stem + "d", stem + "r", stem + "th", stem + "st", stem[:-1] + "ing"])
    elif stem.endswith(("s", "x", "z", "ch", "sh")):
        forms.extend([stem + "es", stem + "ed", stem + "eth", stem + "est", stem + "ing"])
    else:
        forms.extend([stem + "ed", stem + "eth", stem + "est", stem + "ing"])
    return [w for w in forms if 4 <= len(w) <= 22]


def optional_gpt2_words() -> list[str]:
    try:
        from transformers import AutoTokenizer
        try:
            tok = AutoTokenizer.from_pretrained("gpt2-medium", local_files_only=True)
        except OSError:
            tok = AutoTokenizer.from_pretrained("gpt2-medium", local_files_only=False)
        return sorted({k[1:].lower() for k in tok.get_vocab() if k.startswith("Ġ") and k[1:].isalpha() and 3 <= len(k[1:]) <= 22})
    except Exception:
        return []


def collect_clean_files(train_list: str | None, corpus_dir: str | None) -> list[str]:
    cands = []
    if train_list and train_list != "NONE" and os.path.exists(train_list):
        for ln in open(train_list, "r", encoding="utf-8"):
            ln = ln.strip()
            if ln:
                fp = ln if os.path.isabs(ln) else os.path.join(REPO, ln)
                if os.path.exists(fp):
                    cands.append(fp)
        for rel in ("data/pride.txt", "data/moby.txt", "data/war.txt", "data/keys/campaign12/walden.txt"):
            fp = H.repo_path(rel)
            if os.path.exists(fp):
                cands.append(fp)
    if corpus_dir and os.path.isdir(corpus_dir):
        cands.extend(sorted(glob.glob(os.path.join(corpus_dir, "*.txt"))))

    seen, clean = set(), []
    for fp in cands:
        bn = os.path.basename(fp).lower()
        if any(bad in bn for bad in EXCLUDE_SUBSTR):
            continue
        raw = open(fp, "rb").read()
        if len(raw) < 12000:
            continue
        txt = strip_gutenberg_strict(raw.decode("utf-8", errors="replace"))
        full_w = [w.replace("'", "") for s in C23.sentences(txt) for w in s]
        if len(full_w) < 1000:
            continue
        sig = tuple(full_w[60:90])
        if sig in seen:
            continue
        seen.add(sig)
        clean.append(fp)
    return clean


def build_trie_arrays(word_logps: list[tuple[str, float]]):
    children, wlp = [[-1] * 22], [-1e9]
    for w22, lp in word_logps:
        node = 0
        for ch in w22:
            ci = LET22_IDX[ch]
            nxt = children[node][ci]
            if nxt < 0:
                nxt = len(children)
                children[node][ci] = nxt
                children.append([-1] * 22)
                wlp.append(-1e9)
            node = nxt
        if lp > wlp[node]:
            wlp[node] = lp
    return np.asarray(children, dtype=np.int32), np.asarray(wlp, dtype=np.float32)


def pack_u64_hash_table(keys_plus1: np.ndarray, float_vals: np.ndarray) -> np.ndarray:
    cap = 1 << 20
    while cap < max(1 << 20, int(len(keys_plus1) / 0.56) + 1):
        cap <<= 1
    shift, mask = 64 - int(math.log2(cap)), cap - 1
    table = np.zeros(cap, dtype=np.uint64)
    q = np.clip(np.rint(float_vals * 1024.0), -32767, 32767).astype(np.int16).view(np.uint16).astype(np.uint64)
    kp = keys_plus1.astype(np.uint64)
    entries = (q << np.uint64(48)) | (kp & np.uint64(0xFFFFFFFFFFFF))
    for k1, entry in zip(kp.tolist(), entries.tolist()):
        h = ((k1 * 0x9E3779B97F4A7C15) & 0xFFFFFFFFFFFFFFFF) >> shift
        while table[h] != 0:
            h = (h + 1) & mask
        table[h] = entry
    return table


def lookup_packed_vec(table: np.ndarray, qk_plus1: np.ndarray, fallback: np.ndarray) -> np.ndarray:
    cap = len(table)
    shift, mask = 64 - int(math.log2(cap)), np.uint64(cap - 1)
    qk = qk_plus1.astype(np.uint64)
    h = (qk * np.uint64(0x9E3779B97F4A7C15)) >> np.uint64(shift)
    out, undone = fallback.copy(), np.arange(len(qk), dtype=np.int64)
    while len(undone) > 0:
        slots = table[h[undone]]
        empty = slots == 0
        hit = (~empty) & ((slots & np.uint64(0xFFFFFFFFFFFF)) == qk[undone])
        if np.any(hit):
            raw_u16 = (slots[hit] >> np.uint64(48)).astype(np.uint16)
            out[undone[hit]] = raw_u16.view(np.int16).astype(np.float64) / 1024.0
        undone = undone[(~empty) & (~hit)]
        if len(undone) > 0:
            h[undone] = (h[undone] + np.uint64(1)) & mask
    return out


def build_dense_wb5(seq: np.ndarray, V: int) -> np.ndarray:
    uni = np.bincount(seq, minlength=V).astype(np.float64) + 1.0
    P = uni / uni.sum()
    L = len(seq)
    for o in range(2, 6):
        n_g = L - o + 1
        idx = np.zeros(n_g, dtype=np.int64)
        for k in range(o):
            idx = idx * V + seq[k : k + n_g]
        c = np.bincount(idx, minlength=V ** o).reshape(V ** (o - 1), V).astype(np.float64)
        ch, T = c.sum(1, keepdims=True), (c > 0).sum(1, keepdims=True).astype(np.float64)
        low = np.tile(P.reshape(-1, V) if o > 2 else P.reshape(1, V), (V, 1))
        P = np.where(np.repeat(ch[:, 0], V) > 0, ((c + T * low) / np.maximum(ch + T, 1e-12)).reshape(-1), low.reshape(-1))
    return np.log(np.maximum(P, 1e-12)).astype(np.float32)


def build_order6_and_7_packed(seq: np.ndarray, lm5: np.ndarray, V: int, min_c6: int, min_c7: int, forb=None):
    L, V4, V5 = len(seq), V ** 4, V ** 5
    n6 = L - 5
    idx6 = np.zeros(n6, dtype=np.int64)
    for k in range(6):
        idx6 = idx6 * V + seq[k : k + n6]
    u6, c6 = np.unique(idx6, return_counts=True)
    del idx6
    h5_all, w6_all = u6 // V, (u6 % V).astype(np.int64)
    uh5, inv5 = np.unique(h5_all, return_inverse=True)
    C5, T5 = np.bincount(inv5, weights=c6).astype(np.float64), np.bincount(inv5).astype(np.float64)
    m6 = c6 >= min_c6
    ru6, rc6, rinv5, rh5, rw6 = u6[m6], c6[m6].astype(np.float64), inv5[m6], h5_all[m6], w6_all[m6]
    p5_r = np.exp(lm5[(rh5 % V4) * V + rw6].astype(np.float64))
    lp6 = np.log(np.maximum((rc6 + T5[rinv5] * p5_r) / (C5[rinv5] + T5[rinv5]), 1e-12))
    if forb:
        for a, b in forb:
            lp6[((rh5 % V) == a) & (rw6 == b)] = -30.0
    act5, comp5 = np.unique(rinv5, return_inverse=True)
    bo6 = np.log(np.maximum(1.0 - np.bincount(comp5, weights=np.exp(lp6)), 1e-9) / np.maximum(1.0 - np.bincount(comp5, weights=p5_r), 1e-9))
    t6v, t6b = pack_u64_hash_table(ru6 + 1, lp6), pack_u64_hash_table(uh5[act5] + 1, bo6)

    n7 = L - 6
    idx7 = np.zeros(n7, dtype=np.int64)
    for k in range(7):
        idx7 = idx7 * V + seq[k : k + n7]
    u7, c7 = np.unique(idx7, return_counts=True)
    del idx7
    h6_all, w7_all = u7 // V, (u7 % V).astype(np.int64)
    uh6, inv6 = np.unique(h6_all, return_inverse=True)
    C6, T6 = np.bincount(inv6, weights=c7).astype(np.float64), np.bincount(inv6).astype(np.float64)
    m7 = c7 >= min_c7
    ru7, rc7, rinv6, rh6, rw7 = u7[m7], c7[m7].astype(np.float64), inv6[m7], h6_all[m7], w7_all[m7]
    sh5 = rh6 % V5
    base5 = lm5[(sh5 % V4) * V + rw7].astype(np.float64)
    bo5_v = lookup_packed_vec(t6b, sh5 + 1, np.zeros(len(sh5), dtype=np.float64))
    p6_for_7 = np.exp(lookup_packed_vec(t6v, sh5 * V + rw7 + 1, base5 + bo5_v))
    lp7 = np.log(np.maximum((rc7 + T6[rinv6] * p6_for_7) / (C6[rinv6] + T6[rinv6]), 1e-12))
    if forb:
        for a, b in forb:
            lp7[((rh6 % V) == a) & (rw7 == b)] = -30.0
    act6, comp6 = np.unique(rinv6, return_inverse=True)
    bo7 = np.log(np.maximum(1.0 - np.bincount(comp6, weights=np.exp(lp7)), 1e-9) / np.maximum(1.0 - np.bincount(comp6, weights=p6_for_7), 1e-9))
    return t6v, t6b, pack_u64_hash_table(ru7 + 1, lp7), pack_u64_hash_table(uh6[act6] + 1, bo7)


def main():
    ap = argparse.ArgumentParser(description="Build C23 OpenMP+GPT-2 language model from clean public-domain texts")
    ap.add_argument("--train-list", default=os.path.join(WORK, "..", "wfst_cpu", "train_files.txt"))
    ap.add_argument("--corpus-dir", default=os.environ.get("C23_CORPUS_DIR", ""))
    ap.add_argument("--out-bin", default=os.path.join(WORK, "c23_models_en_clean_v2.bin"))
    ap.add_argument("--out-homo", default=os.path.join(WORK, "c23_lexicon_homographs_v2.json"))
    a = ap.parse_args()

    t0 = time.time()
    forb_shingles = build_forbidden_15shingles()
    files = collect_clean_files(a.train_list, a.corpus_dir or None)
    print(f"[build-c23] Training on {len(files)} clean public-domain books (enforcing 0/0 15-shingle overlap)...", flush=True)

    w_idx, w_f22 = {}, {}
    gp_cnt, gp_ss, f22_cnt, surf_cnt = collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter()
    gp_surf = collections.defaultdict(collections.Counter)
    f22_surf = collections.defaultdict(collections.Counter)
    sp_chunks, ks_chunks, all_sents = [], [], []

    for fp in files:
        raw_txt = open(fp, "rb").read().decode("utf-8", errors="replace")
        doc_s, doc_sp, doc_let = [], [], []
        for s in scrub_clean_sentences(raw_txt, forb_shingles):
            gs = []
            for wi, w in enumerate(s):
                wc = w.replace("'", "")
                gt = w_idx.get(wc)
                if gt is None:
                    gt = tuple(C23.word_idx(wc))
                    w_idx[wc], w_f22[wc] = gt, fold_word_22(wc)
                if not gt or len(gt) > 24:
                    continue
                gp_cnt[gt] += 1
                surf_cnt[wc.lower()] += 1
                if wi == 0:
                    gp_ss[gt] += 1
                if len(gp_surf[gt]) < 6 or w in gp_surf[gt]:
                    gp_surf[gt][w] += 1
                f22 = w_f22[wc]
                if 1 <= len(f22) <= 24:
                    f22_cnt[f22] += 1
                    if len(f22_surf[f22]) < 5 or w in f22_surf[f22]:
                        f22_surf[f22][w] += 1
                gs.append(gt)
                doc_sp.extend(gt)
                doc_sp.append(SP)
                doc_let.append(wc)
            if gs:
                doc_s.append(gs)
        all_sents.append(doc_s)
        if doc_sp:
            sp_chunks.append(np.asarray(doc_sp, dtype=np.int64))
            ks_chunks.append(np.asarray(sk.eng_to_idx("".join(doc_let)), dtype=np.int64))

    extra = set(optional_gpt2_words())
    for stem, sc in surf_cnt.items():
        if sc >= 5 and len(stem) >= 4 and (set(stem) & VOWELS_EN):
            extra.update(generate_regular_inflections(stem))
    for ew in extra:
        if not (set(ew) & VOWELS_EN):
            continue
        gt, f22 = tuple(C23.word_idx(ew)), fold_word_22(ew)
        if gt and len(gt) <= 24 and len(f22) <= 24:
            if gp_cnt[gt] == 0:
                gp_cnt[gt] = 0.65
                gp_surf[gt][ew] += 1
            if f22_cnt[f22] == 0:
                f22_cnt[f22] = 0.65
                f22_surf[f22][ew] += 1

    def keep_gp(gt, c):
        f22 = "".join(H.GP_TOKENS[r] for r in gt)
        if len(gt) == 1:
            return gt in VALID_1RUNE_GP
        if len(f22) == 2:
            return c >= 25 and ((set(f22) & VOWELS_22) or f22 in ALLOWED_CONSONANT_SHORT) and f22 not in ROMAN_NOISE_22
        if len(f22) == 3:
            return c >= 3 and (bool(set(f22) & VOWELS_22) or f22 in {"MRS", "III"})
        return bool(set(f22) & VOWELS_22) and f22 not in ROMAN_NOISE_22

    def keep_f22(w22, c):
        L = len(w22)
        if L == 0 or L > 24 or w22 in ROMAN_NOISE_22:
            return False
        if L == 1:
            return w22 in VALID_1LET_22
        if L == 2:
            return c >= 100 and (bool(set(w22) & VOWELS_22) or w22 in ALLOWED_CONSONANT_SHORT)
        if L == 3:
            return c >= 15 and (bool(set(w22) & VOWELS_22) or w22 in ALLOWED_CONSONANT_SHORT)
        return bool(set(w22) & VOWELS_22) and c >= 0.60

    top_gp = [gt for gt, c in gp_cnt.most_common(300000) if keep_gp(gt, c)][:185000]
    gp_to_id = {gt: i for i, gt in enumerate(top_gp)}
    SENT_ID, NWS = len(top_gp), len(top_gp) + 1
    eff = [float(gp_cnt[gt]) for gt in top_gp]
    ug_p = np.array([(c + 0.25) / (sum(eff) + len(top_gp) * 0.25) for c in eff], dtype=np.float64)
    ug_lp = np.log(ug_p).astype(np.float32)
    eff_ss = np.array([float(gp_ss[gt]) for gt in top_gp], dtype=np.float64)
    ss_lp = np.log(np.maximum(0.82 * (eff_ss / (eff_ss.sum() + 1.0)) + 0.18 * ug_p, 1e-12)).astype(np.float32)

    adj, skip1, tri, bi_h = collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter()
    for doc in all_sents:
        for s in doc:
            ids = [gp_to_id.get(gt, -1) for gt in s]
            if ids and ids[0] >= 0:
                adj[(SENT_ID, ids[0])] += 1
            for i in range(len(ids) - 1):
                u, v = ids[i], ids[i + 1]
                if u >= 0 and v >= 0:
                    adj[(u, v)] += 1
                    bi_h[(u, v)] += 1
                if i + 2 < len(ids):
                    w2 = ids[i + 2]
                    if u >= 0 and w2 >= 0:
                        skip1[(u, w2)] += 1
                    if 0 <= u < 32768 and 0 <= v < 32768 and 0 <= w2 < 65536:
                        tri[(u, v, w2)] += 1
    del all_sents

    cands = {(u, v) for (u, v), c in adj.items() if c >= 2}
    cands.update((v, u) for (u, v), c in adj.items() if u < SENT_ID and v < SENT_ID and c >= 3)
    cands.update((u, v) for (u, v), c in skip1.items() if c >= 3)
    by_u = [[] for _ in range(NWS)]
    for u, v in cands:
        q = 0.76 * adj.get((u, v), 0) + 0.16 * skip1.get((u, v), 0) + (0.08 * adj.get((v, u), 0) if u < SENT_ID and v < SENT_ID else 0)
        if q >= 1.45:
            by_u[u].append((v, q))

    alpha_lp = np.zeros(NWS, dtype=np.float32)
    csr_off = np.zeros(NWS + 1, dtype=np.int32)
    cv_l, cd_l, bi_map = [], [], {}
    for u in range(NWS):
        row = sorted(by_u[u], key=lambda x: x[0])
        csr_off[u + 1] = csr_off[u] + len(row)
        qr = sum(q for _, q in row)
        if qr < 1e-6:
            continue
        lbg = 0.79 * (qr / (qr + 7.5))
        lbo = 1.0 - lbg
        alpha_lp[u] = math.log(lbo)
        for v, q in row:
            dl = math.log1p((lbg * (q / qr)) / (lbo * float(ug_p[v])))
            cv_l.append(v)
            cd_l.append(dl)
            if u < 32768 and v < 65536:
                bi_map[(u, v)] = float(alpha_lp[u]) + float(ug_lp[v]) + dl
    csr_v, csr_d = np.asarray(cv_l, dtype=np.uint32), np.asarray(cd_l, dtype=np.float32)

    tk, tb = [], []
    for (u, v, w), c in tri.items():
        if c < 3:
            continue
        tuv = bi_h[(u, v)]
        p_bi = math.exp(bi_map.get((v, w), float(alpha_lp[v] + ug_lp[w])))
        l3 = 0.56 * (tuv / (tuv + 11.0))
        bon = math.log(max(l3 * (c / tuv) + (1.0 - l3) * p_bi, 1e-12) / max(p_bi, 1e-12))
        if abs(bon) >= 0.14:
            tk.append(((u << 31) | (v << 16) | w) + 1)
            tb.append(bon)
    tri_tab = pack_u64_hash_table(np.asarray(tk, dtype=np.uint64), np.asarray(tb, dtype=np.float64))

    clean_f22 = [(w22, float(c)) for w22, c in f22_cnt.most_common(260000) if keep_f22(w22, float(c))][:145000]
    tot_f = sum(c for _, c in clean_f22) + len(clean_f22) * 0.3
    tf_ch, tf_wlp = build_trie_arrays([(w22, math.log((c + 0.3) / tot_f)) for w22, c in clean_f22])
    tr_ch, tr_wlp = build_trie_arrays([(w22[::-1], math.log((c + 0.3) / tot_f)) for w22, c in clean_f22])

    json.dump(
        {
            "gp_words": [{"id": i, "runes": list(gt), "forms": gp_surf[gt].most_common(4)} for i, gt in enumerate(top_gp)],
            "f22_words": {w22: f22_surf[w22].most_common(3) for w22, _ in clean_f22},
        },
        open(a.out_homo, "w", encoding="utf-8"),
    )

    sp_all = np.concatenate(sp_chunks)
    lmp5 = build_dense_wb5(sp_all, 30)
    p6fv, p6fb, p7fv, p7fb = build_order6_and_7_packed(sp_all, lmp5, 30, 2, 3)
    sp_rev = sp_all[::-1].copy()
    del sp_all, sp_chunks
    lmp5r = build_dense_wb5(sp_rev, 30)
    p6rv, p6rb, p7rv, p7rb = build_order6_and_7_packed(sp_rev, lmp5r, 30, 2, 3)
    del sp_rev

    ks_all = np.concatenate(ks_chunks)
    lmk5 = build_dense_wb5(ks_all, 29)
    for a0, b0 in FORBIDDEN_KEY_BIGRAMS:
        lmk5.reshape(29 ** 3, 29, 29)[:, a0, b0] = -30.0
    k6fv, k6fb, k7fv, k7fb = build_order6_and_7_packed(ks_all, lmk5, 29, 2, 3, FORBIDDEN_KEY_BIGRAMS)
    ks_rev = ks_all[::-1].copy()
    del ks_all, ks_chunks
    lmk5r = build_dense_wb5(ks_rev, 29)
    rforb = [(b0, a0) for a0, b0 in FORBIDDEN_KEY_BIGRAMS]
    for b0, a0 in rforb:
        lmk5r.reshape(29 ** 3, 29, 29)[:, b0, a0] = -30.0
    k6rv, k6rb, k7rv, k7rb = build_order6_and_7_packed(ks_rev, lmk5r, 29, 2, 3, rforb)
    del ks_rev

    with open(a.out_bin, "wb") as f:
        f.write(struct.pack("<4sIIIII", b"C23M", 4, len(top_gp), len(csr_v), len(tf_ch), len(tr_ch)))
        for r in range(29):
            ls = RUNE_TO_LET22[r]
            f.write(struct.pack("<BBB", len(ls), ls[0], ls[1] if len(ls) == 2 else 0))
        f.write(np.array([len(gt) for gt in top_gp], dtype=np.uint8).tobytes())
        f.write(np.array([x for gt in top_gp for x in gt], dtype=np.uint8).tobytes())
        for arr in (ug_lp, ss_lp, alpha_lp, csr_off, csr_v, csr_d):
            f.write(arr.tobytes())
        f.write(struct.pack("<I", len(tri_tab)))
        f.write(tri_tab.tobytes())
        for arr in (tf_ch, tf_wlp, tr_ch, tr_wlp, lmp5, lmp5r, lmk5, lmk5r):
            f.write(arr.tobytes())
        for tab in (p6fv, p6fb, p7fv, p7fb, p6rv, p6rb, p7rv, p7rb, k6fv, k6fb, k7fv, k7fb, k6rv, k6rb, k7rv, k7rb):
            f.write(struct.pack("<I", len(tab)))
            f.write(tab.tobytes())
    print(f"[build-c23] Wrote {a.out_bin} ({os.path.getsize(a.out_bin)/(1024*1024):.1f} MB) in {time.time()-t0:.1f}s.", flush=True)


if __name__ == "__main__":
    main()
