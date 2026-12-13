# R44-W2C6-P49-CLASSICAL: affine + Vigenere on page 49

Ledger row `R44-W2C6-P49-CLASSICAL` (status `negative`, Round 44 lane W2-C6). Read `_COMMON.md` first.

## Claim being checked

Page 49 (66 runes, the shortest unsolved page) is enciphered by a classical cipher: an optional reversal, an
optional negation (`a = -1`), and a periodic additive key of period `k`. The lane exhausted `k <= 3` (and
beamed `k = 4..8`) and adjudicated every decode. This target checks the decrypt transform for the exhaustive
part, `k = 1, 2, 3`.

## Input

Page 49 of the canon: `ciphertext[49]`, 66 runes `c_0 .. c_65`.

## Key

```
{"dir": "fwd" | "rev", "a": 1 | 28, "s": [s_0, ..., s_(k-1)]}      k = len(s) in {1, 2, 3}, each s_j in 0..28
```

## Transform

```
w = c                      if dir == "fwd"
w = c reversed             if dir == "rev"     (w_0 = c_65, ..., w_65 = c_0)
plain_i = (a * w_i + s_(i mod k)) mod 29          i = 0 .. 65
```

`a = 28` is multiplication by -1 (reflect). `plain_idx` has length 66, in the orientation of `w` (a
reversed page is **not** reversed back). `score` is the `_COMMON.md` score.

## Notes for the implementer

* `s` is **added** to `a * w`. (To decrypt a Vigenere text whose key is `K`, the `s` that undoes it is `-K`.)
