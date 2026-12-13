# R44-W2C2-PAGE-PAIRS: one unsolved page as a running key over another

Ledger row `R44-W2C2-PAGE-PAIRS` (status `negative`, Round 44 lane W2-C2). Read `_COMMON.md` first.

## Claim being checked

For all ordered pairs of unsolved pages `(i, j)`, `i != j`, page `i` (forward or reversed) is a mod-29 running
key over page `j`. The lane scanned every pair, direction, relation, shift and key offset and adjudicated each
decode. This target checks the decrypt for one cell.

## Input

`ciphertext[0..54]` (the unsolved pages). `C_j = ciphertext[j]`; `K_i = ciphertext[i]`.

## Key

```
{"key_page": i, "ct_page": j, "dir": "fwd" | "rev", "rel": "sub" | "add" | "negadd",
 "shift": 0 | 1 | 28, "off": o}
```

`i != j`, `0 <= i, j <= 54`. `o >= 0` and the usable window `L = min(len(C_j), len(K_i) - o)` satisfies
`L >= 60` (the checker only sends such keys).

## Transform

```
K = K_i                 if dir == "fwd"
K = K_i reversed        if dir == "rev"
window:  c_t = C_j[t],  k_t = K[o + t],   t = 0 .. L-1
(e_j, e_i) = (1, -1) for "sub", (1, 1) for "add", (-1, -1) for "negadd"
plain_t = (e_j * c_t + e_i * k_t + shift) mod 29
```

`plain_idx` has length `L`. `score` is the `_COMMON.md` score.
