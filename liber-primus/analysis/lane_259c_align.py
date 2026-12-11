"""Lane 259c - the exact key alignment of the AN END page.

Lane 259b showed that for the first stanza of page 73 the key c - p equals
phi(prime) mod 29 in order for 36 consecutive runes, starting at the first prime.
The chance of that by accident is nil, so the totient reading of the page is real
and this script reconstructs the whole alignment.

The stream may be consumed faster than the text: an anti-repeat filter draws again
when the rune it would write equals the one just written.  A skip of one value in
such a place is the filter's fingerprint, and the skipped value should be the one
that would have duplicated the previous rune.

  c_i = p_i + T_{s_i} mod 29,  s_i increasing, s_{i+1} - s_i in 1..4
  at a skip, p_i + T_{s_i - 1} == c_{i-1}   (the collision that caused it)
"""
import os

LP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IDX = {r: i for i, r in enumerate("ᚠᚢᚦᚩᚱᚳᚷᚹᚻᚾᛁᛄᛇᛈᛉᛋᛏᛒᛖᛗᛚᛝᛟᛞᚪᚫᚣᛠᛡ")}
NAME = "ᚠᚢᚦᚩᚱᚳᚷᚹᚻᚾᛁᛄᛇᛈᛉᛋᛏᛒᛖᛗᛚᛝᛟᛞᚪᚫᚣᛠᛡ"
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


def align(c, P, T, p0, s0, max_skip=4):
    """Walk the ciphertext; s0 is the index of the last consumed stream value."""
    steps, i, s = [], 0, s0
    while i < len(c) and p0 + i < len(P):
        pi = P[p0 + i]
        found = None
        for d in range(1, max_skip + 1):
            if s + d < len(T) and (pi + T[s + d]) % 29 == c[i]:
                found = d
                break
        if found is None:
            break
        steps.append((i, p0 + i, s + found, found))
        s += found
        i += 1
    return steps, i, s


def report(name, c, steps, i, s, P, T):
    skips = [(st[0], st[3]) for st in steps if st[3] > 1]
    print(f"\n{name}: {i}/{len(c)} runes aligned, stream ended at value {s}, "
          f"skips {[(k, d) for k, d in skips]}")
    for k, d in skips:
        prev_c = c[k - 1] if k else None
        if k:
            would = (P[steps[k][1]] + T[steps[k - 1][2] + 1]) % 29
            print(f"  skip at ciphertext {k} (+{d}): the value skipped would have written "
                  f"{NAME[would]}, the previous rune is {NAME[prev_c]}, collision "
                  f"{would == prev_c}")


def main():
    T = totients(6000)
    bs = blocks()
    P = to_idx(PLAIN)
    print(f"plaintext {len(P)} runes, blocks {[len(b) for b in bs]}")
    print("plaintext as runes:", "".join(NAME[x] for x in P))

    steps, i, s = align(bs[0], P, T, 0, -1)
    report("stanza 1 (plaintext from 0, stream from 0)", bs[0], steps, i, s, P, T)
    print("  runes aligned:", i, "of", len(bs[0]))

    print("\nstanza 2: search over plaintext offset and stream position")
    best = []
    for p0 in range(max(0, len(P) - len(bs[1]) + 1)):
        for s0 in range(-1, 300):
            st, i2, s2 = align(bs[1], P, T, p0, s0)
            if i2:
                best.append((i2, p0, s0, s2))
    best.sort(reverse=True)
    for i2, p0, s0, s2 in best[:6]:
        print(f"  plaintext offset {p0}, stream from {s0}: {i2}/{len(bs[1])} runes, ends at {s2}")
    if best:
        i2, p0, s0, s2 = best[0]
        st, _, _ = align(bs[1], P, T, p0, s0)
        report(f"stanza 2 best (offset {p0}, stream {s0})", bs[1], st, i2, s2, P, T)


if __name__ == "__main__":
    main()
