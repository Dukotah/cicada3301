#!/usr/bin/env python3
"""
Cicada 3301 / Liber Primus LP2 — Round 53 (C29) Lane G1 MEGA GPU Runner (v2)

Compiles sg_cuda.cu (or CPU reference via g++ --cpu), verifies bit-exact parity
across all 12 generators (including CPython 3.x _randbelow & NumPy RandomState.randint
rejection sampling), runs positive planted controls, executes resumable chunks,
rechecks stage-1 PASS hits independently in Python, and writes g1_report.txt + g1_results.json.

Interactive menu when launched without --preset.
CLI presets:
  python run_g1_gpu.py --preset quick      # ~30-60s: benchmark all 12 gens + JOIN/SPLIT samples
  python run_g1_gpu.py --preset core32     # full 2^32 mode0 (JOIN, OI=16) for all 10 stream gens
  python run_g1_gpu.py --preset mega       # core32 + M2/M1 TIME+SMALL + py3u32 OB=1 + py3rb/npri + SPLIT
  python run_g1_gpu.py --preset mega_plus  # mega + full 2^32 mode1 & mode2 for 5 fast non-MT gens
  python run_g1_gpu.py --preset selftest   # parity + dumpr + planted positive controls only
  python run_g1_gpu.py --cpu --preset selftest  # CPU verification build (g++)
"""
import argparse
import hashlib
import json
import os
import platform
import random
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

try:
    import numpy as np
    HAS_NUMPY = True
except ImportError:
    np = None
    HAS_NUMPY = False

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

HERE = Path(__file__).resolve().parent
CU_SRC = HERE / "sg_cuda.cu"
LEN_JOIN = HERE / "lp2_lengths.txt"
LEN_SPLIT = HERE / "lens_split.txt"
OUT_DIR = HERE / "results"
CHUNKS_DIR = OUT_DIR / "chunks"

EXPECTED_SHA = {
    "JOIN":  "0d8d1f2037ef3555b8fc787fce78196fb53aec78c7d17a02fbae16f917694a68",
    "SPLIT": "947c1f1c60b25b48bc0a2359cc51afa166a84fe8633723b3030de27a76d48caa",
}

TIME_LO = 1325376000  # 2012-01-01 00:00:00 UTC
TIME_HI = 1391212800  # 2014-02-01 00:00:00 UTC (65,836,800 seeds)
SMALL_HI = 1 << 25    # 33,554,432
FULL_HI = 1 << 32     # 4,294,967,296

STREAM_GENS = ["py27", "py3u32", "mtg53", "mt32", "php5", "d48", "glibc", "bash42", "bash50", "msvc"]
REJ_GENS = ["py3rb", "npri"]
ALL_GENS = STREAM_GENS + REJ_GENS
MODE1_UNCOVERED = ["py3u32", "mt32", "bash42", "bash50", "msvc"]
FAST_NON_MT = ["d48", "glibc", "bash42", "bash50", "msvc"]
NSET = [
     8,  9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23,
    24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40,
    48, 50, 64, 80, 96, 100, 128, 200, 256,
]
GEN_BITS = {
    "py27": 53, "py3u32": 32, "mtg53": 53, "mt32": 32, "php5": 31,
    "d48": 48, "glibc": 31, "bash42": 15, "bash50": 15, "msvc": 15,
    "py3rb": 32, "npri": 32,
}
GEN_ISINT = {
    "py27": 0, "py3u32": 1, "mtg53": 0, "mt32": 1, "php5": 1,
    "d48": 0, "glibc": 1, "bash42": 1, "bash50": 1, "msvc": 1,
    "py3rb": 1, "npri": 1,
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def run_cmd(cmd, capture=True, check=True):
    return subprocess.run(
        cmd,
        stdout=subprocess.PIPE if capture else None,
        stderr=subprocess.PIPE if capture else None,
        text=True,
        check=check,
    )


def pbar(frac: float, width: int = 24) -> str:
    frac = max(0.0, min(1.0, frac))
    fill = int(round(frac * width))
    return "[" + ("#" * fill) + ("-" * (width - fill)) + "]"


def fmt_hms(sec: float) -> str:
    if sec < 0 or sec != sec:
        return "--:--"
    s = int(round(sec))
    h, rem = divmod(s, 3600)
    m, ss = divmod(rem, 60)
    if h > 0:
        return f"{h:d}:{m:02d}:{ss:02d}"
    return f"{m:02d}:{ss:02d}"


def detect_gpu_info():
    info = {
        "nvidia_smi": None, "name": None, "compute_cap": None, "vram_mb": None,
        "nvcc": shutil.which("nvcc"), "nvcc_version": None,
    }
    if shutil.which("nvidia-smi"):
        try:
            r = run_cmd(
                ["nvidia-smi", "--query-gpu=name,compute_cap,memory.total", "--format=csv,noheader,nounits"],
                check=False,
            )
            if r.returncode == 0 and r.stdout.strip():
                line = r.stdout.strip().splitlines()[0]
                parts = [p.strip() for p in line.split(",")]
                info["nvidia_smi"] = line
                if len(parts) >= 3:
                    info["name"], info["compute_cap"], info["vram_mb"] = parts[0], parts[1], parts[2]
        except Exception:
            pass
    if info["nvcc"]:
        try:
            r = run_cmd(["nvcc", "--version"], check=False)
            if r.returncode == 0:
                for line in r.stdout.splitlines():
                    if "release" in line:
                        info["nvcc_version"] = line.strip()
                        break
        except Exception:
            pass
    return info


def build_binary(force_cpu: bool, gpu_info: dict) -> tuple[Path, str]:
    exe_ext = ".exe" if os.name == "nt" else ""
    if not force_cpu:
        nvcc = gpu_info.get("nvcc")
        if not nvcc:
            print("\n[ОШИБКА] nvcc (CUDA Toolkit) не найден в PATH.")
            print("Установите CUDA Toolkit:")
            print("  Windows: https://developer.nvidia.com/cuda-downloads (нужны Visual Studio Build Tools C++)")
            print("  Linux/WSL2: sudo apt update && sudo apt install -y nvidia-cuda-toolkit")
            print("Или запустите CPU-самопроверку: python run_g1_gpu.py --cpu --preset selftest")
            sys.exit(1)
        out_bin = HERE / f"sg_cuda_v2{exe_ext}"
        arch_flag = "-arch=native"
        cc = gpu_info.get("compute_cap")
        if cc and "." in cc:
            major, minor = cc.split(".", 1)
            if major.isdigit() and minor.isdigit():
                arch_flag = f"-arch=sm_{major}{minor}"
        cmd = [nvcc, "-O3", arch_flag, "-o", str(out_bin), str(CU_SRC)]
        print(f"[BUILD] {' '.join(cmd)}")
        r = run_cmd(cmd, check=False)
        if r.returncode != 0:
            print(f"[BUILD] Повтор с -O3 (auto arch)...\n{r.stderr.strip()}")
            cmd = [nvcc, "-O3", "-o", str(out_bin), str(CU_SRC)]
            r = run_cmd(cmd, check=False)
            if r.returncode != 0:
                print(r.stdout)
                print(r.stderr)
                sys.exit(1)
        return out_bin, "cuda"
    else:
        gxx = shutil.which("g++") or shutil.which("clang++")
        if not gxx:
            print("[ОШИБКА] g++/clang++ не найдены для --cpu сборки.")
            sys.exit(1)
        out_bin = HERE / f"sg_cpu_v2{exe_ext}"
        cmd = [gxx, "-O3", "-Wall", "-Wextra", "-x", "c++", "-o", str(out_bin), str(CU_SRC)]
        print(f"[BUILD-CPU] {' '.join(cmd)}")
        r = run_cmd(cmd, check=False)
        if r.returncode != 0:
            print(r.stdout)
            print(r.stderr)
            sys.exit(1)
        return out_bin, "cpu"


# Independent Python reference implementations
def _mt_raw_stream(seed: int, n: int, legacy: bool = False) -> list[int]:
    mt = [0] * 624
    mt[0] = seed & 0xFFFFFFFF
    for i in range(1, 624):
        mt[i] = (1812433253 * (mt[i - 1] ^ (mt[i - 1] >> 30)) + i) & 0xFFFFFFFF
    mti = 624
    out = []
    for _ in range(n):
        if mti >= 624:
            for kk in range(624):
                u = mt[kk]
                v = mt[(kk + 1) % 624]
                m = mt[(kk + 397) % 624]
                y = (u & 0x80000000) | (v & 0x7FFFFFFF)
                lsb = (u if legacy else v) & 1
                mt[kk] = m ^ (y >> 1) ^ (0x9908B0DF if lsb else 0)
            mti = 0
        y = mt[mti]
        mti += 1
        y ^= (y >> 11)
        y ^= (y << 7) & 0x9D2C5680
        y ^= (y << 15) & 0xEFC60000
        y ^= (y >> 18)
        out.append(y & 0xFFFFFFFF)
    return out


def ref_py_stream(gen: str, seed: int, n: int) -> list[int]:
    if gen == "py27":
        rng = random.Random(seed)
        return [int(rng.random() * (1 << 53)) for _ in range(n)]
    if gen in ("py3u32", "py3rb"):
        rng = random.Random(seed)
        return [rng.getrandbits(32) for _ in range(n)]
    if gen == "npri":
        return _mt_raw_stream(seed, n, legacy=False)
    if gen == "d48":
        x = ((seed & 0xFFFFFFFF) << 16) | 0x330E
        out = []
        for _ in range(n):
            x = (x * 0x5DEECE66D + 0xB) & 0xFFFFFFFFFFFF
            out.append(x)
        return out
    if gen == "msvc":
        x = seed & 0xFFFFFFFF
        out = []
        for _ in range(n):
            x = (x * 214013 + 2531011) & 0xFFFFFFFF
            out.append((x >> 16) & 0x7FFF)
        return out
    if gen == "mt32":
        return _mt_raw_stream(seed, n, legacy=False)
    if gen == "php5":
        return [u >> 1 for u in _mt_raw_stream(seed, n, legacy=True)]
    if gen == "mtg53":
        raw = _mt_raw_stream(seed, n * 2, legacy=False)
        return [((raw[2 * i] >> 5) << 26) | (raw[2 * i + 1] >> 6) for i in range(n)]
    if gen == "glibc":
        sd = seed & 0xFFFFFFFF
        if sd == 0:
            sd = 1
        if sd & 0x80000000:
            sd -= 0x100000000
        r = [0] * (34 + 310 + n)
        r[0] = sd
        for i in range(1, 31):
            prev = r[i - 1]
            hi = int(prev / 127773)
            lo = prev - hi * 127773
            w = 16807 * lo - 2836 * hi
            if w < 0:
                w += 2147483647
            r[i] = w
        for i in range(31, 34):
            r[i] = r[i - 31]
        for i in range(34, 34 + 310 + n):
            r[i] = (r[i - 31] + r[i - 3]) & 0xFFFFFFFF
        return [r[i] >> 1 for i in range(34 + 310, 34 + 310 + n)]
    if gen == "bash42":
        s = seed & 0xFFFFFFFFFFFFFFFF
        last = 0
        out = []
        for _ in range(n):
            while True:
                if s == 0:
                    s = 123459876
                h = s // 127773
                l = s % 127773
                s = (16807 * l - 2836 * h) & 0xFFFFFFFFFFFFFFFF
                v = s & 32767
                if v != last:
                    last = v
                    out.append(v)
                    break
        return out
    if gen == "bash50":
        r_val = seed & 0xFFFFFFFF
        last = 0
        out = []
        for _ in range(n):
            while True:
                if r_val == 0:
                    r_val = 123459876
                h = r_val // 127773
                l = r_val - 127773 * h
                t = (16807 * l - 2836 * h) & 0xFFFFFFFF
                if t & 0x80000000:
                    t = ((t - 0x100000000) + 0x7FFFFFFF) & 0xFFFFFFFF
                r_val = t
                v = t & 32767
                if v != last:
                    last = v
                    out.append(v)
                    break
        return out
    raise ValueError(gen)


def ref_py_rej_draws(gen: str, seed: int, n_range: int, count: int, use_runtime: bool = True) -> list[int]:
    if gen == "py3rb":
        if use_runtime:
            rng = random.Random(seed)
            return [rng.randrange(n_range) for _ in range(count)]
        rng = random.Random(seed)
        k = n_range.bit_length()
        out = []
        while len(out) < count:
            b = rng.getrandbits(k)
            if b < n_range:
                out.append(b)
        return out
    if gen == "npri":
        if use_runtime and HAS_NUMPY:
            rs = np.random.RandomState(seed)
            return [int(rs.randint(0, n_range)) for _ in range(count)]
        off = n_range - 1
        mask = (1 << off.bit_length()) - 1
        raw = _mt_raw_stream(seed, max(count * 4, 256), legacy=False)
        out = []
        idx = 0
        while len(out) < count:
            if idx >= len(raw):
                raw = _mt_raw_stream(seed, len(raw) * 2, legacy=False)
            b = raw[idx] & mask
            idx += 1
            if b <= off:
                out.append(b)
        return out
    raise ValueError(gen)


def make_mode2_plant(gen: str, seed: int, off: int, k: int = 64):
    bits = GEN_BITS[gen]
    choices = (2, 3, 4, 5, 6, 7)
    for try_seed in range(seed, seed + 200):
        stream = ref_py_stream(gen, try_seed, off + k * 9 + 64)
        beam = {(0, off): []}
        for _ in range(k):
            nbeam = {}
            for (errs, p), path in beam.items():
                matched = False
                for i, L in enumerate(choices):
                    u = stream[p + L]
                    if (i << bits) // 6 <= u < ((i + 1) << bits) // 6:
                        matched = True
                        key = (errs, p + L + 1)
                        if key not in nbeam:
                            nbeam[key] = path + [L]
                if not matched and errs < 1:
                    for L in (2, 5):
                        key = (errs + 1, p + L + 1)
                        if key not in nbeam:
                            nbeam[key] = path + [L]
            if not nbeam:
                break
            beam = dict(sorted(nbeam.items(), key=lambda kv: kv[0][0])[:256])
        for (_, _), path in sorted(beam.items(), key=lambda kv: kv[0][0]):
            if len(path) == k and len(set(path)) >= 4:
                pairs = []
                pp = off
                for w in range(k):
                    pp += path[w]
                    pairs.append((stream[pp], path[w]))
                    pp += 1
                pairs.sort()
                runs = 1 + sum(1 for i in range(1, k) if pairs[i][1] != pairs[i - 1][1])
                if runs - len({x[1] for x in pairs}) <= 3:
                    return try_seed, path + [1 + (w % 6) for w in range(260)]
    raise RuntimeError(f"Could not construct mode-2 plant for {gen} near seed {seed}")


def make_planted_lengths(gen: str, seed: int, mode: int, offset: int, n_words: int = 320) -> list[int]:
    stream = ref_py_stream(gen, seed, offset + n_words * 16 + 128)
    bits = GEN_BITS[gen]
    p = offset
    lens = []
    for w in range(n_words):
        if mode == 0:
            u = stream[offset + w]
            L = 1 + min(7, int((u * 8) >> bits))
        elif mode == 1:
            u = stream[p]
            L = 1 + min(7, int((u * 8) >> bits))
            p += 1 + L
        else:
            raise ValueError("Use make_mode2_plant for mode 2")
        lens.append(L)
    return lens


def make_rej_plant(gen: str, seed: int, n_range: int, n_words: int = 300) -> list[int]:
    draws = ref_py_rej_draws(gen, seed, n_range, n_words)
    # Deterministic arbitrary permutation table mapping [0..n_range-1] -> lengths 1..8
    return [1 + ((b * 7 + 3) % 8) for b in draws]


def recheck_pass(gen: str, seed: int, mode: int, test: str, n_val: int, off: int, lens: list[int]) -> dict:
    if test == "interval":
        k = min(1024 if mode == 0 else 256, len(lens))
        need = off + (k if mode == 0 else sum(lens[:k]) + k + 32)
        stream = ref_py_stream(gen, seed, need)
        pairs = []
        p = off
        for w in range(k):
            if mode == 0:
                idx = off + w
            elif mode == 1:
                idx = p
                p += 1 + lens[w]
            else:
                p += lens[w]
                idx = p
                p += 1
            pairs.append((stream[idx], lens[w]))
        pairs.sort(key=lambda x: x[0])
        runs = 1 + sum(1 for i in range(1, len(pairs)) if pairs[i][1] != pairs[i - 1][1])
        distinct = len({x[1] for x in pairs})
        E = runs - distinct
        # Crosser bar from R50/R51 PREREG: E <= 12 over 1,024 words
        return {"test": test, "k": k, "E": E, "runs": runs, "distinct": distinct, "crosser": (k >= 1024 and E <= 12) or (k < 1024 and E <= 3)}
    k = min(1024, len(lens))
    tab = {}
    V = 0
    if test == "rejbin":
        draws = ref_py_rej_draws(gen, seed, n_val, off + k)
        for w in range(k):
            b = draws[off + w]
            L = lens[w]
            if b not in tab:
                tab[b] = L
            elif tab[b] != L:
                V += 1
    else:
        bits = GEN_BITS[gen]
        stream = ref_py_stream(gen, seed, off + k)
        for w in range(k):
            u = stream[off + w]
            b = (u % n_val) if test == "modbin" else ((u * n_val) >> bits)
            L = lens[w]
            if b not in tab:
                tab[b] = L
            elif tab[b] != L:
                V += 1
    return {"test": test, "n": n_val, "k": k, "V": V, "crosser": V <= 12}


def run_selftest_with(runner, is_nvrtc: bool, block_size: int) -> dict:
    def do_dump(g, s, n):
        if is_nvrtc:
            return runner.dump(g, s, n)
        r = run_cmd([str(runner), "dump", g, str(s), str(n)])
        return [int(x) for x in r.stdout.strip().splitlines()]

    def do_dumpr(g, s, nr, cnt):
        if is_nvrtc:
            return runner.dumpr(g, s, nr, cnt)
        r = run_cmd([str(runner), "dumpr", g, str(s), str(nr), str(cnt)])
        return [int(x) for x in r.stdout.strip().splitlines()]

    def do_scan(g, lo, hi, pl, mode, oi, ob, tag):
        if is_nvrtc:
            pass_lines, _ = runner.run_chunk(g, lo, hi, mode, oi, ob, tag, pl)
            return pass_lines
        with tempfile.TemporaryDirectory() as td:
            lf = Path(td) / "plant.txt"
            lf.write_text("\n".join(str(x) for x in pl) + "\n", encoding="utf-8")
            r = run_cmd([str(runner), g, str(lo), str(hi), str(lf), str(mode), str(oi), str(ob), str(block_size)])
            return [ln for ln in r.stdout.strip().splitlines() if ln.startswith("PASS ")]

    test_seeds = [0, 1, 7, 42, 1033, 3301, 20121231, 1325376000, 4294967295]
    print(f"[САМОПРОВЕРКА] 1/3 Сверка потоков ({len(ALL_GENS)} ген. x {len(test_seeds)} сидов x 200)...")
    stream_checked = 0
    for g in ALL_GENS:
        for s in test_seeds:
            got = do_dump(g, s, 200)
            exp = ref_py_stream(g, s, 200)
            if got != exp:
                mm = next((i for i, (a, b) in enumerate(zip(got, exp)) if a != b), -1)
                raise RuntimeError(f"PARITY FAIL gen={g} seed={s} idx={mm} got={got[mm]} exp={exp[mm]}")
            stream_checked += 1
    print(f"  OK: {stream_checked} потоков x 200 значений = 0 расхождений.")

    rej_seeds = [0, 1, 7, 42, 3301, 20121231, 4294967295]
    rej_ns = [8, 9, 14, 15, 29, 31, 40, 200, 256]
    np_mode = "real NumPy " + np.__version__ if HAS_NUMPY else "pure-Python rk_interval (numpy не установлен)"
    print(f"[САМОПРОВЕРКА] 2/3 Сверка rejection-sampling py3rb (CPython {platform.python_version()}) и npri ({np_mode})...")
    rej_checked = 0
    for g in REJ_GENS:
        for s in rej_seeds:
            for nr in rej_ns:
                got = do_dumpr(g, s, nr, 60)
                exp = ref_py_rej_draws(g, s, nr, 60, use_runtime=True)
                if got != exp:
                    mm = next((i for i, (a, b) in enumerate(zip(got, exp)) if a != b), -1)
                    raise RuntimeError(f"DUMPR FAIL gen={g} seed={s} n={nr} idx={mm} got={got[mm]} exp={exp[mm]}")
                rej_checked += 1
    print(f"  OK: {rej_checked} rejection-последовательностей x 60 значений = 0 расхождений.")

    print("[САМОПРОВЕРКА] 3/3 Позитивные контроли (interval m0/m1/m2 + bin/modbin + rejbin)...")
    plants = []
    std_specs = [
        ("php5", 3301, 0, 3),
        ("py27", 1033, 0, 7),
        ("py3u32", 42, 0, 2),
        ("mtg53", 42, 0, 0),
        ("d48", 20121231, 0, 2),
        ("glibc", 7, 0, 1),
        ("php5", 3301, 1, 2),
        ("py27", 1033, 1, 1),
        ("py3u32", 7, 1, 1),
        ("mt32", 42, 1, 0),
        ("php5", 3301, 2, 1),
        ("py27", 1033, 2, 2),
        ("py3u32", 42, 2, 0),
        ("d48", 42, 2, 0),
    ]
    for gen, seed, mode, off in std_specs:
        if mode == 2:
            seed, pl = make_mode2_plant(gen, seed, off, k=64)
        else:
            pl = make_planted_lengths(gen, seed, mode, off, n_words=320)
        lo, hi = max(0, seed - 128), seed + 128
        oi = max(4, off + 1)
        lines = do_scan(gen, lo, hi, pl, mode, oi, 0, f"PLANT_{gen}_{mode}_{off}")
        if not any(ln.startswith(f"PASS {gen} {seed} mode{mode} interval 0 {off} ") for ln in lines):
            raise RuntimeError(f"PLANT FAIL {gen} seed={seed} mode={mode} off={off}\n{lines}")
        plants.append({"gen": gen, "seed": seed, "mode": mode, "test": "interval", "off": off})

    raw_p = ref_py_stream("py3u32", 3301, 300)
    pl_mod = [1 + ((u % 29) % 8) for u in raw_p]
    lines = do_scan("py3u32", 3301 - 64, 3301 + 64, pl_mod, 0, 0, 1, "PLANT_PY3U32_MODBIN")
    if not any("PASS py3u32 3301 mode0 modbin 29 0 V=0" in ln for ln in lines):
        raise RuntimeError(f"MODBIN PLANT FAIL py3u32 n=29\n{lines}")
    plants.append({"gen": "py3u32", "seed": 3301, "mode": 0, "test": "modbin", "n": 29})

    for g in REJ_GENS:
        for nr in (14, 29, 40):
            seed = 3301 if g == "py3rb" else 1033
            pl = make_rej_plant(g, seed, nr, 300)
            lines = do_scan(g, max(0, seed - 64), seed + 64, pl, 0, 0, 1, f"PLANT_{g}_{nr}")
            if not any(f"PASS {g} {seed} mode0 rejbin {nr} 0 V=0" in ln for ln in lines):
                raise RuntimeError(f"REJ PLANT FAIL {g} seed={seed} n={nr}\n{lines}")
            plants.append({"gen": g, "seed": seed, "mode": 0, "test": "rejbin", "n": nr})

    print(f"  OK: {len(plants)}/{len(plants)} позитивных контролей успешно найдены.")
    return {
        "stream_checks": stream_checked,
        "rej_checks": rej_checked,
        "numpy_verified": HAS_NUMPY,
        "plants": plants,
    }


def build_jobs(preset: str) -> list[dict]:
    jobs = []

    def add_chunks(label, gen, lo, hi, mode, oi, ob, len_key, chunk_size):
        cur = lo
        while cur < hi:
            end = min(hi, cur + chunk_size)
            jobs.append({
                "id": f"{label}_{gen}_{len_key}_m{mode}_ob{ob}_{cur}_{end}",
                "group": label,
                "len_key": len_key,
                "gen": gen,
                "lo": cur,
                "hi": end,
                "mode": mode,
                "oi": oi,
                "ob": ob,
            })
            cur = end

    if preset == "selftest":
        return []

    if preset == "quick":
        for g in ("py27", "py3u32", "php5", "d48"):
            add_chunks("M2_Q", g, 0, 1 << 23, 2, 4, 0, "JOIN", 1 << 23)
        for g in ("py3u32", "mt32", "msvc"):
            add_chunks("M1_Q", g, 0, 1 << 23, 1, 4, 0, "JOIN", 1 << 23)
        add_chunks("PY3U32_OB1_Q", "py3u32", 0, 1 << 22, 0, 16, 1, "JOIN", 1 << 22)
        for g in REJ_GENS:
            add_chunks("REJ_Q", g, 0, 1 << 20, 0, 0, 1, "JOIN", 1 << 20)
        add_chunks("SPLIT_Q", "php5", 0, 1 << 22, 0, 16, 1, "SPLIT", 1 << 22)
        add_chunks("PHP5_BENCH", "php5", 0, 1 << 26, 0, 16, 0, "JOIN", 1 << 26)
        return jobs

    # core32 / mega / mega_plus base: full 2^32 mode0 JOIN OI=16 across all 10 stream gens
    if preset in ("core32", "mega", "mega_plus"):
        for g in STREAM_GENS:
            add_chunks("CORE32_M0", g, 0, FULL_HI, 0, 16, 0, "JOIN", 1 << 26)

    if preset in ("mega", "mega_plus"):
        # Uncovered mode 2 (all 10 stream gens, SMALL U TIME, JOIN)
        for g in STREAM_GENS:
            add_chunks("M2_SMALL", g, 0, SMALL_HI, 2, 4, 0, "JOIN", 1 << 25)
            add_chunks("M2_TIME", g, TIME_LO, TIME_HI, 2, 4, 0, "JOIN", 1 << 25)
        # Uncovered mode 1 (5 gens, SMALL U TIME, JOIN)
        for g in MODE1_UNCOVERED:
            add_chunks("M1_SMALL", g, 0, SMALL_HI, 1, 4, 0, "JOIN", 1 << 25)
            add_chunks("M1_TIME", g, TIME_LO, TIME_HI, 1, 4, 0, "JOIN", 1 << 25)
        # Python 3 raw u32 bin + modbin (SMALL U TIME, JOIN)
        add_chunks("M0_OB1_SMALL", "py3u32", 0, SMALL_HI, 0, 0, 1, "JOIN", 1 << 24)
        add_chunks("M0_OB1_TIME", "py3u32", TIME_LO, TIME_HI, 0, 0, 1, "JOIN", 1 << 24)
        # Rejection-sampled Python 3 randrange & NumPy randint (SMALL U TIME, JOIN & SPLIT)
        for lk in ("JOIN", "SPLIT"):
            for g in REJ_GENS:
                add_chunks("REJ_SMALL", g, 0, SMALL_HI, 0, 0, 1, lk, 1 << 22)
                add_chunks("REJ_TIME", g, TIME_LO, TIME_HI, 0, 0, 1, lk, 1 << 22)
        # SPLIT segmentation (lens_split.txt, all 10 stream gens, SMALL U TIME, mode0 OI=16 OB=1)
        for g in STREAM_GENS:
            add_chunks("SPLIT_SMALL", g, 0, SMALL_HI, 0, 16, 1, "SPLIT", 1 << 24)
            add_chunks("SPLIT_TIME", g, TIME_LO, TIME_HI, 0, 16, 1, "SPLIT", 1 << 24)

    if preset == "mega_plus":
        for g in FAST_NON_MT:
            add_chunks("FULL32_M1", g, 0, FULL_HI, 1, 4, 0, "JOIN", 1 << 26)
            add_chunks("FULL32_M2", g, 0, FULL_HI, 2, 4, 0, "JOIN", 1 << 26)

    return jobs


def parse_summary_line(line: str) -> dict:
    d = {}
    for tok in line.strip().split()[1:]:
        if "=" in tok:
            k, v = tok.split("=", 1)
            if k == "survive_hist":
                d[k] = [int(x) for x in v.split(",")]
            elif k in ("lo", "hi", "mode", "OI", "OB", "interval_tests", "bin_tests", "passes"):
                d[k] = int(v)
            else:
                d[k] = v
    return d


def write_reports(meta: dict, job_records: list[dict], lens_map: dict[str, list[int]]):
    groups = {}
    all_passes = []
    crossers = []
    for rec in job_records:
        grp = f"{rec['group']}:{rec['gen']}:{rec['len_key']}:m{rec['mode']}:ob{rec['ob']}"
        g = groups.setdefault(grp, {
            "group": rec["group"], "gen": rec["gen"], "len_key": rec["len_key"],
            "mode": rec["mode"], "oi": rec["oi"], "ob": rec["ob"],
            "seeds": 0, "interval_tests": 0, "bin_tests": 0,
            "passes": 0, "elapsed_s": 0.0, "max_surv": 0, "hist": [0] * 65,
        })
        s = rec["summary"]
        g["seeds"] += rec["hi"] - rec["lo"]
        g["interval_tests"] += s.get("interval_tests", 0)
        g["bin_tests"] += s.get("bin_tests", 0)
        g["passes"] += s.get("passes", 0)
        g["elapsed_s"] += rec.get("elapsed_s", 0.0)
        is_rej = rec["gen"] in REJ_GENS
        for i, v in enumerate(s.get("survive_hist", [])[:65]):
            g["hist"][i] += v
            if v > 0:
                val = (i * 4) if is_rej else i
                if val > g["max_surv"]:
                    g["max_surv"] = val
        for p_line in rec.get("pass_lines", []):
            parts = p_line.split()
            entry = {"raw": p_line, "len_key": rec["len_key"]}
            if len(parts) >= 8:
                gen = parts[1]
                seed = int(parts[2])
                m = int(parts[3].replace("mode", ""))
                test = parts[4]
                n_val = int(parts[5])
                off = int(parts[6])
                rc = recheck_pass(gen, seed, m, test, n_val, off, lens_map[rec["len_key"]])
                entry["recheck"] = rc
                if rc.get("crosser"):
                    crossers.append(entry)
            all_passes.append(entry)

    payload = {
        "meta": meta,
        "groups": list(groups.values()),
        "passes": all_passes,
        "crossers": crossers,
        "chunks_completed": len(job_records),
    }
    json_path = OUT_DIR / "g1_results.json"
    json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    lines = [
        "=== Cicada 3301 / LP2 — Round 53 (C29) Lane G1 MEGA GPU Report (v2) ===",
        f"Timestamp UTC : {meta['timestamp_utc']}",
        f"Preset        : {meta['preset']}",
        f"Backend       : {meta['backend']}",
        f"GPU           : {meta['gpu_info'].get('nvidia_smi') or 'N/A'}",
        f"CUDA (nvcc)   : {meta['gpu_info'].get('nvcc_version') or 'N/A'}",
        f"OS / Python   : {meta['platform']}",
        f"JOIN  sha256  : {meta['sha_join']} (match={meta['sha_join'] == EXPECTED_SHA['JOIN']})",
        f"SPLIT sha256  : {meta['sha_split']} (match={meta['sha_split'] == EXPECTED_SHA['SPLIT']})",
        f"PREREG sha256 : {meta.get('prereg_sha256') or 'N/A'}",
        f"Selftest      : {meta['selftest_summary']}",
        f"Chunks done   : {len(job_records)}",
        f"Stage-1 passes: {len(all_passes)}",
        f"CROSSERS      : {len(crossers)}",
        "",
        "--- Coverage & Throughput by Group ---",
        f"{'GROUP':<38} {'SEEDS':>13} {'INT_TESTS':>14} {'BIN_TESTS':>15} {'MAX_S':>5} {'PASS':>5} {'SEC':>8} {'Ms/s':>7}",
    ]
    for g in groups.values():
        rate = (g["seeds"] / 1e6 / g["elapsed_s"]) if g["elapsed_s"] > 0 else 0.0
        lbl = f"{g['group']}:{g['gen']}:{g['len_key']}:m{g['mode']}"
        max_lbl = f"{g['max_surv']}"
        lines.append(
            f"{lbl:<38} {g['seeds']:>13,} {g['interval_tests']:>14,} {g['bin_tests']:>15,} "
            f"{max_lbl:>5} {g['passes']:>5} {g['elapsed_s']:>8.1f} {rate:>7.2f}"
        )
    if crossers:
        lines.append("")
        lines.append("!!! CROSSER CANDIDATES (FLAGGED FOR HUMAN ORACLE — DO NOT ADJUDICATE) !!!")
        for c in crossers:
            lines.append(f"  [{c['len_key']}] {c['raw']} | recheck={c['recheck']}")
    if all_passes:
        lines.append("")
        lines.append("--- Stage-1 Passes & Independent Python Recheck ---")
        for p in all_passes[:200]:
            lines.append(f"  [{p['len_key']}] {p['raw']} | recheck={p.get('recheck')}")
        if len(all_passes) > 200:
            lines.append(f"  ... ({len(all_passes) - 200} more in g1_results.json)")
    else:
        lines.append("")
        lines.append("RESULT: 0 stage-1 passes and 0 crossers across all completed chunks.")
    lines.append("")
    lines.append("Note: MAX_S is max survival out of 64 for stream interval tests, or approx (bucket*4)/256 for py3rb/npri.")
    report_path = OUT_DIR / "g1_report.txt"
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report_path, json_path


def interactive_menu() -> str:
    print("========================================================================")
    print("  Cicada 3301 / LP2 — Round 53 (C29) Lane G1 MEGA GPU Scanner (v2)")
    print("========================================================================")
    print("  [1] quick      — Проба всех 12 ген. + замер скорости RTX 4060 (~1 мин)")
    print("  [2] core32     — Полный 2^32 (JOIN, mode0, OI=16, 10 ген., ~32-40 мин)")
    print("  [3] mega       — ВСЁ (core32 + m2/m1 TIME+SMALL + py3rb/npri + SPLIT)")
    print("  [4] mega_plus  — mega + полный 2^32 m1/m2 для 5 быстрых не-MT ген.")
    print("  [5] selftest   — Только самопроверка (parity + CPython/NumPy + plants)")
    print("  [0] Выход")
    print("========================================================================")
    choice = input("Выберите режим [по умолч. 4 = mega_plus]: ").strip() or "4"
    mapping = {"1": "quick", "2": "core32", "3": "mega", "4": "mega_plus", "5": "selftest", "0": ""}
    if choice not in mapping:
        print(f"Неизвестный выбор: {choice}")
        sys.exit(1)
    if not mapping[choice]:
        sys.exit(0)
    return mapping[choice]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--preset", default=None,
        choices=["selftest", "quick", "core32", "mega", "mega_plus"],
    )
    ap.add_argument("--cpu", action="store_true", help="Сборка через g++ для проверки без NVIDIA GPU")
    ap.add_argument("--backend", default="auto", choices=["auto", "nvrtc", "nvcc", "cpu"])
    ap.add_argument("--block-size", type=int, default=128)
    ap.add_argument("--skip-selftest", action="store_true")
    ap.add_argument("--out-dir", type=str, default=None, help="Переопределить папку results/")
    args = ap.parse_args()

    global OUT_DIR, CHUNKS_DIR
    if args.out_dir:
        OUT_DIR = Path(args.out_dir)
        CHUNKS_DIR = OUT_DIR / "chunks"

    preset = args.preset if args.preset else interactive_menu()

    for label, path in (("JOIN", LEN_JOIN), ("SPLIT", LEN_SPLIT)):
        if not path.exists():
            print(f"[ОШИБКА] Не найден файл {path}")
            sys.exit(1)
    sha_join = sha256_file(LEN_JOIN)
    sha_split = sha256_file(LEN_SPLIT)
    print(f"[ФАЙЛ] lp2_lengths.txt SHA-256: {sha_join[:16]}... ({'OK' if sha_join == EXPECTED_SHA['JOIN'] else 'MISMATCH!'})")
    print(f"[ФАЙЛ] lens_split.txt  SHA-256: {sha_split[:16]}... ({'OK' if sha_split == EXPECTED_SHA['SPLIT'] else 'MISMATCH!'})")

    prereg_path = HERE / "PREREG.md"
    prereg_sha = sha256_file(prereg_path) if prereg_path.exists() else None
    if prereg_sha:
        print(f"[PREREG] SHA-256: {prereg_sha}")

    lens_map = {
        "JOIN": [int(x) for x in LEN_JOIN.read_text(encoding="utf-8").split()],
        "SPLIT": [int(x) for x in LEN_SPLIT.read_text(encoding="utf-8").split()],
    }
    file_map = {"JOIN": LEN_JOIN, "SPLIT": LEN_SPLIT}

    gpu_info = detect_gpu_info()
    print(f"[GPU]  {gpu_info.get('nvidia_smi') or 'не обнаружен'} | {gpu_info.get('nvcc_version') or 'nvcc не найден'}")

    force_cpu = args.cpu or args.backend == "cpu"
    nvrtc_runner = None
    bin_path = None
    backend = ""
    if not force_cpu and args.backend in ("auto", "nvrtc"):
        try:
            sys.path.insert(0, str(HERE))
            from nvrtc_backend import NVRTCScanner
            print("[ЯДРО] Запуск NVRTC (без cl.exe / Visual Studio) — компиляция/кэш 12 модулей...")
            nvrtc_runner = NVRTCScanner(CU_SRC, OUT_DIR / "cubin_cache", block_size=args.block_size)
            def _cb(idx, total, gname):
                print(f"  {pbar(idx/total)} {idx:>2}/{total} {gname:<8}", flush=True)
            nvrtc_runner.load_all_modules(progress_cb=_cb)
            backend = f"nvrtc-{nvrtc_runner.nvrtc_version} ({nvrtc_runner.arch_sm}, {nvrtc_runner.sm_count} SMs)"
            print(f"[ЯДРО] OK: {nvrtc_runner.gpu_name} | {backend} | DLL={nvrtc_runner.nvrtc_path}")
        except Exception as e:
            if args.backend == "nvrtc":
                print(f"[ОШИБКА] NVRTC не запустился: {e}")
                sys.exit(1)
            print(f"[ЯДРО] NVRTC недоступен ({e}), пробую nvcc...")
            nvrtc_runner = None

    if nvrtc_runner is None:
        bin_path, backend = build_binary(force_cpu, gpu_info)

    is_nvrtc = nvrtc_runner is not None
    runner = nvrtc_runner if is_nvrtc else bin_path

    try:
        selftest_res = {"skipped": True}
        selftest_summary = "SKIPPED"
        if not args.skip_selftest:
            selftest_res = run_selftest_with(runner, is_nvrtc, args.block_size)
            selftest_summary = (
                f"PASS ({selftest_res['stream_checks']} streams x 200, "
                f"{selftest_res['rej_checks']} rej x 60, "
                f"numpy={selftest_res['numpy_verified']}, "
                f"{len(selftest_res['plants'])}/{len(selftest_res['plants'])} plants)"
            )

        jobs = build_jobs(preset)
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        CHUNKS_DIR.mkdir(parents=True, exist_ok=True)

        meta = {
            "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "preset": preset,
            "backend": backend,
            "block_size": args.block_size,
            "gpu_info": gpu_info,
            "platform": f"{platform.platform()} | Python {platform.python_version()}",
            "sha_join": sha_join,
            "sha_split": sha_split,
            "prereg_sha256": prereg_sha,
            "selftest": selftest_res,
            "selftest_summary": selftest_summary,
        }

        if not jobs:
            report_path, json_path = write_reports(meta, [], lens_map)
            print(f"\n[ГОТОВО] Самопроверка завершена. Отчёт: {report_path}")
            return

        total_seeds = sum(j["hi"] - j["lo"] for j in jobs)
        already_done = sum(1 for j in jobs if (CHUNKS_DIR / f"{j['id']}.json").exists())
        done_seeds = 0
        done_elapsed = 0.0
        total_passes = 0
        records = []

        print(f"\n[СТАРТ] Режим: {preset} | Чанков: {len(jobs)} (готово ранее: {already_done}) | Всего seeds: {total_seeds:,}")
        print("-" * 78)
        t_all = time.perf_counter()
        for idx, j in enumerate(jobs, 1):
            cf = CHUNKS_DIR / f"{j['id']}.json"
            if cf.exists():
                rec = json.loads(cf.read_text(encoding="utf-8"))
                records.append(rec)
                done_seeds += j["hi"] - j["lo"]
                done_elapsed += rec.get("elapsed_s", 0.0)
                total_passes += len(rec.get("pass_lines", []))
                continue

            t0 = time.perf_counter()
            if is_nvrtc:
                pass_lines, summary = nvrtc_runner.run_chunk(
                    j["gen"], j["lo"], j["hi"], j["mode"], j["oi"], j["ob"],
                    j["len_key"], lens_map[j["len_key"]],
                )
            else:
                cmd = [
                    str(bin_path), j["gen"], str(j["lo"]), str(j["hi"]),
                    str(file_map[j["len_key"]]), str(j["mode"]), str(j["oi"]), str(j["ob"]), str(args.block_size),
                ]
                r = run_cmd(cmd, check=False)
                if r.returncode != 0:
                    print(f"[ОШИБКА] Чанк {j['id']} упал (rc={r.returncode}):\n{r.stderr}")
                    sys.exit(r.returncode)
                lines = r.stdout.strip().splitlines()
                pass_lines = [ln for ln in lines if ln.startswith("PASS ")]
                sum_lines = [ln for ln in lines if ln.startswith("SUMMARY ")]
                if not sum_lines:
                    print(f"[ОШИБКА] Нет строки SUMMARY для {j['id']}:\n{r.stdout}")
                    sys.exit(1)
                summary = parse_summary_line(sum_lines[-1])
            elapsed = time.perf_counter() - t0
            rec = {**j, "elapsed_s": elapsed, "pass_lines": pass_lines, "summary": summary}
            tmp = cf.with_suffix(".tmp")
            tmp.write_text(json.dumps(rec), encoding="utf-8")
            tmp.replace(cf)
            records.append(rec)

            nseed = j["hi"] - j["lo"]
            done_seeds += nseed
            done_elapsed += elapsed
            total_passes += len(pass_lines)
            rate = (nseed / 1e6 / elapsed) if elapsed > 0 else 0.0
            avg_rate = (done_seeds / 1e6 / done_elapsed) if done_elapsed > 0 else 0.0
            rem_s = ((total_seeds - done_seeds) / 1e6 / avg_rate) if avg_rate > 0 else 0.0
            frac = done_seeds / total_seeds if total_seeds > 0 else 1.0
            tag = f"{j['group']}:{j['gen']}:{j['len_key']}:m{j['mode']}"
            print(
                f"{pbar(frac)} {frac*100:5.1f}% | {idx:>3}/{len(jobs)} {tag:<30} "
                f"{rate:>6.2f} Ms/s | pass={total_passes} | ETA {fmt_hms(rem_s)}",
                flush=True,
            )
            if pass_lines:
                print(f"  [!] STAGE-1 PASS: {pass_lines[:5]}", flush=True)

        wall = time.perf_counter() - t_all
        report_path, json_path = write_reports(meta, records, lens_map)
        print("-" * 78)
        print(f"{pbar(1.0)} 100.0% | ГОТОВО за {fmt_hms(wall)} | Stage-1 passes: {total_passes}")
        print(f"[ОТЧЁТ] {report_path}")
        print(f"[JSON]  {json_path}")
    finally:
        if nvrtc_runner is not None:
            nvrtc_runner.close()


if __name__ == "__main__":
    main()
