"""R51 I1 M-B: paired wrong-key survivor null. Random bash 4.2 seeds (LP64/ILP32 alternating chunks, R41 prefix set), real LP2
head; survivors of pf_v4_12 (frozen) decoded under panel-R36, survivors of pf_v4_14 (frozen_op14) under panel-R51-14;
beam_v3 panel_max, keyskip1+keyskip2, L=120 (all survivors) and L=240 (first NMAX240 survivors per panel).
Resumable: appends to null14_stream.jsonl.  Stops at TARGET survivors per panel.   nohup python -X utf8 null14.py &"""
import json, os, time
import numpy as np
import r51h as H
from r51h import I

TARGET, NMAX240, CH = 1300, 450, 16384   # PREREG addendum A2: reduced from 2200/700 (decode cost ~3 s/survivor)
OUT = "null14_stream.jsonl"
cnt = {12: 0, 14: 0}; c240 = {12: 0, 14: 0}; blk0 = 0
if os.path.exists(OUT):
    for l in open(OUT):
        r = json.loads(l); cnt[r["panel"]] += 1; c240[r["panel"]] += int("keyskip1_240" in r); blk0 = max(blk0, r["blk"] + 1)
t0 = time.time()
blk = blk0
f = open(OUT, "a")
while min(cnt.values()) < TARGET:
    rng = np.random.default_rng(510300 + blk)
    fam = ("bash4.2", "bash4.2_i32")[blk % 2]
    seeds = I.seeds_for(fam, rng, CH)
    for n in (12, 14):
        if cnt[n] >= TARGET: continue
        m = H.screen_mask(seeds, fam, H.U, n)
        H.use_panel(n)
        for s in seeds[m]:
            K = I.ks_full(fam, int(s), 1600)
            e = {"panel": n, "blk": blk, "fam": fam, "seed": int(s)}
            for rel in ("keyskip1", "keyskip2"):
                d, a = H.v3dec(H.U[:120], K, rel); e[rel] = [round(float(a["pmax"]), 4), int(a["preg"])]
                if c240[n] < NMAX240:
                    d, a = H.v3dec(H.U[:240], K, rel); e[rel + "_240"] = [round(float(a["pmax"]), 4), int(a["preg"])]
            c240[n] += int("keyskip1_240" in e); cnt[n] += 1
            f.write(json.dumps(e) + "\n"); f.flush()
    blk += 1
    if blk % 10 == 0:
        print("blk", blk, cnt, c240, round(time.time() - t0), flush=True)
print("done", blk, cnt, c240, round(time.time() - t0), flush=True)
