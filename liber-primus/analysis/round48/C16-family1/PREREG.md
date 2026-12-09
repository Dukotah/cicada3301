# PREREG v2: C16 family 1 (R26-C + R37-C1-U1) under V-DELETE and V-SILENT, with SWEEPROW persistence

This is lane #26, now C16 (Dukotah/cicada3301#26). It replaces the v1 runs (`../lane26-family1/`,
`../lane26-family1-vsilent/`).

**Why a v2.** Both v1 halves ran before the maintainer's 2026-12-01T20:07Z reply on #26 set the C16 requirements, and
neither persisted SWEEPROW rows, which doctrine R3 requires "before the first run". v1's numbers are reported in v1's
RESULTS as history; they decide nothing here. v1 had already seen real-data output, which this rerun cannot undo:
- both halves were negative everywhere;
- the stage-2 top-up decodes were all gibberish.

What v2 changes is therefore **the instrument's bookkeeping and the reporting rules, not the search**:
- the keys, windows, LMs, nulls, decoder settings and statistic are v1's exactly;
- every change is listed under "Changes from v1".

## Aiming Test (ARMADA-DOCTRINE §1)

**Q1. What a hit looks like, and whether this instrument recognises it.**
A hit is held-out register text, enciphered under the construction with a key job from this key space, that the screen
scores above the null bar and stage 2 recovers.
- **Planted controls**, per register, built by the C11 checker's own `_strict`:
  - V-DELETE adds deletion 0.187;
  - V-SILENT works mod 36 with silent drop.
- **Gate:** 10 plants decoded at stage 2 with the correct key. Median recovery must be ≥ 0.70, otherwise the register is
  excluded.
- **Power:** 20 plants screened with the correct key. Power is the fraction above that register's null bar.
- **v1 measurements:**
  - V-DELETE: gate 0.86–0.95, power 0.70–1.00;
  - V-SILENT: gate 0.97–1.00, power 0.95–1.00.

**Q2. The measured fact that raises the prior.**
It is an instrument fact, not a key-family fact. These families were closed by decoders that could not represent two of
the four constructions consistent with LP2's doublet law (Round 48 / M1, `R48-M1-C11-ALT-CONSTRUCTION-BASELINE`), so
their negatives did not cover V-DELETE or V-SILENT. C11's crossing (#21) made both readable.
- **The per-family priors are unchanged.** This is a re-adjudication under a decoder that can now see these
  constructions.
- It is not a completeness ritual, since the old negatives provably did not cover them.

**Q3. The space.**
It is **enumerable**: 2,470 keystreams (R26-C 2,137 = 323 seeds × 7 generators, minus combinations that produce no
stream; R37-C1-U1 333 = clue strings × {direct, SHA-256-CTR, PBKDF2}).
- Each keystream runs × sign ± × offset 0..7 × Atbash × 11 registers = 869,440 screens per stream.
- Over 6 streams (real + 5 surrogates) that is 5,216,640 screens and SWEEPROW rows per construction.
- Under V-SILENT the keys take their mod-36 forms, as in v1.

**Q4. The three conditionals the result carries.** They are also written into every SWEEPROW header.
1. **Key space:** as Q3, on **LP2's first 240 runes only** (`_common.unsolved_stream()`).
2. **Decoder transition model:** `c11_rev2_scored.py`, rev2 plus a per-rune score and the D1 dead-beam fix.
   - **Screen:** beam 12, at most 2 hidden steps before a printed rune (EXTRA 2), top-k (3, 2).
   - **Stage 2:** beam 320, EXTRA 3.
   - `printed()` tries at most 4 key positions per printed rune, so at most 3 strict-filter skips.
   - The measured V-DELETE recovery ceiling is about 0.92.
   - A negative is a negative conditional on these settings.
3. **Adjudicator's registers:**
   - **The lane:** 11 register 4-grams from `testhalves-r36`. LP1_REAL is excluded: 1,769 runes is too few for a
     4-gram.
   - **The SWEEPROW panel:** the 9 Round 19 registers from `analysis/round19/I2/build_models.py`.
   - **Source differences in the panel,** recorded in the header's `corpora_sha256`:
     - CY uses the frozen round36 substitute (sha `624ffc97…`), since the Round 19 Welsh is lost;
     - KJV and Mabinogion are the `analysis/bookcipher/books` fallback copies, because Gutenberg refuses the pinned
       fetch (503);
     - `SOLVED-PAGES.json` and `runepoem_oe.txt` are the current committed bytes.
   - **V-SILENT's four English lane registers** use the same fallback (v1's lane PREREG rule).

**Q5. Kill condition and checkpoint.**
The checkpoint is the gate, which runs before any real-data screen (about 1 % of the budget).
- **Kill condition:** if fewer than 6 of 11 registers pass the gate, that construction's half stops and is reported as
  "not adjudicable under rev2".
- **After the search, per register:**
  - power < **0.80** (the C11 bar) means the register is **not covered**, not negative;
  - a gate failure means **excluded**.

## Instrument: unchanged from v1

- **Screen:** 240 runes, log-likelihood per printed rune, register LMs as v1 (`out-*/lms.npz`, copied byte-identical
  from v1).
- **Null of the max:** the identical search on 5 surrogate streams, seeds 7201–7205. Each is uniform runes under the
  soft anti-repeat filter 0.813, which keeps LP2's doublet law:
  - 73–89 doublets per 12,956 runes, against LP2's 86;
  - 0–2 in the 240-rune window, against LP2's 2.
  - Each register's bar is its maximum over all 5 surrogates.
- **Decision:**
  - A real screen above its register's bar is a **candidate**.
  - A **hit** needs a stage-2 score at or above that register's planted 5th percentile **and** a human read as
    language. It is flagged for the maintainer, never self-certified.

## Changes from v1

1. **SWEEPROW/1 rows for every screen decode**, real and surrogate alike, via `adjudicate.adjudicate` on the decode's
   rune indices (`sweeprow_io.py`). They include the optional `degenerate` field.
   - **Store:** `out-*/sweep/<stream>.jsonl`, header first; gitignored by size.
   - **Committed:**
     - the header (`sweeprow_header.json`);
     - the top-50 per statistic (`en`, `pmax`, `pcon`, `pmax_ne`, `ioc`) on the REAL stream, with decode text;
     - histograms of `en`, `pmax`, `pcon`, `pmax_ne`, `ioc`, `mds`, `h2`, `zl` (200 bins, with n / mean / sd / max),
       per stream. Decodes shorter than 3 runes (V-SILENT dead beams, which get adjudicate's sentinel values) are
       counted and left out of the histograms;
     - the lane's own window is recorded as the header key `lane_window`, because `window` is the schema's 32-rune
       `mds` window;
     - `validate_store` passing on every stream file.
   - **The SWEEPROW statistics are persisted, not used in this decision rule.** The lane's verdict uses the lane
     statistic exactly as in v1; the SWEEPROW rows exist so a later round can re-adjudicate without rerunning.
2. **Stage 2** runs on the exact top 2 real screens per register. In v1 the picks were drawn from each keystream's top
   3 across registers, which left 6–8 registers without stage 2.
3. **Decoder:** the D1 dead-beam fix, which affects V-SILENT only.
4. **Resume after an interruption** (`LANE_RESUME=1`). It reuses only complete streams screened with the same decoder,
   LMs and scripts.
5. **Reporting:**
   - the power floor is 0.80 (it was 0.5);
   - gate failures are excluded explicitly in both halves.
6. The gate is rerun under v2 and checked against v1's `plants.json`, which it should reproduce, since the plants are
   seeded. A difference is logged and reported. The v2 gate is the one used.

## Reproduce (committed code)

The family 1 PR commits, so that every row reproduces from the repo:
- `challenges/examples/c11_rev2_scored.py`;
- this folder;
- the panel build steps above.

```
python vdelete.py REPO out-vdelete gate && LANE_RESUME=1 python vdelete.py REPO out-vdelete search
python vsilent.py REPO out-vsilent gate && LANE_RESUME=1 python vsilent.py REPO out-vsilent search
python sweeprow_post.py vdelete.py REPO out-vdelete && python sweeprow_post.py vsilent.py REPO out-vsilent
```

**Cost:** about 8.5 h per construction on 24 workers. SWEEPROW adds about 0.13 ms per decode, under a minute of wall
time. Each construction's store is about 0.75 GB. RAM: about 20 GB committed on 24 workers, plus about 0.3 GB for the
adjudicator's quadgram table in each worker.
