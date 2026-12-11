"""C5b checker: build a gate that tells a T7 MECHANISM from T7 BY CHANCE (CHALLENGES.md, C5b).

    python challenges/c5b_t7_gate.py --self-test              # the gate's own calibration
    python challenges/c5b_t7_gate.py my_stat.py --streams 200 --seed <maintainer seed>

C5 asked for a generator that reproduces the T7 doublet-gap anomaly, and Carcey broke its finish line
(issue #19): a tuned four-parameter mechanism meets the gate on 17 of 20 streams where the anomaly is pure
chance. The lesson was not "T7 is chance" — it is that *the doublet positions at n = 86 may not carry enough
information to tell a mechanism from chance at all*. C5b asks for the instrument that would settle it, and it
is deliberately inverted: you are not asked to explain T7, you are asked to build the detector, and the
checker sets your threshold for you so you cannot pick it after seeing the answer.

Two classes of 12,956-rune stream, both drawn from the law Round 48 / M1 admits (uniform runes under an
anti-repeat filter), and both REJECTION-SAMPLED so that each one carries the anomaly:

  CHANCE      one constant filter rate, accepted only when T7 lands in [0.380, 0.46] by luck
  MECHANISM   the rate changes at N_BLOCKS-1 hidden change-points (sessions / a state reset), accepted on
              the same rule

T7 is matched into a BAND and not merely floored, because with a floor alone the mechanism class piles up
well above 0.380 while the chance class sits just over it, and T7 itself then separates them at power 0.70 -
which would hand the struck C5 gate back under a new name. Both classes are additionally matched on doublet
count (62 <= n_sites <= 110, the coin model's central 99 %),
so neither T7 nor the doublet count carries information about which class a stream came from. That is the
whole point: your statistic has to find the mechanism's other fingerprint, or show there isn't one.

Your file defines   statistic(x, page) -> float        higher = more mechanism-like
                    DIRECTION = +1                     (or -1 if lower means more mechanism-like)
                    NAME = "what you are measuring"

x is a list of 12,956 rune indices (0-28); page is the segment index (0-54) of each position, in case your
statistic works per page or per session. It may not read the real LP2 stream or its doublet positions: it runs
in an isolated child process (challenges/_sandbox.py) and is given only (x, page).

The checker calibrates your threshold on the CHANCE class at a 5 % false-win rate and then measures power on
the MECHANISM class.

  Finish line:  false-win rate <= 0.05 AND power >= 0.80, at --streams 200 per class, on a seed we choose.

The other direction is also a result. A pre-registered battery of >= 10 statistics, every one of them shown to
have power against a planted deviation of its own claimed shape, none of which reaches 0.80 here, is a BOUND:
it says the doublet positions cannot separate mechanism from chance at this sample size, which is a ledger row
and retires the question instead of leaving it open forever. Run a battery with --battery a.py b.py c.py ...

Calibration (`--self-test`, and why this gate is not passable by accident):

    T7 itself                     must FAIL   both classes were selected on it; this is the C5 failure, exactly
    a random statistic            must FAIL   power = size
    the free change-point scan    reported     an honest attempt; this is roughly the bar you have to beat
    change-point LR, GIVEN the
      planted boundaries          must PASS    the plant control: the mechanism IS detectable once you know
                                               where it is, so a 0.80 failure is about the statistic and not
                                               about a broken plant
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

sys.path.insert(0, os.path.join(C.LP, "analysis", "round44", "W2-B3-doublet-sites"))
import b3lib as B  # noqa: E402

T7_REAL = 0.380                 # the real stream's lag-1 gap autocorrelation (round44 W2-B3)
T7_HI = 0.46                    # upper edge of the band BOTH classes are sampled into (see admitted())
SITES_LO, SITES_HI = 62, 110    # the coin model's central 99 % for doublet count (round48/M1 Arm A)
BASE = 86 / 447                 # D-01's fitted keep_repeat
FPR = 0.05
POWER_PASS = 0.80
# Hidden sessions and rate contrast in the MECHANISM class. Chosen by measurement, not taste. At this
# setting, over 40 streams per class at seed 4242:
#   T7 itself                             0.00   the struck C5 gate is not handed back under a new name
#   free change-point scan (3 cuts)       0.47   the published state of the art; there is real room above it
#   plug-in LR given the true boundaries  0.90   the plant control: the finish line is reachable
#   Neyman-Pearson detector given the
#     true boundaries AND rates           1.00   the information ceiling for this alternative
# Raising CONTRAST makes the free scan trivial (0.78 at 2.0, 1.00 at 3.5); lowering it drops the ceiling
# itself below the bar (at 1.5 the plug-in control reaches only 0.38, which would make the gate unfair).
N_BLOCKS = 16
CONTRAST = 1.8


# ------------------------------------------------------------------ the two stream classes
def session_rates(rng, n, n_blocks=None, contrast=None):
    """Piecewise-constant filter rate: n_blocks hidden sessions, alternating slow/fast, length-weighted
    mean rate exactly BASE (so the expected doublet count is LP2's whatever the contrast).

    n_blocks / contrast default to the module globals, read at CALL time so a sweep can set them.
    """
    n_blocks = N_BLOCKS if n_blocks is None else n_blocks
    contrast = CONTRAST if contrast is None else contrast
    cuts = np.sort(rng.choice(np.arange(n // 10, n - n // 10), size=n_blocks - 1, replace=False))
    bounds = np.concatenate(([0], cuts, [n]))
    lens = np.diff(bounds).astype(float)
    r = np.array([1.0 / contrast if i % 2 == 0 else contrast for i in range(n_blocks)])
    if rng.random() < 0.5:
        r = r[::-1]
    r = r * (BASE * lens.sum() / (r * lens).sum())       # renormalise to mean BASE
    r = np.clip(r, 1e-4, 0.999)
    return bounds, r


def increments(rng, p0_per_pos):
    """The admitted law, in the form Round 48 / M1's addendum proves it takes on the printed runes:
    independent increments, zero with probability p0 and otherwise uniform on the 28 non-zero values.

    This is `c5_t7_mechanism.flat_filter` written as the process it is - a doublet appears exactly when the
    increment is zero, at rate keep_repeat / 29 - and it runs about thirty times faster because nothing is
    sequential. The speed is not cosmetic: rejection-sampling the chance class costs about 2,500 draws per
    accepted stream, so the scored run draws half a million of them. `--check-law` asserts the two agree.
    """
    n = len(p0_per_pos)
    u = rng.integers(1, C.N, n)
    u[rng.random(n) < p0_per_pos] = 0
    u[0] = rng.integers(0, C.N)
    return np.cumsum(u) % C.N


def chance_filter(rng, page, want_truth=False):
    """CHANCE: one constant doublet rate for the whole stream."""
    x = increments(rng, np.full(len(page), BASE / C.N))
    return (x, None) if want_truth else x


def mechanism_filter(rng, page, want_truth=False):
    """MECHANISM: the same law with a hidden session structure - the doublet rate is piecewise constant,
    changing at N_BLOCKS-1 unobserved change-points, with the length-weighted mean rate still LP2's."""
    n = len(page)
    bounds, r = session_rates(rng, n)
    p0 = np.empty(n)
    for b in range(len(r)):
        p0[bounds[b]:bounds[b + 1]] = r[b] / C.N
    x = increments(rng, p0)
    return (x, (bounds, r)) if want_truth else x


CLASSES = {"chance": chance_filter, "mechanism": mechanism_filter}


def fast_admit(x):
    """Doublet count and T7 only, without the full battery: the rejection sampler's inner loop."""
    eq = x[1:] == x[:-1]
    pos = np.flatnonzero(eq) + 1
    if len(pos) < 5:
        return 0, 0.0
    g = np.diff(pos).astype(float)
    a, b = g[:-1], g[1:]
    if len(a) < 3 or a.std() == 0 or b.std() == 0:
        return len(pos), 0.0
    return len(pos), float(np.corrcoef(a, b)[0, 1])


def admitted(x, page):
    """Accept a draw into either class: it must carry the anomaly and look like LP2 in doublet count.

    T7 is matched into a BAND, not just a floor. With a floor alone the mechanism class piles up well above
    0.380 while the chance class sits just over it, and T7 itself then separates the classes at power 0.70 -
    which would hand a contributor the C5 gate back under a new name. Inside the band T7 carries almost
    nothing (measured: power 0.25 at the band's edges, --self-test prints it).
    """
    s = C5.stats(x, page)
    return (T7_REAL <= s["T7_gap_ac1"] <= T7_HI and SITES_LO <= s["n_sites"] <= SITES_HI), s


def make_streams(kind, k, seed, page, quiet=False):
    """k streams of `kind` ("chance"|"mechanism"), each rejection-sampled until it carries the anomaly.

    Deterministic in (seed, kind, index): sub-seed 0, 1, 2, ... until one is accepted, so any stream here
    is reproducible from the master seed alone and no cache is needed.
    """
    gen, out, tries = CLASSES[kind], [], 0
    for i in range(k):
        j = 0
        while True:
            rng = np.random.default_rng([seed, 0 if kind == "chance" else 1, i, j])
            x, truth = gen(rng, page, want_truth=True)
            tries += 1
            j += 1
            sites, r1 = fast_admit(x)                      # cheap screen before the full battery
            if T7_REAL <= r1 <= T7_HI and SITES_LO <= sites <= SITES_HI:
                ok, s = admitted(x, page)
                if ok:
                    out.append((x, truth, s))
                    break
            if j > 200000:
                raise RuntimeError(f"{kind}: no stream carried the anomaly in 200,000 draws")
        if not quiet and (i + 1) % 25 == 0:
            print(f"    {kind}: {i + 1}/{k} ({tries} draws)", flush=True)
    if not quiet:
        print(f"    {kind}: {k} streams from {tries} draws (acceptance {k / tries:.4f})", flush=True)
    return out


# ------------------------------------------------------------------ scoring
def check_law(page, reps=300, seed=17):
    """Assert the vectorised increment form is the same process as the repo's own flat_filter.

    Compares the whole R44 W2-B3 battery, not just the doublet count: if any statistic's means differ by
    more than a quarter of the flat filter's own spread, the speed-up changed the law and every verdict
    from this checker would be against the wrong null.
    """
    rngA, rngB = np.random.default_rng(seed), np.random.default_rng(seed + 1)
    A = [C5.stats(increments(rngA, np.full(len(page), BASE / C.N)), page) for _ in range(reps)]
    B = [C5.stats(C5.flat_filter(rngB, page, BASE), page) for _ in range(reps)]
    rows, ok = [], True
    for k, lab in C5.STATS:
        a, b = np.array([s[k] for s in A]), np.array([s[k] for s in B])
        sd = float(b.std()) or 1.0
        d = abs(float(a.mean() - b.mean())) / sd
        rows.append((lab, float(a.mean()), float(b.mean()), d))
        ok &= d <= 0.25
    return ok, rows


def evaluate(name, direction, chance_scores, mech_scores):
    c = [direction * s for s in chance_scores]
    m = [direction * s for s in mech_scores]
    t = H.threshold(c, FPR)
    size = sum(1 for s in c if s > t) / len(c)
    pw = sum(1 for s in m if s > t) / len(m)
    return {"name": name, "threshold": t, "size": size, "power": pw, "wilson": H.wilson(
        int(round(pw * len(m))), len(m)), "passed": size <= FPR and pw >= POWER_PASS,
        "sep": (np.mean(m) - np.mean(c)) / (np.std(c) + 1e-12)}


def report(r, note=""):
    print(f"  {r['name'][:46]:46s} {r['size']:>8.3f} {r['power']:>8.3f} {str(r['wilson']):>14s} "
          f"{r['sep']:>8.2f}   {'PASS' if r['passed'] else 'fail'}{'  ' + note if note else ''}")


def header():
    print(f"\n  {'statistic':46s} {'size':>8s} {'power':>8s} {'Wilson 95%':>14s} {'sep sd':>8s}   verdict")


# ------------------------------------------------------------------ reference statistics (--self-test)
def gaps(x):
    s = B.sites(np.asarray(x, dtype=np.int64))
    return np.diff(np.asarray(s, dtype=float)) if len(s) > 2 else np.array([0.0, 0.0])


def ref_t7(x, page):
    """The quantity C5's gate was built on. Both classes were selected on it, so it cannot separate them."""
    return C5.stats(np.asarray(x, dtype=np.int64), np.asarray(page, dtype=np.int64))["T7_gap_ac1"]


def ref_random(x, page):
    """No information: power must come out at the size."""
    return float(np.random.default_rng(zlib.crc32(bytes(int(v) % 256 for v in x[:40])) & 0xFFFFFFFF).normal())


def _pois_lr(sites, n, bounds):
    """Log-likelihood ratio for a piecewise-constant doublet rate on `bounds` against one constant rate."""
    sites = np.asarray(sites, dtype=float)
    tot = len(sites)
    if tot == 0:
        return 0.0
    lam0 = tot / n
    ll1 = 0.0
    for a, b in zip(bounds[:-1], bounds[1:]):
        w = b - a
        k = float(np.sum((sites >= a) & (sites < b)))
        if w > 0 and k > 0:
            ll1 += k * np.log(k / w)
    return float(ll1 - tot * np.log(lam0))


def ref_changepoint_free(x, page):
    """An honest attempt a contributor might make: scan for the best 3 change-points and report the
    likelihood ratio for a piecewise rate. Not required to pass; this is roughly the bar to beat."""
    x = np.asarray(x, dtype=np.int64)
    n, sites = len(x), B.sites(x)
    grid = np.linspace(n // 10, n - n // 10, 24).astype(int)
    best = 0.0
    for i in range(len(grid)):
        for j in range(i + 1, len(grid)):
            for k in range(j + 1, len(grid)):
                best = max(best, _pois_lr(sites, n, [0, grid[i], grid[j], grid[k], n]))
    return best


def ref_oracle(x, page, truth, rng):
    """PLANT CONTROL, not a submission: the piecewise-rate likelihood ratio evaluated at the planted
    boundaries (and, for a chance stream, at boundaries drawn from the same prior)."""
    x = np.asarray(x, dtype=np.int64)
    bounds = truth[0] if truth is not None else session_rates(rng, len(x))[0]
    return _pois_lr(B.sites(x), len(x), list(bounds))


def ref_ceiling(x, page, truth, rng):
    """THE CEILING: the Neyman-Pearson detector for this planted alternative, handed the true boundaries
    AND the true rates. Nothing can beat it, so its power is the most any statistic could have here.

    For an inhomogeneous Bernoulli/Poisson doublet process the log-likelihood ratio against the constant-rate
    null reduces, once the rates are mean-matched, to a count of doublets weighted by the log of their own
    block's rate: doublets concentrated in the slow blocks are the whole signal. For a chance stream the
    boundaries and rates come from the same prior, which is what makes the comparison fair.
    """
    x = np.asarray(x, dtype=np.int64)
    bounds, r = truth if truth is not None else session_rates(rng, len(x))
    sites = np.asarray(B.sites(x), dtype=np.int64)
    if len(sites) == 0:
        return 0.0
    blk = np.clip(np.searchsorted(np.asarray(bounds[1:-1]), sites, side="right"), 0, len(r) - 1)
    lam = np.asarray(r, dtype=float)[blk] / C.N
    return float(np.sum(np.log(lam / (BASE / C.N))))


# ------------------------------------------------------------------ main
def run_submission(path, chance, mech, page, timeout):
    import _sandbox
    with _sandbox.Sandbox(path, "statistic", "float", attrs=("NAME", "DIRECTION"), timeout=timeout) as sb:
        name = sb.attrs.get("NAME", os.path.basename(path))
        direction = float(sb.attrs.get("DIRECTION", 1) or 1)
        pg = [int(v) for v in page]
        args = [([int(v) for v in s[0]], pg) for s in chance] + [([int(v) for v in s[0]], pg) for s in mech]
        outs = sb.map(args, on_error=lambda i, e: 0.0)
    return name, direction, outs[:len(chance)], outs[len(chance):]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("submission", nargs="?", help=".py defining statistic(x, page)")
    ap.add_argument("--battery", nargs="*", default=None, help="score several statistics (the bound direction)")
    ap.add_argument("--streams", type=int, default=20, help="streams per class (scored run: 200)")
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--timeout", type=float, default=300.0, help="wall-clock seconds per call")
    ap.add_argument("--self-test", action="store_true", help="the gate's calibration: what must fail, and why")
    ap.add_argument("--check-law", action="store_true",
                    help="assert the vectorised chance class is the same process as c5_t7_mechanism.flat_filter")
    ap.add_argument("--json", help="write the result table here")
    a = ap.parse_args()

    if a.check_law:
        x_real, page = C.unsolved_stream()
        ok, rows = check_law(page)
        print(f"{'statistic':28s} {'increment form':>15s} {'flat_filter':>13s} {'diff / sd':>11s}")
        for lab, am, bm, d in rows:
            print(f"{lab:28s} {am:15.3f} {bm:13.3f} {d:11.3f}{'' if d <= 0.25 else '  <- differs'}")
        print("\nSAME LAW" if ok else "\nTHE LAWS DIFFER: the chance class is not flat_filter")
        sys.exit(0 if ok else 1)

    seed = H.resolve_seed(a.seed)
    x_real, page = C.unsolved_stream()
    real = C5.stats(x_real, page)
    H.banner("C5b T7 mechanism-vs-chance gate", seed,
             f"streams={a.streams}/class  FPR<={FPR}  power>={POWER_PASS}")
    print(f"\nreal LP2: T7 = {real['T7_gap_ac1']:.3f}, {int(real['n_sites'])} doublet sites")
    print(f"both classes are rejection-sampled into T7 in [{T7_REAL}, {T7_HI}] and "
          f"{SITES_LO} <= sites <= {SITES_HI}, so neither statistic can tell them apart")
    print(f"\nbuilding streams ({N_BLOCKS} hidden sessions, rate contrast {CONTRAST}x) ...", flush=True)
    chance = make_streams("chance", a.streams, seed, page)
    mech = make_streams("mechanism", a.streams, seed, page)
    print(f"    T7 median: chance {np.median([s[2]['T7_gap_ac1'] for s in chance]):.3f}, "
          f"mechanism {np.median([s[2]['T7_gap_ac1'] for s in mech]):.3f}   "
          f"sites median: {np.median([s[2]['n_sites'] for s in chance]):.0f} / "
          f"{np.median([s[2]['n_sites'] for s in mech]):.0f}")

    rows = []
    if a.self_test or (not a.submission and not a.battery):
        rng = np.random.default_rng([seed, 99])
        header()
        for name, fn, want in (("T7 itself (the struck C5 gate's quantity)", ref_t7, False),
                               ("a random statistic", ref_random, False),
                               ("free change-point scan (3 cuts, 24-pt grid)", ref_changepoint_free, None)):
            r = evaluate(name, 1, [fn(s[0], page) for s in chance], [fn(s[0], page) for s in mech])
            rows.append(r)
            report(r, "" if want is None else ("(must fail)" if not want else ""))
            if want is False and r["passed"]:
                print(f"\nSELF-TEST FAIL: '{name}' met the finish line; it must not be able to.")
                sys.exit(1)
        rng2 = np.random.default_rng([seed, 98])
        rc = evaluate("ceiling: Neyman-Pearson GIVEN boundaries + rates", 1,
                      [ref_ceiling(s[0], page, None, rng2) for s in chance],
                      [ref_ceiling(s[0], page, s[1], rng2) for s in mech])
        rows.append(rc)
        report(rc, "(the ceiling: no statistic can beat it)")
        r = evaluate("plant control: plug-in LR GIVEN the boundaries", 1,
                     [ref_oracle(s[0], page, None, rng) for s in chance],
                     [ref_oracle(s[0], page, s[1], rng) for s in mech])
        rows.append(r)
        report(r, "(must pass)")
        if not r["passed"]:
            print(f"\nSELF-TEST FAIL: the plant control got power {r['power']:.2f} at size {r['size']:.2f}. "
                  f"The planted mechanism is not detectable even when its boundaries are handed over, so the "
                  f"gate is unfair rather than hard. Raise CONTRAST or N_BLOCKS.")
            sys.exit(1)
        print(f"\nSELF-TEST PASS: T7 and noise cannot pass this gate, and the planted mechanism is "
              f"detectable when its change-points are known (power {r['power']:.2f} at size {r['size']:.2f}; "
              f"the Neyman-Pearson ceiling is {rc['power']:.2f}).")
        print("The free scan is the honest state of the art here. Your statistic has to get from there to "
              f"{POWER_PASS:.2f}, and the ceiling says that is possible.")
        if a.json:
            json.dump(rows, open(a.json, "w"), indent=1)
        sys.exit(0)

    header()
    for path in ([a.submission] if a.submission else []) + list(a.battery or []):
        name, direction, cs, ms = run_submission(path, chance, mech, page, a.timeout)
        r = evaluate(f"{name} [{os.path.basename(path)}]", direction, cs, ms)
        rows.append(r)
        report(r)
    best = max(rows, key=lambda r: r["power"])
    if a.json:
        json.dump(rows, open(a.json, "w"), indent=1)

    done = best["passed"] and a.streams >= 200
    if best["passed"] and a.streams < 200:
        print("\nLooks good: re-run with --streams 200 before you submit (the scored run uses 200).")
    elif not best["passed"] and len(rows) >= 10 and all(not r["passed"] for r in rows):
        print(f"\nNo statistic in a battery of {len(rows)} reached power {POWER_PASS} at size {FPR}. "
              f"With a pre-registration and a demonstrated plant per statistic, that is the BOUND direction "
              f"of C5b and a ledger row: submit it.")
    print("\nFINISH LINE MET, pending code review" if done else "\nnot yet")
    sys.exit(0 if done else 1)


if __name__ == "__main__":
    main()
