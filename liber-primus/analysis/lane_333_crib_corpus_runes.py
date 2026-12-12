"""Lane 333: the crib against the corpus's own rune block, not against the master.

The corpus prints 14.jpg's runes itself, with its separators, immediately under the stated key and the
stated plaintext.  Lanes 328-330 aligned the plaintext against the *master* transcription and found no
configuration that works outright, which may only mean the master's page for 14.jpg is a different page or
carries marginalia.  This lane removes that doubt: the plaintext block the corpus gives for 14.jpg is
aligned against the rune block the same section of the corpus gives for 14.jpg, over every phase, both
signs, every offset, with and without the literal-F escape.

If a configuration matches throughout, the crib is verified where it is printed, and the repeat structure of
an enciphered page becomes measurable on ground truth - which is what lane 327 was after.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_277_master_gpos as m277  # noqa: E402
import lane_285_vigenere_check as m285  # noqa: E402

N = 29
KEYLEN = len(m285.KEY)


def corpus_runes():
    """the rune block the corpus prints for 14.jpg, and the two plaintext blocks that follow"""
    txt = open(os.path.join(m277.LP, "data", "scream314_lp.md"), encoding="utf-8").read()
    out = {}
    m = re.search(r"\*\*Key:\*\* 29, 19, 25.*?Note:.*?Runes:\s*\n(.*?)\nDecoding the runes", txt, re.S)
    if m:
        out["14_runes"] = "".join(ch for ch in m.group(1) if ch in m277.IDX)
    plains = re.findall(r"using a Vigenere cipher and key `FIRFUMFERENFE` yields:\s*\n(.*?)\nOutguess:", txt, re.S)
    out["plain_blocks"] = [" ".join(ln.strip() for ln in b.splitlines() if ln.strip()) for b in plains]
    return out


def encode(p, phase, sign, f_mode):
    enc, s = [], 0
    for x in p:
        if x == 0:
            if f_mode == "literal":
                enc.append(0)
            continue
        enc.append((x + sign * m285.KEY[(s + phase) % KEYLEN]) % N)
        s += 1
    return enc


def main():
    got = corpus_runes()
    IDX = m277.IDX
    c = [IDX[ch] for ch in got["14_runes"]]
    plains = [m285.to_idx(b) for b in got["plain_blocks"]]
    out = {"cipher_runes": len(c), "plain_lens": [len(p) for p in plains],
           "cipher_head": got["14_runes"][:60]}
    rows = []
    for bi, p in enumerate(plains):
        for f_mode in ("literal", "omit"):
            for sign in (1, -1):
                for phase in range(KEYLEN):
                    enc = encode(p, phase, sign, f_mode)
                    for off in range(0, 15):
                        n = min(len(enc), len(c) - off)
                        if n < 50:
                            continue
                        m = sum(1 for i in range(n) if enc[i] == c[off + i])
                        rows.append((m / n, {"block": bi, "f": f_mode, "sign": sign,
                                             "phase": phase, "offset": off,
                                             "matches": m, "of": n,
                                             "frac": round(m / n, 3)}))
    rows.sort(key=lambda r: -r[0])
    out["best"] = [r[1] for r in rows[:10]]
    for r in out["best"]:
        print(r, flush=True)
    with open(os.path.join(m277.LP, "analysis", "lane_333_crib_corpus_runes.json"), "w",
              encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
