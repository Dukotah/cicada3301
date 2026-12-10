"""V-SILENT (mod 36) against LP2, same principle as lane 25: no decoder freedom.

The construction (§4.A of the external audit, and C11's third readable variant): the cipher
works modulo 36 -- 29 printed runes plus 7 symbols that print nothing, with the word space
being plaintext symbol 29 -- and the key is uniform on 0..35.  So the printed stream is a
subsequence of the mod-36 cipher stream, exactly as under V-DELETE, but with a wider alphabet.

Same lesson as lane 25 applies twice over: a free search over "where the silent symbols were"
manufactures structure under any key, so the test is built with zero freedom -- 86
deterministic rules on the key pointer decide where a silent symbol is consumed -- and the
control must recover its own rule before the LP2 arm means anything.

Validation runs over 36 plaintext symbols, so the expected English value is NOT 0.0622 (that
is the 29-symbol figure): the word space (symbol 29) repeats far more often.  Both arms are
therefore measured, never assumed.

Usage: py -3 lane_silent.py plants [n]
       py -3 lane_silent.py lp2    [n] [null_keys]
"""
import importlib.util
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lane_delete_rules as L  # noqa: E402

M = 36
SPACE = 29
L.N = M                                   # rules and decode now work mod 36


def keystreams36(need):
    from fastprime import primes
    P = primes(need + 16)
    out = [("totient_prime", [(p - 1) % M for p in P]),
           ("prime", [p % M for p in P]),
           ("index", [i % M for i in range(need)]),
           ("squares", [(i * i) % M for i in range(need)]),
           ("cubes", [(i * i * i) % M for i in range(need)]),
           ("prime_atbash", [(M - 1 - p) % M for p in P])]
    fib = [1, 1]
    while len(fib) < need:
        fib.append((fib[-1] + fib[-2]) % M)
    out.append(("fib", fib))
    cum, acc = [], 0
    for p in P[:need]:
        acc = (acc + p) % M
        cum.append(acc)
    out.append(("prime_cum", cum))
    for c in range(M):
        out.append((f"shift{c}", [c] * need))
    return [(n, k[:need]) for n, k in out if len(k) >= need]


def english36(need):
    """English at 36 symbols: rune indices, with the word space as symbol 29 between runs."""
    base = L.lc.english_stream(need * 2)
    out = []
    for i, x in enumerate(base):
        out.append(x)
        if i % 6 == 5:                      # a crude word length: 6 runes per word
            out.append(SPACE)
    return out[:need]


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "plants"
    argv = list(sys.argv)
    ln = int(argv[2]) if len(argv) > 2 else 1200
    rng = random.Random(20261215)
    R = L.rules()
    src = english36(max(4 * ln, 4000))
    print(f"mod {M}, {len(R)} rules, plaintext source {len(src)} symbols", flush=True)

    if mode == "plants":
        for rname in ("k%5==2", "j%4==1"):
            pred = dict(R)[rname]
            a = rng.randrange(0, len(src) - ln)
            P = src[a:a + ln]
            K = [rng.randrange(M) for _ in range(8 * ln)]
            C, truth = L.encode_rule(P, K, pred)
            WK = [rng.randrange(M) for _ in range(len(K))]
            for tag, Kx in (("correct", K), ("wrong", WK)):
                scored = sorted(((L.ioc(L.decode_rule(C, Kx, pr)), nm,
                                  L.lcs(L.decode_rule(C, Kx, pr), truth) /
                                  max(1, len(truth)))
                                 for nm, pr in R), reverse=True)
                rank = [x[1] for x in scored].index(rname) + 1
                hit = [x for x in scored if x[1] == rname][0]
                print(f"  plant {rname:8s} |C|={len(C):5d} {tag:8s} best {scored[0][0]:.4f} "
                      f"({scored[0][1]}), true rule rank {rank}, IoC {hit[0]:.4f} "
                      f"recovery {hit[2]:.3f}", flush=True)
        return

    pages = L.lc.pages_unsolved()
    C = [x for pg in pages for x in pg][:ln]
    need = len(C) + 8 * len(C)
    results = []
    for name, Kfull in keystreams36(2 * need):
        K = Kfull[:need]
        best = max(((L.ioc(L.decode_rule(C, K, pr)), rn) for rn, pr in R))
        results.append((best[0], name, best[1]))
    results.sort(reverse=True)
    for v, name, rn in results[:6]:
        print(f"  key {name:16s} best IoC {v:.4f} via {rn}", flush=True)
    nnull = int(argv[3]) if len(argv) > 3 else 40
    # The null must come from the SAME population as the arm.  A random key spreads the
    # stream over 36 symbols (1/36 = 0.0278), while a constant shift preserves LP2's own
    # distribution over 29 used symbols (0.0345).  Comparing a shift arm to a random-key
    # null manufactures a hit; the null for each family is therefore random ROTATIONS of
    # that same family, plus random keys.
    null = []
    for _ in range(nnull):
        K = [rng.randrange(M) for _ in range(need)]
        null.append(max(L.ioc(L.decode_rule(C, K, pr)) for _, pr in R))
    for _, Kfull in keystreams36(2 * need):
        for _ in range(6):
            off = rng.randrange(1, max(2, len(Kfull) - len(C) - 1))
            Kr = Kfull[off:off + need]
            if len(Kr) < need:
                continue
            null.append(max(L.ioc(L.decode_rule(C, Kr, pr)) for _, pr in R))
    null.sort()
    print(f"  matched null ({len(null)} draws: random keys + rotations of each family, "
          f"x {len(R)} rules): max {null[-1]:.4f} p95 {null[int(0.95 * (len(null) - 1))]:.4f} "
          f"median {null[len(null)//2]:.4f}", flush=True)
    top = results[0]
    print(f"  VERDICT best {top[1]:16s} {top[0]:.4f} vs null max {null[-1]:.4f} -> "
          f"{'HIT' if top[0] > null[-1] else 'null'}", flush=True)


if __name__ == "__main__":
    main()
