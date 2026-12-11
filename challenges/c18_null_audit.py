"""C18 checker: is LP2 distinguishable from the nulls this repo measures it against? (CHALLENGES.md, C18)

    python challenges/c18_null_audit.py --self-test                  # the gate's own calibration
    python challenges/c18_null_audit.py my_stat.py --nulls 1000 --flukes 100 --seed <maintainer seed>

Every negative in this repository is "the real stream sits inside what our null model produces". Round 48 / M1
pinned that null down: the coin, the remembered-drop picker, the deletion model and the two-layer model are
**one law** on the printed runes - independent increments, zero with probability p0 and otherwise uniform on
the 28 non-zero values - and p0 is fixed by LP2's own 86 doublets. Nobody has ever tested whether LP2 differs
from that law in any OTHER way. If it does, every bar in the ledger is set against the wrong distribution.

Exactly two things are already known to be matched or different, and this gate refuses to credit either:
  * the doublet count: matched by construction (p0 was fitted to it), so a statistic that counts doublets
    cannot pass;
  * T7, the lag-1 doublet-gap autocorrelation: LP2's +0.380 against ~0 for the law, replicated independently
    by njloof (#13). A statistic that is T7 in disguise is re-discovering a known anomaly, so stage 5 re-runs
    the whole comparison against nulls REJECTION-SAMPLED to carry T7, and your statistic has to survive that.

Your file defines   statistic(x, page) -> float      higher = more LP2-like
                    plant(seed, page) -> [ints]      a 12,956-rune stream carrying the deviation you claim
                    DIRECTION = +1                   (or -1 if lower means more LP2-like)
                    NAME, CLAIM                      what you measure, and what deviation it detects

`plant` is why a statistic that detects nothing cannot be credited: the checker measures your statistic's power
against your own planted deviation, and a statistic with no power is not evidence of anything when it comes
back quiet. Both functions run in an isolated child process (challenges/_sandbox.py) and never see LP2.

The five stages, in order (all must hold):

  1  threshold   calibrated on the coin family at a false-positive rate of --fpr
  2  size        <= 2x --fpr on EVERY other null family too (a statistic that merely tells the admitted
                 mechanisms apart from each other is not a statement about LP2). The 2x is slack for the
                 panel's own multiplicity: the threshold is set on one family and there are seven.
  3  power       >= 0.80 against your own `plant`
  4  LP2 flag    the real stream exceeds the threshold, with empirical p <= 1/(pooled nulls + 1)
  5  not T7      LP2 still exceeds the maximum over --flukes nulls that carry T7 >= 0.380 by chance

A crossing is a new, measured difference between LP2 and the law it has been tested against for 48 rounds:
flagged to the human oracle (liber-primus/HUMAN-ORACLE.md), never auto-certified.

**The negative is the point here, and it is a ledger row.** A pre-registered battery of >= 20 statistics,
every one of which clears stages 1-3 (so every one of them would have seen its own deviation), none of which
clears stage 4, says: LP2 is matched by the admitted law beyond the doublet count and T7, at measured power
over 20 directions. That is the first statement of its kind in this repo, and it is what would let the ledger's
bars be trusted. Run it with --battery a.py b.py c.py ...

Calibration (`--self-test`, and what the gate rejects):

    doublet count        must FAIL stage 4   p0 was fitted to it; LP2 is inside by construction
    T7 itself            must FAIL stage 5   it clears 1-4 (it is a real anomaly) and dies on the T7 nulls
    a random statistic   must FAIL stage 3   no power against its own plant
    lag-2 equal count    must PASS 1-3       the plant control: stages 1-3 are passable, so a failure there
                                             is about the statistic and not about a broken gate
"""
import argparse
import json
import os
import sys
import zlib

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _common as C  # noqa: E402
import _heavy as H  # noqa: E402
import c5_t7_mechanism as C5  # noqa: E402
import c5b_t7_gate as C5B  # noqa: E402

N = C.N
NSTREAM = 12956
P0 = 86 / 12955                 # the fitted doublet rate (round48/M1: census.json "fitted")
DELTA = 0.1871163260548605      # F2's deletion fraction, from census.json
Q = 0.18587417985333848         # F3's second-layer change rate, from census.json
CENSUS = os.path.join(C.LP, "analysis", "round48", "M1-leak-census", "census.json")
POWER_PASS = 0.80


# ------------------------------------------------------------------ the null families (round48/M1 Arm A)
def _fam_seed(name):
    """Stable per-family seed. Python randomises str hashing per process, so hash() here would make
    two runs at the same --seed draw different nulls."""
    return zlib.crc32(name.encode()) & 0x7FFFFFFF


def _norep(rng, m, n):
    u = rng.integers(1, m, n)
    u[0] = rng.integers(0, m)
    return np.cumsum(u) % m


def null_coin(rng, page):
    """F1, the pinned model: increments 0 with probability p0, else uniform non-zero."""
    n = len(page)
    u = rng.integers(1, N, n)
    u[rng.random(n) < P0] = 0
    u[0] = rng.integers(0, N)
    return np.cumsum(u) % N


def null_flat(rng, page):
    """D-01's flat filter, the generator the repo's own C5 baseline uses."""
    return C5.flat_filter(rng, page, 86 / 447)


def null_soft(rng, page):
    """The surrogate family used in the C11 key-families lane (#29): uniform runes under a soft
    anti-repeat filter of 0.813, i.e. a repeat survives with probability 0.187."""
    return C5.flat_filter(rng, page, 0.187)


def _picker(m):
    def f(rng, page):
        n = len(page)
        x = _norep(rng, m, int(n * m / N * 1.08) + 400)
        x = x[x < N]
        if len(x) < n:
            raise RuntimeError("picker came up short")
        return x[:n]
    return f


def null_delete(rng, page):
    """F2: a hard no-repeat chain with a fraction DELTA of the runes deleted."""
    n = len(page)
    x = _norep(rng, N, int(n / (1 - DELTA) * 1.06) + 400)
    x = x[rng.random(len(x)) >= DELTA]
    return x[:n]


def null_twolayer(rng, page):
    """F3: a hard no-repeat chain under a second additive shift that changes with probability Q."""
    n = len(page)
    x = _norep(rng, N, n)
    inc = np.where(rng.random(n) < Q, rng.integers(1, N, n), 0)
    return (x + np.cumsum(inc)) % N


FAMILIES = {"F1 coin (calibration family)": null_coin, "D-01 flat filter": null_flat,
            "soft anti-repeat 0.813 (#29)": null_soft, "Z4 picker m=35": _picker(35),
            "Z4 picker m=36": _picker(36), "F2 deletion": null_delete, "F3 two layers": null_twolayer}
CALIB = "F1 coin (calibration family)"


def validate_families(page, reps=120, seed=11):
    """Assert these generators reproduce the doublet counts M1 recorded for the same mechanisms. The nulls
    are the whole gate, so they are checked against committed numbers rather than trusted."""
    rec = json.load(open(CENSUS))["mechanisms"]
    want = {"Z4 picker m=35": "Z4(m=35) remembered-drop picker", "Z4 picker m=36": "Z4(m=36) remembered-drop picker",
            "F1 coin (calibration family)": "F1 coin (pinned model, fitted)",
            "F2 deletion": f"F2 delete fraction {DELTA:.3f} of a hard-filtered stream (fitted)",
            "F3 two layers": f"F3 second-layer shift changing w.p. {Q:.3f} (fitted)"}
    rows = []
    for name, gen in FAMILIES.items():
        rng = np.random.default_rng([seed, _fam_seed(name)])
        ds = []
        for _ in range(reps):
            x = np.asarray(gen(rng, page), dtype=np.int64)
            assert len(x) == len(page) and x.min() >= 0 and x.max() < N, f"{name}: bad stream"
            ds.append(int(np.sum(x[1:] == x[:-1])))
        mean = float(np.mean(ds))
        ref = rec.get(want.get(name, ""), {}).get("D")
        ok = True if ref is None else (ref["q0.5%"] <= mean <= ref["q99.5%"])
        rows.append((name, mean, None if ref is None else ref["mean"], ok))
    return rows


# ------------------------------------------------------------------ stages
def stage_scores(fn, page, nulls, seed):
    """fn over every family: {family: [scores]}, plus LP2's score."""
    out = {}
    for name, gen in FAMILIES.items():
        rng = np.random.default_rng([seed, _fam_seed(name)])
        out[name] = [fn(gen(rng, page), page) for _ in range(nulls)]
    return out


def evaluate(name, claim, direction, by_family, plant_scores, lp2, fluke_scores, fpr):
    cal = [direction * s for s in by_family[CALIB]]
    t = H.threshold(cal, fpr)
    sizes = {f: sum(1 for s in by_family[f] if direction * s > t) / len(by_family[f]) for f in by_family}
    pooled = [direction * s for fs in by_family.values() for s in fs]
    lp2d = direction * lp2
    pw = (sum(1 for s in plant_scores if direction * s > t) / len(plant_scores)) if plant_scores else float("nan")
    p_emp = (1 + sum(1 for s in pooled if s >= lp2d)) / (1 + len(pooled))
    fmax = max((direction * s for s in fluke_scores), default=None)
    s1 = sizes[CALIB] <= fpr
    # Slack of 2x on the other six families: the threshold is calibrated on ONE family, so with seven of
    # them some size lands above fpr by chance alone. Without the slack this gate would reject statistics
    # for the multiplicity of its own null panel.
    s2 = all(v <= 2 * fpr for f, v in sizes.items() if f != CALIB)
    s3 = (not np.isnan(pw)) and pw >= POWER_PASS
    s4 = lp2d > t and p_emp <= 1.0 / (1 + len(pooled))
    s5 = fmax is not None and lp2d > fmax
    others = [v for f, v in sizes.items() if f != CALIB]
    return {"name": name, "claim": claim, "threshold": t, "sizes": sizes, "calib_size": sizes[CALIB],
            "max_size": max(others) if others else 0.0,
            "power": pw, "lp2": lp2d, "p_emp": p_emp, "fluke_max": fmax,
            "stages": {"1 threshold": s1, "2 cross-family size": s2, "3 power vs own plant": s3,
                       "4 LP2 flagged": s4, "5 survives T7 nulls": s5},
            "passed": all((s1, s2, s3, s4, s5))}


def report(r):
    st = r["stages"]
    marks = "".join("Y" if st[k] else "." for k in sorted(st))
    print(f"  {r['name'][:38]:38s} {r['calib_size']:>6.3f} {r['max_size']:>7.3f} {r['power']:>7.3f} {r['lp2']:>10.3f} "
          f"{r['p_emp']:>8.4f} {('-' if r['fluke_max'] is None else f'{r_fmt(r)}'):>10s}  {marks}  "
          f"{'PASS' if r['passed'] else 'fail'}")


def r_fmt(r):
    return f"{r['fluke_max']:.3f}"


def header():
    print(f"\n  {'statistic':38s} {'maxsize':>7s} {'power':>7s} {'LP2':>10s} {'p':>8s} {'T7null':>10s}  "
          f"12345  verdict")


# ------------------------------------------------------------------ reference statistics (--self-test)
def _arr(x):
    return np.asarray(x, dtype=np.int64)


def ref_doublets(x, page):
    """The doublet count. p0 was fitted to it, so LP2 is inside by construction: must fail stage 4."""
    x = _arr(x)
    return float(np.sum(x[1:] == x[:-1]))


def ref_t7(x, page):
    """The known anomaly. Clears stages 1-4 and must die on stage 5: that is what stage 5 is for."""
    return C5.stats(_arr(x), _arr(page))["T7_gap_ac1"]


def ref_random(x, page):
    return float(np.random.default_rng(zlib.crc32(bytes(int(v) for v in x[:40])) & 0xFFFFFFFF).normal())


def ref_lag2(x, page):
    """Plant control: the lag-2 equal count, with a plant that inflates exactly that. Must clear 1-3."""
    x = _arr(x)
    return float(np.sum(x[2:] == x[:-2]))


def plant_lag2(seed, page):
    """A stream from the admitted law with a lag-2 echo injected: the deviation ref_lag2 claims to see."""
    rng = np.random.default_rng([int(seed), 5])
    x = np.asarray(null_coin(rng, page)).copy()
    hit = rng.random(len(x)) < 0.02
    hit[:2] = False
    x[hit] = x[np.flatnonzero(hit) - 2]
    return x


def plant_sessions(seed, page, n_blocks=4, contrast=6.0):
    """A stream whose doublet rate is piecewise constant over a few hidden sessions (C5b's MECHANISM shape).

    Offered as a worked example of a `plant`, not used by the self-test: a piecewise rate turns out NOT to
    produce T7 reliably at any contrast (raising it past about 6 distorts the doublet count long before it
    lifts the gap autocorrelation), which is the same fact Round 48 / M1 reports when it finds no admitted
    mechanism reaching T7 >= 0.380 in more than 0.5 % of replicates. T7's own plant therefore has to be a
    stream rejection-sampled to carry T7, which is what the self-test uses.
    """
    rng = np.random.default_rng([int(seed), 7])
    n = len(page)
    bounds, r = C5B.session_rates(rng, n, n_blocks=n_blocks, contrast=contrast)
    p0 = np.empty(n)
    for b in range(len(r)):
        p0[bounds[b]:bounds[b + 1]] = r[b] / N
    return C5B.increments(rng, p0)


def plant_nofilter(seed, page):
    """Uniform runes with no filter at all: a gross deviation, so a statistic with no power against THIS
    has no power against anything."""
    return np.random.default_rng([int(seed), 6]).integers(0, N, len(page))


# ------------------------------------------------------------------ main
def run_submission(path, page, nulls, flukes, fpr, seed, timeout):
    import _sandbox
    pg = [int(v) for v in page]
    with _sandbox.Sandbox(path, "statistic", "float", attrs=("NAME", "CLAIM", "DIRECTION"),
                          timeout=timeout) as sb:
        name = sb.attrs.get("NAME", os.path.basename(path))
        claim = sb.attrs.get("CLAIM", "")
        direction = float(sb.attrs.get("DIRECTION", 1) or 1)
        by_family, args, index = {}, [], []
        for fam, gen in FAMILIES.items():
            rng = np.random.default_rng([seed, _fam_seed(fam)])
            for _ in range(nulls):
                args.append(([int(v) for v in np.asarray(gen(rng, page))], pg))
                index.append(fam)
        x_real, _ = C.unsolved_stream()
        args.append(([int(v) for v in x_real], pg))
        index.append("LP2")
        for x, truth, s in flukes:
            args.append(([int(v) for v in x], pg))
            index.append("FLUKE")
        outs = sb.map(args, on_error=lambda i, e: 0.0)
    for fam, v in zip(index, outs):
        by_family.setdefault(fam, []).append(v)
    lp2 = by_family.pop("LP2")[0]
    fl = by_family.pop("FLUKE", [])
    with _sandbox.Sandbox(path, "plant", "list", timeout=timeout) as sb:
        try:
            plants = [sb.call(int(1000 + i), pg) for i in range(nulls // 4 or 1)]
        except Exception as e:  # noqa: BLE001
            print(f"    plant() failed ({e}); stage 3 cannot pass without it")
            plants = []
    ps = []
    if plants:
        with _sandbox.Sandbox(path, "statistic", "float", timeout=timeout) as sb:
            ps = sb.map([([int(v) for v in p], pg) for p in plants], on_error=lambda i, e: 0.0)
    return evaluate(f"{name} [{os.path.basename(path)}]", claim, direction, by_family, ps, lp2, fl, fpr)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("submission", nargs="?", help=".py defining statistic(x, page) and plant(seed, page)")
    ap.add_argument("--battery", nargs="*", default=None, help="score several statistics (the bound direction)")
    ap.add_argument("--nulls", type=int, default=250, help="draws per null family (scored run: 1000)")
    ap.add_argument("--flukes", type=int, default=20, help="T7-carrying nulls for stage 5 (scored run: 100)")
    ap.add_argument("--fpr", type=float, default=0.01)
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--timeout", type=float, default=300.0)
    ap.add_argument("--self-test", action="store_true", help="the gate's calibration: what must fail, and why")
    ap.add_argument("--json", help="write the result table here")
    a = ap.parse_args()

    seed = H.resolve_seed(a.seed)
    x_real, page = C.unsolved_stream()
    H.banner("C18 null audit", seed,
             f"{a.nulls}/family x {len(FAMILIES)} families  flukes={a.flukes}  FPR<={a.fpr}")
    print("\nvalidating the null families against round48/M1 census.json ...")
    for name, mean, ref, ok in validate_families(page):
        print(f"  {name:38s} mean doublets {mean:7.1f}" +
              (f"   M1 recorded {ref:7.1f}  {'ok' if ok else 'MISMATCH'}" if ref is not None else "   (not in M1)"))
        if not ok:
            print("\nNULL FAMILY MISMATCH: this checker's generator disagrees with the committed census. "
                  "Fix the generator before any verdict here means anything.")
            sys.exit(1)

    print(f"\nbuilding {a.flukes} T7-carrying nulls for stage 5 (rejection sampling, this is the slow part) ...",
          flush=True)
    flukes = C5B.make_streams("chance", a.flukes, seed, page)

    rows = []
    if a.self_test or (not a.submission and not a.battery):
        header()
        print(f"building {min(20, a.flukes)} further T7-carrying streams as T7's own plant ...", flush=True)
        t7_plants = [s[0] for s in C5B.make_streams("chance", min(20, a.flukes), seed + 777, page, quiet=True)]
        specs = (("doublet count", ref_doublets, plant_nofilter, "4 LP2 flagged", False),
                 ("T7 (the known anomaly)", ref_t7, t7_plants, "5 survives T7 nulls", False),
                 ("a random statistic", ref_random, plant_nofilter, "3 power vs own plant", False),
                 ("lag-2 equal count (plant control)", ref_lag2, plant_lag2, None, True))
        for name, fn, pl, must_fail_at, want_123 in specs:
            by_family = stage_scores(fn, page, a.nulls, seed)
            if isinstance(pl, list):
                ps = [fn(x, page) for x in pl]
            else:
                ps = [fn(pl(1000 + i, page), page) for i in range(max(1, min(25, a.nulls // 4)))]
            fl = [fn(s[0], page) for s in flukes]
            r = evaluate(name, "", 1, by_family, ps, fn(x_real, page), fl, a.fpr)
            rows.append(r)
            report(r)
            if must_fail_at and r["stages"][must_fail_at]:
                print(f"\nSELF-TEST FAIL: '{name}' was supposed to die at stage '{must_fail_at}' and did not.")
                sys.exit(1)
            if want_123 and not all(r["stages"][k] for k in ("1 threshold", "2 cross-family size",
                                                             "3 power vs own plant")):
                print(f"\nSELF-TEST FAIL: the plant control did not clear stages 1-3 "
                      f"({r['stages']}). Stages 1-3 must be passable or the gate is unfair.")
                sys.exit(1)
        print("\n  stage key: 1 threshold  2 cross-family size  3 power vs own plant  4 LP2 flagged  "
              "5 survives T7 nulls")
        print("\nSELF-TEST PASS: the doublet count cannot flag LP2, T7 flags it and then dies on the T7 nulls, "
              "noise has no power, and a real statistic with a real plant clears stages 1-3.")
        if a.json:
            json.dump(rows, open(a.json, "w"), indent=1, default=float)
        sys.exit(0)

    header()
    for path in ([a.submission] if a.submission else []) + list(a.battery or []):
        rows.append(run_submission(path, page, a.nulls, flukes, a.fpr, seed, a.timeout))
        report(rows[-1])
    print("\n  stage key: 1 threshold  2 cross-family size  3 power vs own plant  4 LP2 flagged  "
          "5 survives T7 nulls")
    if a.json:
        json.dump(rows, open(a.json, "w"), indent=1, default=float)

    crossed = [r for r in rows if r["passed"]]
    powered = [r for r in rows if all(r["stages"][k] for k in ("1 threshold", "2 cross-family size",
                                                               "3 power vs own plant"))]
    done = bool(crossed) and a.nulls >= 1000 and a.flukes >= 100
    if crossed and not done:
        print("\nLooks good: re-run with --nulls 1000 --flukes 100 before you submit.")
    if not crossed and len(powered) >= 20:
        print(f"\n{len(powered)} statistics cleared stages 1-3 and none flagged LP2. With a pre-registration "
              f"that is the BOUND direction of C18 and a ledger row: submit it.")
    elif not crossed:
        print(f"\nnot yet: {len(powered)} of {len(rows)} statistics are size-controlled and powered "
              f"(a bound needs 20).")
    print("\nFINISH LINE MET, pending code review and the human oracle" if done else "")
    sys.exit(0 if done else 1)


if __name__ == "__main__":
    main()
