"""Coverage probe: does my KEYSKIP-only decoder recover the OTHER constructions?

PROTOCOL.md 2: a control must (1) fire where the effect is known, (2) stay silent where it is
known absent, (3) be specific.  This is test (1) for my instrument against C11's four
statistically indistinguishable constructions (upstream challenges/c11_alt_constructions.py):
  KEYSKIP    -- my decoder's own model (reference: must recover)
  V-DELETE   -- strict filter, then each cipher rune deleted with p=0.187
  V-SILENT   -- mod 36, 7 silent symbols, cipher symbols >= 29 are not printed

Decoder under test: dpfast.viterbi_fast (mod 29, KEYSKIP model), handed the CORRECT key.
Recovery = LCS(decoded, recoverable plaintext) / max(len(decoded), len(recoverable)).
The question is not "is it good" but "is it nonzero at all": 0 means my past nulls say
nothing about that construction.

Usage: py -3 probe_cover.py [plants]
"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dpfast  # noqa: E402  (sets sys.argv on import internally)
import dpdecode as _d  # noqa: E402

N = 29
L = 240
DELTA = 0.187
M = 36


def rand_key(rng, n):
    return [rng.randrange(N) for _ in range(n)]


def strict(P, K, mod):
    out, j, cp = [], 0, None
    for p in P:
        while (p + K[j]) % mod == cp:
            j += 1
        cp = (p + K[j]) % mod
        out.append(cp)
        j += 1
    return out


def enc_keyskip(P, rng):
    K = rand_key(rng, 6 * len(P))
    return strict(P, K, N), K, list(P)


def enc_delete(P, rng):
    K = rand_key(rng, 6 * len(P))
    A = strict(P, K, N)
    keep = [rng.random() >= DELTA for _ in A]
    return [c for c, k in zip(A, keep) if k], K, [p for p, k in zip(P, keep) if k]


def lcs(a, b):
    prev = [0] * (len(b) + 1)
    for x in a:
        cur = [0]
        for j, y in enumerate(b):
            cur.append(prev[j] + 1 if x == y else max(prev[j + 1], cur[j]))
        prev = cur
    return prev[-1]


def english_runs(path, total):
    """Runs of English letters (no spaces) from the repo's own stream."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("lc", os.path.join(HERE, "lane_continuous2.py"))
    m = importlib.util.module_from_spec(spec)
    sys.argv = ["x"]
    spec.loader.exec_module(m)
    s = m.english_stream(total)
    return s


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 6
    stream = english_runs(None, 200000)
    print(f"english stream {len(stream)} runes")
    rng0 = random.Random(20261210)
    rows = {}
    for name, fn, ln in (("KEYSKIP", enc_keyskip, L), ("V-DELETE", enc_delete, int(L / (1 - DELTA)))):
        recs = []
        for t in range(n):
            a = rng0.randrange(0, len(stream) - ln)
            P = stream[a:a + ln]
            C, K, truth = fn(P, rng0)
            r = dpfast.viterbi_fast(C, K, width=200)
            out = r["plain_idx"]
            recs.append(lcs(out, truth) / max(len(out), len(truth), 1))
        rows[name] = recs
        print(f"{name:10s} n={n} recovery " + " ".join(f"{x:.3f}" for x in recs)
              + f"  mean {sum(recs)/len(recs):.3f}")
    print("\nA construction whose mean recovery is near 0 is NOT covered by my instrument:")
    print("every null I published under it is silent about that construction, not about LP2.")


if __name__ == "__main__":
    main()
