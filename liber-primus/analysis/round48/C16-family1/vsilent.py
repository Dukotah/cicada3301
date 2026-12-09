"""Lane #26 / C16 family 1, v2, V-SILENT half (PREREG.md in this folder). v2 over v1 (../lane26-family1-vsilent/):
every screen decode persisted as a SWEEPROW/1 row (doctrine R3, sweeprow_io.py); stage 2 on the exact top 2 real
screens per register; power floor 0.80. Otherwise as v1: R26-C + R37-C1-U1 key sets, mod-36 forms, under V-SILENT.
240 printed runes, spaced 4-gram register LMs (29 runes + word space), trained on the first 70 % of each register's
held-out half; plants from the last 30 %. The V-DELETE half is ../lane26-family1/.

python lane1_vsilent.py REPO OUTDIR lms      # rebuild spaced register streams + 4-grams once -> OUTDIR/lms.npz
python lane1_vsilent.py REPO OUTDIR time     # time a few screens per register (no LP2 output)
python lane1_vsilent.py REPO OUTDIR gate     # recovery gate + power plants (no LP2 output)
python lane1_vsilent.py REPO OUTDIR search   # real + 5 surrogate nulls, then stage 2 on the top real screens
Needs c11_rev2_scored.py in REPO/challenges/examples.
"""
import glob, hashlib, importlib.util, json, math, multiprocessing as mp, os, random, re, sys, time
import numpy as np

REPO, OUT, MODE = sys.argv[1:4]
OUT = os.path.abspath(OUT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sweeprow_io as SW
POWER_FLOOR = 0.80                     # Q5: below this a register is "not covered", not "negative"
os.makedirs(OUT, exist_ok=True)
LP = os.path.join(REPO, "liber-primus")
N, M, SP = 29, 36, 29                   # printed runes, V-SILENT modulus, word-space symbol
NKEY, PRE, S2LEN = 600, 240, 240
NULL_SEEDS = (7201, 7202, 7203, 7204, 7205)
TRAIN_FRAC = 0.70
REGS = ["EN_MODERN", "EN_KJV", "LATIN", "OE", "DE", "CY", "EN_HALFVOWEL", "EN_NOVOWEL", "GREEK", "HEBREW", "NORSE"]
WORKERS = int(os.environ.get("LANE_WORKERS", "24"))
_G = {}


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m); return m


# ------------------------------------------------------------------ spaced register streams
def spaced_runes(text, lang, D):
    """detectors.text_to_runes, but a word space (29) between words. Dropping the 29s gives text_to_runes exactly
    (its greedy digraph match never crosses a space)."""
    t = text.upper()
    folds = dict(D._FOLD_COMMON)
    folds.update({"DE": D._FOLD_DE, "OE": D._FOLD_OE, "CY": D._FOLD_CY, "LA": D._FOLD_LA}.get(lang, {}))
    for a, b in folds.items():
        t = t.replace(a, b)
    out = []
    for w in re.sub(r"[^A-Z]", " ", t).split():
        i, n0 = 0, len(out)
        while i < len(w):
            for tr, idx in D._DIGRAPHS:
                if w.startswith(tr, i):
                    out.append(idx); i += len(tr); break
            else:
                i += 1
        if len(out) > n0:
            out.append(SP)
    return np.array(out, dtype=np.int64)


def corpora():
    """register -> (spaced stream, [(path, sha256)]): round36/I1 build_models_r36.load_corpora's sources and
    loader steps, with spaced_runes in place of text_to_runes. A register whose files are absent is skipped."""
    I1 = os.path.join(LP, "analysis", "round36", "I1-new-registers")
    saved = list(sys.path)
    BM = _load("bm36", os.path.join(I1, "build_models_r36.py"))
    sys.path[:] = saved
    D, MP, B6 = BM.D, BM.MP, BM.B6
    # round36/P1 build_r36.py's determinism fix, verbatim: hebrew_to_ascii iterates a set of marks (hash-seed order)
    import inspect
    _src = inspect.getsource(MP.hebrew_to_ascii)
    _fix = _src.replace("for x in m if x in _HV", "for x in sorted(m) if x in _HV").replace("for x in pm if x in _HV", "for x in sorted(pm) if x in _HV")
    assert _fix.count("sorted(") == 2, "determinism patch did not apply"
    exec(compile(_fix, "<hebrew_to_ascii sorted-marks patch>", "exec"), MP.__dict__)
    f = lambda *a: os.path.join(LP, *a)
    sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
    welsh = f("data", "keys", "welsh", "welsh_mabinogion.txt")
    if not os.path.exists(welsh):                        # P1's documented substitute, frozen in the repo
        welsh = f("analysis", "round36", "P1-panel-r36", "inputs_frozen", "welsh_mabinogion.txt")
    cd = os.path.join(I1, "corpora")
    gf = sorted(glob.glob(os.path.join(cd, "greek_nestle1904", "*.xhtml")))
    hf = sorted(glob.glob(os.path.join(cd, "hebrew_wlc", "*.xml")))
    nf = sorted(glob.glob(os.path.join(cd, "norse_heimskringla", "*.html")))
    en = [f("data", "keys", "self_reliance.txt"), f("data", "keys", "mabinogion.txt")]
    src = {"EN_MODERN": en, "EN_HALFVOWEL": en, "EN_NOVOWEL": en, "EN_KJV": [f("data", "kjv.txt")],
           "LATIN": [f("analysis", "latin", "latin_218.txt"), f("analysis", "latin", "latin_28233.txt")],
           "OE": [os.path.join(B6, "corpora", "oe_beowulf.txt"), f("data", "keys", "runepoem_oe.txt")],
           "DE": [os.path.join(B6, "corpora", "de_faust.txt"), os.path.join(B6, "corpora", "de_2.txt")],
           "CY": [welsh], "GREEK": gf, "HEBREW": hf, "NORSE": nf}
    R, mid = BM._read, BM._mid
    build = {
        "EN_MODERN": lambda: spaced_runes(mid(R(en[0])) + mid(R(en[1])), "EN", D),
        "EN_NOVOWEL": lambda: spaced_runes(BM._drop_vowels(mid(R(en[0])) + mid(R(en[1])), 1.0), "EN", D),
        "EN_HALFVOWEL": lambda: spaced_runes(BM._drop_vowels(mid(R(en[0])) + mid(R(en[1])), 0.5), "EN", D),
        "EN_KJV": lambda: spaced_runes(mid(R(src["EN_KJV"][0]))[:900000], "EN", D),
        "LATIN": lambda: spaced_runes(mid(R(src["LATIN"][0])) + mid(R(src["LATIN"][1])), "LA", D),
        "OE": lambda: spaced_runes("\n".join(l for l in R(src["OE"][0]).split("\n") if re.search(r"[þðæÞÐÆ]", l))
                                   + R(src["OE"][1]), "OE", D),
        "DE": lambda: spaced_runes(mid(R(src["DE"][0])) + mid(R(src["DE"][1])), "DE", D),
        "CY": lambda: spaced_runes(mid(R(welsh)), "CY", D),
        "GREEK": lambda: spaced_runes(" ".join(MP.greek_to_ascii(MP.greek_html_text(R(p)), 1) for p in gf), "EN", D),
        "HEBREW": lambda: spaced_runes(" ".join(MP.hebrew_to_ascii(MP.hebrew_osis_words(R(p)), 1) for p in hf), "EN", D),
        "NORSE": lambda: spaced_runes(" ".join(MP.norse_to_ascii(MP.norse_html_text(R(p)), 1) for p in nf), "EN", D),
    }
    P = {}
    for r in REGS:
        if src[r] and all(os.path.exists(p) for p in src[r]):
            P[r] = (build[r](), [(os.path.relpath(p, LP).replace("\\", "/"), sha(p)) for p in src[r]])
    return P


def setup():
    if _G:
        return _G
    sys.path.insert(0, os.path.join(REPO, "challenges")); sys.path.insert(0, os.path.join(REPO, "challenges", "examples"))
    os.chdir(REPO)
    import _common as C, c11_alt_constructions as X, skipdecode as sk, c11_rev2_scored as D
    lmf, txf = os.path.join(OUT, "lms.npz"), os.path.join(OUT, "plants_text.npz")
    if os.path.exists(lmf):
        lz, tz = np.load(lmf), np.load(txf)
        regs = [r for r in REGS if r in lz.files]
        LM = {r: lz[r] for r in regs}; text = {r: [int(v) for v in tz[r]] for r in regs}
    else:
        LM, text, info = {}, {}, {}
        th = np.load(os.path.join(LP, "data/panels/testhalves-r36.npz"))
        for r, (s, files) in corpora().items():
            u = s[s != SP]
            same = bool(np.array_equal(u[len(u) // 2:], th[r]))      # = the V-DELETE half's register text?
            # split at the same RUNE as split_half on the unspaced stream, so both halves hold the same words
            cut_rune = len(u) // 2
            pos = int(np.flatnonzero(s != SP)[cut_rune])
            held = s[pos:]
            cut = int(len(held) * TRAIN_FRAC)
            LM[r] = D._lm(np.asarray(held[:cut], dtype=np.int64), N + 1, 4)
            text[r] = [int(v) for v in held[cut:]]
            info[r] = {"same_runes_as_vdelete_half": same, "spaced_runes": int(len(s)), "held_out": int(len(held)), "train": cut, "plant_text": len(held) - cut,
                       "space_frac": round(float(np.mean(held == SP)), 4), "files": files}
        regs = [r for r in REGS if r in LM]
        np.savez_compressed(lmf, **LM); np.savez_compressed(txf, **{r: np.array(text[r], dtype=np.int16) for r in regs})
        json.dump(info, open(os.path.join(OUT, "corpora.json"), "w"), indent=1)
    x, _ = C.unsolved_stream()
    _G.update(C=C, X=X, sk=sk, D=D, regs=regs, LM=LM, text=text, LP2=[int(v) for v in x])
    return _G


# ------------------------------------------------------------------ keys: each family's mod-36 form
def keystreams():
    """[(family, id, key list in 0..35)]. Same seeds, generators and clue strings as the V-DELETE half; each
    generator's own modulus 29 replaced by 36 (6-bit folds where the 29 form used 5 bits)."""
    G = setup(); out = []
    saved_path = list(sys.path)
    sw26 = _load("sw26", os.path.join(LP, "analysis/round26/C/sweep.py"))
    sys.path[:] = saved_path
    GPY, GPERL, CI = sw26.GPY, sw26.GPERL, sw26.CI
    need = NKEY

    def py_r36(s): return GPY.keystream(s, mode="random29", n=need, k=M)            # int(random()*36)
    def py_grbmod(s):
        r = GPY.py27_seed(s); return [r.getrandbits(6) % M for _ in range(need)]     # getrandbits(6) % 36
    def py_grbrej(s):
        r = GPY.py27_seed(s); o = []
        while len(o) < need:
            v = r.getrandbits(6)
            if v < M: o.append(v)
        return o                                                                     # getrandbits(6), reject 36..63
    def perl_r36(s): return GPERL.int_rand_stream(int(s) & 0xFFFFFFFF, M, need)      # int(rand(36))
    def prime(s):
        st = int(s) % 5000; p = CI._sieve_primes(need + st); return [p[i + st] % M for i in range(need)]
    def totient(s):
        o, n = [], 2 + int(s) % 5000
        while len(o) < need:
            o.append(CI._totient(n) % M); n += 1
        return o
    def prime_totient(s):
        st = int(s) % 5000; p = CI._sieve_primes(need + st); return [(p[i + st] - 1) % M for i in range(need)]
    gens = {"gen_py27_r29": py_r36, "gen_py27_grbmod": py_grbmod, "gen_py27_grbrej": py_grbrej, "gen_perl_r29": perl_r36,
            "gen_prime": prime, "gen_totient": totient, "gen_prime_totient": prime_totient}
    seeds = json.load(open(os.path.join(LP, "analysis/round26/C/seeds.json")))["seeds"]
    for sd in seeds:
        val = sd["value"] if isinstance(sd, dict) else sd
        for g, fn in gens.items():
            if not callable(getattr(sw26, g, None)):
                continue
            try:
                getattr(sw26, g)(val)                                    # same seeds as the V-DELETE half: skip
                k = list(fn(val))[:NKEY]                                 # where the 29 form raises
            except Exception:
                continue
            if len(k) >= NKEY:
                out.append(("R26", f"{g}|{str(val)[:40]}", [int(v) % M for v in k]))
    b04 = _load("b04ks", os.path.join(LP, "analysis/round13/B04/ks.py"))
    kdf = _load("kdf15", os.path.join(LP, "analysis/round15/KDF/kdf.py"))

    def expand36(block):
        o, ctr = [], 0
        while len(o) < NKEY:
            o.extend(b % M for b in hashlib.sha256(block + ctr.to_bytes(4, "big")).digest()); ctr += 1
        return o[:NKEY]
    d37 = [p for p in os.listdir(os.path.join(LP, "analysis/round37")) if p.startswith("C1")][0]
    cj = json.load(open(os.path.join(LP, "analysis/round37", d37, "candidates.json")))
    for c in cj["candidates"] + cj["already_covered"]:
        forms = [("UP", c["upper"])] + ([("AW", c["as_written"])] if c.get("as_written") and c["as_written"] != c["upper"] else [])
        cid = c.get("id") or ("R-" + c["norm"][:24])
        r = G["sk"].eng_to_idx(c["upper"])
        if r:
            out.append(("R37", f"direct|{cid}|UP", [r[j % len(r)] for j in range(NKEY)]))   # runes 0..28 as written
        for fm, text in forms:
            out.append(("R37", f"sha256ctr|{cid}|{fm}", [v % M for v in b04.GENERATORS["sha256_ctr"](text.encode(), NKEY)]))
            out.append(("R37", f"pbkdf2|{cid}|{fm}", expand36(kdf.derive(text.encode(), "3301", "pbkdf2_sha256_10000"))))
    return out


# ------------------------------------------------------------------ decode / plants / screens
def decode(C, K, reg, full):
    G = setup(); D = G["D"]
    D._LMS = {"spaced": G["LM"][reg]}; D.ORDER = 4
    D.BEAM, D.EXTRA, D.TOPK_BY_DEPTH = (320, 3, (4, 3, 2)) if full else (12, 2, (3, 2))
    r = D.decode(list(C), list(K), "V-SILENT")
    return float(r["score"]), r["plain_idx"]


def variant_key(raw, sign, off):
    return [(sign * v) % M for v in raw[off:off + NKEY - 8]]


def surrogate(seed, n=12956):
    rng = random.Random(seed); s = []
    for _ in range(n):
        v = rng.randrange(N)
        while s and v == s[-1] and rng.random() < 0.813:
            v = rng.randrange(N)
        s.append(v)
    return s


_KS = None


def _ks():
    global _KS
    if _KS is None:
        _KS = keystreams()[:int(os.environ.get("LANE_MAX_KS", "1000000000"))]   # LANE_MAX_KS: tests only
    return _KS


def screen_task(t):
    sname, ki = t
    G = setup()
    fam, kid, raw = _ks()[ki]
    st = G["LP2"] if sname == "REAL" else surrogate(int(sname))
    best, top, rows = {}, [], []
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
    ks = _ks()
    rng = random.Random(f"lane1s-plant|{reg}|{i}")
    fam, kid, raw = ks[rng.randrange(len(ks))]
    sign, off = rng.choice((-1, 1)), rng.randrange(8)
    K = variant_key(raw, sign, off)
    txt = G["text"][reg]; ln = int(S2LEN * M / N) + 60                 # ~290 printed after the silent symbols drop
    a = rng.randrange(len(txt) - ln); P = txt[a:a + ln]
    A = X._strict(P, K, M)                                              # the C11 checker's V-SILENT encryption
    C_ = [c for c in A if c < N]
    truth_all = [(p, c < N) for p, c in zip(P, A)]
    # recoverable plaintext for the first S2LEN printed runes: printed and not a word space
    truth, seen = [], 0
    for p, pr in truth_all:
        if pr:
            seen += 1
            if seen > S2LEN:
                break
            if p < N:
                truth.append(p)
    s2, out = decode(C_[:S2LEN], K, reg, True)
    rec = X.lcs(out, truth) / max(len(out), len(truth), 1)
    s1, _ = decode(C_[:PRE], K, reg, False)
    return reg, i, rec, s1, s2, (fam, kid, sign, off)


def stage2_task(item):
    sc, reg, fam, kid, sign, off, atb = item
    G = setup()
    raw = [k for f, i, k in _ks() if f == fam and i == kid][0]
    c = G["LP2"][:S2LEN] if not atb else [28 - v for v in G["LP2"][:S2LEN]]
    s2, out = decode(c, variant_key(raw, sign, off), reg, True)
    from lp import gematria as gp
    return item, s2, gp.indices_to_translit(out)[:70]


def time_task(t):
    reg, i = t
    G = setup(); ks = _ks()
    rng = random.Random(f"lane1s-time|{i}")
    fam, kid, raw = ks[rng.randrange(len(ks))]
    st = surrogate(9000 + i)
    t0 = time.time(); decode(st[:PRE], variant_key(raw, 1, 0), reg, False)
    return reg, time.time() - t0


if __name__ == "__main__":
    t0 = time.time()
    G = setup()
    if MODE == "lms":
        print("registers built:", ", ".join(G["regs"]), "| missing:", ", ".join(r for r in REGS if r not in G["regs"]) or "none",
              f"| {time.time() - t0:.0f}s")
        for r, v in json.load(open(os.path.join(OUT, "corpora.json"))).items():
            print(f"  {r:13s} same runes as the V-DELETE half: {v['same_runes_as_vdelete_half']} | held-out {v['held_out']:,} "
                  f"| spaces {v['space_frac']:.3f}")
        sys.exit(0)
    ks = _ks()
    print(f"keystreams: {len(ks)} (R26 {sum(f == 'R26' for f, _, _ in ks)}, R37 {sum(f == 'R37' for f, _, _ in ks)}); "
          f"registers {len(G['regs'])}: {', '.join(G['regs'])}; built in {time.time() - t0:.0f}s", flush=True)
    with mp.Pool(WORKERS) as pool:
        if MODE == "time":
            res = pool.map(time_task, [(r, i) for r in G["regs"] for i in range(WORKERS)], chunksize=1)
            per = {r: sorted(s for x, s in res if x == r) for r in G["regs"]}
            for r, v in per.items():
                print(f"  {r:13s} screen median {v[len(v) // 2]:.3f}s  max {v[-1]:.3f}s")
            med = sorted(s for _, s in res)[len(res) // 2]
            n_scr = len(ks) * 32 * 11 * 6
            print(f"projected full search (11 registers, 6 streams): {n_scr:,} screens x {med:.3f}s / {WORKERS} workers "
                  f"= {n_scr * med / WORKERS / 3600:.1f} h"); sys.exit(0)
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
        gate_ok = {r: sorted(p[2] for p in sorted([p for p in plants if p[0] == r], key=lambda p: p[1])[:10])[5] >= 0.70
                   for r in G["regs"]}
        names = ["REAL"] + [str(s) for s in NULL_SEEDS]
        # Resume (added 2026-12-01, DEVIATION.md): with LANE_RESUME=1, streams already complete in screens.json are
        # reused, but only if they were screened with the same decoder, LMs, script and key count. Screens are seeded
        # per (stream, keystream), so a resumed run equals an uninterrupted one.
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
        hdr = SW.header(LP, "C16-family1-v2-V-SILENT", construction="V-SILENT", lane_window=PRE,
                        key_space="R26-C semantic seeds x 7 generators + R37-C1-U1 clue strings x {direct, sha256ctr, "
                                  "pbkdf2}, mod-36 forms; 2,470 keystreams; sign +-1, offset 0..7, Atbash 0/1",
                        decoder="challenges/examples/c11_rev2_scored.py (rev2 + dead-beam fix) sha " + meta["decoder"]
                                + "; screen beam 12, EXTRA 2, top-k (3, 2); <= 4 skips in printed(); per-printed-rune LM score; "
                                  "dead beam = -99/rune",
                        lane_lms="11 spaced register 4-grams (29 runes + word space) on 70 % of the held-out half "
                                 "(lms.npz sha " + meta["lms"] + ")",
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
            power = sum(p[3] > bar for p in pw) / len(pw)
            summary[r] = {"bar": bar, "real_max": rmax, "candidate": rmax > bar, "gate_pass": gate_ok[r], "power": power,
                          "verdict": "excluded (gate)" if not gate_ok[r] else "CANDIDATE" if rmax > bar else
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
