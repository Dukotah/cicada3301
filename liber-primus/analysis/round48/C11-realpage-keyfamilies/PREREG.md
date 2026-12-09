# PREREG: real-page key-family search under V-DELETE and V-SILENT, with a powered null

Written before any real or surrogate output of this search. This is the redo the maintainer asked for on
Dukotah/cicada3301#21:
> "Pre-register it, plant a positive control, build the null from the identical search on surrogates, and file it
> even if it comes back dead."

The exploratory runs it replaces are in `original-runs/`:
- `c11-realpage/`: real run before its PREREG, one surrogate, English-only, 60-rune screens;
- `hybrid-realpage/`: one surrogate.

They are reported as history only. Their numbers decide nothing here.

## Hypothesis

Under C11's V-DELETE or V-SILENT, one of the key jobs below, started at one of LP2's 8 section starts, decrypts that
section into one of 11 language registers.

## Keys: unchanged from the original search (2,202 jobs)

- **12 numeric streams × offsets 0–60, no wrap:** primes, φ(p), φ(n), naturals, Fibonacci, the digits of π, e, √2 and
  φ, prime gaps, squares, and Gematria-prime of prime.
- **The p49–51 panel, forward and reversed, × offsets 0–255, wrapped.** This is `inputs/panel256.pkl` (sha
  `a5f52c57…`), byte-identical to the repo's `payload_resolved.bin`.
- **958 Cicada-authored key streams at offset 0, wrapped.** This is `inputs/cicada_keys_raw_f.pkl` (sha `56751447…`),
  from `keys_raw.py` + `make_keys_f.py`, with the source commits in `inputs/README-original.md`.
- **Values:** reduced mod 29 (V-DELETE) or mod 36 (V-SILENT), as in the original. Sign ±.

## Cipher windows

- **Stream:** the repo's canonical unsolved stream (`_common.unsolved_stream()`, 12,956 runes).
- **Sections:** 8 starts at unsolved segments 0, 3, 8, 15 (+9), 23, 27, 33 (+91) and 40, which are stream positions
  0, 729, 1874, 3612, 5506, 6527, 8051 and 9640. The original used the iddqd master transcription with the same
  segment labels.
- **Window:** 240 runes from each start, Atbash on/off.

## Instrument: lane #26's

- **Decoder:** `c11_rev2_scored.py`, ORDER 4.
- **Screen:** beam 12, depth 2, top-k (3, 2). The statistic is log-likelihood per printed rune.
- **Stage 2:** beam 320, depth 3.
- **LMs:** 11 register 4-grams.
  - **V-DELETE:** `LP2-clues/lane26-family1/out/lms.npz`, trained on 70 % of `testhalves-r36`. Plants come from the
    other 30 %.
  - **V-SILENT:** spaced 4-grams from `LP2-clues/lane26-family1-vsilent/out/` (`lms.npz`, `plants_text.npz`), built
    under that lane's PREREG. If that lane had to use its Gutenberg fallback for the four English registers, this
    search inherits it and says so.

## Gates (plants only, before any real or surrogate screen)

- **Recovery:** per register, 10 plants of held-out text, encrypted with a random job from the key set above (random
  sign) by the C11 checker's own `_strict` (+ deletion 0.187, or mod 36 with silent drop). Each plant is decoded at
  stage 2 with the correct key. Median recovery must be ≥ 0.70, otherwise the register is excluded as unreadable.
- **Power:** 20 plants per register, screened with the correct key. Power = the fraction above that register's null
  bar.

## Null of the max

The identical search (same jobs, sections, sign and Atbash) on **5** surrogate LP2 streams: uniform runes under the
soft anti-repeat filter 0.813, seeds 7301–7305. Each register's bar is its maximum over all 5.

## Decision rule (lane #26's)

- A real screen above its register's bar is a **candidate**.
- A **hit** needs a stage-2 score at or above that register's planted 5th percentile **and** a human read as
  language. It is flagged for the oracle, never self-certified.
- Otherwise the result is negative, reported as coverage × power per register.
- **Power < 0.5:** that register's negative is *uninformative*.
- Stage 2 runs on the top 2 real screens per register whatever happens.

## Not covered

- The hybrid F-interrupter variants: LP2's F count bounds the interrupter rate at ρ ≤ 0.15–0.24, which is weak support.
- V-TWOLAYER (C13).
- Windows other than the 8 section starts.
- Numeric offsets above 60, and Cicada keys at offsets other than 0.
- LP1_REAL as a register.

**Cost (timed on 2 workers, 2026-12-01):** 0.066–0.070 s/screen single-core. At 24 workers this is about 7 h per
construction (lane #26 measured about 0.14 s/screen under full load).
