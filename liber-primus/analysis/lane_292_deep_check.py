"""Lane 292: the deep check on the three pages that cleared the threshold.

Lane 291 ran the calibrated search (three restarts, two sweeps) over all sixty pages
that resist every affine map.  Exactly three cleared -3.10: master page 13 (-3.039)
and page 14 (-2.925), which are the book's own Vigenere pages, and page 71 (-3.097).

The two known pages clearing it is the validation the search needed: it finds the
cipher where the cipher is, and nowhere else.  Page 71 is the open question - a score
0.003 above the line on a budget that only reaches 12 of 13 key slots would be a weak
hit even if the page were Vigenere, so this lane gives the three pages a real budget
(forty restarts, four sweeps, lengths 11..15) and asks whether the text becomes English.

Known control and unknown test are separated by the text, not by the number: the koan
page must read as the koan, and page 71 must not read as anything.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402
import lane_285_vigenere_check as m285  # noqa: E402
from lane_289_key_search import dp_decode, greedy_decode, render  # noqa: E402

PAGES = [13, 14, 71]
LENGTHS = [11, 12, 13, 14, 15]
RESTARTS = 40
SWEEPS = 4


def deep(c, L, LOG, seed):
    rng = np.random.RandomState(seed)
    best = (-1e9, None, None)
    for _ in range(RESTARTS):
        key = [int(rng.randint(29)) for _ in range(L)]
        s = greedy_decode(c, key, LOG)[0]
        for _ in range(SWEEPS):
            improved = False
            for j in range(L):
                cur = key[j]
                for v in range(29):
                    key[j] = v
                    t = greedy_decode(c, key, LOG)[0]
                    if t > s + 1e-9:
                        s, cur, improved = t, v, True
                key[j] = cur
            if not improved:
                break
        sdp, path = dp_decode(c, key, LOG)
        if sdp > best[0]:
            best = (sdp, list(key), path)
    return best


def words(text):
    return set(text.split("THE")) - {""}


def main():
    TAB = m264.bigram_table()
    LOG = TAB.reshape(29, 29).astype(np.float64)
    pages = m277.parse_master()
    IDX = m277.IDX
    out = {"pages": {}, "restarts": RESTARTS, "sweeps": SWEEPS, "lengths": LENGTHS}
    for n in PAGES:
        c = np.array([IDX[ch] for ch in pages[n - 1]], dtype=np.int32)
        best = (-1e9, None, None, None)
        per_L = {}
        for L in LENGTHS:
            s, key, path = deep(c, L, LOG, 3301 + L)
            per_L[L] = {"dp": round(s, 4), "key": key, "text": render(path[:90])}
            if s > best[0]:
                best = (s, key, path, L)
        out["pages"][n] = {"runes": int(len(c)), "best_dp": round(best[0], 4),
                           "best_L": best[3], "best_key": best[1],
                           "best_text": render(best[2]),
                           "per_L": per_L}
        print(n, out["pages"][n]["best_dp"], best[3], flush=True)
        print("   ", out["pages"][n]["best_text"], flush=True)
    out["page13_reads_koan"] = "KOAN" in out["pages"][13]["best_text"]
    out["page71_is_noise"] = bool(out["pages"][71]["best_dp"] < -2.90)
    print(json.dumps({k: v for k, v in out.items() if k != "pages"}, ensure_ascii=False, indent=1))
    with open(os.path.join(m264.LP, "analysis", "lane_292_deep_check.json"), "w",
              encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
