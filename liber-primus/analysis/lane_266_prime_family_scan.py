"""Lane 266: close the prime-stream family for LP2, not just consecutive primes.

Lane 264 swept one stream: (q_i - 1) mod 29 over consecutive primes, and found no
LP2 page above noise (control in lane 265 recovers a planted page, so the sweep
works).  Here the same validated sweep is run over the rest of that family:

  prime sub-sequences : consecutive, p = 1 mod 4, p = 3 mod 4, twin (lower member),
                        super-primes (primes at prime index), safe primes, emirps
  key offsets         : (p - d) mod 29 for d = 0..3
  both signs          : c - K and c + K

A page is only reported as interesting if its best full score beats -3.5, the
level a genuinely English decode reaches (control: -2.74).
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402

MAXP = 1_200_000


def families():
    pr = m264.primes(MAXP)
    s = set(pr)
    fam = {
        "consecutive": pr,
        "1mod4": [p for p in pr if p % 4 == 1],
        "3mod4": [p for p in pr if p % 4 == 3],
        "twin": [p for p in pr if p + 2 in s],
        "superprime": [pr[i - 1] for i in range(1, len(pr) + 1) if i in s and i <= len(pr)],
        "safe": [p for p in pr if (p - 1) // 2 in s],
        "emirp": [p for p in pr if int(str(p)[::-1]) in s and str(p) != str(p)[::-1]],
    }
    return {k: v for k, v in fam.items() if len(v) > 2000}


def main():
    fam = families()
    TAB = m264.bigram_table()
    out = {"pages": {}, "families": {k: len(v) for k, v in fam.items()}, "threshold": -3.5}
    files = ["relikd_p15-22.txt", "relikd_p23-26.txt", "relikd_p27-32.txt",
             "relikd_p33-39.txt", "relikd_p40-53.txt", "relikd_p54-55.txt"]
    for f in files:
        c = np.array(m264.runes(os.path.join(m264.LP, "data/sources", f)), dtype=np.int32)
        if len(c) < 60:
            continue
        best = []
        for name, plist in fam.items():
            for d in (0, 1, 2, 3):
                K = np.array([(p - d) % 29 for p in plist], dtype=np.int32)
                for sign in (-1, 1):
                    res, mu, sd = m264.sweep(c, K, sign, TAB, head=320, keep=80)
                    s0, o0, z0 = res[0]
                    best.append({"family": name, "d": d, "sign": sign,
                                 "prime_index": o0, "start_z": round(z0, 2),
                                 "score": round(s0, 4),
                                 "text": "".join(m264.STD[x] for x in (c + sign * K[o0:o0 + len(c)]) % 29)[:50]})
        best.sort(key=lambda r: -r["score"])
        out["pages"][f] = {"runes": int(len(c)), "top": best[:4],
                           "hit": best[0]["score"] > -3.5}
    hits = [f for f, r in out["pages"].items() if r["hit"]]
    out["pages_with_english"] = hits
    print(json.dumps(out, ensure_ascii=False, indent=1))
    with open(os.path.join(m264.LP, "analysis/lane_266_prime_family_scan.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0 if not hits else 2


if __name__ == "__main__":
    sys.exit(main())
