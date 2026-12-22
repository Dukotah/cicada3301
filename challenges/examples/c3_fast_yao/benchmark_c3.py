"""Reproducible benchmark suite for C3 fast decoder (`c3_fast_decoder.py`) vs reference beam.

Quantifies:
  1. Official 7-gate scores & in-process timing (`challenges/c3_decoder_gates.py`).
  2. Input-regime speed & active beam-width comparison at L = 212 (`beam_w=400, max_skip=3`):
     uniform random (C, K) pairs vs official planted skip gates (`Gate 2`, `Gate 4`, 50 planted pairs),
     plus multi-length scaling (L = 30, 60, 120, 212, 400, and optional 12,956).
  3. Monotonic minimum recovery length curve (L = 6..212, 90 paired trials/length).
  4. Constant-run key-skip stress family (>=4 consecutive skips in run-8 pad, 40 trials/length).

Run from repo root:
    python challenges/examples/c3_fast_yao/benchmark_c3.py
"""
import argparse
import json
import os
import random
import statistics
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
BENCH_DIR = os.path.join(REPO, "liber-primus", "benchmark")
for p in (
    HERE,
    BENCH_DIR,
    os.path.join(REPO, "liber-primus", "src"),
    os.path.join(REPO, "liber-primus", "analysis", "campaign18_skip"),
):
    if p not in sys.path:
        sys.path.insert(0, p)

import c3_fast_decoder as fast  # noqa: E402
import gates  # noqa: E402
import plant as PL  # noqa: E402
import skipdecode as sk  # noqa: E402

N = PL.N
BEAM_W = 400
MAX_SKIP = 3
LENGTH_CURVE = (6, 8, 10, 12, 15, 18, 20, 22, 24, 28, 32, 36, 40, 60, 120, 212)
CONSTRUN_LENGTHS = (16, 24, 32, 60, 120, 212)


def _median_iqr(vals):
    s = sorted(vals)
    med = statistics.median(s)
    q1 = s[len(s) // 4]
    q3 = s[(3 * len(s)) // 4]
    return med, q3 - q1


def measure_ref_beam_occupancy(C, K, sign=-1, beam_w=BEAM_W, max_skip=MAX_SKIP):
    """Count active reference beam hypotheses per step without timing overhead."""
    Kx = K + [0] * (len(C) * (max_skip + 1) + 8) if (len(C) * (max_skip + 1) >= len(K)) else K
    d, floor = sk.Q.d, sk.Q.floor
    p0 = (C[0] + sign * Kx[0]) % N
    beams = [(0.0, 0, sk.gp.IDX_TO_TRANS[p0], C[0])]
    widths = [1]
    for i in range(1, len(C)):
        ci = C[i]
        nxt = []
        for sc, pa, tl, cprev in beams:
            for dsk in range(0, max_skip + 1):
                acc = pa + 1 + dsk
                if acc >= len(Kx):
                    break
                p = (ci + sign * Kx[acc]) % N
                ok = True
                for m in range(pa + 1, acc):
                    if (p - sign * Kx[m]) % N != cprev:
                        ok = False
                        break
                if not ok:
                    continue
                add = sk.gp.IDX_TO_TRANS[p]
                nxt.append((sc + sk._quad_delta(tl, add, floor, d), acc, tl + add, ci))
        if not nxt:
            break
        nxt.sort(key=lambda x: x[0], reverse=True)
        beams = nxt[:beam_w]
        widths.append(len(beams))
    return sum(widths) / len(widths), widths[-1]


def _bench_pair_list(pairs, sign=-1, inner_reps=1, run_ref=True, run_py=True):
    ref_ms, py_ms, c99_ms, mean_ws, end_ws = [], [], [], [], []
    st = fast._init_engine()
    for C, K in pairs:
        mw, ew = measure_ref_beam_occupancy(C, K, sign=sign)
        mean_ws.append(mw)
        end_ws.append(ew)

    if run_ref:
        for C, K in pairs:
            t0 = time.perf_counter()
            for _ in range(inner_reps):
                sk.beam_decode(C, K, sign=sign, o=0, beam_w=BEAM_W, max_skip=MAX_SKIP)
            ref_ms.append((time.perf_counter() - t0) * 1000.0 / inner_reps)

    if run_py:
        for C, K in pairs:
            lam = 0.85 if len(C) <= 24 else 0.65
            k_use = K[: len(C) * (fast.MAX_SKIP + 1) + 16]
            t0 = time.perf_counter()
            for _ in range(inner_reps):
                fast._decode_python(C, k_use, sign, lam, st)
            py_ms.append((time.perf_counter() - t0) * 1000.0 / inner_reps)

    c99_reps = max(inner_reps, 5 if len(pairs[0][0]) <= 400 else 1)
    fast.decode(pairs[0][0], pairs[0][1], sign=sign)
    for C, K in pairs:
        t0 = time.perf_counter()
        for _ in range(c99_reps):
            fast.decode(C, K, sign=sign)
        c99_ms.append((time.perf_counter() - t0) * 1000.0 / c99_reps)

    ref_med, ref_iqr = _median_iqr(ref_ms) if ref_ms else (None, None)
    py_med, py_iqr = _median_iqr(py_ms) if py_ms else (None, None)
    c99_med, c99_iqr = _median_iqr(c99_ms)
    return {
        "n_pairs": len(pairs),
        "mean_beam_w": round(sum(mean_ws) / len(mean_ws), 2),
        "med_beam_w": round(statistics.median(mean_ws), 2),
        "min_beam_w": round(min(mean_ws), 2),
        "max_beam_w": round(max(mean_ws), 2),
        "end_beam_w": round(sum(end_ws) / len(end_ws), 1),
        "ref_ms": round(ref_med, 3) if ref_med is not None else None,
        "ref_iqr": round(ref_iqr, 3) if ref_iqr is not None else None,
        "py_ms": round(py_med, 3) if py_med is not None else None,
        "c99_ms": round(c99_med, 4),
        "c99_iqr": round(c99_iqr, 4),
        "speedup_c99": round(ref_med / c99_med, 1) if ref_med is not None and c99_med > 0 else None,
        "speedup_py": round(ref_med / py_med, 1) if ref_med is not None and py_med else None,
    }


def section_gates():
    print("\n[1] OFFICIAL 7-GATE SCORE & IN-PROCESS TIMING (beam_w=400, max_skip=3)")
    t0 = time.perf_counter()
    ref_rows = gates.run_all(decoder=None, verbose=False)
    ref_total_ms = (time.perf_counter() - t0) * 1000.0

    fast._init_engine()
    t0 = time.perf_counter()
    fast_rows = gates.run_all(decoder=fast.decode, verbose=False)
    fast_total_ms = (time.perf_counter() - t0) * 1000.0

    for rr, fr in zip(ref_rows, fast_rows):
        rp = rr.get("recovered_score", rr.get("beam_correct_key", 0.0))
        rn = rr.get("wrong_key_score", rr.get("rigid_correct_key", 0.0))
        fp = fr.get("recovered_score", fr.get("beam_correct_key", 0.0))
        fn = fr.get("wrong_key_score", fr.get("rigid_correct_key", 0.0))
        rrec = rr.get("recovery", 0.0) or 0.0
        frec = fr.get("recovery", 0.0) or 0.0
        print(f"  {rr['gate']:34s} | REF: pos={rp:6.3f} neg={rn:6.3f} rec={rrec:5.1%} | "
              f"FAST: pos={fp:6.3f} neg={fn:6.3f} rec={frec:5.1%}")
    print(f"  7-gate pass: REF={sum(r['passed'] for r in ref_rows)}/7 ({ref_total_ms:.1f} ms) | "
          f"FAST={sum(r['passed'] for r in fast_rows)}/7 ({fast_total_ms:.1f} ms)")

    rev_ok = 0
    for fam, kw, mech in (
        ("running", {}, "none"),
        ("running", {}, "skip"),
        ("running", {}, "rewrite"),
        ("sha256_ctr", {"seed": b"CICADA3301"}, "skip"),
        ("prng", {"seed": 3301}, "skip"),
    ):
        p = PL.plant(key=fam, key_kw=kw, mechanism=mech, length=240, sign=1)
        d = fast.decode(p.C, p.K, sign=1)
        wk = [(i * 7 + 13) % N for i in range(len(p.K))]
        dw = fast.decode(p.C, wk, sign=1)
        min_r = 0.80 if mech == "rewrite" else 0.85
        if d["score"] >= gates.ENGLISH and p.recovery(d["plain_idx"]) >= min_r and dw["score"] <= gates.NOISE_CEIL:
            rev_ok += 1
    print(f"  Reverse direction check (sign=+1): {rev_ok}/5 PASS")
    return {
        "ref_passed": sum(r["passed"] for r in ref_rows),
        "fast_passed": sum(r["passed"] for r in fast_rows),
        "ref_total_ms": round(ref_total_ms, 2),
        "fast_total_ms": round(fast_total_ms, 2),
        "reverse_sign_pass": rev_ok,
    }


def _fmt_ms(v):
    return f"{v:9.3f}ms" if v is not None else "    skipped"


def _fmt_spd(v):
    return f"{v:6.1f}x" if v is not None else "   n/a"


def section_regimes_and_scaling(runs, include_full_lp2, include_ref_12956=False):
    print(f"\n[2] INPUT-REGIME SPEED & BEAM OCCUPANCY AT L=212 ({runs} runs/pairs, beam_w={BEAM_W}, max_skip={MAX_SKIP})", flush=True)
    rng = random.Random(3301)
    uniform_pairs = [
        ([rng.randrange(N) for _ in range(212)], [rng.randrange(N) for _ in range(1024)])
        for _ in range(runs)
    ]
    occ = [(measure_ref_beam_occupancy(C, K, sign=-1)[0], idx) for idx, (C, K) in enumerate(uniform_pairs)]
    occ.sort()
    low_pair = uniform_pairs[occ[max(0, len(occ) // 10)][1]]
    g2 = PL.plant(key="running", mechanism="skip", length=240)
    g4 = PL.plant(key="sha256_ctr", mechanism="skip", length=240, key_kw={"seed": b"CICADA3301"})
    planted_pairs = []
    for idx in range(runs):
        mode = idx % 3
        if mode == 0:
            pl = PL.plant(key="sha256_ctr", mechanism="skip", length=240, seed=3301 + idx,
                          key_kw={"seed": f"CICADA_{idx}".encode()})
        elif mode == 1:
            pl = PL.plant(key="running", mechanism="skip", length=240, seed=3301 + idx, offset=idx * 97)
        else:
            pl = PL.plant(key="prng", mechanism="skip", length=240, seed=3301 + idx, key_kw={"seed": 3301 + idx})
        planted_pairs.append((pl.C, pl.K))

    regimes = [
        ("uniform_low_branch_1pair", _bench_pair_list([low_pair] * runs, inner_reps=1)),
        ("uniform_50_distinct_pairs", _bench_pair_list(uniform_pairs, inner_reps=1)),
        ("gate2_running_key_skip", _bench_pair_list([(g2.C, g2.K)] * runs, inner_reps=1)),
        ("gate4_sha256_ctr_skip", _bench_pair_list([(g4.C, g4.K)] * runs, inner_reps=1)),
        ("planted_skip_multipair", _bench_pair_list(planted_pairs, inner_reps=1)),
    ]
    for name, r in regimes:
        print(f"  {name:26s} | beam_w={r['mean_beam_w']:6.2f}/400 (med={r['med_beam_w']:6.2f}, end={r['end_beam_w']:5.1f}) | "
              f"REF={r['ref_ms']:7.3f} ms | PY={r['py_ms']:6.3f} ms | "
              f"C99={r['c99_ms']:7.4f} ms | Speedup={r['speedup_c99']:6.1f}x")

    print("\n  Multi-length scaling (uniform random vs planted sha256_ctr skip):", flush=True)
    scale_rows = []
    lengths = [30, 60, 120, 212, 400] + ([12956] if include_full_lp2 else [])
    for L in lengths:
        n_rep = 1 if L >= 12956 else min(runs, 10 if L == 400 else runs)
        inner = 20 if L <= 60 else (5 if L <= 212 else 1)
        run_ref = True if L < 12956 else include_ref_12956
        ru = random.Random(3301 + L)
        u_pair = ([ru.randrange(N) for _ in range(L)], [ru.randrange(N) for _ in range(L * 4 + 64)])
        p_pl = PL.plant(plaintext="primes", key="sha256_ctr", key_kw={"seed": b"CICADA3301"},
                        mechanism="skip", repeat_to=L)
        ru_res = _bench_pair_list([u_pair] * n_rep, inner_reps=inner, run_ref=run_ref, run_py=True)
        rp_res = _bench_pair_list([(p_pl.C, p_pl.K)] * n_rep, inner_reps=inner, run_ref=run_ref, run_py=True)
        scale_rows.append({"L": L, "uniform": ru_res, "planted_skip": rp_res})
        print(f"  L={L:5d} | UNIF: w={ru_res['mean_beam_w']:6.2f} REF={_fmt_ms(ru_res['ref_ms'])} PY={_fmt_ms(ru_res['py_ms'])} "
              f"C99={ru_res['c99_ms']:7.4f}ms ({_fmt_spd(ru_res['speedup_c99'])}) | "
              f"PLANT: w={rp_res['mean_beam_w']:6.2f} REF={_fmt_ms(rp_res['ref_ms'])} PY={_fmt_ms(rp_res['py_ms'])} "
              f"C99={rp_res['c99_ms']:7.4f}ms ({_fmt_spd(rp_res['speedup_c99'])})")
    return {"regimes_L212": dict(regimes), "scaling": scale_rows}


def _make_short_trial(L, kind, trial_idx, p_cache, k_self):
    pt_name = ("primes", "warning", "b04")[trial_idx % 3]
    base = p_cache[pt_name]
    pt_off = (trial_idx * 17) % len(base)
    P = [base[(pt_off + j) % len(base)] for j in range(L)]
    off = (trial_idx * 53) % 3500
    K = k_self[off : off + L * 4 + 256]
    seed_base = 10000 + L * 131 + trial_idx * 17
    if kind == "rewrite":
        C, info = PL.encipher_rewrite(P, K, sign=-1, supp=PL.PINNED_SUPP, seed=seed_base)
    elif kind == "active_skip":
        for retry in range(200):
            C, info = PL.encipher_skip(P, K, sign=-1, supp=PL.PINNED_SUPP, seed=seed_base + retry)
            if info["n_skips"] >= 1:
                break
    else:
        C, info = PL.encipher_skip(P, K, sign=-1, supp=PL.PINNED_SUPP, seed=seed_base)
    wk_rng = random.Random(90000 + L * 97 + trial_idx)
    wk = [wk_rng.randrange(N) for _ in range(len(K))]
    return C, P, K, wk, (0.80 if kind == "rewrite" else 0.85)


def section_short_length_curve(trials_per_len):
    n_each = trials_per_len // 3
    total = n_each * 3
    print(f"\n[3] MINIMUM RECOVERY LENGTH CURVE ({total} paired positive + wrong-key trials/length)", flush=True)
    p_cache = {name: PL.eng_to_idx(PL.PLAINTEXTS[name]) for name in ("primes", "warning", "b04")}
    k_self = PL.make_key("running", length=10000)
    rows = []
    for L in LENGTH_CURVE:
        ref_pass = fast_pass = ref_nok = fast_nok = 0
        ref_recs, fast_recs = [], []
        idx = 0
        for kind in ("skip", "active_skip", "rewrite"):
            for _ in range(n_each):
                C, P, K, wk, min_r = _make_short_trial(L, kind, idx, p_cache, k_self)
                idx += 1
                dr = sk.beam_decode(C, K, sign=-1, o=0, beam_w=BEAM_W, max_skip=MAX_SKIP)
                drw = sk.beam_decode(C, wk, sign=-1, o=0, beam_w=BEAM_W, max_skip=MAX_SKIP)
                rr = sum(a == b for a, b in zip(dr["plain_idx"], P)) / L
                ref_recs.append(rr)
                if drw["score"] <= gates.NOISE_CEIL:
                    ref_nok += 1
                if dr["score"] >= gates.ENGLISH and rr >= min_r and drw["score"] <= gates.NOISE_CEIL:
                    ref_pass += 1

                df = fast.decode(C, K, sign=-1)
                dfw = fast.decode(C, wk, sign=-1)
                rf = sum(a == b for a, b in zip(df["plain_idx"], P)) / L
                fast_recs.append(rf)
                if dfw["score"] <= gates.NOISE_CEIL:
                    fast_nok += 1
                if df["score"] >= gates.ENGLISH and rf >= min_r and dfw["score"] <= gates.NOISE_CEIL:
                    fast_pass += 1

        row = {
            "L": L,
            "trials": total,
            "ref_pass": ref_pass,
            "fast_pass": fast_pass,
            "ref_pct": round(100.0 * ref_pass / total, 1),
            "fast_pct": round(100.0 * fast_pass / total, 1),
            "ref_wrong_ok": ref_nok,
            "fast_wrong_ok": fast_nok,
            "ref_mean_rec": round(100.0 * sum(ref_recs) / total, 1),
            "fast_mean_rec": round(100.0 * sum(fast_recs) / total, 1),
        }
        rows.append(row)
        print(f"  L={L:3d} | REF: {ref_pass:2d}/{total} ({row['ref_pct']:5.1f}%, neg_ok={ref_nok:2d}, rec={row['ref_mean_rec']:5.1f}%) | "
              f"FAST: {fast_pass:2d}/{total} ({row['fast_pct']:5.1f}%, neg_ok={fast_nok:2d}, rec={row['fast_mean_rec']:5.1f}%)")

    def _mono_min(key_pct, thresh):
        for i, r in enumerate(rows):
            if all(x[key_pct] >= thresh for x in rows[i:]):
                return r["L"]
        return None

    ref_95, fast_95 = _mono_min("ref_pct", 95.0), _mono_min("fast_pct", 95.0)
    ref_100, fast_100 = _mono_min("ref_pct", 100.0), _mono_min("fast_pct", 100.0)
    print(f"  Monotonic >=95% gate length: REF={ref_95} vs FAST={fast_95} | 100%: REF={ref_100} vs FAST={fast_100}")
    return {"L_min95_ref": ref_95, "L_min95_fast": fast_95, "L_min100_ref": ref_100, "L_min100_fast": fast_100, "rows": rows}


def section_constant_run_stress(n_trials):
    print(f"\n[4] CONSTANT-RUN KEY-SKIP STRESS FAMILY (>=4 consecutive skips in run-8 pad, {n_trials} trials/length)")
    rows = []
    for L in CONSTRUN_LENGTHS:
        ref_pass = fast_pass = 0
        ref_recs, fast_recs = [], []
        for t in range(n_trials):
            rng = random.Random(50000 + L * 97 + t)
            pt_name = ("primes", "warning", "b04")[t % 3]
            P = PL.eng_to_idx(PL.PLAINTEXTS[pt_name])
            while len(P) < L:
                P = P + PL.eng_to_idx(PL.PLAINTEXTS[pt_name])
            P = P[:L]
            # Build run-8 repeated-key pad and force >=6 consecutive skips at interior position split_pos
            split_pos = max(3, min(L - 4, L // 3))
            K = []
            while len(K) < L + 32:
                K.extend([rng.randrange(N)] * 8)
            C_pre, _, used_pre = sk.encipher_keyskip(P[:split_pos], K, sign=-1, supp=0.95, seed=7000 + t)
            j_cur = used_pre[-1] + 1
            k_force = (-1 * (P[split_pos] - C_pre[-1])) % N
            k_next = (k_force + rng.randint(1, N - 1)) % N
            K_forced = list(K[:j_cur]) + [k_force] * 6 + [k_next] * 8
            while len(K_forced) < L * 4 + 64:
                K_forced.extend([rng.randrange(N)] * 8)
            C, skips, _ = sk.encipher_keyskip(P, K_forced, sign=-1, supp=1.0, seed=7000 + t)
            wk = [(i * 5 + 11 + t) % N for i in range(len(K_forced))]

            dr = sk.beam_decode(C, K_forced, sign=-1, o=0, beam_w=BEAM_W, max_skip=MAX_SKIP)
            drw = sk.beam_decode(C, wk, sign=-1, o=0, beam_w=BEAM_W, max_skip=MAX_SKIP)
            rr = sum(a == b for a, b in zip(dr["plain_idx"], P)) / L
            ref_recs.append(rr)
            if dr["score"] >= gates.ENGLISH and rr >= 0.85 and drw["score"] <= gates.NOISE_CEIL:
                ref_pass += 1

            df = fast.decode(C, K_forced, sign=-1)
            dfw = fast.decode(C, wk, sign=-1)
            rf = sum(a == b for a, b in zip(df["plain_idx"], P)) / L
            fast_recs.append(rf)
            if df["score"] >= gates.ENGLISH and rf >= 0.85 and dfw["score"] <= gates.NOISE_CEIL:
                fast_pass += 1

        row = {
            "L": L,
            "trials": n_trials,
            "ref_pass": ref_pass,
            "fast_pass": fast_pass,
            "ref_pct": round(100.0 * ref_pass / n_trials, 1),
            "fast_pct": round(100.0 * fast_pass / n_trials, 1),
            "ref_mean_rec": round(100.0 * sum(ref_recs) / n_trials, 1),
            "fast_mean_rec": round(100.0 * sum(fast_recs) / n_trials, 1),
        }
        rows.append(row)
        print(f"  L={L:3d} | REF(max_skip=3): {ref_pass:2d}/{n_trials} ({row['ref_pct']:5.1f}%, rec={row['ref_mean_rec']:5.1f}%) | "
              f"FAST(max_skip=64): {fast_pass:2d}/{n_trials} ({row['fast_pct']:5.1f}%, rec={row['fast_mean_rec']:5.1f}%)")
    return rows


def main():
    ap = argparse.ArgumentParser(description="Reproducible C3 benchmark (uniform vs planted skip regimes + short-length curve)")
    ap.add_argument("--runs", type=int, default=50, help="Timed pairs/runs per regime in Section 2 (default: 50)")
    ap.add_argument("--quick", action="store_true", help="Fast smoke run (~10 runs, 18 trials/len, 10 construn trials)")
    ap.add_argument("--include-full-lp2", action="store_true", help="Include L=12,956 full LP2-length comparison (Fast PY + C99)")
    ap.add_argument("--include-ref-12956", action="store_true", help="Also run ~250s reference beam at L=12,956 (implies --include-full-lp2)")
    ap.add_argument("--json", default="", help="Optional JSON path to save full benchmark summary")
    args = ap.parse_args()
    if args.include_ref_12956:
        args.include_full_lp2 = True

    runs = 10 if args.quick else args.runs
    curve_trials = 18 if args.quick else 90
    construn_trials = 10 if args.quick else 40

    # Warm up reference beam, pure-Python, and C99 engines before timing
    st = fast._init_engine()
    g4 = PL.plant(key="sha256_ctr", mechanism="skip", length=60, key_kw={"seed": b"CICADA3301"})
    sk.beam_decode(g4.C, g4.K, sign=-1, o=0, beam_w=BEAM_W, max_skip=MAX_SKIP)
    fast._decode_python(g4.C, g4.K[:256], -1, 0.65, st)
    fast.decode(g4.C, g4.K, sign=-1)
    print(f"C3 Benchmark | C99_clib={'LOADED' if st['clib'] is not None else 'NONE (pure-Python fallback)'} | runs={runs}")

    out = {
        "c99_loaded": st["clib"] is not None,
        "gates": section_gates(),
        "speed_and_occupancy": section_regimes_and_scaling(runs, args.include_full_lp2, args.include_ref_12956),
        "short_length_curve": section_short_length_curve(curve_trials),
        "constant_run_stress": section_constant_run_stress(construn_trials),
    }
    if args.json:
        os.makedirs(os.path.dirname(os.path.abspath(args.json)), exist_ok=True)
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(out, f, indent=2)
        print(f"\nSaved JSON summary -> {args.json}")


if __name__ == "__main__":
    main()
