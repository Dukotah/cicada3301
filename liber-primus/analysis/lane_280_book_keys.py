"""Lane 280: the book's own short objects as keys for the unsolved pages.

The AN END page prints a 128-hex-digit hash and the silent page prints a 5 x 5 grid
with every line at 3301; the corpus also holds a second grid whose lines are 1033.
K-OPEN-07 records that no pointer/value scheme against those tables was ever tried,
and the payload test (EXP-268-PAYLOADROT) shows the right way to do a short key: all
of its rotations, both signs, with a planted control.

Keys tested here, each applied cyclically:
  hash_hex      the 128 hash digits as hex values 0..15
  hash_pair     the same 128 digits as 64 byte values mod 29
  sq3301        the 25 cells of the 3301 grid mod 29 (and all their rotations)
  sq3301_dist    the 13 distinct values of that grid mod 29
  sq1033        the 25 cells of the 1033 grid mod 29
A decode is a hit only above -3.5; the control plants English with the hash key at a
rotation the search is not told about.
"""
import json
import os
import re
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402

THRESHOLD = -3.5
FILES = ["relikd_p15-22.txt", "relikd_p23-26.txt", "relikd_p27-32.txt",
         "relikd_p33-39.txt", "relikd_p40-53.txt", "relikd_p54-55.txt"]
HASH = ("36367763ab73783c7af284446c"
        "59466b4cd653239a311cb7116"
        "d4618dee09a8425893dc7500b"
        "464fdaf1672d7bef5e891c6e227"
        "4568926a49fb4f45132c2a8b4")
SQ3301 = [[434, 1311, 312, 278, 966],
          [204, 812, 934, 280, 1071],
          [626, 620, 809, 620, 626],
          [1071, 280, 934, 812, 204],
          [966, 278, 312, 1311, 434]]
SQ1033 = [[272, 138, 341, 131, 151],
          [366, 199, 130, 320, 18],
          [226, 245, 91, 245, 226],
          [18, 320, 130, 199, 366],
          [151, 131, 341, 138, 272]]


def keys():
    digits = [int(c, 16) for c in HASH if c in "0123456789abcdef"]
    pairs = [int(HASH[i:i + 2], 16) % 29 for i in range(0, len(HASH) - 1, 2)]
    flat3301 = [v for row in SQ3301 for v in row]
    flat1033 = [v for row in SQ1033 for v in row]
    return {
        "hash_hex": np.array(digits, dtype=np.int32),
        "hash_pair": np.array(pairs, dtype=np.int32),
        "sq3301": np.array([v % 29 for v in flat3301], dtype=np.int32),
        "sq3301_dist": np.array(sorted({v % 29 for v in flat3301}), dtype=np.int32),
        "sq1033": np.array([v % 29 for v in flat1033], dtype=np.int32),
    }


def sweep_short(c, K, TAB):
    n = len(c)
    best = []
    for r in range(len(K)):
        key = np.resize(np.roll(K, -r), n).astype(np.int32)
        for sign in (-1, 1):
            d = (c + sign * key) % 29
            s = float(TAB[(d[:-1] * 29 + d[1:])].mean())
            best.append({"rotation": r, "sign": sign, "score": round(s, 4),
                         "text": "".join(m264.STD[x] for x in d[:56])})
    best.sort(key=lambda r: -r["score"])
    return best


def main():
    TAB = m264.bigram_table()
    K = keys()
    out = {"threshold": THRESHOLD, "key_lengths": {k: int(len(v)) for k, v in K.items()}, "pages": {}}

    txt = open(os.path.join(m264.LP, "data", "kjv.txt"), encoding="utf-8", errors="ignore").read(3000)
    P = np.array(m264.to_idx(txt)[:1200], dtype=np.int32)
    PLANT = 37
    key = np.resize(np.roll(K["hash_hex"], -PLANT), len(P)).astype(np.int32)
    plant = ((P + key) % 29).astype(np.int32)
    b = sweep_short(plant, K["hash_hex"], TAB)
    out["control"] = {"key": "hash_hex", "planted_rotation": PLANT,
                      "english_score": round(float(TAB[(P[:-1] * 29 + P[1:])].mean()), 4),
                      "best": b[:3], "recovered": b[0]["rotation"] == PLANT and b[0]["sign"] == -1}

    for f in FILES:
        c = np.array(m264.runes(os.path.join(m264.LP, "data", "sources", f)), dtype=np.int32)
        if len(c) < 60:
            continue
        best = []
        for name, kv in K.items():
            b = sweep_short(c, kv, TAB)
            for r in b[:2]:
                best.append({"key": name, **r})
        best.sort(key=lambda r: -r["score"])
        out["pages"][f] = {"runes": int(len(c)), "top": best[:3], "hit": best[0]["score"] > THRESHOLD}

    hits = [f for f, r in out["pages"].items() if r["hit"]]
    out["pages_with_english"] = hits
    print(json.dumps(out, ensure_ascii=False, indent=1))
    with open(os.path.join(m264.LP, "analysis", "lane_280_book_keys.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0 if (not hits and out["control"]["recovered"]) else 2


if __name__ == "__main__":
    sys.exit(main())
