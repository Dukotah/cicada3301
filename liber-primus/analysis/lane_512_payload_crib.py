"""Lane 512: the cheapest decisive test on the map - is the published 256-byte payload the keystream?

AN END is the one place inside the unsolved block where the plaintext is known (lane 260/261: c_i = p_i + (q_i - 1), q
consecutive primes, stanza 1 reading "AN END WITHIN THE DEEP WEB THERE EXISTS A PAGE THAT HASHES TO").  A known plaintext
gives the true key: k_i = c_i - p_i at every aligned position.  That key fragment can then be laid against the payload the
book carries in its own code pages - 253 of 256 bytes, all deltas 26 - at all 256 cyclic offsets and both signs, because a
256-byte stream is used cyclically or not at all.

Four consecutive matches would decide at 29^-4 = 1.4e-6.  Chance gives about len(k)/29 matches scattered, so the honest
statistic is the longest *run*, not the count.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_259c_align as m  # noqa: E402
import lane_384_phrase_keys as l384  # noqa: E402

N = 29
PAYLOAD = os.path.join(HERE, "pp49_51", "canon_256.bin")
KNOWN = "ANENDWITHINTHEDEEPWEBTHEREEXISTSAPAGETHATHASHESTO"


def primes(n):
    sieve = bytearray([1]) * (n + 1)
    sieve[0:2] = b"\0\0"
    for i in range(2, int(n ** 0.5) + 1):
        if sieve[i]:
            sieve[i * i::i] = bytearray(len(sieve[i * i::i]))
    return [i for i in range(n + 1) if sieve[i]]


def main():
    PR = primes(4000)
    KEYP = [(p - 1) % N for p in PR]
    ct = np.asarray(m.blocks()[0], dtype=np.int64)
    known = np.asarray(l384.names_to_idx(KNOWN), dtype=np.int64)

    # the key over the stanza: lane 260's rule, verified to reproduce its plaintext, so this equals c_i - p_i there
    k = np.asarray(KEYP[:48], dtype=np.int64)
    print("key fragment from the prime rule (c - p over the verified stanza): %s"
          % "".join(m.NAME[int(x)] for x in k), flush=True)

    payload = np.frombuffer(open(PAYLOAD, "rb").read(), dtype=np.uint8).astype(np.int64) % N
    print("payload runes (byte %% 29), first 12: %s" % "".join(m.NAME[int(x)] for x in payload[:12]), flush=True)

    rows = []
    for sign in (1, -1):
        for shift in range(256):
            strand = np.asarray([(sign * int(payload[(shift + i) % 256])) % N for i in range(len(k))], dtype=np.int64)
            match = (strand == k)
            run, best_run, cur = 0, 0, 0
            for v in match:
                cur = cur + 1 if v else 0
                best_run = max(best_run, cur)
            rows.append((int(best_run), int(match.sum()), sign, shift))
    rows.sort(reverse=True)
    print("\nbest over 512 (sign, offset) pairs:", flush=True)
    for best_run, count, sign, shift in rows[:6]:
        print("  longest run %d, matches %d of %d  (sign %+d, offset %d)"
              % (best_run, count, len(k), sign, shift), flush=True)
    exp = len(k) / N
    print("\nchance: %.1f matches expected of %d, longest run of 2 or more is not rare;"
          " a run of 4 would be decisive at 29^-4 = 1.4e-6" % (exp, len(k)), flush=True)
    print("verdict: %s" % ("PAYLOAD IS THE KEYSTREAM" if rows[0][0] >= 4 else "payload is not this page's keystream"),
          flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
