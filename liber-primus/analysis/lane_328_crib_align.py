"""Lane 328: where exactly does the book's own Vigenere reconstruction line up?

K-COR-46 is marked established and says the convention "reproduces the page rune for rune (EXP-285-
VIGENERE-CHECK)".  The artifact of that experiment does not say that: it reports exact = false, 284 of
310 positions differing, lengths 319 against 310, and both shift directions failing.  So either the
alignment in lane 285 is wrong - a different page pair, a different phase, an offset of a few runes, or
the two translation blocks split one per page - or the claim is wrong.  This lane settles which, by
testing every alignment the corpus admits instead of the one lane 285 happened to try:

  * every consecutive page pair of the master, and every single page;
  * each of the two translation blocks alone and the two joined;
  * all thirteen key phases, both signs, and every offset into the page from 0 to 24;
  * with the literal-F escape as stated.

A crib that is real lines up exactly at one of these and nowhere else, and then the repeat structure of
an enciphered page becomes measurable on ground truth - which is what lane 327 wanted and could not get.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_277_master_gpos as m277  # noqa: E402
import lane_285_vigenere_check as m285  # noqa: E402

N = 29


def blocks():
    import re
    txt = open(os.path.join(m277.LP, "data", "scream314_lp.md"), encoding="utf-8").read()
    out = []
    for m in re.finditer(r"using a Vigenere cipher and key `FIRFUMFERENFE` yields:\s*\n(.*?)\nOutguess:", txt, re.S):
        lines = [ln.strip() for ln in m.group(1).splitlines() if ln.strip()]
        out.append(" ".join(lines))
    return out


def encode(p, phase, sign):
    enc, s = [], 0
    for x in p:
        if x == 0:
            enc.append(0)
        else:
            sh = m285.KEY[(s + phase) % len(m285.KEY)]
            enc.append((x + sign * sh) % N)
            s += 1
    return enc


def score(enc, c, off):
    """matches, longest run of matches, and the positions of the first mismatch"""
    n = min(len(enc), len(c) - off)
    if n <= 0:
        return 0, 0, 0, []
    eq = [enc[i] == c[off + i] for i in range(n)]
    best = run = 0
    for v in eq:
        run = run + 1 if v else 0
        best = max(best, run)
    bad = [i for i, v in enumerate(eq) if not v]
    return sum(eq), best, n, bad[:6]


def main():
    pages = m277.parse_master()
    IDX = m277.IDX
    cpages = [[IDX[ch] for ch in t] for t in pages]
    bl = blocks()
    cands = {"block1": m285.to_idx(bl[0]) if bl else [],
             "block2": m285.to_idx(bl[1]) if len(bl) > 1 else [],
             "joined": m285.to_idx(" ".join(bl))}
    out = {"blocks": [len(v) for v in cands.values()], "trials": 0, "best": []}

    targets = []
    for i in range(len(cpages)):
        targets.append(([i + 1], cpages[i]))
        if i + 1 < len(cpages):
            targets.append(([i + 1, i + 2], cpages[i] + cpages[i + 1]))
    for label, ct in targets:
        for bname, p in cands.items():
            if not p or len(p) > len(ct):
                continue
            for phase in range(len(m285.KEY)):
                for sign in (1, -1):
                    enc = encode(p, phase, sign)
                    for off in range(0, 25):
                        out["trials"] += 1
                        m, run, n, bad = score(enc, ct, off)
                        frac = m / n if n else 0
                        if frac >= 0.85 or (n and run >= 40):
                            out["best"].append({"pages": label, "block": bname, "phase": phase,
                                                "sign": sign, "offset": off, "matches": m, "n": n,
                                                "frac": round(frac, 3), "longest_run": run,
                                                "first_bad": bad})
    out["best"].sort(key=lambda r: -(r["matches"]))
    out["best"] = out["best"][:12]
    print(json.dumps({k: out[k] for k in ("blocks", "trials")}, ensure_ascii=False), flush=True)
    for r in out["best"]:
        print(r, flush=True)
    with open(os.path.join(m277.LP, "analysis", "lane_328_crib_align.json"), "w",
              encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
