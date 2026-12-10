#!/usr/bin/env python3
"""Does the keystream RESTART at page boundaries, or run continuously through the book?

Why this is worth a lane. Every statistic the rig reports is position-independent: IoC, entropy,
doublet deficit, difference profiles. All of them are blind to the one thing that separates the
two formulations of "one stream":

  continuous   c_i = p_i + K[i + k_i]                       (key cursor never resets)
  per-page     c_i = p_i + K[(i - page_start) + k_i]        (key cursor resets at every page)

Under per-page reset every page shares the SAME key prefix K[0..T). So the ciphertext rune at
within-page offset t is English shifted by the same constant on all 55 pages, and the column
{t} across pages is an English-unigram sample, not a uniform one. Under the continuous
formulation it is uniform. That is a hard, falsifiable difference in the published corpus, and
it is invisible to the flat statistics -- which is exactly why it can still be open.

Method. For each within-page offset t, take the 55 ciphertext runes at that offset. For a
candidate key prefix {K[t]} (from a ladder) subtract it and sum the English-unigram log-likelihood
ratio against uniform. Statistic = sum over t of LLR_t(K[t]). The null (uniform ciphertext,
i.e. continuous keystream) is calibrated by simulation with the same page shapes, so nothing is
assumed about the LLR's distribution; family-wise error is controlled by taking the max over the
four hypotheses in the null.

Controls, both required before any reading:
  * POSITIVE: an English book of the same page shapes, enciphered with per-page-reset totient
    ladder under the rig's own skip-by-two filter, must be detected as significant AND must
    point at the totient ladder.
  * NEGATIVE: the same book enciphered continuously must be non-significant.
A lane whose positive control fails is not allowed to report a null.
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

import math  # noqa: E402
import statistics as st  # noqa: E402

m = _d.m
N = _d.N
SUPP = m.SUPP
gp = _d.gp
sk = m.sk

LP = m.LP
pages = m.pages_unsolved()
LENS = [len(p) for p in pages]
C = [x for pg in pages for x in pg]
TMAX = min(LENS)
print(f"{len(pages)} pages, {len(C)} runes, min page {TMAX}", flush=True)


# ---------------- English unigram over the rune alphabet ----------------
def english_unigram(n_letters=400000):
    txt = open(os.path.join(LP, "data", "kjv.txt"), encoding="utf-8", errors="ignore").read()
    idx = sk.eng_to_idx(txt)[:n_letters]
    cnt = [1] * N
    for x in idx:
        cnt[x] += 1
    tot = sum(cnt)
    return [c / tot for c in cnt]


PU = english_unigram()
UNI = 1.0 / N
LOGP = [math.log(p / UNI) for p in PU]      # LLR of one rune under English vs uniform
TOP = sorted(range(N), key=lambda r: -PU[r])[:6]
print("most common runes:", gp.indices_to_translit(TOP), flush=True)


# ---------------- per-page encipher (reset at every page) ----------------
def enc_pages_reset(P, K, lens, supp=SUPP, seed=3301):
    """Encipher page by page; the key cursor resets to 0 at every page start."""
    rng = random.Random(seed)
    out, pos = [], 0
    for ln in lens:
        j, prev = 0, None
        for p in P[pos:pos + ln]:
            while True:
                c = (p + K[j]) % N
                if prev is not None and c == prev and rng.random() < supp:
                    j += 2
                    continue
                break
            out.append(c)
            j += 1
            prev = c
        pos += ln
    return out


def columns(Cflat, lens, tmax):
    cols, pos = [], 0
    off = 0
    segs = []
    for ln in lens:
        segs.append(Cflat[off:off + ln])
        off += ln
    for t in range(tmax):
        cols.append([s[t] for s in segs])
    return cols


def statistic(cols, ks):
    """sum_t sum_rune count * LLR(rune - k_t)"""
    tot = 0.0
    for t, col in enumerate(cols):
        k = ks[t] % N
        for c in col:
            tot += LOGP[(c - k) % N]
    return tot


def best_shift_per_column(cols):
    out = []
    for col in cols:
        best, bs = -1e18, 0
        for s in range(N):
            v = sum(LOGP[(c - s) % N] for c in col)
            if v > best:
                best, bs = v, s
        out.append((bs, round(best / max(1, len(col)), 3)))
    return out


# ---------------- hypotheses ----------------
P3 = _d.__dict__["_d"].__dict__.get("primes") if False else None
from fastprime import primes  # noqa: E402

NEED = len(C) * 3 + 4096
PR = primes(NEED)
HYPS = {
    "totient_prime": [(p - 1) % N for p in PR],
    "prime": [p % N for p in PR],
}
SIGNS = (+1, -1)    # c = p + K  (sign +1) or c = p - K (sign -1)

HYP = {}
for name, K in HYPS.items():
    for sgn in SIGNS:
        HYP[(name, sgn)] = [sgn * x % N for x in K]

T = 12          # offsets used: page-to-page comparability is best at small t
cols = columns(C, LENS, T)
print(f"columns built: T={T}, n per column {len(cols[0])}", flush=True)

obs = {f"{n}{'+' if s > 0 else '-'}": statistic(cols, ks) for (n, s), ks in HYP.items()}
print("\nobserved LLR (higher = more English-like):", flush=True)
for k, v in sorted(obs.items(), key=lambda kv: -kv[1]):
    print(f"  {k:16s} {v:10.2f}", flush=True)
free = best_shift_per_column(cols)
print("free per-column best shifts:", free, flush=True)
FREE_OBS = max(v for _s, v in free)


# ---------------- null calibration ----------------
def sim_cols(lens, tmax, seed):
    rng = random.Random(seed)
    return [[rng.randrange(N) for _ in range(len(lens))] for _ in range(tmax)]


NSIM = 400
nulls, nullfree = [], []
for s in range(NSIM):
    sc = sim_cols(LENS, T, 90000 + s)
    nulls.append(max(statistic(sc, ks) for ks in HYP.values()))
    nullfree.append(max(v for _s, v in best_shift_per_column(sc)))
nullfree.sort()
fmu, fsd = st.mean(nullfree), st.pstdev(nullfree)
nulls.sort()
mu, sd = st.mean(nulls), st.pstdev(nulls)
print(f"\nnull (max over 4 hyps, {NSIM} sims): mean {mu:.2f} sd {sd:.2f} "
      f"p95 {nulls[int(0.95*NSIM)]:.2f} max {nulls[-1]:.2f}", flush=True)


print(f"FREE-SHIFT family: observed max column mean-LLR {FREE_OBS:+.3f} "
      f"vs null mean {fmu:+.3f} sd {fsd:.3f} "
      f"z {(FREE_OBS-fmu)/fsd:+.2f} p {(sum(1 for x in nullfree if x>=FREE_OBS)+1)/(NSIM+1):.3f}", flush=True)


def pval(v):
    return (sum(1 for x in nulls if x >= v) + 1) / (NSIM + 1)


print("\nfamily-wise p per hypothesis:", flush=True)
for k, v in sorted(obs.items(), key=lambda kv: -kv[1]):
    print(f"  {k:16s} LLR {v:10.2f}  z {(v-mu)/sd:+6.2f}  p {pval(v):.3f}", flush=True)


# ---------------- controls ----------------
P = m.english_stream(len(C))

# POSITIVE: per-page reset, totient ladder, forward sign
Cp = enc_pages_reset(P, HYPS["totient_prime"], LENS)
cc = columns(Cp, LENS, T)
cobs = {f"{n}{'+' if s > 0 else '-'}": statistic(cc, ks) for (n, s), ks in HYP.items()}
cbest = max(cobs.items(), key=lambda kv: kv[1])
cnull = []
for s in range(200):
    sc = sim_cols(LENS, T, 77000 + s)
    cnull.append(max(statistic(sc, ks) for ks in HYP.values()))
cnull.sort()
cmean, csd = st.mean(cnull), st.pstdev(cnull)
cp = (sum(1 for x in cnull if x >= cbest[1]) + 1) / (len(cnull) + 1)
print(f"\nCONTROL positive (per-page reset, totient): best {cbest[0]} "
      f"LLR {cbest[1]:.2f} z {(cbest[1]-cmean)/csd:+.2f} p {cp:.3f} "
      f"(expected totient+)", flush=True)

# NEGATIVE: continuous encipher must not look like any per-page hypothesis
Cc = m.enc_book(P, HYPS["totient_prime"])
nc_ = columns(Cc, LENS, T)
nobs = {f"{n}{'+' if s > 0 else '-'}": statistic(nc_, ks) for (n, s), ks in HYP.items()}
nbest = max(nobs.items(), key=lambda kv: kv[1])
np_ = (sum(1 for x in cnull if x >= nbest[1]) + 1) / (len(cnull) + 1)
print(f"CONTROL negative (continuous, totient):   best {nbest[0]} "
      f"LLR {nbest[1]:.2f} z {(nbest[1]-cmean)/csd:+.2f} p {np_:.3f}", flush=True)

ok_pos = (cp <= 0.05 and cbest[0] == "totient_prime+")
ok_neg = (np_ > 0.05)
print(f"\ncontrols: positive {'PASS' if ok_pos else 'FAIL'}, "
      f"negative {'PASS' if ok_neg else 'FAIL'}", flush=True)
if not (ok_pos and ok_neg):
    print("REFUSE: controls did not both pass; no reading of the target is admissible.", flush=True)

json.dump({"lens": LENS, "T": T, "null_mean": mu, "null_sd": sd,
           "observed": {k: [round(v, 3), round((v - mu) / sd, 3), round(pval(v), 4)]
                        for k, v in obs.items()},
           "control_positive": {"best": cbest[0], "llr": round(cbest[1], 3), "p": cp},
           "control_negative": {"best": nbest[0], "llr": round(nbest[1], 3), "p": np_},
           "controls_pass": bool(ok_pos and ok_neg),
           "free_column_shifts": best_shift_per_column(cols)},
          open(os.path.join(HERE, "page_reset.json"), "w"), indent=1)
print("wrote page_reset.json", flush=True)
