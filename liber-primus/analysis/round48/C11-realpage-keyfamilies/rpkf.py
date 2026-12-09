"""Real-page key-family search, redone with a powered null (PREREG.md). The #21 exploratory run, done properly.

Keys (as in original-runs/c11-realpage/search.py, unchanged):
  12 numeric streams x offsets 0-60 (no wrap) + p49-51 panel fwd/rev x 256 offsets (wrap) + 958 Cicada-authored
  keys x offset 0 (wrap) = 2,202 key jobs; values reduced mod 29 (V-DELETE) or mod 36 (V-SILENT); sign +/-.
Cipher: LP2's 8 section starts (unsolved segments 0, 3, 8, 15+9, 23, 27, 33+91, 40) of the repo's canonical stream,
  Atbash on/off; 240-rune windows.
Instrument: lane #26's (c11_rev2_scored.py; 11 register 4-grams trained on 70 % of held-out text; plants from the
  other 30 %; 5 surrogate streams for the null of the max).

python rpkf.py REPO VARIANT OUTDIR LMDIR time|gate|search
SWEEPROW (DEVIATION D3): every screen decode is persisted as a SWEEPROW/1 row to OUTDIR/sweep/<stream>.jsonl;
  kid = "<stream>|<job index>|<sign>|<section>|<atbash>|<register>", job index into OUTDIR/jobs_table.json.
  Resume after an interruption with RPKF_RESUME=1.
  VARIANT  V-DELETE | V-SILENT
  LMDIR    the lane's out/ holding lms.npz (V-DELETE: ../../LP2-clues/lane26-family1/out;
           V-SILENT: ../../LP2-clues/lane26-family1-vsilent/out, which also holds plants_text.npz)
"""
import hashlib, importlib.util, json, multiprocessing as mp, os, pickle, random, sys, time
import numpy as np

REPO, VARIANT, OUT, LMDIR, MODE = sys.argv[1:6]
# workers re-import this file after setup() has chdir'd into REPO (Windows spawn), so resolve relative paths
# against the launch directory, which the main process records once in the environment the workers inherit
os.environ.setdefault("RPKF_LAUNCH_CWD", os.getcwd())
_base = os.environ["RPKF_LAUNCH_CWD"]
OUT, LMDIR = (os.path.abspath(os.path.join(_base, p)) for p in (OUT, LMDIR))
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sweeprow_io as SW
os.makedirs(OUT, exist_ok=True)
assert VARIANT in ("V-DELETE", "V-SILENT")
N = 29
M = 36 if VARIANT == "V-SILENT" else 29
WIN, NKEY = 240, 600
SECS = (("s0", 0, 0), ("s3", 3, 0), ("s8", 8, 0), ("s15+9", 15, 9), ("s23", 23, 0), ("s27", 27, 0), ("s33+91", 33, 91), ("s40", 40, 0))
NULL_SEEDS = (7301, 7302, 7303, 7304, 7305)
LP = os.path.join(REPO, "liber-primus")
REGS = ["EN_MODERN", "EN_KJV", "LATIN", "OE", "DE", "CY", "EN_HALFVOWEL", "EN_NOVOWEL", "GREEK", "HEBREW", "NORSE"]
WORKERS = int(os.environ.get("RPKF_WORKERS", "24"))
_G = {}


class _Safe(pickle.Unpickler):
    def find_class(self, m, n):
        raise pickle.UnpicklingError(f"blocked {m}.{n}")


def setup():
    if _G:
        return _G
    sys.path.insert(0, os.path.join(REPO, "challenges")); sys.path.insert(0, os.path.join(REPO, "challenges", "examples"))
    os.chdir(REPO)
    import _common as C, c11_alt_constructions as X, c11_rev2_scored as D
    lz = np.load(os.path.join(LMDIR, "lms.npz"))
    regs = [r for r in REGS if r in lz.files]
    LM = {r: lz[r] for r in regs}
    if VARIANT == "V-SILENT":
        tz = np.load(os.path.join(LMDIR, "plants_text.npz")); text = {r: [int(v) for v in tz[r]] for r in regs}
    else:
        th = np.load(os.path.join(REPO, "liber-primus/data/panels/testhalves-r36.npz"))
        text = {r: [int(v) for v in th[r][int(len(th[r]) * 0.70):]] for r in regs}   # lane #26's 70/30 split
    x, page = C.unsolved_stream(); page = np.asarray(page)
    secs = {nm: int(np.flatnonzero(page == s)[0]) + d for nm, s, d in SECS}
    _G.update(C=C, X=X, D=D, regs=regs, LM=LM, text=text, LP2=[int(v) for v in x], secs=secs)
    return _G


def jobs():
    """[(name, raw sequence, offset, wrap)]: 2,202 jobs, exactly the original search's."""
    import sympy, mpmath
    pr = list(sympy.primerange(2, 20000)); mpmath.mp.dps = 900
    dig = lambda v: [int(d) for d in mpmath.nstr(v, 850).replace(".", "")[:800]]
    L = 800
    fib = [0, 1]
    while len(fib) < L:
        fib.append(fib[-1] + fib[-2])
    PRIMES = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89, 97, 101, 103, 107, 109]
    raw = {"primes": pr[:L], "phi(p)": [p - 1 for p in pr[:L]], "phi(n)": [int(sympy.totient(n)) for n in range(1, L + 1)],
           "naturals": list(range(1, L + 1)), "fib": fib, "pi": dig(mpmath.pi), "e": dig(mpmath.e), "sqrt2": dig(mpmath.sqrt(2)),
           "golden": dig(mpmath.phi), "prime_gaps": [b - a for a, b in zip(pr, pr[1:L + 1])], "squares": [n * n for n in range(1, L + 1)],
           "primes_gem": [PRIMES[p % 29] for p in pr[:L]]}
    inp = os.path.join(HERE, "inputs")
    panel = _Safe(open(os.path.join(inp, "panel256.pkl"), "rb")).load()
    ck = _Safe(open(os.path.join(inp, "cicada_keys_raw_f.pkl"), "rb")).load()
    out = []
    for nm, s in raw.items():
        out += [(nm, s, o, False) for o in range(61)]
    for nm, s in (("panel", panel), ("panel_rev", panel[::-1])):
        out += [(nm, s, o, True) for o in range(256)]
    out += [(nm, list(s), 0, True) for s, nm in ck.items()]
    return out


def keyseq(s, o, wrap, n=NKEY):
    k = []
    for i in range(n):
        t = o + i
        if t >= len(s):
            if not wrap:
                break
            t %= len(s)
        k.append(int(s[t]) % M)
    return k


def decode(C_, K, reg, full):
    G = setup(); D = G["D"]
    D._LMS = {("spaced" if VARIANT == "V-SILENT" else "plain"): G["LM"][reg]}; D.ORDER = 4
    D.BEAM, D.EXTRA, D.TOPK_BY_DEPTH = (320, 3, (4, 3, 2)) if full else (12, 2, (3, 2))
    r = D.decode(list(C_), list(K), VARIANT)
    return float(r["score"]), r["plain_idx"]


def surrogate(seed, n=12956):
    rng = random.Random(seed); s = []
    for _ in range(n):
        v = rng.randrange(N)
        while s and v == s[-1] and rng.random() < 0.813:
            v = rng.randrange(N)
        s.append(v)
    return s


_J = None


def _jobs():
    global _J
    if _J is None:
        _J = jobs()
    return _J


def screen_task(t):
    sname, ji = t
    G = setup(); nm, s, o, wrap = _jobs()[ji]
    st = G["LP2"] if sname == "REAL" else surrogate(int(sname))
    k = keyseq(s, o, wrap)
    best, top, rows = {}, [], []
    if len(k) < WIN + 60:                                  # a no-wrap stream too short at this offset (never, L = 800)
        return sname, ji, best, top, rows
    for sign in (1, -1):
        K = [(sign * v) % M for v in k]
        for sec, a in G["secs"].items():
            for atb in (0, 1):
                c = st[a:a + WIN] if not atb else [28 - v for v in st[a:a + WIN]]
                for reg in G["regs"]:
                    sc, plain = decode(c, K, reg, False)
                    if sc > best.get(reg, -1e9):
                        best[reg] = sc
                    top.append((sc, reg, ji, sign, sec, atb))
                    rows.append(SW.row(LP, plain, f"{sname}|{ji}|{sign:+d}|{sec}|{atb}|{reg}"))
    top.sort(reverse=True)
    # Keep this job's top 2 per register (DEVIATION D2), so the global "top 2 real screens per register" for stage 2
    # is exact. Previously, top[:3] across registers left low-scoring registers without any stage-2 pick.
    return sname, ji, best, [it for reg in G["regs"] for it in [x for x in top if x[1] == reg][:2]], rows


def plant_task(t):
    reg, i = t
    G = setup(); X = G["X"]; J = _jobs()
    rng = random.Random(f"rpkf|{VARIANT}|{reg}|{i}")
    nm, s, o, wrap = J[rng.randrange(len(J))]
    sign = rng.choice((1, -1))
    K = [(sign * v) % M for v in keyseq(s, o, wrap)]
    txt = G["text"][reg]
    if VARIANT == "V-DELETE":
        P = txt[(a := rng.randrange(len(txt) - 360)):a + 360]
        A = X._strict(P, K, N); keep = [rng.random() >= X.DELTA for _ in A]
        C_ = [c for c, k_ in zip(A, keep) if k_]; truth = [p for p, k_ in zip(P, keep) if k_][:WIN]
    else:
        P = txt[(a := rng.randrange(len(txt) - 360)):a + 360]
        A = X._strict(P, K, M); C_ = [c for c in A if c < N]
        truth, seen = [], 0
        for p, c in zip(P, A):
            if c < N:
                seen += 1
                if seen > WIN:
                    break
                if p < N:
                    truth.append(p)
    s2, out = decode(C_[:WIN], K, reg, True)
    rec = X.lcs(out, truth) / max(len(out), len(truth), 1)
    s1, _ = decode(C_[:WIN], K, reg, False)
    return reg, i, rec, s1, s2, (nm[-50:], o, sign)


def stage2_task(item):
    sc, reg, ji, sign, sec, atb = item
    G = setup(); nm, s, o, wrap = _jobs()[ji]
    a = G["secs"][sec]; c = G["LP2"][a:a + WIN] if not atb else [28 - v for v in G["LP2"][a:a + WIN]]
    s2, out = decode(c, [(sign * v) % M for v in keyseq(s, o, wrap)], reg, True)
    from lp import gematria as gp
    return item, nm[-50:], o, s2, gp.indices_to_translit(out)[:70]


def time_task(i):
    G = setup(); J = _jobs(); rng = random.Random(f"time|{i}")
    nm, s, o, wrap = J[rng.randrange(len(J))]; K = keyseq(s, o, wrap); st = surrogate(9100 + i)
    t0 = time.time(); decode(st[:WIN], K, G["regs"][i % len(G["regs"])], False)
    return time.time() - t0


if __name__ == "__main__":
    t0 = time.time()
    G = setup(); J = _jobs()
    kinds = {"numeric": sum(1 for j in J if not j[3]), "panel": sum(1 for j in J if j[0].startswith("panel")),
             "cicada": sum(1 for j in J if j[3] and not j[0].startswith("panel"))}
    print(f"{VARIANT} (mod {M}): {len(J)} key jobs {kinds}; registers {len(G['regs'])}; sections {G['secs']}; "
          f"built {time.time() - t0:.0f}s", flush=True)
    with mp.Pool(WORKERS) as pool:
        if MODE == "time":
            ts = sorted(pool.map(time_task, range(WORKERS * 2)))
            med = ts[len(ts) // 2]; n = len(J) * 2 * len(SECS) * 2 * len(G["regs"]) * (1 + len(NULL_SEEDS))
            print(f"screen median {med:.3f}s; projected {n:,} screens / 24 workers = {n * med / 24 / 3600:.1f} h"); sys.exit(0)
        if MODE == "gate":
            res = pool.map(plant_task, [(r, i) for r in G["regs"] for i in range(20)], chunksize=1)
            json.dump([[r, i, rec, s1, s2, list(k)] for r, i, rec, s1, s2, k in res], open(os.path.join(OUT, "plants.json"), "w"))
            for r in G["regs"]:
                rows = sorted([x for x in res if x[0] == r], key=lambda x: x[1]); g = sorted(x[2] for x in rows[:10])
                print(f"  {r:13s} gate median recovery {g[5]:.3f} -> {'PASS' if g[5] >= 0.70 else 'FAIL'} | "
                      f"stage-2 5th pct {sorted(x[4] for x in rows)[1]:.3f}", flush=True)
            print(f"done {time.time() - t0:.0f}s"); sys.exit(0)
        plants = json.load(open(os.path.join(OUT, "plants.json")))
        gate_ok = {r: sorted(p[2] for p in sorted([p for p in plants if p[0] == r], key=lambda p: p[1])[:10])[5] >= 0.70 for r in G["regs"]}
        json.dump([[i, nm, o, wrap, len(s)] for i, (nm, s, o, wrap) in enumerate(J)],
                  open(os.path.join(OUT, "jobs_table.json"), "w"))
        sf, mf = os.path.join(OUT, "screens.json"), os.path.join(OUT, "screens.meta.json")
        sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
        meta = {"decoder": sha(G["D"].__file__), "lms": sha(os.path.join(LMDIR, "lms.npz")), "script": sha(__file__),
                "sweeprow_io": sha(SW.__file__), "jobs": len(J), "variant": VARIANT}
        old = {}
        if os.environ.get("RPKF_RESUME") == "1" and os.path.exists(sf) and os.path.exists(mf):
            if json.load(open(mf)) == meta:
                for x in json.load(open(sf)):
                    old.setdefault(x[0], []).append((x[0], x[1], x[2], [tuple(t) for t in x[3]]))
                old = {k: v for k, v in old.items() if len({x[1] for x in v}) == len(J)
                       and os.path.exists(os.path.join(OUT, "sweep", f"{k}.jsonl"))}
            else:
                print("  resume refused: screens.json was made with a different decoder/LMs/script", flush=True)
        json.dump(meta, open(mf, "w"), indent=1)
        hdr = SW.header(LP, f"C11-realpage-keyfamilies-{VARIANT}", construction=VARIANT, lane_window=WIN,
                        key_space="2,202 key jobs (12 numeric streams x offsets 0-60 no wrap; p49-51 panel fwd/rev x "
                                  "offsets 0-255 wrap; 958 Cicada-authored keys x offset 0 wrap), values mod " + str(M) +
                                  "; sign +-1; 8 section starts " + json.dumps(G["secs"]) + "; Atbash 0/1; job index -> "
                                  "jobs_table.json",
                        decoder="challenges/examples/c11_rev2_scored.py (rev2 + dead-beam fix) sha " + meta["decoder"]
                                + "; screen beam 12, EXTRA 2, top-k (3, 2); <= 4 skips in printed(); per-printed-rune LM score"
                                + ("; dead beam = -99/rune" if VARIANT == "V-SILENT" else ""),
                        lane_lms="11 register 4-grams from " + os.path.relpath(LMDIR, HERE).replace(os.sep, "/")
                                 + " (lms.npz sha " + meta["lms"] + ")",
                        streams="REAL = _common.unsolved_stream(); surrogates 7301-7305: uniform runes, soft anti-repeat "
                                "filter 0.813")
        res = []
        for nm in ["REAL"] + [str(s) for s in NULL_SEEDS]:
            if nm in old:
                res += old[nm]
                print(f"  stream {nm}: resumed from screens.json ({len(old[nm])} key jobs)", flush=True)
            else:
                st_ = SW.StreamStore(OUT, nm, hdr); part = []
                for a, b, c, d, rows in pool.imap(screen_task, [(nm, i) for i in range(len(J))], chunksize=4):
                    part.append((a, b, c, d)); st_.write(rows)
                st_.close(); res += part
                print(f"  stream {nm}: {len(part)} key jobs screened, {st_.n:,} SWEEPROW rows; {time.time() - t0:.0f}s",
                      flush=True)
            json.dump([[a, b, c, d] for a, b, c, d in res], open(sf, "w"))
        summary = {}
        for r in G["regs"]:
            bar = max(x[2][r] for x in res if x[0] != "REAL" and r in x[2])
            rmax = max(x[2][r] for x in res if x[0] == "REAL" and r in x[2])
            pw = [p for p in plants if p[0] == r]
            summary[r] = {"bar": bar, "real_max": rmax, "candidate": rmax > bar, "gate_pass": gate_ok[r],
                          "power": sum(p[3] > bar for p in pw) / len(pw),
                          "gate": sorted(p[2] for p in sorted(pw, key=lambda p: p[1])[:10])[5],
                          "s2_p5": sorted(p[4] for p in pw)[1]}
            print(f"{r:13s} real max {rmax:.3f} | null bar {bar:.3f} | {'CANDIDATE' if rmax > bar else 'no candidate'} | "
                  f"power {summary[r]['power']:.2f} | gate {summary[r]['gate']:.2f}{'' if gate_ok[r] else ' (FAILED: excluded)'}", flush=True)
        tops = sorted([it for x in res if x[0] == "REAL" for it in x[3]], reverse=True)
        pick = []
        for r in G["regs"]:
            pick += [it for it in tops if it[1] == r][:2]
        s2 = pool.map(stage2_task, pick, chunksize=1)
    for item, nm, o, sc, txt in s2:
        print(f"  stage2 {item[1]:13s} {nm:50s} o {o:3d} sign {item[3]:+d} {item[4]:7s} atb {item[5]} | screen {item[0]:.3f} | "
              f"stage-2 {sc:.3f} (plant 5th pct {summary[item[1]]['s2_p5']:.3f}) | {txt}")
    json.dump({"summary": summary, "stage2": [[list(i), n, o, s, t] for i, n, o, s, t in s2]},
              open(os.path.join(OUT, "results.json"), "w"), indent=1)
    print(f"done in {time.time() - t0:.0f}s")
