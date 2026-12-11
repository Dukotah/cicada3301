"""Lane 281: do the book's first fifteen pages use the AN END generator too?

The solved pages (master pages 1-15, 2797 runes, absent from the per-page
transcription and therefore never swept in this project) include the pages the
community deciphered with simple ciphers.  If any of them was written with the
totient stream of K-COR-34/K-COR-38, it must decode to English here without any
aide from its published translation - which would both extend the mechanism and
show how the author restarts or continues the stream between pages.

Both variants are applied: the plain stream (key advances every rune) swept over
every start in 0..19999, and the escape-aware stream from prime 0 with the DP of
lane 272.  Scoring is the validated English rune-bigram table; a hit is above -3.5,
where a planted page scores -2.74 and uniform noise -5.2.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_272_escape_lp2 as m272  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402

THRESHOLD = -3.5
S_MAX = 20000


def main():
    pages = m277.parse_master()
    IDX = m277.IDX
    TAB = m264.bigram_table()
    LOG = TAB.reshape(29, 29).astype(np.float64)
    KEY = np.array([(p - 1) % 29 for p in m264.primes(m264.MAXP)], dtype=np.int32)
    out = {"threshold": THRESHOLD, "pages": {}}

    for pi in range(1, 16):
        runes = pages[pi - 1]
        if len(runes) < 40:
            out["pages"][pi] = {"runes": len(runes), "note": "too short"}
            continue
        c = np.array([IDX[ch] for ch in runes], dtype=np.int32)
        rec = {"runes": int(len(c))}

        # plain stream over every start
        res, mu, sd = m264.sweep(c, KEY, -1, TAB, head=min(320, len(c)), keep=40)
        s0, o0, z0 = res[0]
        rec["plain"] = {"best_start": o0, "score": round(s0, 4), "z": round(z0, 2),
                        "null": round(mu, 4),
                        "text": "".join(m264.STD[x] for x in (c - KEY[o0:o0 + len(c)]) % 29)[:56]}
        # escape-aware stream from prime 0
        r = m272.decode_escape(c, KEY, TAB, start=0)
        rec["escape_from0"] = {"score": round(r["score"], 4)} if r else None
        rec["hit"] = bool(max(rec["plain"]["score"], (r["score"] if r else -9)) > THRESHOLD)
        out["pages"][pi] = rec

    hits = [p for p, r in out["pages"].items() if r.get("hit")]
    out["pages_english"] = hits
    print(json.dumps(out, ensure_ascii=False, indent=1))
    with open(os.path.join(m264.LP, "analysis", "lane_281_solved_pages.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0 if not hits else 2


if __name__ == "__main__":
    sys.exit(main())
