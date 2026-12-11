"""Lane 260: test the hard rule  c_i = p_i + (q_i - 1) mod 29,  q_i = i-th prime.

Lane 259 found that with the assumed AN END plaintext the required key stream is
exactly the sequence  prime - 1  (mod 29)  for 36 consecutive runes.  This script
turns that into a hard, no-skip rule and tests it:
  1. on stanza 1 at offset 0 (expect a long exact run, then the break),
  2. by reading the *implied* plaintext where the run breaks,
  3. on stanza 2 over every plaintext offset and every stream start.
No randomness, no tuning: the stream is fully determined by the primes.
"""
import json
import sys

import lane_259c_align as m

MAXP = 20000


def primes(n):
    sieve = bytearray([1]) * (n + 1)
    sieve[0:2] = b"\0\0"
    for i in range(2, int(n ** 0.5) + 1):
        if sieve[i]:
            sieve[i * i :: i] = bytearray(len(sieve[i * i :: i]))
    return [i for i in range(n + 1) if sieve[i]]


PR = primes(MAXP)
KEY = [(p - 1) % 29 for p in PR]


def score(c, P, p0, s0):
    """Exact, no-skip match of c against plaintext offset p0, stream start s0."""
    n = 0
    for i, cv in enumerate(c):
        if p0 + i >= len(P) or s0 + i >= len(KEY):
            break
        if (P[p0 + i] + KEY[s0 + i]) % 29 == cv:
            n += 1
        else:
            break
    return n


def main():
    bs = m.blocks()
    P = m.to_idx(m.PLAIN)
    out = {"plaintext_runes": len(P), "stanzas": [len(b) for b in bs]}

    # --- stanza 1 at offset 0, stream from prime #0
    c = bs[0]
    run = score(c, P, 0, 0)
    out["stanza1_run"] = run
    out["stanza1_len"] = len(c)
    implied = [(c[i] - KEY[i]) % 29 for i in range(len(c))]
    out["stanza1_implied"] = "".join(m.NAME[x] for x in implied)
    out["stanza1_assumed"] = "".join(m.NAME[x] for x in P[: len(c)])
    out["break_at"] = run
    out["cipher_from_break"] = "".join(m.NAME[x] for x in c[run:])
    out["implied_from_break"] = "".join(m.NAME[x] for x in implied[run:])
    out["assumed_from_break"] = "".join(m.NAME[x] for x in P[run : run + len(c)])

    # --- stanza 2: best exact run over plaintext offset x stream start
    c2 = bs[1]
    best = []
    for s0 in range(0, 4000):
        for p0 in range(0, len(P)):
            n = score(c2, P, p0, s0)
            if n >= 3:
                best.append((n, p0, s0))
    best.sort(reverse=True)
    out["stanza2_top"] = [
        {"run": n, "p0": p0, "s0": s0, "plain": "".join(m.NAME[x] for x in P[p0 : p0 + 12])}
        for n, p0, s0 in best[:10]
    ]
    # --- and the implied plaintext of stanza 2 under the pure stream from #0
    imp2 = [(c2[i] - KEY[i]) % 29 for i in range(len(c2))]
    out["stanza2_implied_from0"] = "".join(m.NAME[x] for x in imp2)

    print(json.dumps(out, ensure_ascii=False, indent=1))
    with open("analysis/lane_260_prime_minus_one.json", "w") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    sys.exit(main())
