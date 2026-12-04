# C16 family 1 (R26-C + R37-C1-U1) under V-DELETE and V-SILENT: results

Lane [#26](https://github.com/Dukotah/cicada3301/issues/26). Run under `PREREG.md` (sha `60b3ce46…a9a292`, stamped
2026-12-02T19:53Z, before any v2 output). Each run verified the stamp before starting.

**Bottom line.** Family 1's keys do not decode LP2's first 240 runes under either readable construction:
**21 of 22 register × construction cells are negative at planted-key power ≥ 0.80**. The one gap is EN_HALFVOWEL
under V-DELETE (power 0.70, *not covered*). There are no candidates and no hits.

## Runs

| | V-DELETE | V-SILENT |
|---|---|---|
| ran | 2026-12-02 21:45 → 12-03 06:06 (search 29,495 s) | 2026-12-04 02:26 → 11:20 (search 31,888 s) |
| gate (Q5 checkpoint) | 11/11 registers pass, median recovery 0.858–0.950 | 11/11 pass, 0.97–1.00 |
| gate vs v1 `plants.json` | identical | identical |
| screens per stream | 869,440 (2,470 keystreams × ±1 × offsets 0–7 × Atbash 0/1 × 11 registers) | same |
| streams | REAL + surrogates 7201–7205 | same |
| SWEEPROW rows | 5,216,640, all 6 stores pass `validate_store` | same |

## Verdict per register

Power floor 0.80 (Q5). Bar = the register's maximum over the 5 surrogate streams (null of the max).

| register | V-DELETE real max / bar | power | verdict | V-SILENT real max / bar | power | verdict |
|---|---|---|---|---|---|---|
| EN_MODERN | −4.194 / −4.132 | 0.85 | negative | −5.304 / −5.239 | 1.00 | negative |
| EN_KJV | −4.235 / −4.215 | 1.00 | negative | −5.917 / −5.763 | 1.00 | negative |
| LATIN | −4.246 / −4.222 | 0.95 | negative | −5.438 / −5.398 | 1.00 | negative |
| OE | −4.024 / −3.964 | 0.80 | negative | −4.917 / −4.835 | 1.00 | negative |
| DE | −4.300 / −4.276 | 1.00 | negative | −5.391 / −5.358 | 1.00 | negative |
| CY | −4.099 / −4.086 | 0.85 | negative | −4.882 / −4.864 | 1.00 | negative |
| EN_HALFVOWEL | −3.988 / −3.935 | 0.70 | **not covered** | −4.755 / −4.635 | 0.95 | negative |
| EN_NOVOWEL | −4.329 / −4.210 | 0.85 | negative | −5.791 / −5.462 | 1.00 | negative |
| GREEK | −4.372 / −4.333 | 1.00 | negative | −5.833 / −5.765 | 0.95 | negative |
| HEBREW | −4.287 / −4.214 | 1.00 | negative | −5.473 / −5.304 | 1.00 | negative |
| NORSE | −4.237 / −4.154 | 0.85 | negative | −5.346 / −5.300 | 1.00 | negative |

No real screen beat its bar in any register, in either half.

**Stage 2** (the exact top 2 real screens per register, 22 per half, beam 320, EXTRA 3). Every score is below its
register's planted 5th percentile: by 0.39–1.35 nats per rune under V-DELETE and 1.76–3.58 under V-SILENT (for
example V-SILENT EN_MODERN −5.13 against −2.20). And
every decode reads as gibberish. The decodes are in `out-*/search.log`.

Both tables match v1 (`v1/`) to the last printed digit. v2 changed the bookkeeping, not the search, so this is the
expected outcome, and it checks that the SWEEPROW writer didn't disturb the scores.

## SWEEPROW (persisted, not used in the verdict)

The rows exist so that a later round can re-adjudicate without rerunning. On the persisted statistics, REAL does not
exceed the surrogates on any of them. The table gives the non-degenerate maxima (SWEEPROW §3), over decodes of at least
3 runes, computed from the full stores:

| max over the stream | V-DELETE REAL | surrogate max | V-SILENT REAL | surrogate max |
|---|---|---|---|---|
| `en` | −5.768 | −5.660 | −4.583 | −4.455 |
| `pmax` | 17.229 | 17.907 | 13.090 | 13.573 |
| `pmax_ne` | 17.229 | 17.907 | 13.090 | 13.573 |
| `ioc` | 2.032 | 2.062 | 2.667 | 3.867 |
| `zl` | 0.725 | 0.729 | 2.143 | 2.143 |

- **V-DELETE** has no degenerate rows.
- **V-SILENT's degenerate rows** come from wrong keys whose beam dies early, leaving a short, near-constant decode:
  - REAL has 46 rows of 3 runes or more flagged `degenerate`, and 2,716 decodes shorter than 3 runes;
  - the surrogates have 75–349 flagged rows each.
- **The committed histograms** leave out decodes shorter than 3 runes but keep the flagged ones, so their V-SILENT
  `max` fields are higher than this table.
- **`sweeprow_topN.jsonl` keeps everything.** That is why `post.log` shows a V-SILENT REAL `ioc` of 29.0: it is a
  2-rune decode ("SS").

## The three conditionals (Q4)

1. **Key space:** 2,470 keystreams. R26-C contributes 2,137 (323 seeds × 7 generators, minus combinations that
   produce no stream). R37-C1-U1 contributes 333 (clue strings × direct / SHA-256-CTR / PBKDF2). Under V-SILENT the
   keys take their mod-36 forms. Only **LP2's first 240 runes** are tested.
2. **Decoder:** `challenges/examples/c11_rev2_scored.py`. It is PR #25's rev2 plus a per-rune score, plus the D1
   dead-beam fix (`v1/DEVIATION-vsilent-v1.md`), and its file default stays at `BEAM = 320`, the sealed C11 value.
   - **Screen:** beam 12, EXTRA 2, top-k (3, 2).
   - **Stage 2:** beam 320, EXTRA 3.
   - `printed()` tries at most 4 key positions per printed rune, so at most 3 strict-filter skips.
   - The measured V-DELETE recovery ceiling is about 0.92.
   - A negative here is a negative conditional on all of these.
3. **Registers:**
   - **The lane:** the 11 registers in the table above, as 4-grams from `testhalves-r36`. LP1_REAL is excluded
     because 1,769 runes is too few for a 4-gram.
   - **The SWEEPROW panel:** the 9 Round 19 registers. Two substitutions are recorded in `panel_build.json` and in each
     header's `corpora_sha256`:
     - CY is the frozen round36 Welsh (`624ffc97…`);
     - KJV and Mabinogion are the `bookcipher/books` fallback copies, because the pinned Gutenberg fetch returns 503.
   - **V-SILENT's four English lane registers** use the same fallback.

## Proposed ledger fields (for your re-run to confirm or change)

- **status:** `negative` for family 1 under V-DELETE (10 registers) and V-SILENT (11 registers);
  `positive_control: passed` (gate 11/11 per half, power as tabled).
- **coverage:** the 2,470 keystreams above × ±1 × offsets 0–7 × Atbash, on LP2 runes 0–239, under rev2 at the screen
  settings above.
- **not_covered:**
  - EN_HALFVOWEL under V-DELETE (power 0.70);
  - LP2 beyond rune 240;
  - offsets beyond 7;
  - V-TWOLAYER and the fourth construction;
  - any key that needs more than 3 strict-filter skips per printed rune, or more than 2 hidden steps in the screen.
- **reopens_if:**
  - a decoder that lifts the V-DELETE recovery ceiling (EN_HALFVOWEL is the cell it would cover);
  - evidence that LP2's key starts past rune 240, or past offset 7.
