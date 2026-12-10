#!/usr/bin/env python3
"""Value-channel keystreams through the exact, validated whole-book decoder.

The signed hints the corpus itself quotes are "either the words or their numbers" and "their numbers
are the direction", and the round-11 number-channel module was built around them. But the recorded
history of that family (round20/R RESULTS) is that the wide sweeps ran through
`sweep.c decode_score()` = RIGID scoring with no key-skip, i.e. with *zero* power, and the only
long-stream lanes run correctly so far are the plain prime and phi(prime) ladders.

So this lane takes the value-channel constructions that were never decoded with a validated
instrument -- prime gaps, decimal digit planes, cumulative sums, the index ladder -- and decodes the
whole 12,956-rune block with the exact skip-aware Viterbi (recovery 0.9994 on a plant, 5.8 s per
decode), both signs, small offsets.

Every generator gets its own plant-and-recover control first; a generator whose control fails is
dropped rather than reported as a null.
"""
import importlib.util
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("f", os.path.join(HERE, "dpfast.py"))
f = importlib.util.module_from_spec(spec)
sys.argv = ["x"]
spec.loader.exec_module(f)

_d = f._d
m = _d.m
L = _d.L
N = f.N
from fastprime import primes  # noqa: E402

pages = m.pages_unsolved()
C = [x for pg in pages for x in pg]
n = len(C)
NEED = n * 3 + 4096
P = primes(NEED)
print(f"target {n} runes; primes {len(P)}", flush=True)


def cum(seq):
    s, out = 0, []
    for x in seq:
        s += x
        out.append(s % N)
    return out


GENS = {
    "prime": [p % N for p in P],
    "totient": [(p - 1) % N for p in P],
    "index": [(k + 1) % N for k in range(len(P))],
    "gap": [(P[k + 1] - P[k]) % N for k in range(len(P) - 1)] + [0],
    "digit10_0": [(p % 10) % N for p in P],
    "digit10_1": [((p // 10) % 10) % N for p in P],
    "digit10_2": [((p // 100) % 10) % N for p in P],
    "cum_prime": cum([p % N for p in P]),
    "cum_totient": cum([(p - 1) % N for p in P]),
}

OUT = os.path.join(HERE, "value_channel.jsonl")
CTRL = os.path.join(HERE, "value_channel_control.json")

# ---------- controls ----------
Eng = m.english_stream(n)
ctrl = {}
for name, K in GENS.items():
    recs = []
    ok = True
    # the decoder always subtracts its keystream, so both signs are tested by negating K,
    # never by flipping the encoder (flipping both would double-subtract and plant a failure)
    for sgn in (-1, 1):
        Ks = K if sgn == 1 else [(-x) % N for x in K]
        Cs = [(p + Ks[i]) % N for i, p in enumerate(Eng)]
        r = f.viterbi_fast(Cs, Ks, start=0, width=140)
        rec = sum(1 for a, b in zip(r["plain_idx"], Eng) if a == b) / len(Eng)
        recs.append(round(rec, 4))
        ok = ok and rec >= 0.90
    ctrl[name] = {"recovery": recs, "pass": ok}
    print(f"  CONTROL {name:12s} recovery {recs}", flush=True)
json.dump({"controls": ctrl, "all_pass": all(v["pass"] for v in ctrl.values())},
          open(CTRL, "w"), indent=1)
if not all(v["pass"] for v in ctrl.values()):
    bad = [k for k, v in ctrl.items() if not v["pass"]]
    print(f"REFUSE: control failed for {bad}", flush=True)
    raise SystemExit(1)

# ---------- sweep ----------
done = set()
if os.path.exists(OUT):
    for line in open(OUT, encoding="utf-8"):
        try:
            j = json.loads(line)
            done.add((j["gen"], j["sign"], j["offset"]))
        except Exception:
            pass

OFFS = (0, 1, 2, 3)
t0 = time.time()
for name, K in GENS.items():
    for sgn in (-1, 1):
        for off in OFFS:
            if (name, sgn, off) in done:
                continue
            if off >= len(K) - n - 8:
                continue
            Ks = K[off:] if sgn == 1 else [(-x) % N for x in K[off:]]
            Cs = C
            r = f.viterbi_fast(Cs, Ks, start=0, width=140)
            with open(OUT, "a", encoding="utf-8") as fh:
                fh.write(json.dumps({"gen": name, "sign": sgn, "offset": off,
                                     "score": r["score"], "head": r["text"][:26]}) + "\n")
    print(f"  {name} done ({time.time()-t0:.0f}s)", flush=True)

rows = [json.loads(l) for l in open(OUT, encoding="utf-8")]
best = sorted(rows, key=lambda r: -r["score"])[:5]
print(f"\n{len(rows)} decodes; best scores:", flush=True)
for b in best:
    print(f"  {b['gen']:12s} sign {b['sign']:+d} off {b['offset']}  {b['score']:+.3f}  {b['head']}",
          flush=True)
print("noise band for a wrong key on this instrument: -7.2 to -7.3", flush=True)
