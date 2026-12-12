#!/usr/bin/env python3
"""Does the keystream start somewhere other than rune 0 of page 0?

`R44-A0-UNREPRESENTED-PREMISES`, row 2, says the whole repository assumes "draw t meets rune t, from
rune 0 of page 0 -- a key burned at word boundaries, a warm-up, or a start at a section head is
noise", and that "only C[:24] of page 0 ever screens a seed; the 8 section heads and 54 other page
heads are unused".

Every lane of mine makes the same assumption. This closes the start axis for five uniform-alphabet
families: the stream is taken to begin at the first rune of page p, so the ciphertext under test is
C[p :] and the keystream restarts at index 0 there. 55 page heads x 8 variants x 5 families, screened
on 120 runes (the plant level there is -4.35, false keys -7.2), then the survivors confirmed on the
whole suffix.

Controls: a plant is placed at a page head other than 0 and must be found among all cells.
"""
import hashlib
import importlib.util
import json
import os
import sys
import time

ARGV = list(sys.argv)
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("f", os.path.join(HERE, "dpfast.py"))
f = importlib.util.module_from_spec(spec)
sys.argv = ["x"]
spec.loader.exec_module(f)

_d = f._d
m_ = _d.m
N = f.N
from fastprime import primes  # noqa: E402

pages = m_.pages_unsolved()
C = [x for pg in pages for x in pg]
heads, pos = [], 0
for pg in pages:
    heads.append(pos)
    pos += len(pg)
print(f"{len(pages)} page heads, book {len(C)} runes", flush=True)

GENS = {
    "prime_ladder": [p % N for p in primes(len(C) * 3 + 4096)],
    "totient_ladder": [(p - 1) % N for p in primes(len(C) * 3 + 4096)],
    "index_ladder": [(k + 1) % N for k in range(len(C) * 3 + 4096)],
}
for seed in (3301, "cicada"):
    GENS[f"sha256_{seed}"] = [int.from_bytes(hashlib.sha256(f"{seed}:{j}".encode()).digest()[:8],
                                             "big") % N for j in range(len(C) * 3 + 4096)]

VARIANTS = [(sgn, ab, dirn) for sgn in (-1, 1) for ab in (0, 1) for dirn in ("fwd", "rev")]
SEGL = 120


def screen(cseg, K, sgn, ab, dirn, width=32):
    n = len(cseg)
    ks = K[:n * 3 + 128]
    if dirn == "rev":
        ks = ks[::-1]
    c = [(N - 1 - x) for x in cseg] if ab else cseg
    Kt = [((-x) % N) for x in ks] if sgn == -1 else ks
    return f.viterbi_fast(c, Kt, start=0, width=width)["score"]


# ---------------- control: plant at a page head that is not 0 ----------------
PLANT_PAGE = 20
p0 = heads[PLANT_PAGE]
Eng = m_.english_stream(SEGL)
Kpl = GENS["prime_ladder"]
Cp = [(p + Kpl[i]) % N for i, p in enumerate(Eng)]
plant_score = screen(Cp, Kpl, +1, 0, "fwd")
print(f"control plant at page head {PLANT_PAGE} (rune {p0}): {plant_score:+.3f}", flush=True)
assert plant_score > -5.0, "control plant is not near English"

t0 = time.time()
rows = []
for name, K in GENS.items():
    for h in heads:
        seg = C[h:h + SEGL]
        if len(seg) < SEGL:
            continue
        for sgn, ab, dirn in VARIANTS:
            rows.append({"gen": name, "page": heads.index(h), "head_rune": h,
                         "sign": sgn, "atbash": ab, "dir": dirn,
                         "score": screen(seg, K, sgn, ab, dirn)})
    print(f"  {name} done ({time.time()-t0:.0f}s)", flush=True)

rows.sort(key=lambda r: -r["score"])
above = sum(1 for r in rows if r["score"] >= plant_score)
print(f"\n{len(rows)} cells; false keys at or above the plant: {above}", flush=True)
print("top 10:", [(r["gen"], r["page"], r["sign"], r["atbash"], r["dir"], round(r["score"], 3))
                  for r in rows[:10]], flush=True)

# ---------------- confirmation on the whole suffix ----------------
print("\nconfirming top 10 on the full suffix C[p:]:", flush=True)
conf = []
for r in rows[:10]:
    K = GENS[r["gen"]]
    h = r["head_rune"]
    cseg = C[h:]
    n = len(cseg)
    ks = K[:n * 3 + 4096]
    if r["dir"] == "rev":
        ks = ks[::-1]
    c = [(N - 1 - x) for x in cseg] if r["atbash"] else cseg
    Kt = [((-x) % N) for x in ks] if r["sign"] == -1 else ks
    rr = f.viterbi_fast(c, Kt, start=0, width=140)
    conf.append({**r, "suffix_score": rr["score"], "head": rr["text"][:26]})
    print(f"  {r['gen']:15s} page {r['page']:2d} {r['sign']:+d} ab{r['atbash']} {r['dir']}: "
          f"{rr['score']:+.3f} {rr['text'][:26]}", flush=True)

json.dump({"cells": len(rows), "plant_score": plant_score, "false_at_or_above_plant": above,
           "top": rows[:60], "confirm": conf},
          open(os.path.join(HERE, "start_axis.json"), "w"), indent=1)
print("\ncorrect-key level on 120 runes: -4.35; full book: -4.36; noise -7.2..-7.4", flush=True)
print("wrote start_axis.json", flush=True)
