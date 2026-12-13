"""Lane 512b: is the four-run at offset 153 stable, or is it a mapping artefact?

The payload is 256 bytes; turning them into runes is a modelling choice, and a run of four that survives one choice and
dies under another is noise.  Four mappings are the plausible ones:

    b % 29          b % 29 with the rune alphabet 0-based
    (b - 1) % 29    1-based labels
    b // 9          an even 29-way split of 0..255
    b % 29 then +1  an off-by-one in the other direction

The run also has to be judged against its own family: 512 (sign, offset) pairs times 48 comparisons means a run of four
appears by chance in about 3.5 per cent of experiments, not 1.4e-6 - that figure is for one comparison, not for the grid.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_259c_align as m  # noqa: E402

N = 29
PAYLOAD = os.path.join(HERE, "pp49_51", "canon_256.bin")
KEYS = [(p - 1) % N for p in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83,
                              89, 97, 101, 103, 107, 109, 113, 127, 131, 137, 139, 149, 151, 157, 163, 167, 173, 179, 181,
                              191, 193, 197, 199, 211, 223)]


def longest_run(mask):
    run = best = 0
    for v in mask:
        run = run + 1 if v else 0
        best = max(best, run)
    return best


def main():
    raw = np.frombuffer(open(PAYLOAD, "rb").read(), dtype=np.uint8).astype(np.int64)
    maps = {
        "b%29": raw % N,
        "(b-1)%29": (raw - 1) % N,
        "b//9": np.minimum(raw // 9, N - 1),
        "(b%29+1)%29": (raw % N + 1) % N,
    }
    k = np.asarray(KEYS[:48], dtype=np.int64)
    for name, payload in maps.items():
        rows = []
        for sign in (1, -1):
            for shift in range(256):
                strand = np.asarray([(sign * int(payload[(shift + i) % 256])) % N for i in range(len(k))],
                                    dtype=np.int64)
                match = strand == k
                rows.append((longest_run(match), int(match.sum()), sign, shift))
        rows.sort(reverse=True)
        top = rows[0]
        print("%-12s best run %d, matches %d of %d  (sign %+d, offset %d)   second best run %d"
              % (name, top[0], top[1], len(k), top[2], top[3], rows[1][0]), flush=True)
    fam = 512 * len(k) / N ** 4
    print("\nfamily-wise chance of a run of 4: %.3f per mapping-grid (512 grid points x %d comparisons)" % (fam, len(k)))
    print("verdict: stable only if the same offset survives several mappings; a run that moves or vanishes is noise")
    return 0


if __name__ == "__main__":
    sys.exit(main())
