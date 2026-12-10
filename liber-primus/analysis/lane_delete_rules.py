"""Structured deletion rules: V-DELETE with ZERO decoder freedom.

Lane 23's free drift search failed its own pre-registered criterion (correct 0.0565 vs wrong
0.0508 at 647 visible runes, and the gap does not grow with length): the freedom to choose
4 deletions per position manufactures English-like coincidences under any key.  That is `void`
-- it says nothing about LP2.

So drop the freedom instead of modelling it.  If the author deleted runes, the deletion was
almost certainly a *function* of the stream, not an iid coin: a rule like "skip the key symbol
when it is divisible by 5" or "every 5th position".  Under such a rule the plaintext is
determined by the key alone, there is nothing to search, and the null is clean: a wrong key
gives uniform text, IoC 1/29 = 0.0345, with no selection effect.

Decoder: walk the printed stream; before each printed rune, consume key symbols while the rule
fires at the current key index (each consumed symbol is a deleted rune whose plaintext is
lost); then p = c - k[j].

Coverage: this tests *structured* deletion rules.  It does NOT test iid random deletion -- the
free-drift experiment above is the measurement of why that one is not identifiable here.

Usage: py -3 lane_delete_rules.py plants [n]     # control: rule-based deleter must be recovered
       py -3 lane_delete_rules.py lp2    [n]     # LP2 under ladder keys vs random-key null
"""
import importlib.util
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_continuous2 as lc  # noqa: E402

N = 29


def rules():
    """(name, predicate(j, k_j, i)) -- fire means: this key symbol belongs to a deleted rune."""
    out = [("keep-all", lambda j, k, i: False)]
    for m in (2, 3, 4, 5, 6, 7):
        for r in range(m):
            out.append((f"j%{m}=={r}", (lambda m, r: lambda j, k, i: j % m == r)(m, r)))
            out.append((f"k%{m}=={r}", (lambda m, r: lambda j, k, i: k % m == r)(m, r)))
            out.append((f"(j+k)%{m}=={r}", (lambda m, r: lambda j, k, i: (j + k) % m == r)(m, r)))
    for t in (2, 3, 4, 5):
        out.append((f"k<{t}", (lambda t: lambda j, k, i: k < t)(t)))
    return out


def decode_rule(C, K, pred):
    """Exact inverse of encode_rule.  Rule depends only on (key pointer, key symbol)."""
    out, j = [], 0
    for c in C:
        guard = 0
        while j < len(K) and pred(j, K[j], 0):
            j += 1                      # a deleted rune: its key symbol and its plaintext are gone
            guard += 1
            if guard > 16:
                break
        if j >= len(K):
            break
        out.append((c - K[j]) % N)
        j += 1
    return out


def encode_rule(P, K, pred):
    """Model under test: additive cipher over a key stream, runes dropped by the rule.

    The rule fires on the key pointer, so decoder and encoder are exact inverses and the
    decoder has no freedom at all.  This is a simplification of upstream's V-DELETE (which
    also runs a strict filter); it is stated as such rather than dressed up as the original.
    """
    out, truth, j = [], [], 0
    for p in P:
        guard = 0
        while j < len(K) and pred(j, K[j], 0):
            j += 1
            guard += 1
            if guard > 16:
                break
        if j >= len(K):
            break
        out.append((p + K[j]) % N)
        truth.append(p)
        j += 1
    return out, truth


def keystreams(need):
    """Key families.  lane_continuous2 only ships two ladders, so the rest live here."""
    from fastprime import primes
    P = primes(need + 16)
    out = []
    out.append(("totient_prime", [(p - 1) % N for p in P]))
    out.append(("prime", [p % N for p in P]))
    out.append(("index", [i % N for i in range(need)]))
    out.append(("fib", [(lambda a: a)(0)]))          # placeholder replaced below
    out.pop()
    fib = [1, 1]
    while len(fib) < need:
        fib.append((fib[-1] + fib[-2]) % N)
    out.append(("fib", fib))
    out.append(("squares", [(i * i) % N for i in range(need)]))
    out.append(("cubes", [(i * i * i) % N for i in range(need)]))
    cum, acc = [], 0
    for i in range(need):
        acc = (acc + i) % N
        cum.append(acc)
    out.append(("triangular", cum))
    out.append(("prime_sq", [(p * p) % N for p in P]))
    out.append(("prime_cum", []))
    cum, acc = [], 0
    for p in P[:need]:
        acc = (acc + p) % N
        cum.append(acc)
    out[-1] = ("prime_cum", cum)
    out.append(("prime_atbash", [(N - 1 - p) % N for p in P]))
    for c in range(N):
        out.append((f"shift{c}", [c] * need))
    return [(n, k[:need]) for n, k in out if len(k) >= need]


def ioc(seq):
    from collections import Counter
    n = len(seq)
    if n < 2:
        return 0.0
    c = Counter(seq)
    return sum(v * (v - 1) for v in c.values()) / (n * (n - 1))


def lcs(a, b):
    prev = [0] * (len(b) + 1)
    for x in a:
        cur = [0]
        for j, y in enumerate(b):
            cur.append(prev[j] + 1 if x == y else max(prev[j + 1], cur[j]))
        prev = cur
    return prev[-1]


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "plants"
    argv = list(sys.argv)
    ln = int(argv[2]) if len(argv) > 2 else 1200
    rng = random.Random(20261214)
    stream = lc.english_stream(60000)
    R = rules()
    print(f"{len(R)} rules", flush=True)

    if mode == "plants":
        # The control: pick a rule, plant with it, and require that SAME rule to stand out.
        for rname, pred in (("k%5==2", dict(R)["k%5==2"]), ("j%4==1", dict(R)["j%4==1"])):
            a = rng.randrange(0, len(stream) - ln)
            P = stream[a:a + ln]
            K = [rng.randrange(N) for _ in range(8 * ln)]
            C, truth = encode_rule(P, K, pred)
            WK = [rng.randrange(N) for _ in range(len(K))]
            for tag, Kx in (("correct", K), ("wrong", WK)):
                best = []
                for name, pr in R:
                    out = decode_rule(C, Kx, pr)
                    best.append((ioc(out), name, lcs(out, truth) / max(len(out), len(truth), 1)))
                best.sort(reverse=True)
                top = best[0]
                hit = [b for b in best if b[1] == rname]
                rank = [b[1] for b in best].index(rname) + 1
                print(f"  plant rule {rname:8s} |C|={len(C):5d} {tag:8s} "
                      f"best {top[0]:.4f} ({top[1]}), true rule rank {rank} "
                      f"IoC {hit[0][0]:.4f} recovery {hit[0][2]:.3f}", flush=True)
        return

    # LP2: every rule x every key family, plus a random-key null of the same size
    pages = lc.pages_unsolved()
    C = [x for pg in pages for x in pg][:ln]
    need = len(C) + 8 * len(C)
    results = []
    for name, K in keystreams(need):
        best = max(((ioc(decode_rule(C, K, pr)), rn) for rn, pr in R))
        results.append((best[0], name, best[1]))
        print(f"  key {name:16s} best IoC {best[0]:.4f} via {best[1]}", flush=True)
    null = []
    for t in range(int(argv[4]) if len(argv) > 4 else 60):
        K = [rng.randrange(N) for _ in range(8 * len(C) + 64)]
        best = max(((ioc(decode_rule(C, K, pr)), rn) for rn, pr in R))
        null.append(best[0])
    null.sort()
    print(f"  random-key null ({len(null)} keys x {len(R)} rules): max {null[-1]:.4f} "
          f"p95 {null[int(0.95*len(null))]:.4f} median {null[len(null)//2]:.4f} "
          f"uniform {1/N:.4f}", flush=True)
    for v, label, rn in results:
        print(f"  VERDICT {label:22s} {v:.4f} vs null max {null[-1]:.4f} -> "
              f"{'HIT' if v > null[-1] else 'null'}", flush=True)


if __name__ == "__main__":
    main()
