"""Lane 332: what is the ninety-one-rune agreement made of?

Lane 331 found that the best Vigenere alignment matches at position 150 for ninety-one consecutive runes and
almost nowhere else - a run of ones, then one long block.  That shape has two possible causes and they mean
very different things: either the alignment is right inside that block and something re-syncs it there, or the
agreement is a construction artefact of the comparison and the crib is worthless.  This lane prints the block
itself and the implied key sequence inside it, so the answer is visible rather than argued.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_277_master_gpos as m277  # noqa: E402
import lane_285_vigenere_check as m285  # noqa: E402
from lane_328_crib_align import blocks  # noqa: E402

N = 29
PHASE, SIGN, OFF = 6, -1, 6


def main():
    pages = m277.parse_master()
    IDX = m277.IDX
    c = [IDX[ch] for ch in pages[12]] + [IDX[ch] for ch in pages[13]]
    p = m285.to_idx(" ".join(blocks()))
    enc, s = [], 0
    for x in p:
        if x == 0:
            enc.append(0)
            continue
        enc.append((x + SIGN * m285.KEY[(s + PHASE) % len(m285.KEY)]) % N)
        s += 1
    lo, hi = 145, 250
    out = {"cipher_len": len(c), "plain_len": len(p), "window": [lo, hi],
           "cipher": "".join(m277.STD[c[OFF + j]] for j in range(lo, min(hi, len(c) - OFF))),
           "rebuilt": "".join(m277.STD[enc[j]] for j in range(lo, min(hi, len(enc)))),
           "plain": p[lo:min(hi, len(enc))],
           "implied_shifts": [(c[OFF + j] - p[j]) % N for j in range(lo, min(hi, len(p), len(c) - OFF))]}
    print("cipher ", out["cipher"], flush=True)
    print("rebuilt", out["rebuilt"], flush=True)
    print("plain  ", out["plain"], flush=True)
    print("implied shifts", out["implied_shifts"][:40], flush=True)
    print("key sequence  ", [m285.KEY[(i + PHASE) % len(m285.KEY)] for i in range(40)], flush=True)

    # does the implied shift sequence repeat with the key's period, and is it the key at all?
    imp = out["implied_shifts"]
    out["implied_is_key"] = [i for i, v in enumerate(imp) if v in m285.KEY][:20]
    out["distinct_implied"] = len(set(imp))
    out["key_period_agreement"] = sum(1 for i in range(len(imp))
                                      if imp[i] == m285.KEY[(i + PHASE + s0) % len(m285.KEY)]
                                      for s0 in [0]) if imp else 0
    print("distinct implied shifts in window:", out["distinct_implied"], flush=True)
    with open(os.path.join(m277.LP, "analysis", "lane_332_crib_block.json"), "w",
              encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
