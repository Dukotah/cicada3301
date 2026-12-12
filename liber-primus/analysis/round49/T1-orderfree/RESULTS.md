# R49-T1 RESULTS — an order-free, alphabet-free recognizer, and what it sees

_2026-12-11. PREREG.md (+ Addendum A, with its disclosures). Machine records: `aim.json`, `sweep_*.json`,
`confirm_*.json`, `bash_selftest.json`, `php_selftest.json`, `php_php_scale_s-1.json`, `short_page_null.json`._

## 1. The instrument and the blind spot it closes

Every standing screen and decoder reads ORDER: pf_v4 (24-rune ordered-trigram head screen), beam_v3 (LM-driven skip
choice), panel-R36 (ordered trigrams). This lane decodes a candidate keystream with the output-side key-skip relation,
taking a skip only where the cipher makes it **self-consistent** (a skip of key k_j at position i requires
c_(i−1) − s·k_j = c_i − s·k_(j+1), so the decode is deterministic except at ~1/29 of positions, where a small beam
keeps both branches), and scores the decode with **IoC·29** alone.

- IoC is invariant under any permutation of the plaintext (**transposition**) and any fixed relabelling of the
  plaintext alphabet (**atbash, a shift, a monoalphabetic layer**), and is high for every natural language.
- **Power (`aim.json`):** plants at random φ(p) offsets, random sign, key-skip filter, 10 per register × length:
  median IoC 1.66-2.47 (L=120) and 1.66-2.33 (L=240) in all 12 registers, ordered and transposed alike. Wrong-key
  null on the real LP2 heads: L=240 mean 1.011, sd 0.033. Separation ≈ 20 sd.
- **The blind spot, measured honestly:** on the TRUE transposed plaintext the panel's z falls from 19-40 to 7-12 at
  L=120 (below the bar of record, 9.63-10.46, in most registers) and 10-17 at L=240. So the standing pipeline is blind
  to transposition at its 24-rune screen and largely at L=120, **not** at L=240 panel adjudication.
- **Interrupters:** an F-interrupter branch (`decode_ioc_v`, the DIVINITY/FIRFUMFERENFE convention) recovers 8/8
  interrupter plants (1.65-2.05) that the plain decoder loses in places (down to 1.01).
- **Known limit:** decoders follow ≤ 2 consecutive rejections (≈ 0.5 % of 120-rune windows have a run of 3; one PHP
  plant hit it). `decode_fast` (PHP lane) follows ≤ 4.

## 2. Results

Stage 1 decodes at L=120 from every page, section and paragraph start with ≥ 480 runes left (61 starts), both signs.
Stage 2 re-decodes each family's top 40 at L=480; **flag at IoC·29 ≥ 1.30** (fixed in the PREREG).

| lane | key space | decodes | stage-1 max (L=120) | stage-2 best (L=480) | flags |
|---|---|---|---|---|---|
| null | 17 uniform random keystreams × 25,000 offsets | 51,850,000 | 1.478-1.612 per family | 1.144 | — |
| T1a numeric, keyskip1 | 17 streams (primes, **φ(p) = AN END's family**, φ(n), naturals, Fibonacci, Lucas, prime gaps, squares, triangular, prime-indexed primes, GP prime cycle, p//2, reversed φ(p), digits of π, e, √2, φ) × offsets 0-24,999 | 51,850,000 | 1.596 | 1.111 | 0 |
| T1a numeric, + F-interrupters | same | 51,850,000 | 1.791 | 1.210 | 0 |
| T1a numeric, keyskip2 | 8 of 17 streams (the run was stopped by the memory reaper; see §4) | 24,400,000 | 1.564 | not run | — |
| T1a keywords | 72 Cicada keywords as periodic keys, every phase | 77,836 | 1.478 | 1.104 | 0 |
| T1a keywords, + F-interrupters | same | 77,836 | 1.552 | 1.160 | 0 |
| T1d hash phrases | 14,096 phrase forms (every 1-6-word span of the solved English, the 4,092-line R29 key list, the AN END SHA-512) × {md5, sha1, sha256, sha512} × {chain, ctr} × {mod, scale, nibble}, offset 0 | 37,890,048 | 1.482-1.621 per cell | 1.128 | 0 |
| T1e PHP mt_rand (legacy twist, mt_rand(0,28)), sign −1 | **full 2^32 seeds**, offset 0 | in progress (see `php_php_scale_s-1.json`) | screen ≥ 1.40 → L=240 | best L=240 so far below 1.30 | 0 so far |

- The stage-2 null (1.144) sits above every real family's stage-2 best: nothing real stands out.
- The T1d stage 2 first ran with start 12,880 included (page 54 has only 76 runes left there, so it is not a 480-rune
  test): 130 rows from it reached 1.68. The identical number of random keys on that page reaches 1.74
  (`short_page_null.json`). Disclosed in Addendum A; not a signal.

## 3. What this adds to the ledger

For the first time the numeric families (incl. AN END's φ(p)) are covered at **every offset up to 25,000 at every
page/section/paragraph start**, not offsets 0-60 at section starts (R48-C11); every family here is covered against
**transposed plaintext, a monoalphabetic layer and F-interrupters**, which no standing negative represents; the
hashed-phrase set is ~5× larger than B-04/R40-B3; and PHP mt_rand goes from ~1 % of 2^32 toward the full space.

## 4. Not run / not covered

- **Stopped by the session's memory reaper (2026-12-11), not restarted on the session's own initiative:** numeric
  keyskip2 (9 of 17 streams unrun), numeric keyskip2 + interrupters, keywords keyskip2 (both), the interrupter-variant
  null, the **bash 4.2 orbit under this recognizer** (code and selftest ready: `bash_of.py`, `bash_selftest.json`),
  and **every library text as a running key at every offset** (`run_texts.py`, ready). Re-run with
  `bash pipeline.sh` (needs ~6 h on 12 cores and ~1.5 GB free RAM).
- PHP: the canonical twist, the `mod` reduction, sign +1 (until run), offsets ≠ 0.
- Keys whose plaintext is not a natural language (IoC ≈ 1), e.g. a second encryption layer with a long key.
- Starts other than page/section/paragraph starts (line starts, arbitrary positions) for the numeric families.
