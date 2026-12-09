# RESULTS: real-page key-family search under V-DELETE and V-SILENT (#21 redo)

Run 2026-12-05 01:59–15:47 (`night-c11.sh`, one run, both constructions), under `PREREG.md` (sha `67a9a3f1…`) and
`DEVIATION.md` D1–D3. Every stamped file was verified before the run started.

## Verdict: negative in all 22 register × construction cells, every one at power ≥ 0.85

- **No hit.** Two V-SILENT screens beat their register's null bar (GREEK and HEBREW), so they are *candidates* under
  the decision rule. Both fail stage 2 by more than 2.6 nats/rune and read as gibberish.
- **Every register passed its gate** in both constructions, so nothing was excluded as unreadable.
- **Every negative is informative** at the PREREG's floor (0.5). It is also informative at lane #26's 0.80: the lowest
  power is 0.85 (EN_KJV, V-DELETE).

## V-DELETE (mod 29)

| register | gate (median recovery) | power | null bar | real max | real − bar | best real stage 2 | plant 5th pct | verdict |
|---|---|---|---|---|---|---|---|---|
| EN_MODERN | 0.917 | 0.90 | −4.128 | −4.176 | −0.048 | −4.060 | −3.021 | negative |
| EN_KJV | 0.946 | 0.85 | −4.202 | −4.248 | −0.046 | −4.157 | −2.899 | negative |
| LATIN | 0.933 | 1.00 | −4.231 | −4.309 | −0.078 | −4.152 | −3.209 | negative |
| OE | 0.879 | 1.00 | −3.986 | −4.030 | −0.044 | −3.929 | −3.383 | negative |
| DE | 0.946 | 0.90 | −4.280 | −4.331 | −0.051 | −4.215 | −3.024 | negative |
| CY | 0.904 | 1.00 | −4.071 | −4.092 | −0.021 | −4.005 | −3.383 | negative |
| EN_HALFVOWEL | 0.850 | 0.90 | −3.942 | −4.015 | −0.073 | −3.888 | −3.440 | negative |
| EN_NOVOWEL | 0.908 | 1.00 | −4.208 | −4.286 | −0.078 | −4.189 | −3.301 | negative |
| GREEK | 0.950 | 0.95 | −4.302 | −4.435 | −0.133 | −4.312 | −2.938 | negative |
| HEBREW | 0.929 | 1.00 | −4.263 | −4.276 | −0.013 | −4.186 | −3.008 | negative |
| NORSE | 0.917 | 0.95 | −4.171 | −4.181 | −0.010 | −4.080 | −3.107 | negative |

Scores are log-likelihood per printed rune. The best real stage-2 decode falls short of the planted 5th percentile by
0.45–1.37 nats/rune.

## V-SILENT (mod 36)

| register | gate (median recovery) | power | null bar | real max | real − bar | best real stage 2 | plant 5th pct | verdict |
|---|---|---|---|---|---|---|---|---|
| EN_MODERN | 1.000 | 0.95 | −5.095 | −5.254 | −0.160 | −5.176 | −2.081 | negative |
| EN_KJV | 0.995 | 1.00 | −5.621 | −5.722 | −0.101 | −5.425 | −2.165 | negative |
| LATIN | 0.977 | 1.00 | −5.254 | −5.380 | −0.125 | −5.210 | −2.660 | negative |
| OE | 0.978 | 1.00 | −4.571 | −4.676 | −0.106 | −4.553 | −2.930 | negative |
| DE | 0.995 | 1.00 | −5.320 | −5.367 | −0.048 | −5.084 | −1.996 | negative |
| CY | 0.983 | 0.95 | −4.656 | −4.812 | −0.156 | −4.662 | −2.687 | negative |
| EN_HALFVOWEL | 0.967 | 1.00 | −4.475 | −4.570 | −0.095 | −4.405 | −2.627 | negative |
| EN_NOVOWEL | 0.988 | 1.00 | −5.288 | −5.406 | −0.118 | −5.124 | −2.413 | negative |
| GREEK | 0.990 | 1.00 | −5.614 | −5.607 | **+0.007** | −5.426 | −2.359 | candidate → negative |
| HEBREW | 0.986 | 1.00 | −5.127 | −5.089 | **+0.038** | −4.956 | −2.332 | candidate → negative |
| NORSE | 0.981 | 0.95 | −5.172 | −5.299 | −0.127 | −4.970 | −2.589 | negative |

The best real stage-2 decode falls short of the planted 5th percentile by 1.62–3.26 nats/rune.

### The two candidates

| | key job | section | sign / Atbash | screen | stage 2 | needed | decode (first 70 letters, transliterated) |
|---|---|---|---|---|---|---|---|
| GREEK | φ(n), offset 40 (job 162) | s40 | −1 / off | −5.607 | −5.741 | ≥ −2.359 | EOITHOFRPILTITOERNAATLEHAUGSBTRYGRNNPOYNMXEOHISTICXOENIANTHMCEATTIERUT |
| HEBREW | Cicada key: onion5 PGP message, hex nibbles (job 1542) | s8 | +1 / off | −5.089 | −4.956 | ≥ −2.332 | HIWRUWNYUCYCMROLIUTHEOEATTPROPDECHIANEABHIGMABCSOSURODOEYPBEENUMNYRCWT |

- **Neither passes stage 2:** both fall short by about 3 nats/rune.
- **Neither reads as language.** The GREEK candidate cleared its bar by 0.007, which is within the spread of the five
  surrogate maxima (−5.843 to −5.614).
- **Two of 22 is what chance predicts.** If REAL is just another draw, it beats all 5 surrogates in a given cell with
  probability 1/6, which gives about 3.7 expected cells out of 22. This was not a pre-registered test, and it is given
  only for context:

  | REAL's rank among the 6 streams (1 = top) | 1 | 2 | 3 | 4 | 5 | 6 |
  |---|---|---|---|---|---|---|
  | cells | 2 | 1 | 2 | 8 | 2 | 7 |

## Checks

- **Bars and real maxima reproduced:** all 22 bars and real maxima were recomputed from the raw `screens.json` (13,212
  job × stream records per construction). All 22 match `results.json` exactly.
- **Stores complete:** every store holds the full grid of 775,104 rows (2,202 jobs × 11 registers × 8 sections × 2
  Atbash × 2 signs). All 12 stores pass `validate_store`.
- **Run provenance:** `screens.meta.json` records the stamped hashes for both constructions:
  - decoder `7c1f87c2…`, `rpkf.py` `00ee91f3…`, `sweeprow_io.py` `53615da6…`;
  - LMs `b9f753e6…` (V-DELETE) and `a955f8ac…` (V-SILENT).
- **No partial store used:** REAL was rescreened from scratch. The stopped 2026-12-04 partial is kept apart and was
  never read (`RUNLOG.md`).
- **DEVIATION D3's untested parts worked:** the kid format, `jobs_table.json` (each kid maps to the job named in
  `results.json`) and the post-pass re-decode.
- **Duplicate keystreams in the job set:**
  - Under mod 29, `naturals` offsets that differ by 29 are the same keystream. For example, offsets 16 and 45 give
    identical HEBREW decodes in V-DELETE.
  - Shifted `primes` offsets converge partway through the window under V-SILENT.
  - The surrogates run the same jobs, so the null of the max accounts for this. It only means the effective number of
    distinct keys is a little below 2,202.

- **The gate statistic is the 6th of 10 recoveries (the upper median),** not the mean of the 5th and 6th. Using the
  true median changes no verdict:
  - V-DELETE: true medians 0.848–0.946, where the tables above show 0.850–0.950;
  - V-SILENT: true medians 0.967–0.998;
  - every register clears 0.70 either way.
- **Stage 2's "plant 5th pct"** is the 2nd lowest of 20 planted stage-2 scores.

## The C16 rules, applied to this search

This PREREG was stamped (2026-12-01 13:08 UTC) before the maintainer set out C16's requirements on #26 (20:07 UTC that
day). It runs on the same instrument, so here is how it stands against each rule. This section maps the existing
answers; it adds nothing to the stamped PREREG.

- **Q1, a hit's shape:** a real screen above the null bar whose stage-2 decode reaches the planted 5th percentile and
  reads as language (the PREREG's decision rule). The instrument is shown to recognise one by 20 planted keys per
  register, drawn from this same key set.
- **Q2, the measured fact that raises the prior:** an instrument fact. Before C11 was crossed, no decoder here could
  read V-DELETE or V-SILENT with the key in hand (`R48-M1-C11-ALT-CONSTRUCTION-BASELINE`: 0/40). So no earlier run of
  these key families covered those constructions, and the #21 exploratory run was English-only with no null. The
  per-family priors are unchanged.
- **Q3, the key space:** 2,202 jobs, finite and listed one by one in `out-*/jobs_table.json`.
- **Q4, the three conditionals this negative carries:**
  - **(a) key space:** as Q3, × 8 section starts × 240 runes × sign ± × Atbash on/off; values mod 29 or mod 36.
  - **(b) the decoder's transition model:** rev2 as in `c11_rev2_scored.py`, with these limits:
    - at most `EXTRA` hidden steps before each printed rune: 2 in the screen, 3 in stage 2;
    - at most 4 skips inside `printed()`;
    - top-k (3, 2) in the screen and (4, 3, 2) in stage 2; beam 12 in the screen, 320 in stage 2;
    - the ~0.92 V-DELETE recovery ceiling measured on the sealed C11 runs (73/80 plants).
  - **(c) the registers:** 11 from `testhalves-r36` (EN_MODERN, EN_KJV, LATIN, OE, DE, CY, EN_HALFVOWEL, EN_NOVOWEL,
    GREEK, HEBREW, NORSE). Plain 4-grams are used for V-DELETE and spaced 4-grams for V-SILENT. LP1_REAL is excluded
    as too short for a 4-gram. No other register was excluded, and none failed its gate.
- **Q5, the floor:** the PREREG's floor is 0.5, set before C16's 0.80. The lowest power here is 0.85, so the verdict is
  the same under either floor.
  - The recovery gate ran before any real or surrogate screen.
  - Power is measured against the null bar, so it could only be computed after the surrogate streams. `plants.json`
    (committed) is enough to recompute it from any bar.
- **The surrogates keep the doublet law:** uniform runes under the soft anti-repeat filter (0.813). The five
  surrogates have 85, 77, 88, 83 and 86 doublets per 12,956 runes, against LP2's 86.
- **R3, SWEEPROW:** see below. Each store carries IoC·N, mds, pmax_ne and zl, and all 12 pass `validate_store`.

## SWEEPROW (persisted, not used in the decision; DEVIATION D3)

Non-degenerate maxima over every row with n ≥ 3, rescanned from the full stores:

| | en | pmax | ioc (IoC·N) | zl |
|---|---|---|---|---|
| V-DELETE REAL | −5.806 | 16.870 | 2.300 | 1.096 |
| V-DELETE surrogate max | −5.602 | 17.389 | 2.563 | 1.128 |
| V-SILENT REAL | −4.043 | 13.263 | 3.867 | 2.143 |
| V-SILENT surrogate max | −3.626 | 13.839 | 4.143 | 2.143 |

- **REAL is at or below the surrogate maximum on every statistic** in both constructions.
- **V-DELETE** has no degenerate or short rows.
- **V-SILENT REAL** has 6,815 degenerate rows and 15,977 decodes under 3 runes (dead beams). The surrogates have
  6,810–10,666 and 13,684–21,351.
- **The post-pass printout of "REAL max" includes degenerate rows** (V-SILENT ioc 29.0). The spec wants family maxima
  non-degenerate, so use the table above.
- **`sweeprow_topN.jsonl` contains no degenerate rows.** Its `en` list for V-SILENT is led by short decodes (n ≈ 10),
  as expected, since `en` is per-rune.
- **The histograms include degenerate rows,** which is why their `en` range reaches −999.
- **Full maxima per stream** are in `out-V-*/nondeg_maxima.json`.

## Coverage, for the ledger

The full proposed row, in `LEDGER.json`'s own field names, is in `ledger_row.json`. In brief:

| field | value |
|---|---|
| status | negative |
| coverage | 2,202 key jobs (12 numeric streams × offsets 0–60; p49–51 panel fwd/rev × 0–255; 958 Cicada key streams at offset 0) × 8 LP2 section starts × 240-rune windows × sign ± × Atbash on/off × 11 registers, under V-DELETE (mod 29) and V-SILENT (mod 36) |
| power | 0.85–1.00 (V-DELETE), 0.95–1.00 (V-SILENT); 20 planted keys per register |
| null | max over 5 surrogate LP2 streams (uniform runes, soft anti-repeat 0.813, seeds 7301–7305) under the identical search |
| not_covered | the hybrid F-interrupter variants; V-TWOLAYER (C13); windows other than the 8 section starts; numeric offsets > 60; Cicada keys at offsets ≠ 0; LP1_REAL as a register |
| reopens_if | a key family outside this set; a construction other than V-DELETE / V-SILENT; a register not in the 11; or evidence that LP2's sections start elsewhere |

## Superseded

`original-runs/` (the real run made before its PREREG, with one surrogate and English only; and the hybrid run, with
one surrogate) is history only. Its numbers decide nothing.

## Files

- `out-V-*/results.json` (summary and stage 2), `screens.json`, `screens.meta.json`, `gate.log`, `plants.json`,
  `search.log`, `post.log`, `jobs_table.json`
- `sweeprow_header.json`, `sweeprow_topN.jsonl`, `sweeprow_hist.json`, `sweeprow_validate.json`, `nondeg_maxima.json`
- **Bulk stores:** `out-V-*/sweep/*.jsonl`, 12 × about 110 MB, not for commit.
