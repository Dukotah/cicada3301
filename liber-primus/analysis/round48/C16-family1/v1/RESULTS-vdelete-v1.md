# Lane #26, family 1 — RESULTS: R26-C + R37-U1 key sets under V-DELETE: negative at power 0.70–1.00 in 11 registers

The pre-registration is `PREREG.md`, sha256 `d5c78355…a79f2b`, stamped 2026-11-30T23:25Z, before any LP2 decode in
this lane. This is the lane claimed on Dukotah/cicada3301#26.

## What ran (`lane1.py`)

- **Keys:** 2,470 keystreams from the repos' own code. 2,137 come from R26-C (323 seeds × 7 generators; a few
  combinations produce no stream). 333 come from R37-C1-U1 (clue strings × direct / SHA-256-CTR / PBKDF2).
- **Variants:** × sign ± × offset 0..7 × Atbash × 11 registers. That is 869,440 screens on LP2's first 240 runes,
  plus the same on 5 surrogate streams (seeds 7201–7205): 5.2 M screens in all.
- **Decoder:** `c11_rev2_scored.py` (the rev2 beam that crossed C11), V-DELETE.
- **LMs:** an interpolated 4-gram per register, trained on the first 70 % of that register's `testhalves-r36` text.
  Plants come from the last 30 %. On held-out text each LM scores its own register far above the others: English
  text gives −1.96 under EN_MODERN against −5.58 under LATIN.
- **Run time:** 8.2 h on 24 workers.

## Gates and result

| register | gate (median recovery, 10 plants) | null bar (max of 5) | real max | power (20 plants) | verdict |
|---|---|---|---|---|---|
| EN_MODERN | 0.92 | −4.132 | −4.194 | 0.85 | negative |
| EN_KJV | 0.91 | −4.215 | −4.235 | 1.00 | negative |
| LATIN | 0.92 | −4.222 | −4.246 | 0.95 | negative |
| OE | 0.86 | −3.964 | −4.024 | 0.80 | negative |
| DE | 0.95 | −4.276 | −4.300 | 1.00 | negative |
| CY | 0.92 | −4.086 | −4.099 | 0.85 | negative |
| EN_HALFVOWEL | 0.86 | −3.935 | −3.988 | 0.70 | negative |
| EN_NOVOWEL | 0.89 | −4.210 | −4.329 | 0.85 | negative |
| GREEK | 0.95 | −4.333 | −4.372 | 1.00 | negative |
| HEBREW | 0.93 | −4.214 | −4.287 | 1.00 | negative |
| NORSE | 0.92 | −4.154 | −4.237 | 0.85 | negative |

- **No candidates:** in every register the real maximum is below the null bar.
- **Every register clears the pre-registered power floor of 0.5,** so every negative counts as informative.
- **Stage 2** (beam 320, 240 runes) on the best real screens: all gibberish. Their scores are −3.94 to −4.17, below
  every register's planted 5th percentile (−3.12 to −3.55). Example: `SEATJORTENAHIFIFSFIENATUEYFRYRIANN…`
  (EN_MODERN, gen_perl_r29 seed 20140105).
- **Stage-2 coverage shortfall** (found 2026-12-02): the PREREG says "top 2 real screens per register". The code drew
  its picks from each keystream's top 3 screens across all registers, so only 5 of 11 registers got stage 2 (CY,
  EN_HALFVOWEL, EN_MODERN, NORSE, OE). This does not affect the verdict, since no real screen reached any null bar.
  **Top-up (2026-12-02, `../stage2_topup.py`, exact):** stage 2 on the top 2 real screens in all 11 registers. Every rescreened best equals the saved one (and was rerun with the D1-fixed decoder, which confirms V-DELETE is unaffected by D1). All 22 are gibberish, at −3.94 to −4.29, below each register's planted 5th percentile (−2.91 to −3.55). Output: `out/stage2_topup.json`, `out/stage2_topup.log`.

## Verdict

**Negative.** The R26-C semantic-seed × generator key set and the R37-C1-U1 clue-string × {direct, SHA-256-CTR,
PBKDF2} key set do not decrypt LP2's opening under V-DELETE. That holds in all 11 registers tested, with coverage ×
power 0.70–1.00 per register, at sign ±, offsets 0..7 and Atbash on/off.

These key sets were previously negative only under keyskip1/2, the coin filter. This extends the negatives to
V-DELETE.

## Compared with the first attempt (`../derived-redecode/`)

| | first attempt | this run |
|---|---|---|
| window | 60 runes | 240 runes |
| LM | panel-r36, 3-rune | 4-gram, trained on a held-out split |
| gate | 10/12 registers pass | 11/11 pass |
| power | 0.05–0.50 | 0.70–1.00 |
| verdict | uninformative | negative |

## Not covered

- V-SILENT: done separately as this family's second half (`../lane26-family1-vsilent/RESULTS.md`). V-TWOLAYER (C13).
- Offsets above 7; windows other than LP2's start.
- Key sets outside R26-C and R37-U1.
- LP1_REAL as a register (1,769 runes, too few to train a 4-gram).
- Registers outside these 11.
