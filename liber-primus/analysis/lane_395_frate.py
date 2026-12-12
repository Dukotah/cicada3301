"""Lane 395: do the unsolved blocks carry interrupters at all?

An interrupter is written as an extra F rune, and a ciphertext rune is F one time in twenty-nine, so a page carrying
rho interrupters per rune should show an F rate of 1/29 + rho.  On the 251 runes of 03.jpg that belong to master block 2 the
count is fourteen, 5.6 %, against the body's 3.55 % (K-COR-77) - so the signature is large enough to test page by page.

This lane counts F runes per master block, splits the blocks into the ones the corpus reads as cleartext and the unsolved
rest, and asks whether the unsolved blocks sit at the uniform rate or above it.  If they sit at it, the phase fault of
K-COR-81 does not apply to them, the rigid screens are not handicapped there, and the sweeps' power figures stand as
measured.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
from lp import corpus  # noqa: E402

N = 29
IDX = l384.IDX
F_RUNE = 0


def corpus_len(label):
    try:
        p = corpus.page_by_label(label)
    except Exception:
        return None
    return len([c for c in p["runes"] if c in IDX])


def main():
    pages = l384.m277.parse_master()
    rows = []
    for n in range(1, len(pages) + 1):
        ct = [IDX[c] for c in pages[n - 1] if c in IDX]
        if len(ct) < 40:
            continue
        f = sum(1 for v in ct if v == F_RUNE)
        rows.append({"block": n, "len": len(ct), "f": f, "rate": f / len(ct),
                     "cleartext": n in l384.CLEARTEXT})
    clear = [r for r in rows if r["cleartext"]]
    rest = [r for r in rows if not r["cleartext"]]
    out = {"blocks": rows}
    print("%-6s %4s %4s %6s" % ("block", "len", "F", "rate"), flush=True)
    for r in rows:
        print("%-6d %4d %4d %6.3f %s" % (r["block"], r["len"], r["f"], r["rate"], "cleartext" if r["cleartext"] else ""),
              flush=True)
    for name, grp in (("cleartext", clear), ("unsolved", rest)):
        tot = sum(r["len"] for r in grp)
        f = sum(r["f"] for r in grp)
        p0 = 1.0 / N
        sd = np.sqrt(tot * p0 * (1 - p0))
        z = (f - tot * p0) / sd
        print("%-10s %2d blocks  %5d runes  F %4d  rate %.4f  uniform %.4f  z %+6.2f"
              % (name, len(grp), tot, f, f / tot, p0, z), flush=True)
        out[name] = {"blocks": len(grp), "runes": tot, "f": f, "rate": f / tot, "z": round(float(z), 2)}
    # solved pages, whose interrupter counts are known
    known = [("03.jpg", 7), ("14.jpg", 2)]
    for label, k in known:
        L = corpus_len(label)
        p = corpus.page_by_label(label)
        runes = [IDX[c] for c in p["runes"] if c in IDX]
        f = sum(1 for v in runes if v == F_RUNE)
        print("%-8s %4d runes  F %3d  rate %.4f  (%d interrupters known)" % (label, L, f, f / L, k), flush=True)
        out[label] = {"runes": L, "f": f, "rate": f / L, "interrupters": k}
    json.dump(out, open(os.path.join(HERE, "lane_395_frate.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
