# Lane #26, family 1, V-SILENT half — RESULTS: R26-C + R37-U1 key sets under V-SILENT: negative at power 0.95–1.00 in 11 registers

The pre-registration is `PREREG.md`, sha256 `040730d3…979139`, stamped 2026-12-01T10:08Z, before any LP2 decode under
V-SILENT. Deviations are in `DEVIATION.md`:
- **D1:** a dead-beam scoring fix in the decoder. The first attempt was voided and rerun from scratch.
- **D2:** a resume option, bookkeeping only.

The V-DELETE half is `../lane26-family1/`.

## What ran (`lane1_vsilent.py`)

- **Keys:** the same 2,470 keystreams as the V-DELETE half (R26-C 2,137, R37-C1-U1 333), in their mod-36 forms.
  Generators draw mod 36 (`random()*36`, `getrandbits(6)` mod or reject, Perl `int(rand(36))`); primes and totients
  are reduced mod 36; SHA/PBKDF2 bytes are reduced mod 36. Direct clue runes are unchanged.
- **Variants:** × sign ± × offset 0..7 × Atbash × 11 registers, on LP2's first 240 runes, plus the same on 5 surrogate
  streams (seeds 7201–7205): 5.2 M screens in all.
- **Decoder:** `c11_rev2_scored.py` (rev2), V-SILENT. Fixed per D1: a beam that dies scores −99 per rune.
- **LMs:** spaced 4-grams (29 runes + word space) per register, trained on the first 70 % of the held-out half. Plants
  come from the last 30 %.
  - 7 of 11 registers are rune-identical to the V-DELETE half's.
  - The 4 English registers use the PREREG's fallback source (`analysis/bookcipher/books` copies of KJV and
    Mabinogion), because Gutenberg refused the pinned fetch (503) on both nights.
- **Run time:** 8.5 h on 24 workers (2026-12-02, 01:23–09:52).

## Gates and result

| register | gate (median recovery, 10 plants) | null bar (max of 5) | real max | power (20 plants) | verdict |
|---|---|---|---|---|---|
| EN_MODERN | 0.99 | −5.239 | −5.304 | 1.00 | negative |
| EN_KJV | 0.99 | −5.763 | −5.917 | 1.00 | negative |
| LATIN | 1.00 | −5.398 | −5.438 | 1.00 | negative |
| OE | 0.98 | −4.835 | −4.917 | 1.00 | negative |
| DE | 1.00 | −5.358 | −5.391 | 1.00 | negative |
| CY | 0.98 | −4.864 | −4.882 | 1.00 | negative |
| EN_HALFVOWEL | 0.97 | −4.635 | −4.755 | 0.95 | negative |
| EN_NOVOWEL | 0.98 | −5.462 | −5.791 | 1.00 | negative |
| GREEK | 0.99 | −5.765 | −5.833 | 0.95 | negative |
| HEBREW | 0.99 | −5.304 | −5.473 | 1.00 | negative |
| NORSE | 0.99 | −5.300 | −5.346 | 1.00 | negative |

- **No candidates:** in every register the real maximum is below the null bar.
- **Every register clears the power floor of 0.5**, so every negative counts as informative. Planted screens score
  about −2 per rune; the null bars sit at −4.6 to −5.8.
- **Stage 2** (beam 320, 240 runes) ran on 6 real screens in OE, CY and EN_HALFVOWEL. All are gibberish, at −4.55 to
  −4.96 against planted 5th percentiles of −2.38 to −2.93. Example: `NGGASOEUPFAETHEPOASEOUTRNMEPAWGOYRISU…` (OE,
  gen_prime_totient 293).
- **Stage-2 coverage shortfall (both halves):** the PREREG says "top 2 real screens per register". The code took the
  top 2 per register from each keystream's top 3 across all registers. Registers that never score high therefore got
  no stage 2: 3 of 11 here, and 5 of 11 in the V-DELETE half. This does not affect the verdicts, since no real screen
  reached any null bar. **Top-up (2026-12-02, `../stage2_topup.py`, exact):** stage 2 on the top 2 real screens in all 11 registers. Every rescreened best equals the saved one, and the original 6 decodes reproduce. All 22 are gibberish, at −4.55 to −5.71, below each register's planted 5th percentile (−2.04 to −2.93). Output: `out/stage2_topup.json`, `out/stage2_topup.log`.

## Verdict

**Negative.** The R26-C and R37-C1-U1 key sets, in their mod-36 forms, do not decrypt LP2's opening under V-SILENT. That
holds in all 11 registers, with coverage × power 0.95–1.00 per register, at sign ±, offsets 0..7 and Atbash on/off.

With the V-DELETE half (power 0.70–1.00), family 1 is negative under both C11 constructions that admit a
single-layer decode.

## Not covered

- V-TWOLAYER (C13).
- Offsets above 7; windows other than LP2's start.
- Key sets outside R26-C and R37-U1.
- LP1_REAL as a register.
- The pinned Gutenberg bytes for the 4 English registers (fallback used; see above).
