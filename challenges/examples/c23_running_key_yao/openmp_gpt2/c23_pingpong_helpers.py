"""Pure blind-decoding helpers for the C23 OpenMP+GPU Ping-Pong pipeline."""
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time

WORK = os.path.dirname(os.path.abspath(__file__))


def _find_repo_root(start_dir: str) -> str:
    env_r = os.environ.get("CICADA3301_ROOT")
    if env_r and os.path.exists(os.path.join(env_r, "challenges", "c23_running_key.py")):
        return os.path.abspath(env_r)
    cur = os.path.abspath(start_dir)
    for _ in range(8):
        if os.path.exists(os.path.join(cur, "challenges", "c23_running_key.py")):
            return cur
        cur = os.path.dirname(cur)
    return os.path.abspath(os.path.join(start_dir, "..", "..", "..", ".."))


def _resolve_cpp_bin(work_dir: str, stem: str, cpp_file: str) -> str:
    ext = ".exe" if os.name == "nt" else ""
    bin_path = os.path.join(work_dir, stem + ext)
    if os.path.exists(bin_path):
        return bin_path
    alt_path = os.path.join(work_dir, stem)
    if os.path.exists(alt_path):
        return alt_path
    src_path = os.path.join(work_dir, cpp_file)
    for cxx in ("g++", "clang++"):
        if shutil.which(cxx):
            cmd = [cxx, "-O3", "-fopenmp", "-march=native", "-std=c++17", src_path, "-o", bin_path]
            if subprocess.run(cmd).returncode == 0 and os.path.exists(bin_path):
                return bin_path
    if os.name == "nt" and shutil.which("cl"):
        cmd = ["cl", "/O2", "/arch:AVX2", "/openmp", "/std:c++17", "/EHsc", src_path, f"/Fe:{bin_path}"]
        if subprocess.run(cmd, cwd=work_dir).returncode == 0 and os.path.exists(bin_path):
            return bin_path
    raise RuntimeError(f"Missing compiled binary {bin_path}; compile {cpp_file} with g++ -O3 -fopenmp -std=c++17.")


REPO = _find_repo_root(WORK)
for _p in (os.path.join(REPO, "challenges"), os.path.join(REPO, "liber-primus"), WORK):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import c23_driver as drv  # noqa: E402
import c23_neural_polish_gpu as npg  # noqa: E402
from lp import gematria as gp  # noqa: E402

GP_TOKENS = [
    "F", "U", "TH", "O", "R", "C", "G", "W", "H", "N",
    "I", "J", "EO", "P", "X", "S", "T", "B", "E", "M",
    "L", "NG", "OE", "D", "A", "AE", "Y", "IA", "EA",
]


class KeyDeSkipperSegmenter:
    """Reconstructs skipped keyskip clash runes and segments the 22-letter key stream into English words."""

    def __init__(self, homo_data: dict):
        self.f22_surface: dict[str, str] = {}
        self.f22_logp: dict[str, float] = {}
        tot = 0.0
        counts: dict[str, int] = {}
        for w22, forms in homo_data["f22_words"].items():
            c = sum(x[1] for x in forms)
            counts[w22] = c
            tot += c + 0.5
            self.f22_surface[w22] = forms[0][0]
        for w22, c in counts.items():
            self.f22_logp[w22] = math.log((c + 0.5) / tot)
        self.max_wlen = 20

    def segment_22(self, s22: str) -> tuple[list[str], float]:
        n = len(s22)
        if n == 0:
            return [], 0.0
        dp = [-1e30] * (n + 1)
        back = [0] * (n + 1)
        tok_out = [""] * (n + 1)
        dp[0] = 0.0
        f22_lp = self.f22_logp
        f22_surf = self.f22_surface
        mwl = self.max_wlen

        for i in range(1, n + 1):
            best_v = -1e30
            best_j = i - 1
            best_w = s22[i - 1 : i].lower()
            lo = max(0, i - mwl)
            for j in range(lo, i):
                sub = s22[j:i]
                wlp = f22_lp.get(sub)
                if wlp is not None:
                    v = dp[j] + wlp
                    if v > best_v:
                        best_v = v
                        best_j = j
                        best_w = f22_surf[sub]
                else:
                    L = i - j
                    if L <= 8:
                        v = dp[j] - (8.5 + 4.1 * L)
                        if v > best_v:
                            best_v = v
                            best_j = j
                            best_w = sub.lower()
            dp[i] = best_v
            back[i] = best_j
            tok_out[i] = best_w

        words = []
        cur = n
        while cur > 0:
            words.append(tok_out[cur])
            cur = back[cur]
        words.reverse()
        return words, dp[n]

    def reconstruct_full_key(self, C: list[int], P: list[int], supp: float) -> tuple[list[int], str, int]:
        """Returns (deskipped_key_runes, segmented_key_english, num_inserted_skips)."""
        T = len(C)
        use_skip = supp > 1e-6
        log_supp = math.log(supp) if use_skip else -1e9
        chunks = [GP_TOKENS[(C[t] - P[t]) % 29] for t in range(T)]
        used_runes = [(C[t] - P[t]) % 29 for t in range(T)]
        if not use_skip:
            words, _ = self.segment_22("".join(chunks))
            return used_runes, " ".join(words), 0

        chosen_strs = chunks[:]
        chosen_runes = [[r] for r in used_runes]
        n_skips = 0
        for t in range(1, T):
            k_cl = (C[t - 1] - P[t]) % 29
            cl_str = GP_TOKENS[k_cl]
            w_lo = max(0, t - 9)
            w_hi = min(T, t + 10)
            s_no = "".join(chosen_strs[w_lo:w_hi])
            _, sc_no = self.segment_22(s_no)
            s_yes = "".join(chosen_strs[w_lo:t]) + cl_str + "".join(chosen_strs[t:w_hi])
            _, sc_yes = self.segment_22(s_yes)
            if (sc_yes + log_supp + 1.72 * len(cl_str)) > sc_no + 0.55:
                chosen_strs[t] = cl_str + chosen_strs[t]
                chosen_runes[t] = [k_cl] + chosen_runes[t]
                n_skips += 1

        flat_k_runes = [r for sub in chosen_runes for r in sub]
        words, _ = self.segment_22("".join(chosen_strs))
        return flat_k_runes, " ".join(words), n_skips


def format_runes_preserving_layout(cipher_text: str, P: list[int]) -> str:
    """Substitute recovered plaintext runes P[0..T-1] into the exact printed word/line/page layout."""
    out_lines = []
    pos = 0
    for line in cipher_text.splitlines():
        if line.startswith("#"):
            continue
        buf = []
        for ch in line:
            if ch in gp.RUNE_TO_IDX:
                buf.append(gp.IDX_TO_RUNE[P[pos]])
                pos += 1
            else:
                buf.append(ch)
        out_lines.append("".join(buf))
    assert pos == len(P), f"Layout rune mismatch: {pos} vs {len(P)}"
    return "\n".join(out_lines) + "\n"


def render_plain_english(res: dict, gp_id_to_surface: dict[int, str]) -> tuple[str, int]:
    slots = res["slots"]
    parts = []
    dict_hits = 0
    for idx, sl in enumerate(slots):
        wid = int(sl["chosen_wid"])
        best_alt = next((a for a in sl["alts"] if a["wid"] == wid), sl["alts"][0])
        if wid in gp_id_to_surface:
            w = gp_id_to_surface[wid]
            dict_hits += 1
        else:
            w = "".join(GP_TOKENS[r] for r in best_alt["r"]).lower()
        if idx > 0 and sl["ss"] == 1:
            parts[-1] = parts[-1] + "."
            w = w.capitalize()
        elif idx == 0:
            w = w.capitalize()
        parts.append(w)
    if parts and not parts[-1].endswith("."):
        parts[-1] = parts[-1] + "."
    return " ".join(parts), dict_hits


def build_surf_maps(homo: dict):
    gp_id_to_surf, surf_to_gp_id = {}, {}
    for entry in homo["gp_words"]:
        wid = int(entry["id"])
        if entry["forms"]:
            s0 = entry["forms"][0][0]
            gp_id_to_surf[wid] = s0
            if s0.lower() not in surf_to_gp_id:
                surf_to_gp_id[s0.lower()] = wid
    return gp_id_to_surf, surf_to_gp_id


def extract_k_cache_positions(C: list[int], P: list[int], supp: float, seg: npg.ExactKeySegmenter, surf_to_gp_id: dict[str, int]) -> list[tuple[int, int]]:
    T = len(C)
    kt_str, _ = seg.reconstruct_key_window(C, P, 0, T, supp)
    words = kt_str.split()
    if not words:
        return []
    tot_chars = max(1, sum(len(w) for w in words))
    cur_c = 0
    hits = []
    for idx, w in enumerate(words):
        approx_t = int((cur_c / tot_chars) * T)
        cur_c += len(w)
        if idx == 0 or idx == len(words) - 1:
            continue
        wl = w.lower()
        if len(wl) >= 6 and wl in surf_to_gp_id:
            hits.append((surf_to_gp_id[wl], approx_t))
    return hits


def compute_gpu_1w_and_2w_priors(
    cur_res: dict,
    C: list[int],
    scorer: npg.NeuralDualScorer,
    seg: npg.ExactKeySegmenter,
    gp_id_to_surf: dict[int, str],
    window_nats: float = 9.5,
) -> tuple[dict[int, list[tuple[int, float]]], dict[int, list[tuple[int, int, float]]]]:
    slots = cur_res["slots"]
    NW = len(slots)
    T = len(C)
    supp = float(cur_res["supp"])
    P_flat = list(cur_res["final_P"])

    cur_surfs = []
    for sl in slots:
        wid = int(sl["chosen_wid"])
        r = P_flat[sl["s"] : sl["s"] + sl["L"]]
        cur_surfs.append(gp_id_to_surf.get(wid, "".join(npg.GP_TOKENS[x] for x in r).lower()))

    def render_p(m_lo: int, m_hi: int, ov: dict[int, str]) -> str:
        parts = []
        for idx in range(m_lo, m_hi):
            w = ov.get(idx, cur_surfs[idx])
            if idx > m_lo and slots[idx]["ss"] == 1:
                parts[-1] = parts[-1] + "."
                w = w.capitalize()
            elif idx == m_lo and slots[idx]["ss"] == 1:
                w = w.capitalize()
            parts.append(w)
        return " ".join(parts)

    all_p_txts, all_k_txts, meta_1w = [], [], []
    for m in range(NW):
        alts = [a for a in slots[m]["alts"] if float(a["rel"]) >= -window_nats]
        if len(alts) <= 1:
            continue
        top_a = alts[:9]
        m_lo, m_hi = max(0, m - 20), min(NW, m + 21)
        s_pos, L_pos = slots[m]["s"], slots[m]["L"]
        k_lo, k_hi = max(0, s_pos - 34), min(T, s_pos + L_pos + 34)

        idx0 = len(all_p_txts)
        for a in top_a:
            wid = int(a["wid"])
            surf = gp_id_to_surf.get(wid, "".join(npg.GP_TOKENS[x] for x in a["r"]).lower())
            all_p_txts.append(render_p(m_lo, m_hi, {m: surf}))
            P_cand = P_flat[:]
            P_cand[s_pos : s_pos + L_pos] = a["r"]
            kt, _ = seg.reconstruct_key_window(C, P_cand, k_lo, k_hi, supp)
            kw = kt.split()
            all_k_txts.append(" ".join(kw[2:-2]) if len(kw) > 7 else (" ".join(kw[1:-1]) if len(kw) > 4 else kt))
        meta_1w.append((m, top_a, idx0, len(top_a)))

    slot_neural: dict[int, list[tuple[int, float]]] = {}
    w_gp = 0.36 if supp > 1e-6 else 0.32
    w_gk = 0.25 if supp > 1e-6 else 0.30

    if all_p_txts:
        p_scores = scorer.score_texts(all_p_txts, batch_size=64)
        k_scores = scorer.score_texts(all_k_txts, batch_size=64)
        for m, top_a, idx0, cnt in meta_1w:
            ps = p_scores[idx0 : idx0 + cnt]
            ks = k_scores[idx0 : idx0 + cnt]
            cur_r = P_flat[slots[m]["s"] : slots[m]["s"] + slots[m]["L"]]
            ref_i = next((i for i, a in enumerate(top_a) if a["r"] == cur_r), 0)
            entries = []
            for i, a in enumerate(top_a):
                wid = int(a["wid"])
                bonus = w_gp * (ps[i] - ps[ref_i]) + w_gk * (ks[i] - ks[ref_i])
                entries.append((wid, round(max(-5.0, min(5.0, bonus)), 4)))
            slot_neural[m] = entries

    p2_txts, k2_txts, meta_2w = [], [], []
    for m in range(NW - 1):
        a0 = [a for a in slots[m]["alts"] if float(a["rel"]) >= -6.8][:4]
        a1 = [a for a in slots[m + 1]["alts"] if float(a["rel"]) >= -6.8][:4]
        if len(a0) < 2 or len(a1) < 2:
            continue
        m_lo, m_hi = max(0, m - 16), min(NW, m + 18)
        s0, L0 = slots[m]["s"], slots[m]["L"]
        s1, L1 = slots[m + 1]["s"], slots[m + 1]["L"]
        k_lo, k_hi = max(0, s0 - 30), min(T, s1 + L1 + 30)

        pairs = [(x, y) for x in a0 for y in a1]
        idx0 = len(p2_txts)
        for x, y in pairs:
            sx = gp_id_to_surf.get(int(x["wid"]), "".join(npg.GP_TOKENS[q] for q in x["r"]).lower())
            sy = gp_id_to_surf.get(int(y["wid"]), "".join(npg.GP_TOKENS[q] for q in y["r"]).lower())
            p2_txts.append(render_p(m_lo, m_hi, {m: sx, m + 1: sy}))
            P_cand = P_flat[:]
            P_cand[s0 : s0 + L0] = x["r"]
            P_cand[s1 : s1 + L1] = y["r"]
            kt, _ = seg.reconstruct_key_window(C, P_cand, k_lo, k_hi, supp)
            kw = kt.split()
            k2_txts.append(" ".join(kw[2:-2]) if len(kw) > 7 else (" ".join(kw[1:-1]) if len(kw) > 4 else kt))
        meta_2w.append((m, pairs, idx0, len(pairs)))

    pair_neural: dict[int, list[tuple[int, int, float]]] = {}
    if p2_txts:
        p2_sc = scorer.score_texts(p2_txts, batch_size=64)
        k2_sc = scorer.score_texts(k2_txts, batch_size=64)
        for m, pairs, idx0, cnt in meta_2w:
            ps = p2_sc[idx0 : idx0 + cnt]
            ks = k2_sc[idx0 : idx0 + cnt]
            cr0 = P_flat[slots[m]["s"] : slots[m]["s"] + slots[m]["L"]]
            cr1 = P_flat[slots[m + 1]["s"] : slots[m + 1]["s"] + slots[m + 1]["L"]]
            ref_i = next((i for i, (x, y) in enumerate(pairs) if x["r"] == cr0 and y["r"] == cr1), 0)
            pent = []
            for i, (x, y) in enumerate(pairs):
                b = w_gp * (ps[i] - ps[ref_i]) + w_gk * (ks[i] - ks[ref_i])
                pent.append((int(x["wid"]), int(y["wid"]), round(max(-6.5, min(6.5, b)), 4)))
            pair_neural[m] = pent

    return slot_neural, pair_neural


def write_pp_in(path: str, cur_res: dict, k_cache, slot_neural, pair_neural):
    with open(path, "w", encoding="utf-8") as f:
        f.write(" ".join(map(str, cur_res["final_P"])) + "\n")
        for sl in cur_res["slots"]:
            alts = sl["alts"]
            hc = 1 if (len(alts) <= 1 or float(alts[1]["rel"]) <= -2.8) else 0
            f.write(f"{int(sl['chosen_wid'])} {hc}\n")
        f.write(f"{len(k_cache)}\n")
        for kw, pos in k_cache:
            f.write(f"{kw} {pos}\n")
        f.write(f"{len(slot_neural)}\n")
        for m, entries in slot_neural.items():
            f.write(f"{m} {len(entries)}")
            for wid, b in entries:
                f.write(f" {wid} {b:.4f}")
            f.write("\n")
        f.write(f"{len(pair_neural)}\n")
        for m, pent in pair_neural.items():
            f.write(f"{m} {len(pent)}")
            for w0, w1, b in pent:
                f.write(f" {w0} {w1} {b:.4f}")
            f.write("\n")


def run_pingpong_on_cipher(cipher_text: str, init_res: dict, mode: str, scorer: npg.NeuralDualScorer, homo: dict, rounds: int = 3) -> dict:
    models_path = os.path.join(os.environ.get("C23_MODEL_CACHE_DIR", WORK), "c23_models_en_clean_v2.bin")
    gp_id_to_surf, surf_to_gp_id = build_surf_maps(homo)
    seg = npg.ExactKeySegmenter(homo)
    C, words = drv.parse_cipher_words(cipher_text)
    supp = drv.auto_supp(C, mode)
    cur_res = init_res

    with tempfile.TemporaryDirectory(prefix="c23_pp2_") as td:
        cip_in = os.path.join(td, "cipher.in")
        with open(cip_in, "w", encoding="utf-8") as f:
            f.write(f"{len(C)} {len(words)} {supp:.8f}\n")
            f.write(" ".join(map(str, C)) + "\n")
            for s, L, ss in words:
                f.write(f"{s} {L} {ss}\n")

        t_w = time.time()
        k_cache = extract_k_cache_positions(C, cur_res["final_P"], supp, seg, surf_to_gp_id)
        pp0_in, pp0_out = os.path.join(td, "pp_w.in"), os.path.join(td, "pp_w.json")
        write_pp_in(pp0_in, cur_res, k_cache, {}, {})
        proc = subprocess.run([_resolve_cpp_bin(WORK, "c23_pingpong_polish", "c23_pingpong_polish.cpp"), models_path, cip_in, pp0_in, pp0_out], capture_output=True, text=True, check=True)
        cur_res = json.load(open(pp0_out, "r", encoding="utf-8"))
        print(f"  [PingPong warmup] {proc.stderr.strip()} | wall={time.time()-t_w:.1f}s", flush=True)

        for r in range(1, rounds + 1):
            t_r = time.time()
            slot_n, pair_n = compute_gpu_1w_and_2w_priors(cur_res, C, scorer, seg, gp_id_to_surf, window_nats=9.5)
            k_cache = extract_k_cache_positions(C, cur_res["final_P"], supp, seg, surf_to_gp_id)
            p_in, p_out = os.path.join(td, f"pp_{r}.in"), os.path.join(td, f"pp_{r}.json")
            write_pp_in(p_in, cur_res, k_cache, slot_n, pair_n)
            proc = subprocess.run([_resolve_cpp_bin(WORK, "c23_pingpong_polish", "c23_pingpong_polish.cpp"), models_path, cip_in, p_in, p_out], capture_output=True, text=True, check=True)
            cur_res = json.load(open(p_out, "r", encoding="utf-8"))
            print(f"  [PingPong cycle={r}] 1w_slots={len(slot_n)} 2w_pairs={len(pair_n)} | {proc.stderr.strip()} | wall={time.time()-t_r:.1f}s", flush=True)

    cur_res["C"] = C
    return cur_res
