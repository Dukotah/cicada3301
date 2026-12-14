#!/usr/bin/env python3
"""Within-page lag-coincidence spectrum, aggregated over all 55 pages.

Why this is the decisive test for the family the solved pages actually use. Two solved pages are
short-keyword Vigenere (DIVINITY period 8, FIRFUMFERENFE period 13), and Lane 9 showed LP2 has no
interrupter layer, so within an unsolved page c_i = p_i + k_(i mod m) would hold exactly. But a
per-page keyword resets its phase at every page start, so the block-level spectrum is blind to it
(the phase, not just the period, has to line up). Aggregating the spectrum INSIDE each page and
summing over the 55 pages keeps full power (about 12,000 comparisons per lag) while being
completely agnostic about phase, sign, atbash and the keyword itself:

        for each lag d:  hits_d = sum over pages of #{i : c_i == c_{i+d}}
        rate_d = hits_d / comparisons_d      null: 1/29 for every d

If any page uses a keyword of period m, lag m (and 2m, 3m...) must show rate ~0.066, the plaintext's
own coincidence rate, instead of 0.0345. No key guess, no word list, no scorer.

Controls:
  * POSITIVE: per-page keywords of period 8 (each page a different random keyword, so phase resets
    and differs) must be detected at d = 8, 16, 24.
  * POSITIVE-2: same for period 13.
  * NEGATIVE: continuous uniform keystream (c = p + ladder) must not be significant.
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
LAGS = 200
print(f"{len(pages)} pages, {sum(len(p) for p in pages)} runes, lags 1..{LAGS}", flush=True)


def agg_spectrum(pgs, lags=LAGS):
    hits = [0] * (lags + 1)
    comps = [0] * (lags + 1)
    for pg in pgs:
        n = len(pg)
        for d in range(1, min(lags, n - 1) + 1):
            comps[d] += n - d
            hits[d] += sum(1 for i in range(n - d) if pg[i] == pg[i + d])
    return hits, comps


def zof(hits, comps):
    p0 = 1.0 / N
    out = [0.0] * (LAGS + 1)
    for d in range(1, LAGS + 1):
        if comps[d] == 0:
            continue
        r = hits[d] / comps[d]
        out[d] = (r - p0) / ((p0 * (1 - p0) / comps[d]) ** 0.5)
    return out


hits, comps = agg_spectrum(pages)
z = zof(hits, comps)
print("\nwithin-page aggregated spectrum (lag, hits, rate, z):", flush=True)
for d in range(1, 21):
    print(f"  d={d:3d}  hits {hits[d]:5d}/{comps[d]:6d}  rate {hits[d]/comps[d]:.4f}  z {z[d]:+6.2f}",
          flush=True)

order = sorted(range(1, LAGS + 1), key=lambda d: -abs(z[d]))
print("\nmost extreme lags by |z|:", flush=True)
for d in order[:8]:
    print(f"  d={d:3d}  rate {hits[d]/comps[d]:.4f}  z {z[d]:+6.2f}", flush=True)
mx = max(range(1, LAGS + 1), key=lambda d: abs(z[d]))
print(f"\nmax |z| over {LAGS} lags: {abs(z[mx]):.2f} at d={mx}. "
      f"Bonferroni bound for {LAGS} lags at 5% is |z| = "
      f"{-__import__('statistics').NormalDist().inv_cdf(0.025 / LAGS):.2f}", flush=True)


# ---------------- controls ----------------
P = m.english_stream(sum(len(p) for p in pages))


def enc_pages_periodic(P, pgs, period, seed):
    rng = random.Random(seed)
    out, pos = [], 0
    keys = []
    for pg in pgs:
        k = [rng.randrange(N) for _ in range(period)]
        keys.append(k)
        for i in range(len(pg)):
            out.append((P[pos + i] + k[i % period]) % N)
        pos += len(pg)
    return out, keys


def split(C, pgs):
    o, pos = [], 0
    for pg in pgs:
        o.append(C[pos:pos + len(pg)])
        pos += len(pg)
    return o


ctrl = {}
for per in (8, 13):
    Cp, keys = enc_pages_periodic(P, pages, per, 4242 + per)
    cp = split(Cp, pages)
    h, c = agg_spectrum(cp)
    zz = zof(h, c)
    best = max(range(1, LAGS + 1), key=lambda d: abs(zz[d]))
    ctrl[f"period{per}"] = {"max_z": round(abs(zz[best]), 2), "lag": best,
                            "rate": round(h[best] / c[best], 4), "z_at_period": round(zz[per], 2)}
    print(f"CONTROL positive per-page period {per}: max |z| {abs(zz[best]):.2f} at d={best}, "
          f"z(d={per}) {zz[per]:+.2f}, rate {h[best]/c[best]:.4f}", flush=True)

K = m.ladder("totient_prime")[:len(P) * 2]
Cu = m.enc_book(P, K)
cp = split(Cu, pages)
h, c = agg_spectrum(cp)
zz = zof(h, c)
best = max(range(1, LAGS + 1), key=lambda d: abs(zz[d]))
neg_beyond1 = max(abs(zz[d]) for d in range(2, LAGS + 1))
ctrl["negative"] = {"max_z": round(abs(zz[best]), 2), "lag": best,
                    "max_z_beyond_lag1": round(neg_beyond1, 2)}
print(f"CONTROL negative (continuous ladder): max |z| {abs(zz[best]):.2f} at d={best} "
      f"(lag 1 is suppressed by the anti-repeat filter in the model itself); "
      f"max |z| beyond lag 1 = {neg_beyond1:.2f}", flush=True)

ok = (ctrl["period8"]["z_at_period"] > 10 and ctrl["period13"]["z_at_period"] > 10
      and ctrl["negative"]["max_z_beyond_lag1"] < 4.0)
print(f"\ncontrols pass: {ok}", flush=True)
if not ok:
    print("REFUSE: controls failed.", flush=True)

json.dump({"lags": LAGS, "hits": hits, "comps": comps, "z": [round(v, 3) for v in z],
           "controls": ctrl, "controls_pass": bool(ok),
           "max_abs_z": round(abs(z[mx]), 3), "max_abs_z_lag": mx},
          open(os.path.join(HERE, "within_page_spectrum.json"), "w"), indent=1)
print("wrote within_page_spectrum.json", flush=True)
