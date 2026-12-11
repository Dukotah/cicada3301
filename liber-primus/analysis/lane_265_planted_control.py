"""Lane 265: planted control for the lane 264 LP2 prime-stream scan.

A clean sweep over LP2 is only evidence if the same code recovers a page that was
enciphered with the generator.  This control
  1. enciphers 1200 runes of English with c = p + (q_i - 1) mod 29 from prime #3000,
  2. runs the lane 264 sweep over every prime start,
  3. requires the planted start to come back first,
  4. and requires the wrong-sign sweep not to find it (so the sweep is not
     simply returning English-looking noise for any key family).
Exit status 0 means the control passed.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402

START = 3000


def main():
    PR = m264.primes(m264.MAXP)
    K = np.array([(p - 1) % 29 for p in PR], dtype=np.int32)
    TAB = m264.bigram_table()

    txt = open(os.path.join(m264.LP, "data/kjv.txt"), encoding="utf-8", errors="ignore").read(4000)
    P = np.array(m264.to_idx(txt)[:1200], dtype=np.int32)
    c = ((P + K[START:START + len(P)]) % 29).astype(np.int32)

    res, mu, sd = m264.sweep(c, K, -1, TAB)
    res_wrong, _, _ = m264.sweep(c, K, +1, TAB)
    out = {
        "planted_start": START,
        "planted_prime": int(PR[START]),
        "n": int(len(P)),
        "english_score": round(float(TAB[(P[:-1] * 29 + P[1:])].mean()), 4),
        "null_mean": round(mu, 4), "null_sd": round(sd, 4),
        "best": [{"score": round(s, 4), "start": o, "z": round(z, 2)} for s, o, z in res[:5]],
        "recovered": res[0][1] == START,
        "wrong_sign_best_start": res_wrong[0][1],
        "wrong_sign_best_score": round(res_wrong[0][0], 4),
        "wrong_sign_fooled": res_wrong[0][0] > -4.0,
    }
    print(json.dumps(out, ensure_ascii=False, indent=1))
    with open(os.path.join(m264.LP, "analysis/lane_265_planted_control.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0 if (out["recovered"] and not out["wrong_sign_fooled"]) else 1


if __name__ == "__main__":
    sys.exit(main())
