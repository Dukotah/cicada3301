#!/usr/bin/env python3
"""Target sweep through the language-free adjudicator (relabelling- and combiner-invariant).

Calibrates the null on 2,000 wrong keys, then runs the families that survive every other exclusion
(those with a uniform output alphabet) through the IoC-based screen: prime and totient ladders at
offsets 0..250, the index ladder, two hash counters, and the full pgf default seed space of 8,627,
each under sign +/- and reflected/plain ciphertext.

If a correct key exists under ANY plaintext numbering, this screen sees it, because a relabelling
permutes the plaintext alphabet and leaves the index of coincidence unchanged.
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
spec = importlib.util.spec_from_file_location("bs", os.path.join(HERE, "blind_screen.py"))
bs = importlib.util.module_from_spec(spec)
sys.argv = ["x"]
spec.loader.exec_module(bs)

m = bs.m
N = bs.N
C = bs.C
L = bs.L
blind = bs.blind_max_ioc
from fastprime import primes  # noqa: E402

PR = primes(len(C) * 3 + 4096)
print(f"blind screen at L={L}; target block {len(C)}", flush=True)

# ---------------- null on 2,000 wrong keys ----------------
t0 = time.time()
rng = random.Random(2024)
nulls = []
for _ in range(2000):
    Kx = [rng.randrange(N) for _ in range(L * 4 + 128)]
    v, _nf = blind(C[:L], Kx)
    nulls.append(v)
nulls.sort()
nmax = nulls[-1]
nmu = sum(nulls) / len(nulls)
nsd = (sum((x - nmu) ** 2 for x in nulls) / len(nulls)) ** 0.5
print(f"null (2000 keys): mean {nmu:.3f} sd {nsd:.3f} p99 {nulls[int(0.99*2000)]:.3f} "
      f"max {nmax:.3f}  [{time.time()-t0:.0f}s]", flush=True)

SKIP = os.path.join(HERE, "blind_target.jsonl")
done = set()
if os.path.exists(SKIP):
    for line in open(SKIP, encoding="utf-8"):
        try:
            j = json.loads(line)
            done.add((j["gen"], j["id"], j["sign"], j["reflect"]))
        except Exception:
            pass

hits = []
t0 = time.time()
cells = 0


def test(gen, ident, K, thresh):
    global cells
    for sign in (-1, 1):
        for reflect in (0, 1):
            if (gen, ident, sign, reflect) in done:
                continue
            v, _nf = blind(C[:L], K, sign=sign, reflect=bool(reflect))
            cells += 1
            rec = {"gen": gen, "id": ident, "sign": sign, "reflect": reflect, "ioc29": v}
            with open(SKIP, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(rec) + "\n")
            if v > thresh:
                hits.append(rec)
                print(f"  ** ABOVE NULL MAX: {gen} id={ident} sign={sign:+d} refl={reflect} "
                      f"ioc29={v:.3f}", flush=True)


THRESH = nmax
# ladders, offsets 0..250
for name, K in (("prime_ladder", [p % N for p in PR]), ("totient_ladder", [(p - 1) % N for p in PR])):
    for off in range(0, 251):
        test(name, off, K[off:], THRESH)
    print(f"  {name}: offsets 0..250 done ({time.time()-t0:.0f}s, {cells} cells)", flush=True)

# index ladder and hash counters
test("index_ladder", 0, [(k + 1) % N for k in range(L * 4 + 4096)], THRESH)
for seed in (3301, "cicada"):
    test(f"sha256_{seed}", 0,
         [int.from_bytes(hashlib.sha256(f"{seed}:{j}".encode()).digest()[:8], "big") % N
          for j in range(L * 4 + 4096)], THRESH)
print(f"  index/sha done ({time.time()-t0:.0f}s, {cells} cells)", flush=True)

# pgf default seed space
sys.path.insert(0, os.path.join(bs._d.L.LP, "analysis", "round19", "G4"))
import gen_tex as GT  # noqa: E402

SEEDS = GT.pgf_default_seeds()
for si, sd in enumerate(SEEDS):
    K = GT.pgf_rnd29(int(sd) & 0xFFFFFFFF, L * 4 + 4096)
    test("pgf", sd, K, THRESH)
    if si % 2000 == 0:
        print(f"  pgf seed {si}/{len(SEEDS)} ({time.time()-t0:.0f}s, {cells} cells, "
              f"hits {len(hits)})", flush=True)

print(f"\n{cells} cells; cells above the null max ({nmax:.3f}): {len(hits)}", flush=True)
if hits:
    for h in sorted(hits, key=lambda r: -r["ioc29"])[:20]:
        print("  ", h, flush=True)
else:
    print("  none. No key in this coverage produces a plaintext with English symbol statistics "
          "under any relabelling of the alphabet.", flush=True)
json.dump({"cells": cells, "null_mean": nmu, "null_sd": nsd, "null_max": nmax,
           "hits": hits, "coverage": "ladders offsets 0..250, index, 2 sha256, pgf 8627; "
           "sign +/- x reflected/plain"},
          open(os.path.join(HERE, "blind_target_summary.json"), "w"), indent=1)
print("wrote blind_target_summary.json", flush=True)
