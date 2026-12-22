"""Part 2: M3L re-adjudication of high-prior key families at LP2 structural starts (PREREG.md).

    python adj.py calib            -> calib.json   (D1 null mu/sd per L and register; no real keys)
    python adj.py null             -> out/null_F1.json (+ .npy z arrays)  matched random-key null on the F1 grid
    python adj.py bar              -> BAR.json     (exponential-tail family-wise bar; needs null + trial count)
    python adj.py real F1|F1la|F2|F3   -> out/real_<fam>.json  (refuses to run without BAR.json)
Resumable: each (family-unit) is appended to the json; finished units are skipped on restart.
"""
import gzip
import hashlib
import json
import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import m3l as M  # noqa: E402

sys.path.insert(0, os.path.join(M.LP, "analysis", "round49", "T1-orderfree"))
OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)

L = 240
W = int(os.environ.get("D1_W", "8"))
LAM = float(os.environ.get("D1_LAM", "0.0"))
ABORT_AT = 40
MMAX = 3
S = M.lp2()
CT = S["ct"]
NCT = len(CT)
HZB, HZC = M.hazard(S["lens"])
LMS = {"en": M.lm("en", True), "la": M.lm("latin", True)}
RMAPS = {"id": M.IDENT, "atbash": M.ATBASH}
STREAM_N = 16800


def starts():
    st = sorted(set(S["page_starts"]) | set(S["sect_starts"]) | set(S["para_starts"]))
    return [s for s in st if s + L <= NCT]


def f1_offsets(st):
    a = set(range(256)) | set(range(st, int(math.ceil(1.08 * st)) + 256))
    return np.array(sorted(o for o in a if o + 5 * L < STREAM_N), dtype=np.int64)


def calib(n=20000):
    rng = np.random.default_rng(51001)
    out = {}
    for reg in ("en", "la"):
        for LL in (24, 48, 96, 240, 480, 960):
            v = []
            for _ in range((n if LL <= 240 else n // 4) // 100):
                st = int(rng.integers(0, NCT - LL))
                c = np.ascontiguousarray(CT[st:st + LL])
                keys = rng.integers(0, 29, (100, 5 * LL))
                o = np.zeros(100); ab = np.zeros(100, np.int64)
                M.sweep_keys(c, keys, 0, -1, LL, W, LMS[reg], M.IDENT, HZB, HZC, LAM, 1, MMAX, 0, -1e18, o, ab)
                v.append(o)
            v = np.concatenate(v)
            out[f"{reg}_{LL}"] = [float(v.mean()), float(v.std())]
            print("calib", reg, LL, out[f"{reg}_{LL}"], flush=True)
    out["W"] = W; out["lam_h"] = LAM
    json.dump(out, open(os.path.join(HERE, "calib.json"), "w"), indent=1)


def CAL():
    return json.load(open(os.path.join(HERE, "calib.json")))


CKPT = ((24, 1.0), (48, 2.0), (96, 3.0))   # (runes, min z): abort below these random-key z at 24/48/96 runes


def abort_thr(reg):
    c = CAL()
    at = np.array([a for a, _ in CKPT], np.int64)
    th = np.array([c[f"{reg}_{a}"][0] + zz * c[f"{reg}_{a}"][1] for a, zz in CKPT])
    return at, th


def zof(v, reg, LL=L):
    mu, sd = CAL()[f"{reg}_{LL}"]
    return (v - mu) / sd


# ------------------------------------------------------------------ families
def numeric():
    import t1lib as T1
    base = T1.numeric_streams(STREAM_N)
    out = {}
    for k, v in base.items():
        out[k] = v
        out[k + "_m1"] = (v - 1) % 29
    return out


def words():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "t1_run_sweep", os.path.join(M.LP, "analysis", "round49", "T1-orderfree", "run_sweep.py"))
    RS = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(RS)
    gp = RS.word_families()
    out = {}
    for name, key in gp.items():
        w = name[5:]
        per = len(RS.gp_word_key(w))
        out["gp_" + w] = (key[:STREAM_N] if len(key) >= STREAM_N else np.tile(key[:per], STREAM_N // per + 1)[:STREAM_N], per)
        lw = np.array([M.LET[ch] for ch in w if ch in M.LET], dtype=np.int64)
        out["lw_" + w] = (np.tile(lw, STREAM_N // len(lw) + 1)[:STREAM_N], len(lw))
    for c in range(29):
        out["const_%d" % c] = (np.full(STREAM_N, c, np.int64), 1)
    return out


def run_unit(key, st, offs, reg, rmaps, signs=(-1, 1)):
    c = np.ascontiguousarray(CT[st:st + L])
    res = []
    zs = []
    thr = abort_thr(reg)
    for rm in rmaps:
        for s in signs:
            v = np.zeros(len(offs)); ab = np.zeros(len(offs), np.int64)
            M.sweep_offsets2(c, key, offs, s, L, W, LMS[reg], RMAPS[rm], HZB, HZC, LAM, 1, MMAX, thr[0], thr[1], v, ab)
            z = zof(v, reg)
            z[ab == 1] = -99.0
            k = int(np.argmax(z))
            res.append(dict(rmap=rm, s=s, best_z=round(float(z[k]), 4), best_off=int(offs[k]), n=int(len(offs)),
                            n_abort=int(ab.sum())))
            zs.append(z.astype(np.float16))
    return res, np.concatenate(zs)


def load(path):
    if os.path.exists(path):
        return json.load(open(path))
    return dict(units={}, hist_bins=np.linspace(-10, 20, 301).tolist())


def save(path, d):
    tmp = path + ".tmp"
    json.dump(d, open(tmp, "w"))
    os.replace(tmp, path)


def sweep_family(tag, fams, reg, rmaps, offs_fn, real):
    path = os.path.join(OUT, f"{'real' if real else 'null'}_{tag}.json")
    d = load(path)
    bins = np.array(d["hist_bins"])
    bar = json.load(open(os.path.join(HERE, "BAR.json")))["bar"] if real else None
    t0 = time.time()
    sts = starts()
    for name, (key, per) in fams.items():
        if name in d["units"]:
            continue
        key = np.ascontiguousarray(np.asarray(key, np.int64) % 29)
        rows = []
        h = np.zeros(len(bins) - 1, np.int64)
        allz = []
        for st in sts:
            offs = offs_fn(st, per)
            r, z = run_unit(key, st, offs, reg, rmaps)
            for x in r:
                x["start"] = st
            rows += r
            h += np.histogram(z.astype(np.float64), bins)[0]
            allz.append(z)
        z = np.concatenate(allz)
        best = max(rows, key=lambda x: x["best_z"])
        d["units"][name] = dict(n_trials=int(sum(x["n"] for x in rows)), best=best, rows=rows, hist=h.tolist(),
                                n_ge5=int((z > 5).sum()))
        np.save(os.path.join(OUT, f"z_{'real' if real else 'null'}_{tag}_{name}.npy"), z)
        save(path, d)
        flag = " CROSSER" if (bar is not None and best["best_z"] > bar) else ""
        print(tag, name, "trials", d["units"][name]["n_trials"], "best", best["best_z"], best["start"], best["s"],
              best["rmap"], best["best_off"], round(time.time() - t0), "s" + flag, flush=True)


def hash_family(real):
    import hashphrase as HP
    path = os.path.join(OUT, "real_F3.json")
    d = load(path)
    bins = np.array(d["hist_bins"])
    P = HP.phrases()
    sts = sorted(set([0] + [s for s in S["sect_starts"] if s + L <= NCT]))
    thr = abort_thr("en")
    t0 = time.time()
    for hname in ("md5", "sha1", "sha256", "sha512"):
        raw = None
        for red in ("mod", "scale"):
            cell = f"{hname}_chain_{red}"
            if cell in d["units"]:
                continue
            if raw is None:
                raw = [HP.expand(p.encode("utf-8"), hname, "chain") for p in P]
            K = np.ascontiguousarray(np.stack([HP.reduce(b, red)[:HP.NB] for b in raw]))
            rows = []
            h = np.zeros(len(bins) - 1, np.int64)
            for st in sts:
                c = np.ascontiguousarray(CT[st:st + L])
                for s in (-1, 1):
                    v = np.zeros(len(K)); ab = np.zeros(len(K), np.int64)
                    M.sweep_keys2(c, K, 0, s, L, W, LMS["en"], M.IDENT, HZB, HZC, LAM, 1, MMAX, thr[0], thr[1], v, ab)
                    z = zof(v, "en"); z[ab == 1] = -99.0
                    h += np.histogram(z, bins)[0]
                    k = int(np.argmax(z))
                    rows.append(dict(start=st, s=s, best_z=round(float(z[k]), 4), phrase=P[k], n=len(K),
                                     n_abort=int(ab.sum())))
            best = max(rows, key=lambda x: x["best_z"])
            d["units"][cell] = dict(n_trials=int(sum(x["n"] for x in rows)), best=best, rows=rows, hist=h.tolist())
            save(path, d)
            print("F3", cell, "trials", d["units"][cell]["n_trials"], "best", best, round(time.time() - t0), "s",
                  flush=True)


def trial_counts():
    sts = starts()
    nf1 = sum(len(f1_offsets(st)) for st in sts)
    n_num = 34
    w = words()
    nf2 = sum(per for (_, per) in w.values()) * len(sts) * 2 * 2
    P = 14096
    nsect = len(sorted(set([0] + [s for s in S["sect_starts"] if s + L <= NCT])))
    nf3 = P * 8 * nsect * 2
    return dict(F1_en=nf1 * n_num * 2 * 2, F1_la=nf1 * n_num * 2, F2=nf2, F3=nf3, starts=len(sts),
                offsets_per_stream=nf1)


def pipeline_pc():
    """Positive control through the exact part-2 pipeline: splice planted M3L text (held-out EN, letter-wise) keyed by
    a family stream at a family offset into a copy of LP2 at a structural start; run_unit must return it on top."""
    global CT
    rng = np.random.default_rng(51003)
    num = numeric()
    wf = words()
    sts = starts()
    real_ct = CT.copy()
    out = []
    cases = [("phi_primes", num["phi_primes"], None), ("primes_m1", num["primes_m1"], None),
             ("gp_DIVINITY", wf["gp_DIVINITY"][0], wf["gp_DIVINITY"][1]),
             ("lw_FIRFUMFERENFE", wf["lw_FIRFUMFERENFE"][0], wf["lw_FIRFUMFERENFE"][1])]
    for name, key, per in cases:
        for rep in range(3):
            st = int(sts[rng.integers(len(sts))])
            offs = f1_offsets(st) if per is None else np.arange(per, dtype=np.int64)
            o = int(offs[rng.integers(len(offs))])
            s = int(rng.choice([-1, 1]))
            rm = ["id", "atbash"][rep % 2]
            w = M.plant_words(M.heldout_words("en", M.EN[rng.integers(4)]), L, rng)
            pt = [list(RMAPS[rm][np.array(x)]) for x in w]   # atbash plant: plaintext stored atbash'd
            c, _ = M.encrypt_m3l(pt, np.asarray(key, np.int64) % 29, s, j0=o)
            CT = real_ct.copy()
            CT[st:st + L] = c[:L]
            r, _ = run_unit(np.ascontiguousarray(np.asarray(key, np.int64) % 29), st, offs, "en", ("id", "atbash"))
            best = max(r, key=lambda x: x["best_z"])
            ok = best["best_off"] == o and best["s"] == s and best["rmap"] == rm
            out.append(dict(family=name, start=st, off=o, s=s, rmap=rm, best=best, recovered=bool(ok)))
            print("PC", name, st, o, s, rm, "->", best["best_z"], best["best_off"], best["s"], best["rmap"], ok,
                  flush=True)
    CT = real_ct
    json.dump(dict(cases=out, recovered=sum(x["recovered"] for x in out), n=len(out)),
              open(os.path.join(HERE, "pipeline_pc.json"), "w"), indent=1)


def main():
    what = sys.argv[1]
    if what == "pc":
        pipeline_pc()
    if what == "calib":
        calib()
    elif what == "counts":
        print(json.dumps(trial_counts(), indent=1))
    elif what == "null":
        rng = np.random.default_rng(51002)
        fams = {f"rand{i:02d}": (rng.integers(0, 29, STREAM_N), None) for i in range(34)}
        sweep_family("F1", fams, "en", ("id", "atbash"), lambda st, per: f1_offsets(st), real=False)
    elif what == "bar":
        d = load(os.path.join(OUT, "null_F1.json"))
        z = np.concatenate([np.load(os.path.join(OUT, f"z_null_F1_{k}.npy")).astype(np.float64) for k in d["units"]])
        z = z[z > -50]
        n_all = sum(u["n_trials"] for u in d["units"].values())
        # tail fit on the top 0.1 % of ALL null trials (aborted ones count as below; survivors carry full z240)
        zs = np.sort(z)[::-1]
        kq = min(int(0.001 * n_all), len(zs) // 2)   # Addendum B: survivors < 0.1 %
        t99 = float(zs[kq])
        top = zs[:kq]
        beta = float((top - t99).mean())
        tc = trial_counts()
        T = tc["F1_en"] + tc["F1_la"] + tc["F2"] + tc["F3"]
        q = kq / n_all
        bar = t99 + beta * math.log(q * T / 0.05)
        # empirical check: predicted null max at the null's own trial count
        pred_med_max = t99 + beta * math.log(q * n_all / math.log(2))
        out = dict(bar=bar, t99=t99, beta=beta, T_total=T, trial_counts=tc, null_trials=n_all,
                   null_max=float(z.max()), predicted_null_median_max=pred_med_max, W=W, lam_h=LAM, L=L,
                   checkpoints=CKPT, tail_q=q, n_survivors=int(len(z)), date="2026-12-21")
        json.dump(out, open(os.path.join(HERE, "BAR.json"), "w"), indent=1)
        print(json.dumps(out, indent=1))
    elif what == "real":
        if not os.path.exists(os.path.join(HERE, "BAR.json")):
            sys.exit("BAR.json missing: run null + bar first")
        fam = sys.argv[2]
        if fam == "F1":
            sweep_family("F1", {k: (v, None) for k, v in numeric().items()}, "en", ("id", "atbash"),
                         lambda st, per: f1_offsets(st), real=True)
        elif fam == "F1la":
            sweep_family("F1la", {k: (v, None) for k, v in numeric().items()}, "la", ("id",),
                         lambda st, per: f1_offsets(st), real=True)
        elif fam == "F2":
            sweep_family("F2", words(), "en", ("id", "atbash"),
                         lambda st, per: np.arange(per, dtype=np.int64), real=True)
        elif fam == "F3":
            hash_family(True)


if __name__ == "__main__":
    main()
