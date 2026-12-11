"""Lane 263: the AN END page under the standard Gematria Primus rune order.

Lane 262 left exactly one mismatched rune in stanza 1, at the single position
where the transcription uses the ambiguous pair ior/ear.  The published Gematria
Primus orders them  IA=..., EA=...  i.e. the opposite of the analysis module, so
we re-run with the standard order and check whether the page now decodes clean.

  c_i = p_i + (q_i - 1) mod 29,  q = consecutive primes from 2.
"""
import json
import sys

MAXP = 120000

STD = "ᚠᚢᚦᚩᚱᚳᚷᚹᚻᚾᛁᛄᛇᛈᛉᛋᛏᛒᛖᛗᛚᛝᛟᛞᚪᚫᚣᛡᛠ"  # IA=27, EA=28 (Gematria Primus)
IDX = {r: i for i, r in enumerate(STD)}
import os

LP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def primes(n):
    sieve = bytearray([1]) * (n + 1)
    sieve[0:2] = b"\0\0"
    for i in range(2, int(n ** 0.5) + 1):
        if sieve[i]:
            sieve[i * i :: i] = bytearray(len(sieve[i * i :: i]))
    return [i for i in range(n + 1) if sieve[i]]


PR = primes(MAXP)
KEY = [(p - 1) % 29 for p in PR]

L2I = {"F": 0, "U": 1, "TH": 2, "O": 3, "R": 4, "C": 5, "K": 5, "G": 6, "W": 7, "H": 8,
       "N": 9, "I": 10, "J": 11, "EO": 12, "P": 13, "X": 14, "S": 15, "T": 16, "B": 17,
       "E": 18, "M": 19, "L": 20, "NG": 21, "OE": 22, "D": 23, "A": 24, "AE": 25, "Y": 26,
       "IA": 27, "EA": 28, "V": 1, "Q": 5}


def to_idx(text):
    t = "".join(ch for ch in text.upper() if ch.isalpha())
    out, i, keys = [], 0, sorted(L2I, key=len, reverse=True)
    while i < len(t):
        for k in keys:
            if t.startswith(k, i):
                out.append(L2I[k])
                i += len(k)
                break
        else:
            i += 1
    return out


def blocks():
    raw = open(os.path.join(LP, "data", "sources", "relikd_p56_an_end.txt"), encoding="utf-8").read()
    out, cur = [], []
    for line in raw.splitlines():
        s = "".join(c for c in line if c in IDX)
        if s:
            cur.append(s)
        elif cur:
            out.append("".join(cur))
            cur = []
    if cur:
        out.append("".join(cur))
    return [[IDX[c] for c in b] for b in out]


def dec(c, s0):
    return "".join(STD[(c[i] - KEY[s0 + i]) % 29] for i in range(len(c)))


def main():
    bs = blocks()
    S1 = to_idx("AN END WITHIN THE DEEP WEB THERE EXISTS A PAGE THAT HASHES TO")
    S2 = to_idx("IT IS THE DUTY OF EVERY PILGRIM TO SEEK OUT THIS PAGE")
    out = {"lens": {"s1_plain": len(S1), "s1_cipher": len(bs[0]),
                    "s2_plain": len(S2), "s2_cipher": len(bs[1])}}

    # stanza 1: exact match, no skips, stream from prime 0
    out["s1_decoded"] = dec(bs[0], 0)
    out["s1_matches"] = sum(1 for i in range(min(len(S1), len(bs[0]))) if (S1[i] + KEY[i]) % 29 == bs[0][i])
    out["s1_expected"] = "".join(STD[x] for x in S1)

    # stanza 2: sweep the continuation offset and print the decodes
    cand = {}
    for s0 in range(42, 56):
        d = dec(bs[1], s0)
        n = sum(1 for i in range(min(len(S2), len(bs[1]))) if d[i] == out["s2_expected"][i]) if False else None
        cand[s0] = d
    out["s2_expected"] = "".join(STD[x] for x in S2)
    out["s2_decodes"] = cand

    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    sys.exit(main())
