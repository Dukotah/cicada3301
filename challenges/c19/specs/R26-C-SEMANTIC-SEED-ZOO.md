# R26-C-SEMANTIC-SEED-ZOO: the prime-family generators (generator layer only)

Ledger row `R26-C-SEMANTIC-SEED-ZOO` (status `negative`, Round 26 lane C; instrument corrected in c1be92b
after PR #39). Read `_COMMON.md` first.

## Scope

That lane keys the unsolved stream with a zoo of seeded generators. Three of them are the *prime family*
(they take an integer `seed` and use `start = f(seed)` as an index into a number-theoretic sequence). The
prime-sieve under them was replaced in c1be92b (trial division -> a sieve), so this target checks the
sequences themselves, with starts well beyond the 0..4999 the sweep used. The skip-aware decode and the
adjudicator in that lane are **not** part of this target: here the decrypt is the plain additive one below.

## Input

The first **240** runes of the unsolved stream: `c_0 .. c_239`.

## Key

```
{"gen": "prime" | "totient" | "prime_totient", "start": 0..19999, "sign": 1 | -1}
```

## Definitions

* `p_0, p_1, ... = 2, 3, 5, 7, 11, ...`: the consecutive primes (`p_0 = 2`).
* `phi(n)`: Euler's totient.
* The keystream `k_i`, `i = 0 .. 239`, is:

| gen | `k_i` |
|---|---|
| `prime` | `p_(start + i) mod 29` |
| `prime_totient` | `(p_(start + i) - 1) mod 29` |
| `totient` | `phi(start + 2 + i) mod 29` |

(For `totient` the sequence is `phi` of the consecutive integers `2 + start, 3 + start, ...`, so `start = 0`
begins at `phi(2)`. `phi(2) = 1`.)

## Decrypt

```
plain_i = (c_i + sign * k_i) mod 29        for i = 0 .. 239
```

`sign = -1` is the ordinary decrypt (`c - k`). `plain_idx` has length 240. `score` is the `_COMMON.md` score.

## Notes for the implementer

* `start` up to 19,999 means `p_(start + i)` goes to about the 20,239th prime (about 227,000).
