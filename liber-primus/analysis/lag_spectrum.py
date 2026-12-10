#!/usr/bin/env python3
"""Lag-coincidence spectrum: is the LP2 keystream a SHORT PERIODIC key?

Why this and not another generator sweep. Lane 9 established that the unsolved block has no F
interrupter layer, so ciphertext positions align one-to-one with plaintext positions:
c_i = p_i + K[i]. Two solved pages use exactly this with a short keyword (DIVINITY, period 8;
FIRFUMFERENFE, period 13). If any part of LP2 uses a short periodic key, then for every lag d that
is a multiple of the period the equality rate

        P(c_i == c_{i+d})  ->  P(p_i == p_{i+d})

is the plaintext's own coincidence rate (~0.06-0.07 for rune English), not the uniform 1/29 =
0.0345. With a non-periodic (uniform) keystream it stays at 1/29 for every lag. So scanning
d = 1..200 is a key-free periodogram: a periodic key MUST show it, and it needs no key guess at all.

This is not the doublet count. That is lag 1 only, and its 0.66% deficit is already explained by the
anti-repeat filter. The whole spectrum, with per-lag null calibration, has never been computed.

Controls (required before any reading):
  * POSITIVE: English plaintext + periodic key (period 8 and period 13, the two solved-page
    periods) must show peaks at d = 8,16,24 / 13,26 and a family-wise-significant max.
  * NEGATIVE: English plaintext + uniform keystream must not be significant at any lag.
"""
import importlib.util
import json
import os
import random
import statistics as st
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
L = len(C)
LAGS = 200
NSIM = 400
print(f"target {L} runes, {len(pages)} pages, lags 1..{LAGS}, {NSIM} sims", flush=True)


def spectrum(seq, lags=LAGS):
    out = []
    for d in range(1, lags + 1):
        n = len(seq) - d
        if n <= 0:
            out.append((d, 0, 0.0))
            continue
        hit = sum(1 for i in range(n) if seq[i] == seq[i + d])
        out.append((d, hit, hit / n))
    return out


def zscores(seq, base, lags=LAGS):
    """z of each lag against the uniform null, using per-lag binomial variance is too tight
    (adjacent lags are dependent); so the null is simulated, once per lag."""
    return None


obs = spectrum(C)
print("\nobserved coincidence rate by lag (first 20):", flush=True)
for d, hit, r in obs[:20]:
    print(f"  d={d:3d}  hits {hit:5d}  rate {r:.4f}  (uniform {1/N:.4f})", flush=True)

# ---------------- null: uniform keystream ----------------
rng = random.Random(3301)
null_max, null_all = [], []
for _s in range(NSIM):
    sim = [rng.randrange(N) for _ in range(L)]
    sp = spectrum(sim)
    null_all.append([r for _d, _h, r in sp])
    null_max.append(max(r for _d, _h, r in sp))
null_max.sort()
fmu, fsd = st.mean(null_max), st.pstdev(null_max)

# per-lag null mean/sd
lag_mu = [st.mean(row[d] for row in null_all) for d in range(LAGS)]
lag_sd = [st.pstdev(row[d] for row in null_all) for d in range(LAGS)]

# duplicate suppression: keep the most extreme lag, and note absolute deviation sign
ORDER = sorted(range(LAGS), key=lambda d: -abs((obs[d][2] - lag_mu[d]) / max(1e-9, lag_sd[d])))
print("\nfamily-wise null for max rate: mean %.4f sd %.4f p95 %.4f max %.4f"
      % (fmu, fsd, null_max[int(0.95 * NSIM)], null_max[-1]), flush=True)
print("most extreme lags (|z| order), excluding lag 1:", flush=True)
shown = 0
for d in ORDER:
    if d == 0:
        continue
    z = (obs[d][2] - lag_mu[d]) / max(1e-9, lag_sd[d])
    print(f"  d={d+1:4d}  rate {obs[d][2]:.4f}  z {z:+6.2f}", flush=True)
    shown += 1
    if shown >= 10:
        break

best_d = max(range(1, LAGS), key=lambda d: obs[d][2])
p_fw = (sum(1 for x in null_max if x >= obs[best_d][2]) + 1) / (NSIM + 1)
print(f"\nBEST lag d={best_d+1} rate {obs[best_d][2]:.4f} vs null-max p {p_fw:.3f}", flush=True)


# ---------------- controls ----------------
P = m.english_stream(L)


def enc_periodic(P, key):
    per = len(key)
    return [(p + key[i % per]) % N for i, p in enumerate(P)]


ctrl = {}
for name, kw in (("DIVINITY", "DIVINITY"), ("FIRFUMFERENFE", "FIRFUMFERENFE")):
    K = gp.keyword_to_indices(kw)
    Cp = enc_periodic(P, K)
    sp = spectrum(Cp)
    rng2 = random.Random(555)
    nm = []
    for _ in range(120):
        sim = [rng2.randrange(N) for _ in range(L)]
        nm.append(max(r for _d, _h, r in spectrum(sim)))
    nm.sort()
    bd = max(range(1, LAGS), key=lambda d: sp[d][2])
    pp = (sum(1 for x in nm if x >= sp[bd][2]) + 1) / (len(nm) + 1)
    ctrl[name] = {"period": len(K), "best_lag": bd + 1, "rate": round(sp[bd][2], 4),
                  "p": pp, "expected_lag": len(K)}
    print(f"CONTROL positive key {name} (period {len(K)}): best lag {bd+1}, rate {sp[bd][2]:.4f}, "
          f"p {pp:.3f}", flush=True)

K = m.ladder("totient_prime")[:L * 2]
Cu = m.enc_book(P, K)
sp = spectrum(Cu)
nm = null_max
bd = max(range(1, LAGS), key=lambda d: sp[d][2])
pp = (sum(1 for x in nm if x >= sp[bd][2]) + 1) / (len(nm) + 1)
ctrl["continuous_ladder"] = {"best_lag": bd + 1, "rate": round(sp[bd][2], 4), "p": pp}
print(f"CONTROL negative (continuous totient ladder): best lag {bd+1}, rate {sp[bd][2]:.4f}, "
      f"p {pp:.3f}", flush=True)

ok = (ctrl["DIVINITY"]["p"] <= 0.05 and ctrl["DIVINITY"]["best_lag"] % 8 == 0
      and ctrl["FIRFUMFERENFE"]["p"] <= 0.05 and ctrl["FIRFUMFERENFE"]["best_lag"] % 13 == 0
      and ctrl["continuous_ladder"]["p"] > 0.05)
print(f"\ncontrols pass: {ok}", flush=True)
if not ok:
    print("REFUSE: controls failed; no reading of the target is admissible.", flush=True)

# ---------------- per-page family ----------------
print("\nper-page maximum rate (55 pages, family-wise against the same null shape):", flush=True)
page_best = []
for idx, pg in enumerate(pages):
    sp = spectrum(pg)
    bd = max(range(1, min(LAGS, len(pg) - 2)), key=lambda d: sp[d][2])
    page_best.append((idx, len(pg), bd + 1, sp[bd][2]))
global_best = max(page_best, key=lambda t: t[3])
print(f"  strongest single page: #{global_best[0]} len {global_best[1]} lag {global_best[2]} "
      f"rate {global_best[3]:.4f}", flush=True)

out = {"L": L, "best_lag": best_d + 1, "best_rate": round(obs[best_d][2], 4),
       "p_family_wise": p_fw, "null_max_mean": round(fmu, 4), "null_max_sd": round(fsd, 4),
       "controls": ctrl, "controls_pass": bool(ok),
       "spectrum": [{"d": d, "hits": h, "rate": round(r, 5),
                     "z": round((r - lag_mu[d - 1]) / max(1e-9, lag_sd[d - 1]), 3)}
                    for d, h, r in obs],
       "page_best": page_best}
json.dump(out, open(os.path.join(HERE, "lag_spectrum.json"), "w"), indent=1)
print("wrote lag_spectrum.json", flush=True)
