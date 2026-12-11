"""Lane 261: full decipherment of the AN END page rune stanzas.

Rule established by lane 260:  c_i = p_i + (q_i - 1) mod 29,  q = consecutive primes.
Stanza 1 (45 runes) decodes to "AN END WITHIN THE DEEP WEB THERE EXISTS A PAGE
THAT HASHES TO" with a single interior prime skip.

Here we decrypt stanza 2 with the stream continued past stanza 1, sweeping the
continuation index, and print every candidate so nothing has to be assumed.
"""
import json
import sys

import lane_259c_align as m

MAXP = 40000


def primes(n):
    sieve = bytearray([1]) * (n + 1)
    sieve[0:2] = b"\0\0"
    for i in range(2, int(n ** 0.5) + 1):
        if sieve[i]:
            sieve[i * i :: i] = bytearray(len(sieve[i * i :: i]))
    return [i for i in range(n + 1) if sieve[i]]


PR = primes(MAXP)
KEY = [(p - 1) % 29 for p in PR]


def dec(c, s0):
    return "".join(m.NAME[(c[i] - KEY[s0 + i]) % 29] for i in range(len(c)))


def main():
    bs = m.blocks()
    out = {}
    for s0 in range(40, 60):
        out[s0] = {"stanza2": dec(bs[1], s0)}

    # also: stanza 1 under stream offset 1 (i.e. one prime skipped at the start)
    out["stanza1_from0"] = dec(bs[0], 0)
    out["stanza1_shift"] = dec(bs[0], 1)

    # and the hex block / remaining data for reference
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    sys.exit(main())
