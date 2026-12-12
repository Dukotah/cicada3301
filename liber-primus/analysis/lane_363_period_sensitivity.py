"""How short must a periodic key be before the monogram screen sees it: a sensitivity curve on known English.

The screen is useful only with its blind spot measured.  Lane 356 calibrated it at two points, period 8 (image 03.jpg,
chi 82) and period 12 (14.jpg, chi 55), against a body range of 12.8-38.4; a screen whose threshold sits between 38 and
44 needs to say at what period a real page would fall below it, otherwise "no unsolved page carries a short key" is a
claim of unknown reach.  So: take the known English of the two solved Vigenere pages, encipher it under random keys of
length 2 to 60 over the same alphabet, and measure the resulting monogram chi-square against the corpus's own
frequency.  The period at which the median experiment re-enters the body range is the screen's limit, and it is a
property of the statistic rather than of the book.
"""
import json
import os
import sys
from collections import Counter

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402

N = 29
STD = m277.STD
SOLVED = {1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 73}


def main():
    sys.path.insert(0, os.path.join(m264.LP, "src"))
    from lp import corpus  # noqa: E402
    IDX = m277.IDX
    pages = m277.parse_master()
    blocks = {n: p for n, p in enumerate(pages, start=1) if len(p) >= 40}
    body = Counter("".join(p for n, p in blocks.items() if n not in SOLVED))
    tot = sum(body.values())
    freq = np.array([body[STD[i]] / tot for i in range(N)])

    # the known English: the solved rig's own plaintext runes for 03.jpg come from decryption, so use the rune
    # sequence of the page with its key removed - here approximated by the page reached in lane 361, which is exact
    # for 115 runes; the koan page 06.jpg is longer and its plaintext is fully known, so use that instead.
    koan = [IDX[ch] for ch in pages[5] + pages[6] + pages[7]]
    plain = np.array(koan, dtype=np.int64)      # 06.jpg's plaintext is atbash+shift 3 of the ciphertext
    plain = (28 - plain - 3) % 29
    print("known English runes: %d" % len(plain), flush=True)

    rng = np.random.default_rng(20261212)
    rows = []
    for k in (2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 30, 40, 60):
        chis = []
        for _ in range(40):
            key = rng.integers(0, N, size=k)
            ct = (plain + np.resize(key, len(plain))) % N
            c = np.bincount(ct, minlength=N).astype(float)
            exp = freq * c.sum()
            chis.append(float(((c - exp) ** 2 / np.maximum(exp, 1e-9)).sum()))
        rows.append({"period": k, "median": round(float(np.median(chis)), 1),
                     "q10": round(float(np.quantile(chis, 0.10)), 1),
                     "q90": round(float(np.quantile(chis, 0.90)), 1),
                     "share_above_body_max": round(float(np.mean(np.array(chis) > 38.4)), 3)})
        print(rows[-1], flush=True)

    out = {"known_english_runes": int(len(plain)), "body_max_chi": 38.4, "curve": rows}
    with open(os.path.join(m264.LP, "analysis", "lane_363_period_sensitivity.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
