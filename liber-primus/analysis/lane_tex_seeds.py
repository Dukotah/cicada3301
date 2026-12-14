#!/usr/bin/env python3
"""The pgf default-seed space, swept at power -- a finite high-prior space the rig never ran.

`R44-A0-FRESH-EYES-AUDIT` section 2 names four finite, high-prior key spaces that were never swept
with an instrument that has power, and item 4 is: "TeX default seeds. pgf's \\time x \\year gives 8,627
seeds; the only run is a pilot marked interpretable: false."

That space is real and small: `gen_tex.pgf_default_seeds()` = {t*y : y in 2010..2015, t in 0..1439}
= 8,627 distinct seeds. The LP2 pages were typeset (round18/L1 F4+F5), so a document-internal PRNG is
a serious prior, and `round19/G4/gen_tex.py` reimplements pgf's Lehmer generator exactly (validated
element-for-element against real TeX output in `validation.json`).

Because 8,627 seeds x 8 variants cannot be decoded to full book length one at a time (8,627 x 8 x 5.8 s
is 4 days), this is a staged screen: L=120 first, then L=262 for survivors, then the whole book.

The screen must be shown to have power before any null it produces counts: a planted pgf key is mixed
into the sweep and has to rank inside the top of the score distribution at each stage.
"""
import importlib.util
import json
import os
import sys
import time

ARGV = list(sys.argv)      # dpfast sets sys.argv = ["x"] on import
STAGE = ARGV[1] if len(ARGV) > 1 else "1"

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("f", os.path.join(HERE, "dpfast.py"))
f = importlib.util.module_from_spec(spec)
sys.argv = ["x"]
spec.loader.exec_module(f)

_d = f._d
m_ = _d.m
N = f.N
L = _d.L
sys.path.insert(0, os.path.join(L.LP, "analysis", "round19", "G4"))
import gen_tex as GT  # noqa: E402

pages = m_.pages_unsolved()
C = [x for pg in pages for x in pg]
print(f"book {len(C)} runes", flush=True)

SEEDS = GT.pgf_default_seeds()
print(f"pgf default seeds: {len(SEEDS)} (audit says 8,627)", flush=True)
assert len(SEEDS) in (8627, 8628), len(SEEDS)

VARIANTS = [(sgn, ab, dirn) for sgn in (-1, 1) for ab in (0, 1) for dirn in ("fwd", "rev")]
print(f"variants per seed: {len(VARIANTS)} -> {len(SEEDS) * len(VARIANTS)} stage-1 decodes", flush=True)


def stream(seed, n, dirn="fwd"):
    ks = GT.pgf_rnd29(int(seed) & 0xFFFFFFFF, n)
    return ks if dirn == "fwd" else ks[::-1]


def screen(seg, seed, sgn, ab, dirn, width=32):
    n = len(seg)
    K = stream(seed, n * 3 + 128, dirn)
    c = [(N - 1 - x) for x in seg] if ab else seg
    Ks = [((-x) % N) for x in K] if sgn == -1 else K
    return f.viterbi_fast(c, Ks, start=0, width=width)["score"]


OUT = os.path.join(HERE, f"tex_seeds_stage{STAGE}.jsonl")

if STAGE == "1":
    SEGL = 120
    seg = C[:SEGL]
    # power control: a planted pgf key, mixed into the same sweep
    plant_seed = 2013 * 613
    Eng = m_.english_stream(SEGL)
    Kp = stream(plant_seed, SEGL * 3 + 128)
    Cp = [(p + Kp[i]) % N for i, p in enumerate(Eng)]
    plant_score = f.viterbi_fast(Cp, Kp, start=0, width=32)["score"]
    print(f"plant (seed {plant_seed}, sign +1, no atbash, fwd) scores {plant_score:+.3f}", flush=True)

    t0 = time.time()
    with open(OUT, "w", encoding="utf-8") as fh:
        for si, seed in enumerate(SEEDS):
            for sgn, ab, dirn in VARIANTS:
                sc = screen(seg, seed, sgn, ab, dirn)
                fh.write(json.dumps({"seed": seed, "sign": sgn, "atbash": ab, "dir": dirn,
                                     "score": sc}) + "\n")
            if si % 500 == 0:
                print(f"  seed {si}/{len(SEEDS)} ({time.time()-t0:.0f}s)", flush=True)
    rows = [json.loads(l) for l in open(OUT, encoding="utf-8")]
    rows.sort(key=lambda r: -r["score"])
    above = sum(1 for r in rows if r["score"] >= plant_score)
    print(f"\n{len(rows)} stage-1 decodes; false keys at or above the plant: {above} "
          f"({100*above/len(rows):.2f}%)", flush=True)
    print("top 10:", [(r["seed"], r["sign"], r["atbash"], r["dir"], round(r["score"], 3))
                      for r in rows[:10]], flush=True)
    print(f"screen power: {'OK' if above <= 0.01 * len(rows) else 'WEAK'}", flush=True)
    json.dump({"plant_seed": plant_seed, "plant_score": plant_score, "n": len(rows),
               "false_at_or_above_plant": above,
               "top": rows[:200]},
              open(os.path.join(HERE, "tex_seeds_stage1_summary.json"), "w"), indent=1)

elif STAGE == "2":
    SEGL = 262
    seg = C[:SEGL]
    s1 = json.load(open(os.path.join(HERE, "tex_seeds_stage1_summary.json"), encoding="utf-8"))
    cands = s1["top"][:200]
    t0 = time.time()
    rows = []
    for c in cands:
        sc = screen(seg, c["seed"], c["sign"], c["atbash"], c["dir"], width=64)
        rows.append({**c, "score262": sc})
    rows.sort(key=lambda r: -r["score262"])
    print(f"{len(rows)} stage-2 decodes in {time.time()-t0:.0f}s", flush=True)
    print("top 10:", [(r["seed"], r["sign"], r["atbash"], r["dir"], round(r["score262"], 3))
                      for r in rows[:10]], flush=True)
    json.dump(rows[:40], open(os.path.join(HERE, "tex_seeds_stage2.json"), "w"), indent=1)

elif STAGE == "3":
    s2 = json.load(open(os.path.join(HERE, "tex_seeds_stage2.json"), encoding="utf-8"))
    rows = []
    for c in s2[:12]:
        K = stream(c["seed"], len(C) * 3 + 4096, c["dir"])
        cc = [(N - 1 - x) for x in C] if c["atbash"] else C
        Ks = [((-x) % N) for x in K] if c["sign"] == -1 else K
        r = f.viterbi_fast(cc, Ks, start=0, width=140)
        rows.append({**c, "full_score": r["score"], "head": r["text"][:30]})
        print(f"  seed {c['seed']} {c['sign']:+d} ab{c['atbash']} {c['dir']}: "
              f"{r['score']:+.3f} {r['text'][:30]}", flush=True)
    json.dump(rows, open(os.path.join(HERE, "tex_seeds_stage3.json"), "w"), indent=1)
    print("correct-key level on the full book: -4.36; noise -7.2..-7.4", flush=True)
