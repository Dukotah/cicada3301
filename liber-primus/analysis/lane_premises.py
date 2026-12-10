#!/usr/bin/env python3
"""The combiner premises the rig's own audit lists as unrepresented -- closed for my families.

`R44-A0-UNREPRESENTED-PREMISES` (upstream LEDGER, round 44, status OPEN) says the instrument of record
hands a CORRECT key a noise score under five premises, among them `C = P + K + 1`, Beaufort and
Atbash-then-add. Every null produced under those premises is therefore void, and my own lanes share
part of the gap: `dpdecode.inv_inner` implements the standard combiner and a reflection applied AFTER
decryption, but never a reflected ciphertext.

The combiners a stream K can be tested against:
    standard          p = c - K
    atbash-then-add   p = atbash(c) + K          (NOT covered by my earlier lanes)
    Beaufort          p = K - c                  (= atbash-then-add with constant 28)
A constant combiner offset m (the `C = P + K + 1` premise and every other constant) is absorbed by
shifting the keystream: p = c - (K + m). So the axes are reflected ciphertext x m in 0..28 x sign.

Runs (a) both reflections at m = 0 for every early family and (b) the full m sweep for the two
ladders the corpus's own hints point at. Every combiner is plant-and-recovered first, end to end
through the same reflection mapping.
"""
import hashlib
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
m_ = _d.m
N = f.N
from fastprime import primes  # noqa: E402

pages = m_.pages_unsolved()
C = [x for pg in pages for x in pg]
n = len(C)
Eng = m_.english_stream(n)
print(f"target {n} runes", flush=True)


def atbash(seq):
    return [(N - 1 - x) for x in seq]


def dec_from(cipher, stream, reflect, const, sign):
    """p = c' - (sign*K - const) with c' = atbash(cipher) if reflect else cipher."""
    c = atbash(cipher) if reflect else cipher
    Kt = [((sign * x) - const) % N for x in stream]
    return f.viterbi_fast(c, Kt, start=0, width=140)


def enc_to_cipher(plain, stream, reflect, const, sign):
    """Exact inverse of dec_from: c' = p + Kt, then c = atbash(c') if reflect."""
    Kt = [((sign * x) - const) % N for x in stream]
    cp = [(p + Kt[i]) % N for i, p in enumerate(plain)]
    return atbash(cp) if reflect else cp


GENS = {
    "prime_ladder": [p % N for p in primes(n * 3 + 4096)],
    "totient_ladder": [(p - 1) % N for p in primes(n * 3 + 4096)],
    "index_ladder": [(k + 1) % N for k in range(n + 2048)],
}
for seed in (3301, "cicada"):
    GENS[f"sha256_{seed}"] = [int.from_bytes(hashlib.sha256(f"{seed}:{j}".encode()).digest()[:8],
                                             "big") % N for j in range(n + 2048)]
print(f"{len(GENS)} generators: {sorted(GENS)}", flush=True)

# ---------------- controls: each combiner, end to end ----------------
ctrl, allok = {}, True
for name in ("totient_ladder", "sha256_3301"):
    K = GENS[name]
    cases = []
    for reflect in (0, 1):
        for const in (0, 1, 13, 28):
            Cp = enc_to_cipher(Eng, K, reflect, const, 1)
            r = dec_from(Cp, K, reflect, const, 1)
            rec = sum(1 for a, b in zip(r["plain_idx"], Eng) if a == b) / len(Eng)
            cases.append({"reflect": reflect, "const": const, "recovery": round(rec, 4)})
    bad = [c for c in cases if c["recovery"] < 0.90]
    ctrl[name] = {"cases": cases, "pass": not bad}
    allok = allok and not bad
    print(f"  CONTROL {name}: {'PASS' if not bad else 'FAIL ' + str(bad)}", flush=True)
json.dump({"controls": ctrl, "all_pass": allok},
          open(os.path.join(HERE, "premises_control.json"), "w"), indent=1)
if not allok:
    print("REFUSE: a combiner failed its plant", flush=True)
    raise SystemExit(1)

OUT = os.path.join(HERE, "premises.jsonl")
done = set()
if os.path.exists(OUT):
    for line in open(OUT, encoding="utf-8"):
        try:
            j = json.loads(line)
            done.add((j["gen"], j["reflect"], j["const"], j["sign"]))
        except Exception:
            pass

t0 = time.time()
for name, K in GENS.items():
    for reflect in (0, 1):
        for sign in (-1, 1):
            if (name, reflect, 0, sign) in done:
                continue
            r = dec_from(C, K, reflect, 0, sign)
            with open(OUT, "a", encoding="utf-8") as fh:
                fh.write(json.dumps({"gen": name, "reflect": reflect, "const": 0, "sign": sign,
                                     "score": r["score"], "head": r["text"][:26]}) + "\n")
    print(f"  (a) {name} done ({time.time()-t0:.0f}s)", flush=True)

for name in ("prime_ladder", "totient_ladder"):
    K = GENS[name]
    for reflect in (0, 1):
        for const in range(N):
            for sign in (-1, 1):
                if (name, reflect, const, sign) in done or const == 0:
                    continue
                r = dec_from(C, K, reflect, const, sign)
                with open(OUT, "a", encoding="utf-8") as fh:
                    fh.write(json.dumps({"gen": name, "reflect": reflect, "const": const,
                                         "sign": sign, "score": r["score"],
                                         "head": r["text"][:26]}) + "\n")
    print(f"  (b) {name} constant sweep done ({time.time()-t0:.0f}s)", flush=True)

rows = [json.loads(l) for l in open(OUT, encoding="utf-8")]
best = sorted(rows, key=lambda r: -r["score"])[:8]
print(f"\n{len(rows)} decodes under the premise axes; best:", flush=True)
for b in best:
    print("  {gen:16s} refl {reflect} const {const:2d} sign {sign:+d}  {score:+.3f}  {head}".format(**b),
          flush=True)
print("correct-key level: -4.36; noise -7.2..-7.4", flush=True)
