"""Unified 5-Tier CLI Solver for C23 Running-Key Challenge (`c23_running_key_yao`).

Author: Jason Yao (@y22t19053)

Supports all 5 C23 constructions out of the box (`--mode auto` or explicit mode):
  - `none`        (Tier A: classical running key, English / English)
  - `keyskip`     (Tier B: doublet-suppressed keyskip p=0.8074246, English / English)
  - `vdelete`     (Tier C: strict doublet filter + p=0.187 random deletion, English / English)
  - `latin`       (Tier D: doublet-suppressed keyskip, English / Classical Latin)
  - `interrupter` (Tier E: doublet-suppressed keyskip + 2% null F-interrupters, English / KJV-register English)

Engines:
  - `--engine auto` (default): Runs the full Dual-Engine (WFST + OpenMP) + Frozen Dual-Stream Neural Judge
    (`roberta-large` + `gpt2-xl`) when PyTorch/Transformers are installed, falling back automatically to
    100% pure C++17 `wfst-cpu` when PyTorch is absent.
  - `--engine full`        : Full 5-tier Dual-Engine + Dual-Stream Neural Judge pipeline.
  - `--engine wfst-cpu`    : Zero-GPU pure C++17 Weight-Pushed WFST engine across all 5 constructions.
  - `--engine openmp-gpt2` : Multi-core C++17 OpenMP + frozen `gpt2-medium` Ping-Pong engine (`none`/`keyskip`).
"""
import argparse
import glob
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
WFST_DIR = os.path.join(HERE, "wfst_cpu")
OMP_DIR = os.path.join(HERE, "openmp_gpt2")
JUDGE_DIR = os.path.join(HERE, "neural_judge")
VDEL_DIR = os.path.join(HERE, "vdelete")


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


def resolve_torch_python() -> str | None:
    override = os.environ.get("C23_TORCH_PYTHON")
    cands = [override, sys.executable] if override else [sys.executable]
    for py in cands:
        if not py or not os.path.exists(py):
            continue
        r = subprocess.run([py, "-c", "import torch, transformers"], capture_output=True)
        if r.returncode == 0:
            return py
    return None


def compile_cpp(work_dir: str, src_name: str, bin_stem: str, use_openmp: bool) -> str:
    ext = ".exe" if os.name == "nt" else ""
    out_bin = os.path.join(work_dir, bin_stem + ext)
    src_path = os.path.join(work_dir, src_name)
    if os.path.exists(out_bin) and os.path.getmtime(out_bin) >= os.path.getmtime(src_path):
        return out_bin
    for cxx in ("g++", "clang++"):
        if shutil.which(cxx):
            base_flags = ["-O3", "-march=native", "-std=c++17"]
            if use_openmp:
                omp_cmd = [cxx, *base_flags, "-fopenmp", src_path, "-o", out_bin]
                print(f"[compile] {' '.join(omp_cmd)}", flush=True)
                try:
                    subprocess.run(omp_cmd, cwd=work_dir, check=True)
                    return out_bin
                except subprocess.CalledProcessError:
                    pass
            cmd = [cxx, *base_flags, "-pthread", src_path, "-o", out_bin]
            print(f"[compile] {' '.join(cmd)}", flush=True)
            subprocess.run(cmd, cwd=work_dir, check=True)
            return out_bin
    if os.name == "nt":
        flags = ["/nologo", "/utf-8", "/O2", "/arch:AVX2", "/std:c++17", "/EHsc"]
        if use_openmp:
            flags.append("/openmp")
        cl_bin = shutil.which("cl")
        if cl_bin:
            subprocess.run([cl_bin, *flags, src_path, f"/Fe:{out_bin}"], cwd=work_dir, check=True)
            return out_bin
        pf86 = os.environ.get("ProgramFiles(x86)", "")
        vc_bats = sorted(glob.glob(os.path.join(pf86, "Microsoft Visual Studio", "*", "*", "VC", "Auxiliary", "Build", "vcvars64.bat"))) if pf86 else []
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
                obj_p = os.path.join(work_dir, os.path.splitext(src_name)[0] + ".obj")
                if os.path.exists(obj_p):
                    os.remove(obj_p)
            return out_bin
    raise RuntimeError(f"No C++17 compiler (g++, clang++, or cl) found in PATH to build {src_name}.")


def parse_cipher_words(repo_root: str, text: str) -> tuple[list[int], list[tuple[int, int, int, int]]]:
    ch_dir = os.path.join(repo_root, "challenges")
    if ch_dir not in sys.path:
        sys.path.insert(0, ch_dir)
    from lp import gematria as gp

    C, words = [], []
    cur_s, cur_l, next_ss, cur_ss = 0, 0, 1, 1
    for line in text.splitlines():
        if line.startswith("#"):
            continue
        for ch in line:
            if ch in gp.RUNE_TO_IDX:
                if cur_l == 0:
                    cur_s = len(C)
                    cur_ss = next_ss
                C.append(gp.RUNE_TO_IDX[ch])
                cur_l += 1
            elif ch in "-.":
                if cur_l > 0:
                    words.append((cur_s, cur_l, cur_ss, 1 if ch == "." else 0))
                    cur_l = 0
                next_ss = 1 if ch == "." else 0
    if cur_l > 0:
        words.append((cur_s, cur_l, cur_ss, 1))
    return C, words


def ensure_extra_lex(homo_path: str, out_dir: str) -> str:
    extra_p = os.path.join(out_dir, "extra_185k_gp.txt")
    if os.path.isfile(extra_p) and os.path.getmtime(extra_p) >= os.path.getmtime(homo_path):
        return extra_p
    homo = json.load(open(homo_path, "r", encoding="utf-8"))
    tot = sum(sum(f[1] for f in e["forms"]) for e in homo["gp_words"]) + 1.0
    with open(extra_p, "w", encoding="utf-8") as f:
        for e in homo["gp_words"]:
            r = e["runes"]
            if 1 <= len(r) <= 20:
                c = max(1, sum(x[1] for x in e["forms"]))
                f.write(f"{len(r)} {math.log(c / tot):.4f} " + " ".join(map(str, r)) + "\n")
    return extra_p


def ensure_models_ready(repo_root: str, profile: str, build_local: bool) -> dict[str, str]:
    cache_dir = os.environ.get("C23_MODEL_CACHE_DIR", OMP_DIR)
    os.makedirs(cache_dir, exist_ok=True)
    paths = {
        "wfst_en": os.path.join(cache_dir, "c23_wfst_en_clean_v2.bin"),
        "wfst_la": os.path.join(cache_dir, "c23_wfst_latin_clean_v3.bin"),
        "omp_en": os.path.join(cache_dir, "c23_models_en_clean_v2.bin"),
        "homo": os.path.join(cache_dir, "c23_lexicon_homographs_v2.json"),
    }
    need_keys = ["wfst_en", "wfst_la"] if profile == "wfst" else ["wfst_en", "wfst_la", "omp_en", "homo"]
    if all(os.path.isfile(paths[k]) and os.path.getsize(paths[k]) > 1024 for k in need_keys):
        return paths

    if not build_local:
        subprocess.run([sys.executable, os.path.join(OMP_DIR, "fetch_models.py"), "--dest", cache_dir, "--profile", profile], check=True)
        return paths

    # Local zero-overlap build from repository prose files
    train_list = os.path.join(WFST_DIR, "train_files.txt")
    first_rel = open(train_list, "r", encoding="utf-8").read().splitlines()[0].strip()
    if not os.path.exists(os.path.join(repo_root, first_rel)):
        subprocess.run([sys.executable, os.path.join(repo_root, "liber-primus", "data", "fetch_sources.py")], cwd=repo_root, check=True)
    build_bin = compile_cpp(WFST_DIR, "build_lm.cpp", "build_lm", use_openmp=False)
    if not os.path.isfile(paths["wfst_en"]):
        subprocess.run([build_bin, train_list, paths["wfst_en"]], cwd=repo_root, check=True)
    if not os.path.isfile(paths["wfst_la"]):
        # Fallback minimal Latin model if building completely offline without c23-models-v2
        la_rel = os.path.join(repo_root, "liber-primus", "data", "keys", "armada19", "bacon_novum_organum.txt")
        tmp_l = os.path.join(cache_dir, "_local_la_list.txt")
        open(tmp_l, "w", encoding="utf-8").write(la_rel + "\n")
        subprocess.run([build_bin, tmp_l, paths["wfst_la"]], cwd=repo_root, check=True)
    if profile != "wfst" and not (os.path.isfile(paths["omp_en"]) and os.path.isfile(paths["homo"])):
        env = os.environ.copy()
        env["CICADA3301_ROOT"] = repo_root
        subprocess.run(
            [sys.executable, os.path.join(OMP_DIR, "build_openmp_models.py"), "--train-list", train_list, "--out-bin", paths["omp_en"], "--out-homo", paths["homo"]],
            env=env,
            check=True,
        )
    return paths


def classify_mode_auto(
    repo_root: str, cipher_path: str, fint_exe: str, wfst_en: str, wfst_la: str, supp: float
) -> str:
    txt = open(cipher_path, "r", encoding="utf-8").read()
    C, words = parse_cipher_words(repo_root, txt)
    T, M = len(C), len(words)
    dbl = sum(1 for a, b in zip(C, C[1:]) if a == b) / max(1, T - 1)
    if dbl > 0.021:
        print(f"[auto-mode] doublet_rate={dbl:.4f} > 0.021 -> detected 'none' (Tier A)", flush=True)
        return "none"

    frac_len1 = sum(1 for w in words if w[1] == 1) / max(1, M)
    mean_wlen = T / max(1, M)
    if frac_len1 > 0.072 or (mean_wlen < 3.76 and frac_len1 > 0.058):
        print(f"[auto-mode] frac_1rune={frac_len1:.4f}, mean_wlen={mean_wlen:.2f} -> detected 'vdelete' (Tier C)", flush=True)
        return "vdelete"

    with tempfile.TemporaryDirectory() as td:
        m_en = os.path.join(td, "probe_en.json")
        m_la = os.path.join(td, "probe_la.json")
        d_out = os.path.join(td, "dummy.txt")
        subprocess.run(
            [fint_exe, wfst_en, cipher_path, d_out, "--supp", f"{supp:.7f}", "--f-rate", "0.032", "--classifier-probe", "--out-meta", m_en],
            check=True,
        )
        subprocess.run(
            [fint_exe, wfst_en, cipher_path, d_out, "--key-model", wfst_la, "--supp", f"{supp:.7f}", "--f-rate", "0.0", "--classifier-probe", "--out-meta", m_la],
            check=True,
        )
        pe = json.load(open(m_en, "r", encoding="utf-8"))
        pl = json.load(open(m_la, "r", encoding="utf-8"))
        ll_en = float(pe["stage1_ll_per_rune"])
        ll_la = float(pl["stage1_ll_per_rune"])
        if ll_la > ll_en + 0.025:
            print(f"[auto-mode] ll_la={ll_la:.4f} > ll_en={ll_en:.4f} -> detected 'latin' (Tier D)", flush=True)
            return "latin"

        exp_f_rate = float(pe["stage1_expected_f_skips"]) / max(1, T)
        fcand_rate = float(pe["f_candidates"]) / max(1, T)
        # In Tier B (no interrupters): fcand_rate ~ 0.024, exp_f_rate ~ 0.002.
        # In Tier E (+2% null F-interrupters): fcand_rate ~ 0.043, exp_f_rate ~ 0.012-0.024.
        if exp_f_rate >= 0.0075 or (fcand_rate >= 0.0355 and exp_f_rate >= 0.0045):
            print(
                f"[auto-mode] exp_f={pe['stage1_expected_f_skips']:.1f}/{T} ({exp_f_rate:.4f}), fcand={fcand_rate:.4f} -> detected 'interrupter' (Tier E)",
                flush=True,
            )
            return "interrupter"
        print(
            f"[auto-mode] exp_f={pe['stage1_expected_f_skips']:.1f}/{T} ({exp_f_rate:.4f}), fcand={fcand_rate:.4f} -> detected 'keyskip' (Tier B)",
            flush=True,
        )
        return "keyskip"


def run_dual_lattice_and_judge(
    repo_root: str,
    cipher_path: str,
    supp: float,
    models: dict[str, str],
    omp_exe: str,
    fusion_exe: str,
    torch_py: str | None,
    beam: int,
    out_plain: str,
    out_key: str | None,
) -> None:
    cip_txt = open(cipher_path, "r", encoding="utf-8").read()
    C, words = parse_cipher_words(repo_root, cip_txt)
    with tempfile.TemporaryDirectory() as td:
        omp_in = os.path.join(td, "omp.in")
        omp_json = os.path.join(td, "omp.json")
        omp_prior = os.path.join(td, "omp_prior.txt")
        fus_json = os.path.join(td, "fusion.json")

        with open(omp_in, "w", encoding="utf-8") as f:
            f.write(f"{len(C)} {len(words)} {supp:.8f}\n")
            f.write(" ".join(map(str, C)) + "\n")
            for s, L, ss, _ in words:
                f.write(f"{s} {L} {ss}\n")

        subprocess.run([omp_exe, models["omp_en"], omp_in, omp_json, "8192", "2048"], check=True)
        od = json.load(open(omp_json, "r", encoding="utf-8"))
        with open(omp_prior, "w", encoding="utf-8") as f:
            f.write(f"{len(C)} {len(words)}\n")
            f.write(" ".join(map(str, od["final_P"])) + "\n")
            f.write(" ".join(map(str, od["stage1_fwd_P"])) + "\n")
            f.write(" ".join(map(str, od["stage1_bwd_P"])) + "\n")
            for sl in od["slots"]:
                alts = sl["alts"][:12]
                f.write(f"{len(alts)}\n")
                for a in alts:
                    f.write(f"{float(a['rel']):.4f} " + " ".join(map(str, a["r"])) + "\n")

        fus_cmd = [fusion_exe, models["wfst_en"], cipher_path, omp_prior, fus_json, "--supp", f"{supp:.7f}", "--beam", str(beam)]
        if not torch_py:
            fus_cmd.append("--skip-export")
        subprocess.run(fus_cmd, check=True)

        if torch_py:
            cmd = [
                torch_py, os.path.join(JUDGE_DIR, "run_judge_cli.py"),
                "--task", "fusion", "--fusion", fus_json, "--homo", models["homo"],
                "--repo-root", repo_root, "--out-plain", out_plain,
            ]
            if out_key:
                cmd.extend(["--out-key", out_key])
            subprocess.run(cmd, check=True)
        else:
            # Pure-CPU fallback from fused P_base
            sys.path.insert(0, os.path.join(repo_root, "challenges"))
            from lp import gematria as gp

            fus = json.load(open(fus_json, "r", encoding="utf-8"))
            P = fus["P_base"]
            ro = ["".join(gp.IDX_TO_RUNE[r] for r in P[sl["start"] : sl["start"] + sl["len"]]) + ("." if sl["per"] == 1 else "-") for sl in fus["slots"]]
            open(out_plain, "w", encoding="utf-8").write("\n".join("".join(ro[i : i + 12]) for i in range(0, len(ro), 12)) + "\n")
            if out_key:
                write_key_from_fusion(gp, fus, P, out_key)


def write_key_from_fusion(gp, fus: dict, P: list[int], out_key_path: str) -> None:
    k_aligned = [(c - p) % 29 for c, p in zip(fus["C"], P)]
    k_runes = "".join(gp.IDX_TO_RUNE[k] for k in k_aligned)
    raw22 = "".join(gp.IDX_TO_TRANS[k].lower() for k in k_aligned)
    body = "\n".join(raw22[i : i + 96] for i in range(0, len(raw22), 96))
    with open(out_key_path, "w", encoding="utf-8") as f:
        f.write(f"[Recovered Key Stream]\n{body}\n\n[Aligned Key Runes]\n{k_runes}\n")


def main():
    ap = argparse.ArgumentParser(description="Unified 5-Tier C23 Running-Key Solver (`c23_running_key_yao`)")
    ap.add_argument("--engine", default="auto", choices=["auto", "full", "wfst-cpu", "openmp-gpt2"])
    ap.add_argument("--cipher", required=True, help="Path to C23 runic ciphertext file")
    ap.add_argument("--mode", default="auto", choices=["auto", "none", "keyskip", "vdelete", "latin", "interrupter"])
    ap.add_argument("--out", required=True, help="Output file for recovered plaintext runes")
    ap.add_argument("--out-key", help="Optional output file for recovered key transcript")
    ap.add_argument("--beam", type=int, default=5632, help="WFST beam width")
    ap.add_argument("--pingpong-rounds", type=int, default=2, help="CPU<->GPU Ping-Pong rounds for vdelete (Tier C)")
    ap.add_argument("--build-models-locally", action="store_true", help="Build models locally from repo prose texts")
    a = ap.parse_args()

    repo_root = find_repo_root(HERE)
    ch_dir = os.path.join(repo_root, "challenges")
    if ch_dir not in sys.path:
        sys.path.insert(0, ch_dir)
    import _heavy as H
    from lp import gematria as gp

    supp_exact = float(H.EXACT_SUPP)
    cipher_abs = os.path.abspath(a.cipher)
    out_abs = os.path.abspath(a.out)
    out_key_abs = os.path.abspath(a.out_key) if a.out_key else None
    os.makedirs(os.path.dirname(out_abs) or ".", exist_ok=True)
    if out_key_abs:
        os.makedirs(os.path.dirname(out_key_abs) or ".", exist_ok=True)

    torch_py = None if a.engine == "wfst-cpu" else resolve_torch_python()
    eff_engine = a.engine
    if eff_engine == "auto":
        eff_engine = "full" if torch_py else "wfst-cpu"

    if eff_engine == "openmp-gpt2" and a.mode in ("none", "keyskip"):
        compile_cpp(OMP_DIR, "c23_turbo_32core.cpp", "c23_turbo_32core", use_openmp=True)
        compile_cpp(OMP_DIR, "c23_pingpong_polish.cpp", "c23_pingpong_polish", use_openmp=True)
        models = ensure_models_ready(repo_root, "all", a.build_models_locally)
        py_bin = torch_py or sys.executable
        cmd = [py_bin, os.path.join(OMP_DIR, "c23_full_pipeline.py"), "--cipher", cipher_abs, "--mode", a.mode, "--out-plain-runes", out_abs]
        if out_key_abs:
            cmd.extend(["--out-key-en", out_key_abs])
        subprocess.run(cmd, check=True)
        return

    fint_exe = compile_cpp(WFST_DIR, "c23_fint_solver.cpp", "c23_fint_solver", use_openmp=False)
    profile = "wfst" if eff_engine == "wfst-cpu" else "all"
    models = ensure_models_ready(repo_root, profile, a.build_models_locally)

    mode = a.mode
    if mode == "auto":
        mode = classify_mode_auto(repo_root, cipher_abs, fint_exe, models["wfst_en"], models["wfst_la"], supp_exact)

    if eff_engine == "wfst-cpu":
        if mode in ("none", "keyskip"):
            solver_exe = compile_cpp(WFST_DIR, "c23_solver.cpp", "c23_solver", use_openmp=False)
            supp = 0.0 if mode == "none" else supp_exact
            cmd = [solver_exe, models["wfst_en"], cipher_abs, out_abs, "--supp", f"{supp:.7f}", "--beam", str(a.beam)]
            if out_key_abs:
                cmd.extend(["--out-key", out_key_abs])
            subprocess.run(cmd, check=True)
        elif mode == "latin":
            fus_exe = compile_cpp(WFST_DIR, "c23_wfst_fusion.cpp", "c23_wfst_fusion", use_openmp=True)
            with tempfile.TemporaryDirectory() as td:
                lat_fus = os.path.join(td, "latin_fusion.json")
                subprocess.run([fus_exe, models["wfst_en"], cipher_abs, "NONE", lat_fus, "--key-model", models["wfst_la"], "--supp", f"{supp_exact:.7f}", "--beam", str(a.beam), "--skip-export"], check=True)
                fus = json.load(open(lat_fus, "r", encoding="utf-8"))
                P = fus["P_base"]
                ro = ["".join(gp.IDX_TO_RUNE[r] for r in P[sl["start"] : sl["start"] + sl["len"]]) + ("." if sl["per"] == 1 else "-") for sl in fus["slots"]]
                open(out_abs, "w", encoding="utf-8").write("\n".join("".join(ro[i : i + 12]) for i in range(0, len(ro), 12)) + "\n")
                if out_key_abs:
                    write_key_from_fusion(gp, fus, P, out_key_abs)
        elif mode == "interrupter":
            subprocess.run([fint_exe, models["wfst_en"], cipher_abs, out_abs, "--supp", f"{supp_exact:.7f}", "--f-rate", "0.032", "--beam", str(a.beam)], check=True)
        else:
            vdel_exe = compile_cpp(VDEL_DIR, "tierc_subseq_engine.cpp", "tierc_subseq_engine", use_openmp=True)
            with tempfile.TemporaryDirectory() as td:
                subprocess.run([vdel_exe, models["wfst_en"], cipher_abs, out_abs, os.path.join(td, "lat.json"), "--beam", "4096"], check=True)
        return

    # Full 5-Tier Pipeline (`eff_engine == "full"`)
    extra_lex = ensure_extra_lex(models["homo"], os.path.dirname(models["homo"]))

    if mode in ("none", "keyskip"):
        omp_exe = compile_cpp(OMP_DIR, "c23_turbo_32core.cpp", "c23_turbo_32core", use_openmp=True)
        fus_exe = compile_cpp(WFST_DIR, "c23_wfst_fusion.cpp", "c23_wfst_fusion", use_openmp=True)
        supp = 0.0 if mode == "none" else supp_exact
        run_dual_lattice_and_judge(repo_root, cipher_abs, supp, models, omp_exe, fus_exe, torch_py, a.beam, out_abs, out_key_abs)
    elif mode == "latin":
        fus_exe = compile_cpp(WFST_DIR, "c23_wfst_fusion.cpp", "c23_wfst_fusion", use_openmp=True)
        with tempfile.TemporaryDirectory() as td:
            lat_fus = os.path.join(td, "latin_fusion.json")
            lat_cmd = [
                fus_exe, models["wfst_en"], cipher_abs, "NONE", lat_fus,
                "--key-model", models["wfst_la"], "--extra-lex", extra_lex,
                "--supp", f"{supp_exact:.7f}", "--beam", str(a.beam),
            ]
            if not torch_py:
                lat_cmd.append("--skip-export")
            subprocess.run(lat_cmd, check=True)
            if torch_py:
                cmd = [
                    torch_py, os.path.join(JUDGE_DIR, "run_judge_cli.py"),
                    "--task", "fusion", "--fusion", lat_fus, "--homo", models["homo"],
                    "--repo-root", repo_root, "--cross-lang-key", "--out-plain", out_abs,
                ]
                if out_key_abs:
                    cmd.extend(["--out-key", out_key_abs])
                subprocess.run(cmd, check=True)
            else:
                fus = json.load(open(lat_fus, "r", encoding="utf-8"))
                P = fus["P_base"]
                ro = ["".join(gp.IDX_TO_RUNE[r] for r in P[sl["start"] : sl["start"] + sl["len"]]) + ("." if sl["per"] == 1 else "-") for sl in fus["slots"]]
                open(out_abs, "w", encoding="utf-8").write("\n".join("".join(ro[i : i + 12]) for i in range(0, len(ro), 12)) + "\n")
                if out_key_abs:
                    write_key_from_fusion(gp, fus, P, out_key_abs)
    elif mode == "interrupter":
        omp_exe = compile_cpp(OMP_DIR, "c23_turbo_32core.cpp", "c23_turbo_32core", use_openmp=True)
        fus_exe = compile_cpp(WFST_DIR, "c23_wfst_fusion.cpp", "c23_wfst_fusion", use_openmp=True)
        with tempfile.TemporaryDirectory() as td:
            raw_p = os.path.join(td, "raw_fint_plain.txt")
            deint_c = os.path.join(td, "deint_cipher.txt")
            fcands_j = os.path.join(td, "fcands.json")
            subprocess.run(
                [
                    fint_exe, models["wfst_en"], cipher_abs, raw_p,
                    "--extra-lex", extra_lex, "--supp", f"{supp_exact:.7f}", "--f-rate", "0.032",
                    "--beam", str(min(a.beam, 5120)), "--out-deint-cipher", deint_c, "--export-f-cands", fcands_j,
                ],
                check=True,
            )
            if torch_py:
                subprocess.run(
                    [
                        torch_py, os.path.join(JUDGE_DIR, "run_judge_cli.py"),
                        "--task", "align-f", "--cipher", cipher_abs, "--fcands", fcands_j,
                        "--homo", models["homo"], "--repo-root", repo_root, "--out-cipher", deint_c,
                    ],
                    check=True,
                )
            run_dual_lattice_and_judge(repo_root, deint_c, supp_exact, models, omp_exe, fus_exe, torch_py, a.beam, out_abs, out_key_abs)
    elif mode == "vdelete":
        vdel_exe = compile_cpp(VDEL_DIR, "tierc_subseq_engine.cpp", "tierc_subseq_engine", use_openmp=True)
        sys.path.insert(0, VDEL_DIR)
        import tierc_neural_pingpong as TNP

        with tempfile.TemporaryDirectory() as td:
            acc_bonuses: dict = {}
            prior_p = "NONE"
            final_surv: list[int] = []
            restored_k = ""
            for pr in range(max(1, a.pingpong_rounds)):
                surv_p = os.path.join(td, f"r{pr}_surv.txt")
                lat_p = os.path.join(td, f"r{pr}_lat.json")
                cmd = [vdel_exe, models["wfst_en"], cipher_abs, surv_p, lat_p, "--extra-lex", extra_lex, "--rounds", "10" if pr == 0 else "8"]
                if prior_p != "NONE":
                    cmd.extend(["--ext-prior", prior_p])
                subprocess.run(cmd, check=True)
                if not torch_py:
                    shutil.copy2(surv_p, out_abs)
                    return
                adj_j = os.path.join(td, f"r{pr}_adj.json")
                subprocess.run(
                    [
                        torch_py, os.path.join(JUDGE_DIR, "run_judge_cli.py"),
                        "--task", "tierc-adj", "--lat", lat_p, "--homo", models["homo"],
                        "--repo-root", repo_root, "--out-json", adj_j,
                    ],
                    check=True,
                )
                adj = json.load(open(adj_j, "r", encoding="utf-8"))
                final_surv = adj["survivor_P"]
                restored_k = adj.get("restored_K_full_text", "")
                if pr + 1 < a.pingpong_rounds:
                    new_acc = {k: (bw, 0.45 * old_b) for k, (bw, old_b) in acc_bonuses.items()}
                    for m, entries in enumerate(adj["slot_neural_bonuses"]):
                        for wid, ftup_l, msk, bwid, bon in entries:
                            key = (m, wid, tuple(ftup_l), msk)
                            prev_b = new_acc.get(key, (bwid, 0.0))[1]
                            new_acc[key] = (bwid, max(-4.0, min(4.5, prev_b + 0.70 * (bon + 1.85))))
                    acc_bonuses = new_acc
                    prior_p = os.path.join(td, f"prior_r{pr+1}.txt")
                    TNP.write_ext_prior_file(prior_p, acc_bonuses)

            _, words = parse_cipher_words(repo_root, open(cipher_abs, "r", encoding="utf-8").read())
            out_w = ["".join(gp.IDX_TO_RUNE[x] for x in final_surv[s : s + L]) + ("." if per == 1 else "-") for s, L, _, per in words]
            open(out_abs, "w", encoding="utf-8").write("\n".join("".join(out_w[i : i + 12]) for i in range(0, len(out_w), 12)) + "\n")
            if out_key_abs:
                open(out_key_abs, "w", encoding="utf-8").write(f"[Restored Un-Deleted Key Stream]\n{restored_k}\n")


if __name__ == "__main__":
    main()
