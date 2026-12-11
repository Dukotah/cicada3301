"""Lane 259b - how far the totient alignment runs, and where it breaks.

Lane 259 found that the first twelve values of c - p for the AN END page equal
phi(prime) mod 29 from the very first prime.  Twelve values of a 29-symbol stream
matching a 200 000-value stream at a given place is a chance of order 4e-13, so the
totient reading is real.  The next question is where it stops matching and what the
break looks like: a skip of one keystream value at the break is the anti-repeat
filter consuming an extra value when the rune it would have written equals the one
before it.
"""
import os

LP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IDX = {r: i for i, r in enumerate("ᚠᚢᚦᚩᚱᚳᚷᚹᚻᚾᛁᛄᛇᛈᛉᛋᛏᛒᛖᛗᛚᛝᛟᛞᚪᚫᚣᛠᛡ")}
LETTER2IDX = {"F": 0, "U": 1, "TH": 2, "O": 3, "R": 4, "C": 5, "G": 6, "W": 7, "H": 8,
              "N": 9, "I": 10, "J": 11, "EO": 12, "P": 13, "X": 14, "S": 15, "T": 16,
              "B": 17, "E": 18, "M": 19, "L": 20, "NG": 21, "OE": 22, "D": 23, "A": 24,
              "AE": 25, "Y": 26, "IA": 27, "IO": 28, "K": 5, "Q": 5, "Z": 14, "V": 1}


def to_idx(text):
    t = "".join(ch for ch in text.upper() if ch.isalpha())
    out, i, keys = [], 0, sorted(LETTER2IDX, key=len, reverse=True)
    while i < len(t):
        for k in keys:
            if t.startswith(k, i):
                out.append(LETTER2IDX[k])
                i += len(k)
                break
        else:
            i += 1
    return out


def totients(n, limit=200000):
    sieve = bytearray([1]) * limit
    sieve[0] = sieve[1] = 0
    for i in range(2, int(limit ** 0.5) + 1):
        if sieve[i]:
            sieve[i * i::i] = bytearray(len(sieve[i * i::i]))
    return [(i - 1) % 29 for i in range(limit) if sieve[i]][:n]


def blocks():
    raw = open(os.path.join(LP, "data", "sources", "relikd_p56_an_end.txt"),
               encoding="utf-8").read()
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


PLAIN = ("AN END WITHIN THE DEEP WEB THERE EXISTS A PAGE THAT HASHES TO "
         "IT IS THE DUTY OF EVERY PILGRIM TO SEEK OUT THIS PAGE")


def main():
    T = totients(5000)
    bs = blocks()
    P = to_idx(PLAIN)
    print("plaintext runes:", len(P))
    print("expected letters:", "".join("ᚠᚢᚦᚩᚱᚳᚷᚹᚻᚾᛁᛄᛇᛈᛉᛋᛏᛒᛖᛗᛚᛝᛟᛞᚪᚫᚣᛠᛡ"[x] for x in P[:40]))

    for bi, c in enumerate(bs):
        print(f"\nblock {bi}: {len(c)} runes")
        key = [(c[i] - P[i]) % 29 for i in range(min(len(c), len(P)))]
        print("  key  :", key[:30])
        print("  tot  :", T[:30])
        k = 0
        while k < len(key) and key[k] == T[k]:
            k += 1
        print(f"  matches phi(prime) in order for {k} runes, then breaks "
              f"(key {key[k] if k < len(key) else None} vs totient {T[k]})")

    # second block is later in the plaintext; try every offset
    print("\nblock 1 against every plaintext offset:")
    c = bs[1]
    best = None
    for start in range(len(P) - len(c) + 1):
        key = [(c[i] - P[start + i]) % 29 for i in range(len(c))]
        k = 0
        while k < len(key) and k < len(T) and key[k] == T[k]:
            k += 1
        if best is None or k > best[1]:
            best = (start, k)
    print(f"  best offset {best[0]}: matches the stream from prime 1 for {best[1]} runes")


if __name__ == "__main__":
    main()
