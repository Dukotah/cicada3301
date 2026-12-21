"""Driver & dev-tier benchmark for c23_turbo_32core.exe."""
import argparse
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
EXE = None  # resolved dynamically via _resolve_cpp_bin
MODELS = os.path.join(os.environ.get("C23_MODEL_CACHE_DIR", WORK), "c23_models_en_clean_v2.bin")

sys.path.insert(0, os.path.join(REPO, "challenges"))
import _heavy as H  # noqa: E402
import c23_running_key as C23  # noqa: E402
from lp import gematria as gp  # noqa: E402


def parse_cipher_words(text: str):
    """Extract flat C[0..T-1] and printed words [(start, len, sent_start), ...]."""
    C = []
    words = []
    cur_start = 0
    cur_len = 0
    next_sent_start = 1
    cur_sent_start = 1

    for line in text.splitlines():
        if line.startswith("#"):
            continue
        for ch in line:
            if ch in gp.RUNE_TO_IDX:
                if cur_len == 0:
                    cur_start = len(C)
                    cur_sent_start = next_sent_start
                C.append(gp.RUNE_TO_IDX[ch])
                cur_len += 1
            elif ch in "-.":
                if cur_len > 0:
                    words.append((cur_start, cur_len, cur_sent_start))
                    cur_len = 0
                next_sent_start = 1 if ch == "." else 0
    if cur_len > 0:
        words.append((cur_start, cur_len, cur_sent_start))
    assert sum(w[1] for w in words) == len(C), "Word rune sum != total printed runes!"
    return C, words


def auto_supp(C: list[int], mode: str) -> float:
    if mode == "none":
        return 0.0
    if mode == "keyskip":
        return float(H.EXACT_SUPP)
    # auto-detect from lag-1 doublet rate
    dbl = sum(1 for a, b in zip(C, C[1:]) if a == b) / max(1, len(C) - 1)
    return 0.0 if dbl > 0.020 else float(H.EXACT_SUPP)


def decode_c23(text: str, mode: str = "auto", char_beam: int = 16384, word_beam: int = 4096) -> dict:
    C, words = parse_cipher_words(text)
    supp = auto_supp(C, mode)
    with tempfile.TemporaryDirectory(prefix="c23_") as td:
        in_p = os.path.join(td, "cipher.in")
        out_p = os.path.join(td, "out.json")
        with open(in_p, "w", encoding="utf-8") as f:
            f.write(f"{len(C)} {len(words)} {supp:.8f}\n")
            f.write(" ".join(map(str, C)) + "\n")
            for s, L, ss in words:
                f.write(f"{s} {L} {ss}\n")
        t0 = time.time()
        models_path = os.path.join(os.environ.get("C23_MODEL_CACHE_DIR", WORK), "c23_models_en_clean_v2.bin")
        p = subprocess.run([_resolve_cpp_bin(WORK, "c23_turbo_32core", "c23_turbo_32core.cpp"), models_path, in_p, out_p, str(char_beam), str(word_beam)], capture_output=True, text=True)
        if p.returncode != 0:
            raise RuntimeError(f"c23_turbo_32core failed ({p.returncode}):\n{p.stderr}")
        res = json.load(open(out_p, "r", encoding="utf-8"))
        res["wall_sec"] = round(time.time() - t0, 2)
        res["stderr"] = p.stderr.strip()
        res["C"] = C
        return res


def run_dev_bench(char_beam: int, word_beam: int):
    rows = []
    for tier in ("A", "B"):
        for seed in (7, 11, 19):
            text, plain, kal, meta = C23.dev_tier(tier, seed)
            res = decode_c23(text, mode="auto", char_beam=char_beam, word_beam=word_beam)
            s_fwd = C23.dev_score(res["stage1_fwd_P"], plain, tier)
            s_bwd = C23.dev_score(res["stage1_bwd_P"], plain, tier)
            s_fin = C23.dev_score(res["final_P"], plain, tier)
            pct = 100.0 * s_fin["blocks"] / s_fin["blocks_total"]
            print(
                f"[dev-{tier} seed={seed:2d}] "
                f"S1_fwd={s_fwd['blocks']:3d}/{s_fwd['blocks_total']} ({100*s_fwd['blocks']/s_fwd['blocks_total']:4.1f}%) | "
                f"S1_bwd={s_bwd['blocks']:3d}/{s_bwd['blocks_total']} ({100*s_bwd['blocks']/s_bwd['blocks_total']:4.1f}%) | "
                f"FINAL={s_fin['blocks']:3d}/{s_fin['blocks_total']} ({pct:5.1f}%, pos={s_fin['positional']:.4f}) | "
                f"t={res['wall_sec']:.1f}s",
                flush=True,
            )
            print("  sample P:", C23.sk.idx_to_trans(res["final_P"][:110]), flush=True)
            K_aligned = [(c - p) % 29 for c, p in zip(res["C"], res["final_P"])]
            print("  sample K:", C23.sk.idx_to_trans(K_aligned[:110]), flush=True)
            rows.append(
                {
                    "tier": tier,
                    "seed": seed,
                    "s1_fwd_blocks": s_fwd["blocks"],
                    "s1_bwd_blocks": s_bwd["blocks"],
                    "final_blocks": s_fin["blocks"],
                    "blocks_total": s_fin["blocks_total"],
                    "final_pct": round(pct, 2),
                    "final_pos": round(s_fin["positional"], 5),
                    "wall_sec": res["wall_sec"],
                }
            )
    out_rep = os.path.join(WORK, "c23_cpp_dev_bench.json")
    json.dump(rows, open(out_rep, "w", encoding="utf-8"), indent=2)
    for tier in ("A", "B"):
        tr = [r for r in rows if r["tier"] == tier]
        mean_pct = sum(r["final_pct"] for r in tr) / len(tr)
        print(f"=== SUMMARY dev-{tier}: mean block match = {mean_pct:.2f}% ===")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bench-dev", action="store_true")
    ap.add_argument("--one", nargs=2, metavar=("TIER", "SEED"))
    ap.add_argument("--char-beam", type=int, default=16384)
    ap.add_argument("--word-beam", type=int, default=4096)
    a = ap.parse_args()
    if a.one:
        tier, seed = a.one[0], int(a.one[1])
        text, plain, _, _ = C23.dev_tier(tier, seed)
        res = decode_c23(text, mode="auto", char_beam=a.char_beam, word_beam=a.word_beam)
        print(res["stderr"])
        s = C23.dev_score(res["final_P"], plain, tier)
        print(f"[dev-{tier} seed={seed}] {s['blocks']}/{s['blocks_total']} ({100*s['blocks']/s['blocks_total']:.2f}%, pos={s['positional']:.4f})")
        return
    if a.bench_dev:
        run_dev_bench(a.char_beam, a.word_beam)


if __name__ == "__main__":
    main()
