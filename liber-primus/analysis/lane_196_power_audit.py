#!/usr/bin/env python3
"""LANE 196 -- POWER AUDIT: which construction CLASSES can our own scorer physically not see?

The question is not "is the cipher broken", it is "what is the instrument blind to".  A negative
result is worth exactly the power of the test that produced it, and the production sweep
(`lane_driver.py` -> `lane_gpu_drift_kernel.score_kernel`) has ONE transition relation.  This lane
measures the power of that relation, unchanged, against a family of plants built on one plaintext
and one key generator.

INSTRUMENT UNDER TEST (verbatim in phase A; nothing here re-implements it)
    phase A   score_kernel(C, Kg, L2)      lane_gpu_drift_kernel.py
    phase B   beamext(WMAX=8, RMAX=3, SKMAX=0, maxfree=0, lag=0, lam=log supp)
                                           -- asserted bit-identical to phase A (gate G4), so the
                                              fix variants are measured against the same baseline.

WHAT THE PRODUCTION KERNEL IS.  For a printed rune i it enumerates key advances r = 0..3 and admits
the advance only if EVERY skipped key position satisfies

        K[cur + t] == (c_prev - p_new) mod 29        (the repo's `keyskip1` condition, v(acc))

so it is `driftbeam` mode="keyskip1", max_skip=3, max_free=0, plus log(supp) per skip and log(1-supp)
charged when a doublet is printed with r = 0.  Beam width is 8: `score_kernel(..., W=4)` accepts W and
never passes it to the kernel, whose WMAX is the compiled constant 8 -- the argument is dead.

It has NO axis for
    * a key advance that is not doublet-consistent            (max_free > 0, i.e. "permissive"),
    * a plaintext position consumed but not printed            (plaintext drift: V-DELETE / V-SILENT),
    * a second key layer                                       (a product keyspace, not a decoder axis).
A class that needs any of those three is outside its transition relation, and a correct key under
such a construction is then scored exactly like a wrong key -- which is what an upstream "0/40" looks
like from the outside and why it says nothing about the construction.

PLANTS.  Plaintext is `data/keys/self_reliance.txt` runes [5000, 5000+L), L in {120, 400}, unspaced,
ONE text for every class, so the achievable LM score (`ideal`) is one number per L and the classes are
compared on the same signal.  Keys are REAL pipeline keys: `glibc_keys_device` streams for seeds
1000..1199, one seed per trial -- 200 trials are 200 seeds of a family the driver actually sweeps.
The null is 1024 further glibc seeds (100000..) scored on the SAME ciphertext, median/sd exactly as
`lane_driver` builds its null; the bar is the project's, z > 5.0 (the driver's lowest `--prebar` /
`counts` threshold and its flag threshold).

POWER.  Fraction of the 200 trials whose true key clears the bar -- the definition the earlier
register audits used (0/40, 0.72, 1.000), and the only one that is a property of the CLASS rather
than of one lucky plant.

CONTROLS (blocking; a lane that fails these measures nothing)
    G1  `keyskip1` (canonical `encipher_keyskip`) power >= 0.90 at both lengths.
    G2  shared-ciphertext batch: one C, 200 rows, the true row must rank first (the driver's shape).
    G3  the null is a null: a fresh null batch's own max z stays below the bar.
    G4  parity: the extended kernel at (RMAX=3, SKMAX=0, maxfree=0, lag=0) == score_kernel to 1e-5.

Usage
    python3 lane_196_power_audit.py baseline      # the table in LANE-196-POWER-AUDIT.md
    python3 lane_196_power_audit.py fix           # the two proposed decoder edits, same measurement
    python3 lane_196_power_audit.py bench         # seeds/s for the baseline and every fix variant
    python3 lane_196_power_audit.py all
"""
from __future__ import annotations

import json
import math
import os
import random
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
_cand = [os.path.abspath(os.path.join(HERE, "..")),
         os.path.abspath(os.path.join(HERE, "..", "repo", "liber-primus"))]
LP = next((c for c in _cand if os.path.isdir(os.path.join(c, "src"))), _cand[0])
if os.path.join(LP, "src") not in sys.path:
    sys.path.insert(0, os.path.join(LP, "src"))

import lane_keyspace_batch as KB          # noqa: E402
import lane_continuous2 as lc             # noqa: E402
import lane_gpu_drift_kernel as GK        # noqa: E402

N = 29
SUPP = 0.83                 # the repo's strict-filter acceptance (lane_keyskip_markov.SUPP)
KSUPP = 0.812884            # the production kernel's model constant (score_kernel default)
BAR = 5.0                   # project bar, z
TRIALS = 200
NNULL = 1024
NULL_SEED0 = 100000
TRIAL_SEED0 = 1000          # not 0: glibc srandom(0) == srandom(1), so seed 0 duplicates seed 1
KMARGIN = 1400              # lane_driver: m = len(C) + 1400


# --------------------------------------------------------------------------- plants
def plant_keyskip1(K, P, supp=SUPP, rng=None):
    """The repo's canonical strict filter: a rejection burns ONE draw.  == `encipher_keyskip`."""
    rng = rng or random.Random(3301)
    C, used, j, prev = [], [], 0, None
    for p in P:
        while True:
            c = (p + K[j]) % N
            if prev is not None and c == prev and rng.random() < supp:
                j += 1
                continue
            break
        C.append(c); used.append(j); j += 1; prev = c
    return C, used


def plant_keyskip2(K, P, supp=SUPP, rng=None):
    """`skip_by_two` -- the project's name for this is keyskip2: a rejection burns TWO draws."""
    rng = rng or random.Random(3301)
    C, used, j, prev = [], [], 0, None
    for p in P:
        while True:
            c = (p + K[j]) % N
            if prev is not None and c == prev and rng.random() < supp:
                j += 2
                continue
            break
        C.append(c); used.append(j); j += 1; prev = c
    return C, used


def plant_del_k(K, P, k):
    """Key-only deletion: every k-th key symbol is never used.  No doublet logic at all."""
    C, used, j = [], [], 0
    for i, p in enumerate(P):
        C.append((p + K[j]) % N); used.append(j)
        j += 1
        if (i + 1) % k == 0:
            j += 1                      # this key symbol is deleted
    return C, used


def plant_freeskip(K, P, q, rng=None):
    """Silent key advance: with probability q the key advances and no rune is printed."""
    rng = rng or random.Random(4242)
    C, used, j = [], [], 0
    for p in P:
        while rng.random() < q:
            j += 1
        C.append((p + K[j]) % N); used.append(j)
        j += 1
    return C, used


def plant_twolayer(K1, K2, P):
    """Two successive additive layers, independent cursors."""
    C, used = [], []
    for i, p in enumerate(P):
        C.append((p + K1[i] + K2[i]) % N); used.append(i)
    return C, used


def plant_vback(K, P, supp=SUPP, rng=None):
    """Rejection loop with a non-monotonic rollback, cipher-side trigger.

    If the symbol about to be printed equals the previous printed symbol, the key rolls forward and
    NOTHING is printed; the roll repeats until the symbol differs.  The roll length is geometric and
    unbounded -- that is the "free / non-monotonic" part, and it is the part a capped refusal count
    cannot represent past the cap.
    """
    rng = rng or random.Random(777)
    C, used, j, prev = [], [], 0, None
    for p in P:
        while True:
            c = (p + K[j]) % N
            if prev is not None and c == prev and rng.random() < supp:
                j += 1
                continue
            break
        C.append(c); used.append(j); j += 1; prev = c
    return C, used


def plant_vback_pt(K, P, supp=SUPP, rng=None):
    """Rejection loop triggered by the PLAINTEXT doublet (output symbol read as the plaintext rune)."""
    rng = rng or random.Random(778)
    C, used, j, prevp = [], [], 0, None
    for p in P:
        while True:
            if prevp is not None and p == prevp and rng.random() < supp:
                j += 1
                continue
            break
        C.append((p + K[j]) % N); used.append(j); j += 1; prevp = p
    return C, used


def plant_vdelete(K, P, delta=0.187, supp=SUPP, rng=None):
    """The project's own fitted leak (round48/M1, delta = 0.187): strict filter, then drop runes.

    A dropped rune takes its plaintext rune AND its key symbol with it, so between two printed runes
    the plaintext advanced by s+1 -- plaintext drift, for which a key-only drift decoder has no axis.
    """
    rng = rng or random.Random(999)
    A, Aused = plant_keyskip1(K, P, supp=supp, rng=rng)
    C, used = [], []
    for i, a in enumerate(A):
        if rng.random() < delta:
            continue
        C.append(a); used.append(Aused[i])
    return C, used


# --------------------------------------------------------------------------- helpers
def ideal_score(L2, P):
    """LM term of the true plaintext path: the ceiling any decoder could reach on this plant."""
    return float(np.mean([L2[P[i], P[i + 1]] for i in range(len(P) - 1)]))


# --------------------------------------------------------------------------- extended kernel
SRC_TMPL = r"""
#define WMAX   @WMAX@
#define RMAX   @RMAX@
#define SKMAX  @SKMAX@
#define CMAX   (WMAX * (RMAX + 1) * (SKMAX + 1))

extern "C" __global__ void beamext(
    const signed char* __restrict__ K,
    const signed char* __restrict__ C,
    const float* __restrict__ L2T,       /* 29*29: log T^1                          */
    const float* __restrict__ PT,        /* (SKMAX+1)*29*29: log T^(s+1)            */
    int B, int n, int m, long long keyStride,
    float logs, float lognf, float lam, float logdelta,
    int maxfree, int lag,
    float* __restrict__ out)
{
    __shared__ float L[29 * 29];
    for (int t = threadIdx.x; t < 29 * 29; t += blockDim.x) L[t] = L2T[t];
    __syncthreads();

    int b = blockIdx.x * blockDim.x + threadIdx.x;
    if (b >= B) return;
    const signed char* Kb = K + (long long)b * keyStride;

    int cur[WMAX]; int pp[WMAX]; float val[WMAX];
    int cnt = 1;
    cur[0] = 1;
    pp[0]  = ((int)C[0] - (int)Kb[0]) % 29; if (pp[0] < 0) pp[0] += 29;
    val[0] = 0.0f;

    int cc[CMAX]; int pn[CMAX]; float vv[CMAX];

    for (int i = 1; i < n; i++) {
        int ci = (int)C[i], cprev = (int)C[i - 1];
        bool same = (ci == cprev);
        int k = 0;
        for (int s = 0; s <= SKMAX; s++) {
            for (int r = 0; r <= RMAX; r++) {
                int need = r;                            /* filter skips (v(acc) applies)   */
                int d = r + (lag ? s : 0);               /* total key advance               */
                for (int w = 0; w < cnt; w++) {
                    int j = cur[w] + d;
                    if (j >= m) continue;
                    int pnew = (ci - (int)Kb[j]) % 29; if (pnew < 0) pnew += 29;
                    int expl = 0;
                    if (need > 0) {
                        int target = (cprev - pnew) % 29; if (target < 0) target += 29;
                        for (int t = 0; t < need; t++) if ((int)Kb[cur[w] + t] == target) expl++;
                        if (need - expl > maxfree) continue;
                    }
                    float v;
                    if (lag) {
                        v = val[w] + PT[s * 841 + pp[w] * 29 + pnew] + (float)s * logdelta
                            + (float)need * logs - (float)(need - expl) * lam;
                        if (d == 0 && same) v += lognf;
                    } else {
                        v = val[w] + L[pnew * 29 + pp[w]] + (float)need * logs
                            - (float)(need - expl) * lam;
                        if (d == 0 && same) v += lognf;
                    }
                    if (k >= CMAX) continue;
                    cc[k] = j + 1; pn[k] = pnew; vv[k] = v; k++;
                }
            }
        }
        if (k == 0) { out[b] = -1e9f / (float)n; return; }
        int take = k < WMAX ? k : WMAX;
        for (int a = 0; a < take; a++) {
            int bi = a;
            for (int c2 = a + 1; c2 < k; c2++) if (vv[c2] > vv[bi]) bi = c2;
            int tc = cc[bi]; cc[bi] = cc[a]; cc[a] = tc;
            int tp = pn[bi]; pn[bi] = pn[a]; pn[a] = tp;
            float tv = vv[bi]; vv[bi] = vv[a]; vv[a] = tv;
            cur[a] = cc[a]; pp[a] = pn[a]; val[a] = vv[a];
        }
        cnt = take;
    }
    float best = val[0];
    for (int w = 1; w < cnt; w++) if (val[w] > best) best = val[w];
    out[b] = best / (float)n;
}
"""

_pt_cache = {}
_kern_cache = {}


def powers_table(L2, kmax=3):
    """log T^(n+1) for n = 0..kmax from the same bigram the pipeline uses."""
    key = (kmax, id(L2))
    if key in _pt_cache:
        return _pt_cache[key]
    T = np.exp(L2)
    T = T / T.sum(axis=1, keepdims=True)
    out = np.empty((kmax + 1, N, N), dtype=np.float32)
    Pk = T.copy()
    for s in range(kmax + 1):
        out[s] = np.log(np.maximum(Pk, 1e-30)).astype(np.float32)
        Pk = Pk @ T
    _pt_cache[key] = out
    return out


def _kern(WMAX, RMAX, SKMAX):
    import cupy as cp
    tag = (WMAX, RMAX, SKMAX)
    if tag not in _kern_cache:
        src = SRC_TMPL.replace("@WMAX@", str(WMAX)).replace("@RMAX@", str(RMAX)).replace("@SKMAX@", str(SKMAX))
        _kern_cache[tag] = cp.RawKernel(src, "beamext")
    return _kern_cache[tag]


def beamext(C, Kg, L2, maxfree=0, lam=None, rmax=3, skmax=0, lag=0,
            supp=KSUPP, delta=0.187, WMAX=8):
    """The production relation plus three axes it does not have.

    (maxfree=0, lag=0, rmax=3) IS the production kernel -- asserted by gate G4.
    maxfree  : how many advanced key positions need not satisfy v(acc)  (the blind axis #1)
    lag=1    : allow s printed-rune positions to be dropped, LM term log T^(s+1)  (blind axis #2)
    lam      : CHARGE in nats per unexplained advance.  The kernel maximises the score, so this is
               subtracted; passing it with a `+` turns every unexplained skip into a reward of lam
               and silently destroys the control (measured: power 0.000 at lam = +2 and +12, W = 8/16/32).
    """
    import cupy as cp
    if lam is None:
        lam = math.log(supp)
    B, m = int(Kg.shape[0]), int(Kg.shape[1])
    n = len(C)
    Cg = cp.asarray(np.asarray(C, dtype=np.int8))
    L2T = cp.asarray(np.ascontiguousarray(L2.T), dtype=cp.float32)
    PT = cp.asarray(powers_table(L2, kmax=max(1, skmax)))
    out = cp.empty(B, dtype=cp.float32)
    kern = _kern(WMAX, rmax, max(0, skmax))
    threads = 128
    kern((int((B + threads - 1) // threads),), (threads,),
         (Kg, Cg, L2T, PT, np.int32(B), np.int32(n), np.int32(m), np.int64(m),
          np.float32(math.log(supp)), np.float32(math.log(max(1e-12, 1.0 - supp))),
          np.float32(lam), np.float32(math.log(delta)),
          np.int32(maxfree), np.int32(lag), out))
    return out.get()


# --------------------------------------------------------------------------- harness
def keys_host(seed0, count, m):
    return np.asarray(GK.glibc_keys_device(np.arange(seed0, seed0 + count, dtype=np.uint32), m).get())


def zscore(score, null):
    med = float(np.median(null))
    sd = float(np.std(null))
    return (float(score) - med) / max(sd, 1e-9), med, sd


ROWS = [
    ("A0 keyskip1 (control)", "keyskip1"),
    ("A1 keyskip2 / skip_by_two", "keyskip2"),
    ("B1 delete every 2nd key", "del2"),
    ("B2 delete every 3rd key", "del3"),
    ("C1 free-skip q=0.12", "free012"),
    ("D1 two-layer, summed key", "layer_sum"),
    ("D2 two-layer, layer-1 only", "layer_k1"),
    ("E1 V-BACK ct, unbounded roll", "vback"),
    ("E2 V-BACK pt, unbounded roll", "vback_pt"),
    ("F1 V-DELETE d=0.187 (pt drift)", "vdelete"),
]
LABEL = {k: lab for lab, k in ROWS}


def build(key, K, P, rng, K2=None):
    if key == "keyskip1":
        C, used = plant_keyskip1(K, P, rng=rng); return C, K
    if key == "keyskip2":
        C, used = plant_keyskip2(K, P, rng=rng); return C, K
    if key == "del2":
        C, used = plant_del_k(K, P, 2); return C, K
    if key == "del3":
        C, used = plant_del_k(K, P, 3); return C, K
    if key == "free012":
        C, used = plant_freeskip(K, P, 0.12, rng=rng); return C, K
    if key == "layer_sum":
        C, used = plant_twolayer(K, K2, P); return C, (K + K2) % N
    if key == "layer_k1":
        C, used = plant_twolayer(K, K2, P); return C, K
    if key == "vback":
        C, used = plant_vback(K, P, rng=rng); return C, K
    if key == "vback_pt":
        C, used = plant_vback_pt(K, P, rng=rng); return C, K
    if key == "vdelete":
        C, used = plant_vdelete(K, P, rng=rng); return C, K
    raise KeyError(key)


class Env:
    """Per-length keys and the LM, built once."""

    def __init__(self, L, trials, nnull):
        import cupy as cp
        self.L, self.trials, self.nnull = L, trials, nnull
        self.P = lc.english_stream(L, off=5000)
        self.m = L + KMARGIN
        self.L2 = KB.model()
        self.Ktr = keys_host(TRIAL_SEED0, trials, self.m)
        self.K2 = keys_host(TRIAL_SEED0 + 50000, trials, self.m)
        self.Kn = cp.asarray(keys_host(NULL_SEED0, nnull, self.m))
        self.ideal = ideal_score(self.L2, self.P)


def measure(env, key, scorer, trials=None):
    """200 plants, per-trial null on the same ciphertext -> z of the true key."""
    import cupy as cp
    trials = trials or env.trials
    zs, raw, meds = [], [], []
    for t in range(trials):
        rng = random.Random("196|%s|%d|%d" % (key, t, env.L))
        C, Kt = build(key, env.Ktr[t], env.P, rng, K2=env.K2[t])
        s_true = float(scorer(C, cp.asarray(Kt.reshape(1, -1)))[0])
        s_null = scorer(C, env.Kn)
        z, med, _ = zscore(s_true, s_null)
        zs.append(z); raw.append(s_true); meds.append(med)
    zs = np.array(zs); raw = np.array(raw)
    return {"power_bar5": float(np.mean(zs > BAR)),
            "power_bar5_5": float(np.mean(zs > 5.5)),
            "power_bar7": float(np.mean(zs > 7.0)),
            "z_mean": float(zs.mean()), "z_med": float(np.median(zs)),
            "z_max": float(zs.max()), "z_min": float(zs.min()),
            "score_true_mean": float(raw.mean()), "ideal": env.ideal,
            "null_median_mean": float(np.mean(meds)),
            "gap_to_ideal": float(env.ideal - raw.mean()), "L": env.L, "trials": trials}


def run_baseline(trials, nnull, only=None):
    rows = {}
    for L in (120, 400):
        env = Env(L, trials, nnull)
        print("  -- L=%d  ideal LM score of the true path = %.4f" % (L, env.ideal))
        for label, key in ROWS:
            if only and key not in only:
                continue
            t0 = time.time()
            r = measure(env, key, lambda C, Kg: GK.score_kernel(C, Kg, env.L2))
            rows["%s|L%d" % (key, L)] = r
            print("  %-32s power(z>5)=%.3f  z_med=%6.2f  score=%7.3f  ideal=%7.3f  gap=%+6.3f (%.1fs)"
                  % (label, r["power_bar5"], r["z_med"], r["score_true_mean"], env.ideal,
                     r["gap_to_ideal"], time.time() - t0))
    return rows


# --------------------------------------------------------------------------- gates
def gate_parity(trials=4):
    """G4: beamext(RMAX=3, SKMAX=0, maxfree=0, lag=0) reproduces score_kernel on every plant.

    RMAX=3 because production loops `for (r = 0; r <= RMAX; r++)` with RMAX=3: it admits a key
    advance of 0..3, i.e. `driftbeam` max_skip=3, although its own docstring says 0..2.
    """
    import cupy as cp
    env = Env(200, trials, 8)
    worst = 0.0
    for t in range(trials):
        for key in ("keyskip1", "keyskip2", "del2", "free012", "vback", "vdelete"):
            rng = random.Random("par|%s|%d" % (key, t))
            C, Kt = build(key, env.Ktr[t], env.P, rng, K2=env.K2[t])
            Kg = cp.asarray(Kt.reshape(1, -1))
            a = float(GK.score_kernel(C, Kg, env.L2)[0])
            b = float(beamext(C, Kg, env.L2, maxfree=0, rmax=3, skmax=0, lag=0)[0])
            worst = max(worst, abs(a - b))
    ok = worst < 1e-5
    print("G4 parity beamext(maxfree=0,rmax=3) vs score_kernel: worst |delta| = %.2e -> %s"
          % (worst, "PASS" if ok else "FAIL"))
    return ok


def gate_batch():
    """G2: the driver's own shape -- ONE ciphertext, 200 rows, true row must rank first."""
    import cupy as cp
    env = Env(400, 200, 8)
    rng = random.Random("gate2")
    C, _ = plant_keyskip1(env.Ktr[0], env.P, rng=rng)
    sc = GK.score_kernel(C, cp.asarray(env.Ktr), env.L2)
    r = int(np.argsort(-sc)[0])
    z, _, _ = zscore(sc[0], sc[1:])
    ok = (r == 0) and z > BAR
    print("G2 shared-C 200-row batch: true row rank %d/200, z=%.1f -> %s"
          % (r + 1, z, "PASS" if ok else "FAIL"))
    return ok


def gate_null(nnull=4096):
    """G3: the null is a null -- a fresh null batch's own max z stays under the bar."""
    import cupy as cp
    env = Env(120, 2, 2 * nnull)
    K = keys_host(NULL_SEED0 + 70000, 2 * nnull, env.m)
    rng = random.Random("gate3")
    C, _ = plant_keyskip1(K[0], env.P, rng=rng)
    a = GK.score_kernel(C, cp.asarray(K[:nnull]), env.L2)
    b = GK.score_kernel(C, cp.asarray(K[nnull:]), env.L2)
    z, _, _ = zscore(b.max(), a)
    ok = z < BAR
    print("G3 null-vs-null: max z of a fresh %d-key null = %.2f -> %s"
          % (nnull, z, "PASS" if ok else "FAIL"))
    return z < BAR


def gate_deadW():
    """Does score_kernel's W argument reach the kernel?  (If not, the beam width is 8, not 4.)"""
    import cupy as cp
    env = Env(300, 3, 64)
    rng = random.Random("gateW")
    C, _ = plant_keyskip1(env.Ktr[0], env.P, rng=rng)
    Kg = cp.asarray(env.Ktr[:1])
    a = float(GK.score_kernel(C, Kg, env.L2, W=1.0)[0])
    b = float(GK.score_kernel(C, Kg, env.L2, W=64.0)[0])
    dead = abs(a - b) < 1e-9
    c = float(beamext(C, Kg, env.L2, maxfree=0, rmax=3, skmax=0, lag=0, WMAX=8)[0])
    d = float(beamext(C, Kg, env.L2, maxfree=0, rmax=3, skmax=0, lag=0, WMAX=4)[0])
    wid = "WMAX=8 matches production, WMAX=4 does not" if abs(c - a) < 1e-5 <= abs(d - a) else "undetermined"
    print("G5 dead W argument: W=1 -> %.6f, W=64 -> %.6f (identical: %s); %s" % (a, b, dead, wid))
    return dead


# --------------------------------------------------------------------------- fix + bench
FIXES = [
    # (class, tag, kwargs).  The point of the grid is that `lam` is not a knob but the CLASS PRIOR:
    # a free advance that happens on every 2nd position has prior 1/2, so its honest charge is
    # -log(1/2) = 0.69 nats, one at 12 % of positions is 2.12, and 12 (the CPU round19/I1 optimum,
    # where the trigger was the 1/29 doublet and not a periodic rate) over-charges a periodic class
    # by 17x.  Everything here is measured; nothing is assumed.
    ("keyskip1", "free_naive_lam2_w8",   dict(maxfree=2, rmax=3, skmax=0, lag=0, lam=2.0, WMAX=8)),
    ("keyskip1", "free_lam12_w8",        dict(maxfree=2, rmax=3, skmax=0, lag=0, lam=12.0, WMAX=8)),
    ("keyskip1", "free_lam12_w16",       dict(maxfree=2, rmax=3, skmax=0, lag=0, lam=12.0, WMAX=16)),
    ("del2",     "free_prior_lam069_w8", dict(maxfree=1, rmax=3, skmax=0, lag=0, lam=0.693, WMAX=8)),
    ("del2",     "free_lam12_w8",        dict(maxfree=1, rmax=3, skmax=0, lag=0, lam=12.0, WMAX=8)),
    ("del2",     "free_prior_lam069_w16", dict(maxfree=1, rmax=3, skmax=0, lag=0, lam=0.693, WMAX=16)),
    ("free012",  "free_prior_lam212_w8", dict(maxfree=2, rmax=4, skmax=0, lag=0, lam=2.12, WMAX=8)),
    ("free012",  "free_prior_lam212_w16", dict(maxfree=2, rmax=4, skmax=0, lag=0, lam=2.12, WMAX=16)),
    ("keyskip2", "free_prior_lam069_w16", dict(maxfree=3, rmax=6, skmax=0, lag=0, lam=0.693, WMAX=16)),
    ("vdelete",  "drift_smax5_lam12_w16", dict(maxfree=2, rmax=6, skmax=5, lag=1, lam=12.0, WMAX=16)),
    ("vdelete",  "drift_smax5_lam19_w16", dict(maxfree=2, rmax=6, skmax=5, lag=1, lam=1.897, WMAX=16)),
]


def run_fix(trials, nnull, classes):
    import cupy as cp
    out = {}
    for L in (120, 400):
        env = Env(L, trials, nnull)
        for key, tag, kw in FIXES:
            if classes and key not in classes:
                continue
            t0 = time.time()
            r = measure(env, key, lambda C, Kg: beamext(C, Kg, env.L2, **kw), trials=trials)
            out["%s|L%d|%s" % (key, L, tag)] = r
            print("  %-10s %-20s L=%3d power(z>5)=%.3f z_med=%6.2f (%.1fs)"
                  % (key, tag, L, r["power_bar5"], r["z_med"], time.time() - t0))
    return out


def bench(n=12956, batches=(512, 1024, 2048)):
    """seeds/s at the real manifest length, baseline and every fix variant."""
    import cupy as cp
    L2 = KB.model()
    rng = np.random.RandomState(7)
    C = list(rng.randint(0, N, n))          # synthetic: the real slot 56 is plaintext, not ciphertext
    m = n + KMARGIN
    print("bench n=%d m=%d (synthetic ciphertext, correct bigram model)" % (n, m))
    out = {}
    GK.score_kernel(C[:64], GK.glibc_keys_device(np.arange(4, dtype=np.uint32), m), L2)
    for B in batches:
        Kg = GK.glibc_keys_device(np.arange(B, dtype=np.uint32), m)
        GK.score_kernel(C, Kg, L2)
        t0 = time.time()
        for _ in range(2):
            GK.score_kernel(C, Kg, L2)
        dt = (time.time() - t0) / 2
        out["baseline|B%d" % B] = round(B / dt, 1)
        print("  baseline            B=%5d  %.3fs  %9.1f seeds/s" % (B, dt, B / dt))
        del Kg
        cp.get_default_memory_pool().free_all_blocks()
    B = 1024
    Kg = GK.glibc_keys_device(np.arange(B, dtype=np.uint32), m)
    seen = set()
    for key, tag, kw in FIXES:
        sig = tuple(sorted(kw.items()))
        if sig in seen:
            continue
        seen.add(sig)
        beamext(C[:64], Kg[:8], L2, **kw)
        t0 = time.time()
        for _ in range(2):
            beamext(C, Kg, L2, **kw)
        dt = (time.time() - t0) / 2
        out[tag + "|B%d" % B] = round(B / dt, 1)
        print("  %-22s B=%5d  %.3fs  %9.1f seeds/s" % (tag, B, dt, B / dt))
    del Kg
    cp.get_default_memory_pool().free_all_blocks()
    return out


def plant_vdelete_pl(K, P, delta=0.187, supp=SUPP, rng=None):
    """`plant_vdelete` that also returns the plaintext index of each printed rune (for `reach`)."""
    rng = rng or random.Random(999)
    A, Aused = plant_keyskip1(K, P, supp=supp, rng=rng)
    C, used, pl = [], [], []
    for i, a in enumerate(A):
        if rng.random() < delta:
            continue
        C.append(a); used.append(Aused[i]); pl.append(i)
    return C, used, pl


def reach(keys, L, trials=40):
    """What (RMAX, maxfree, SMAX) each class *needs* -- geometry only, no GPU, no beam.

    The kernel's cursor sits one PAST the last used key, so the decoder's advance is
    d = used[i] - used[i-1] - 1  (0 for a plain additive rune, 1 for one burned draw).
    The positions it skipped are used[i-1]+1 .. used[i]-1, and v(acc) asks each of them to hold
    target = c_{i-1} - p_i; `expl` counts the ones that do.  A class is representable iff its worst
    (d - expl) is inside the decoder's `maxfree` and its worst d inside `RMAX`; the plaintext lag is
    inside `SMAX` only if the decoder has a plaintext-drift axis at all.
    """
    P = lc.english_stream(L, off=5000)
    out = {}
    for key in keys:
        need_maxfree, need_rmax, need_smax, nviol = 0, 0, 0, 0
        for t in range(trials):
            rng = random.Random("reach|%s|%d|%d" % (key, t, L))
            K = keys_host(TRIAL_SEED0 + t, 1, L + KMARGIN)[0]
            K2 = keys_host(TRIAL_SEED0 + 50000 + t, 1, L + KMARGIN)[0]
            if key == "vdelete":
                C, used, pl = plant_vdelete_pl(K, P, rng=rng)
            elif key in ("layer_sum", "layer_k1"):
                C, used = plant_twolayer(K, K2, P)
                pl = list(range(len(C)))
                if key == "layer_k1":
                    K = K                       # the tool is handed layer 1 only: no true alignment exists
            else:
                if key == "keyskip1":
                    C, used = plant_keyskip1(K, P, rng=rng)
                elif key == "keyskip2":
                    C, used = plant_keyskip2(K, P, rng=rng)
                elif key == "del2":
                    C, used = plant_del_k(K, P, 2)
                elif key == "del3":
                    C, used = plant_del_k(K, P, 3)
                elif key == "free012":
                    C, used = plant_freeskip(K, P, 0.12, rng=rng)
                elif key == "vback":
                    C, used = plant_vback(K, P, rng=rng)
                elif key == "vback_pt":
                    C, used = plant_vback_pt(K, P, rng=rng)
                else:
                    raise KeyError(key)
                pl = list(range(len(C)))
            for i in range(1, len(used)):
                d = used[i] - used[i - 1] - 1
                if d < 0:
                    continue
                target = (C[i - 1] - P[pl[i]]) % N
                expl = 0
                for tt in range(1, d + 1):
                    if (int(K[used[i - 1] + tt]) % N) == target:
                        expl += 1
                need_maxfree = max(need_maxfree, d - expl)
                need_rmax = max(need_rmax, d)
                need_smax = max(need_smax, pl[i] - pl[i - 1] - 1)
                nviol += 1 if (d - expl) > 0 else 0
        out[key] = {"needs_RMAX": need_rmax, "needs_maxfree": need_maxfree,
                    "needs_SMAX": need_smax, "violating_positions": nviol,
                    "representable_by_production": bool(need_maxfree == 0 and need_rmax <= 3
                                                        and need_smax == 0)}
    return out


def main():
    stage = sys.argv[1] if len(sys.argv) > 1 else "all"
    trials = int(sys.argv[2]) if len(sys.argv) > 2 else TRIALS
    nnull = int(sys.argv[3]) if len(sys.argv) > 3 else NNULL
    t0 = time.time()
    report = {"lane": 196, "trials": trials, "nnull": nnull, "bar_z": BAR,
              "supp_kernel": KSUPP, "supp_plant": SUPP,
              "plaintext": "data/keys/self_reliance.txt off=5000", "keys": "glibc seeds 1000..1199",
              "rows": {}, "gates": {}, "fix": {}, "bench": {}, "reach": {}}

    if stage in ("baseline", "all"):
        print("GATES")
        report["gates"]["G2_batch"] = gate_batch()
        report["gates"]["G3_null"] = gate_null()
        report["gates"]["G4_parity"] = gate_parity()
        report["gates"]["G5_deadW"] = gate_deadW()
        print("\nBASELINE: production score_kernel (keyskip1, advance<=3, beam 8, max_free=0)")
        rows = run_baseline(trials, nnull)
        report["rows"] = rows
        g1 = all(rows["keyskip1|L%d" % L]["power_bar5"] >= 0.90 for L in (120, 400))
        report["gates"]["G1_control"] = bool(g1)
        print("G1 control (keyskip1 power >= 0.90 at both lengths): %s" % ("PASS" if g1 else "FAIL"))

    if stage in ("reach", "all"):
        print("\nREACH: the caps each class actually needs (geometry, no beam)")
        r = {}
        for L in (120, 400):
            r.update({"L%d|%s" % (L, k): v for k, v in
                      reach([k for _, k in ROWS], L, trials=min(trials, 40)).items()})
        report["reach"] = r
        for k, v in r.items():
            print("  %-18s needs RMAX=%-2d maxfree=%-2d SMAX=%-2d  violating positions %-4d  production can: %s"
                  % (k, v["needs_RMAX"], v["needs_maxfree"], v["needs_SMAX"],
                     v["violating_positions"], v["representable_by_production"]))

    if stage in ("fix", "all"):
        print("\nFIX: the two decoder edits on the classes they target")
        report["fix"] = run_fix(min(trials, 60), nnull,
                                ("keyskip1", "del2", "free012", "vdelete", "keyskip2"))
        report["bench"] = bench()

    report["seconds"] = round(time.time() - t0, 1)
    path = os.path.join(HERE, "lane_196_power_audit.json")
    if os.path.exists(path):
        # the stages are separate runs; keep the sections the other one measured
        try:
            prev = json.load(open(path, encoding="utf-8"))
            for sec in ("rows", "gates", "fix", "bench", "reach"):
                if not report[sec] and prev.get(sec):
                    report[sec] = prev[sec]
        except Exception as e:
            print("could not merge the previous artifact (%s); writing this stage alone" % e)
    if report["rows"]:
        # the stages run at different trial counts; the baseline count is the one the table quotes
        report["trials_baseline"] = report["rows"]["keyskip1|L120"]["trials"]
        report["trials"] = report["trials_baseline"]
    if report["fix"]:
        report["trials_fix"] = max(v["trials"] for v in report["fix"].values())
    json.dump(report, open(path, "w", encoding="utf-8"), indent=1)
    print("\nwrote %s  (%.1f s)" % (path, report["seconds"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
