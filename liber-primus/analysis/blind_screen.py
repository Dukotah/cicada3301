#!/usr/bin/env python3
"""A LANGUAGE-FREE adjudicator: does a correct key exist when the plaintext alphabet is relabelled?

Why this lane exists. Every null in this programme is scored by English quadgram log-probability, so
all of them are conditional on the author numbering plaintext symbols in Gematria order. If he
numbered them any other way, a *correct* key reads as noise, and no amount of sweeping would show it.
`R44-A0-UNREPRESENTED-PREMISES` lists this as premise 7 ("plaintext symbols are numbered in Gematria
order -- any relabelling of the plaintext is noise to a language model").

The fix is a statistic invariant under any relabelling of the plaintext: the index of coincidence of
the decoded path. A permutation of the alphabet preserves the symbol distribution exactly, so
IoC(relabel(P)) = IoC(P) for every relabelling; and for English runes IoC x 29 is about 1.2-1.3
against 1.0 for a uniform stream.

IoC is not a sum of per-rune terms, so it cannot drive my Viterbi. Instead this enumerates the legal
skip paths explicitly -- a skip at (i, j) is legal only if
    (C[i] - K[j+2] + K[j]) mod 29 == C[i-1]
(the transition rule dpdecode.py uses, which reproduces the encoder at 0.9994) -- decodes each path,
and takes the maximum IoC x 29 over paths.

Validation, in this order, before any target is read:
  * NULL: wrong keys -> distribution of max IoC x 29.
  * PLANT, plain English            -> must exceed the null maximum.
  * PLANT, PLAINTEXT RELABELLED     -> must still exceed it (this is the point).
  * PLANT, Beaufort and +7 combiner -> must exceed it (combiners must not matter either).
"""
import importlib.util
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("dp", os.path.join(HERE, "dpdecode.py"))
_d = importlib.util.module_from_spec(spec)
sys.argv = ["x"]
spec.loader.exec_module(_d)

m = _d.m
N = _d.N
gp = _d.gp

pages = m.pages_unsolved()
C = [x for pg in pages for x in pg]
L = 120
SEG = C[:L]
print(f"target block {len(C)} runes; screen length {L}", flush=True)

MAXPATHS = 400000


def ioc29(seq):
    n = len(seq)
    if n < 2:
        return 0.0
    cnt = {}
    for x in seq:
        cnt[x] = cnt.get(x, 0) + 1
    return N * sum(v * (v - 1) for v in cnt.values()) / (n * (n - 1))


def blind_max_ioc(cseg, K, sign=1, const=0, reflect=False):
    """Max IoC x 29 over all legal skip paths. Returns (best, n_paths)."""
    n = len(cseg)
    c = [(N - 1 - x) for x in cseg] if reflect else cseg
    Kt = [((sign * x) - const) % N for x in K]
    # states: (j, plaintext tuple)  -- but plaintext tuples explode, so carry counts instead
    states = [(-1, (), ())]          # (j_prev, plain, keyidx_history)
    # iterative DFS over positions with a path cap
    paths = 0
    best = 0.0
    stack = [(0, -1, [])]            # (position, key index at previous position, plaintext list)
    # We do a plain DFS; the branching factor is tiny (legal skips are rare).
    frontier = [(-1, [])]            # (j_used_for_this_position - 1, plaintext so far)
    out = []
    for i in range(n):
        nxt = []
        prev_c = c[i - 1] if i > 0 else None
        for j0, plain in frontier:
            advs = (0,)
            j_full = i + j0 if j0 >= 0 else None
            if prev_c is not None and j0 >= 0 and i + j0 + 2 < len(Kt):
                if (c[i] - Kt[i + j0 + 2] + Kt[i + j0]) % N == prev_c:
                    advs = (0, 2)
                    if (i + j0 + 4 < len(Kt)
                            and (c[i] - Kt[i + j0 + 4] + Kt[i + j0 + 2]) % N == prev_c):
                        advs = (0, 2, 4)
            for adv in advs:
                j_new = (j0 + adv) if j0 >= 0 else (0 if adv == 0 else adv)
                jj = i + j_new
                if jj >= len(Kt):
                    continue
                p = (c[i] - Kt[jj]) % N
                nxt.append((j_new, plain + [p]))
                paths += 1
                if paths > MAXPATHS:
                    break
            if paths > MAXPATHS:
                break
        if paths > MAXPATHS:
            # fall back to a beam: keep the 200 best by a cheap proxy (distinct-symbol count)
            nxt.sort(key=lambda t: -len(set(t[1])))
            nxt = nxt[:200]
            paths = 0
        frontier = nxt
        if not frontier:
            break
    for _j, plain in frontier:
        v = ioc29(plain)
        if v > best:
            best = v
    return best, len(frontier)


# ---------------- validation ----------------
Eng = m.english_stream(L)
K0 = [p % N for i, p in enumerate(_d.__dict__.get("PR", []))] if False else None
from fastprime import primes  # noqa: E402

PR = primes(len(C) * 3 + 4096)
K0 = [p % N for p in PR]

print("\n--- NULL: max IoC x 29 over 400 wrong keys ---", flush=True)
rng = random.Random(3301)
nulls = []
for t in range(400):
    Kx = [rng.randrange(N) for _ in range(L * 3 + 128)]
    v, nf = blind_max_ioc(SEG, Kx)
    nulls.append(v)
nulls.sort()
nmax = nulls[-1]
nmu = sum(nulls) / len(nulls)
print(f"  null mean {nmu:.3f} sd {(sum((x-nmu)**2 for x in nulls)/len(nulls))**.5:.3f} "
      f"max {nmax:.3f} (n={len(nulls)})", flush=True)
print(f"  reference: IoC x 29 is 1.0 for a uniform stream, ~1.2-1.3 for English", flush=True)


def plant(plain, K, sign=1, const=0, reflect=False, label=""):
    Kt = [((sign * x) - const) % N for x in K]
    cp = [(p + Kt[i]) % N for i, p in enumerate(plain)]
    c = [(N - 1 - x) for x in cp] if reflect else cp
    v, nf = blind_max_ioc(c, K, sign=sign, const=const, reflect=reflect)
    print(f"  PLANT {label:34s} max IoC x 29 = {v:.3f}  (null max {nmax:.3f}) "
          f"{'PASS' if v > nmax else 'FAIL'}  paths kept {nf}", flush=True)
    return v


print("\n--- PLANTS (each must beat the null maximum) ---", flush=True)
res = {}
res["english"] = plant(Eng, K0, label="plain English, standard combiner")
perm = list(range(N))
random.Random(7).shuffle(perm)
Eng_relab = [perm[x] for x in Eng]
res["relabelled"] = plant(Eng_relab, K0,
                          label="plaintext RELABELLED (the point)")
res["beaufort"] = plant(Eng, K0, sign=-1, label="Beaufort combiner")
res["const7"] = plant(Eng, K0, const=7, label="combiner constant +7")
res["reflect"] = plant(Eng, K0, reflect=True, label="reflected ciphertext")

ok = all(v > nmax for v in res.values())
print(f"\nall plants above the null maximum: {ok}", flush=True)
if not ok:
    print("REFUSE: the adjudicator cannot see a correct key it was given; "
          "no target reading is admissible.", flush=True)
    raise SystemExit(1)

json.dump({"L": L, "null_mean": nmu, "null_max": nmax, "plants": res, "pass": ok},
          open(os.path.join(HERE, "blind_screen_control.json"), "w"), indent=1)
print("wrote blind_screen_control.json", flush=True)
