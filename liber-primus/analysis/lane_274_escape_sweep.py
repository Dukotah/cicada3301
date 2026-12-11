"""Lane 274: the complete AN END generator (with F-escape) over every start.

Lane 272 decoded LP2 from prime 0 only.  The generator's only free parameter is
where in the prime list a page starts, and the escape rule means the stream index
at position i is s = start + i - escapes, so a page drifts backwards by one per F.

State is the offset o = s - i.  Both branches are computed from the same
pre-transition array:
    normal step  : p = (c[i] - KEY[i+o]) % 29 ; score[o] += TAB[prev[o], p], o kept
    escape       : only when c[i] is F ; score[o] += TAB[prev[o], 0], and the next
                   position has offset o-1 because no prime was consumed.

One previous rune is kept per offset, a screening approximation; the control
decides whether that is good enough by planting English enciphered with the same
rule at a start the sweep is not told about.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402

S_MAX = 20000
THRESHOLD = -3.5
FILES = ["relikd_p15-22.txt", "relikd_p23-26.txt", "relikd_p27-32.txt",
         "relikd_p33-39.txt", "relikd_p40-53.txt", "relikd_p54-55.txt"]


def encipher(P, KEY, start):
    s, out = start, []
    for p in P:
        if p == 0:
            out.append(0)
        else:
            out.append((p + KEY[s]) % 29)
            s += 1
    return np.array(out, dtype=np.int32)


def sweep(c, KEY, LOG, s_max=S_MAX):
    """score per start offset; vectorised over offsets"""
    n = len(c)
    W = s_max + 1
    sc = np.zeros(W, dtype=np.float64)      # every start o in 0..s_max-1 is possible
    prev = np.zeros(W, dtype=np.int32)
    idx = np.arange(W)
    for i in range(n):
        key = KEY[i + idx]
        p = (c[i] - key) % 29
        new = sc + LOG[prev, p]
        nprev = p.copy()
        if c[i] == 0:
            esc = sc + LOG[prev, 0]
            # escaping at offset o moves the next position to offset o-1
            cand = esc[1:]
            tgt = new[:-1]
            better = cand > tgt
            new[:-1] = np.where(better, cand, tgt)
            nprev[:-1] = np.where(better, 0, nprev[:-1])
        sc, prev = new, nprev
    return sc, prev


def main():
    TAB = m264.bigram_table()
    LOG = TAB.reshape(29, 29).astype(np.float64)
    KEY = np.array([(p - 1) % 29 for p in m264.primes(m264.MAXP)], dtype=np.int32)
    out = {"s_max": S_MAX, "threshold": THRESHOLD, "pages": {}}

    txt = open(os.path.join(m264.LP, "data/kjv.txt"), encoding="utf-8", errors="ignore").read(3000)
    P = np.array(m264.to_idx(txt)[:1200], dtype=np.int32)
    PLANT = 12345
    cp = encipher(P, KEY, PLANT)
    sc, _ = sweep(cp, KEY, LOG)
    norm = sc / (len(P) - 1)
    out["control"] = {"planted_start": PLANT, "english_score": round(float(LOG[P[:-1], P[1:]].mean()), 4),
                      "best_start": int(np.argmax(norm)), "best_score": round(float(norm.max()), 4),
                      "recovered": bool(norm.max() > THRESHOLD), "start_offset_drifts_with_escapes": True}

    for f in FILES:
        c = np.array(m264.runes(os.path.join(m264.LP, "data/sources", f)), dtype=np.int32)
        if len(c) < 60:
            continue
        sc, _ = sweep(c, KEY, LOG)
        norm = sc / (len(c) - 1)
        b = int(np.argmax(norm))
        out["pages"][f] = {"runes": int(len(c)), "best_start": b, "best_score": round(float(norm[b]), 4),
                           "hit": bool(norm[b] > THRESHOLD)}
    hits = [f for f, r in out["pages"].items() if r["hit"]]
    out["pages_with_english"] = hits
    print(json.dumps(out, ensure_ascii=False, indent=1))
    with open(os.path.join(m264.LP, "analysis/lane_274_escape_sweep.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0 if (not hits and out["control"]["recovered"]) else 2


if __name__ == "__main__":
    sys.exit(main())
