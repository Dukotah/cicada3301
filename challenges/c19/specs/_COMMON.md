# C19 specs: shared definitions (read this first)

Every row spec in this folder uses these definitions. You do not need to read any of this repo's code.
If a spec and our code disagree, that is a finding: say so.

## Alphabet (Gematria Primus)

29 runes, index 0-28. Each has a transliteration token and a prime value (the prime is the (index+1)-th prime).

| idx | rune | token | prime |
|---|---|---|---|
| 0 | ᚠ | F | 2 |
| 1 | ᚢ | U | 3 |
| 2 | ᚦ | TH | 5 |
| 3 | ᚩ | O | 7 |
| 4 | ᚱ | R | 11 |
| 5 | ᚳ | C | 13 |
| 6 | ᚷ | G | 17 |
| 7 | ᚹ | W | 19 |
| 8 | ᚻ | H | 23 |
| 9 | ᚾ | N | 29 |
| 10 | ᛁ | I | 31 |
| 11 | ᛄ | J | 37 |
| 12 | ᛇ | EO | 41 |
| 13 | ᛈ | P | 43 |
| 14 | ᛉ | X | 47 |
| 15 | ᛋ | S | 53 |
| 16 | ᛏ | T | 59 |
| 17 | ᛒ | B | 61 |
| 18 | ᛖ | E | 67 |
| 19 | ᛗ | M | 71 |
| 20 | ᛚ | L | 73 |
| 21 | ᛝ | NG | 79 |
| 22 | ᛟ | OE | 83 |
| 23 | ᛞ | D | 89 |
| 24 | ᚪ | A | 97 |
| 25 | ᚫ | AE | 101 |
| 26 | ᚣ | Y | 103 |
| 27 | ᛡ | IA | 107 |
| 28 | ᛠ | EA | 109 |

All arithmetic on rune indices is **mod 29**, with the mathematical (non-negative) remainder
(`-3 mod 29 = 26`).

## The ciphertext you are given

`ciphertext` is a list of 57 lists of ints (rune indices 0-28): the **pages** of
`liber-primus/data/krisyotam_runes.txt`. Split the file on the character `%`, drop pieces that contain no
runes, and keep, per piece, the runes in order (ignore every non-rune character). Pages 0-54 are the unsolved
ciphertext (12,956 runes in all); pages 55 and 56 are solved. You may rebuild it from the file; the checker
passes it so that you do not have to, and the two are identical.

"The unsolved stream" below means pages 0-54 concatenated in order. "The canon" means all 57 pages
concatenated (13,136 runes).

## The score (every row)

`score(plain)` is the mean quadgram log-probability of the plaintext's transliteration:

1. Join the tokens of the rune indices in `plain` into one string (`[0, 3, 9]` -> `"FON"`).
2. Quadgram table: `liber-primus/data/english_quadgrams.txt`, one `QUAD COUNT` per line (QUAD is four A-Z
   letters). `T` = the sum of all counts. `lp(q) = log10(count(q)) - log10(T)`. A quadgram not in the table
   gets the floor `log10(0.01) - log10(T)`.
3. Over the string `s` (length `m`), sum `lp` of every window `s[i:i+4]`, `i = 0 .. m-4`, and divide by
   `m - 3` (the number of windows). If `m - 3 <= 0` the score is `-999.0`.

Base-10 logs throughout. English reads about -2.2 to -4.5; noise about -4.5 to -7.5.

## What you return

`run(row_id, keys, ciphertext)` returns a list with one entry per key, in order, each entry
`{"plain_idx": [ints 0-28], "score": float}`: the decrypt the row's spec asks for, and its score as defined
above. Raise `NotImplementedError` for a `row_id` you did not implement; the checker then skips that target.

The checker compares `plain_idx` **exactly** (same length, same values) and `score` to within
**1e-6 absolute**.

Keys arrive as JSON objects (dicts); the field names are given in each spec.
