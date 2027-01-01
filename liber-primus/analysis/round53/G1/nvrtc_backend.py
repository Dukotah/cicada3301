#!/usr/bin/env python3
"""
Zero-MSVC CUDA backend using NVRTC + CUDA Driver API (ctypes, stdlib only).
Works on Windows with CUDA Toolkit 11/12/13 (e.g. CUDA 13.0) WITHOUT cl.exe / Visual Studio.
Extracts the exact device core directly from sg_cuda.cu so algorithms match sg.c 100%.
"""
import ctypes
import glob
import hashlib
import os
import re
import struct
from pathlib import Path

KI = 64
KB = 256
N_NSET = 42
MAX_PASSES = 65536
PASS_STRUCT = struct.Struct("<Qiiii")  # seed(u64), test(i32), n(i32), off(i32), score(i32) = 24 B

NSET_HOST = [
     8,  9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23,
    24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40,
    48, 50, 64, 80, 96, 100, 128, 200, 256,
]

GEN_NAMES = ["py27", "py3u32", "mtg53", "mt32", "php5", "d48", "glibc", "bash42", "bash50", "msvc", "py3rb", "npri"]
GEN_ID = {g: i for i, g in enumerate(GEN_NAMES)}
GEN_ISINT = {
    "py27": 0, "py3u32": 1, "mtg53": 0, "mt32": 1, "php5": 1,
    "d48": 0, "glibc": 1, "bash42": 1, "bash50": 1, "msvc": 1,
    "py3rb": 1, "npri": 1,
}
REJ_GENS = {"py3rb", "npri"}


def build_init_table_bytes() -> bytes:
    t = [0] * 624
    t[0] = 19650218
    for i in range(1, 624):
        t[i] = (1812433253 * (t[i - 1] ^ (t[i - 1] >> 30)) + i) & 0xFFFFFFFF
    return struct.pack("<624I", *t)


def extract_device_core(cu_path: Path) -> str:
    """Extract exact device-side algorithms verbatim from sg_cuda.cu."""
    text = cu_path.read_text(encoding="utf-8")
    m_start = re.search(r"HD\s+static\s+INLINE\s+int\s+popcnt32", text)
    m_end = re.search(r"template\s*<int\s+GEN>\s*\nstatic\s+void\s+launch_for_gen", text)
    if not m_start or not m_end:
        raise RuntimeError("Could not locate popcnt32 / launch_for_gen markers in sg_cuda.cu")
    body = text[m_start.start():m_end.start()]
    # Remove host-only build_init_table helper (not allowed unannotated in NVRTC JIT)
    body = re.sub(
        r"static\s+void\s+build_init_table\s*\([^)]*\)\s*\{.*?\n\}\s*\n",
        "",
        body,
        flags=re.DOTALL,
    )
    # Remove host-only #ifdef __CUDACC__ wrapper around sg_kernel/sg_rej_kernel
    body = re.sub(r"^\s*#ifdef\s+__CUDACC__\s*$", "", body, flags=re.MULTILINE)
    return body


def build_gen_nvrtc_source(device_core: str, gen_name: str) -> str:
    gid = GEN_ID[gen_name]
    is_rej = gen_name in REJ_GENS
    header = f"""
typedef signed char int8_t;
typedef unsigned char uint8_t;
typedef short int16_t;
typedef unsigned short uint16_t;
typedef int int32_t;
typedef unsigned int uint32_t;
typedef long long int64_t;
typedef unsigned long long uint64_t;

#define HD __device__
#define INLINE __forceinline__
#define CONST_MEM __constant__

#define KI 64
#define TI 3
#define KB 256
#define TB 3
#define N_NSET 42
#define MAX_PASSES 65536u
#define REJ_RAW_CACHE 640

enum {{
    GEN_PY27 = 0,
    GEN_PY3U32,
    GEN_MTG53,
    GEN_MT32,
    GEN_PHP5,
    GEN_D48,
    GEN_GLIBC,
    GEN_BASH42,
    GEN_BASH50,
    GEN_MSVC,
    GEN_PY3RB,
    GEN_NPRI,
    GEN_COUNT
}};

CONST_MEM uint32_t c_INIT[624];
CONST_MEM uint8_t  c_LEN[KB];
CONST_MEM int      c_NSET[N_NSET];

typedef struct {{
    uint64_t seed;
    int32_t  test;
    int32_t  n;
    int32_t  off;
    int32_t  score;
}} PassRec;
"""
    if is_rej:
        wrappers = f"""
extern "C" __global__ void k_dump(uint64_t seed, int n, uint64_t *out) {{
    if (blockIdx.x == 0 && threadIdx.x == 0) {{
        GenCtx<{gid}> c;
        gen_seed<{gid}>(&c, seed, c_INIT);
        for (int i = 0; i < n; i++) out[i] = gen_draw<{gid}>(&c);
    }}
}}

extern "C" __global__ void k_dumpr(uint64_t seed, int n_range, int count, uint32_t *out) {{
    if (blockIdx.x == 0 && threadIdx.x == 0) {{
        int k_py = bit_length_u32((uint32_t)n_range);
        int shift_py = 32 - k_py;
        uint32_t mask_np = (1u << bit_length_u32((uint32_t)(n_range - 1))) - 1u;
        MtState mt;
        if ({gid} == GEN_PY3RB) mt_init_by_array1(mt.mt, (uint32_t)seed, c_INIT);
        else mt_init_genrand(mt.mt, (uint32_t)seed);
        mt.mti = 624;
        for (int i = 0; i < count; i++) {{
            uint32_t b;
            for (;;) {{
                uint32_t u = mt_next_word(mt.mt, &mt.mti, 0);
                b = ({gid} == GEN_PY3RB) ? (u >> shift_py) : (u & mask_np);
                if (b < (uint32_t)n_range) break;
            }}
            out[i] = b;
        }}
    }}
}}

extern "C" __global__ void k_rej(
    uint64_t lo, uint64_t hi, int OB,
    unsigned long long *d_hist, unsigned int *d_npass, PassRec *d_passes
) {{
    __shared__ unsigned int s_hist[KI + 1];
    for (int i = threadIdx.x; i <= KI; i += blockDim.x) s_hist[i] = 0u;
    __syncthreads();
    uint64_t idx = (uint64_t)blockIdx.x * blockDim.x + threadIdx.x;
    uint64_t s = lo + idx;
    if (s < hi) {{
        uint32_t raw_cache[REJ_RAW_CACHE];
        int max_sv = 0, pc = 0;
        PassRec lpass[16];
        rej_bin_eval<{gid}>(s, OB, c_INIT, c_LEN, c_NSET, raw_cache, &max_sv, &pc, lpass, 16);
        int bin_slot = max_sv >> 2;
        if (bin_slot > KI) bin_slot = KI;
        atomicAdd(&s_hist[bin_slot], 1u);
        for (int k = 0; k < pc; k++) {{
            unsigned int slot = atomicAdd(d_npass, 1u);
            if (slot < MAX_PASSES) d_passes[slot] = lpass[k];
        }}
    }}
    __syncthreads();
    for (int i = threadIdx.x; i <= KI; i += blockDim.x) {{
        if (s_hist[i]) atomicAdd(&d_hist[i], (unsigned long long)s_hist[i]);
    }}
}}
"""
    else:
        wrappers = f"""
extern "C" __global__ void k_dump(uint64_t seed, int n, uint64_t *out) {{
    if (blockIdx.x == 0 && threadIdx.x == 0) {{
        GenCtx<{gid}> c;
        gen_seed<{gid}>(&c, seed, c_INIT);
        for (int i = 0; i < n; i++) out[i] = gen_draw<{gid}>(&c);
    }}
}}

template <int MODE, int MAX_K>
__device__ __forceinline__ void sg_dev_body(
    uint64_t lo, uint64_t hi, int OI, int OB,
    unsigned long long *d_hist, unsigned int *d_npass, PassRec *d_passes
) {{
    __shared__ unsigned int s_hist[KI + 1];
    for (int i = threadIdx.x; i <= KI; i += blockDim.x) s_hist[i] = 0u;
    __syncthreads();
    uint64_t idx = (uint64_t)blockIdx.x * blockDim.x + threadIdx.x;
    uint64_t s = lo + idx;
    if (s < hi) {{
        uint64_t cache[MAX_K];
        int surv[16];
        int pc = 0;
        PassRec lpass[16];
        interval_and_bin_eval<{gid}>(s, MODE, OI, OB, c_INIT, c_LEN, c_NSET, cache, surv, &pc, lpass, 16);
        for (int o = 0; o < OI; o++) atomicAdd(&s_hist[surv[o]], 1u);
        for (int k = 0; k < pc; k++) {{
            unsigned int slot = atomicAdd(d_npass, 1u);
            if (slot < MAX_PASSES) d_passes[slot] = lpass[k];
        }}
    }}
    __syncthreads();
    for (int i = threadIdx.x; i <= KI; i += blockDim.x) {{
        if (s_hist[i]) atomicAdd(&d_hist[i], (unsigned long long)s_hist[i]);
    }}
}}

extern "C" __global__ void k_m0_fast(
    uint64_t lo, uint64_t hi, int OI, int OB,
    unsigned long long *d_hist, unsigned int *d_npass, PassRec *d_passes
) {{
    sg_dev_body<0, 80>(lo, hi, OI, 0, d_hist, d_npass, d_passes);
}}

extern "C" __global__ void k_m0_bin(
    uint64_t lo, uint64_t hi, int OI, int OB,
    unsigned long long *d_hist, unsigned int *d_npass, PassRec *d_passes
) {{
    sg_dev_body<0, 272>(lo, hi, OI, OB, d_hist, d_npass, d_passes);
}}

extern "C" __global__ void k_m1(
    uint64_t lo, uint64_t hi, int OI, int OB,
    unsigned long long *d_hist, unsigned int *d_npass, PassRec *d_passes
) {{
    sg_dev_body<1, 512>(lo, hi, OI, 0, d_hist, d_npass, d_passes);
}}

extern "C" __global__ void k_m2(
    uint64_t lo, uint64_t hi, int OI, int OB,
    unsigned long long *d_hist, unsigned int *d_npass, PassRec *d_passes
) {{
    sg_dev_body<2, 512>(lo, hi, OI, 0, d_hist, d_npass, d_passes);
}}
"""
    # Strip the template __global__ kernels from extracted core so NVRTC only sees __device__ functions
    core_no_glob = re.split(r"template\s*<int\s+GEN,\s*int\s+MODE,\s*int\s+MAX_K>", device_core, maxsplit=1)[0]
    return header + "\n" + core_no_glob + "\n" + wrappers


def _find_nvrtc_dll() -> tuple[ctypes.CDLL, str]:
    candidates = []
    if os.name == "nt":
        roots = []
        cuda_path = os.environ.get("CUDA_PATH")
        if cuda_path:
            roots.append(Path(cuda_path))
        roots.extend(sorted(Path(r"C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA").glob("v*"), reverse=True))
        for k, v in os.environ.items():
            if k.startswith("CUDA_PATH_V"):
                roots.append(Path(v))
        seen = set()
        for root in roots:
            for sub in ("bin/x64", "bin"):
                d = root / sub
                if d.is_dir() and str(d) not in seen:
                    seen.add(str(d))
                    for p in sorted(d.glob("nvrtc64_*.dll"), reverse=True):
                        candidates.append(p)
        for p in os.environ.get("PATH", "").split(os.pathsep):
            d = Path(p)
            if d.is_dir():
                for f in sorted(d.glob("nvrtc64_*.dll"), reverse=True):
                    candidates.append(f)
    else:
        for pat in ("/usr/local/cuda*/lib64/libnvrtc.so*", "/usr/lib/x86_64-linux-gnu/libnvrtc.so*"):
            for f in sorted(glob.glob(pat), reverse=True):
                candidates.append(Path(f))

    last_err = None
    for p in candidates:
        try:
            if os.name == "nt" and hasattr(os, "add_dll_directory"):
                try:
                    os.add_dll_directory(str(p.parent))
                except Exception:
                    pass
            dll = ctypes.CDLL(str(p))
            return dll, str(p)
        except Exception as e:
            last_err = e
    raise RuntimeError(f"Could not load NVRTC DLL/SO (checked {len(candidates)} candidates). Last error: {last_err}")


def _find_cuda_driver() -> ctypes.CDLL:
    if os.name == "nt":
        return ctypes.WinDLL("nvcuda.dll")
    return ctypes.CDLL("libcuda.so.1")


class NVRTCScanner:
    def __init__(self, cu_path: Path, cache_dir: Path, block_size: int = 128):
        self.cu_path = cu_path
        self.cache_dir = cache_dir
        self.block_size = block_size
        self.cache_dir.mkdir(parents=True, exist_ok=True)

        self.nvrtc, self.nvrtc_path = _find_nvrtc_dll()
        self.cuda = _find_cuda_driver()
        self._bind_apis()

        # NVRTC version
        nv_maj, nv_min = ctypes.c_int(), ctypes.c_int()
        self._nvrtc_check(self.nvrtc.nvrtcVersion(ctypes.byref(nv_maj), ctypes.byref(nv_min)), "nvrtcVersion")
        self.nvrtc_version = f"{nv_maj.value}.{nv_min.value}"

        # CUDA init & device
        self._cu_check(self.cuda.cuInit(0), "cuInit")
        self.dev = ctypes.c_int()
        self._cu_check(self.cuda.cuDeviceGet(ctypes.byref(self.dev), 0), "cuDeviceGet")
        maj, minor, sms = ctypes.c_int(), ctypes.c_int(), ctypes.c_int()
        self._cu_check(self.cuda.cuDeviceGetAttribute(ctypes.byref(maj), 75, self.dev), "CC_MAJOR")
        self._cu_check(self.cuda.cuDeviceGetAttribute(ctypes.byref(minor), 76, self.dev), "CC_MINOR")
        self._cu_check(self.cuda.cuDeviceGetAttribute(ctypes.byref(sms), 16, self.dev), "MULTIPROC_COUNT")
        self.arch_sm = f"sm_{maj.value}{minor.value}"
        self.arch_compute = f"compute_{maj.value}{minor.value}"
        self.sm_count = sms.value
        name_buf = ctypes.create_string_buffer(256)
        self._cu_check(self.cuda.cuDeviceGetName(name_buf, 256, self.dev), "cuDeviceGetName")
        self.gpu_name = name_buf.value.decode("utf-8", errors="replace").strip()

        self.ctx = ctypes.c_void_p()
        self._cu_check(self._fn_ctx_create(ctypes.byref(self.ctx), 0, self.dev), "cuCtxCreate")

        # Device scratch buffers
        self.d_hist = ctypes.c_uint64()
        self.d_npass = ctypes.c_uint64()
        self.d_passes = ctypes.c_uint64()
        self.d_dump = ctypes.c_uint64()
        self._cu_check(self._fn_mem_alloc(ctypes.byref(self.d_hist), (KI + 1) * 8), "alloc hist")
        self._cu_check(self._fn_mem_alloc(ctypes.byref(self.d_npass), 4), "alloc npass")
        self._cu_check(self._fn_mem_alloc(ctypes.byref(self.d_passes), MAX_PASSES * PASS_STRUCT.size), "alloc passes")
        self._cu_check(self._fn_mem_alloc(ctypes.byref(self.d_dump), 4096 * 8), "alloc dump")

        self.init_bytes = build_init_table_bytes()
        self.nset_bytes = struct.pack(f"<{N_NSET}i", *NSET_HOST)
        self.device_core = extract_device_core(self.cu_path)
        self.modules = {}  # gen -> (cu_mod, funcs_dict, c_len_ptr)
        self.loaded_len_key = {}  # gen -> len_key

    def _pick(self, lib, *names):
        for n in names:
            if hasattr(lib, n):
                return getattr(lib, n)
        raise RuntimeError(f"Missing CUDA Driver symbol among {names}")

    def _bind_apis(self):
        c = self.cuda
        self._fn_ctx_create = self._pick(c, "cuCtxCreate_v2", "cuCtxCreate")
        self._fn_ctx_destroy = self._pick(c, "cuCtxDestroy_v2", "cuCtxDestroy")
        self._fn_mem_alloc = self._pick(c, "cuMemAlloc_v2", "cuMemAlloc")
        self._fn_mem_free = self._pick(c, "cuMemFree_v2", "cuMemFree")
        self._fn_memcpy_h2d = self._pick(c, "cuMemcpyHtoD_v2", "cuMemcpyHtoD")
        self._fn_memcpy_d2h = self._pick(c, "cuMemcpyDtoH_v2", "cuMemcpyDtoH")
        self._fn_memset_d8 = self._pick(c, "cuMemsetD8_v2", "cuMemsetD8")
        self._fn_mod_get_global = self._pick(c, "cuModuleGetGlobal_v2", "cuModuleGetGlobal")

        c.cuInit.argtypes = [ctypes.c_uint]
        c.cuDeviceGet.argtypes = [ctypes.POINTER(ctypes.c_int), ctypes.c_int]
        c.cuDeviceGetAttribute.argtypes = [ctypes.POINTER(ctypes.c_int), ctypes.c_int, ctypes.c_int]
        c.cuDeviceGetName.argtypes = [ctypes.c_char_p, ctypes.c_int, ctypes.c_int]
        self._fn_ctx_create.argtypes = [ctypes.POINTER(ctypes.c_void_p), ctypes.c_uint, ctypes.c_int]
        self._fn_ctx_destroy.argtypes = [ctypes.c_void_p]
        self._fn_mem_alloc.argtypes = [ctypes.POINTER(ctypes.c_uint64), ctypes.c_size_t]
        self._fn_mem_free.argtypes = [ctypes.c_uint64]
        self._fn_memcpy_h2d.argtypes = [ctypes.c_uint64, ctypes.c_void_p, ctypes.c_size_t]
        self._fn_memcpy_d2h.argtypes = [ctypes.c_void_p, ctypes.c_uint64, ctypes.c_size_t]
        self._fn_memset_d8.argtypes = [ctypes.c_uint64, ctypes.c_ubyte, ctypes.c_size_t]
        c.cuModuleLoadData.argtypes = [ctypes.POINTER(ctypes.c_void_p), ctypes.c_void_p]
        c.cuModuleGetFunction.argtypes = [ctypes.POINTER(ctypes.c_void_p), ctypes.c_void_p, ctypes.c_char_p]
        self._fn_mod_get_global.argtypes = [
            ctypes.POINTER(ctypes.c_uint64), ctypes.POINTER(ctypes.c_size_t), ctypes.c_void_p, ctypes.c_char_p
        ]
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

    def _cu_check(self, err: int, what: str):
        if err != 0:
            msg = ctypes.c_char_p()
            self.cuda.cuGetErrorString(err, ctypes.byref(msg))
            s = msg.value.decode("utf-8", errors="replace") if msg.value else f"code {err}"
            raise RuntimeError(f"CUDA Driver error in {what}: {s}")

    def _nvrtc_check(self, err: int, what: str):
        if err != 0:
            s = self.nvrtc.nvrtcGetErrorString(err)
            raise RuntimeError(f"NVRTC error in {what}: {s.decode('utf-8', errors='replace') if s else err}")

    def _compile_source(self, src_text: str, name: str) -> bytes:
        h = hashlib.sha256(f"{self.nvrtc_version}|{self.arch_sm}|{src_text}".encode("utf-8")).hexdigest()[:16]
        cubin_file = self.cache_dir / f"{name}_{self.arch_sm}_{h}.cubin"
        ptx_file = self.cache_dir / f"{name}_{self.arch_sm}_{h}.ptx"
        if cubin_file.exists():
            return cubin_file.read_bytes()
        if ptx_file.exists():
            return ptx_file.read_bytes()

        use_cubin = hasattr(self.nvrtc, "nvrtcGetCUBINSize") and hasattr(self.nvrtc, "nvrtcGetCUBIN")
        arch_opt = f"--gpu-architecture={self.arch_sm if use_cubin else self.arch_compute}"
        opts = [arch_opt.encode("utf-8"), b"--std=c++14", b"-diag-suppress", b"177"]
        c_opts = (ctypes.c_char_p * len(opts))(*opts)

        prog = ctypes.c_void_p()
        src_b = src_text.encode("utf-8")
        self._nvrtc_check(
            self.nvrtc.nvrtcCreateProgram(ctypes.byref(prog), src_b, f"{name}.cu".encode("utf-8"), 0, None, None),
            "nvrtcCreateProgram",
        )
        try:
            rc = self.nvrtc.nvrtcCompileProgram(prog, len(opts), c_opts)
            if rc != 0:
                log_sz = ctypes.c_size_t()
                self.nvrtc.nvrtcGetProgramLogSize(prog, ctypes.byref(log_sz))
                log_buf = ctypes.create_string_buffer(max(1, log_sz.value))
                self.nvrtc.nvrtcGetProgramLog(prog, log_buf)
                log_txt = log_buf.value.decode("utf-8", errors="replace")
                if use_cubin:
                    # Retry with PTX (compute_XX) if sm_XX fails
                    self.nvrtc.nvrtcDestroyProgram(ctypes.byref(prog))
                    prog = ctypes.c_void_p()
                    self._nvrtc_check(
                        self.nvrtc.nvrtcCreateProgram(ctypes.byref(prog), src_b, f"{name}.cu".encode("utf-8"), 0, None, None),
                        "nvrtcCreateProgram(PTX)",
                    )
                    opts_ptx = [f"--gpu-architecture={self.arch_compute}".encode("utf-8"), b"--std=c++14", b"-diag-suppress", b"177"]
                    c_opts_ptx = (ctypes.c_char_p * len(opts_ptx))(*opts_ptx)
                    rc2 = self.nvrtc.nvrtcCompileProgram(prog, len(opts_ptx), c_opts_ptx)
                    if rc2 != 0:
                        ls2 = ctypes.c_size_t()
                        self.nvrtc.nvrtcGetProgramLogSize(prog, ctypes.byref(ls2))
                        lb2 = ctypes.create_string_buffer(max(1, ls2.value))
                        self.nvrtc.nvrtcGetProgramLog(prog, lb2)
                        raise RuntimeError(f"NVRTC compile failed for {name}:\n{log_txt}\nPTX retry:\n{lb2.value.decode('utf-8', errors='replace')}")
                    use_cubin = False
                else:
                    raise RuntimeError(f"NVRTC compile failed for {name}:\n{log_txt}")

            sz = ctypes.c_size_t()
            if use_cubin:
                self._nvrtc_check(self.nvrtc.nvrtcGetCUBINSize(prog, ctypes.byref(sz)), "nvrtcGetCUBINSize")
                buf = ctypes.create_string_buffer(sz.value)
                self._nvrtc_check(self.nvrtc.nvrtcGetCUBIN(prog, buf), "nvrtcGetCUBIN")
                data = buf.raw
                cubin_file.write_bytes(data)
            else:
                self._nvrtc_check(self.nvrtc.nvrtcGetPTXSize(prog, ctypes.byref(sz)), "nvrtcGetPTXSize")
                buf = ctypes.create_string_buffer(sz.value)
                self._nvrtc_check(self.nvrtc.nvrtcGetPTX(prog, buf), "nvrtcGetPTX")
                data = buf.raw
                ptx_file.write_bytes(data)
            return data
        finally:
            if prog.value:
                self.nvrtc.nvrtcDestroyProgram(ctypes.byref(prog))

    def load_all_modules(self, progress_cb=None):
        for idx, g in enumerate(GEN_NAMES, 1):
            src = build_gen_nvrtc_source(self.device_core, g)
            blob = self._compile_source(src, f"sg_{g}")
            mod = ctypes.c_void_p()
            buf = ctypes.create_string_buffer(blob, len(blob) + 1)
            self._cu_check(self.cuda.cuModuleLoadData(ctypes.byref(mod), buf), f"cuModuleLoadData({g})")

            # Upload constant tables c_INIT & c_NSET once per module
            d_init, sz = ctypes.c_uint64(), ctypes.c_size_t()
            self._cu_check(self._fn_mod_get_global(ctypes.byref(d_init), ctypes.byref(sz), mod, b"c_INIT"), f"c_INIT({g})")
            self._cu_check(self._fn_memcpy_h2d(d_init, self.init_bytes, len(self.init_bytes)), f"H2D c_INIT({g})")

            d_nset = ctypes.c_uint64()
            self._cu_check(self._fn_mod_get_global(ctypes.byref(d_nset), ctypes.byref(sz), mod, b"c_NSET"), f"c_NSET({g})")
            self._cu_check(self._fn_memcpy_h2d(d_nset, self.nset_bytes, len(self.nset_bytes)), f"H2D c_NSET({g})")

            d_len = ctypes.c_uint64()
            self._cu_check(self._fn_mod_get_global(ctypes.byref(d_len), ctypes.byref(sz), mod, b"c_LEN"), f"c_LEN({g})")

            fnames = ["k_dump", "k_dumpr", "k_rej"] if g in REJ_GENS else ["k_dump", "k_m0_fast", "k_m0_bin", "k_m1", "k_m2"]
            funcs = {}
            for fn in fnames:
                f = ctypes.c_void_p()
                self._cu_check(self.cuda.cuModuleGetFunction(ctypes.byref(f), mod, fn.encode("utf-8")), f"getFunc {g}.{fn}")
                funcs[fn] = f
            self.modules[g] = (mod, funcs, d_len)
            if progress_cb:
                progress_cb(idx, len(GEN_NAMES), g)

    def set_lengths(self, gen: str, lens_key: str, lens: list[int]):
        if self.loaded_len_key.get(gen) == lens_key:
            return
        _, _, d_len = self.modules[gen]
        arr = bytes(max(0, min(31, int(x))) for x in lens[:KB])
        self._cu_check(self._fn_memcpy_h2d(d_len, arr, KB), f"H2D c_LEN({gen},{lens_key})")
        self.loaded_len_key[gen] = lens_key

    def dump(self, gen: str, seed: int, n: int) -> list[int]:
        _, funcs, _ = self.modules[gen]
        c_seed = ctypes.c_uint64(seed)
        c_n = ctypes.c_int(n)
        params = [c_seed, c_n, self.d_dump]
        args = (ctypes.c_void_p * len(params))(*[ctypes.cast(ctypes.byref(p), ctypes.c_void_p) for p in params])
        self._cu_check(self.cuda.cuLaunchKernel(funcs["k_dump"], 1, 1, 1, 1, 1, 1, 0, None, args, None), f"k_dump({gen})")
        self._cu_check(self.cuda.cuCtxSynchronize(), "sync dump")
        buf = ctypes.create_string_buffer(n * 8)
        self._cu_check(self._fn_memcpy_d2h(buf, self.d_dump, n * 8), "D2H dump")
        return list(struct.unpack(f"<{n}Q", buf.raw))

    def dumpr(self, gen: str, seed: int, n_range: int, count: int) -> list[int]:
        _, funcs, _ = self.modules[gen]
        c_seed = ctypes.c_uint64(seed)
        c_nr = ctypes.c_int(n_range)
        c_cnt = ctypes.c_int(count)
        params = [c_seed, c_nr, c_cnt, self.d_dump]
        args = (ctypes.c_void_p * len(params))(*[ctypes.cast(ctypes.byref(p), ctypes.c_void_p) for p in params])
        self._cu_check(self.cuda.cuLaunchKernel(funcs["k_dumpr"], 1, 1, 1, 1, 1, 1, 0, None, args, None), f"k_dumpr({gen})")
        self._cu_check(self.cuda.cuCtxSynchronize(), "sync dumpr")
        buf = ctypes.create_string_buffer(count * 4)
        self._cu_check(self._fn_memcpy_d2h(buf, self.d_dump, count * 4), "D2H dumpr")
        return list(struct.unpack(f"<{count}I", buf.raw))

    def run_chunk(self, gen: str, lo: int, hi: int, mode: int, oi: int, ob: int, lens_key: str, lens: list[int]):
        self.set_lengths(gen, lens_key, lens)
        _, funcs, _ = self.modules[gen]
        is_rej = gen in REJ_GENS
        if is_rej:
            mode, oi = 0, 0
            ob = max(1, ob)
        elif mode != 0:
            ob = 0

        self._cu_check(self._fn_memset_d8(self.d_hist, 0, (KI + 1) * 8), "memset hist")
        self._cu_check(self._fn_memset_d8(self.d_npass, 0, 4), "memset npass")

        if is_rej:
            fn = funcs["k_rej"]
            batch = 1 << 20
        elif mode == 0 and ob == 0:
            fn = funcs["k_m0_fast"]
            batch = 1 << 22
        elif mode == 0:
            fn = funcs["k_m0_bin"]
            batch = 1 << 22
        elif mode == 1:
            fn = funcs["k_m1"]
            batch = 1 << 22
        else:
            fn = funcs["k_m2"]
            batch = 1 << 22

        bs = self.block_size
        cur = lo
        while cur < hi:
            end = min(hi, cur + batch)
            grid = ((end - cur) + bs - 1) // bs
            c_lo = ctypes.c_uint64(cur)
            c_hi = ctypes.c_uint64(end)
            c_oi = ctypes.c_int(oi)
            c_ob = ctypes.c_int(ob)
            if is_rej:
                params = [c_lo, c_hi, c_ob, self.d_hist, self.d_npass, self.d_passes]
            else:
                params = [c_lo, c_hi, c_oi, c_ob, self.d_hist, self.d_npass, self.d_passes]
            args = (ctypes.c_void_p * len(params))(*[ctypes.cast(ctypes.byref(p), ctypes.c_void_p) for p in params])
            self._cu_check(self.cuda.cuLaunchKernel(fn, int(grid), 1, 1, bs, 1, 1, 0, None, args, None), f"launch {gen}")
            cur = end
        self._cu_check(self.cuda.cuCtxSynchronize(), f"sync {gen}")

        hist_buf = ctypes.create_string_buffer((KI + 1) * 8)
        npass_buf = ctypes.create_string_buffer(4)
        self._cu_check(self._fn_memcpy_d2h(hist_buf, self.d_hist, (KI + 1) * 8), "D2H hist")
        self._cu_check(self._fn_memcpy_d2h(npass_buf, self.d_npass, 4), "D2H npass")
        hist = list(struct.unpack(f"<{KI + 1}Q", hist_buf.raw))
        npass = struct.unpack("<I", npass_buf.raw)[0]

        pass_lines = []
        to_copy = min(npass, MAX_PASSES)
        if to_copy > 0:
            pbuf = ctypes.create_string_buffer(to_copy * PASS_STRUCT.size)
            self._cu_check(self._fn_memcpy_d2h(pbuf, self.d_passes, to_copy * PASS_STRUCT.size), "D2H passes")
            for i in range(to_copy):
                seed, test, n_val, off, score = PASS_STRUCT.unpack_from(pbuf.raw, i * PASS_STRUCT.size)
                if test == 0:
                    pass_lines.append(f"PASS {gen} {seed} mode{mode} interval 0 {off} E={score}")
                elif test == 3:
                    pass_lines.append(f"PASS {gen} {seed} mode0 rejbin {n_val} {off} V={score}")
                else:
                    tname = "modbin" if test == 2 else "bin"
                    pass_lines.append(f"PASS {gen} {seed} mode0 {tname} {n_val} {off} V={score}")

        nseeds = hi - lo
        ntest_i = 0 if is_rej else nseeds * oi
        ntest_b = (nseeds * ob * N_NSET) if is_rej else (nseeds * ob * (1 + GEN_ISINT[gen]) * N_NSET if mode == 0 else 0)
        summary = {
            "gen": gen, "lo": lo, "hi": hi, "mode": mode, "OI": oi, "OB": ob,
            "interval_tests": ntest_i, "bin_tests": ntest_b, "passes": npass,
            "survive_hist": hist,
        }
        return pass_lines, summary

    def close(self):
        for ptr in (self.d_hist, self.d_npass, self.d_passes, self.d_dump):
            if getattr(ptr, "value", 0):
                try:
                    self._fn_mem_free(ptr)
                except Exception:
                    pass
                ptr.value = 0
        if getattr(self.ctx, "value", 0):
            try:
                self._fn_ctx_destroy(self.ctx)
            except Exception:
                pass
            self.ctx.value = 0
