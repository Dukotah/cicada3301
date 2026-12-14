#!/usr/bin/env python3
"""Ciphertext-autokey and difference streams: the deterministic part of the "chain" family.

Why this is not covered by the difference-profile analysis. The rig refuted *plaintext* autokey
(c_i = p_i + p_{i-1}) from the profile of d = (b - a) mod 29: every non-zero diagonal is flat, and
under plaintext autokey each diagonal would carry a plaintext frequency profile. Good - that one is
dead. But the mirror construction runs the other way and needs no keystream at all:

    ciphertext autokey   c_i = p_i + c_{i-1}   =>   p_i = c_i - c_{i-1}

i.e. the plaintext is a fixed function of the ciphertext, computable in one pass, no search. Same for
lag k, both orders, both signs, and for the per-page reset of that construction (the key restarting
at every page start, which the flat difference profile would not have distinguished).

Scoring: quadgram log-probability, unchanged instrument. A correct decode sits near -2.2 (English);
noise sits near -7.3 on this length.
"""
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("dp", os.path.join(HERE, "dpdecode.py"))
_d = importlib.util.module_from_spec(spec)
sys.argv = ["x"]
spec.loader.exec_module(_d)

m = _d.m
N = _d.N
gp = _d.gp
Q = _d.Q

pages = m.pages_unsolved()
C = [x for pg in pages for x in pg]
n = len(C)
Eng = m.english_stream(n)


def sc(seq):
    t = "".join(gp.TRANSLIT[x] for x in seq)
    return Q.score(t) / max(1, len(t) - 3)


# reference levels on this very length
import random as _r
_rng = _r.Random(7)
_rand_stream = [_rng.randrange(N) for _ in range(n)]
_tr = _r.Random(11)
_shuf = list(C)
_tr.shuffle(_shuf)
print(f"reference on this exact length: English plant {sc(Eng):+.3f}; "
      f"uniform iid {sc(_rand_stream):+.3f}; real ciphertext shuffled {sc(_shuf):+.3f}; "
      f"raw ciphertext {sc(C):+.3f}", flush=True)

rows = []


def add(name, seq):
    rows.append({"name": name, "score": round(sc(seq), 4),
                 "head": "".join(gp.TRANSLIT[x] for x in seq[:26])})


# ---- global difference streams: p = f(c_i, c_{i-k}) ----
for k in (1, 2, 3, 4, 5, 6, 7, 8, 13, 29):
    d1 = [(C[i] - C[i - k]) % N for i in range(k, n)]
    d2 = [(C[i - k] - C[i]) % N for i in range(k, n)]
    d3 = [(C[i] + C[i - k]) % N for i in range(k, n)]
    add(f"ct_autokey_sub_k{k}", d1)
    add(f"ct_autokey_revsub_k{k}", d2)
    add(f"ct_autokey_sum_k{k}", d3)

# ---- same, but the key restarts at every page start (key = page-local predecessor) ----
for k in (1, 2, 3, 4, 8, 13):
    d1, d2 = [], []
    for pg in pages:
        for i in range(k, len(pg)):
            d1.append((pg[i] - pg[i - k]) % N)
            d2.append((pg[i - k] - pg[i]) % N)
    add(f"ct_autokey_perpage_k{k}", d1)
    add(f"ct_autokey_perpage_rev_k{k}", d2)

# ---- ciphertext feedback across pages: page p keyed by the previous page's ciphertext ----
for wrap in (True, False):
    K = []
    for pi, pg in enumerate(pages):
        if pi == 0:
            K.extend([0] * len(pg))
            continue
        prev = pages[pi - 1]
        for i in range(len(pg)):
            K.append(prev[i % len(prev)] if wrap else (prev[i] if i < len(prev) else 0))
    add(f"prev_page_ct_key_{'wrap' if wrap else 'trunc'}",
        [(C[i] - K[i]) % N for i in range(n)])

# ---- and the plaintext-autokey mirrors, for completeness (deterministic only for lag 1) ----
for start in range(N):
    seq = [(C[i] - (start if i == 0 else C[i - 1])) % N for i in range(n)]
    rows.append({"name": f"pt_autokey_lag1_start{start}", "score": round(sc(seq), 4),
                 "head": "".join(gp.TRANSLIT[x] for x in seq[:26])})

rows.sort(key=lambda r: -r["score"])
print(f"\n{len(rows)} deterministic decodes; best 8:", flush=True)
for r in rows[:8]:
    print(f"  {r['name']:32s} {r['score']:+.3f}  {r['head']}", flush=True)
json.dump(rows, open(os.path.join(HERE, "autokey.json"), "w"), indent=1)
print("wrote autokey.json", flush=True)
