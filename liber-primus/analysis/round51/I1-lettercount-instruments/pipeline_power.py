"""R51 I1 M-C: planted correct keys through the REAL chunk path (R41 run_control protocol) on letter-wise M3L plants.
60 plants x 4 sources (EN_LETTER, KJV_LETTER, LA_LETTER, EN_DIGRAPH ref) x 2 relations; bash 4.2 LP64/ILP32 alternating;
240 held-out runes from a random true word start, M3L encoder; only filter = C[:40] doublet-free; the 4096-seed chunk
containing the key -> screen (pf_v4_12 and pf_v4_14) -> v3 panel_max on the true key at L=120 and L=240 under panel-R36
AND under panel-R51-14.  Raw rows -> pipeline_raw.jsonl (resumable); judging vs bars in judge.py."""
import json, os, time, random
import numpy as np
import r51h as H
from r51h import lw, I, C1, B2

NPL = 60
OUT = "pipeline_raw.jsonl"
done = set()
if os.path.exists(OUT):
    for l in open(OUT): r = json.loads(l); done.add((r["source"], r["rel"], r["j"]))
S = H.plant_sources()
f = open(OUT, "a"); t0 = time.time()
for si, src in enumerate(("EN_LETTER", "KJV_LETTER", "LA_LETTER", "EN_DIGRAPH")):
    arr, ws = S[src]; starts = np.flatnonzero(ws[:len(arr) - 400])
    for rel in ("keyskip1", "keyskip2"):
        rng = random.Random(5105 + 100 * si + (rel == "keyskip2"))
        for j in range(NPL):
            for _ in range(500):
                v = ("bash4.2", "bash4.2_i32")[j % 2]
                ps = (rng.choice(I.PREF) << 20) | rng.randrange(1 << 20); K = C1.ks(ps, v, 1024)
                st = int(starts[rng.randrange(len(starts))]); P = arr[st:st + 240].tolist()
                C = lw.enc_m3l(P, K, ws[st:st + 240], rel)
                if any(C[i] == C[i + 1] for i in range(39)): continue
                break
            else:
                raise RuntimeError("no plant")
            if (src, rel, j) in done: continue
            naive = [(P[i] + K[i]) % 29 for i in range(240)]
            e = {"source": src, "rel": rel, "j": j, "abi": v, "seed": int(ps), "with_skip_head24": int(any(C[i] != naive[i] for i in range(24))),
                 "doublets240": int(sum(C[i] == C[i + 1] for i in range(239)))}
            base = ps & ~0xFFF; seeds = np.arange(base, base + 4096, dtype=np.uint64)
            for n in (12, 14):
                m = H.screen_mask(seeds, v, C, n)
                e["screen%d" % n] = bool(m[ps - base]); e["chunk_surv%d" % n] = int(m.sum())
                H.use_panel(n)
                for L in (120, 240):
                    d, a = H.v3dec(C[:L], K, rel)
                    e["p%d_%d" % (n, L)] = round(float(a["pmax"]), 4); e["reg%d_%d" % (n, L)] = H.use_panel(n).registers[a["preg"]]
                    e["rec%d_%d" % (n, L)] = round(float(B2.recovery(d["plain_idx"], P[:L])), 4)
            f.write(json.dumps(e) + "\n"); f.flush()
        print(src, rel, "%.0fs" % (time.time() - t0), flush=True)
print("done", flush=True)
