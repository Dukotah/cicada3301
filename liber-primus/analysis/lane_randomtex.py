#!/usr/bin/env python3
"""random.tex default-seed space (3,214,080), swept through the language-free adjudicator.

`round19/G4/PREREG.md` §3.3: random.tex's default seed when `\\randomi` is zero is
    randomi = ((time*388 + year)*31 + day)*97 + month,  followed by THREE discarded warm-up draws,
over time in [0,1439], years 2010-2015, day 1-31, month 1-12 -> **3,214,080** distinct values, which
the PREG calls "enumerable". `R44-A0-FRESH-EYES-AUDIT` §2 item 4 lists "TeX default seeds" among the
finite high-prior spaces never run with power, and only pgf's 8,627 was ever sized.

The generator is the repo's own exact reimplementation (`gen_tex.randomtex_setrannum`, validated
element-for-element against real TeX output). The screen is the IoC adjudicator, which is invariant to
the plaintext numbering, the combiner constant, Beaufort and Atbash, so this sweep is not conditional
on any of those premises.

Checkpoints every 40,000 seeds; partial coverage is reported as partial.
"""
import importlib.util
import json
import os
import sys
import time

ARGV = list(sys.argv)
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("bf", os.path.join(HERE, "blind_fast.py"))
sys.argv = ["x"]
bf = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bf)

N = bf.N
C = bf.C
L = bf.L
screen = bf.blind_fast
sys.path.insert(0, os.path.join(bf.bs._d.L.LP, "analysis", "round19", "G4"))
import gen_tex as GT  # noqa: E402

SEEDS = GT.randomtex_default_seeds()
print(f"random.tex default seeds: {len(SEEDS)}; screen L={L}", flush=True)

STATE = os.path.join(HERE, "randomtex_state.json")
OUT = os.path.join(HERE, "randomtex_hits.jsonl")
start = 0
best = []
if os.path.exists(STATE):
    st = json.load(open(STATE, encoding="utf-8"))
    start = st["next_index"]
    best = st.get("best", [])
    print(f"resuming at seed index {start}/{len(SEEDS)}; null max recorded {st.get('thresh')}",
          flush=True)

# null maximum for this screen at this length, from the lane-18 calibration
THRESH = 1.365
print(f"threshold: null maximum from 2,000 wrong keys = {THRESH}", flush=True)

t0 = time.time()
cells = 0
i = start
CHUNK = 40000
while i < len(SEEDS):
    stop = min(i + CHUNK, len(SEEDS))
    for idx in range(i, stop):
        sd = int(SEEDS[idx])
        K = GT.randomtex_setrannum(sd, L * 4 + 4096)
        for sign in (-1, 1):
            for refl in (0, 1):
                v, nf = screen(C[:L], K, sign=sign, reflect=bool(refl))
                cells += 1
                if v > THRESH:
                    rec = {"seed": sd, "index": idx, "sign": sign, "reflect": refl,
                           "ioc29": v, "paths": nf}
                    with open(OUT, "a", encoding="utf-8") as fh:
                        fh.write(json.dumps(rec) + "\n")
                    print(f"  ** {rec}", flush=True)
                    best.append(rec)
    best.sort(key=lambda r: -r["ioc29"])
    best = best[:40]
    json.dump({"next_index": stop, "cells": cells, "thresh": THRESH, "best": best},
              open(STATE, "w"), indent=1)
    print(f"  seeds {stop}/{len(SEEDS)}  cells {cells}  hits {len(best)}  "
          f"best {best[0]['ioc29']:.3f}" if best else
          f"  seeds {stop}/{len(SEEDS)}  cells {cells}  hits 0", flush=True)
    i = stop

print(f"\ndone: {cells} cells over {len(SEEDS)} seeds x 4 variants; "
      f"{len(best)} cells above {THRESH}", flush=True)
for r in best[:15]:
    print("  ", r, flush=True)
print(f"elapsed {time.time()-t0:.0f}s", flush=True)
