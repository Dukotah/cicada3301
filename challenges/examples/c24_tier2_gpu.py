#!/usr/bin/env python3
"""
C24 Tier 2 (java.util.Random, crib-free, no word marks) — Zero-MSVC NVRTC GPU Runner.

Modes:
  parity  - Test GPU kernel against known planted states (dev tier 2 or random X)
  bench   - Measure (pos, crib) checks/sec on RTX 4060
  sweep   - Checkpointed sweep of (pos in [0, n_ct-12], crib in [crib_start, crib_end))
"""
from __future__ import annotations

import argparse
import ctypes
import glob
import hashlib
import json
import os
import struct
import sys
import time
from pathlib import Path

import numpy as np

N_DIM = 12
L_COUNT = 131072
M31 = 1 << 31
MAX_HITS = 131072
HIT_STRUCT = struct.Struct("<IIII")
assert HIT_STRUCT.size == 16


def _find_nvrtc() -> tuple[ctypes.CDLL, str]:
    cands = []
    if os.name == "nt":
        roots = []
        cp = os.environ.get("CUDA_PATH")
        if cp:
            roots.append(Path(cp))
        roots.extend(sorted(Path(r"C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA").glob("v*"), reverse=True))
        for k, v in os.environ.items():
            if k.startswith("CUDA_PATH_V"):
                roots.append(Path(v))
        seen = set()
        for r in roots:
            for sub in ("bin/x64", "bin"):
                d = r / sub
                if d.is_dir() and str(d) not in seen:
                    seen.add(str(d))
                    cands.extend(sorted(d.glob("nvrtc64_*.dll"), reverse=True))
    else:
        for pat in ("/usr/local/cuda*/lib64/libnvrtc.so*", "/usr/lib/x86_64-linux-gnu/libnvrtc.so*"):
            cands.extend(Path(x) for x in sorted(glob.glob(pat), reverse=True))
    last = None
    for p in cands:
        try:
            if os.name == "nt" and hasattr(os, "add_dll_directory"):
                os.add_dll_directory(str(p.parent))
            return ctypes.CDLL(str(p)), str(p)
        except Exception as e:
            last = e
    raise RuntimeError(f"NVRTC not found (checked {len(cands)}). Last: {last}")


def _find_cuda() -> ctypes.CDLL:
    return ctypes.WinDLL("nvcuda.dll") if os.name == "nt" else ctypes.CDLL("libcuda.so.1")


class T2GpuEngine:
    def __init__(self, work_dir: Path, block_size: int = 128, arch: str = "sm_89"):
        self.work_dir = work_dir
        self.block_size = block_size
        self.cu = _find_cuda()
        self.nvrtc, self.nvrtc_path = _find_nvrtc()
        self._init_cuda(arch)

    def _ck(self, res, msg):
        if res != 0:
            raise RuntimeError(f"CUDA error {res}: {msg}")

    def _ck_n(self, res, msg):
        if res != 0:
            raise RuntimeError(f"NVRTC error {res}: {msg}")

    def _malloc(self, nbytes: int) -> ctypes.c_uint64:
        p = ctypes.c_uint64()
        self._ck(self.cu.cuMemAlloc_v2(ctypes.byref(p), ctypes.c_size_t(nbytes)), f"alloc {nbytes}")
        return p

    def _h2d(self, dst: ctypes.c_uint64, data: bytes):
        self._ck(self.cu.cuMemcpyHtoD_v2(dst, data, ctypes.c_size_t(len(data))), f"h2d {len(data)}")

    def _d2h(self, src: ctypes.c_uint64, nbytes: int) -> bytes:
        buf = ctypes.create_string_buffer(nbytes)
        self._ck(self.cu.cuMemcpyDtoH_v2(buf, src, ctypes.c_size_t(nbytes)), f"d2h {nbytes}")
        return buf.raw

    def _set_sym(self, name: str, data: bytes):
        ptr = ctypes.c_uint64()
        sz = ctypes.c_size_t()
        self._ck(self.cu.cuModuleGetGlobal_v2(ctypes.byref(ptr), ctypes.byref(sz), self.mod, name.encode()),
                 f"sym {name}")
        assert len(data) <= sz.value, f"{name}: {len(data)} > {sz.value}"
        self._ck(self.cu.cuMemcpyHtoD_v2(ptr, data, ctypes.c_size_t(len(data))), f"sym_h2d {name}")

    def _init_cuda(self, arch: str):
        cu = self.cu
        self._ck(cu.cuInit(0), "cuInit")
        dev = ctypes.c_int()
        self._ck(cu.cuDeviceGet(ctypes.byref(dev), 0), "cuDeviceGet")
        ctx = ctypes.c_void_p()
        self._ck(cu.cuCtxCreate_v2(ctypes.byref(ctx), 0, dev), "cuCtxCreate")
        self.ctx = ctx

        cu_src = (self.work_dir / "c24_tier2_gpu.cu").read_text(encoding="utf-8")
        cache = self.work_dir / ".nvrtc_cache"
        cache.mkdir(exist_ok=True)
        h = hashlib.sha256((cu_src + f"|{arch}").encode()).hexdigest()[:16]
        ptx_path = cache / f"t2_{h}.ptx"
        if ptx_path.is_file():
            ptx = ptx_path.read_bytes()
        else:
            prog = ctypes.c_void_p()
            self._ck_n(self.nvrtc.nvrtcCreateProgram(ctypes.byref(prog), cu_src.encode(), b"c24_t2_cuda.cu", 0, None, None),
                       "nvrtcCreateProgram")
            # No --use_fast_math: keep IEEE fp32 rounding exact for Babai rintf()
            opts = (ctypes.c_char_p * 1)(f"--gpu-architecture={arch}".encode())
            rc = self.nvrtc.nvrtcCompileProgram(prog, 1, opts)
            lsz = ctypes.c_size_t()
            self.nvrtc.nvrtcGetProgramLogSize(prog, ctypes.byref(lsz))
            ltxt = ""
            if lsz.value > 1:
                b = ctypes.create_string_buffer(lsz.value)
                self.nvrtc.nvrtcGetProgramLog(prog, b)
                ltxt = b.value.decode("utf-8", "replace")
            if rc != 0:
                self.nvrtc.nvrtcDestroyProgram(ctypes.byref(prog))
                raise RuntimeError(f"NVRTC failed ({rc}):\n{ltxt}")
            psz = ctypes.c_size_t()
            self._ck_n(self.nvrtc.nvrtcGetPTXSize(prog, ctypes.byref(psz)), "nvrtcGetPTXSize")
            pbuf = ctypes.create_string_buffer(psz.value)
            self._ck_n(self.nvrtc.nvrtcGetPTX(prog, pbuf), "nvrtcGetPTX")
            ptx = pbuf.raw
            self.nvrtc.nvrtcDestroyProgram(ctypes.byref(prog))
            ptx_path.write_bytes(ptx)
            if ltxt.strip():
                print(f"[NVRTC]\n{ltxt[:1000]}", flush=True)

        mod = ctypes.c_void_p()
        self._ck(cu.cuModuleLoadData(ctypes.byref(mod), ptx), "cuModuleLoadData")
        self.mod = mod
        fn = ctypes.c_void_p()
        self._ck(cu.cuModuleGetFunction(ctypes.byref(fn), mod, b"k_t2_sweep"), "get k_t2_sweep")
        self.fn = fn

        # Upload packed constants
        meta = json.loads((self.work_dir / "t2_meta.json").read_text(encoding="utf-8"))
        self.meta = meta
        self._set_sym("c_U29K", np.array(meta["u29k"], dtype=np.uint32).tobytes())
        self._set_sym("c_Rinv", np.array(meta["rinv"], dtype=np.float32).tobytes())
        self._set_sym("c_M31_Rinv", np.array(meta["m31_rinv"], dtype=np.float32).tobytes())
        self._set_sym("c_Ri", np.array(meta["ri_mod31"], dtype=np.uint32).tobytes())

        t0_bytes = (self.work_dir / "t0_soa.u32").read_bytes()
        bc_bytes = (self.work_dir / "bc_soa.f32").read_bytes()
        assert len(t0_bytes) == N_DIM * L_COUNT * 4
        assert len(bc_bytes) == N_DIM * L_COUNT * 4
        self.d_T0 = self._malloc(len(t0_bytes))
        self.d_BC = self._malloc(len(bc_bytes))
        self._h2d(self.d_T0, t0_bytes)
        self._h2d(self.d_BC, bc_bytes)

        self.d_nhits = self._malloc(4)
        self.d_hits = self._malloc(MAX_HITS * HIT_STRUCT.size)

    def set_ct(self, ct: np.ndarray):
        buf = np.zeros(4096, dtype=np.uint8)
        buf[:len(ct)] = ct
        self._set_sym("c_CT", buf.tobytes())
        self.n_ct = len(ct)

    def set_cribs(self, cribs: np.ndarray):
        assert cribs.ndim == 2 and cribs.shape[1] == N_DIM and cribs.dtype == np.uint8
        self.d_cribs = self._malloc(cribs.nbytes)
        self._h2d(self.d_cribs, cribs.tobytes())
        self.n_cribs = cribs.shape[0]

    def run_chunk(self, pos_start: int, pos_count: int, crib_start: int, crib_count: int) -> tuple[int, list[tuple[int, int, int, int]], float]:
        self._h2d(self.d_nhits, struct.pack("<I", 0))
        a_T0 = ctypes.c_uint64(self.d_T0.value)
        a_BC = ctypes.c_uint64(self.d_BC.value)
        a_cr = ctypes.c_uint64(self.d_cribs.value)
        a_nc = ctypes.c_int(self.n_cribs)
        a_ps = ctypes.c_int(pos_start)
        a_pc = ctypes.c_int(pos_count)
        a_cs = ctypes.c_int(crib_start)
        a_cc = ctypes.c_int(crib_count)
        a_nct = ctypes.c_int(self.n_ct)
        a_nh = ctypes.c_uint64(self.d_nhits.value)
        a_h = ctypes.c_uint64(self.d_hits.value)
        a_mh = ctypes.c_uint32(MAX_HITS)
        args = (ctypes.c_void_p * 12)(
            ctypes.addressof(a_T0), ctypes.addressof(a_BC), ctypes.addressof(a_cr),
            ctypes.addressof(a_nc), ctypes.addressof(a_ps), ctypes.addressof(a_pc),
            ctypes.addressof(a_cs), ctypes.addressof(a_cc), ctypes.addressof(a_nct),
            ctypes.addressof(a_nh), ctypes.addressof(a_h), ctypes.addressof(a_mh),
        )
        grid = (L_COUNT + self.block_size - 1) // self.block_size
        t0 = time.perf_counter()
        self._ck(self.cu.cuLaunchKernel(
            self.fn, grid, 1, 1, self.block_size, 1, 1, 0, None, args, None
        ), "launch k_t2_sweep")
        self._ck(self.cu.cuCtxSynchronize(), "sync")
        el = time.perf_counter() - t0
        nh = struct.unpack("<I", self._d2h(self.d_nhits, 4))[0]
        take = min(nh, MAX_HITS)
        raw = self._d2h(self.d_hits, take * HIT_STRUCT.size) if take else b""
        hits = [HIT_STRUCT.unpack_from(raw, i * HIT_STRUCT.size) for i in range(take)]
        return int(nh), hits, el


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("parity", "bench", "sweep"))
    ap.add_argument("--work-dir", default=".")
    ap.add_argument("--crib-start", type=int, default=0)
    ap.add_argument("--crib-end", type=int, default=500)
    ap.add_argument("--pos-chunk", type=int, default=100)
    ap.add_argument("--out", default="t2_hits.json")
    ap.add_argument("--max-seconds", type=float, default=600.0)
    a = ap.parse_args()

    wd = Path(a.work_dir).resolve()
    eng = T2GpuEngine(wd)
    ct = np.fromfile(wd / "tier2_ct.u8", dtype=np.uint8)
    cribs = np.fromfile(wd / "cribs.u8", dtype=np.uint8).reshape(-1, N_DIM)
    inv0 = int(eng.meta["inv0"])
    M48 = (1 << 48) - 1
    J_MULT = 0x5DEECE66D
    J_ADD = 0xB

    def check_x(X: int, ks: list[int]) -> bool:
        s = X
        for k in ks:
            if (s >> 17) % 29 != k:
                return False
            s = (s * J_MULT + J_ADD) & M48
        return True

    if a.mode == "parity":
        # Plant 32 random 48-bit states and synthetic ct/cribs
        import random
        rng = random.Random(2027)
        synth_ct = np.zeros(32 * N_DIM, dtype=np.uint8)
        synth_cr = np.zeros((32, N_DIM), dtype=np.uint8)
        true_X = []
        for i in range(32):
            X = rng.randrange(1 << 48)
            true_X.append(X)
            s = X
            for t in range(N_DIM):
                k = (s >> 17) % 29
                p = rng.randrange(29)
                synth_ct[i * N_DIM + t] = (p + k) % 29
                synth_cr[i, t] = p
                s = (s * J_MULT + J_ADD) & M48
        eng.set_ct(synth_ct)
        eng.set_cribs(synth_cr)
        found = 0
        for i in range(32):
            nh, hits, el = eng.run_chunk(i * N_DIM, 1, i, 1)
            xs = [(((x0 * inv0) % M31) << 17) | L for _, _, L, x0 in hits]
            if true_X[i] in xs:
                found += 1
            else:
                print(f"MISS i={i} nh={nh} true_L={true_X[i]&0x1FFFF} hits={hits[:3]}")
        print(f"PARITY: {found}/32 exact recovered!")
        assert found == 32
        return

    eng.set_ct(ct)
    eng.set_cribs(cribs)
    max_pos = len(ct) - N_DIM + 1

    if a.mode == "bench":
        nh, hits, el = eng.run_chunk(0, 200, 0, 100)
        q = 200 * 100
        print(f"BENCH: {q} (pos,crib) in {el:.4f}s => {q/el:.1f} q/s, hits={nh}, overflow={nh>MAX_HITS}")
        # Check exact_k rate
        exact = 0
        for pos, cidx, L, x0 in hits:
            X = (((x0 * inv0) % M31) << 17) | L
            ks = [int((int(ct[pos + t]) - int(cribs[cidx, t])) % 29) for t in range(N_DIM)]
            if check_x(X, ks):
                exact += 1
        print(f"  exact_k survivors: {exact}/{nh}")
        return

    # Checkpointed sweep
    out_p = wd / a.out
    state = {"crib_start": a.crib_start, "crib_end": a.crib_end, "pos_cursor": 0,
             "total_pos": max_pos, "total_checks": 0, "raw_hits": 0, "exact_hits": [], "elapsed_s": 0.0, "done": False}
    if out_p.is_file():
        old = json.loads(out_p.read_text(encoding="utf-8"))
        if old.get("crib_start") == a.crib_start and old.get("crib_end") == a.crib_end:
            state = old

    c_cnt = a.crib_end - a.crib_start
    t_wall = time.perf_counter()
    pos = int(state["pos_cursor"])
    while pos < max_pos:
        if time.perf_counter() - t_wall > a.max_seconds:
            print(f"SLICE_LIMIT reached at pos={pos}/{max_pos}", flush=True)
            break
        cnt = min(a.pos_chunk, max_pos - pos)
        nh, hits, el = eng.run_chunk(pos, cnt, a.crib_start, c_cnt)
        if nh > MAX_HITS:
            raise RuntimeError(f"Hit buffer overflow: {nh} > {MAX_HITS}")
        state["total_checks"] += cnt * c_cnt
        state["raw_hits"] += nh
        state["elapsed_s"] = round(state["elapsed_s"] + el, 3)
        for hp, hc, L, x0 in hits:
            X = (((x0 * inv0) % M31) << 17) | L
            ks = [int((int(ct[hp + t]) - int(cribs[hc, t])) % 29) for t in range(N_DIM)]
            if check_x(X, ks):
                state["exact_hits"].append([int(hp), int(hc), int(X)])
        pos += cnt
        state["pos_cursor"] = pos
        if pos % (a.pos_chunk * 5) == 0 or pos == max_pos:
            rate = state["total_checks"] / max(state["elapsed_s"], 1e-6)
            print(f"  pos={pos}/{max_pos}checks={state['total_checks']} rate={rate:.0f} q/s raw={state['raw_hits']} exact={len(state['exact_hits'])} el={state['elapsed_s']:.1f}s", flush=True)
            tmp = out_p.with_suffix(".tmp")
            tmp.write_text(json.dumps(state), encoding="utf-8")
            os.replace(tmp, out_p)

    if pos >= max_pos:
        state["done"] = True
    tmp = out_p.with_suffix(".tmp")
    tmp.write_text(json.dumps(state), encoding="utf-8")
    os.replace(tmp, out_p)
    print(f"DONE={state['done']} pos={pos}/{max_pos} total_checks={state['total_checks']} exact_hits={len(state['exact_hits'])} el={state['elapsed_s']:.2f}s")


if __name__ == "__main__":
    main()
