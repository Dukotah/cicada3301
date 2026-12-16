"""Unified CLI entry point for C23 Running-Key & Keyskip Solver (`c23_running_key_yao`).

Supports two self-contained execution modes:
  1. `--engine wfst-cpu`    : Pure C++17 CPU Bidirectional Weight-Pushed WFST trained strictly
                              on the repository's 61 non-dev prose texts in ~31s (<585 MB RAM,
                              zero GPU, zero external model or Gutenberg downloads).
                              Scores 76/122 (62.30%, exit 2) on Sealed Tier B (keyskip).
  2. `--engine openmp-gpt2` : 32-core C++17 OpenMP Order-7 + 185k-word lexicon + zero-shot
                              frozen `gpt2-medium` dual-stream Ping-Pong solver.
                              Scores 87/131 (66.41%, exit 2) on Sealed Tier A and 75/122
                              (61.48%, exit 2) on Sealed Tier B (83.42% / 79.86% on untouched
                              blind dev seeds 29, 53, 97).
"""
import argparse
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
WFST_DIR = os.path.join(HERE, "wfst_cpu")
OMP_DIR = os.path.join(HERE, "openmp_gpt2")


def find_repo_root(start_dir: str) -> str:
    env_r = os.environ.get("CICADA3301_ROOT")
    if env_r and os.path.exists(os.path.join(env_r, "challenges", "c23_running_key.py")):
        return os.path.abspath(env_r)
    cur = os.path.abspath(start_dir)
    for _ in range(8):
        if os.path.exists(os.path.join(cur, "challenges", "c23_running_key.py")):
            return cur
        cur = os.path.dirname(cur)
    raise RuntimeError("Could not locate cicada3301 repository root; set CICADA3301_ROOT.")


def compile_cpp(work_dir: str, src_name: str, bin_stem: str, use_openmp: bool) -> str:
    ext = ".exe" if os.name == "nt" else ""
    out_bin = os.path.join(work_dir, bin_stem + ext)
    if os.path.exists(out_bin):
        return out_bin
    src_path = os.path.join(work_dir, src_name)
    for cxx in ("g++", "clang++"):
        if shutil.which(cxx):
            flags = ["-O3", "-march=native", "-std=c++17"]
            flags.append("-fopenmp" if use_openmp else "-pthread")
            cmd = [cxx, *flags, src_path, "-o", out_bin]
            print(f"[compile] {' '.join(cmd)}", flush=True)
            subprocess.run(cmd, check=True)
            return out_bin
    if os.name == "nt":
        cl_bin = shutil.which("cl")
        flags = ["/nologo", "/utf-8", "/O2", "/arch:AVX2", "/std:c++17", "/EHsc"]
        if use_openmp:
            flags.append("/openmp")
        if cl_bin:
            cmd = [cl_bin, *flags, src_path, f"/Fe:{out_bin}"]
            subprocess.run(cmd, cwd=work_dir, check=True)
            return out_bin
        import glob
        import tempfile
        pf86 = os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")
        vc_bats = sorted(glob.glob(os.path.join(pf86, "Microsoft Visual Studio", "*", "*", "VC", "Auxiliary", "Build", "vcvars64.bat")))
        if vc_bats:
            vcvars = vc_bats[-1]
            flag_str = " ".join(flags)
            with tempfile.NamedTemporaryFile("w", suffix=".bat", delete=False, encoding="utf-8") as bf:
                bf.write(f'@echo off\ncall "{vcvars}" >nul\nif errorlevel 1 exit /b 1\ncl {flag_str} "{src_path}" /Fe:"{out_bin}"\n')
                bat_path = bf.name
            try:
                subprocess.run([bat_path], cwd=work_dir, check=True)
            finally:
                if os.path.exists(bat_path):
                    os.remove(bat_path)
            return out_bin
    raise RuntimeError(f"No C++17 compiler (g++, clang++, or cl) found in PATH to build {src_name}.")


def detect_supp(repo_root: str, cipher_path: str, mode: str) -> float:
    sys.path.insert(0, os.path.join(repo_root, "challenges"))
    import _heavy as H
    from lp import gematria as gp

    if mode == "none":
        return 0.0
    if mode == "keyskip":
        return float(H.EXACT_SUPP)
    runes = [gp.RUNE_TO_IDX[c] for ln in open(cipher_path, "r", encoding="utf-8") if not ln.startswith("#") for c in ln if c in gp.RUNE_TO_IDX]
    dbl = sum(1 for a, b in zip(runes, runes[1:]) if a == b) / max(1, len(runes) - 1)
    return 0.0 if dbl > 0.020 else float(H.EXACT_SUPP)


def ensure_repo_sources(repo_root: str, train_list: str) -> None:
    first_rel = open(train_list, "r", encoding="utf-8").read().splitlines()[0].strip()
    if not os.path.exists(os.path.join(repo_root, first_rel)):
        print("[wfst-cpu] Fetching repository prose sources via liber-primus/data/fetch_sources.py...", flush=True)
        subprocess.run([sys.executable, os.path.join(repo_root, "liber-primus", "data", "fetch_sources.py")], cwd=repo_root, check=True)


def run_wfst_cpu(repo_root: str, cipher_path: str, out_plain: str, out_key: str | None, mode: str, beam: int) -> None:
    build_bin = compile_cpp(WFST_DIR, "build_lm.cpp", "build_lm", use_openmp=False)
    solver_bin = compile_cpp(WFST_DIR, "c23_solver.cpp", "c23_solver", use_openmp=False)
    train_list = os.path.join(WFST_DIR, "train_files.txt")
    model_bin = os.path.join(WFST_DIR, "c23_wfst_repo61.bin")
    ensure_repo_sources(repo_root, train_list)
    if not os.path.exists(model_bin):
        subprocess.run([build_bin, train_list, model_bin], cwd=repo_root, check=True)
    supp = detect_supp(repo_root, cipher_path, mode)
    cmd = [solver_bin, model_bin, os.path.abspath(cipher_path), os.path.abspath(out_plain), "--supp", f"{supp:.7f}", "--beam", str(beam)]
    if out_key:
        cmd.extend(["--out-key", os.path.abspath(out_key)])
    subprocess.run(cmd, cwd=repo_root, check=True)


def run_openmp_gpt2(cipher_path: str, out_plain: str, out_key: str | None, mode: str, build_local: bool) -> None:
    compile_cpp(OMP_DIR, "c23_turbo_32core.cpp", "c23_turbo_32core", use_openmp=True)
    compile_cpp(OMP_DIR, "c23_pingpong_polish.cpp", "c23_pingpong_polish", use_openmp=True)
    model_bin = os.path.join(OMP_DIR, "c23_models_en_v5.bin")
    homo_json = os.path.join(OMP_DIR, "c23_lexicon_homographs.json")
    if not (os.path.exists(model_bin) and os.path.exists(homo_json)):
        if build_local:
            subprocess.run([sys.executable, os.path.join(OMP_DIR, "build_openmp_models.py")], check=True)
        else:
            subprocess.run([sys.executable, os.path.join(OMP_DIR, "fetch_models.py")], check=True)
    cmd = [
        sys.executable,
        os.path.join(OMP_DIR, "c23_full_pipeline.py"),
        "--cipher",
        os.path.abspath(cipher_path),
        "--mode",
        mode,
        "--out-plain-runes",
        os.path.abspath(out_plain),
    ]
    if out_key:
        cmd.extend(["--out-key-en", os.path.abspath(out_key)])
    subprocess.run(cmd, check=True)


def main():
    ap = argparse.ArgumentParser(description="C23 Running-Key & Keyskip Solver (WFST-CPU & OpenMP+GPT2)")
    ap.add_argument("--engine", default="wfst-cpu", choices=["wfst-cpu", "openmp-gpt2"])
    ap.add_argument("--cipher", required=True, help="Path to C23 runic ciphertext file")
    ap.add_argument("--mode", default="auto", choices=["auto", "none", "keyskip"])
    ap.add_argument("--out", required=True, help="Output file for recovered plaintext runes")
    ap.add_argument("--out-key", help="Optional output file for recovered segmented key transcript")
    ap.add_argument("--beam", type=int, default=6144, help="Beam width for wfst-cpu engine")
    ap.add_argument("--build-models-locally", action="store_true", help="Build OpenMP model locally instead of downloading release")
    a = ap.parse_args()

    repo_root = find_repo_root(HERE)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)) or ".", exist_ok=True)
    if a.engine == "wfst-cpu":
        run_wfst_cpu(repo_root, a.cipher, a.out, a.out_key, a.mode, a.beam)
    else:
        run_openmp_gpt2(a.cipher, a.out, a.out_key, a.mode, a.build_models_locally)


if __name__ == "__main__":
    main()
