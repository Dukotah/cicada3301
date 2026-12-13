#!/usr/bin/env python3
"""
Pre-registered Real-LP2 Section-Starts Key-Family Sweep under V-NULL and V-BACK (C9 constructions).

Companion to Carcey's C11-realpage-keyfamilies (PR #28 / Issue #29, which covered V-DELETE and V-SILENT):
  - Exact same 2,202 key jobs: 12 numeric streams x offsets 0..60 (no wrap) + p49-51 panel fwd/rev x 256
    offsets (wrap) + 958 Cicada-authored keys x offset 0 (wrap), reduced mod 29;
  - Exact same 8 canonical LP2 section starts: s0, s3, s8, s15+9, s23, s27, s33+91, s40 (240-rune windows),
    sign in {-1, +1}, Atbash in {0, 1} -> 70,464 alignments per stream;
  - Exact same 5 matched soft-0.813 surrogate streams (seeds 7301..7305) for the null of the max;
  - 11 language registers from committed panel-r36.npz (EN_MODERN, EN_KJV, LATIN, OE, DE, CY, EN_HALFVOWEL,
    EN_NOVOWEL, GREEK, HEBREW, NORSE), with held-out plants from the 30% tail of testhalves-r36.npz;
  - Stage-2 confirmation runs exact V-NULL Viterbi (plus challenges/examples/c9_vnull_luxia.py on English
    registers) and full beam_w=256 V-BACK decoding on every candidate beating the null bar plus the top-2
    real screens per register.

Usage:
  gcc -O3 -march=native -shared -fPIC -o libc9_screen.so c9_screen.c -lm
  python3 run_c9_realpage.py --mode gate
  python3 run_c9_realpage.py --mode search
"""
import argparse
import ctypes
import decimal
import hashlib
import json
import math
import os
import pickle
import random
import subprocess
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
LP_DIR = os.path.join(REPO, "liber-primus")
C11_INPUTS = os.path.join(LP_DIR, "analysis", "round48", "C11-realpage-keyfamilies", "inputs")

sys.path.insert(0, os.path.join(REPO, "challenges"))
sys.path.insert(0, os.path.join(REPO, "challenges", "examples"))
import _common as C  # noqa: E402
import _heavy as H  # noqa: E402
import c11_alt_constructions as C11  # noqa: E402
import c9_rejection_loops as C9  # noqa: E402
from lp import gematria as gp  # noqa: E402

N = 29
WIN = 240
KEY_STRIDE = 400
TOPK = 5
SUPP = float(H.EXACT_SUPP)
LOG_NULL = math.log(SUPP / (N - 1))
LOG_SURV = math.log(1.0 - SUPP)
LOG_SUPP = math.log(SUPP)

REGS = [
    "EN_MODERN", "EN_KJV", "LATIN", "OE", "DE", "CY",
    "EN_HALFVOWEL", "EN_NOVOWEL", "GREEK", "HEBREW", "NORSE",
]
SECS = (
    ("s0", 0, 0), ("s3", 3, 0), ("s8", 8, 0), ("s15+9", 15, 9),
    ("s23", 23, 0), ("s27", 27, 0), ("s33+91", 33, 91), ("s40", 40, 0),
)
NULL_SEEDS = (7301, 7302, 7303, 7304, 7305)
GP_PRIMES = [
    2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53,
    59, 61, 67, 71, 73, 79, 83, 89, 97, 101, 103, 107, 109,
]


class _SafeUnpickler(pickle.Unpickler):
    def find_class(self, m, n):
        raise pickle.UnpicklingError(f"blocked {m}.{n}")


def _machin_pi(digits: int) -> str:
    """Exact pi to `digits` significant decimal digits using Machin's formula (pure Python)."""
    with decimal.localcontext() as ctx:
        ctx.prec = digits + 40

        def arctan_inv(k: int):
            k2 = k * k
            term = decimal.Decimal(1) / decimal.Decimal(k)
            tot = term
            n = 1
            while term != 0:
                term = -term / k2
                add = term / (2 * n + 1)
                if add == 0:
                    break
                tot += add
                n += 1
            return tot

        pi = 16 * arctan_inv(5) - 4 * arctan_inv(239)
        s = str(pi).replace(".", "")
        return s[:digits]


def _decimal_digits(kind: str, count: int = 800) -> list[int]:
    if kind == "pi":
        s = _machin_pi(count + 20)
    else:
        with decimal.localcontext() as ctx:
            ctx.prec = count + 40
            if kind == "e":
                v = decimal.Decimal(1).exp()
            elif kind == "sqrt2":
                v = decimal.Decimal(2).sqrt()
            elif kind == "golden":
                v = (decimal.Decimal(1) + decimal.Decimal(5).sqrt()) / decimal.Decimal(2)
            else:
                raise ValueError(kind)
            s = str(v).replace(".", "")
    return [int(ch) for ch in s[:count]]


def _sieve_primes_up_to(limit: int) -> list[int]:
    is_p = bytearray([1]) * (limit + 1)
    is_p[0] = is_p[1] = 0
    for i in range(2, int(limit ** 0.5) + 1):
        if is_p[i]:
            is_p[i * i:limit + 1:i] = bytearray(len(range(i * i, limit + 1, i)))
    return [i for i, v in enumerate(is_p) if v]


def _totients(n_max: int) -> list[int]:
    phi = list(range(n_max + 1))
    for i in range(2, n_max + 1):
        if phi[i] == i:
            for j in range(i, n_max + 1, i):
                phi[j] -= phi[j] // i
    return phi[1:]


def build_jobs():
    """Exact 2,202 key jobs matching round48/C11-realpage-keyfamilies/rpkf.py."""
    pr = _sieve_primes_up_to(20000)
    L = 800
    fib = [0, 1]
    while len(fib) < L:
        fib.append(fib[-1] + fib[-2])
    raw = {
        "primes": pr[:L],
        "phi(p)": [p - 1 for p in pr[:L]],
        "phi(n)": _totients(L),
        "naturals": list(range(1, L + 1)),
        "fib": fib,
        "pi": _decimal_digits("pi", L),
        "e": _decimal_digits("e", L),
        "sqrt2": _decimal_digits("sqrt2", L),
        "golden": _decimal_digits("golden", L),
        "prime_gaps": [b - a for a, b in zip(pr, pr[1:L + 1])],
        "squares": [n * n for n in range(1, L + 1)],
        "primes_gem": [GP_PRIMES[p % N] for p in pr[:L]],
    }
    panel = _SafeUnpickler(open(os.path.join(C11_INPUTS, "panel256.pkl"), "rb")).load()
    ck = _SafeUnpickler(open(os.path.join(C11_INPUTS, "cicada_keys_raw_f.pkl"), "rb")).load()
    out = []
    for nm, s in raw.items():
        out += [(nm, s, o, False) for o in range(61)]
    for nm, s in (("panel", panel), ("panel_rev", panel[::-1])):
        out += [(nm, s, o, True) for o in range(256)]
    out += [(nm, list(s), 0, True) for s, nm in ck.items()]
    assert len(out) == 2202, f"Expected 2202 jobs, got {len(out)}"
    return out


def keyseq(s, o: int, wrap: bool, n: int = KEY_STRIDE) -> list[int]:
    k = []
    ls = len(s)
    for i in range(n):
        t = o + i
        if t >= ls:
            if not wrap:
                break
            t %= ls
        k.append(int(s[t]) % N)
    if len(k) < n:
        k.extend([0] * (n - len(k)))
    return k


def surrogate(seed: int, n: int = 12956) -> list[int]:
    """Exact soft-0.813 surrogate generator matching round48/C11-realpage-keyfamilies/rpkf.py."""
    rng = random.Random(seed)
    s = []
    for _ in range(n):
        v = rng.randrange(N)
        while s and v == s[-1] and rng.random() < 0.813:
            v = rng.randrange(N)
        s.append(v)
    return s


def load_c_lib():
    so_path = os.path.join(HERE, "libc9_screen.so")
    src_path = os.path.join(HERE, "c9_screen.c")
    if not os.path.exists(so_path) or os.path.getmtime(src_path) > os.path.getmtime(so_path):
        subprocess.check_call(
            ["gcc", "-O3", "-march=native", "-shared", "-fPIC", "-o", so_path, src_path, "-lm"]
        )
    lib = ctypes.CDLL(so_path)

    i32p = ctypes.POINTER(ctypes.c_int32)
    f32p = ctypes.POINTER(ctypes.c_float)
    f64p = ctypes.POINTER(ctypes.c_double)

    lib.vnull_viterbi_decode.argtypes = [
        i32p, i32p, ctypes.c_int, ctypes.c_int, f32p, f32p, f32p,
        ctypes.c_float, ctypes.c_float, i32p, i32p,
    ]
    lib.vnull_viterbi_decode.restype = ctypes.c_double

    lib.vback_beam_decode.argtypes = [
        i32p, i32p, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        f32p, f32p, f32p, ctypes.c_float, ctypes.c_float, i32p,
    ]
    lib.vback_beam_decode.restype = ctypes.c_double

    lib.sweep_vnull_stream.argtypes = [
        i32p, ctypes.c_int, ctypes.c_int, i32p, ctypes.c_int, ctypes.c_int,
        ctypes.c_int, f32p, f32p, f32p, ctypes.c_float, ctypes.c_float,
        f64p, i32p, i32p, i32p,
    ]
    lib.sweep_vnull_stream.restype = None

    lib.sweep_vback_stream.argtypes = [
        i32p, ctypes.c_int, ctypes.c_int, i32p, ctypes.c_int, ctypes.c_int,
        ctypes.c_int, ctypes.c_int, f32p, f32p, f32p, ctypes.c_float, ctypes.c_float,
        f64p, i32p, i32p, i32p,
    ]
    lib.sweep_vback_stream.restype = None
    return lib


def load_panel_lms():
    """Load exact committed 11-register trigram LMs from panel-r36.npz (converted to natural log)."""
    npz = np.load(H.PANEL_PATH, allow_pickle=True)
    reg_list = list(npz["registers"])
    lms, bis, unis = [], [], []
    for r in REGS:
        idx = reg_list.index(r)
        p = 10.0 ** npz["LM"][idx].astype(np.float64)
        p = np.clip(p, 1e-12, 1.0)
        p /= p.sum(axis=2, keepdims=True)
        lms.append(np.log(p).astype(np.float32))
        bi = np.mean(p, axis=0)
        bi /= bi.sum(axis=1, keepdims=True)
        bis.append(np.log(bi).astype(np.float32))
        uni = np.mean(p, axis=(0, 1))
        uni /= uni.sum()
        unis.append(np.log(uni).astype(np.float32))
    return (
        np.ascontiguousarray(np.stack(lms, axis=0), dtype=np.float32),
        np.ascontiguousarray(np.stack(bis, axis=0), dtype=np.float32),
        np.ascontiguousarray(np.stack(unis, axis=0), dtype=np.float32),
    )


def decode_one(lib, variant: str, C_arr, K_arr, sign: int, reg_idx: int, lms, bis, unis, beam_w: int = 256):
    c_buf = np.ascontiguousarray(C_arr[:WIN], dtype=np.int32)
    k_buf = np.ascontiguousarray(K_arr[:KEY_STRIDE], dtype=np.int32)
    out_p = np.zeros(WIN, dtype=np.int32)
    lm_p = lms[reg_idx].ctypes.data_as(ctypes.POINTER(ctypes.c_float))
    bi_p = bis[reg_idx].ctypes.data_as(ctypes.POINTER(ctypes.c_float))
    uni_p = unis[reg_idx].ctypes.data_as(ctypes.POINTER(ctypes.c_float))
    if variant == "V-NULL":
        out_len = ctypes.c_int32(0)
        sc = lib.vnull_viterbi_decode(
            c_buf.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
            k_buf.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
            WIN, sign, lm_p, bi_p, uni_p, LOG_NULL, LOG_SURV,
            out_p.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
            ctypes.byref(out_len),
        )
        return float(sc), out_p[:out_len.value].tolist()
    else:
        sc = lib.vback_beam_decode(
            c_buf.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
            k_buf.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
            KEY_STRIDE, WIN, sign, beam_w, lm_p, bi_p, uni_p, LOG_SUPP, LOG_SURV,
            out_p.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
        )
        return float(sc), out_p.tolist()


def run_gate(lib, jobs, lms, bis, unis, out_dir: str):
    """20 held-out plants per register from testhalves-r36.npz (30% tail), strictly LP2-blind."""
    th = np.load(os.path.join(LP_DIR, "data", "panels", "testhalves-r36.npz"))
    results = {}
    for variant in ("V-NULL", "V-BACK"):
        v_res = {}
        print(f"\n=== GATE ({variant}): 20 held-out plants x 11 registers (ZERO LP2 reads) ===", flush=True)
        for ri, reg in enumerate(REGS):
            txt = [int(v) for v in th[reg][int(len(th[reg]) * 0.70):]]
            rows = []
            for i in range(20):
                rng = random.Random(f"c9rpkf|{variant}|{reg}|{i}")
                nm, s, o, wrap = jobs[rng.randrange(len(jobs))]
                sign = rng.choice((-1, 1))
                # enc_null / enc_backstep always add +K_enc, so decode with p = (c + sign*k) % 29 uses K_enc = (-sign*k) % 29
                k_raw = keyseq(s, o, wrap, KEY_STRIDE)
                k_enc = [(-sign * v) % N for v in k_raw]
                a = rng.randrange(len(txt) - 320)
                P = txt[a:a + 260]
                if variant == "V-NULL":
                    C_full = C9.enc_null(P, k_enc, SUPP, rng)
                    C_win = C_full[:WIN]
                    # Determine exact ground-truth plaintext symbols emitted inside the first WIN cipher symbols
                    # by re-running the deterministic check on length:
                    # Wait: enc_null emits 1 real symbol per P[t] plus nulls. Recover exact truth count via re-sim:
                    rng2 = random.Random(f"c9rpkf|{variant}|{reg}|{i}")
                    _ = jobs[rng2.randrange(len(jobs))]
                    _ = rng2.choice((-1, 1))
                    _ = rng2.randrange(len(txt) - 320)
                    out_c, truth, j, cp = [], [], 0, None
                    for p_sym in P:
                        while True:
                            c_sym = (p_sym + k_enc[j]) % N
                            if cp is not None and c_sym == cp and rng2.random() < SUPP:
                                z = rng2.randrange(N - 1)
                                z = z + 1 if z >= cp else z
                                out_c.append(z)
                                cp = z
                                j += 1
                                if len(out_c) >= WIN:
                                    break
                                continue
                            break
                        if len(out_c) >= WIN:
                            break
                        out_c.append(c_sym)
                        truth.append(p_sym)
                        cp = c_sym
                        j += 1
                        if len(out_c) >= WIN:
                            break
                    assert out_c == C_win
                else:
                    C_win = C9.enc_backstep(P[:WIN], k_enc, SUPP, rng)
                    truth = P[:WIN]

                s1, _ = decode_one(lib, variant, C_win, k_raw, sign, ri, lms, bis, unis, beam_w=24)
                s2, out_p = decode_one(lib, variant, C_win, k_raw, sign, ri, lms, bis, unis, beam_w=256)
                rec_lcs = C11.lcs(out_p, truth) / max(len(out_p), len(truth), 1)
                rows.append({"i": i, "rec_lcs": rec_lcs, "s1": s1, "s2": s2, "job": nm[-40:], "o": o, "sign": sign})

            recs = sorted(r["rec_lcs"] for r in rows[:10])
            med_rec = 0.5 * (recs[4] + recs[5])
            s2_p5 = sorted(r["s2"] for r in rows)[1]
            v_res[reg] = {"med_rec": med_rec, "s2_p5": s2_p5, "plants": rows}
            print(f"  {reg:13s} | gate median LCS={med_rec:.3f} ({'PASS' if med_rec >= 0.70 else 'FAIL'}) | s2 5th pct={s2_p5:.3f}", flush=True)
        results[variant] = v_res

    out_path = os.path.join(out_dir, "plants_gate.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=1)
    print(f"\nSaved gate controls to {out_path}", flush=True)
    return results


def run_search(lib, jobs, lms, bis, unis, out_dir: str):
    """Pre-registered full REAL + 5-surrogate (7301..7305) sweep under V-NULL and V-BACK."""
    t0 = time.time()
    gate_path = os.path.join(out_dir, "plants_gate.json")
    plants = json.load(open(gate_path)) if os.path.exists(gate_path) else run_gate(lib, jobs, lms, bis, unis, out_dir)

    x_lp2, page = C.unsolved_stream()
    lp2 = [int(v) for v in x_lp2]
    page_arr = np.asarray(page)
    sec_pos = [(nm, int(np.flatnonzero(page_arr == s)[0]) + d) for nm, s, d in SECS]

    # Build contiguous key matrix [2202, KEY_STRIDE]
    keys_mat = np.ascontiguousarray(
        np.array([keyseq(s, o, wrap, KEY_STRIDE) for _, s, o, wrap in jobs], dtype=np.int32)
    )
    n_jobs = len(jobs)
    n_regs = len(REGS)

    def make_windows(stream):
        ws = []
        meta = []
        for nm, pos in sec_pos:
            seg = stream[pos:pos + WIN]
            ws.append(seg)
            meta.append((nm, 0))
            ws.append([28 - v for v in seg])
            meta.append((nm, 1))
        return np.ascontiguousarray(np.array(ws, dtype=np.int32)), meta

    streams = [("REAL", lp2)] + [(str(sd), surrogate(sd)) for sd in NULL_SEEDS]

    # Also import merged c9_vnull_luxia for English Stage-2 word-level inspection
    import c9_vnull_luxia as C9L  # noqa: E402

    all_out = {"sec_pos": dict(sec_pos), "n_jobs": n_jobs, "null_seeds": list(NULL_SEEDS), "variants": {}}

    for variant in ("V-NULL", "V-BACK"):
        tv = time.time()
        print(f"\n==================== {variant} FULL SWEEP (2,202 jobs x 8 secs x 2 signs x 2 Atb x 6 streams x 11 regs) ====================", flush=True)
        stream_tops = {}
        for sname, st in streams:
            ts = time.time()
            wins_mat, win_meta = make_windows(st)
            n_wins = wins_mat.shape[0]
            top_sc = np.zeros((n_regs, TOPK), dtype=np.float64)
            top_job = np.zeros((n_regs, TOPK), dtype=np.int32)
            top_sign = np.zeros((n_regs, TOPK), dtype=np.int32)
            top_win = np.zeros((n_regs, TOPK), dtype=np.int32)

            if variant == "V-NULL":
                lib.sweep_vnull_stream(
                    wins_mat.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)), n_wins, WIN,
                    keys_mat.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)), n_jobs, KEY_STRIDE,
                    n_regs,
                    lms.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
                    bis.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
                    unis.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
                    LOG_NULL, LOG_SURV,
                    top_sc.ctypes.data_as(ctypes.POINTER(ctypes.c_double)),
                    top_job.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
                    top_sign.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
                    top_win.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
                )
            else:
                lib.sweep_vback_stream(
                    wins_mat.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)), n_wins, WIN,
                    keys_mat.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)), n_jobs, KEY_STRIDE,
                    n_regs, 24,
                    lms.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
                    bis.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
                    unis.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
                    LOG_SUPP, LOG_SURV,
                    top_sc.ctypes.data_as(ctypes.POINTER(ctypes.c_double)),
                    top_job.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
                    top_sign.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
                    top_win.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
                )
            stream_tops[sname] = {
                REGS[r]: [
                    {
                        "sc": float(top_sc[r, k]),
                        "job_idx": int(top_job[r, k]),
                        "job_name": jobs[int(top_job[r, k])][0],
                        "offset": int(jobs[int(top_job[r, k])][2]),
                        "sign": int(top_sign[r, k]),
                        "sec": win_meta[int(top_win[r, k])][0],
                        "atb": int(win_meta[int(top_win[r, k])][1]),
                    }
                    for k in range(TOPK)
                ]
                for r in range(n_regs)
            }
            print(f"  stream {sname:5s} finished in {time.time() - ts:.1f}s", flush=True)

        # Compute null bar, power, candidates, and Stage-2 confirmation
        real_wins, win_meta = make_windows(lp2)
        summary = {}
        stage2_rows = []
        print(f"\n  {'register':13s} {'gate':>6s} {'power':>6s} {'null bar':>9s} {'real max':>9s} {'margin':>8s} {'s2 best':>9s} {'p5 bar':>9s}  verdict", flush=True)
        for ri, reg in enumerate(REGS):
            bar = max(stream_tops[str(sd)][reg][0]["sc"] for sd in NULL_SEEDS)
            real_top = stream_tops["REAL"][reg]
            rmax = real_top[0]["sc"]
            pl_rows = plants[variant][reg]["plants"]
            pw = sum(1 for r in pl_rows if r["s1"] > bar) / len(pl_rows)
            gate = plants[variant][reg]["med_rec"]
            p5 = plants[variant][reg]["s2_p5"]

            # Stage 2 on all candidates > bar plus top-2 real screens
            to_check = [it for it in real_top if it["sc"] > bar]
            if len(to_check) < 2:
                to_check = real_top[:2]

            best_s2 = -1e9
            for item in to_check:
                ji = item["job_idx"]
                w_id = next(idx for idx, m in enumerate(win_meta) if m == (item["sec"], item["atb"]))
                c_win = real_wins[w_id]
                k_row = keys_mat[ji]
                s2_sc, p_out = decode_one(lib, variant, c_win, k_row, item["sign"], ri, lms, bis, unis, beam_w=256)
                best_s2 = max(best_s2, s2_sc)
                c9_q = None
                if reg in ("EN_MODERN", "EN_KJV"):
                    if variant == "V-NULL":
                        c9_q = float(C9L._decode_vnull_word_bayes(c_win.tolist(), k_row.tolist(), sign=item["sign"])["score"])
                    else:
                        c9_q = float(C9L._decode_skip_back_beam(c_win.tolist(), k_row.tolist(), sign=item["sign"])["score"])
                stage2_rows.append({
                    **item,
                    "reg": reg,
                    "s2_sc": s2_sc,
                    "p5": p5,
                    "c9_luxia_eng_score": c9_q,
                    "preview": gp.indices_to_translit(p_out)[:70],
                })

            is_cand = rmax > bar
            is_hit = best_s2 >= p5
            verdict = "FLAG-FOR-ORACLE" if is_hit else ("candidate->negative" if is_cand else "negative")
            summary[reg] = {
                "gate_med_lcs": gate,
                "power": pw,
                "null_bar": bar,
                "real_max": rmax,
                "margin": rmax - bar,
                "best_s2": best_s2,
                "plant_s2_p5": p5,
                "candidate": is_cand,
                "verdict": verdict,
            }
            print(
                f"  {reg:13s} {gate:6.3f} {pw:6.2f} {bar:9.4f} {rmax:9.4f} {rmax - bar:+8.4f} {best_s2:9.4f} {p5:9.4f}  {verdict}",
                flush=True,
            )

        all_out["variants"][variant] = {
            "elapsed_s": round(time.time() - tv, 2),
            "summary": summary,
            "stage2": stage2_rows,
            "surrogate_maxima": {
                reg: {str(sd): stream_tops[str(sd)][reg][0]["sc"] for sd in NULL_SEEDS}
                for reg in REGS
            },
        }

    out_path = os.path.join(out_dir, "results.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(all_out, f, indent=1)
    print(f"\nAll 22 cells complete in {time.time() - t0:.1f}s -> {out_path}", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=("gate", "search"), required=True)
    ap.add_argument("--outdir", default=os.path.join(HERE, "out"))
    a = ap.parse_args()
    os.makedirs(a.outdir, exist_ok=True)
    lib = load_c_lib()
    jobs = build_jobs()
    lms, bis, unis = load_panel_lms()
    if a.mode == "gate":
        run_gate(lib, jobs, lms, bis, unis, a.outdir)
    else:
        run_search(lib, jobs, lms, bis, unis, a.outdir)


if __name__ == "__main__":
    main()
