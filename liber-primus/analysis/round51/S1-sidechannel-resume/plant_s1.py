"""R51-S1 positive controls (no LP2 data except LP2's length multiset for sg plant tables). Run INSIDE WSL:
    python3 plant_s1.py [sh|sg|all]   -> plant_s1.json
(A) unshuffle (sh2 multi): English letter-count lengths (Self-Reliance / King in Yellow windows; 2,896 words for
    join-shaped configs, 2,928 for split-shaped) shuffled FORWARD by `sh2 apply` (validated against real CPython 3,
    numpy, perl List::Util and the PHP5/glibc stream) with each config's units+mode at a planted seed; sh2 multi
    must report the planted seed at z >= 10 (the R50 crosser bar) in a 20,000-seed window; wrong-seed max z recorded.
    Seeds: SMALL seeds (3301, 42, 1033, random < 2^20, a YYYYMMDD date) and TIME seeds for py3/np.
(B) draw->length (sg): plants at SMALL seeds for all 9 generators (interval/CDF table at random offset, bin, mod-bin),
    window [s-20000, s+20000) clipped at 0, including seed 0 edge cases.
"""
import json, os, random, re, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
from nulls import null, CFGS
prng = random.Random(51051)

def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, cwd=HERE).stdout

def eng_words():
    out = []
    for fn in ("self_reliance.txt", "king_in_yellow.txt"):
        t = open(os.path.join(LP, "data", "keys", fn), encoding="utf-8", errors="ignore").read()
        out.append([len(w) for w in re.findall(r"[A-Za-z]+", t)])
    return out

def sh_plants():
    texts = eng_words(); res = []
    gens = ["py27", "py3", "np", "glibc", "d48"]
    seeds_small = [3301, 42, 1033, 20130104]
    k = 0
    for g in gens:
        for (nm, conv, u, md) in CFGS:
            if nm in ("S_sect_cont",):  # split-sect differs from J_sect only by word count; S_whole/S_page cover split
                continue
            k += 1
            if k % 3 == 0 and g in ("py3", "np"): seed = prng.randrange(1325376000, 1391212800)
            elif k % 3 == 1: seed = seeds_small[k % 4]
            else: seed = prng.randrange(0, 1 << 20)
            nwords = 2896 if conv == "join" else 2928
            txt = texts[k % 2]; st = prng.randrange(0, len(txt) - nwords)
            true = txt[st:st + nwords]
            uf = f"units_{u}_{conv}.txt" if u else "-"
            open(os.path.join(HERE, "plant_tmp_true.txt"), "w").write("\n".join(map(str, true)) + "\n")
            cmd = ["./sh2", "apply", g, str(seed), "plant_tmp_true.txt"] + ([uf, md] if u else [])
            printed = run(cmd)
            open(os.path.join(HERE, "plant_tmp_pr.txt"), "w").write(printed)
            us = [int(x) for x in open(os.path.join(HERE, uf)).read().split()] if u else [0]
            mu, sd, _, _ = null(true, us, 3000)
            c = np.minimum(np.asarray(true), 8) - 1
            from nulls import mi
            ztrue = (mi(c) - mu) / sd
            open(os.path.join(HERE, "plant_tmp_cfg.txt"), "w").write(f"{nm} plant_tmp_pr.txt {uf} {md} {mu!r} {sd!r}\n")
            lo = max(0, seed - prng.randrange(100, 19900)); hi = lo + 20000
            o = run(["./sh2", "multi", g, str(lo), str(hi), "plant_tmp_cfg.txt", "4.5", "1"])
            passes = [l.split() for l in o.splitlines() if l.startswith("PASS")]
            hit = [p for p in passes if int(p[2]) == seed]
            zhit = float(hit[0][4][2:]) if hit else None
            wrong = [float(p[4][2:]) for p in passes if int(p[2]) != seed]
            cfgl = [l for l in o.splitlines() if l.startswith("CFG")]
            # wrong-seed max: zmax line is over all seeds incl. the plant; recompute from hist is coarse -> use passes>=4.5
            rec = dict(gen=g, cfg=nm, seed=seed, window=[lo, hi], z_true_order=ztrue, recovered_at_bar10=bool(hit and zhit >= 10),
                       z_at_seed=zhit, wrong_seed_passes_z_ge_4_5=len(wrong), wrong_seed_max_z_ge_4_5=max(wrong) if wrong else None,
                       cfg_line=cfgl[0][:160] if cfgl else o[:200])
            res.append(rec); print(json.dumps(rec), flush=True)
    return res

GB = {"py27": 53, "mtg53": 53, "mt32": 32, "php5": 31, "d48": 48, "glibc": 31, "bash42": 15, "bash50": 15, "msvc": 15}
INT = {"mt32", "php5", "glibc", "bash42", "bash50", "msvc"}

def sg_plants():
    LP2 = [int(x) for x in open(os.path.join(HERE, "lens_join.txt")).read().split()]
    vals, cnts = np.unique(LP2, return_counts=True); P = cnts / cnts.sum()
    res = []
    for g, B in GB.items():
        for model, seed in (("interval", prng.choice([0, 1, 42, 3301])), ("bin", prng.randrange(0, 1 << 25)),
                            ("modbin", prng.choice([7, 1033, 20121231]))):
            if model == "modbin" and g not in INT: continue
            ks = [int(x) for x in run(["./sg", "dump", g, str(seed), "300"]).split()]
            nr = np.random.default_rng(seed + 7); out = []
            if model == "interval":
                order = nr.permutation(len(vals)); cdf = np.cumsum(P[order]); off = int(nr.integers(0, 16))
                for w in range(200):
                    u = ks[off + w] / 2.0 ** B
                    out.append(int(vals[order][min(np.searchsorted(cdf, u, side="right"), len(cdf) - 1)]))
                par = off
            else:
                n = int(nr.choice([12, 23, 37, 64, 100])); tab = nr.choice(vals, size=n, p=P)
                for w in range(290):
                    b = (ks[w] % n) if model == "modbin" else (ks[w] * n) >> B
                    out.append(int(tab[b]))
                par = n
            open(os.path.join(HERE, "plant_tmp_sg.txt"), "w").write("\n".join(map(str, out)) + "\n")
            lo = max(0, seed - 20000); hi = seed + 20000
            o = run(["./sg", g, str(lo), str(hi), "plant_tmp_sg.txt", "0", "16", "1", "1"])
            passes = [l.split() for l in o.splitlines() if l.startswith("PASS")]
            hit = [p for p in passes if int(p[2]) == seed]; wrong = [p for p in passes if int(p[2]) != seed]
            rec = dict(gen=g, model=model, seed=seed, param=par, window=[lo, hi], recovered=bool(hit),
                       hit=[" ".join(p) for p in hit][:4], wrong_seed_passes=len(wrong))
            res.append(rec); print(json.dumps(rec), flush=True)
    return res

if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    fn = os.path.join(HERE, "plant_s1.json")
    out = json.load(open(fn)) if os.path.exists(fn) else {}
    if what in ("sg", "all"):
        r = sg_plants(); out["sg"] = dict(cases=r, recovered=sum(x["recovered"] for x in r), n=len(r),
                                          wrong_seed_passes=sum(x["wrong_seed_passes"] for x in r))
    if what in ("sh", "all"):
        r = sh_plants(); out["sh"] = dict(cases=r, recovered=sum(x["recovered_at_bar10"] for x in r), n=len(r),
                                          max_wrong_z=max([x["wrong_seed_max_z_ge_4_5"] or 0 for x in r]))
    json.dump(out, open(fn, "w"), indent=1)
    print({k: {kk: vv for kk, vv in v.items() if kk != "cases"} for k, v in out.items()})
