"""C23 Dual-Stream GPT-2 Ping-Pong Booster:
  - Zero-Bias Key-Trigram 185k Pool + 1-Edit Cross-Document Proper-Name Consensus
  - 44-Word Paragraph GPT-2 Medium 1-Word Priors (window_nats=9.5, top-10 alts)
  - GPT-2 Medium Coupled 2-Word Pair Priors (4x4 pairs across ambiguous adjacent words)
  - 3-Cycle GPU <-> Multi-Core C++17 Keyskip Ping-Pong Loop
"""
import argparse
import hashlib
import json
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
    import subprocess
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
WORK = os.path.dirname(os.path.abspath(__file__))
MODELS = os.path.join(os.environ.get("C23_MODEL_CACHE_DIR", WORK), "c23_models_en_clean_v2.bin")
PP_EXE = None  # resolved dynamically via _resolve_cpp_bin
HOMO_PATH = os.path.join(os.environ.get("C23_MODEL_CACHE_DIR", WORK), "c23_lexicon_homographs_v2.json")
READINGS_DIR = os.path.join(WORK, "readings")

sys.path.insert(0, os.path.join(REPO, "challenges"))
sys.path.insert(0, WORK)

import _heavy as H  # noqa: E402
import c23_driver as drv  # noqa: E402
import c23_neural_polish_gpu as npg  # noqa: E402
import c23_running_key as C23  # noqa: E402
import c23_solve_sealed as css  # noqa: E402
from lp import gematria as gp  # noqa: E402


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

    # 1. Wide 40-word paragraph 1-word priors across all slots with rel >= -window_nats (top 9 alts)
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

    # 2. Coupled 2-word GPT-2 pair priors across adjacent ambiguous boundaries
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

        # Warmup C++ zero-bias L2-key-trigram pool expansion (round 0)
        t_w = time.time()
        k_cache = extract_k_cache_positions(C, cur_res["final_P"], supp, seg, surf_to_gp_id)
        pp0_in, pp0_out = os.path.join(td, "pp_w.in"), os.path.join(td, "pp_w.json")
        write_pp_in(pp0_in, cur_res, k_cache, {}, {})
        proc = subprocess.run([_resolve_cpp_bin(WORK, "c23_pingpong_polish", "c23_pingpong_polish.cpp"), MODELS, cip_in, pp0_in, pp0_out], capture_output=True, text=True, check=True)
        cur_res = json.load(open(pp0_out, "r", encoding="utf-8"))
        print(f"  [PingPong warmup] {proc.stderr.strip()} | wall={time.time()-t_w:.1f}s", flush=True)

        for r in range(1, rounds + 1):
            t_r = time.time()
            slot_n, pair_n = compute_gpu_1w_and_2w_priors(cur_res, C, scorer, seg, gp_id_to_surf, window_nats=9.5)
            k_cache = extract_k_cache_positions(C, cur_res["final_P"], supp, seg, surf_to_gp_id)
            p_in, p_out = os.path.join(td, f"pp_{r}.in"), os.path.join(td, f"pp_{r}.json")
            write_pp_in(p_in, cur_res, k_cache, slot_n, pair_n)
            proc = subprocess.run([_resolve_cpp_bin(WORK, "c23_pingpong_polish", "c23_pingpong_polish.cpp"), MODELS, cip_in, p_in, p_out], capture_output=True, text=True, check=True)
            cur_res = json.load(open(p_out, "r", encoding="utf-8"))
            print(f"  [PingPong cycle={r}] 1w_slots={len(slot_n)} 2w_pairs={len(pair_n)} | {proc.stderr.strip()} | wall={time.time()-t_r:.1f}s", flush=True)

    cur_res["C"] = C
    return cur_res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sealed", default="B,A")
    ap.add_argument("--rounds", type=int, default=3)
    a = ap.parse_args()

    homo = json.load(open(HOMO_PATH, "r", encoding="utf-8"))
    gp_id_to_surf, _ = build_surf_maps(homo)
    scorer = npg.NeuralDualScorer("gpt2-medium")
    summary_path = os.path.join(READINGS_DIR, "sealed_verification_summary.json")
    summary = json.load(open(summary_path, "r", encoding="utf-8")) if os.path.exists(summary_path) else {}

    for tier in [x.strip() for x in a.sealed.split(",") if x.strip()]:
        t0 = time.time()
        cipher_path = os.path.join(REPO, "challenges", "c23", f"tier{tier}.txt")
        cipher_text = open(cipher_path, "r", encoding="utf-8").read()
        init_json = os.path.join(READINGS_DIR, f"tier{tier}_solver_output.json")
        init_res = json.load(open(init_json, "r", encoding="utf-8"))
        mode = "none" if tier == "A" else "keyskip"

        print(f"\n=== 11E Branch-B v2 Booster on Sealed Tier {tier} ===", flush=True)
        boost_res = run_pingpong_on_cipher(cipher_text, init_res, mode, scorer, homo, rounds=a.rounds)

        P = boost_res["final_P"]
        C = boost_res["C"]
        K_aligned = [(c - p) % 29 for c, p in zip(C, P)]
        plain_runes_txt = css.format_runes_preserving_layout(cipher_text, P)
        plain_en_txt, dict_hits = css.render_plain_english(boost_res, gp_id_to_surf)
        seg_k = css.KeyDeSkipperSegmenter(homo)
        supp = 0.0 if tier == "A" else float(H.EXACT_SUPP)
        deskipped_k_runes, key_en_txt, n_skips = seg_k.reconstruct_full_key(C, P, supp)

        p_rune_file = os.path.join(READINGS_DIR, f"tier{tier}_plain_runes.txt")
        open(p_rune_file, "w", encoding="utf-8").write(plain_runes_txt)
        open(os.path.join(READINGS_DIR, f"tier{tier}_plain_english.txt"), "w", encoding="utf-8").write(plain_en_txt + "\n")
        open(os.path.join(READINGS_DIR, f"tier{tier}_key_aligned_runes.txt"), "w", encoding="utf-8").write(gp.indices_to_runes(K_aligned) + "\n")
        open(os.path.join(READINGS_DIR, f"tier{tier}_key_deskipped_runes.txt"), "w", encoding="utf-8").write(gp.indices_to_runes(deskipped_k_runes) + "\n")
        open(os.path.join(READINGS_DIR, f"tier{tier}_key_english.txt"), "w", encoding="utf-8").write(key_en_txt + "\n")

        chk_script = os.path.join(REPO, "challenges", "c23_running_key.py")
        proc = subprocess.run([sys.executable, chk_script, "--tier", tier, "--plaintext", p_rune_file], capture_output=True, text=True)
        tc = C23.load_commit()["tiers"][tier]
        full_match, hit_blocks, den_blocks = C23.score(P, tc, tier)
        pct = round(100.0 * len(hit_blocks) / den_blocks, 2)

        print(proc.stdout.strip(), flush=True)
        print(f"  -> [11E-BOOST-v2 Tier {tier}] exit_code={proc.returncode} | matched_blocks={len(hit_blocks)}/{den_blocks} ({pct}%) | dict_words={dict_hits}/{len(boost_res['slots'])} | wall={time.time()-t0:.1f}s", flush=True)

        summary[tier] = {
            "tier": tier,
            "mode": mode,
            "printed_runes": len(P),
            "total_words": len(boost_res["slots"]),
            "dict_word_hits": dict_hits,
            "reconstructed_keyskips": n_skips,
            "deskipped_key_runes": len(deskipped_k_runes),
            "matched_blocks": len(hit_blocks),
            "denominator_blocks": den_blocks,
            "block_match_pct": pct,
            "full_match": full_match,
            "checker_exit_code": proc.returncode,
            "checker_stdout": proc.stdout.strip(),
            "matched_block_indices": hit_blocks,
            "plain_runes_sha256": hashlib.sha256(open(p_rune_file, "rb").read()).hexdigest(),
            "plain_serialized_sha256_prefix16": C23.full_hash(P)[:16],
            "wall_sec": round(time.time() - t0, 2),
        }

    json.dump(summary, open(summary_path, "w", encoding="utf-8"), indent=2)
    print(f"\n[11E-BRANCH-B-v2 DONE] Updated {summary_path}", flush=True)


if __name__ == "__main__":
    main()
