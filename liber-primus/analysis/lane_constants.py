#!/usr/bin/env python3
"""Keystreams from mathematical constants and hash counters, decoded exactly.

What is left after lanes 8-11. Ruled out with power: any periodic key up to period 200, any
prime-derived stream (value/totient/index/gap/digit plane/cumulative), the standard PRNG families,
the ladder offsets, and the value channels. Not yet tried, and cheap: keystreams built from the
decimal expansion of a constant, from a hash of a counter, and from the corpus's own page lengths.

The decoder is the exact skip-aware Viterbi (5.8 s per 12,956-rune pass, 0.9994 on a plant).
Every family is plant-and-recovered first; a family whose control fails is refused, not reported.
"""
import hashlib
import importlib.util
import json
import os
import sys
import time
from decimal import Decimal, getcontext

sys.set_int_max_str_digits(0)   # base conversion of a 22k-digit integer

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("f", os.path.join(HERE, "dpfast.py"))
f = importlib.util.module_from_spec(spec)
sys.argv = ["x"]
spec.loader.exec_module(f)

_d = f._d
m = _d.m
N = f.N
pages = m.pages_unsolved()
C = [x for pg in pages for x in pg]
n = len(C)
NEED = n + 2048          # enough for the key cursor with ~450 skips
print(f"target {n} runes, need {NEED} key values", flush=True)


# ---------------- constants ----------------
def pi_digits(count):
    """Machin: pi = 16*atan(1/5) - 4*atan(1/239), in fixed point, then digits."""
    getcontext().prec = count + 200
    def atan_inv(x):
        x = Decimal(1) / Decimal(x)
        total = term = x
        x2 = x * x
        k = 1
        while True:
            term = -term * x2
            k += 2
            nxt = term / k
            if abs(nxt) < Decimal(10) ** (-(count + 100)):
                break
            total += nxt
        return total
    pi = 16 * atan_inv(5) - 4 * atan_inv(239)
    s = format(pi, "f").replace(".", "")
    return s


def e_digits(count):
    getcontext().prec = count + 200
    s = Decimal(1)
    term = Decimal(1)
    k = 1
    while True:
        term = term / k
        if term < Decimal(10) ** (-(count + 100)):
            break
        s += term
        k += 1
    return format(s, "f").replace(".", "")


def sqrt2_digits(count):
    getcontext().prec = count + 200
    return format(Decimal(2).sqrt(), "f").replace(".", "")


def digits_to_base(dstr, base, need):
    """Interpret the decimal digit string as one big integer, emit base-`base` digits."""
    v = int(dstr[:22500])   # ~15,004 base-29 digits of information
    out = []
    while v > 0 and len(out) < need:
        out.append(v % base)
        v //= base
    while len(out) < need:
        out.append(0)
    return out[:need]


def chunks_mod(dstr, size, need):
    out = []
    for i in range(need):
        chunk = dstr[i * size:(i + 1) * size]
        if len(chunk) < size:
            chunk = chunk.ljust(size, "0")
        out.append(int(chunk) % N)
    return out


print("computing constants...", flush=True)
t0 = time.time()
CDIG = 32000             # 2 digits per value for chunk2 (30,016) + base-29 conversion
PI = pi_digits(CDIG)
EE = e_digits(CDIG)
SQ = sqrt2_digits(CDIG)
print(f"  constants ready in {time.time()-t0:.1f}s (digits {len(PI)}, {len(EE)}, {len(SQ)})",
      flush=True)

GENS = {}
for name, ds in (("pi", PI), ("e", EE), ("sqrt2", SQ)):
    GENS[f"{name}_digit"] = chunks_mod(ds, 1, NEED)          # raw digits 0..9
    GENS[f"{name}_chunk2"] = chunks_mod(ds, 2, NEED)         # 2-digit groups mod 29 (near-uniform)
    GENS[f"{name}_base29"] = digits_to_base(ds, N, NEED)     # positional base-29 expansion


def hash_stream(seed, need, algo="sha256"):
    out = []
    h = getattr(hashlib, algo)
    for j in range(need):
        d = h(f"{seed}:{j}".encode()).digest()
        out.append(int.from_bytes(d[:8], "big") % N)
    return out


for seed in (3301, 2012, 2013, 2014, "cicada", "liberprimus"):
    GENS[f"sha256_{seed}"] = hash_stream(seed, NEED)
GENS["md5_3301"] = hash_stream(3301, NEED, algo="md5")

# the corpus's own page lengths as a stream (repeated, and cumulative)
lens = [len(p) for p in pages]
GENS["page_lengths"] = [(lens[i % len(lens)] + i) % N for i in range(NEED)]
GENS["page_lengths_cum"] = []
_acc = 0
for i in range(NEED):
    _acc = (_acc + lens[i % len(lens)]) % N
    GENS["page_lengths_cum"].append(_acc)

print(f"{len(GENS)} generators: {sorted(GENS)}", flush=True)

OUT = os.path.join(HERE, "constants.jsonl")
CTRL = os.path.join(HERE, "constants_control.json")

# ---------------- controls ----------------
Eng = m.english_stream(n)
ctrl = {}
for name, K in GENS.items():
    recs, ok = [], True
    for sgn in (-1, 1):
        Ks = K if sgn == 1 else [(-x) % N for x in K]
        Cs = [(p + Ks[i]) % N for i, p in enumerate(Eng)]
        r = f.viterbi_fast(Cs, Ks, start=0, width=140)
        rec = sum(1 for a, b in zip(r["plain_idx"], Eng) if a == b) / len(Eng)
        recs.append(round(rec, 4))
        ok = ok and rec >= 0.90
    ctrl[name] = {"recovery": recs, "pass": ok}
json.dump({"controls": ctrl, "all_pass": all(v["pass"] for v in ctrl.values())},
          open(CTRL, "w"), indent=1)
print(f"controls: {sum(1 for v in ctrl.values() if v['pass'])}/{len(ctrl)} pass", flush=True)
if not all(v["pass"] for v in ctrl.values()):
    print("REFUSE:", [k for k, v in ctrl.items() if not v["pass"]], flush=True)
    raise SystemExit(1)

# ---------------- sweep ----------------
done = set()
if os.path.exists(OUT):
    for line in open(OUT, encoding="utf-8"):
        try:
            j = json.loads(line)
            done.add((j["gen"], j["sign"], j["offset"]))
        except Exception:
            pass

OFFS = (0, 1, 2)
t0 = time.time()
for name, K in GENS.items():
    for sgn in (-1, 1):
        for off in OFFS:
            if (name, sgn, off) in done:
                continue
            if off >= len(K) - n - 8:
                continue
            Ks = K[off:] if sgn == 1 else [(-x) % N for x in K[off:]]
            r = f.viterbi_fast(C, Ks, start=0, width=140)
            with open(OUT, "a", encoding="utf-8") as fh:
                fh.write(json.dumps({"gen": name, "sign": sgn, "offset": off,
                                     "score": r["score"], "head": r["text"][:26]}) + "\n")
    print(f"  {name} done ({time.time()-t0:.0f}s)", flush=True)

rows = [json.loads(l) for l in open(OUT, encoding="utf-8")]
best = sorted(rows, key=lambda r: -r["score"])[:5]
print(f"\n{len(rows)} decodes; best:", flush=True)
for b in best:
    print(f"  {b['gen']:20s} sign {b['sign']:+d} off {b['offset']}  {b['score']:+.3f}  {b['head']}",
          flush=True)
print("correct-key level on this corpus length: -4.36; noise -7.2..-7.4", flush=True)
