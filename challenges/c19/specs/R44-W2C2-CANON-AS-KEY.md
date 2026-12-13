# R44-W2C2-CANON-AS-KEY: the whole canon as a running key over one unsolved page

Ledger row `R44-W2C2-CANON-AS-KEY` (status `negative`, Round 44 lane W2-C2). Read `_COMMON.md` first.

## Claim being checked

The full 13,136-rune canon (forward only), read from any starting offset, is a mod-29 running key over each
unsolved page. The lane scanned every offset and adjudicated each decode. This target checks the decrypt for one
cell.

## Input

`ciphertext[0..56]`. `canon` = all 57 pages concatenated (13,136 runes). `C_j = ciphertext[j]`, `0 <= j <= 54`.

## Key

```
{"ct_page": j, "rel": "sub" | "add" | "negadd", "shift": 0 | 1 | 28, "off": o}
```

`0 <= o <= 13136 - len(C_j)`. (The window always has the full page length, `L = len(C_j)`.)

## Transform

```
c_t = C_j[t],  k_t = canon[o + t],   t = 0 .. L-1
(e_j, e_i) = (1, -1) for "sub", (1, 1) for "add", (-1, -1) for "negadd"
plain_t = (e_j * c_t + e_i * k_t + shift) mod 29
```

`plain_idx` has length `L = len(C_j)`. `score` is the `_COMMON.md` score.
