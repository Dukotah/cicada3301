"""Unified 1-Command End-to-End C23 Solver CLI (Stage 1-3 C++17 32-Core + Stage 4 Self-Cache & GPT-2 Ping-Pong).
Decodes any C23 ciphertext file (classical running key or keyskip) and writes both recovered Plaintext P and Key K.
"""
import argparse
import json
import os
import shutil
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

sys.path.insert(0, os.path.join(REPO, "challenges"))
sys.path.insert(0, WORK)

import _heavy as H  # noqa: E402
import c23_branchB_pingpong as pp  # noqa: E402
import c23_driver as drv  # noqa: E402
import c23_neural_polish_gpu as npg  # noqa: E402
import c23_solve_sealed as css  # noqa: E402
from lp import gematria as gp  # noqa: E402


def solve_ciphertext_end_to_end(
    cipher_text: str,
    mode: str = "auto",
    char_beam: int = 16384,
    word_beam: int = 4096,
    pingpong_rounds: int = 3,
    homo: dict | None = None,
    scorer: npg.NeuralDualScorer | None = None,
) -> dict:
    t0 = time.time()
    import fetch_models as fm
    cache_d = os.environ.get("C23_MODEL_CACHE_DIR", WORK)
    fm.ensure_models(cache_d)
    if homo is None:
        homo = json.load(open(os.path.join(cache_d, "c23_lexicon_homographs_v2.json"), "r", encoding="utf-8"))
    if scorer is None:
        scorer = npg.NeuralDualScorer("gpt2-medium")

    init_res = drv.decode_c23(cipher_text, mode=mode, char_beam=char_beam, word_beam=word_beam)
    boost_res = pp.run_pingpong_on_cipher(cipher_text, init_res, mode, scorer, homo, rounds=pingpong_rounds)

    gp_id_to_surf, _ = pp.build_surf_maps(homo)
    P = boost_res["final_P"]
    C = boost_res["C"]
    supp = drv.auto_supp(C, mode)
    plain_runes_txt = css.format_runes_preserving_layout(cipher_text, P)
    plain_en_txt, dict_hits = css.render_plain_english(boost_res, gp_id_to_surf)
    seg_k = css.KeyDeSkipperSegmenter(homo)
    deskipped_k_runes, key_en_txt, n_skips = seg_k.reconstruct_full_key(C, P, supp)

    return {
        "stage3_P": init_res["final_P"],
        "final_P": P,
        "aligned_K": [(c - p) % 29 for c, p in zip(C, P)],
        "deskipped_K": deskipped_k_runes,
        "plain_runes_txt": plain_runes_txt,
        "plain_english": plain_en_txt,
        "key_english": key_en_txt,
        "dict_word_hits": dict_hits,
        "total_words": len(boost_res["slots"]),
        "reconstructed_keyskips": n_skips,
        "wall_sec": round(time.time() - t0, 2),
    }


def main():
    ap = argparse.ArgumentParser(description="Unified C23 Running-Key & Keyskip Solver")
    ap.add_argument("--cipher", required=True, help="Input runic ciphertext file")
    ap.add_argument("--mode", default="auto", choices=["auto", "none", "keyskip"])
    ap.add_argument("--out-plain-runes", required=True, help="Output file for recovered plaintext runes")
    ap.add_argument("--out-plain-en", help="Optional output file for recovered English plaintext")
    ap.add_argument("--out-key-en", help="Optional output file for recovered de-skipped English key")
    ap.add_argument("--char-beam", type=int, default=20480)
    ap.add_argument("--word-beam", type=int, default=5120)
    ap.add_argument("--rounds", type=int, default=3)
    a = ap.parse_args()

    cipher_text = open(a.cipher, "r", encoding="utf-8").read()
    out = solve_ciphertext_end_to_end(
        cipher_text, mode=a.mode, char_beam=a.char_beam, word_beam=a.word_beam, pingpong_rounds=a.rounds
    )
    open(a.out_plain_runes, "w", encoding="utf-8").write(out["plain_runes_txt"])
    if a.out_plain_en:
        open(a.out_plain_en, "w", encoding="utf-8").write(out["plain_english"] + "\n")
    if a.out_key_en:
        open(a.out_key_en, "w", encoding="utf-8").write(out["key_english"] + "\n")
    print(f"[C23-DONE] {len(out['final_P'])} runes -> {a.out_plain_runes} ({out['wall_sec']}s)")


if __name__ == "__main__":
    main()
