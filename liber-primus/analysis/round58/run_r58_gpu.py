#!/usr/bin/env python3
"""
Round 58 (C34) — Zero-MSVC NVRTC GPU Runner for RTX 4060 (Windows & Linux, stdlib + numpy + ctypes).

Supports modes:
  parity  - Cross-check GPU kernel against pure-Python c34_unified_decoder.py outputs
  bench   - Short throughput benchmark across constructions (V-PREFIX, V-PRODUCT, V-INTERVAL, V-NULL, V-BACK)
  k4      - Run matched random-key nulls (N_null trials per construction) -> K4_bars.json
  k3      - Checkpointed F1/F2/F3 sweep slice for one or more constructions (respects --max-seconds & stop flag)
"""
from __future__ import annotations

import argparse
import ctypes
import glob
import hashlib
import json
import math
import os
import struct
import sys
import time
from pathlib import Path

import numpy as np

NRUNE = 29
NREG = 14
LSCR = 240
MAX_OUT = 248
BW = 16
MAX_CANDS = 16384
HIST_BINS = 300
HIST_LO = -5.0
HIST_STEP = 0.10
KEY_NEED = 420
NCT_LP2 = 12956
STREAM_N = 16800

CONS_MAP = {
    "V-PREFIX": 0,
    "V-PRODUCT": 1,
    "V-INTERVAL": 2,
    "V-NULL": 3,
    "V-BACK": 4,
}
CONS_NAMES = list(CONS_MAP.keys())

# struct CandRec { uint64 trial_id; float pmax14, ioc_n; int32 arg14, min_d32, out_len, ptr_end; } = 32 B
CAND_STRUCT = struct.Struct("<Qffiiii")
assert CAND_STRUCT.size == 32


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""):
            h.update(ch)
    return h.hexdigest()


def unpack_ordered_f32_tid(packed: int) -> tuple[float, int]:
    if packed == 0:
        return -99.0, 0
    u = (packed >> 32) & 0xFFFFFFFF
    tid = packed & 0xFFFFFFFF
    bits = (~u & 0xFFFFFFFF) if not (u & 0x80000000) else (u ^ 0x80000000)
    val = struct.unpack("<f", struct.pack("<I", bits))[0]
    return float(val), int(tid)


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


class R58GpuEngine:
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

    def _init_cuda(self, arch: str):
        cu = self.cu
        self._ck(cu.cuInit(0), "cuInit")
        dev = ctypes.c_int()
        self._ck(cu.cuDeviceGet(ctypes.byref(dev), 0), "cuDeviceGet")
        self.dev = dev
        ctx = ctypes.c_void_p()
        self._ck(cu.cuCtxCreate_v2(ctypes.byref(ctx), 0, dev), "cuCtxCreate")
        self.ctx = ctx

        cu_src = (self.work_dir / "r58_cuda.cu").read_text(encoding="utf-8")
        cache = self.work_dir / ".nvrtc_cache"
        cache.mkdir(exist_ok=True)
        h = hashlib.sha256((cu_src + f"|{arch}").encode()).hexdigest()[:16]
        cubin_path = cache / f"r58_{h}.ptx"

        if cubin_path.is_file():
            ptx = cubin_path.read_bytes()
        else:
            prog = ctypes.c_void_p()
            src_b = cu_src.encode("utf-8")
            self._ck_n(self.nvrtc.nvrtcCreateProgram(ctypes.byref(prog), src_b, b"r58_cuda.cu", 0, None, None),
                       "nvrtcCreateProgram")
            opts = (ctypes.c_char_p * 2)(f"--gpu-architecture={arch}".encode(), b"--use_fast_math")
            rc = self.nvrtc.nvrtcCompileProgram(prog, 2, opts)
            log_sz = ctypes.c_size_t()
            self.nvrtc.nvrtcGetProgramLogSize(prog, ctypes.byref(log_sz))
            log_txt = ""
            if log_sz.value > 1:
                buf = ctypes.create_string_buffer(log_sz.value)
                self.nvrtc.nvrtcGetProgramLog(prog, buf)
                log_txt = buf.value.decode("utf-8", "replace")
            if rc != 0:
                self.nvrtc.nvrtcDestroyProgram(ctypes.byref(prog))
                raise RuntimeError(f"NVRTC compile failed ({rc}):\n{log_txt}")
            ptx_sz = ctypes.c_size_t()
            self._ck_n(self.nvrtc.nvrtcGetPTXSize(prog, ctypes.byref(ptx_sz)), "nvrtcGetPTXSize")
            pbuf = ctypes.create_string_buffer(ptx_sz.value)
            self._ck_n(self.nvrtc.nvrtcGetPTX(prog, pbuf), "nvrtcGetPTX")
            ptx = pbuf.raw
            self.nvrtc.nvrtcDestroyProgram(ctypes.byref(prog))
            cubin_path.write_bytes(ptx)
            if log_txt.strip():
                print(f"[NVRTC log]\n{log_txt[:1500]}", flush=True)

        mod = ctypes.c_void_p()
        self._ck(cu.cuModuleLoadData(ctypes.byref(mod), ptx), "cuModuleLoadData")
        self.mod = mod
        self.fn = {}
        for name in ("k_null", "k_f1", "k_f2", "k_f3", "k_parity"):
            f = ctypes.c_void_p()
            self._ck(cu.cuModuleGetFunction(ctypes.byref(f), mod, name.encode()), f"get {name}")
            self.fn[name] = f

        # Load constants from data pack
        self._upload_constants()

    def _malloc(self, nbytes: int) -> ctypes.c_uint64:
        ptr = ctypes.c_uint64()
        self._ck(self.cu.cuMemAlloc_v2(ctypes.byref(ptr), ctypes.c_size_t(nbytes)), f"alloc {nbytes}")
        return ptr

    def _free(self, ptr: ctypes.c_uint64):
        if ptr and ptr.value:
            self.cu.cuMemFree_v2(ptr)
            ptr.value = 0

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

    def _upload_constants(self):
        meta = json.loads((self.work_dir / "r58_meta.json").read_text(encoding="utf-8"))
        ct = np.fromfile(self.work_dir / "lp2_ct.u8", dtype=np.uint8)
        assert len(ct) == NCT_LP2
        self._set_sym("c_CT", ct.tobytes())
        mu = np.array(meta["mu14"], dtype=np.float32)
        sd = np.array(meta["sd14"], dtype=np.float32)
        self._set_sym("c_MU", mu.tobytes())
        self._set_sym("c_SD", sd.tobytes())
        sts = np.array(meta["starts"], dtype=np.int32)
        sts_pad = np.zeros(64, dtype=np.int32)
        sts_pad[:len(sts)] = sts
        self._set_sym("c_STARTS", sts_pad.tobytes())
        self._set_sym("c_NSTARTS", struct.pack("<i", len(sts)))
        inv29 = np.array([0] + [pow(a, -1, 29) for a in range(1, 29)], dtype=np.uint8)
        self._set_sym("c_INV29", inv29.tobytes())
        mod29 = np.array([((x - 32) % 29) for x in range(128)], dtype=np.uint8)
        self._set_sym("c_MOD29", mod29.tobytes())

        exact_supp = float(meta["exact_supp"])
        p_rew = float(meta["p_rew_product"])
        self._set_sym("c_LOG_NULL", struct.pack("<f", math.log(exact_supp / 28.0)))
        self._set_sym("c_LOG_SURV", struct.pack("<f", math.log(1.0 - exact_supp)))
        self._set_sym("c_LOG_BACK", struct.pack("<f", math.log(exact_supp)))
        self._set_sym("c_LOG_NOBACK", struct.pack("<f", math.log(1.0 - exact_supp)))
        self._set_sym("c_LOG_REW", struct.pack("<f", math.log(p_rew + 1e-12)))
        self._set_sym("c_LOG_NOREW", struct.pack("<f", math.log(1.0 - p_rew)))

        # Upload lmt14 (1.36 MB)
        lmt_bytes = (self.work_dir / "g2_lmt14.f32").read_bytes()
        assert len(lmt_bytes) == 14 * 29 * 29 * 29 * 4
        self.d_lmt = self._malloc(len(lmt_bytes))
        self._h2d(self.d_lmt, lmt_bytes)
        self.meta = meta

        # Reusable output buffers
        self.d_hist = self._malloc(HIST_BINS * 4)
        self.d_cands = self._malloc(MAX_CANDS * 32)
        self.d_ncands = self._malloc(4)
        self.d_best = self._malloc(8)

    def _reset_outs(self):
        self._h2d(self.d_hist, bytes(HIST_BINS * 4))
        self._h2d(self.d_ncands, bytes(4))
        self._h2d(self.d_best, bytes(8))

    def _read_outs(self) -> tuple[np.ndarray, list[dict], float, int]:
        hist = np.frombuffer(self._d2h(self.d_hist, HIST_BINS * 4), dtype=np.uint32).copy()
        nc = struct.unpack("<I", self._d2h(self.d_ncands, 4))[0]
        nc_keep = min(nc, MAX_CANDS)
        cands = []
        if nc_keep > 0:
            raw = self._d2h(self.d_cands, nc_keep * 32)
            for i in range(nc_keep):
                tid, pmax, ioc, arg, md, olen, pe = CAND_STRUCT.unpack_from(raw, i * 32)
                cands.append({
                    "trial_id": int(tid), "pmax14": round(float(pmax), 5),
                    "ioc_n": round(float(ioc), 4), "arg14": int(arg),
                    "min_d32": int(md), "out_len": int(olen), "ptr_end": int(pe),
                })
        bp = struct.unpack("<Q", self._d2h(self.d_best, 8))[0]
        best_pmax, best_tid = unpack_ordered_f32_tid(bp)
        return hist, cands, best_pmax, best_tid

    def _launch(self, name: str, n_threads: int, args: list):
        grid = (n_threads + self.block_size - 1) // self.block_size
        arr = (ctypes.c_void_p * len(args))(*[ctypes.addressof(a) for a in args])
        self._ck(self.cu.cuLaunchKernel(
            self.fn[name], grid, 1, 1, self.block_size, 1, 1, 0, None, arr, None
        ), f"launch {name}")
        self._ck(self.cu.cuCtxSynchronize(), f"sync {name}")

    def run_parity(self):
        p = np.load(self.work_dir / "parity_pack.npz", allow_pickle=False)
        out = {}
        for cons in CONS_NAMES:
            cid = CONS_MAP[cons]
            cts = np.ascontiguousarray(p[f"{cons}_cts"], dtype=np.uint8)
            keys = np.ascontiguousarray(p[f"{cons}_keys"], dtype=np.uint8)
            signs = np.ascontiguousarray(p[f"{cons}_signs"], dtype=np.int32)
            rmaps = np.ascontiguousarray(p[f"{cons}_rmaps"], dtype=np.int32)
            cpu_pmax = p[f"{cons}_pmax"].astype(np.float64)
            cpu_arg = p[f"{cons}_arg"].astype(np.int32)
            n = len(signs)
            d_cts = self._malloc(cts.nbytes); self._h2d(d_cts, cts.tobytes())
            d_keys = self._malloc(keys.nbytes); self._h2d(d_keys, keys.tobytes())
            d_s = self._malloc(signs.nbytes); self._h2d(d_s, signs.tobytes())
            d_r = self._malloc(rmaps.nbytes); self._h2d(d_r, rmaps.tobytes())
            d_bt = self._malloc(n * LSCR * BW * 2) if cid != 0 else ctypes.c_uint64(0)
            d_op = self._malloc(n * 4)
            d_oa = self._malloc(n * 4)
            d_oi = self._malloc(n * 4)
            d_om = self._malloc(n * 4)
            d_ol = self._malloc(n * 4)
            d_pl = self._malloc(n * MAX_OUT)
            self._launch("k_parity", n, [
                ctypes.c_int32(cid), d_cts, d_keys, d_s, d_r, ctypes.c_int32(n),
                self.d_lmt, d_bt, d_op, d_oa, d_oi, d_om, d_ol, d_pl,
            ])
            gp = np.frombuffer(self._d2h(d_op, n * 4), dtype=np.float32).astype(np.float64)
            ga = np.frombuffer(self._d2h(d_oa, n * 4), dtype=np.int32)
            diff = np.abs(gp - cpu_pmax)
            arg_match = float((ga == cpu_arg).mean())
            out[cons] = {
                "n": int(n),
                "max_abs_dpmax": round(float(diff.max()), 5),
                "mean_abs_dpmax": round(float(diff.mean()), 5),
                "arg_match_rate": round(arg_match, 4),
                "cpu_max": round(float(cpu_pmax.max()), 4),
                "gpu_max": round(float(gp.max()), 4),
                "cpu_first5": [round(float(x), 4) for x in cpu_pmax[:5]],
                "gpu_first5": [round(float(x), 4) for x in gp[:5]],
            }
            print(f"[PARITY] {cons:11s} n={n} max|dp|={diff.max():.5f} mean|dp|={diff.mean():.5f} arg_match={arg_match:.3f} gpu_max={gp.max():.3f} cpu_max={cpu_pmax.max():.3f}", flush=True)
            for ptr in (d_cts, d_keys, d_s, d_r, d_bt, d_op, d_oa, d_oi, d_om, d_ol, d_pl):
                self._free(ptr)
        (self.work_dir / "parity_result.json").write_text(json.dumps(out, indent=2), encoding="utf-8")

    def run_k4(self, cons_list: list[str], n_null: int, chunk: int, save_thr: float = 4.5, max_seconds: float = 720.0):
        res_dir = self.work_dir / "results"
        res_dir.mkdir(exist_ok=True)
        k4_path = res_dir / "k4_bars.json"
        k4 = json.loads(k4_path.read_text(encoding="utf-8")) if k4_path.is_file() else {}
        t_start = time.time()

        for cons in cons_list:
            if cons in k4 and k4[cons].get("n_null", 0) >= n_null:
                print(f"[K4] {cons} already complete ({k4[cons]['n_null']})", flush=True)
                continue
            cid = CONS_MAP[cons]
            thr_cons = {"V-PREFIX": 4.2, "V-NULL": 4.5, "V-BACK": 4.8, "V-PRODUCT": 9.2, "V-INTERVAL": 10.0}.get(cons, save_thr)
            ch = min(chunk * 4 if cid == 0 else chunk, n_null)
            d_bt = self._malloc(ch * LSCR * BW * 2) if cid != 0 else ctypes.c_uint64(0)
            hist_tot = np.zeros(HIST_BINS, dtype=np.int64)
            all_cands = []
            best_pmax, best_tid = -99.0, 0
            done = 0
            t0 = time.time()
            seed_base = 0x58C3400000000000 | (cid << 40)
            while done < n_null:
                if time.time() - t_start > max_seconds:
                    self._free(d_bt)
                    print(f"[K4] Slice time budget hit during {cons} at {done}/{n_null}", flush=True)
                    return False
                cnt = min(ch, n_null - done)
                self._reset_outs()
                self._launch("k_null", cnt, [
                    ctypes.c_int32(cid), ctypes.c_uint64(seed_base),
                    ctypes.c_uint64(cnt), ctypes.c_uint64(done),
                    self.d_lmt, d_bt, ctypes.c_float(thr_cons),
                    self.d_hist, self.d_cands, self.d_ncands, self.d_best,
                ])
                h, cands, bp, btid = self._read_outs()
                hist_tot += h
                all_cands.extend(cands)
                if bp > best_pmax:
                    best_pmax, best_tid = bp, btid
                done += cnt
                rate = done / max(1e-6, time.time() - t0)
                print(f"  [K4 {cons}] {done}/{n_null} best={best_pmax:.3f} rate={rate:.0f}/s cands={len(all_cands)}", flush=True)
            self._free(d_bt)

            # Compute exact exponential-tail bar from histogram + saved tail candidates
            tail_vals = sorted([c["pmax14"] for c in all_cands], reverse=True)
            q_target = 0.001
            k_target = max(50, int(round(q_target * n_null)))
            if len(tail_vals) >= k_target:
                tq = tail_vals[k_target]
                top = tail_vals[:k_target]
                beta = sum(x - tq for x in top) / len(top)
                q_eff = k_target / n_null
            else:
                # Fallback from histogram top bins
                cum = 0
                tq_bin = HIST_BINS - 1
                for bi in range(HIST_BINS - 1, -1, -1):
                    cum += int(hist_tot[bi])
                    if cum >= k_target:
                        tq_bin = bi
                        break
                tq = HIST_LO + tq_bin * HIST_STEP
                s_ex = 0.0
                s_cnt = 0
                for bi in range(tq_bin, HIST_BINS):
                    c_ = int(hist_tot[bi])
                    val = HIST_LO + (bi + 0.5) * HIST_STEP
                    s_ex += c_ * max(0.0, val - tq)
                    s_cnt += c_
                beta = s_ex / max(1, s_cnt)
                q_eff = s_cnt / n_null
            beta = max(0.10, float(beta))
            T_cons = 10489596  # F1(8360056) + F2(325252) + F3(1804288)
            bar_cons = tq + beta * math.log(q_eff * T_cons / 0.05)
            bar_all5 = tq + beta * math.log(q_eff * (T_cons * 5) / 0.05)
            med_null_max = tq + beta * math.log(q_eff * n_null / math.log(2.0))
            k4[cons] = {
                "n_null": int(n_null),
                "null_max": round(float(best_pmax), 5),
                "null_max_tid": int(best_tid),
                "tq": round(float(tq), 5),
                "beta": round(float(beta), 5),
                "q_eff": round(float(q_eff), 6),
                "bar_T_cons": round(float(bar_cons), 4),
                "bar_T_all5": round(float(bar_all5), 4),
                "pred_med_null_max": round(float(med_null_max), 4),
                "n_ge5": int(sum(int(hist_tot[bi]) for bi in range(int((5.0 - HIST_LO) / HIST_STEP), HIST_BINS))),
                "n_ge6": int(sum(int(hist_tot[bi]) for bi in range(int((6.0 - HIST_LO) / HIST_STEP), HIST_BINS))),
                "rate_per_s": round(n_null / max(1e-6, time.time() - t0), 1),
                "elapsed_s": round(time.time() - t0, 2),
                "hist": [int(x) for x in hist_tot],
            }
            tmp = k4_path.with_suffix(".tmp")
            tmp.write_text(json.dumps(k4, indent=2), encoding="utf-8")
            os.replace(tmp, k4_path)
            print(f"[K4 DONE] {cons:11s} max={best_pmax:.3f} tq={tq:.3f} beta={beta:.3f} bar_cons={bar_cons:.3f} bar_all5={bar_all5:.3f} rate={k4[cons]['rate_per_s']}/s", flush=True)
        return True

    def run_k3(self, cons: str, family: str, chunk: int, save_thr: float = 5.5, max_seconds: float = 720.0):
        """Run one checkpointed K3 family slice for construction `cons`. Returns True if family complete."""
        cid = CONS_MAP[cons]
        res_dir = self.work_dir / "results" / cons
        res_dir.mkdir(parents=True, exist_ok=True)
        ckpt_path = res_dir / f"ckpt_{family}.json"
        if ckpt_path.is_file():
            st = json.loads(ckpt_path.read_text(encoding="utf-8"))
        else:
            st = {
                "cons": cons, "family": family, "cursor": 0, "total": 0,
                "best_pmax": -99.0, "best_tid": -1, "cands": [],
                "hist": [0] * HIST_BINS, "elapsed_s": 0.0, "done": False,
            }
        if st["done"]:
            print(f"[K3 {cons} {family}] already done ({st['total']})", flush=True)
            return True

        t_start = time.time()
        thr_cons = {"V-PREFIX": 4.5, "V-NULL": 4.5, "V-BACK": 5.0, "V-PRODUCT": 9.0, "V-INTERVAL": 9.5}.get(cons, save_thr)
        ch = chunk * 4 if cid == 0 else chunk
        d_bt = self._malloc(ch * LSCR * BW * 2) if cid != 0 else ctypes.c_uint64(0)
        hist_tot = np.array(st["hist"], dtype=np.int64)

        try:
            if family == "F1":
                pack = np.load(self.work_dir / "f1_pack.npz", allow_pickle=False)
                streams = np.ascontiguousarray(pack["streams"], dtype=np.uint8)
                pst = np.ascontiguousarray(pack["pair_st"], dtype=np.int32)
                poff = np.ascontiguousarray(pack["pair_off"], dtype=np.int32)
                n_streams = streams.shape[0]
                n_pairs = len(pst)
                total = n_streams * n_pairs * 4
                st["total"] = int(total)
                d_s = self._malloc(streams.nbytes); self._h2d(d_s, streams.tobytes())
                d_pst = self._malloc(pst.nbytes); self._h2d(d_pst, pst.tobytes())
                d_poff = self._malloc(poff.nbytes); self._h2d(d_poff, poff.tobytes())
                try:
                    while st["cursor"] < total:
                        if time.time() - t_start > max_seconds:
                            break
                        t_it = time.time()
                        cur = st["cursor"]
                        cnt = min(ch, total - cur)
                        self._reset_outs()
                        self._launch("k_f1", cnt, [
                            ctypes.c_int32(cid), d_s, d_pst, d_poff, ctypes.c_int32(n_pairs),
                            ctypes.c_uint64(cur), ctypes.c_uint64(cnt),
                            self.d_lmt, d_bt, ctypes.c_float(thr_cons),
                            self.d_hist, self.d_cands, self.d_ncands, self.d_best,
                        ])
                        h, cands, bp, btid = self._read_outs()
                        hist_tot += h
                        st["cands"].extend(cands)
                        if bp > st["best_pmax"]:
                            st["best_pmax"] = float(bp)
                            st["best_tid"] = int(btid)
                        st["cursor"] = int(cur + cnt)
                        st["elapsed_s"] = round(st["elapsed_s"] + (time.time() - t_it), 2)
                        # Keep only top 200 cands by pmax14 so checkpoint stays tiny
                        if len(st["cands"]) > 400:
                            st["cands"].sort(key=lambda c: -c["pmax14"])
                            st["cands"] = st["cands"][:200]
                        st["hist"] = [int(x) for x in hist_tot]
                        st["done"] = (st["cursor"] >= total)
                        if (st["cursor"] % (ch * 4) == 0) or st["done"]:
                            tmp = ckpt_path.with_suffix(".tmp")
                            tmp.write_text(json.dumps(st), encoding="utf-8")
                            os.replace(tmp, ckpt_path)
                            print(f"  [K3 {cons} F1] {st['cursor']}/{total} ({100*st['cursor']/total:.1f}%) best={st['best_pmax']:.3f}", flush=True)
                finally:
                    for p_ in (d_s, d_pst, d_poff):
                        self._free(p_)

            elif family == "F2":
                pack = np.load(self.work_dir / "f2_pack.npz", allow_pickle=False)
                wk = np.ascontiguousarray(pack["word_keys"], dtype=np.uint8)
                wb = np.ascontiguousarray(pack["w_base"], dtype=np.int32)
                wp = np.ascontiguousarray(pack["w_per"], dtype=np.int32)
                tw = np.ascontiguousarray(pack["task_w"], dtype=np.int32)
                to = np.ascontiguousarray(pack["task_off"], dtype=np.int32)
                n_tasks = len(tw)
                n_sts = int(self.meta["n_starts"])
                total = n_tasks * n_sts * 4
                st["total"] = int(total)
                d_wk = self._malloc(wk.nbytes); self._h2d(d_wk, wk.tobytes())
                d_wb = self._malloc(wb.nbytes); self._h2d(d_wb, wb.tobytes())
                d_wp = self._malloc(wp.nbytes); self._h2d(d_wp, wp.tobytes())
                d_tw = self._malloc(tw.nbytes); self._h2d(d_tw, tw.tobytes())
                d_to = self._malloc(to.nbytes); self._h2d(d_to, to.tobytes())
                try:
                    while st["cursor"] < total:
                        if time.time() - t_start > max_seconds:
                            break
                        cur = st["cursor"]
                        cnt = min(ch, total - cur)
                        self._reset_outs()
                        self._launch("k_f2", cnt, [
                            ctypes.c_int32(cid), d_wk, d_wb, d_wp, d_tw, d_to, ctypes.c_int32(n_tasks),
                            ctypes.c_uint64(cur), ctypes.c_uint64(cnt),
                            self.d_lmt, d_bt, ctypes.c_float(thr_cons),
                            self.d_hist, self.d_cands, self.d_ncands, self.d_best,
                        ])
                        h, cands, bp, btid = self._read_outs()
                        hist_tot += h
                        st["cands"].extend(cands)
                        if bp > st["best_pmax"]:
                            st["best_pmax"] = float(bp)
                            st["best_tid"] = int(btid)
                        st["cursor"] = int(cur + cnt)
                finally:
                    for p_ in (d_wk, d_wb, d_wp, d_tw, d_to):
                        self._free(p_)
                st["hist"] = [int(x) for x in hist_tot]
                st["done"] = (st["cursor"] >= total)
                st["elapsed_s"] = round(st["elapsed_s"] + (time.time() - t_start), 2)
                st["cands"].sort(key=lambda c: -c["pmax14"])
                st["cands"] = st["cands"][:200]
                tmp = ckpt_path.with_suffix(".tmp")
                tmp.write_text(json.dumps(st), encoding="utf-8")
                os.replace(tmp, ckpt_path)
                print(f"  [K3 {cons} F2] {st['cursor']}/{total} best={st['best_pmax']:.3f} done={st['done']}", flush=True)

            elif family == "F3":
                # F3 runs cell-by-cell: 8 cells (md5/sha1/sha256/sha512 x mod/scale)
                sect_sts = np.array(self.meta["sect_starts"], dtype=np.int32)
                n_sect = len(sect_sts)
                phrases = json.loads((self.work_dir / "f3_phrases.json").read_text(encoding="utf-8"))
                n_keys = len(phrases)
                per_cell = n_keys * n_sect * 2
                total = per_cell * 8
                st["total"] = int(total)
                d_ss = self._malloc(sect_sts.nbytes); self._h2d(d_ss, sect_sts.tobytes())
                d_k = self._malloc(n_keys * 600)
                cells = [(h, r) for h in ("md5", "sha1", "sha256", "sha512") for r in ("mod", "scale")]
                try:
                    for ci_idx, (hname, red) in enumerate(cells):
                        t_cell = time.time()
                        cell_start = ci_idx * per_cell
                        cell_end = cell_start + per_cell
                        if st["cursor"] >= cell_end:
                            continue
                        if time.time() - t_start > max_seconds:
                            break
                        # Generate keys for this hash cell cleanly
                        buf = np.empty((n_keys, 600), dtype=np.uint8)
                        for ki, ph in enumerate(phrases):
                            b_in = ph.encode("utf-8")
                            h_fn = getattr(hashlib, hname)
                            raw = bytearray()
                            digest = h_fn(b_in).digest()
                            while len(raw) < 600:
                                raw.extend(digest)
                                digest = h_fn(digest).digest()
                            arr = np.frombuffer(bytes(raw[:600]), dtype=np.uint8)
                            if red == "mod":
                                buf[ki] = arr % 29
                            else:
                                buf[ki] = ((arr.astype(np.uint16) * 29) >> 8).astype(np.uint8)
                        self._h2d(d_k, buf.tobytes())
                        while st["cursor"] < cell_end:
                            if time.time() - t_start > max_seconds:
                                break
                            local_cur = st["cursor"] - cell_start
                            cnt = min(ch, cell_end - st["cursor"])
                            self._reset_outs()
                            self._launch("k_f3", cnt, [
                                ctypes.c_int32(cid), d_k, ctypes.c_int32(n_keys),
                                d_ss, ctypes.c_int32(n_sect),
                                ctypes.c_uint64(local_cur), ctypes.c_uint64(cnt),
                                self.d_lmt, d_bt, ctypes.c_float(thr_cons),
                                self.d_hist, self.d_cands, self.d_ncands, self.d_best,
                            ])
                            h, cands, bp, btid = self._read_outs()
                            hist_tot += h
                            for c_ in cands:
                                c_["trial_id"] = int(cell_start + c_["trial_id"])
                                c_["cell"] = f"{hname}_chain_{red}"
                                st["cands"].append(c_)
                            if bp > st["best_pmax"]:
                                st["best_pmax"] = float(bp)
                                st["best_tid"] = int(cell_start + btid)
                            st["cursor"] = int(st["cursor"] + cnt)
                        st["hist"] = [int(x) for x in hist_tot]
                        st["elapsed_s"] = round(st["elapsed_s"] + (time.time() - t_cell), 2)
                        st["cands"].sort(key=lambda c: -c["pmax14"])
                        st["cands"] = st["cands"][:200]
                        st["done"] = (st["cursor"] >= total)
                        tmp = ckpt_path.with_suffix(".tmp")
                        tmp.write_text(json.dumps(st), encoding="utf-8")
                        os.replace(tmp, ckpt_path)
                        print(f"  [K3 {cons} F3] cell={hname}_{red} cursor={st['cursor']}/{total} best={st['best_pmax']:.3f}", flush=True)
                finally:
                    self._free(d_k)
                    self._free(d_ss)
        finally:
            self._free(d_bt)
            st["hist"] = [int(x) for x in hist_tot]
            st["cands"].sort(key=lambda c: -c["pmax14"])
            st["cands"] = st["cands"][:200]
            st["done"] = (st["cursor"] >= st["total"] and st["total"] > 0)
            tmp = ckpt_path.with_suffix(".tmp")
            tmp.write_text(json.dumps(st), encoding="utf-8")
            os.replace(tmp, ckpt_path)
        return bool(st["done"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("parity", "k4", "k3"))
    ap.add_argument("--work-dir", default=".")
    ap.add_argument("--cons", default=",".join(CONS_NAMES))
    ap.add_argument("--family", default="F1,F2,F3")
    ap.add_argument("--n-null", type=int, default=262144)
    ap.add_argument("--chunk", type=int, default=16384)
    ap.add_argument("--max-seconds", type=float, default=660.0)
    ap.add_argument("--save-thr", type=float, default=5.0)
    ap.add_argument("--block-size", type=int, default=128)
    args = ap.parse_args()

    wd = Path(args.work_dir).resolve()
    eng = R58GpuEngine(wd, block_size=args.block_size)
    cons_list = [c.strip() for c in args.cons.split(",") if c.strip()]
    if args.mode == "parity":
        eng.run_parity()
    elif args.mode == "k4":
        ok = eng.run_k4(cons_list, n_null=args.n_null, chunk=args.chunk, save_thr=4.2, max_seconds=args.max_seconds)
        print("K4_COMPLETE:", ok)
    elif args.mode == "k3":
        fams = [f.strip() for f in args.family.split(",") if f.strip()]
        all_ok = True
        for cons in cons_list:
            for fam in fams:
                ok = eng.run_k3(cons, fam, chunk=args.chunk, save_thr=args.save_thr, max_seconds=args.max_seconds)
                if not ok:
                    all_ok = False
                    break
            if not all_ok:
                break
        print("K3_SLICE_DONE_ALL:", all_ok)


if __name__ == "__main__":
    main()
