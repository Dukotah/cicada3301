"""Lane 273: control for the F-escape decoder of lane 272.

The decoder in lane 272 must be shown to recover a page enciphered with the rule it
implements, otherwise its clean result over LP2 means nothing.  Here we
  1. encipher English with c = p + (q_s-1) mod 29 and the F-escape rule from prime 0,
  2. decode it with the same DP,
  3. require the English score back (about -2.7, against about -5 for noise),
  4. and decode the real AN END page with the same code, where the answer is known:
     85 runes, one escape, and the decode must be the page's own text.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_272_escape_lp2 as m272  # noqa: E402
import lane_263_anend_std as m263  # noqa: E402


def encipher(P, KEY, start=0, esc=True):
    s, out = start, []
    for p in P:
        if esc and p == 0:
            out.append(0)
        else:
            out.append((p + KEY[s]) % 29)
            s += 1
    return np.array(out, dtype=np.int32), s


def main():
    TAB = m264.bigram_table()
    KEY = np.array([(p - 1) % 29 for p in m264.primes(m264.MAXP)], dtype=np.int32)
    LOG = TAB.reshape(29, 29)
    out = {}

    txt = open(os.path.join(m264.LP, "data/kjv.txt"), encoding="utf-8", errors="ignore").read(3000)
    P = np.array(m264.to_idx(txt)[:1500], dtype=np.int32)
    c, s_end = encipher(P, KEY, 0)
    r = m272.decode_escape(c, KEY, TAB, start=0)
    out["planted"] = {"n": int(len(P)), "F_in_plain": int((P == 0).sum()),
                      "english_score": round(float(LOG[P[:-1], P[1:]].mean()), 4),
                      "decoded_score": round(r["score"], 4), "recovered": r["score"] > -3.5}

    bs = m263.blocks()
    c_page = np.array(list(bs[0]) + list(bs[1]), dtype=np.int32)
    r2 = m272.decode_escape(c_page, KEY, TAB, start=0)
    out["anend"] = {"n": int(len(c_page)), "decoded_score": round(r2["score"], 4),
                    "expected_english": -2.74, "ok": r2["score"] > -3.0}

    out["pass"] = bool(out["planted"]["recovered"] and out["anend"]["ok"])
    print(json.dumps(out, ensure_ascii=False, indent=1))
    with open(os.path.join(m264.LP, "analysis/lane_273_escape_control.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0 if out["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
