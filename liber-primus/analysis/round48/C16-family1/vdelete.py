"""Lane #26 / C16 family 1, v2 (PREREG.md in this folder): R26-C + R37-C1-U1 key sets under V-DELETE, 240-rune windows,
4-gram register LMs (trained on the first 70 % of each testhalves-r36 register; plants from the last 30 %).
v2 over v1 (../lane26-family1/lane1.py): every screen decode persisted as a SWEEPROW/1 row (doctrine R3,
sweeprow_io.py); stage 2 on the exact top 2 real screens per register; resume (LANE_RESUME=1); power floor 0.80.

python lane1.py REPO OUTDIR lms     # build the 11 register 4-grams once -> OUTDIR/lms.npz
python lane1.py REPO OUTDIR gate      # recovery gate + power plants (no LP2 output)
python lane1.py REPO OUTDIR search    # real + 5 surrogate nulls, then stage 2 on the top real screens
Needs c11_rev2_scored.py in REPO/challenges/examples.
"""
import hashlib, importlib.util, json, math, multiprocessing as mp, os, random, sys, time
import numpy as np

REPO, OUT, MODE = sys.argv[1:4]
OUT = os.path.abspath(OUT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sweeprow_io as SW
os.makedirs(OUT, exist_ok=True)
LP = os.path.join(REPO, "liber-primus")
N, NKEY, PRE, S2LEN = 29, 600, 240, 240
NULL_SEEDS = (7201, 7202, 7203, 7204, 7205)
TRAIN_FRAC, MIN_RUNES = 0.70, 100000
WORKERS = int(os.environ.get("LANE_WORKERS", "24"))
POWER_FLOOR = 0.80                     # Q5: below this a register is "not covered", not "negative"
_G = {}


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m); return m


def setup():
    if _G:
        return _G
    sys.path.insert(0, os.path.join(REPO, "challenges")); sys.path.insert(0, os.path.join(REPO, "challenges", "examples"))
    os.chdir(REPO)
    import _common as C, c11_alt_constructions as X, skipdecode as sk, c11_rev2_scored as D
    th = np.load(os.path.join(LP, "data/panels/testhalves-r36.npz"))
    z = np.load(os.path.join(LP, "data/panels/panel-r36.npz"), allow_pickle=True)
    regs = [str(r) for r in z["registers"] if len(th[str(r)]) >= MIN_RUNES]            # 11: all but LP1_REAL
    split = {r: int(len(th[r]) * TRAIN_FRAC) for r in regs}
    lmf = os.path.join(OUT, "lms.npz")
    if os.path.exists(lmf):
        lz = np.load(lmf); LM = {r: lz[r] for r in regs}
    else:
        LM = {r: D._lm(np.asarray(th[r][:split[r]], dtype=np.int64), N, 4) for r in regs}  # rev2's interpolated n-gram
    x, _ = C.unsolved_stream()
    _G.update(C=C, X=X, sk=sk, D=D, regs=regs, LM=LM,
              text={r: [int(v) for v in th[r][split[r]:]] for r in regs}, LP2=[int(v) for v in x])
    return _G


def keystreams():
    """[(family, id, raw key list)] from the repos' own key code."""
    G = setup(); out = []
    saved_path = list(sys.path)                       # sw26 prepends ~10 repo folders (one has its own plant.py)
    sw26 = _load("sw26", os.path.join(LP, "analysis/round26/C/sweep.py"))
    sys.path[:] = saved_path                          # restore, so workers and _heavy keep the right modules
    seeds = json.load(open(os.path.join(LP, "analysis/round26/C/seeds.json")))["seeds"]
    gens = ["gen_py27_r29", "gen_py27_grbmod", "gen_py27_grbrej", "gen_perl_r29", "gen_prime", "gen_totient", "gen_prime_totient"]
    for sd in seeds:
        val = sd["value"] if isinstance(sd, dict) else sd
        for g in gens:
            try:
                k = list(getattr(sw26, g)(val))[:NKEY]
            except Exception:
                continue
            if len(k) >= NKEY:
                out.append(("R26", f"{g}|{str(val)[:40]}", [int(v) % N for v in k]))
    b04 = _load("b04ks", os.path.join(LP, "analysis/round13/B04/ks.py"))
    kdf = _load("kdf15", os.path.join(LP, "analysis/round15/KDF/kdf.py"))
    d37 = [p for p in os.listdir(os.path.join(LP, "analysis/round37")) if p.startswith("C1")][0]
    cj = json.load(open(os.path.join(LP, "analysis/round37", d37, "candidates.json")))
    for c in cj["candidates"] + cj["already_covered"]:
        forms = [("UP", c["upper"])] + ([("AW", c["as_written"])] if c.get("as_written") and c["as_written"] != c["upper"] else [])
        cid = c.get("id") or ("R-" + c["norm"][:24])
        r = G["sk"].eng_to_idx(c["upper"])
        if r:
            out.append(("R37", f"direct|{cid}|UP", [r[j % len(r)] for j in range(NKEY)]))
        for fm, text in forms:
            out.append(("R37", f"sha256ctr|{cid}|{fm}", [v % N for v in b04.GENERATORS["sha256_ctr"](text.encode(), NKEY)]))
            out.append(("R37", f"pbkdf2|{cid}|{fm}", list(kdf.keystream(text.encode(), "3301", "pbkdf2_sha256_10000", NKEY, "mod29"))))
    return out[:int(os.environ.get("LANE_MAX_KS", "1000000000"))]   # LANE_MAX_KS: tests only


def decode(C, K, reg, full):
    G = setup(); D = G["D"]
    D._LMS = {"plain": G["LM"][reg]}; D.ORDER = 4
    D.BEAM, D.EXTRA, D.TOPK_BY_DEPTH = (320, 3, (4, 3, 2)) if full else (12, 2, (3, 2))
    r = D.decode(list(C), list(K), "V-DELETE")
    return float(r["score"]), r["plain_idx"]


def variant_key(raw, sign, off):
    return [(sign * v) % N for v in raw[off:off + NKEY - 8]]


def surrogate(seed, n=12956):
    rng = random.Random(seed); s = []
    for _ in range(n):
        v = rng.randrange(N)
        while s and v == s[-1] and rng.random() < 0.813:
            v = rng.randrange(N)
        s.append(v)
    return s


_KS = None


def screen_task(t):
    """t = (stream name, keystream index). All sign x offset x atbash x register screens for one keystream."""
    global _KS
    sname, ki = t
    G = setup()
    if _KS is None:
        _KS = keystreams()
    fam, kid, raw = _KS[ki]
    st = G["LP2"] if sname == "REAL" else surrogate(int(sname))
    best = {}
    top, rows = [], []
    for sign in (-1, 1):
        for off in range(8):
            K = variant_key(raw, sign, off)
            for atb in (0, 1):
                c = st[:PRE] if not atb else [28 - v for v in st[:PRE]]
                for reg in G["regs"]:
                    sc, plain = decode(c, K, reg, False)
                    if sc > best.get(reg, -1e9):
                        best[reg] = sc
                    top.append((sc, reg, fam, kid, sign, off, atb))
                    rows.append(SW.row(LP, plain, SW.kid(sname, fam, kid, sign, off, atb, reg)))
    top.sort(reverse=True)
    return sname, ki, best, [it for reg in G["regs"] for it in [x for x in top if x[1] == reg][:2]], rows


def plant_task(t):
    reg, i = t
    G = setup(); X = G["X"]
    global _KS
    if _KS is None:
        _KS = keystreams()
    rng = random.Random(f"lane1-plant|{reg}|{i}")
    fam, kid, raw = _KS[rng.randrange(len(_KS))]
    sign, off = rng.choice((-1, 1)), rng.randrange(8)
    K = variant_key(raw, sign, off)
    txt = G["text"][reg]; a = rng.randrange(len(txt) - 360); P = txt[a:a + 360]     # ~293 printed after deletion
    A = X._strict(P, K, N)
    keep = [rng.random() >= X.DELTA for _ in A]
    C_ = [c for c, k in zip(A, keep) if k]; truth = [p for p, k in zip(P, keep) if k]
    s2, out = decode(C_[:S2LEN], K, reg, True)
    rec = X.lcs(out, truth[:S2LEN]) / max(len(out), S2LEN, 1)
    s1, _ = decode(C_[:PRE], K, reg, False)
    return reg, i, rec, s1, s2, (fam, kid, sign, off)


def stage2_task(item):
    sc, reg, fam, kid, sign, off, atb = item
    G = setup()
    global _KS
    if _KS is None:
        _KS = keystreams()
    raw = [k for f, i, k in _KS if f == fam and i == kid][0]
    c = G["LP2"][:S2LEN] if not atb else [28 - v for v in G["LP2"][:S2LEN]]
    s2, out = decode(c, variant_key(raw, sign, off), reg, True)
    from lp import gematria as gp
    return item, s2, gp.indices_to_translit(out)[:70]


if __name__ == "__main__":
    t0 = time.time()
    if MODE == "lms":
        G = setup(); np.savez_compressed(os.path.join(OUT, "lms.npz"), **G["LM"])
        print("saved", len(G["LM"]), "register 4-grams:", ", ".join(G["regs"]), f"{time.time() - t0:.0f}s"); sys.exit(0)
    G = setup(); ks = keystreams()
    print(f"keystreams: {len(ks)} (R26 {sum(f == 'R26' for f, _, _ in ks)}, R37 {sum(f == 'R37' for f, _, _ in ks)}); "
          f"registers {len(G['regs'])}; built in {time.time() - t0:.0f}s", flush=True)
    with mp.Pool(WORKERS) as pool:
        if MODE == "gate":
            res = pool.map(plant_task, [(r, i) for r in G["regs"] for i in range(20)], chunksize=1)
            json.dump([[r, i, rec, s1, s2, list(k)] for r, i, rec, s1, s2, k in res], open(os.path.join(OUT, "plants.json"), "w"))
            for r in G["regs"]:
                rows = sorted([x for x in res if x[0] == r], key=lambda x: x[1])
                g = sorted(x[2] for x in rows[:10]); s2 = sorted(x[4] for x in rows)
                print(f"  {r:13s} gate median recovery {g[5]:.3f} -> {'PASS' if g[5] >= 0.70 else 'FAIL'} | "
                      f"stage-2 score 5th pct {s2[int(0.05 * len(s2))]:.3f} | screen scores median {sorted(x[3] for x in rows)[10]:.3f}", flush=True)
            print(f"done {time.time() - t0:.0f}s"); sys.exit(0)
        plants = json.load(open(os.path.join(OUT, "plants.json")))
        names = ["REAL"] + [str(s) for s in NULL_SEEDS]
        sf, mf = os.path.join(OUT, "screens.json"), os.path.join(OUT, "screens.meta.json")
        sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
        meta = {"decoder": sha(G["D"].__file__), "lms": sha(os.path.join(OUT, "lms.npz")), "script": sha(__file__),
                "sweeprow_io": sha(SW.__file__), "keystreams": len(ks)}
        old = {}
        if os.environ.get("LANE_RESUME") == "1" and os.path.exists(sf) and os.path.exists(mf):
            if json.load(open(mf)) == meta:
                for x in json.load(open(sf)):
                    old.setdefault(x[0], []).append((x[0], x[1], x[2], [tuple(t) for t in x[3]]))
                old = {k: v for k, v in old.items() if len({x[1] for x in v}) == len(ks)
                       and os.path.exists(os.path.join(OUT, "sweep", f"{k}.jsonl"))}
            else:
                print("  resume refused: screens.json was made with a different decoder/LMs/script", flush=True)
        json.dump(meta, open(mf, "w"), indent=1)
        hdr = SW.header(LP, "C16-family1-v2-V-DELETE", construction="V-DELETE", lane_window=PRE,
                        key_space="R26-C semantic seeds x 7 generators (analysis/round26/C) + R37-C1-U1 clue strings x "
                                  "{direct, sha256ctr, pbkdf2}; 2,470 keystreams; sign +-1, offset 0..7, Atbash 0/1",
                        decoder="challenges/examples/c11_rev2_scored.py (rev2 + dead-beam fix) sha " + meta["decoder"]
                                + "; screen beam 12, EXTRA 2, top-k (3, 2); <= 4 skips in printed(); per-printed-rune LM score",
                        lane_lms="11 register 4-grams on 70 % of testhalves-r36 (lms.npz sha " + meta["lms"] + ")",
                        streams="REAL = _common.unsolved_stream() first 240; surrogates 7201-7205: uniform runes, "
                                "soft anti-repeat filter 0.813")
        res = []
        for nm in names:
            if nm in old:
                res += old[nm]
                print(f"  stream {nm}: resumed from screens.json ({len(old[nm])} keystreams)", flush=True)
            else:
                st_ = SW.StreamStore(OUT, nm, hdr); part = []
                for a, b, c, d, rows in pool.imap(screen_task, [(nm, i) for i in range(len(ks))], chunksize=4):
                    part.append((a, b, c, d)); st_.write(rows)
                st_.close(); res += part
                print(f"  stream {nm}: {len(part)} keystreams screened, {st_.n:,} SWEEPROW rows; {time.time() - t0:.0f}s", flush=True)
            json.dump([[a, b, c, d] for a, b, c, d in res], open(sf, "w"))
        summary = {}
        for r in G["regs"]:
            bar = max(x[2][r] for x in res if x[0] != "REAL")
            rmax = max(x[2][r] for x in res if x[0] == "REAL")
            pw = [p for p in plants if p[0] == r]
            g5 = sorted(p[2] for p in sorted(pw, key=lambda p: p[1])[:10])[5]
            power = sum(p[3] > bar for p in pw) / len(pw)
            summary[r] = {"bar": bar, "real_max": rmax, "candidate": rmax > bar, "power": power,
                          "verdict": "excluded (gate)" if g5 < 0.70 else "CANDIDATE" if rmax > bar else
                                     ("negative" if power >= POWER_FLOOR else "not covered"),
                          "gate": sorted(p[2] for p in sorted(pw, key=lambda p: p[1])[:10])[5],
                          "s2_p5": sorted(p[4] for p in pw)[int(0.05 * len(pw))]}
            print(f"{r:13s} real max {rmax:.3f} | null bar {bar:.3f} | {'CANDIDATE' if rmax > bar else 'no candidate'} | "
                  f"power {summary[r]['power']:.2f} | gate {summary[r]['gate']:.2f} | {summary[r]['verdict']}", flush=True)
        tops = sorted([it for x in res if x[0] == "REAL" for it in x[3]], reverse=True)
        pick = []
        for r in G["regs"]:
            pick += [it for it in tops if it[1] == r][:2]
        s2 = pool.map(stage2_task, pick, chunksize=1)
    for item, sc, txt in s2:
        print(f"  stage2 {item[1]:13s} {item[2]} {item[3][:44]:44s} sign {item[4]:+d} o {item[5]} atb {item[6]} | screen {item[0]:.3f} | "
              f"stage-2 {sc:.3f} (plant 5th pct {summary[item[1]]['s2_p5']:.3f}) | {txt}")
    json.dump({"summary": summary, "stage2": [[list(i), s, t] for i, s, t in s2]}, open(os.path.join(OUT, "results.json"), "w"), indent=1)
    print(f"done in {time.time() - t0:.0f}s")
