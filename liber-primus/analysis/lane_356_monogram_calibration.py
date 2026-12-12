"""Calibrate the monogram-skew statistic on the pages whose cipher is known, then screen the rest with it.

Lane 350 found one page in sixty whose monogram departs from the corpus distribution at Bonferroni p = 1.4e-5; lane
355 showed that page is not a page (it is the first 251 runes of image 03.jpg) and that the same statistic reads the
clear pages at once (chi 176-190 against 20-40 for the enciphered body).  Image 03.jpg is solved - Vigenere with the
eight-rune key DIVINITY - so the departure has a mechanism: a short periodic key shifts whole English monograms onto
each other and keeps part of the plaintext's skew, whereas a strong cipher flattens it.  That makes the statistic a
periodic-key screen rather than an anomaly detector, and a screen is only worth using once it is calibrated against
pages whose key is known.  This measures it on every master block with the frequency of the enciphered body as
reference, reports the known-clear blocks as the ceiling, the blocks of the two solved Vigenere pages as positives,
and ranks the remaining blocks by distance from the body's own chi distribution.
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
CLEAR_BLOCKS = {1, 4, 9, 10, 11, 12, 15, 73}          # solved by a simple alphabet map (SOLVED-PAGES.json)
VIG_BLOCKS = {2, 3, 13, 14}                          # image 03.jpg (key DIVINITY) and 14.jpg (FIRFUMFERENFE)


def main():
    pages = m277.parse_master()
    blocks = {n: p for n, p in enumerate(pages, start=1) if len(p) >= 40}
    body = Counter("".join(p for n, p in blocks.items() if n not in CLEAR_BLOCKS))
    tot = sum(body.values())
    freq = np.array([body[STD[i]] / tot for i in range(N)])

    rows = []
    for n, p in blocks.items():
        c = np.array([Counter(p)[STD[i]] for i in range(N)], dtype=float)
        exp = freq * c.sum()
        chi = float((((c - exp) ** 2) / np.maximum(exp, 1e-9)).sum())
        rows.append({"block": n, "n": int(c.sum()), "chi": round(chi, 2),
                     "class": "clear" if n in CLEAR_BLOCKS else ("vigenere" if n in VIG_BLOCKS else "body")})
    body_rows = [r for r in rows if r["class"] == "body"]
    vals = np.array([r["chi"] for r in body_rows])
    mu, sd = float(vals.mean()), float(vals.std(ddof=1))
    print("body chi: mean %.2f sd %.2f  (28 df under a flat null: mean 28)" % (mu, sd), flush=True)
    for r in rows:
        r["z"] = round((r["chi"] - mu) / sd, 2)
    rows.sort(key=lambda r: -r["z"])

    out = {"body_chi_mean": round(mu, 2), "body_chi_sd": round(sd, 2), "blocks": len(rows),
           "ceiling_clear_max": max((r["chi"] for r in rows if r["class"] == "clear"), default=None),
           "vigenere_blocks": [(r["block"], r["n"], r["chi"], r["z"]) for r in rows if r["class"] == "vigenere"],
           "ranking": rows[:14]}
    print("clear blocks max chi:", out["ceiling_clear_max"], flush=True)
    print("vigenere blocks (block, runes, chi, z):", out["vigenere_blocks"], flush=True)
    print("top of ranking:", flush=True)
    for r in rows[:14]:
        print("  ", r, flush=True)
    with open(os.path.join(m264.LP, "analysis", "lane_356_monogram_calibration.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
