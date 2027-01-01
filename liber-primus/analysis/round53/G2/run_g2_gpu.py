#!/usr/bin/env python3
"""
Cicada 3301 / LP2 — Round 53 (C29) Lane G2 GPU Scanner
Zero-MSVC NVRTC + CUDA Driver API runner (pure Python stdlib + ctypes, Windows & Linux).
Executes the exact Py2.7-MT keyskip1 'exact' (S2) beam decoder on panel-R51-14 (and panel-R36 12-reg
simultaneously) across all 6 Round 36 state_after intervals (1,950,696,430 seeds = 45.4182% of 2^32).
"""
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

NRUNE = 29
LSCREEN = 120
NREG14 = 14
HIST_BINS = 2600
MAX_CANDS_PER_CHUNK = 65536

# struct G2Out { double pmax14, pmax12, beam_score; int32 arg14, arg12, ptr_end, n_skips, nchars; int32 pad; }
# Verify exact C alignment: 3*8 + 5*4 = 44 -> padded to 48 bytes!
G2OUT_STRUCT = struct.Struct("<dddiiiiixxxx")
assert G2OUT_STRUCT.size == 48

# struct G2Cand { uint32 seed, arg14_12; double pmax14, pmax12; } = 24 bytes
G2CAND_STRUCT = struct.Struct("<IIdd")
assert G2CAND_STRUCT.size == 24


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def build_step_tables(cipher: list[int]) -> tuple[bytes, bytes]:
    pm = bytearray(LSCREEN * NRUNE)
    vm = bytearray(LSCREEN * NRUNE)
    c0 = cipher[0]
    for k in range(NRUNE):
        pm[k] = (c0 - k) % NRUNE
    for i in range(1, LSCREEN):
        ci = cipher[i]
        delta = (ci - cipher[i - 1]) % NRUNE
        base = i * NRUNE
        for k in range(NRUNE):
            pm[base + k] = (ci - k) % NRUNE
            vm[base + k] = (k - delta) % NRUNE
    return bytes(pm), bytes(vm)


def unpack_ordered_f32_seed(packed: int) -> tuple[float, int]:
    if packed == 0:
        return -1e30, 0
    u = (packed >> 32) & 0xFFFFFFFF
    seed = packed & 0xFFFFFFFF
    if u & 0x80000000:
        bits = u ^ 0x80000000
    else:
        bits = (~u) & 0xFFFFFFFF
    val = struct.unpack("<f", struct.pack("<I", bits))[0]
    return float(val), int(seed)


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
        for p in os.environ.get("PATH", "").split(os.pathsep):
            d = Path(p)
            if d.is_dir():
                cands.extend(sorted(d.glob("nvrtc64_*.dll"), reverse=True))
    else:
        for pat in ("/usr/local/cuda*/lib64/libnvrtc.so*", "/usr/lib/x86_64-linux-gnu/libnvrtc.so*"):
            cands.extend(Path(x) for x in sorted(glob.glob(pat), reverse=True))
    last = None
    for p in cands:
        try:
            if os.name == "nt" and hasattr(os, "add_dll_directory"):
                try:
                    os.add_dll_directory(str(p.parent))
                except Exception:
                    pass
            return ctypes.CDLL(str(p)), str(p)
        except Exception as e:
            last = e
    raise RuntimeError(f"NVRTC library not found (checked {len(cands)}). Last error: {last}")


def _find_cuda_driver() -> ctypes.CDLL:
    return ctypes.WinDLL("nvcuda.dll") if os.name == "nt" else ctypes.CDLL("libcuda.so.1")


class G2GpuEngine:
    def __init__(self, work_dir: Path, meta: dict, block_size: int = 128):
        self.work_dir = work_dir
        self.meta = meta
        self.block_size = block_size
        self.cache_dir = work_dir / ".nvrtc_cache"
        self.cache_dir.mkdir(parents=True, exist_ok=True)

        self.nvrtc, self.nvrtc_path = _find_nvrtc()
        self.cuda = _find_cuda_driver()
        self._bind()

        mj, mn = ctypes.c_int(), ctypes.c_int()
        self._nvr_ok(self.nvrtc.nvrtcVersion(ctypes.byref(mj), ctypes.byref(mn)), "nvrtcVersion")
        self.nvrtc_ver = f"{mj.value}.{mn.value}"

        self._cu_ok(self.cuda.cuInit(0), "cuInit")
        self.dev = ctypes.c_int()
        self._cu_ok(self.cuda.cuDeviceGet(ctypes.byref(self.dev), 0), "cuDeviceGet")
        cc_mj, cc_mn, sms = ctypes.c_int(), ctypes.c_int(), ctypes.c_int()
        self._cu_ok(self.cuda.cuDeviceGetAttribute(ctypes.byref(cc_mj), 75, self.dev), "CC_MAJOR")
        self._cu_ok(self.cuda.cuDeviceGetAttribute(ctypes.byref(cc_mn), 76, self.dev), "CC_MINOR")
        self._cu_ok(self.cuda.cuDeviceGetAttribute(ctypes.byref(sms), 16, self.dev), "SM_COUNT")
        self.arch_sm = f"sm_{cc_mj.value}{cc_mn.value}"
        self.arch_compute = f"compute_{cc_mj.value}{cc_mn.value}"
        self.sm_count = sms.value
        nbuf = ctypes.create_string_buffer(256)
        self._cu_ok(self.cuda.cuDeviceGetName(nbuf, 256, self.dev), "cuDeviceGetName")
        self.gpu_name = nbuf.value.decode("utf-8", errors="replace").strip()

        self.ctx = ctypes.c_void_p()
        self._cu_ok(self._ctx_create(ctypes.byref(self.ctx), 0, self.dev), "cuCtxCreate")

        # Prefer max L1 cache over shared memory (local scratch dominates)
        if hasattr(self.cuda, "cuCtxSetCacheConfig"):
            self.cuda.cuCtxSetCacheConfig.argtypes = [ctypes.c_int]
            self.cuda.cuCtxSetCacheConfig(2)  # CU_FUNC_CACHE_PREFER_L1

        # Compile / load cached CUBIN or PTX
        cu_src = (work_dir / "g2_cuda.cu").read_text(encoding="utf-8")
        blob = self._compile_nvrtc(cu_src, "g2_cuda")
        self.mod = ctypes.c_void_p()
        bbuf = ctypes.create_string_buffer(blob, len(blob) + 1)
        self._cu_ok(self.cuda.cuModuleLoadData(ctypes.byref(self.mod), bbuf), "cuModuleLoadData")

        self.fn_eval_s1 = self._get_fn("g2_eval_seeds_s1")
        self.fn_eval_s2 = self._get_fn("g2_eval_seeds_s2")
        self.fn_sweep_s2 = self._get_fn("g2_sweep_s2")
        self.fn_sweep_s2_fast64 = self._get_fn("g2_sweep_s2_fast64")
        self.fn_sweep_s2_fast32 = self._get_fn("g2_sweep_s2_fast32")

        # Upload read-only model tables once (fits inside RTX 4060 24 MB L2)
        qtab_b = (work_dir / "g2_qtab.f64").read_bytes()
        qtab32_p = work_dir / "g2_qtab.f32"
        qtab32_b = qtab32_p.read_bytes() if qtab32_p.exists() else None
        lmt_b = (work_dir / "g2_lmt14.f32").read_bytes()
        mu_b = struct.pack(f"<{NREG14}d", *meta["mu14"])
        sd_b = struct.pack(f"<{NREG14}d", *meta["sd14"])
        self.d_qtab = self._alloc_upload(qtab_b, "qtab")
        self.d_qtab32 = self._alloc_upload(qtab32_b, "qtab32") if qtab32_b is not None else ctypes.c_uint64(0)
        self.d_lmt14 = self._alloc_upload(lmt_b, "lmt14")
        self.d_mu14 = self._alloc_upload(mu_b, "mu14")
        self.d_sd14 = self._alloc_upload(sd_b, "sd14")

        # Default target cipher tables
        pm_b, vm_b = build_step_tables(meta["c_screen"])
        self.d_pm = self._alloc_upload(pm_b, "pm")
        self.d_vm = self._alloc_upload(vm_b, "vm")
        self._loaded_cip_key = "c_screen"

        # Sweep output buffers
        self.d_hist14 = self._alloc(HIST_BINS * 8, "hist14")
        self.d_hist12 = self._alloc(HIST_BINS * 8, "hist12")
        self.d_best14 = self._alloc(8, "best14")
        self.d_best12 = self._alloc(8, "best12")
        self.d_cands = self._alloc(MAX_CANDS_PER_CHUNK * G2CAND_STRUCT.size, "cands")
        self.d_ncands = self._alloc(4, "ncands")

    def _pick(self, lib, *names):
        for n in names:
            if hasattr(lib, n):
                return getattr(lib, n)
        raise RuntimeError(f"Missing symbol {names}")

    def _bind(self):
        c = self.cuda
        self._ctx_create = self._pick(c, "cuCtxCreate_v2", "cuCtxCreate")
        self._ctx_destroy = self._pick(c, "cuCtxDestroy_v2", "cuCtxDestroy")
        self._mem_alloc = self._pick(c, "cuMemAlloc_v2", "cuMemAlloc")
        self._mem_free = self._pick(c, "cuMemFree_v2", "cuMemFree")
        self._h2d = self._pick(c, "cuMemcpyHtoD_v2", "cuMemcpyHtoD")
        self._d2h = self._pick(c, "cuMemcpyDtoH_v2", "cuMemcpyDtoH")
        self._memset = self._pick(c, "cuMemsetD8_v2", "cuMemsetD8")

        c.cuInit.argtypes = [ctypes.c_uint]
        c.cuDeviceGet.argtypes = [ctypes.POINTER(ctypes.c_int), ctypes.c_int]
        c.cuDeviceGetAttribute.argtypes = [ctypes.POINTER(ctypes.c_int), ctypes.c_int, ctypes.c_int]
        c.cuDeviceGetName.argtypes = [ctypes.c_char_p, ctypes.c_int, ctypes.c_int]
        self._ctx_create.argtypes = [ctypes.POINTER(ctypes.c_void_p), ctypes.c_uint, ctypes.c_int]
        self._ctx_destroy.argtypes = [ctypes.c_void_p]
        self._mem_alloc.argtypes = [ctypes.POINTER(ctypes.c_uint64), ctypes.c_size_t]
        self._mem_free.argtypes = [ctypes.c_uint64]
        self._h2d.argtypes = [ctypes.c_uint64, ctypes.c_void_p, ctypes.c_size_t]
        self._d2h.argtypes = [ctypes.c_void_p, ctypes.c_uint64, ctypes.c_size_t]
        self._memset.argtypes = [ctypes.c_uint64, ctypes.c_ubyte, ctypes.c_size_t]
        c.cuModuleLoadData.argtypes = [ctypes.POINTER(ctypes.c_void_p), ctypes.c_void_p]
        c.cuModuleGetFunction.argtypes = [ctypes.POINTER(ctypes.c_void_p), ctypes.c_void_p, ctypes.c_char_p]
        c.cuLaunchKernel.argtypes = [
            ctypes.c_void_p,
            ctypes.c_uint, ctypes.c_uint, ctypes.c_uint,
            ctypes.c_uint, ctypes.c_uint, ctypes.c_uint,
            ctypes.c_uint, ctypes.c_void_p,
            ctypes.POINTER(ctypes.c_void_p), ctypes.c_void_p,
        ]
        c.cuCtxSynchronize.argtypes = []
        c.cuGetErrorString.argtypes = [ctypes.c_int, ctypes.POINTER(ctypes.c_char_p)]

        nv = self.nvrtc
        nv.nvrtcVersion.argtypes = [ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int)]
        nv.nvrtcCreateProgram.argtypes = [
            ctypes.POINTER(ctypes.c_void_p), ctypes.c_char_p, ctypes.c_char_p,
            ctypes.c_int, ctypes.POINTER(ctypes.c_char_p), ctypes.POINTER(ctypes.c_char_p),
        ]
        nv.nvrtcCompileProgram.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.POINTER(ctypes.c_char_p)]
        nv.nvrtcGetProgramLogSize.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_size_t)]
        nv.nvrtcGetProgramLog.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
        nv.nvrtcDestroyProgram.argtypes = [ctypes.POINTER(ctypes.c_void_p)]
        nv.nvrtcGetPTXSize.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_size_t)]
        nv.nvrtcGetPTX.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
        if hasattr(nv, "nvrtcGetCUBINSize") and hasattr(nv, "nvrtcGetCUBIN"):
            nv.nvrtcGetCUBINSize.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_size_t)]
            nv.nvrtcGetCUBIN.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
        nv.nvrtcGetErrorString.argtypes = [ctypes.c_int]
        nv.nvrtcGetErrorString.restype = ctypes.c_char_p

    def _cu_ok(self, rc: int, msg: str):
        if rc != 0:
            s = ctypes.c_char_p()
            self.cuda.cuGetErrorString(rc, ctypes.byref(s))
            raise RuntimeError(f"CUDA error in {msg}: {s.value.decode('utf-8', 'replace') if s.value else rc}")

    def _nvr_ok(self, rc: int, msg: str):
        if rc != 0:
            s = self.nvrtc.nvrtcGetErrorString(rc)
            raise RuntimeError(f"NVRTC error in {msg}: {s.decode('utf-8', 'replace') if s else rc}")

    def _compile_nvrtc(self, src_text: str, name: str) -> bytes:
        h = hashlib.sha256(f"{self.nvrtc_ver}|{self.arch_sm}|{src_text}".encode("utf-8")).hexdigest()[:16]
        cubin_p = self.cache_dir / f"{name}_{self.arch_sm}_{h}.cubin"
        ptx_p = self.cache_dir / f"{name}_{self.arch_sm}_{h}.ptx"
        if cubin_p.exists():
            return cubin_p.read_bytes()
        if ptx_p.exists():
            return ptx_p.read_bytes()

        use_cubin = hasattr(self.nvrtc, "nvrtcGetCUBINSize") and hasattr(self.nvrtc, "nvrtcGetCUBIN")
        arch_opt = f"--gpu-architecture={self.arch_sm if use_cubin else self.arch_compute}"
        opts = [arch_opt.encode("utf-8"), b"--std=c++14", b"-diag-suppress", b"177"]
        c_opts = (ctypes.c_char_p * len(opts))(*opts)

        prog = ctypes.c_void_p()
        src_b = src_text.encode("utf-8")
        self._nvr_ok(
            self.nvrtc.nvrtcCreateProgram(ctypes.byref(prog), src_b, f"{name}.cu".encode("utf-8"), 0, None, None),
            "nvrtcCreateProgram",
        )
        try:
            rc = self.nvrtc.nvrtcCompileProgram(prog, len(opts), c_opts)
            if rc != 0:
                ls = ctypes.c_size_t()
                self.nvrtc.nvrtcGetProgramLogSize(prog, ctypes.byref(ls))
                lb = ctypes.create_string_buffer(max(1, ls.value))
                self.nvrtc.nvrtcGetProgramLog(prog, lb)
                log_txt = lb.value.decode("utf-8", "replace")
                if use_cubin:
                    self.nvrtc.nvrtcDestroyProgram(ctypes.byref(prog))
                    prog = ctypes.c_void_p()
                    self._nvr_ok(
                        self.nvrtc.nvrtcCreateProgram(ctypes.byref(prog), src_b, f"{name}.cu".encode("utf-8"), 0, None, None),
                        "nvrtcCreateProgram(PTX)",
                    )
                    opts2 = [f"--gpu-architecture={self.arch_compute}".encode("utf-8"), b"--std=c++14", b"-diag-suppress", b"177"]
                    c_opts2 = (ctypes.c_char_p * len(opts2))(*opts2)
                    rc2 = self.nvrtc.nvrtcCompileProgram(prog, len(opts2), c_opts2)
                    if rc2 != 0:
                        ls2 = ctypes.c_size_t()
                        self.nvrtc.nvrtcGetProgramLogSize(prog, ctypes.byref(ls2))
                        lb2 = ctypes.create_string_buffer(max(1, ls2.value))
                        self.nvrtc.nvrtcGetProgramLog(prog, lb2)
                        raise RuntimeError(f"NVRTC failed:\n{log_txt}\nPTX retry:\n{lb2.value.decode('utf-8', 'replace')}")
                    use_cubin = False
                else:
                    raise RuntimeError(f"NVRTC failed:\n{log_txt}")

            sz = ctypes.c_size_t()
            if use_cubin:
                self._nvr_ok(self.nvrtc.nvrtcGetCUBINSize(prog, ctypes.byref(sz)), "nvrtcGetCUBINSize")
                buf = ctypes.create_string_buffer(sz.value)
                self._nvr_ok(self.nvrtc.nvrtcGetCUBIN(prog, buf), "nvrtcGetCUBIN")
                data = buf.raw
                cubin_p.write_bytes(data)
            else:
                self._nvr_ok(self.nvrtc.nvrtcGetPTXSize(prog, ctypes.byref(sz)), "nvrtcGetPTXSize")
                buf = ctypes.create_string_buffer(sz.value)
                self._nvr_ok(self.nvrtc.nvrtcGetPTX(prog, buf), "nvrtcGetPTX")
                data = buf.raw
                ptx_p.write_bytes(data)
            return data
        finally:
            if prog.value:
                self.nvrtc.nvrtcDestroyProgram(ctypes.byref(prog))

    def _get_fn(self, name: str) -> ctypes.c_void_p:
        fn = ctypes.c_void_p()
        self._cu_ok(self.cuda.cuModuleGetFunction(ctypes.byref(fn), self.mod, name.encode("utf-8")), f"getFunc {name}")
        return fn

    def _alloc(self, nbytes: int, name: str) -> ctypes.c_uint64:
        p = ctypes.c_uint64()
        self._cu_ok(self._mem_alloc(ctypes.byref(p), nbytes), f"alloc {name}")
        return p

    def _alloc_upload(self, data: bytes, name: str) -> ctypes.c_uint64:
        p = self._alloc(len(data), name)
        self._cu_ok(self._h2d(p, data, len(data)), f"H2D {name}")
        return p

    def _set_cipher(self, key: str, cipher: list[int]):
        if self._loaded_cip_key == key:
            return
        pm_b, vm_b = build_step_tables(cipher)
        self._cu_ok(self._h2d(self.d_pm, pm_b, len(pm_b)), f"H2D pm({key})")
        self._cu_ok(self._h2d(self.d_vm, vm_b, len(vm_b)), f"H2D vm({key})")
        self._loaded_cip_key = key

    def eval_seeds(self, lane: str, seeds: list[int], cip_key: str, cipher: list[int]) -> tuple[list[tuple], list[list[int]]]:
        self._set_cipher(cip_key, cipher)
        n = len(seeds)
        sb = struct.pack(f"<{n}I", *seeds)
        d_s = self._alloc_upload(sb, "seeds")
        d_o = self._alloc(n * G2OUT_STRUCT.size, "outs")
        d_p = self._alloc(n * LSCREEN, "plains")
        try:
            c_n = ctypes.c_int(n)
            params = [d_s, c_n, self.d_pm, self.d_vm, self.d_qtab, self.d_lmt14, self.d_mu14, self.d_sd14, d_o, d_p]
            args = (ctypes.c_void_p * len(params))(*[ctypes.cast(ctypes.byref(x), ctypes.c_void_p) for x in params])
            fn = self.fn_eval_s1 if lane == "S1" else self.fn_eval_s2
            bs = min(64, max(1, n))
            grid = (n + bs - 1) // bs
            self._cu_ok(self.cuda.cuLaunchKernel(fn, grid, 1, 1, bs, 1, 1, 0, None, args, None), f"launch eval_{lane}")
            self._cu_ok(self.cuda.cuCtxSynchronize(), f"sync eval_{lane}")

            ob = ctypes.create_string_buffer(n * G2OUT_STRUCT.size)
            pb = ctypes.create_string_buffer(n * LSCREEN)
            self._cu_ok(self._d2h(ob, d_o, len(ob)), "D2H outs")
            self._cu_ok(self._d2h(pb, d_p, len(pb)), "D2H plains")
            outs = [G2OUT_STRUCT.unpack_from(ob.raw, i * G2OUT_STRUCT.size) for i in range(n)]
            plains = [list(pb.raw[i * LSCREEN:(i + 1) * LSCREEN]) for i in range(n)]
            return outs, plains
        finally:
            self._mem_free(d_s)
            self._mem_free(d_o)
            self._mem_free(d_p)

    def sweep_s2_chunk(self, start_seed: int, count: int, save_bar: float,
                       block_size: int | None = None, kernel: str = "fast64") -> dict:
        self._set_cipher("c_screen", self.meta["c_screen"])
        bs = block_size or self.block_size
        self._cu_ok(self._memset(self.d_hist14, 0, HIST_BINS * 8), "zero hist14")
        self._cu_ok(self._memset(self.d_hist12, 0, HIST_BINS * 8), "zero hist12")
        self._cu_ok(self._memset(self.d_best14, 0, 8), "zero best14")
        self._cu_ok(self._memset(self.d_best12, 0, 8), "zero best12")
        self._cu_ok(self._memset(self.d_ncands, 0, 4), "zero ncands")

        c_start = ctypes.c_uint32(start_seed)
        c_cnt = ctypes.c_uint32(count)
        c_bar = ctypes.c_double(save_bar)
        c_max = ctypes.c_uint32(MAX_CANDS_PER_CHUNK)
        if kernel == "fast32":
            if not self.d_qtab32.value:
                raise RuntimeError("g2_qtab.f32 missing for fast32 kernel")
            fn = self.fn_sweep_s2_fast32
            params = [
                c_start, c_cnt,
                self.d_pm, self.d_vm, self.d_qtab32, self.d_qtab, self.d_lmt14, self.d_mu14, self.d_sd14,
                c_bar,
                self.d_hist14, self.d_hist12, self.d_best14, self.d_best12,
                self.d_cands, self.d_ncands, c_max,
            ]
        elif kernel == "fast64":
            fn = self.fn_sweep_s2_fast64
            params = [
                c_start, c_cnt,
                self.d_pm, self.d_vm, self.d_qtab, self.d_lmt14, self.d_mu14, self.d_sd14,
                c_bar,
                self.d_hist14, self.d_hist12, self.d_best14, self.d_best12,
                self.d_cands, self.d_ncands, c_max,
            ]
        else:
            fn = self.fn_sweep_s2
            params = [
                c_start, c_cnt,
                self.d_pm, self.d_vm, self.d_qtab, self.d_lmt14, self.d_mu14, self.d_sd14,
                c_bar,
                self.d_hist14, self.d_hist12, self.d_best14, self.d_best12,
                self.d_cands, self.d_ncands, c_max,
            ]
        args = (ctypes.c_void_p * len(params))(*[ctypes.cast(ctypes.byref(x), ctypes.c_void_p) for x in params])
        grid = (count + bs - 1) // bs

        t0 = time.perf_counter()
        self._cu_ok(self.cuda.cuLaunchKernel(fn, grid, 1, 1, bs, 1, 1, 0, None, args, None), f"launch {kernel}")
        self._cu_ok(self.cuda.cuCtxSynchronize(), f"sync {kernel}")
        dt = time.perf_counter() - t0

        hb14 = ctypes.create_string_buffer(HIST_BINS * 8)
        hb12 = ctypes.create_string_buffer(HIST_BINS * 8)
        b14b = ctypes.create_string_buffer(8)
        b12b = ctypes.create_string_buffer(8)
        ncb = ctypes.create_string_buffer(4)
        self._cu_ok(self._d2h(hb14, self.d_hist14, len(hb14)), "D2H hist14")
        self._cu_ok(self._d2h(hb12, self.d_hist12, len(hb12)), "D2H hist12")
        self._cu_ok(self._d2h(b14b, self.d_best14, 8), "D2H best14")
        self._cu_ok(self._d2h(b12b, self.d_best12, 8), "D2H best12")
        self._cu_ok(self._d2h(ncb, self.d_ncands, 4), "D2H ncands")

        hist14 = list(struct.unpack(f"<{HIST_BINS}Q", hb14.raw))
        hist12 = list(struct.unpack(f"<{HIST_BINS}Q", hb12.raw))
        assert sum(hist14) == count, f"hist14 conservation failed: {sum(hist14)} != {count}"
        assert sum(hist12) == count, f"hist12 conservation failed: {sum(hist12)} != {count}"

        best14_f, best14_seed = unpack_ordered_f32_seed(struct.unpack("<Q", b14b.raw)[0])
        best12_f, best12_seed = unpack_ordered_f32_seed(struct.unpack("<Q", b12b.raw)[0])
        n_total = struct.unpack("<I", ncb.raw)[0]
        n_read = min(n_total, MAX_CANDS_PER_CHUNK)
        overflow = max(0, n_total - MAX_CANDS_PER_CHUNK)
        cands = []
        if n_read > 0:
            cb = ctypes.create_string_buffer(n_read * G2CAND_STRUCT.size)
            self._cu_ok(self._d2h(cb, self.d_cands, len(cb)), "D2H cands")
            for i in range(n_read):
                seed, packed_arg, p14, p12 = G2CAND_STRUCT.unpack_from(cb.raw, i * G2CAND_STRUCT.size)
                cands.append({
                    "seed": int(seed),
                    "pmax14": float(p14),
                    "pmax12": float(p12),
                    "arg14": int(packed_arg >> 8),
                    "arg12": int(packed_arg & 0xFF),
                })

        return {
            "hist14": hist14,
            "hist12": hist12,
            "best14_approx": best14_f,
            "best14_seed": best14_seed,
            "best12_approx": best12_f,
            "best12_seed": best12_seed,
            "cands": cands,
            "n_cands_total": int(n_total),
            "overflow": int(overflow),
            "elapsed_s": dt,
            "seeds_per_s": count / dt if dt > 0 else 0.0,
        }


def run_selftest(eng: G2GpuEngine, meta: dict) -> dict:
    print("[SELFTEST] 1/5 V1 vector parity (64 seeds, S1 pair, GPU vs engine.dat)...", flush=True)
    vecs = meta["vectors"]
    outs, plains = eng.eval_seeds("S1", [v["seed"] for v in vecs], "c_screen", meta["c_screen"])
    worst_dp = 0.0
    worst_db = 0.0
    for v, o, pl in zip(vecs, outs, plains):
        p14, p12, bsc, a14, a12, ptr_end, n_skips, nchars = o
        dp = abs(p12 - v["pmax"])
        db = abs(bsc - v["beam_score"])
        worst_dp = max(worst_dp, dp)
        worst_db = max(worst_db, db)
        if pl != v["plain"] or dp > 1e-12 or db > 1e-12 or ptr_end != v["ptr_end"] or n_skips != v["n_skips"] or nchars != v["nchars"]:
            raise RuntimeError(f"V1 GPU FAIL seed={v['seed']}: dp={dp:.3e} db={db:.3e} ptr={ptr_end}/{v['ptr_end']} sk={n_skips}/{v['n_skips']}")
    print(f"  OK: 64/64 exact (worst |dpmax|={worst_dp:.3e}, |dbeam|={worst_db:.3e})", flush=True)

    print("[SELFTEST] 2/5 V2 planted control (seed 777, S1 pair)...", flush=True)
    outs, plains = eng.eval_seeds("S1", [meta["plant_seed"]], "plant777", meta["plant_cipher"])
    p14, p12, _, a14, _, _, _, _ = outs[0]
    dp = abs(p12 - meta["plant_pmax12"])
    if plains[0] != meta["plant_plain"] or dp > 1e-12:
        raise RuntimeError(f"V2 GPU FAIL: p12={p12} ref={meta['plant_pmax12']} |d|={dp:.3e}")
    print(f"  OK: seed 777 pmax12={p12:.12f} pmax14={p14:.12f} arg14={a14} |d|={dp:.3e}", flush=True)

    print("[SELFTEST] 3/5 Published anchors (S2 exact + S1 pair)...", flush=True)
    anchor_res = []
    for a in meta["anchors"]:
        lane = a.get("lane", "S2")
        outs, _ = eng.eval_seeds(lane, [a["seed"]], "c_screen", meta["c_screen"])
        p14, p12, _, a14, _, _, _, _ = outs[0]
        exp = a.get("exp_pmax12")
        dp = abs(p12 - exp) if exp is not None else 0.0
        if exp is not None and dp > 1e-12:
            raise RuntimeError(f"Anchor FAIL {lane} seed={a['seed']}: got {p12} exp {exp} |d|={dp:.3e}")
        print(f"  OK: {lane} seed={a['seed']} pmax12={p12:.12f} pmax14={p14:.12f} arg14={a14} |d|={dp:.3e}", flush=True)
        anchor_res.append({"lane": lane, "seed": a["seed"], "pmax12": p12, "pmax14": p14, "arg14": a14, "diff_pmax12": dp})

    print("[SELFTEST] 4/5 Held-out S2 exact plants (EN_LETTER & LA_LETTER)...", flush=True)
    ep_res = []
    for ep in meta["extra_plants"]:
        outs, plains = eng.eval_seeds("S2", [ep["seed"]], f"ep_{ep['name']}", ep["cipher"])
        p14, p12, _, a14, _, _, _, _ = outs[0]
        dp = abs(p14 - ep["exp_pmax14"])
        if plains[0] != ep["plain"] or dp > 1e-12:
            raise RuntimeError(f"S2 plant FAIL {ep['name']}: plain_ok={plains[0]==ep['plain']} |d|={dp:.3e}")
        reg_name = meta["registers"][a14]
        print(f"  OK: {ep['name']} seed={ep['seed']} pmax14={p14:.12f} arg14={reg_name} |d|={dp:.3e}", flush=True)
        ep_res.append({"name": ep["name"], "seed": ep["seed"], "pmax12": p12, "pmax14": p14, "arg14": reg_name, "diff_pmax14": dp})

    print("[SELFTEST] 5/5 Natural exact-skip S2 plant (5 events / 7 skips)...", flush=True)
    sp = meta["exact_skip_plant"]
    outs, plains = eng.eval_seeds("S2", [sp["seed"]], "exact_skip_plant", sp["cipher"])
    p14, p12, _, a14, _, ptr_end, n_skips, _ = outs[0]
    dp = abs(p14 - sp["pmax14"])
    if plains[0] != sp["expected_plain"] or dp > 1e-12 or n_skips != sp["n_skips"]:
        raise RuntimeError(f"Exact-skip S2 plant FAIL: |d|={dp:.3e} skips={n_skips}/{sp['n_skips']}")
    reg_name = meta["registers"][a14]
    print(f"  OK: seed={sp['seed']} pmax14={p14:.12f} arg14={reg_name} skips={n_skips} ptr_end={ptr_end} ({sp['exact_matches_of_true']}/120 true runes) |d|={dp:.3e}", flush=True)

    return {
        "status": "PASS",
        "v1_worst_dpmax": worst_dp,
        "v1_worst_dbeam": worst_db,
        "v2_plant777_pmax12": meta["plant_pmax12"],
        "anchors": anchor_res,
        "extra_plants": ep_res,
        "exact_skip_plant": {
            "seed": sp["seed"], "pmax14": p14, "pmax12": p12, "arg14": reg_name,
            "n_skips": n_skips, "ptr_end": ptr_end, "exact_matches_of_true": sp["exact_matches_of_true"],
        },
    }


def atomic_json_write(path: Path, obj: dict):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=1), encoding="utf-8")
    os.replace(tmp, path)


def run_bench(eng: G2GpuEngine, meta: dict, bench_n: int):
    # Guarantee anchor 325254043 is inside the benchmark window!
    start = 325254043 - (bench_n // 2)
    print(f"[BENCH] Sweeping {bench_n:,} S2 seeds starting at {start:,} (contains anchor 325254043)...", flush=True)
    # Reference baseline (exact orig)
    _ = eng.sweep_s2_chunk(start, 4096, 6.5, block_size=128, kernel="orig")
    ref = eng.sweep_s2_chunk(start, bench_n, 6.5, block_size=128, kernel="orig")
    print(f"  orig   b=128 -> {ref['elapsed_s']:.3f}s | {ref['seeds_per_s']:,.0f} seeds/s | ETA(1.95B)={(1_950_696_430/ref['seeds_per_s'])/60:.1f} min | anchor OK", flush=True)
    best_cfg = ("orig", 128, ref["seeds_per_s"])
    kernels = ["fast64"] + (["fast32"] if eng.d_qtab32.value else [])
    for kern in kernels:
        for bs in (64, 128, 256):
            r = eng.sweep_s2_chunk(start, bench_n, 6.5, block_size=bs, kernel=kern)
            sps = r["seeds_per_s"]
            eta_min = (1_950_696_430 / sps) / 60.0 if sps > 0 else 9999.0
            l1_14 = sum(abs(a - b) for a, b in zip(r["hist14"], ref["hist14"]))
            l1_12 = sum(abs(a - b) for a, b in zip(r["hist12"], ref["hist12"]))
            tol = 1e-4 if kern == "fast32" else 1e-12
            has_anchor = any(c["seed"] == 325254043 and abs(c["pmax12"] - 7.125634315257355) < tol for c in r["cands"])
            print(f"  {kern:6s} b={bs:3d} -> {r['elapsed_s']:.3f}s | {sps:,.0f} seeds/s | ETA(1.95B)={eta_min:.1f} min | L1_14={l1_14} L1_12={l1_12} | anchor={'OK' if has_anchor else 'MISS'} | best14={r['best14_approx']:.6f}@{r['best14_seed']}", flush=True)
            if not has_anchor:
                raise RuntimeError(f"Bench sweep missed anchor 325254043 at {kern} b={bs}!")
            if kern == "fast64" and (l1_14 != 0 or l1_12 != 0):
                raise RuntimeError(f"fast64 histogram NOT bit-exact! L1_14={l1_14}, L1_12={l1_12}")
            if sps > best_cfg[2]:
                best_cfg = (kern, bs, sps)
    print(f"[BENCH] Fastest: kernel={best_cfg[0]} block_size={best_cfg[1]} ({best_cfg[2]:,.0f} seeds/s, ETA for 1.95B = {(1_950_696_430/best_cfg[2])/60:.1f} min)", flush=True)
    return {"best_kernel": best_cfg[0], "best_block_size": best_cfg[1], "seeds_per_s": best_cfg[2]}


def run_full_sweep(eng: G2GpuEngine, meta: dict, selftest_info: dict, prereg_sha: str,
                   chunk_size: int, save_bar: float, block_size: int, kernel: str):
    res_dir = eng.work_dir / "results"
    res_dir.mkdir(parents=True, exist_ok=True)
    ckpt_path = res_dir / "g2_checkpoint.json"
    out_json = res_dir / "g2_results.json"
    out_txt = res_dir / "g2_report.txt"

    intervals = meta["r36_state_after_intervals"]
    chunks = []
    for itv in intervals:
        w, s, e = int(itv["worker"]), int(itv["start"]), int(itv["end"])
        cur = s
        while cur < e:
            n = min(chunk_size, e - cur)
            chunks.append({"worker": w, "start": cur, "count": n})
            cur += n

    total_seeds = sum(c["count"] for c in chunks)
    assert total_seeds == 1_950_696_430, f"Unexpected interval sum: {total_seeds}"

    # Resume checkpoint if matching prereg & total_seeds
    if ckpt_path.exists():
        st = json.loads(ckpt_path.read_text(encoding="utf-8"))
        if st.get("prereg_sha256") != prereg_sha or st.get("total_seeds") != total_seeds or st.get("save_bar") != save_bar:
            print("[WARN] Existing checkpoint mismatch; starting fresh.", flush=True)
            st = None
    else:
        st = None

    if st is None:
        st = {
            "prereg_sha256": prereg_sha,
            "gpu_name": eng.gpu_name,
            "arch_sm": eng.arch_sm,
            "nvrtc_ver": eng.nvrtc_ver,
            "block_size": block_size,
            "chunk_size": chunk_size,
            "save_bar": save_bar,
            "total_seeds": total_seeds,
            "done_chunks": 0,
            "seeds_done": 0,
            "elapsed_total_s": 0.0,
            "hist14": [0] * HIST_BINS,
            "hist12": [0] * HIST_BINS,
            "cands": [],
            "cand_overflow_total": 0,
            "best14_approx": -1e30,
            "best14_seed": 0,
            "best12_approx": -1e30,
            "best12_seed": 0,
            "worker_best": {str(i): {"best14": -1e30, "seed14": 0, "best12": -1e30, "seed12": 0, "seeds": 0} for i in range(6)},
        }

    done_k = int(st["done_chunks"])
    print(f"[SWEEP] Total chunks={len(chunks)} (resumed at {done_k}) | total_seeds={total_seeds:,} | save_bar={save_bar} | block={block_size}", flush=True)
    t_wall0 = time.perf_counter()
    seeds_this_run = 0

    for idx in range(done_k, len(chunks)):
        ch = chunks[idx]
        r = eng.sweep_s2_chunk(ch["start"], ch["count"], save_bar, block_size=block_size, kernel=kernel)

        h14 = st["hist14"]
        h12 = st["hist12"]
        rh14 = r["hist14"]
        rh12 = r["hist12"]
        for b in range(HIST_BINS):
            if rh14[b]:
                h14[b] += rh14[b]
            if rh12[b]:
                h12[b] += rh12[b]

        st["cands"].extend(r["cands"])
        st["cand_overflow_total"] += r["overflow"]
        st["seeds_done"] += ch["count"]
        st["elapsed_total_s"] += r["elapsed_s"]
        seeds_this_run += ch["count"]
        st["done_chunks"] = idx + 1

        wb = st["worker_best"][str(ch["worker"])]
        wb["seeds"] += ch["count"]
        if r["best14_approx"] > wb["best14"]:
            wb["best14"] = r["best14_approx"]
            wb["seed14"] = r["best14_seed"]
        if r["best12_approx"] > wb["best12"]:
            wb["best12"] = r["best12_approx"]
            wb["seed12"] = r["best12_seed"]

        if r["best14_approx"] > st["best14_approx"]:
            st["best14_approx"] = r["best14_approx"]
            st["best14_seed"] = r["best14_seed"]
        if r["best12_approx"] > st["best12_approx"]:
            st["best12_approx"] = r["best12_approx"]
            st["best12_seed"] = r["best12_seed"]

        # Flush checkpoint every chunk (fast, ~150 KB)
        atomic_json_write(ckpt_path, st)

        pct = 100.0 * st["seeds_done"] / total_seeds
        avg_sps = seeds_this_run / max(1e-6, time.perf_counter() - t_wall0)
        rem_s = (total_seeds - st["seeds_done"]) / max(1.0, avg_sps)
        print(
            f"[{idx+1:4d}/{len(chunks)}] {pct:6.2f}% | w{ch['worker']} [{ch['start']:,}+{ch['count']:,}] "
            f"| {r['seeds_per_s']:,.0f} s/s (avg {avg_sps:,.0f}) "
            f"| cands={len(st['cands'])} ovf={st['cand_overflow_total']} "
            f"| best14={st['best14_approx']:.4f}@{st['best14_seed']} "
            f"| ETA {int(rem_s//60):02d}:{int(rem_s%60):02d}",
            flush=True,
        )

    assert sum(st["hist14"]) == total_seeds
    assert sum(st["hist12"]) == total_seeds

    # Re-score global best14/best12 seeds & top candidates at full float64 precision on GPU
    best_seeds = sorted({st["best14_seed"], st["best12_seed"]} | {c["seed"] for c in st["cands"] if c["pmax14"] >= 7.0 or c["pmax12"] >= 7.0})
    exact_top = []
    if best_seeds:
        outs, _ = eng.eval_seeds("S2", best_seeds, "c_screen", meta["c_screen"])
        for sd, o in zip(best_seeds, outs):
            p14, p12, bsc, a14, a12, ptr_end, n_skips, nchars = o
            exact_top.append({
                "seed": int(sd),
                "pmax14": float(p14),
                "pmax12": float(p12),
                "arg14": meta["registers"][a14],
                "arg12": meta["registers"][a12],
                "beam_score": float(bsc),
                "ptr_end": int(ptr_end),
                "n_skips": int(n_skips),
                "nchars": int(nchars),
            })
        exact_top.sort(key=lambda x: x["pmax14"], reverse=True)

    bar14 = float(meta["bar14_L120_N1e6"])
    bar12 = float(meta["bar12_L120_N1e6"])
    claim_s2 = float(meta["claim_bar_s2"])
    cross_bar14 = [c for c in st["cands"] if c["pmax14"] >= bar14]
    cross_bar12 = [c for c in st["cands"] if c["pmax12"] >= bar12]
    cross_claim_s2 = [c for c in st["cands"] if c["pmax14"] >= claim_s2]

    # Sort all saved candidates descending by pmax14
    st["cands"].sort(key=lambda x: x["pmax14"], reverse=True)
    for c in st["cands"]:
        c["arg14_name"] = meta["registers"][c["arg14"]]
        c["arg12_name"] = meta["registers"][c["arg12"]]

    final = {
        "lane": "Round 53 Lane G2 (VOL-S2-COMPLETE on panel-R51-14)",
        "relation": "keyskip1 'exact' (pair=0, max_skip=3, offset=0, sign=-1, beam_w=64, L=120)",
        "prereg_sha256": prereg_sha,
        "panel_r36_sha256": meta["panel_r36_sha256"],
        "panel_lm_f32_sha256": meta["panel_lm_f32_sha256"],
        "qtab_sha256": meta["qtab_sha256"],
        "lmt14_sha256": meta["lmt14_sha256"],
        "gpu": {"name": eng.gpu_name, "arch": eng.arch_sm, "sms": eng.sm_count, "nvrtc": eng.nvrtc_ver, "kernel": kernel, "block_size": block_size},
        "selftest": selftest_info,
        "intervals": intervals,
        "total_seeds": total_seeds,
        "coverage_fraction_2e32": total_seeds / (2 ** 32),
        "elapsed_kernel_s": st["elapsed_total_s"],
        "avg_seeds_per_s": total_seeds / max(1e-6, st["elapsed_total_s"]),
        "save_bar": save_bar,
        "bar14_L120_N1e6": bar14,
        "bar12_L120_N1e6": bar12,
        "claim_bar_s2_legacy": claim_s2,
        "hist14_sum": sum(st["hist14"]),
        "hist12_sum": sum(st["hist12"]),
        "hist14": st["hist14"],
        "hist12": st["hist12"],
        "n_cands_saved": len(st["cands"]),
        "cand_overflow_total": st["cand_overflow_total"],
        "n_crossers_bar14": len(cross_bar14),
        "n_crossers_bar12": len(cross_bar12),
        "n_crossers_claim_s2_legacy": len(cross_claim_s2),
        "best14": exact_top[0] if exact_top else {"seed": st["best14_seed"], "pmax14": st["best14_approx"]},
        "best12_approx": {"seed": st["best12_seed"], "pmax12": st["best12_approx"]},
        "worker_best": st["worker_best"],
        "exact_top_ge_7": exact_top,
        "cands": st["cands"],
    }
    atomic_json_write(out_json, final)

    lines = [
        "Cicada 3301 / LP2 — Round 53 (C29) Lane G2 GPU Report",
        "=" * 68,
        f"GPU:            {eng.gpu_name} ({eng.arch_sm}, {eng.sm_count} SMs, NVRTC {eng.nvrtc_ver})",
        f"PREREG SHA-256: {prereg_sha}",
        f"Total seeds:    {total_seeds:,} ({100.0*total_seeds/(2**32):.4f}% of 2^32)",
        f"Kernel time:    {st['elapsed_total_s']:.1f} s ({total_seeds/max(1e-6, st['elapsed_total_s']):,.0f} seeds/s)",
        f"Histogram sum:  hist14={sum(st['hist14']):,} hist12={sum(st['hist12']):,}",
        f"Save bar:       {save_bar} | Saved cands: {len(st['cands'])} | Overflow: {st['cand_overflow_total']}",
        f"Thresholds:     bar14={bar14:.4f} | bar12={bar12:.4f} | legacy_S2={claim_s2:.4f}",
        f"Crossers:       >=bar14: {len(cross_bar14)} | >=bar12: {len(cross_bar12)} | >=legacy_S2: {len(cross_claim_s2)}",
        "",
        "Top candidates (exact GPU float64 re-eval, >= 7.0):",
    ]
    for x in exact_top[:30]:
        lines.append(f"  seed={x['seed']:10d}  pmax14={x['pmax14']:.6f} ({x['arg14']:>10s})  pmax12={x['pmax12']:.6f} ({x['arg12']:>10s})  skips={x['n_skips']}  ptr={x['ptr_end']}")
    lines.append("")
    lines.append("Per-worker best:")
    for wk in sorted(st["worker_best"]):
        wb = st["worker_best"][wk]
        lines.append(f"  w{wk}: seeds={wb['seeds']:,}  best14={wb['best14']:.6f}@{wb['seed14']}  best12={wb['best12']:.6f}@{wb['seed12']}")
    out_txt.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print("\n".join(lines), flush=True)
    print(f"[DONE] Saved {out_json} and {out_txt}", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preset", choices=["selftest", "bench", "full"], default="selftest")
    ap.add_argument("--dir", type=Path, default=Path(__file__).resolve().parent)
    ap.add_argument("--kernel", choices=["orig", "fast64", "fast32"], default="fast64")
    ap.add_argument("--block-size", type=int, default=128)
    ap.add_argument("--chunk-size", type=int, default=4_194_304)
    ap.add_argument("--bench-n", type=int, default=262_144)
    ap.add_argument("--save-bar", type=float, default=6.5)
    args = ap.parse_args()

    wd = args.dir.resolve()
    meta = json.loads((wd / "g2_meta.json").read_text(encoding="utf-8"))

    # Verify table integrity
    q_sha = sha256_file(wd / "g2_qtab.f64")
    l_sha = sha256_file(wd / "g2_lmt14.f32")
    if q_sha != meta["qtab_sha256"]:
        raise RuntimeError(f"g2_qtab.f64 SHA mismatch: {q_sha} != {meta['qtab_sha256']}")
    if l_sha != meta["lmt14_sha256"]:
        raise RuntimeError(f"g2_lmt14.f32 SHA mismatch: {l_sha} != {meta['lmt14_sha256']}")
    print(f"[FILES] g2_qtab.f64 OK ({q_sha[:16]}...) | g2_lmt14.f32 OK ({l_sha[:16]}...)", flush=True)

    prereg_sha = "NONE"
    prereg_p = wd / "PREREG.md"
    prereg_sha_p = wd / "prereg.sha256"
    if prereg_p.exists() and prereg_sha_p.exists():
        prereg_sha = sha256_file(prereg_p)
        exp_sha = prereg_sha_p.read_text(encoding="utf-8").strip().split()[0]
        if prereg_sha != exp_sha:
            raise RuntimeError(f"PREREG.md SHA mismatch: {prereg_sha} != {exp_sha}")
        print(f"[PREREG] SHA-256 OK: {prereg_sha}", flush=True)
    elif args.preset == "full":
        raise RuntimeError("PREREG.md and prereg.sha256 are required for --preset full!")

    eng = G2GpuEngine(wd, meta, block_size=args.block_size)
    print(f"[GPU] {eng.gpu_name} | {eng.arch_sm} ({eng.sm_count} SMs) | NVRTC {eng.nvrtc_ver} ({eng.nvrtc_path})", flush=True)

    st_info = run_selftest(eng, meta)
    if args.preset == "selftest":
        return
    if args.preset == "bench":
        run_bench(eng, meta, args.bench_n)
        return
    run_full_sweep(eng, meta, st_info, prereg_sha, args.chunk_size, args.save_bar, args.block_size, args.kernel)


if __name__ == "__main__":
    main()
