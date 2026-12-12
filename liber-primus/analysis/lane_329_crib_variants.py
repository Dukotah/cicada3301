"""Lane 329: give the Vigenere crib its best shot before demoting it.

Lane 328 tested one reading of the corpus's stated rule - plaintext mapped through the full Gematria
table including its digraphs, a literal F written as F and consuming no key step - over every page pair,
page, translation block, phase, sign and page offset, and the best alignment it found reaches only 101
of 310 positions (sign -1, phase 6, offset 6), though with one run of 91 consecutive matches, which says
the alignment is nearly right rather than wrong.

So the remaining freedom is in the rule itself, and this lane spends it: digraphs on or off, the literal
F written or omitted, the F consuming a key step or not, all thirteen phases, both signs, offsets 0-24.
For the best alignment the two streams are then printed side by side, so the first divergence can be read
rather than guessed at.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_277_master_gpos as m277  # noqa: E402
import lane_285_vigenere_check as m285  # noqa: E402
from lane_328_crib_align import blocks, score  # noqa: E402

N = 29
SINGLE = {k: v for k, v in m285.L2I.items() if len(k) == 1}


def to_idx(text, digraphs=True):
    table = m285.L2I if digraphs else SINGLE
    t = "".join(ch for ch in text.upper() if ch.isalpha())
    out, i, keys = [], 0, sorted(table, key=len, reverse=True)
    while i < len(t):
        for k in keys:
            if t.startswith(k, i):
                out.append(table[k])
                i += len(k)
                break
        else:
            i += 1
    return out


def encode(p, phase, sign, f_mode, f_advances):
    enc, s = [], 0
    for x in p:
        if x == 0:
            if f_mode == "literal":
                enc.append(0)
                if f_advances:
                    s += 1
            continue
        enc.append((x + sign * m285.KEY[(s + phase) % len(m285.KEY)]) % N)
        s += 1
    return enc


def main():
    pages = m277.parse_master()
    IDX = m277.IDX
    cpages = [[IDX[ch] for ch in t] for t in pages]
    bl = blocks()
    out = {"trials": 0, "best": []}
    rows = []
    for label, ct in [([i + 1, i + 2], cpages[i] + cpages[i + 1]) for i in range(len(cpages) - 1)] + \
                     [([i + 1], cpages[i]) for i in range(len(cpages))]:
        for digraphs in (True, False):
            for bname, raw in (("block1", bl[0] if bl else ""), ("block2", bl[1] if len(bl) > 1 else ""),
                              ("joined", " ".join(bl))):
                p = to_idx(raw, digraphs)
                if not p or len(p) > len(ct):
                    continue
                for f_mode in ("literal", "omit"):
                    for f_adv in (False, True):
                        for sign in (1, -1):
                            for phase in range(len(m285.KEY)):
                                enc = encode(p, phase, sign, f_mode, f_adv)
                                for off in range(25):
                                    out["trials"] += 1
                                    m, run, n, bad = score(enc, ct, off)
                                    rows.append((m, run, n, {"pages": label, "digraphs": digraphs,
                                                             "block": bname, "f": f_mode,
                                                             "f_advances": f_adv, "sign": sign,
                                                             "phase": phase, "offset": off,
                                                             "frac": round(m / n, 3) if n else 0,
                                                             "longest_run": run}))
    rows.sort(key=lambda r: (-r[0], -r[1]))
    out["best"] = [r[3] for r in rows[:8]]
    for r in out["best"]:
        print(r, flush=True)

    # side by side at the best alignment
    b = out["best"][0]
    ct = []
    for i in range(len(cpages)):
        if [i + 1] == b["pages"]:
            ct = cpages[i]
        if b["pages"] and len(b["pages"]) == 2 and b["pages"][0] == i + 1:
            ct = cpages[i] + cpages[i + 1]
    raw = {"block1": bl[0] if bl else "", "block2": bl[1] if len(bl) > 1 else "",
           "joined": " ".join(bl)}[b["block"]]
    enc = encode(to_idx(raw, b["digraphs"]), b["phase"], b["sign"], b["f"], b["f_advances"])
    off = b["offset"]
    line_c, line_e = [], []
    for i in range(min(len(enc), len(ct) - off, 140)):
        line_c.append(m277.STD[ct[off + i]])
        line_e.append(m277.STD[enc[i]])
    out["side_by_side"] = {"cipher": "".join(line_c), "rebuilt": "".join(line_e), "config": b}
    print("cipher ", "".join(line_c), flush=True)
    print("rebuilt", "".join(line_e), flush=True)
    with open(os.path.join(m277.LP, "analysis", "lane_329_crib_variants.json"), "w",
              encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
