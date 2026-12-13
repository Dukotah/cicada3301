# R11-N5-NUMBER-CHANNEL: the totient-ladder keystreams

Ledger row `R11-N5-NUMBER-CHANNEL` (status `measured`, Round 11, lens N5). Read `_COMMON.md` first.

## Claim being checked

The solved pages are keyed by `phi(p_i) = p_i - 1` over consecutive primes. N5 tried the next rungs of
arithmetic-function keystreams (iterated totient, totients and Carmichael values of running sums, ...) on the
unsolved stream with an additive offset sweep. This target checks the keystreams and the decrypts they produce.

## Input

The **first 1,500 runes** of the unsolved stream (every keystream below is causal, so a prefix is
representative): `c_0 .. c_1499`.

## Key

```
{"gen": <one of the eight names below>, "sign": 1 | -1, "offset": 0..28}
```

## Definitions

* `p_0, p_1, p_2, ... = 2, 3, 5, 7, 11, ...`: the consecutive primes (`p_0 = 2`). Needed up to `p_1499`.
* `phi(n)`: Euler's totient (`phi(1) = 1`).
* `lambda(n)`: Carmichael's function (`lambda(1) = 1`; `lambda(2) = 1`; `lambda(4) = 2`; `lambda(2^k) = 2^(k-2)`
  for `k >= 3`; `lambda(q^k) = (q-1) q^(k-1)` for odd prime `q`; lcm over the prime powers of `n`).
* `P[x]`: prime value of rune index `x` (`_COMMON.md`).
* `S_i = p_0 + p_1 + ... + p_i`: running sum of consecutive primes, by **position**, inclusive.
* `R_i = P[c_0] + P[c_1] + ... + P[c_i]`: running sum of the ciphertext runes' prime values, inclusive.

## The eight keystreams `ks_i` (integers, not reduced mod 29)

| gen | `ks_i` |
|---|---|
| `phi_phi_prime` | `phi(phi(p_i))` |
| `lambda_prime` | `lambda(p_i)` (= `p_i - 1`) |
| `phi_runsum` | `phi(S_i)` |
| `phiphi_runsum` | `phi(phi(S_i))` |
| `lambda_runsum` | `lambda(S_i)` |
| `phi_primeindex` | `phi(i + 1)` |
| `phi_phi_prime_RI` | `phi(phi(P[c_i]))` |
| `phi_runsum_RI` | `phi(R_i)` |

## Decrypt

```
plain_i = (c_i + sign * (ks_i + offset)) mod 29        for i = 0 .. 1499
```

`sign = 1` means the key is **added** to the ciphertext. `plain_idx` has length 1,500. `score` is the
`_COMMON.md` score of `plain_idx`.

## Notes for the implementer

* `S_i` reaches about 10^7 at `i = 1499`; `phi` and `lambda` must be exact at that size.
* `phi_primeindex` uses the position `i + 1`, not the rune value.
