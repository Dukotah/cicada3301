"""Lane 331: read the Vigenere pages' divergences instead of guessing at them.

Lanes 328-330 have established what does not work: no page pair, page, block assignment, phase, sign,
digraph setting or escape convention reproduces the Vigenere pages outright.  What does work, over a
stretch of ninety-one runes, is one configuration: pages 13-14 as a single stream, the two translation
blocks joined, sign -1 of the printed shift list, phase 6, six runes of page header skipped.

A ninety-one-rune exact agreement cannot be chance at 1/29 per position, so the rule is right there and
something happens at the edges of that stretch.  This lane prints it: the run structure, and around every
divergence the last runes before it and the first runes after it, with the plaintext in the clear.  If the
divergence is an extra literal F in the ciphertext the escape rule explains it; if it is a duplicated rune
the redraw does; anything else is a transcription or translation difference, which is also worth knowing
before the map keeps calling this crib established.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_277_master_gpos as m277  # noqa: E402
import lane_285_vigenere_check as m285  # noqa: E402
import lane_327_known_repeats as m327  # noqa: E402
from lane_328_crib_align import blocks  # noqa: E402

N = 29
CFG = {"pages": [13, 14], "phase": 6, "sign": -1, "offset": 6}


def main():
    pages = m277.parse_master()
    IDX = m277.IDX
    c = [IDX[ch] for ch in pages[CFG["pages"][0] - 1]] + [IDX[ch] for ch in pages[CFG["pages"][1] - 1]]
    bl = blocks()
    p = m285.to_idx(" ".join(bl))
    enc, s, esc = [], 0, []
    for x in p:
        if x == 0:
            enc.append(0)
            esc.append(len(enc) - 1)
            continue
        enc.append((x + CFG["sign"] * m285.KEY[(s + CFG["phase"]) % len(m285.KEY)]) % N)
        s += 1
    off = CFG["offset"]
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
    out = {"config": CFG, "cipher_runes": len(c), "plain_runes": len(p),
           "matches": int(sum(flags)), "of": n, "runs": runs[:20],
           "longest": max((r[1] for r in runs), default=0), "F_escape_positions": esc}

    print("matches", out["matches"], "of", n, "runs", out["runs"], flush=True)

    # around each divergence: the aligned pair and the plaintext
    div = [i for i, v in enumerate(flags) if not v][:10]
    detail = []
    for i in div:
        lo = max(0, i - 4)
        detail.append({
            "i": i,
            "cipher": "".join(m277.STD[c[off + j]] for j in range(lo, min(n, i + 5))),
            "rebuilt": "".join(m277.STD[enc[j]] for j in range(lo, min(n, i + 5))),
            "plain_idx": p[lo:i + 5],
            "match_before": int(sum(flags[lo:i])),
            "cipher_at": int(c[off + i]), "rebuilt_at": int(enc[i]),
            "plain_at": int(p[i]) if i < len(p) else None})
    out["divergences"] = detail
    for d in detail:
        print(d, flush=True)
    with open(os.path.join(m277.LP, "analysis", "lane_331_crib_divergences.json"), "w",
              encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
