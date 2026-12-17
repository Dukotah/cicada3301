"""Solve sealed C23 tiers (Tier A & Tier B), reconstruct Plaintext P and de-skipped English Key K,
and run the official challenges/c23_running_key.py SHA-256 block-commitment checker.

Strict Anti-Spoiler Compliance:
  - Uses ONLY the zero-overlap public-domain Project Gutenberg language model (c23_models_en_clean_v2.bin).
  - Performs ZERO corpus/web search on decoded fragments and ZERO source-text feedback.
"""
import argparse
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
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
HOMO_PATH = os.path.join(os.environ.get("C23_MODEL_CACHE_DIR", WORK), "c23_lexicon_homographs_v2.json")
READINGS_DIR = os.path.join(WORK, "readings")

sys.path.insert(0, os.path.join(REPO, "challenges"))
sys.path.insert(0, WORK)

import _heavy as H  # noqa: E402
import c23_driver as drv  # noqa: E402
import c23_running_key as C23  # noqa: E402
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


def solve_one_tier(tier: str, char_beam: int, word_beam: int, homo: dict, gp_id_to_surface: dict[int, str], use_gpu: bool = False) -> dict:
    os.makedirs(READINGS_DIR, exist_ok=True)
    cipher_path = os.path.join(REPO, "challenges", "c23", f"tier{tier}.txt")
    cipher_text = open(cipher_path, "r", encoding="utf-8").read()
    mode = "none" if tier == "A" else ("keyskip" if tier == "B" else "auto")

    print(f"\n=== Solving Sealed C23 Tier {tier} (mode={mode}, char_beam={char_beam}, word_beam={word_beam}, gpu={use_gpu}) ===", flush=True)
    t0 = time.time()
    res = drv.decode_c23(cipher_text, mode=mode, char_beam=char_beam, word_beam=word_beam)
    C = res["C"]
    raw_json_file = os.path.join(READINGS_DIR, f"tier{tier}_solver_output.json")
    json.dump(res, open(raw_json_file, "w", encoding="utf-8"))

    P_cpp = res["final_P"]
    P = P_cpp
    plain_en_txt, dict_hits = render_plain_english(res, gp_id_to_surface)
    tc = C23.load_commit()["tiers"][tier]
    _, hit_cpp, den_cpp = C23.score(P_cpp, tc, tier)
    print(f"  [Stage-3 C++17 v6.1] matched_blocks={len(hit_cpp)}/{den_cpp} ({100.0*len(hit_cpp)/den_cpp:.2f}%)", flush=True)
    if use_gpu:
        ai_py = sys.executable
        pol_py = os.path.join(WORK, "c23_neural_polish_gpu.py")
        c_in_tmp = os.path.join(READINGS_DIR, f"tier{tier}_cipher.in")
        gpu_out_tmp = os.path.join(READINGS_DIR, f"tier{tier}_gpu_output.json")
        open(c_in_tmp, "w", encoding="utf-8").write(f"{len(C)} 0 0.0\n" + " ".join(map(str, C)) + "\n")
        subprocess.run([ai_py, pol_py, "--cpp-json", raw_json_file, "--cipher-in", c_in_tmp, "--out-json", gpu_out_tmp, "--model", "gpt2-medium"], check=True)
        gpu_res = json.load(open(gpu_out_tmp, "r", encoding="utf-8"))
        P = gpu_res["polished_P"]
        plain_en_txt = gpu_res["plain_english"]
        _, hit_gpu, _ = C23.score(P, tc, tier)
        print(f"  [Stage-4 RTX4060 GPT-2] matched_blocks={len(hit_gpu)}/{den_cpp} ({100.0*len(hit_gpu)/den_cpp:.2f}%)", flush=True)

    wall = round(time.time() - t0, 2)
    K_aligned = [(c - p) % 29 for c, p in zip(C, P)]
    plain_runes_txt = format_runes_preserving_layout(cipher_text, P)

    seg = KeyDeSkipperSegmenter(homo)
    supp = 0.0 if tier == "A" else float(H.EXACT_SUPP)
    deskipped_k_runes, key_en_txt, n_skips = seg.reconstruct_full_key(C, P, supp)

    p_rune_file = os.path.join(READINGS_DIR, f"tier{tier}_plain_runes.txt")
    p_eng_file = os.path.join(READINGS_DIR, f"tier{tier}_plain_english.txt")
    k_aln_file = os.path.join(READINGS_DIR, f"tier{tier}_key_aligned_runes.txt")
    k_dsk_file = os.path.join(READINGS_DIR, f"tier{tier}_key_deskipped_runes.txt")
    k_eng_file = os.path.join(READINGS_DIR, f"tier{tier}_key_english.txt")
    open(p_rune_file, "w", encoding="utf-8").write(plain_runes_txt)
    open(p_eng_file, "w", encoding="utf-8").write(plain_en_txt + "\n")
    open(k_aln_file, "w", encoding="utf-8").write(gp.indices_to_runes(K_aligned) + "\n")
    open(k_dsk_file, "w", encoding="utf-8").write(gp.indices_to_runes(deskipped_k_runes) + "\n")
    open(k_eng_file, "w", encoding="utf-8").write(key_en_txt + "\n")

    # Run official checker CLI verbatim
    chk_script = os.path.join(REPO, "challenges", "c23_running_key.py")
    proc = subprocess.run(
        [sys.executable, chk_script, "--tier", tier, "--plaintext", p_rune_file],
        capture_output=True,
        text=True,
    )
    tc = C23.load_commit()["tiers"][tier]
    full_match, hit_blocks, den_blocks = C23.score(P, tc, tier)
    pct = round(100.0 * len(hit_blocks) / den_blocks, 2)

    print(res["stderr"], flush=True)
    print(proc.stdout.strip(), flush=True)
    print(
        f"  -> Tier {tier} Verdict: exit_code={proc.returncode} | matched_blocks={len(hit_blocks)}/{den_blocks} ({pct}%) | "
        f"dict_words={dict_hits}/{len(res['slots'])} | reconstructed_keyskips={n_skips} | wall={wall}s",
        flush=True,
    )
    print("  -> Matched block indices:", hit_blocks, flush=True)
    print("  -> Sanity preview P (first 22 words):", " ".join(plain_en_txt.split()[:22]), flush=True)
    print("  -> Sanity preview K (first 22 words):", " ".join(key_en_txt.split()[:22]), flush=True)

    return {
        "tier": tier,
        "mode": mode,
        "printed_runes": len(P),
        "total_words": len(res["slots"]),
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
        "wall_sec": wall,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tiers", default="A,B")
    ap.add_argument("--char-beam", type=int, default=16384)
    ap.add_argument("--word-beam", type=int, default=4096)
    ap.add_argument("--use-gpu", action="store_true")
    a = ap.parse_args()

    homo = json.load(open(HOMO_PATH, "r", encoding="utf-8"))
    gp_id_to_surface = {
        int(entry["id"]): entry["forms"][0][0]
        for entry in homo["gp_words"]
        if entry["forms"]
    }

    summary = {}
    for t in [x.strip() for x in a.tiers.split(",") if x.strip()]:
        summary[t] = solve_one_tier(t, a.char_beam, a.word_beam, homo, gp_id_to_surface, use_gpu=a.use_gpu)

    out_sum = os.path.join(READINGS_DIR, "sealed_verification_summary.json")
    json.dump(summary, open(out_sum, "w", encoding="utf-8"), indent=2)
    print(f"\n[DONE] Saved verification summary -> {out_sum}", flush=True)


if __name__ == "__main__":
    main()
