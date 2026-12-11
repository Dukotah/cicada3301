"""Lane 272: LP2 under the full AN END generator, including the F-escape rule.

Lane 271/EXP-271 established that the AN END page enciphers as

    c = p + (q_s - 1) mod 29        s advances by one per rune,
    but when the plaintext rune is F (index 0) the page writes F itself and the
    stream does not advance s.

So the stream index at position i is  s_i = start + i - (escapes so far), which is
exactly what the published "F-skip" reading of the book says and exactly what the
page's single F does (stanza 2 enciphers 40 of 40 with it).

This lane decodes LP2 with that rule by dynamic programming: the state is
(offset o = s_i - i, previous plaintext rune), so an escape is the transition that
lowers o by one without consuming a prime.  Each page is decoded from a fresh
stream at prime 0 (the convention the AN END page itself follows) and scored with
the validated English bigram table, so a decode above -3.5 is a real hit
(the planted control in lane 265 reaches -2.74, noise is -5.2).
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402

THRESHOLD = -3.5
FILES = ["relikd_p15-22.txt", "relikd_p23-26.txt", "relikd_p27-32.txt",
         "relikd_p33-39.txt", "relikd_p40-53.txt", "relikd_p54-55.txt"]


def decode_escape(c, KEY, TAB, start=0):
    """best-scoring path with F-escape, stream from `start`"""
    n = len(c)
    LOG = TAB.reshape(29, 29)
    # state: (o, prev) -> (score, backpointer)
    states = {}
    for o in (0,):
        for prev in range(29):
            states[(o, prev)] = (0.0, None)
    layers = []
    for i in range(n):
        new = {}
        for (o, prev), (sc, _) in states.items():
            s = start + i + o
            if not (0 <= s < len(KEY)):
                continue
            p = (c[i] - KEY[s]) % 29
            ns = sc + LOG[prev, p]
            key = (o, p)
            if key not in new or new[key][0] < ns:
                new[key] = (ns, (o, prev, "stream"))
            if c[i] == 0:                      # literal F, no prime consumed
                ns = sc + LOG[prev, 0]
                key = (o - 1, 0)
                if key not in new or new[key][0] < ns:
                    new[key] = (ns, (o, prev, "escape"))
        layers.append(new)
        # prune: keep the best few prev per offset
        pruned = {}
        by_o = {}
        for (o, prev), v in new.items():
            by_o.setdefault(o, []).append((v[0], prev, v[1]))
        for o, lst in by_o.items():
            lst.sort(reverse=True)
            for sc, prev, bp in lst[:4]:
                pruned[(o, prev)] = (sc, bp)
        states = pruned
        if not states:
            return None
    best = max(states.items(), key=lambda kv: kv[1][0])
    (o, prev), (sc, _) = best
    return {"score": float(sc) / (n - 1), "final_offset": int(o)}


def main():
    TAB = m264.bigram_table()
    KEY = np.array([(p - 1) % 29 for p in m264.primes(m264.MAXP)], dtype=np.int32)
    out = {"threshold": THRESHOLD, "rule": "c = p + (q_s-1) mod 29, F literal and consumes no prime",
           "start": 0, "pages": {}}
    for f in FILES:
        c = np.array(m264.runes(os.path.join(m264.LP, "data/sources", f)), dtype=np.int32)
        if len(c) < 60:
            continue
        r = decode_escape(c, KEY, TAB, start=0)
        out["pages"][f] = {"runes": int(len(c)), "result": r if r else "dead",
                           "hit": bool(r and r["score"] > THRESHOLD)}
    hits = [f for f, r in out["pages"].items() if r["hit"]]
    out["pages_with_english"] = hits
    print(json.dumps(out, ensure_ascii=False, indent=1))
    with open(os.path.join(m264.LP, "analysis/lane_272_escape_lp2.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0 if not hits else 2


if __name__ == "__main__":
    sys.exit(main())
