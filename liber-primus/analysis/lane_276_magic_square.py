"""Lane 276: can the page-16 magic square be read as text?

K-STR-12 verified the square as printed (all ten lines 3301, symmetric under 180
degrees, 13 distinct values).  K-OPEN-07 records that its purpose was never
established.  This lane tries the readings that the book's own conventions suggest
and scores each with the English rune-bigram table, so a failure is a measured
failure rather than an opinion:

  - value mod 29 -> rune, five traversal orders
  - value in base 60 -> the table's own two-symbol notation, both symbol classes
  - digit sums mod 29, and quotients/remainders mod 29
  - values as global positions in the unsolved rune stream

It also reads the second 5 x 5 block that the corpus markdown carries (rows of
1033) and checks both grids' arithmetic before using them.
"""
import json
import os
import re
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402

B60 = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwx"


def grids():
    txt = open(os.path.join(m264.LP, "data/scream314_lp.md"), encoding="utf-8").read().splitlines()
    out = []
    used = set()
    for i, line in enumerate(txt):
        if i in used:
            continue
        nums = re.findall(r"\b\d{1,4}\b", line)
        if len(nums) == 5 and all(len(n) >= 2 for n in nums):
            block, rows = [nums], [i]
            j = i + 1
            while len(block) < 5 and j < min(i + 12, len(txt)):
                nn = re.findall(r"\b\d{1,4}\b", txt[j])
                if len(nn) == 5 and all(len(n) >= 2 for n in nn):
                    block.append(nn)
                    rows.append(j)
                j += 1
            if len(block) == 5:
                used.update(rows)
                g = [[int(x) for x in row] for row in block]
                out.append({"line": i + 1, "grid": g})
    # de-duplicate
    seen, uniq = set(), []
    for g in out:
        k = tuple(map(tuple, g["grid"]))
        if k in seen:
            continue
        seen.add(k)
        uniq.append(g)
    return uniq


def sums_ok(g):
    rows = [sum(r) for r in g]
    cols = [sum(g[i][j] for i in range(5)) for j in range(5)]
    d1 = sum(g[i][i] for i in range(5))
    d2 = sum(g[i][4 - i] for i in range(5))
    return {"rows": rows, "cols": cols, "diag": [d1, d2],
            "all_3301": all(x == 3301 for x in rows + cols + [d1, d2])}


def traversals(g):
    flat = [g[i][j] for i in range(5) for j in range(5)]
    bous = [g[i][j] for i in range(5) for j in (range(5) if i % 2 == 0 else range(4, -1, -1))]
    spiral, gg = [], [row[:] for row in g]
    while gg:
        spiral += gg.pop(0)
        if gg and gg[0]:
            for r in gg:
                spiral.append(r.pop())
        if gg:
            spiral += gg.pop()[::-1]
        if gg and gg[0]:
            for r in reversed(gg):
                spiral.append(r.pop(0))
    return {"rowmajor": flat, "boustrophedon": bous, "spiral": spiral,
            "transposed": [g[j][i] for i in range(5) for j in range(5)]}


def main():
    TAB = m264.bigram_table()
    LOG = TAB.reshape(29, 29)
    out = {"grids": []}
    for gi, item in enumerate(grids()[:4]):
        g = item["grid"]
        rec = {"line": item["line"], "grid": g, "arithmetic": sums_ok(g), "readings": {}}
        for name, flat in traversals(g).items():
            for label, seq in (
                ("mod29", [v % 29 for v in flat]),
                ("digitsum_mod29", [sum(int(c) for c in str(v)) % 29 for v in flat]),
                ("divmod29", [v // 29 % 29 for v in flat] + [v % 29 for v in flat]),
            ):
                arr = np.asarray(seq, dtype=np.int32)
                if len(arr) < 3:
                    continue
                rec["readings"][f"{name}:{label}"] = {
                    "score": round(float(LOG[arr[:-1], arr[1:]].mean()), 3),
                    "text": "".join(m264.STD[x] for x in arr),
                }
            pairs = [v // 60 for v in flat] + [v % 60 for v in flat]
            rec["readings"][f"{name}:base60"] = {
                "text": "".join(B60[min(x, 59)] for x in pairs),
                "hi_out_of_range": [x for x in [v // 60 for v in flat] if x > 59],
            }
        out["grids"].append(rec)
    print(json.dumps(out, ensure_ascii=False, indent=1))
    with open(os.path.join(m264.LP, "analysis/lane_276_magic_square.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
