"""Lane 269: keyless transforms of the ciphertext, and constant-digit streams.

Two families the map does not hold yet.

A. Keyless transforms, no free parameter at all: if LP2 relates neighbouring runes
   to each other (a difference, a running sum, an autokey), the decode is fixed and
   can simply be read.  Seven of them are scored.

B. Digit streams of famous constants, which is exactly the author's habit on the
   AN END page (the keystream there is the primes): pi, e, sqrt2, phi, and the
   digits of the primes themselves, in single-digit and digit-pair encodings,
   swept over every start, both signs.

Everything is scored with the lane 264 bigram table, whose sensitivity is fixed by
the lane 265 control (English -2.74, noise -5.2, planted key recovered at z 16.7).
A hit is a decode above -3.5.
"""
import json
import os
import sys
from decimal import Decimal, getcontext

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402

THRESHOLD = -3.5
FILES = ["relikd_p15-22.txt", "relikd_p23-26.txt", "relikd_p27-32.txt",
         "relikd_p33-39.txt", "relikd_p40-53.txt", "relikd_p54-55.txt"]
DIGITS = 24000


def score(d, TAB):
    d = np.asarray(d, dtype=np.int32)
    return float(TAB[(d[:-1] * 29 + d[1:])].mean())


def keyless(c, TAB):
    c = np.asarray(c, dtype=np.int32)
    out = {}
    d = (c[1:] - c[:-1]) % 29
    out["diff1"] = (score(d, TAB), "".join(m264.STD[x] for x in d[:50]))
    d = (c[2:] - c[:-2]) % 29
    out["diff2"] = (score(d, TAB), "".join(m264.STD[x] for x in d[:50]))
    d = np.cumsum(c) % 29
    out["cumsum"] = (score(d, TAB), "".join(m264.STD[x] for x in d[:50]))
    d = (c[1:] + c[:-1]) % 29
    out["sum_lag1"] = (score(d, TAB), "".join(m264.STD[x] for x in d[:50]))
    idx = np.arange(1, len(c) + 1, dtype=np.int32)
    d = (c - idx) % 29
    out["minus_index"] = (score(d, TAB), "".join(m264.STD[x] for x in d[:50]))
    d = (c + idx) % 29
    out["plus_index"] = (score(d, TAB), "".join(m264.STD[x] for x in d[:50]))
    d = (c - (idx * idx) % 29) % 29
    out["minus_index_sq"] = (score(d, TAB), "".join(m264.STD[x] for x in d[:50]))
    return {k: {"score": round(v[0], 4), "text": v[1]} for k, v in out.items()}


def pi_digits(n):
    getcontext().prec = n + 200
    # Chudnovsky
    C = 426880 * Decimal(10005).sqrt()
    M, L, X, K, S = 1, 13591409, 1, 6, Decimal(13591409)
    for i in range(1, n // 14 + 3):
        M = (K ** 3 - 16 * K) * M // i ** 3
        L += 545140134
        X *= -262537412640768000
        S += Decimal(M * L) / X
        K += 12
    return str(C / S)


def e_digits(n):
    getcontext().prec = n + 200
    s, t = Decimal(1), Decimal(1)
    for i in range(1, n):
        t /= i
        s += t
        if t < Decimal(10) ** (-n - 50):
            break
    return str(s)


def const_streams():
    getcontext().prec = DIGITS + 300
    two = Decimal(2).sqrt()
    five = Decimal(5).sqrt()
    pi = pi_digits(DIGITS)
    e = e_digits(DIGITS)
    seeds = {
        "pi": pi,
        "e": e,
        "sqrt2": str(two),
        "phi": str((1 + five) / 2),
    }
    pr = m264.primes(40000)
    seeds["primedigits"] = "".join(str(p) for p in pr)
    gaps = ["".join(str(pr[i + 1] - pr[i]) for i in range(len(pr) - 1))]
    seeds["primegaps"] = gaps[0]

    out = {}
    for name, s in seeds.items():
        dg = [int(x) for x in s if x.isdigit()]
        out[name + "_digit"] = np.array([d % 29 for d in dg], dtype=np.int32)
        pairs = [(dg[i] * 10 + dg[i + 1]) % 29 for i in range(len(dg) - 1)]
        out[name + "_pair"] = np.array(pairs, dtype=np.int32)
    return out


def main():
    TAB = m264.bigram_table()
    out = {"threshold": THRESHOLD, "keyless": {}, "constants": {}, "pages": {}}

    for f in FILES:
        c = np.array(m264.runes(os.path.join(m264.LP, "data/sources", f)), dtype=np.int32)
        if len(c) < 60:
            continue
        out["keyless"][f] = keyless(c, TAB)

    S = const_streams()
    out["stream_lens"] = {k: int(len(v)) for k, v in S.items()}
    for f in FILES:
        c = np.array(m264.runes(os.path.join(m264.LP, "data/sources", f)), dtype=np.int32)
        if len(c) < 60:
            continue
        best = []
        for name, st in S.items():
            if len(st) <= len(c) + 10:
                continue
            for sign in (-1, 1):
                res, mu, sd = m264.sweep(c, st, sign, TAB, head=320, keep=60)
                s0, o0, z0 = res[0]
                best.append({"stream": name, "sign": sign, "start": o0, "start_z": round(z0, 2),
                             "score": round(s0, 4),
                             "text": "".join(m264.STD[x] for x in (c + sign * st[o0:o0 + len(c)]) % 29)[:50]})
        best.sort(key=lambda r: -r["score"])
        out["pages"][f] = {"runes": int(len(c)), "top": best[:3], "hit": best[0]["score"] > THRESHOLD}

    hits = [f for f, r in out["pages"].items() if r["hit"]]
    keyless_hits = {f: [k for k, v in d.items() if v["score"] > THRESHOLD] for f, d in out["keyless"].items()}
    out["pages_with_english"] = hits
    out["keyless_hits"] = {k: v for k, v in keyless_hits.items() if v}
    print(json.dumps(out, ensure_ascii=False, indent=1))
    with open(os.path.join(m264.LP, "analysis/lane_269_keyless_constants.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0 if (not hits and not out["keyless_hits"]) else 2


if __name__ == "__main__":
    sys.exit(main())
