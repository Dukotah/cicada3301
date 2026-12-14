"""Real Sieve of Eratosthenes for the ladder lanes.

The repo's `lp.ciphers._sieve_primes` is trial division (`all(cand % p ...)`), i.e.
O(n * pi(n)): 4,448 primes take ~1.1 s and 122,652 primes never finish. A bytearray
sieve gives the same stream in ~0.2 s, so ladder lanes stop being compute-bound.
"""


def primes(count):
    import math
    if count < 6:
        limit = 15
    else:
        limit = int(count * (math.log(count) + math.log(math.log(count)))) + 10
    while True:
        s = bytearray([1]) * (limit + 1)
        s[0] = 0
        if limit >= 1:
            s[1] = 0
        i = 2
        while i * i <= limit:
            if s[i]:
                step = i
                start = i * i
                s[start::step] = bytearray(len(range(start, limit + 1, step)))
            i += 1
        out = [j for j in range(limit + 1) if s[j]]
        if len(out) >= count:
            return out[:count]
        limit = int(limit * 1.3) + 100


def verify_against_library(n=2000):
    import os
    import sys
    here = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, os.path.join(here, "..", "repo", "liber-primus", "src"))
    from lp import ciphers as CI
    p = primes(n)
    return (p == CI.prime_stream(n, start=0),
            [(x - 1) % 29 for x in p] == CI.prime_totient_stream(n, start=0))


if __name__ == "__main__":
    import time
    t = time.time()
    p = primes(122652)
    print(f"122,652 primes in {time.time() - t:.2f}s; last = {p[-1]}")
    print("matches library on 2000:", verify_against_library())
