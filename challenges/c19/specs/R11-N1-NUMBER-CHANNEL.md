# R11-N1-NUMBER-CHANNEL: cumulative-gematria feedback autokey

Ledger row `R11-N1-NUMBER-CHANNEL` (status `measured`, Round 11, lens N1). Read `_COMMON.md` first.

## Claim being checked

The unsolved stream is enciphered by a self-keying cipher whose key at position `i` is a function `f` of the
running sum of the **prime values** of the runes seen so far. 48 configurations were decrypted and scored; none
read as English. This target checks that the decrypts (and so the scores) are what the spec below says.

## Input

The unsolved stream (pages 0-54). Per-page ("reset") variants use the 55 pages separately.

## Key

```
{"mode": "continuous" | "reset", "source": "pt" | "ct",
 "f": "mod29" | "totient" | "digitsum", "sign": 1 | -1, "dir": "fwd" | "rev"}
```

All 2 x 2 x 3 x 2 x 2 = 48 combinations are valid.

## Definitions

* `P[x]` = the prime value of rune index `x` (table in `_COMMON.md`; `P[0] = 2`, `P[28] = 109`).
* `run` is a non-negative integer, 0 at the start of each decrypt unit (see `mode`). It is **not** reduced mod 29.
* The key function applied to `run` gives a key value in 0-28:
  * `mod29`: `run mod 29`.
  * `totient`: `(run - 1) mod 29` if `run > 0`, else `0`. (The name is historical: it is not a totient. It is
    exactly this expression.)
  * `digitsum`: repeat `run <- sum of the decimal digits of run` while `run >= 10`; the result `mod 29`
    (it is already below 10, so this is the result itself). `digitsum(0) = 0`.

## Decrypt of one unit `u` (a list of runes, already in the direction the key asks for)

```
run = 0
for each rune c in u, in order:
    k = f(run)
    p = (c - sign * k) mod 29
    emit p
    run = run + P[p]    if source == "pt"      (the recovered plaintext rune feeds the sum)
    run = run + P[c]    if source == "ct"      (the ciphertext rune feeds the sum)
```

## Units, direction and output

* `mode = "continuous"`: one unit, the whole unsolved stream. `dir = "rev"` reverses the stream first (last rune
  first); the unit is then decrypted front to back.
* `mode = "reset"`: one unit per page 0..54. `dir = "rev"` reverses **each page** first; pages stay in page order.
  `run` restarts at 0 for each page.
* `plain_idx` is the concatenation of the unit decrypts, in unit order, **in the orientation they were
  decrypted** (a reversed stream is not reversed back). Length is 12,956.
* `score` is the `_COMMON.md` score of `plain_idx` as one string.

## Notes for the implementer

* `sign = -1` means `p = c + k`.
* In `source = "pt"`, the key for rune `i` depends on the decrypted values of runes `0..i-1`, so the decrypt
  must be done left to right.
