"""Round 58 Lane R1 (part a): Doublet-law preservation audit across all 8 constructions.

Generates n_reps full-length (N = 12,956 printed runes) streams per construction from held-out English prose,
measuring doublet count D (real LP2 = 86), lag-1 repeat rate (0.00664), and lag-2 repeat rate (0.0340).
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
LP = os.path.abspath(os.path.join(HERE, "..", ".."))
ROOT = os.path.dirname(LP)
for p in (os.path.join(ROOT, "challenges"), os.path.join(ROOT, "challenges", "examples"),
          os.path.join(LP, "src"), os.path.join(LP, "analysis", "round49")):
    if p not in sys.path:
        sys.path.insert(0, p)

import _heavy as H  # noqa: E402
import c9_rejection_loops as C9  # noqa: E402
import c11_alt_constructions as C11  # noqa: E402
import c17_retsam3301.v_interval as VI  # noqa: E402
import c17_retsam3301.v_prefix as VPF  # noqa: E402
import c17_retsam3301.v_product as VP  # noqa: E402
import r49lib as R49  # noqa: E402

NSTREAM = 12956
N_REPS = 20
CONSTRUCTIONS = ("KEYSKIP", "V-NULL", "V-BACK", "V-DELETE", "V-SILENT", "V-PRODUCT", "V-PREFIX", "V-INTERVAL")


def stats(seq):
    a = np.asarray(seq[:NSTREAM], dtype=np.int32)
    n = len(a)
    d1 = int((a[1:] == a[:-1]).sum())
    d2 = int((a[2:] == a[:-2]).sum())
    return d1, d1 / max(1, n - 1), d2 / max(1, n - 2)


def main():
    t0 = time.time()
    ct = R49.lp2_structure()["ct"]
    lp2_d, lp2_r1, lp2_r2 = stats(ct)
    plain, spaced = C11.sources(None)
    # Repeat corpus if needed
    plain_rep = (plain * (NSTREAM * 3 // len(plain) + 2))
    spaced_rep = (spaced * (NSTREAM * 3 // len(spaced) + 2))

    report = {
        "lp2_observed": {"n": int(len(ct)), "doublets": lp2_d, "lag1": lp2_r1, "lag2": lp2_r2},
        "n_reps": N_REPS,
        "constructions": {},
    }

    for cons in CONSTRUCTIONS:
        rng = random.Random(f"R58-R1-doublet|{cons}")
        ds, r1s, r2s = [], [], []
        for rep in range(N_REPS):
            if cons == "V-SILENT":
                ln = int(NSTREAM * 36 / 29 * 1.15)
                st = rng.randrange(0, len(spaced_rep) - ln)
                P = spaced_rep[st:st + ln]
                C_, _, _, _ = C11.enc_silent(P, rng)
            elif cons == "V-DELETE":
                ln = int(NSTREAM / (1.0 - 0.187) * 1.08)
                st = rng.randrange(0, len(plain_rep) - ln)
                P = plain_rep[st:st + ln]
                C_, _, _, _ = C11.enc_delete(P, rng)
            elif cons == "V-PREFIX":
                ln = int(NSTREAM * 1.05)
                st = rng.randrange(0, len(plain_rep) - ln)
                C_ = VPF.encipher(plain_rep[st:st + ln], rng.getrandbits(32))["C"]
            elif cons == "V-PRODUCT":
                st = rng.randrange(0, len(plain_rep) - NSTREAM)
                C_ = VP.encipher(plain_rep[st:st + NSTREAM], rng.getrandbits(32))["C"]
            elif cons == "V-INTERVAL":
                st = rng.randrange(0, len(plain_rep) - NSTREAM)
                C_ = VI.encipher(plain_rep[st:st + NSTREAM], rng.getrandbits(32))["C"]
            else:
                st = rng.randrange(0, len(plain_rep) - NSTREAM)
                P = plain_rep[st:st + NSTREAM]
                K = H.rand_key(rng, 2 * NSTREAM)
                fn = {"KEYSKIP": C9.enc_keyskip, "V-NULL": C9.enc_null, "V-BACK": C9.enc_backstep}[cons]
                C_ = fn(P, K, H.EXACT_SUPP, rng)
            assert len(C_) >= NSTREAM, f"{cons} rep {rep} too short: {len(C_)}"
            d1, r1, r2 = stats(C_)
            ds.append(d1); r1s.append(r1); r2s.append(r2)

        dm = float(np.mean(ds)); dsd = float(np.std(ds, ddof=1))
        z_lp2 = (lp2_d - dm) / max(1e-9, dsd)
        # Poisson 99% interval around observed mean (approx +-2.576 * sqrt(dm))
        lo = dm - 2.576 * max(math.sqrt(dm), dsd)
        hi = dm + 2.576 * max(math.sqrt(dm), dsd)
        ok = (lo <= lp2_d <= hi)
        report["constructions"][cons] = {
            "D_mean": round(dm, 2),
            "D_sd": round(dsd, 2),
            "D_min": int(min(ds)),
            "D_max": int(max(ds)),
            "lag1_mean": round(float(np.mean(r1s)), 6),
            "lag2_mean": round(float(np.mean(r2s)), 6),
            "lp2_z": round(z_lp2, 3),
            "central_99_band": [round(lo, 1), round(hi, 1)],
            "preserves_doublet_law": bool(ok),
        }
        print(f"{cons:11s} D={dm:5.1f}±{dsd:4.1f} [{min(ds)},{max(ds)}] lag1={np.mean(r1s):.5f} lag2={np.mean(r2s):.5f} z={z_lp2:+.2f} ok={ok}", flush=True)

    report["elapsed_s"] = round(time.time() - t0, 2)
    out = os.path.join(HERE, "R1-red-team", "doublet_audit.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as f:
        json.dump(report, f, indent=2)
    print("saved", out)


if __name__ == "__main__":
    main()
