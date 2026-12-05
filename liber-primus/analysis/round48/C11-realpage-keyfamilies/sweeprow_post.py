"""SWEEPROW post-pass for one construction (SWEEPROW.md section 6): validate every stream store, then write the
committed artifacts.

python sweeprow_post.py REPO VARIANT OUTDIR LMDIR      (the same arguments as rpkf.py, without the mode)

Writes OUTDIR/sweeprow_header.json, OUTDIR/sweeprow_hist.json (200-bin histograms of en, pmax, pcon, pmax_ne, ioc,
mds, h2, zl per stream, with n/mean/sd/min/max), OUTDIR/sweeprow_topN.jsonl (top 50 per statistic on REAL, with the
decode re-run from its kid for the text) and OUTDIR/sweeprow_validate.json.
"""
import heapq, importlib.util, json, os, sys, time
import numpy as np

if "SWPOST_ARGS" not in os.environ:
    os.environ["SWPOST_ARGS"] = json.dumps([sys.argv[1], sys.argv[2], os.path.abspath(sys.argv[3]), os.path.abspath(sys.argv[4])])
REPO, VARIANT, OUT, LMDIR = json.loads(os.environ["SWPOST_ARGS"])
LANE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rpkf.py")
sys.argv = [LANE, REPO, VARIANT, OUT, LMDIR, "post"]
sys.path.insert(0, os.path.dirname(LANE))
_sp = importlib.util.spec_from_file_location("lanemod", LANE)
L = importlib.util.module_from_spec(_sp); sys.modules["lanemod"] = L; _sp.loader.exec_module(L)
sys.path.insert(0, os.path.join(REPO, "liber-primus", "analysis", "round19", "I2"))
import adjudicate as A

F = ["kid", "n", "en", "pmax", "preg", "pmax_ne", "pcon", "pcreg", "ioc", "mds", "h2", "zl", "z", "degenerate"]
HIST = ["en", "pmax", "pcon", "pmax_ne", "ioc", "mds", "h2", "zl"]
TOP = ["en", "pmax", "pcon", "pmax_ne", "ioc"]
NTOP = 50


def redecode(k):
    """kid = "<stream>|<job index>|<sign>|<section>|<atbash>|<register>" (rpkf.py screen_task)."""
    stream, ji, sign, sec, atb, reg = k.split("|")
    ji, sign, atb = int(ji), int(sign), int(atb)
    G = L.setup(); nm, s, o, wrap = L._jobs()[ji]
    st = G["LP2"] if stream == "REAL" else L.surrogate(int(stream))
    a = G["secs"][sec]; c = st[a:a + L.WIN] if not atb else [28 - v for v in st[a:a + L.WIN]]
    sc, plain = L.decode(c, [(sign * v) % L.M for v in L.keyseq(s, o, wrap)], reg, False)
    return sc, A.idx_to_trans(np.asarray(plain, dtype=np.int64))


if __name__ == "__main__":
    t0 = time.time()
    files = sorted(f for f in os.listdir(os.path.join(OUT, "sweep")) if f.endswith(".jsonl"))
    val, hist, hdr0, tops = {}, {}, None, {s: [] for s in TOP}
    for fn in files:
        path = os.path.join(OUT, "sweep", fn); stream = fn[:-6]
        try:
            A.validate_store(path); val[stream] = "valid"
        except Exception as ex:
            val[stream] = f"INVALID: {type(ex).__name__}: {ex}"
        cols = {s: [] for s in HIST + ["_n"]}; nrow = 0
        with open(path, encoding="utf-8") as f:
            hdr = json.loads(f.readline()); hdr0 = hdr0 or hdr
            for line in f:
                r = json.loads(line); nrow += 1
                for s in HIST + ["n"]:
                    cols["_n" if s == "n" else s].append(r[F.index(s)])
                if stream == "REAL":
                    for s in TOP:
                        v = r[F.index(s)]; h = tops[s]
                        if r[F.index("degenerate")] and s != "ioc":
                            continue                       # pmax_nondegenerate convention: degenerate rows can't top a family max
                        if len(h) < NTOP:
                            heapq.heappush(h, (v, r[0], r))
                        elif v > h[0][0]:
                            heapq.heapreplace(h, (v, r[0], r))
        # Decodes shorter than 3 runes (V-SILENT dead beams) get adjudicate's sentinels (en -999, pmax about -65). They
        # are counted, then left out of the histograms so the 200 bins keep their resolution over real decodes.
        ok = np.asarray(cols.pop("_n")) >= 3
        hist[stream] = {"rows": nrow, "rows_n_lt_3_excluded": int((~ok).sum())}
        for s in HIST:
            a = np.asarray(cols[s], dtype=np.float64)[ok]
            if a.size == 0:
                hist[stream][s] = {"n": 0}; continue
            cnt, edges = np.histogram(a, bins=200)
            hist[stream][s] = {"n": int(a.size), "mean": float(a.mean()), "sd": float(a.std()), "min": float(a.min()),
                               "max": float(a.max()), "edges": [round(float(e), 5) for e in edges], "counts": cnt.tolist()}
        print(f"  {stream}: {nrow:,} rows, {val[stream]}; {time.time() - t0:.0f}s", flush=True)
    json.dump(hdr0, open(os.path.join(OUT, "sweeprow_header.json"), "w"), indent=1)
    json.dump(hist, open(os.path.join(OUT, "sweeprow_hist.json"), "w"))
    json.dump(val, open(os.path.join(OUT, "sweeprow_validate.json"), "w"), indent=1)
    with open(os.path.join(OUT, "sweeprow_topN.jsonl"), "w", encoding="utf-8") as f:
        for s in TOP:
            for rank, (v, k, r) in enumerate(sorted(tops[s], reverse=True), 1):
                sc, txt = redecode(k)
                f.write(json.dumps({"stat": s, "rank": rank, "kid": k, "row": r, "lane_screen": round(sc, 4),
                                    "translit": txt}) + "\n")
        print(f"  top-{NTOP} x {len(TOP)} statistics written with decode text; {time.time() - t0:.0f}s", flush=True)
    for s in TOP:
        b = sorted(tops[s], reverse=True)[:1]
        if b:
            print(f"  REAL max {s:8s} {b[0][0]:9.3f}  {b[0][1]}")
    print("all stores valid" if all(v == "valid" for v in val.values()) else "SOME STORES INVALID", flush=True)
