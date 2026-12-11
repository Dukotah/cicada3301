"""Lane 262: exact alignment of the AN END stanzas against the known wording.

Rule: c_i = p_i + (KEY[s_i]) mod 29 with KEY = (prime-1) mod 29 for consecutive
primes, plus a possible prime skip where the anti-repeat filter fires and a
possible one-rune insertion in the ciphertext.

We brute force, with no tuning: stream offset o (= s - i), one insertion point,
and score the exact-match count for the known English.
"""
import json
import sys

import lane_259c_align as m

MAXP = 120000


def primes(n):
    sieve = bytearray([1]) * (n + 1)
    sieve[0:2] = b"\0\0"
    for i in range(2, int(n ** 0.5) + 1):
        if sieve[i]:
            sieve[i * i :: i] = bytearray(len(sieve[i * i :: i]))
    return [i for i in range(n + 1) if sieve[i]]


PR = primes(MAXP)
KEY = [(p - 1) % 29 for p in PR]


def score(c, P, o, ins_at, ins_len=1):
    """match count; plaintext index stalls by ins_len from ciphertext position ins_at"""
    n = 0
    dec = []
    for i, cv in enumerate(c):
        j = i - (ins_len if i >= ins_at else 0)
        if not (0 <= j < len(P)):
            dec.append("?")
            continue
        k = KEY[o + i]
        if (P[j] + k) % 29 == cv:
            n += 1
            dec.append(m.NAME[P[j]])
        else:
            dec.append(m.NAME[(cv - k) % 29])
    return n, "".join(dec)


def main():
    bs = m.blocks()
    # known wording, rune glyphs; W = ᚹ (as the page itself uses in WEB / WITHIN)
    words = {
        "s2W": "ᛁᛏᛁᛋᚦᛖᛞᚢᛏᚣᚩᚠᛖᚹᛖᚱᚣᛈᛁᛚᚷᚱᛁᛗᛏᚩᛋᛖᛖᚳᚩᚢᛏᚦᛁᛋᛈᚪᚷᛖ",
        "s2U": "ᛁᛏᛁᛋᚦᛖᛞᚢᛏᚣᚩᚠᛖᚢᛖᚱᚣᛈᛁᛚᚷᚱᛁᛗᛏᚩᛋᛖᛖᚳᚩᚢᛏᚦᛁᛋᛈᚪᚷᛖ",
        "s1": "ᚪᚾᛖᚾᛞᚹᛁᚦᛁᚾᚦᛖᛞᛖᛖᛈᚹᛖᛒᚦᛖᚱᛖᛖᛉᛁᛋᛏᛋᚪᛈᚪᚷᛖᚦᚪᛏᚻᚪᛋᚻᛖᛋᛏᚩ",
    }
    out = {}
    for tag, txt in words.items():
        P = m.to_idx(txt)
        c = bs[0] if tag == "s1" else bs[1]
        best = []
        for o in range(0, 400):
            for k in range(0, len(c) + 1):
                for il in (0, 1):
                    n, dec = score(c, P, o, k, il)
                    if n:
                        best.append((n, o, k, il, dec))
        best.sort(key=lambda t: -t[0])
        out[tag] = {"P_len": len(P), "c_len": len(c), "top": [
            {"match": n, "offset": o, "ins_at": k, "ins_len": il, "decoded": d}
            for n, o, k, il, d in best[:5]
        ]}
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    sys.exit(main())
