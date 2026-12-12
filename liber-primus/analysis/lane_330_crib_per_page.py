"""Lane 330: the two Vigenere pages, each with its own translation block.

Lanes 328 and 329 swept every alignment they could think of but always fed one plaintext stream to both
pages at once - the two blocks joined, or the first block alone.  The corpus does not say that: it gives
one translation per page.  So page i takes block 1 and page i+1 takes block 2, each with its own phase,
and the key restarts on each page.  That is the reading the corpus actually describes, and it has never
been tested.

For the best configuration the match pattern is printed as runs, because a crib that is right either
matches throughout or breaks at a place that means something (an escape, a re-draw, a lost line).
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_277_master_gpos as m277  # noqa: E402
import lane_285_vigenere_check as m285  # noqa: E402
from lane_327_known_repeats import N  # noqa: E402
from lane_328_crib_align import blocks  # noqa: E402

KEYLEN = len(m285.KEY)


def encode(p, phase, sign, f_advances=False):
    enc, s = [], 0
    for x in p:
        if x == 0:
            enc.append(0)
            if f_advances:
                s += 1
            continue
        enc.append((x + sign * m285.KEY[(s + phase) % KEYLEN]) % N)
        s += 1
    return enc


def runs_of_matches(enc, c, off):
    n = min(len(enc), len(c) - off)
    flags = [enc[i] == c[off + i] for i in range(n)]
    runs, start = [], None
    for i, v in enumerate(flags):
        if v and start is None:
            start = i
        if not v and start is not None:
            runs.append((start, i - start))
            start = None
    if start is not None:
        runs.append((start, n - start))
    return sum(flags), n, runs[:12]


def main():
    pages = m277.parse_master()
    IDX = m277.IDX
    cpages = [[IDX[ch] for ch in t] for t in pages]
    bl = blocks()
    b1 = m285.to_idx(bl[0]) if bl else []
    b2 = m285.to_idx(bl[1]) if len(bl) > 1 else []
    out = {"block_lens": [len(b1), len(b2)], "best": []}
    cache = {}

    def enc_of(which, phase, sign, f_adv):
        k = (which, phase, sign, f_adv)
        if k not in cache:
            cache[k] = encode(b1 if which == 1 else b2, phase, sign, f_adv)
        return cache[k]

    rows = []
    for i in range(len(cpages) - 1):
        for swap in (False, True):
            wa, wb = (2, 1) if swap else (1, 2)
            for sign in (1, -1):
                for f_adv in (False, True):
                    for phase_a in range(KEYLEN):
                        for phase_b in range(KEYLEN):
                            for off_a in range(0, 20, 1):
                                ea = enc_of(wa, phase_a, sign, f_adv)
                                ma, na, _ = runs_of_matches(ea, cpages[i], off_a)
                                if na == 0 or ma / na < 0.5:
                                    continue
                                eb = enc_of(wb, phase_b, sign, f_adv)
                                mb, nb, _ = runs_of_matches(eb, cpages[i + 1], 0)
                                if nb == 0:
                                    continue
                                rows.append((ma / na + mb / nb, {
                                    "pages": [i + 1, i + 2], "swap": swap, "sign": sign,
                                    "f_advances": f_adv, "phase_a": phase_a, "phase_b": phase_b,
                                    "offset_a": off_a, "frac_a": round(ma / na, 3),
                                    "frac_b": round(mb / nb, 3)}))
    rows.sort(key=lambda r: -r[0])
    out["best"] = [r[1] for r in rows[:8]]
    for r in out["best"]:
        print(r, flush=True)

    b = out["best"][0]
    i = b["pages"][0] - 1
    pa, pb = (b2, b1) if b["swap"] else (b1, b2)
    ea = encode(pa, b["phase_a"], b["sign"], b["f_advances"])
    eb = encode(pb, b["phase_b"], b["sign"], b["f_advances"])
    for tag, enc, c, off in (("page %d" % (i + 1), ea, cpages[i], b["offset_a"]),
                             ("page %d" % (i + 2), eb, cpages[i + 1], 0)):
        m, n, runs = runs_of_matches(enc, c, off)
        out.setdefault("runs", {})[tag] = {"matches": m, "of": n, "runs": runs}
        print(tag, "matches", m, "of", n, "runs", runs, flush=True)
    with open(os.path.join(m277.LP, "analysis", "lane_330_crib_per_page.json"), "w",
              encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
