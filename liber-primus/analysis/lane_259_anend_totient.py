"""Lane 259 - reproduce the AN END page with the totient stream.

The community's solution of page 73 (LP2 page 56) is a totient keystream, and the
page's plaintext is known verbatim:

  AN END: WITHIN THE DEEP WEB THERE EXISTS A PAGE THAT HASHES TO:
  <128 hex digits>
  IT IS THE DUTY OF EVERY PILGRIM TO SEEK OUT THIS PAGE.

The page prints three rune lines, the hex, then two rune lines.  If the runes are
that text under k_i = +-phi(prime_i) mod 29, then c - p (or p - c) taken over the
right window of the plaintext must appear *exactly* as a contiguous run in the
totient stream.  That is a search, not a guess: build the stream for the first
200 000 primes and look for the key sequence with bytes.find().

Outcomes
  a hit   -> the totient reading is confirmed and the alignment (window, sign,
             prime index) is recovered exactly, which is what K-OPEN-15 needs in
             order to compare any candidate key with the 256-byte payload
  no hit  -> either the plaintext here is not the enciphered text (the rune block
             is 45 runes against 49 letters, so it may not be), or the stream is
             not totient over consecutive primes
"""
import os

LP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNES = "ᚠᚢᚦᚩᚱᚳᚷᚹᚻᚾᛁᛄᛇᛈᛉᛋᛏᛒᛖᛗᛚᛝᛟᛞᚪᚫᚣᛠᛡᛢᛣᛥᛦᛧᛨᚴᛅ"
IDX = {r: i for i, r in enumerate(RUNES[:29])}

LETTER2IDX = {
    "F": 0, "U": 1, "TH": 2, "O": 3, "R": 4, "C": 5, "G": 6, "W": 7, "H": 8, "N": 9,
    "I": 10, "J": 11, "EO": 12, "P": 13, "X": 14, "S": 15, "T": 16, "B": 17, "E": 18,
    "M": 19, "L": 20, "NG": 21, "OE": 22, "D": 23, "A": 24, "AE": 25, "Y": 26,
    "IA": 27, "IO": 28, "K": 5, "Q": 5, "Z": 14, "V": 1,
}


def text_to_idx(text):
    t = "".join(ch for ch in text.upper() if ch.isalpha())
    out, i = [], 0
    keys = sorted(LETTER2IDX, key=len, reverse=True)
    while i < len(t):
        for k in keys:
            if t.startswith(k, i):
                out.append(LETTER2IDX[k])
                i += len(k)
                break
        else:
            i += 1
    return out


def totient_stream(n_primes):
    """phi(p) mod 29 for the first n primes."""
    limit = 4_000_000
    sieve = bytearray([1]) * limit
    sieve[0] = sieve[1] = 0
    for i in range(2, int(limit ** 0.5) + 1):
        if sieve[i]:
            sieve[i * i::i] = bytearray(len(sieve[i * i::i]))
    primes = [i for i in range(limit) if sieve[i]][:n_primes]
    return bytes((p - 1) % 29 for p in primes), bytes(p % 29 for p in primes)


def cipher_blocks():
    path = os.path.join(LP, "data", "sources", "relikd_p56_an_end.txt")
    raw = open(path, encoding="utf-8").read()
    blocks, cur = [], []
    for line in raw.splitlines():
        s = "".join(c for c in line if c in IDX)
        if s:
            cur.append(s)
        elif cur:
            blocks.append("".join(cur))
            cur = []
    if cur:
        blocks.append("".join(cur))
    return [[IDX[c] for c in b] for b in blocks]


PLAIN = ("AN END WITHIN THE DEEP WEB THERE EXISTS A PAGE THAT HASHES TO "
         "IT IS THE DUTY OF EVERY PILGRIM TO SEEK OUT THIS PAGE")


def main():
    blocks = cipher_blocks()
    print("cipher blocks:", [len(b) for b in blocks])
    tot, primes = totient_stream(200000)
    print(f"totient stream {len(tot)} values, primes stream {len(primes)} values")

    P = text_to_idx(PLAIN)
    print(f"plaintext as runes: {len(P)}")

    hits = 0
    for bi, c in enumerate(blocks):
        n = len(c)
        for start in range(0, max(1, len(P) - n + 1)):
            win = P[start:start + n]
            if len(win) != n:
                continue
            for sign in (+1, -1):
                key = bytes([(c[i] - win[i]) % 29 if sign > 0 else (win[i] - c[i]) % 29
                             for i in range(n)])
                for name, stream in (("totient", tot), ("prime", primes)):
                    pos = stream.find(key)
                    if pos >= 0:
                        print(f"  HIT block {bi}: window {start}, sign {sign:+d}, {name} stream at "
                              f"index {pos}")
                        hits += 1
                    # also allow a run of 12 to prove a partial match is possible
                    if n > 12:
                        for k in range(0, n - 12):
                            if stream.find(key[k:k + 12]) >= 0:
                                print(f"  partial 12-rune hit block {bi} window {start} sign {sign:+d} "
                                      f"{name} at key offset {k}")
                                hits += 1
                                break
    print(f"\nhits: {hits}")
    if not hits:
        print("no exact run of the key in either stream: the plaintext window tried is not the "
              "enciphered text, or the stream is not totient/prime over consecutive primes")


if __name__ == "__main__":
    main()
