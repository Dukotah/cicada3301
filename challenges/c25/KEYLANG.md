# KEYLANG v1 — the C25 key language *(frozen 2026-12-14)*

A KEYLANG program is a short arithmetic recipe for a keystream, plus the three choices that say how the keystream
was used. C25 prices every program in bits (`L(f)`) and credits it by how many bits it **saves** on a ciphertext
net of its own length (CHALLENGES.md §C25). The interpreter is `challenges/c25/keylang.py`; this file is its
reference. If the two disagree, the code is the language and this file has a bug: open an issue.

## A program

```
<construction> <sign> <offset> : <expression in n>
```

```
keyskip - 1234 : phi(prime(n))
V-DELETE + 0 : prime(n) xor (n*7)
V-SILENT - 40 : S(gem(n)) + 5
```

| field | values | meaning |
|---|---|---|
| construction | `keyskip`, `V-DELETE`, `V-SILENT` | how the key met the doublet filter (below) |
| sign | `+` or `-` | decoding relation `p = (c + sign*k) mod M` (repo convention, `lp.ciphers`); `-` means `c = p + k` |
| offset | integer 0 … 2^20 | the key starts at `e(offset)` |
| expression | ≤ 16 nodes | `e(n)`, the key sequence |

The keystream is `k[j] = e(offset + j) mod M` for `j = 0, 1, 2, ...`, with `M = 29` for keyskip and V-DELETE and
`M = 36` for V-SILENT. A program file holds one program; `#` starts a comment.

### Constructions (`challenges/c25/encipher.py` is the reference)

- **keyskip** (mod 29). The repo's pinned filter. If the cipher rune would repeat the previous printed rune, the
  key symbol is skipped with probability `supp = 0.8074` (`EXACT_SUPP`) and the next one is tried with the
  same plaintext rune.
- **V-DELETE** (mod 29). Strict filter (a repeat always skips the key symbol), then each cipher rune is deleted
  with probability 0.187. A deleted rune takes its plaintext rune and its key symbol with it.
- **V-SILENT** (mod 36). The plaintext has 30 symbols (29 runes + a word space, symbol 29). Strict filter over
  all 36 cipher symbols; cipher symbols 29-35 are not printed.

These are exactly C11's three constructions (`challenges/c11_alt_constructions.py`), and Round 48 / M1 proved
that all of them print the same ciphertext law under a random key, which is what makes one null serve all three.

## Expressions

| node | meaning | bits |
|---|---|---|
| `n` | the key position | 2 |
| integer literal `v` (v ≥ 0) | constant | 3 + gamma(v+1) |
| `a + b` · `a * b` | | 4 |
| `a - b` · `a // b` · `a % b` · `a xor b` | floor division / modulo as in Python; `xor` on Python ints | 5 |
| `prime(i)` | the i-th prime, **0-indexed**: prime(0) = 2, prime(1) = 3 | 4 |
| `phi(x)` | Euler totient; phi(0) = 0 | 4 |
| `sigma(x)` | sum of divisors; sigma(0) = 0 | 5 |
| `pi(x)` | number of primes ≤ x (0 for x < 2) | 5 |
| `fib(i)` | Fibonacci, fib(0) = 0, fib(1) = 1 | 5 |
| `gem(x)` | Gematria Primus prime of rune `x mod 29` (2, 3, 5, … 109) | 5 |
| `S(e)` | cumulative sum: S(e)(n) = e(0) + … + e(n) | 5 |
| `digitsum(x)` · `popcount(x)` | decimal digit sum / binary 1-bits of \|x\| | 6 |
| `at(e, a*n+b)` | re-indexing: e(a*n + b), literals a, b ≥ 0 (forms `b`, `n`, `a*n`, `n+b`, `a*n+b`) | 6 + gamma(a+1) + gamma(b+1) |
| `interleave(e1, e2)` | e1(n/2) at even n, e2((n-1)/2) at odd n | 6 |

Precedence: `* // %` bind tighter than `+ -`, which bind tighter than `xor`; all left-associative; parentheses
are free. `gamma(m)` is the Elias-gamma length `2*floor(log2 m) + 1`. A literal and an `at` count as one node
each (the `a`, `b` of `at` are not nodes).

### The program code, and why it is a code

`L(f)` = header + expression:

- **header**: construction `0` / `10` / `11` (1 or 2 bits), sign 1 bit, offset gamma(offset + 1).
- **expression**: written in prefix (Polish) order, each node as its type codeword (lengths in the table; they
  satisfy Kraft with sum 0.96875, and `keylang.type_codewords()` gives one explicit prefix code), followed by
  its integers in Elias gamma.

Every node has a fixed arity and every codeword is prefix-free, so a prefix-order string is self-delimiting and
the set of all programs is a **prefix-free code**: `sum over all programs 2^-L(f) ≤ 1`. The 16-node cap and
invalid programs only remove codewords. This is the half of the Occam bound that the language owns.

```bash
python challenges/c25_shortest_key.py --cost "keyskip - 1234 : phi(prime(n))"    # 33 bits
python challenges/c25_shortest_key.py --cost "prime(phi(n+57)) % 29"            # bare expression: keyskip - 0 header assumed
```

Note that `% 29` at the top is redundant (the key is taken mod M anyway); it costs bits and buys nothing.

### Bounds (deterministic; exceeding any makes the program **invalid**, excess −∞)

- every intermediate value: |x| < 2^16384;
- `prime(i)`: 0 ≤ i < 1,000,000; `phi`, `sigma`, `pi`: argument ≤ 2^24 (`phi`, `sigma` also ≥ 0); `fib(i)`: 0 ≤ i ≤ 23,000;
- division or modulo by zero;
- any sequence prefix longer than 2^21 (from `at` re-indexing), offset > 2^20.

A program must evaluate at every key position the decoder may need: `ceil(1.6 n) + 64` positions for an
`n`-rune ciphertext (21,594 for LP2). The checker evaluates exactly that prefix.

## Versioning

The bound in C25 holds for **this language as frozen**. An extension (a new function, a new construction, a
looser node cap) changes the code, so it gets a new version number and its own prices, and the LP2 board quotes
the excess per version. Propose extensions as issues.
