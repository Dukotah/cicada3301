#!/usr/bin/env python3
"""The rejection model my decoder does NOT implement: a rejection that consumes ONE key draw.

My whole instrument implements `enc_book`'s rule -- on a would-be doublet the key cursor advances by
TWO (`j += 2`) and the attempt is retried -- and its legality condition is
`K[j+2] - K[j] = C[i] - C[i-1]`. The round-44 audit states the condition differently:
`K[j+1] - K[j] = C[i] - C[i-1]`, which is the model where a rejection consumes ONE draw. Its premise
table lists "rejection consumes key" as unrepresented, and every one of my nulls inherits the
double-draw model.

So this builds the single-draw encoder, proves an adjudicator can see it, and then asks whether the
LP2 head answers to it. The screen is the same IoC-of-best-path adjudicator, with the advance set
extended to {0, 1} and the single-draw legality condition. Being IoC-based it stays invariant to the
plaintext numbering, a combiner constant, Beaufort and Atbash, as in lane 18.
"""
import hashlib
import importlib.util
import json
import os
import random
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
Eng = bf.bs.m.english_stream(L)
from fastprime import primes  # noqa: E402


def encode_single_draw(P, K, supp=0.83, seed=3301):
    """c = p + K[j]; on a would-be doublet, discard K[j] (j += 1) and retry, with prob supp."""
    rng = random.Random(seed)
    out, j, prev = [], 0, None
    for p in P:
        while True:
            c = (p + K[j]) % N
            if prev is not None and c == prev and rng.random() < supp:
                j += 1
                continue
            break
        out.append(c)
        j += 1
        prev = c
    return out


def encode_double_draw(P, K, supp=0.83, seed=3301):
    rng = random.Random(seed)
    out, j, prev = [], 0, None
    for p in P:
        while True:
            c = (p + K[j]) % N
            if prev is not None and c == prev and rng.random() < supp:
                j += 2
                continue
            break
        out.append(c)
        j += 1
        prev = c
    return out


def adjudicate(cseg, K, single=True, sign=1, const=0, reflect=False):
    """Max IoC*29 over legal paths for the chosen rejection model."""
    n = len(cseg)
    c = [(N - 1 - x) for x in cseg] if reflect else cseg
    Kt = [((sign * x) - const) % N for x in K]
    m = len(Kt)
    paths = [(0, 0)]                       # (offset prev, mask)
    for i in range(1, n):
        prev_c = c[i - 1]
        ci = c[i]
        nxt = []
        for o, mask in paths:
            base = i + o
            advs = [0]
            if single:
                if base + 1 < m and (Kt[base + 1] - Kt[base]) % N == (ci - prev_c) % N:
                    advs.append(1)
            else:
                if base + 2 < m and (Kt[base + 2] - Kt[base]) % N == (ci - prev_c) % N:
                    advs.append(2)
                    if base + 4 < m and (Kt[base + 4] - Kt[base + 2]) % N == (ci - prev_c) % N:
                        advs.append(4)
            for a in advs:
                nxt.append((o + a, mask | ((a & 7) << (3 * (i - 1)))))
        paths = nxt
        if len(paths) > 3000:
            paths = paths[:3000]
    best = 0.0
    for o, mask in paths:
        counts = [0] * N
        counts[c[0] - Kt[0]] += 1
        off, mm = 1, mask
        for i in range(1, n):
            off += (mm & 7)
            mm >>= 3
            counts[(c[i] - Kt[i + off - 1]) % N] += 1
        v = N * sum(x * (x - 1) for x in counts) / (n * (n - 1))
        if v > best:
            best = v
    return best


K0 = [p % N for p in primes(L * 6 + 4096)]

print("--- controls: each encoder must be seen by the matching adjudicator ---", flush=True)
Cs = encode_single_draw(Eng, K0)
Cd = encode_double_draw(Eng, K0)
nulls = []
rng = random.Random(7)
for _ in range(200):
    Kx = [rng.randrange(N) for _ in range(L * 6)]
    nulls.append(adjudicate(C[:L], Kx, single=True))
nulls.sort()
print(f"null (single model, 200 keys): max IoC x 29 = {nulls[-1]:.3f}", flush=True)
a = adjudicate(Cs, K0, single=True)
b = adjudicate(Cs, K0, single=False)
c_ = adjudicate(Cd, K0, single=False)
d_ = adjudicate(Cd, K0, single=True)
print(f"  single-draw plant, single model: {a:.3f}   double model: {b:.3f}", flush=True)
print(f"  double-draw plant, double model: {c_:.3f}   single model: {d_:.3f}", flush=True)
ok = a > nulls[-1] and c_ > nulls[-1]
print(f"controls pass: {ok} (plant level must exceed {nulls[-1]:.3f})", flush=True)
if not ok:
    print("REFUSE", flush=True)
    raise SystemExit(1)

print("\n--- target: the LP2 head under the SINGLE-draw model ---", flush=True)
rows, t0 = [], time.time()
# prime and totient ladders at offsets 0..120, index ladder, two hash counters
fams = {
    "prime_ladder": [p % N for p in primes(L * 8 + 4096)],
    "totient_ladder": [(p - 1) % N for p in primes(L * 8 + 4096)],
    "index_ladder": [(k + 1) % N for k in range(L * 8 + 4096)],
}
for seed in (3301, "cicada"):
    fams[f"sha256_{seed}"] = [int.from_bytes(hashlib.sha256(f"{seed}:{j}".encode()).digest()[:8],
                                             "big") % N for j in range(L * 8 + 4096)]
for name, K in fams.items():
    offs = range(0, 121) if "ladder" in name else [0]
    for off in offs:
        Ks = K[off:]
        for sign in (-1, 1):
            for refl in (0, 1):
                v = adjudicate(C[:L], Ks, single=True, sign=sign, reflect=bool(refl))
                rows.append({"gen": name, "offset": off, "sign": sign, "reflect": refl, "ioc29": v})
    print(f"  {name} done ({time.time()-t0:.0f}s)", flush=True)

rows.sort(key=lambda r: -r["ioc29"])
print(f"\n{len(rows)} cells; best 8:", flush=True)
for r in rows[:8]:
    print("  {gen:15s} off {offset:3d} sign {sign:+d} refl {reflect} ioc29 {ioc29:.3f}".format(**r))
above = sum(1 for r in rows if r["ioc29"] > nulls[-1])
print(f"cells above the null maximum ({nulls[-1]:.3f}): {above}", flush=True)
json.dump({"null_max": nulls[-1], "plants": {"single": a, "double": c_},
           "cells": len(rows), "above": above, "top": rows[:20]},
          open(os.path.join(HERE, "single_draw.json"), "w"), indent=1)
print("wrote single_draw.json", flush=True)
