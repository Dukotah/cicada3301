# R51 I1 LETTER-COUNT INSTRUMENTS — RESULTS

_2026-12-21. PREREG.md was sha256-stamped (`prereg.sha256`) before any confirmatory number. Two addenda were made before the
numbers they govern were read: A1 (pf_v4_14 calibration rule) and A2 (smaller null). **This is an instrument and closure
audit. No key space was swept and nothing was decoded from LP2 except wrong-key null decodes.** No CROSSER.md. LEDGER.json
and MEASURED-CEILING.md are not edited; proposed restatements are in §4 and `ledger_row.json`._

## Headline

1. **Letter-wise registers now exist in the panel's own format.** `EN_LETTER` and `LA_LETTER` are appended to panel-R36 to
   make **panel-R51-14** (`models/panel-r51-14.npz`, sha `a4b0e669…`, rebuilt byte-identically twice). The 12 panel-R36
   columns, their null and their correlations are copied verbatim (null re-derivation agrees to 7e-9). A matching
   14-register head screen, **pf_v4_14**, has thresholds 7.590 / 7.567, set at the frozen pf_v4_12 FPR on the same 2^20
   wrong keys (total FPR 8.8e-4).
2. **The standing pipeline does not go blind on letter-wise plaintext. Its power holds and its margin shrinks.** The
   standing pipeline is pf_v4_12, then beam_v3 `panel_max` under panel-R36, then the R41 bar of record. It was run on M3L
   plants (letter-wise, filter cleared at every true word start):
   - **Path power** is 59–60 of 60 in every letter-wise cell, at L=120 and at L=240. Every miss was a screen miss.
   - **Lowest true-key pmax:** 14.46 against a bar of 10.49.
   - **Median margin over the N=1e6 bar at L=120:** 6.2–7.7 for letter-wise English, against 8.8–9.0 for the same
     text written with digraphs. That is a shrink of 1.3–2.6. At L=240 the shrink is 2.3–3.8.
   - **No MEASURED-CEILING row falls below its bar.**
3. **The new registers win the margin back.** Under panel-R51-14, letter-wise plants gain +1.1 to +2.9 of median margin at L=120 (net of the higher bar; +1.2 to +3.8 at L=240), and
   EN_LETTER or LA_LETTER is the argmax register for 51–60 of 60 plants. The 14-register wrong-key bar rises by only
   +0.08 to +0.21 at L=120 (bootstrap SE 0.5–0.6). Digraph plants are unchanged (−0.1 to −0.2).
4. **Printed-length instruments.** Re-run with letter counts:
   - **SKELETON (C-01):** still at chance level, 565/2,896 against a shuffled maximum of 569. The control found 20/20.
   - **R45-W1 multiset (c):** moves from the edge of the English spread (G 122, p 0.052) to well inside it (G 29.9,
     p 0.86).
   - **2-length share:** no longer low. p = 0.14, where it was 0.002 under rune counts.
   - **R49-W1 composition:** English fits about twice as well as under rune counts. Latin is rejected either way.

   **Word-indexed key schedules (R37 U2b/U3, R38/R39 lexicon rows, R38-C2-G3, R41 W1–W4):**
   - If the plaintext is letter-wise and the spacing is in true order, they are unaffected: a printed length is then
     exactly a rune count of the stream.
   - Under M3L the spacing is shuffled across the whole book. That is regime (b′) at book scope, where every one of these
     instruments has measured power 0.
   - If the spacing is letter-counted but the stream uses digraphs, printed word starts drift off the true starts. After
     53 words only 29 % of them coincide, which is chance level. Power is again 0.

## 1. The letter → rune map (decision)

| choice | decided | why |
|---|---|---|
| letters with a single-letter rune (F U O R C G W H N I J P X S T B E M L D A Y) | that rune | Gematria Primus single values |
| K, Q, V, Z | C, C, U, S | the panel's own `_FOLD_COMMON` folds. All of them are 1:1, so **a word's rune count equals its Latin letter count**, which is the convention R50-L3 found LP2's spacing uses |
| digraph runes TH EO NG OE AE IA/IO EA | **never produced** | "one letter per rune" (M3L). The letter-wise stream uses 22 of the 29 runes |
| Latin | J→I; Æ→A E, Œ→O E (two letters); macrons dropped | letters, not digraph runes |
| differs from R50-L3 `word_to_runes(digraphs=False)` | only in Q: R50 writes Q→C W and swallows a following U. Here Q→C and U→U | keeps letter count = rune count (QUOD = 4) |

Registers are built by `build_models_r36.build_lm` unchanged: Jelinek–Mercer trigram, λ = (0.70, 0.20, 0.09, 0.01), first
half (by words) trains and second half is held out.
- **EN_LETTER:** the EN_MODERN sources (self_reliance + mabinogion), 373 k letters, mean word 4.05.
- **LA_LETTER:** the LATIN sources, 591 k letters, mean word 5.47.
- **KJV_LETTER:** plants only, not a register. It is the out-of-training-corpus English test.
- **Null:** `build_models_r36.calibrate`, 20,000 × 14 lengths, seed 3301.
- **ρ at L=240:** EN_LETTER–EN_MODERN 0.62, LA_LETTER–LATIN 0.57. These are genuinely new axes, not copies.
- **Files:** `build_panel14.py` → `models/` (gitignored; rebuild in about 15 s) and `out_build14.json` (hashes, null,
  correlations).

## 2. Power of the standing pipeline on letter-wise plaintext

### 2a. Head screen alone (`screen_power.py`; 500 plants per cell, natural skip rate, only filter C[:40] doublet-free)

| source | encoder | pf_v4_12 ks1 / ks2 | pf_v4_14 ks1 / ks2 |
|---|---|---|---|
| EN_LETTER | M3L | 0.982 / 0.978 | 0.992 / 0.990 |
| KJV_LETTER | M3L | 0.994 / 0.978 | 0.996 / 0.984 |
| LA_LETTER | M3L | 0.984 / 0.968 | 0.990 / 0.968 |
| EN_LETTER / KJV_LETTER / LA_LETTER | coin 0.83 | 0.994/0.968 · 0.976/0.974 · 0.984/0.972 | 0.996/0.976 · 0.978/0.978 · 0.990/0.984 |
| EN_DIGRAPH (same text, digraph map) | M3L / coin | 0.994/0.982 · 0.986/0.990 | identical |
| R37 references EN_MODERN / LATIN (coin) | coin | 0.988/0.996 · 0.984/0.974 | 0.988/0.996 · 0.988/0.982 |

The references reproduce R37's 0.98 / 0.98. On letter-wise text **the 24-rune screen loses at most about 0.01–0.02**, and
pf_v4_14 recovers most of that loss at equal FPR.

**Calibration** (`calib_pf14.py`, `calib_pf14.json`):
- Attempt 1 (2^18 heads per ABI) failed the pre-registered ±0.15 check that the pf_v4_12 thresholds reproduce: a2 came out
  at 7.775 against 7.441. That attempt is kept on file.
- Under A1 (2^19 heads per ABI) the split-half thresholds reproduce: 7.412 / 7.573 against 7.415 / 7.441, so the check
  passes.
- The frozen point's realised FPR on these keys is 8.96e-4, against R37's 8.9e-4.

### 2b. Wrong-key survivor null (`null14.py`, `null14_stream.jsonl`, `null14.json`)

**Setup.** Random bash 4.2 seeds (LP64/ILP32) were screened on the real LP2 head. pf_v4_12 survivors were decoded under
panel-R36 and pf_v4_14 survivors under panel-14. Counts: 1,304 / 1,299 survivors at L=120, and 448–450 at L=240.

**Harness check (passes).** The panel-12 survivor median at L=120 is 2.816 / 2.819, against R41's 2.809 / 2.828.

**bar14** = the R41 bar of record + the Gumbel-bar shift, panel-14 population minus panel-12 population, measured in this
run.

| cell | median 12 → 14 | shift (boot SE) | bar of record | **bar14** |
|---|---|---|---|---|
| ks1 L120 N=1e6 | 2.816 → 2.863 | +0.21 (0.63) | 10.464 | **10.678** |
| ks2 L120 N=1e6 | 2.819 → 2.868 | +0.12 (0.66) | 10.486 | **10.606** |
| ks1 L120 N=131,786 | | +0.19 (0.53) | 9.633 | 9.822 |
| ks2 L120 N=131,786 | | +0.11 (0.56) | 9.655 | 9.768 |
| ks1 L240 N=1e6 | | +0.08 (1.13) | 10.053 | 10.131 |
| ks2 L240 N=1e6 | | +0.76 (0.91) | 10.354 | 11.110 |

**What the null shows.**
- The two new registers are the argmax register for 12 % of wrong-key decodes.
- Adding them raises the wrong-key max only slightly; both shifts are well inside their SE.
- The L=240 shifts rest on about 450 draws, so they are noisy.

### 2c. The full path (`pipeline_power.py`, `pipeline_raw.jsonl`, `judge.py`)

**Protocol.** R41 run_control: 60 M3L plants per source × relation, each with a 4096-seed chunk containing the key. The
chunk goes through the screen, then v3 on the true key at L=120 and L=240. A plant passes if its pmax is at or above the
N=1e6 bar.

| source · rel | **standing** L120 power / median margin / min pmax | standing L240 | **+letter regs** L120 | +letter regs L240 |
|---|---|---|---|---|
| EN_LETTER ks1 | **60/60** / 7.02 / 14.69 | 60/60 / 14.59 | 60/60 / 9.12 | 60/60 / 18.35 |
| EN_LETTER ks2 | **60/60** / 6.17 / 14.46 | 60/60 / 13.78 | 60/60 / 9.05 | 60/60 / 17.65 |
| KJV_LETTER ks1 | **59/60** / 7.72 / 14.93 | 59/60 / 15.66 | 59/60 / 8.79 | 59/60 / 18.02 |
| KJV_LETTER ks2 | **60/60** / 7.34 / 15.42 | 60/60 / 15.20 | 60/60 / 8.52 | 60/60 / 16.56 |
| LA_LETTER ks1 | **59/60** / 6.92 / 15.10 | 59/60 / 14.74 | 60/60 / 8.33 | 60/60 / 16.59 |
| LA_LETTER ks2 | **60/60** / 7.09 / 14.56 | 60/60 / 14.42 | 60/60 / 8.58 | 60/60 / 15.66 |
| EN_DIGRAPH ks1 (ref) | 57/60 / 9.01 / 15.64 | 57/60 / 18.07 | 57/60 / 8.80 | 57/60 / 17.99 |
| EN_DIGRAPH ks2 (ref) | 57/60 / 8.79 / 15.48 | 57/60 / 17.55 | 57/60 / 8.67 | 57/60 / 16.80 |

How to read the table:
- Every failure is a screen miss: 1/60 for letter-wise text, and 3/60 for the digraph reference, which is sampling noise
  around 0.98.
- Every screen-passer clears the bar, and true-key recovery is 1.00 (median).
- Under panel-R36, letter-wise English is read mostly as LP1_REAL. That register is LP1 text mixed with KJV, and it is the
  nearest existing register.
- **S2 engine proxy:** 100 % of the letter-wise true-key pmax values at L=120 are at or above the Round 19 claim bar 7.6342.
  This is beam 400, not the engine's beam 64.

**Pre-registered verdict:**
- **Power holds** in every letter-wise cell: path power ≥ 0.983, which meets ≥ 0.90 and is within 0.05 of the stated
  0.94–1.00.
- **Margin shrinks:** median margin falls by ≥ 1.0 against EN_DIGRAPH. At L=120 it falls by 2.0 / 2.6 for EN_LETTER and
  1.3 / 1.4 for KJV_LETTER; at L=240 by 3.5 / 3.8 and 2.4 / 2.3.
- **Falls below its bar:** none.

### 2d. Per MEASURED-CEILING row (§1 and §2a)

| ceiling row / component | stated power | letter-wise status (this lane) |
|---|---|---|
| Panel-R36 gate (24 reps, ≥ 0.90 at L=120/240) | 1.00 for EN registers | **holds, margin shrinks.** Letter-wise English has no own register in panel-R36; it is detected through LP1_REAL / EN_MODERN at a median own-pmax of 16.7–18.2 (L=120), against the gate bar of 4.39 |
| beam_v3 `panel_max` keyskip1/keyskip2 | recovery 1.00 | **holds:** median recovery 1.00 on letter-wise plants |
| Observed wrong-key nulls / bar of record (survivor12) | 470/480 planted keys clear | **holds:** 358/360 letter-wise plants clear; every miss is at the screen |
| pf_v4_12 head screen | 0.952–0.994 natural | **holds:** 0.968–0.994 on letter-wise M3L and coin plants |
| bash 4.2 / 4.0–4.1 / 3.2 / 5.1 orbits; the 1354603465 near-miss; PHP prior-dense; Py2.7 reducers; glibc; seed zoo; Perl/TeX; KDF/SHA/DRBG lists; CicadaOS pads | screen × v3 × bar | **holds, margin shrinks** (the same chain, measured above) |
| Py2.7 MT `pair`/`exact` (S2 C engine, beam 64, claim bars 7.38/7.63) | engine controls | **holds on the proxy:** letter-wise true-key pmax ≥ 7.63 in 100 % (beam 400). The engine's own beam 64 was not re-measured on letter-wise plants |
| PHP uniform tier (R32 screen 0.47–0.74) | already low | not re-measured. It is an older screen, so its letter-wise power is unknown |
| `free` relation rows (L=240–729), direct / matched-null families (R41-R14 direct, ciphertext-derived keys, map/road streams) | various | **not measured here** |
| Legacy English quadgram rows | 1.00 English | not measured. By construction (R50-L3) the transliteration quadgram sees letter-wise English as plain English, so no loss is expected |

## 3. Printed-length instruments: inventory and reruns

**The three readings of the printed spacing.**
- **(L)** Letter-wise stream, true order. A printed length then equals the rune count of the stream.
- **(D)** Digraph stream with letter-counted spacing. Boundaries drift (`drift.json`):

  | words after a restart | printed starts on a true start | printed words exactly true |
  |---|---|---|
  | 5 | 64 % | 47 % |
  | 10 | 47 % | 31 % |
  | 53 | 29 % | 11 % |
  | 120 | 27 % | 8 % |

  The 53-word value is chance level. About 24 % of English words contain a digraph rune.
- **(M3L)** Letter-wise stream, lengths shuffled across the whole book. R50-L3 favours this reading.

### 3a. Re-run with letter-count semantics

| ledger row(s) | instrument | recorded (rune counts) | **letter counts (this lane)** | control |
|---|---|---|---|---|
| C-01, R46-L1-SKELETON-RERUN, R45-I1-SKELETON-CONDITIONAL | R8 SKELETON FFT match, 53 texts / 8.2 M words, LP2 words.py pattern | full 584/2,896 (z 1.54); W400 25.0 %; W120 34.2 % | **full 565/2,896 = 19.5 %, shuffled max 569 (z 1.45); slack 1: 1,425 vs 1,413; W400 99 vs 98 (slack 0) / 215 vs 217; W120 40 vs 41 / 78 vs 77**. Chance level, nothing flagged | letter-count in-order plants, pride/moby: W120 20/20, W400 20/20 (simplified: no LP2 layout render) |
| R45-W1-LENGTH-MULTISET (c) | M2: min G of LP2 against 8 English corpora, with a leave-own-out window null | min G 122.2 (pride), q99 176.5, p 0.052 (reproduces the recorded 122.2 exactly) | **min G 29.9 (war.txt), null median 56.6, q99 194, p 0.86** | rule R-A run reproduces the row |
| R45-W1 post-hoc / R46-P1-TWO-RUNE-DEFICIT-REPLICATION / R46-P1-TWO-RUNE-EXPLANATIONS | 2-length share against English 2,896-word windows | LP2 15.5 % vs windows min 17.6 %, p 0.002 | **windows min 12.0 %, 1st pct 12.9 %, median 17.5 %: p 0.14, no deficit** | the same windows |
| R49-W1-LENORDER-REGISTERS (composition half) | G of LP2 against the panel-source corpora | EN_MODERN 305, EN_KJV 406, LATIN 862 (all p 0.005) | **EN_MODERN 161 (own-window q99 168, p 0.03), EN_KJV 228 (q99 243, p 0.025), LATIN 1,005 (rejected)** | the same window null |
| R49-W2-LENMATCH-LIBRARY | in-order 14-run library search | 0 runs | already redone in R50-L3 P5 with letter counts: 0 runs in 126 texts, planted 45-word run found | — |

### 3b. Not re-run: what changes

| row(s) | uses printed lengths how | what letter-count semantics changes |
|---|---|---|
| R37-C1-U2 (U2b), R37-C1-U3, R46-L1-R37-U2B-U3-RECHECK, R38-C1-SEMANTIC-WORDNET/FREQRANK, R39-C1-SENSE-SIMILARITY, R47-L2-*-POWER, R38-C2-G3, R47-L2-G3-RERUN | key schedule indexed by printed word starts. U3 ρ3 uses printed length as the advance | **(L):** unchanged, because the ρ3 value is the letter count, which equals the rune count. Their plants are digraph English, and the margin shrink in §2 applies to their beam-decoded cells. **(D) and (M3L):** power 0 (drift as above; book-scope shuffle is (b′) at book scope, measured 0 for printed-start decoders in R45-I1 and R46-L1, and not covered by R46's within-sentence b). Proposed restatement: CONDITIONAL on (L), which is the disfavoured reading |
| R41-C1-R14-WORDSUM-SELFKEY, R46-L1-R41-R14-RERUN | self-key from cipher-word gematria sums, per page | counting is irrelevant (the sums are of cipher words). The order caveat is the same as above. The direct matched-null power on letter-wise plaintext is not measured |
| R44-W2A2-7GRAM-DIFFPLAIN | site shapes (3-rune word, 3-rune word, head) from printed lengths; vocabulary V3 = GP 3-rune words | **materially changes under (L) and (M3L):** the printed 3s become 3-LETTER words written letter-wise (THE in; THAT, WITH, THIS out). Under (M3L) the site shapes are not even the true lengths. Row restated as conditional on rune-count spacing |
| R45-IMPORT-R12C1-PLAINHIST-M4-7 | requires printed words to equal plaintext words; GP-transliterated controls | conditional on (L) and in-order spacing; the controls should be letter-wise. Void under (M3L), as the row already caveats |
| R45-W1-ORDER-SCOPE, R45-IMPORT-WORDLEN-GRAMMAR, R45-FABLE52-T6-WORDCOLUMNAR, R45-X1-W1-AUDIT | order statistics on the printed sequence | MI and lag statistics are model-free and **unchanged**. W1's LLR arm is trained on GP-counted English bigrams and was not retrained, but the verdict is MI-backed |
| R10-L2-MAP R08 (LP1 English word-length skeleton vs LP2) | LP1 rune-counted lengths against LP2 lengths | conventions mismatch: LP2 is letter-counted and LP1 is rune-counted (739/739). A fair test uses LP1's English letter counts. Not re-run (needs a spaced LP1 English plaintext) |
| R45-I1-WORDSCHED-CONDITIONAL, R45-I1-DECOY-SPACE-REOPEN-LIST, R46-L1-REOPEN-VERDICTS | audits of the above | their "space-blind" classification of beam_v3 / panel / pf_v4 negatives is **confirmed**, and those negatives now also have measured letter-wise power (§2) |
| R47-H1/H2/X1 C10 (shuffled-lengths challenge) | GP-counted English plants | the challenge's plaintext should be letter-wise with letter-count lengths. The segmentation beam's mechanism transfers. Not re-run |
| R48-M1-GENERATOR-REPRODUCTION-WORDSTART, R45-W1-BOUNDARY-LEAKAGE, R45-W1-RUNE-ORDER, R50-L1-SPACEGEN | positions of printed starts only, or table-free draw→length | **unchanged** (no counting convention involved; L1 already planted letter-count lengths) |
| R40-C1-INCONCLUSIVE-R31, R12-C1, A-03, C-02, G-01, R37-C2-U4, R37-C3-U5 | grep hits only | do not use printed word lengths as a count. Unchanged |

## 4. Proposed restatements (not applied)

- **MEASURED-CEILING §1, panel row and bar row:** add "letter-wise plaintext (R51-I1): standing path power 358/360 at
  L=120 and 240 (misses at the screen only), median margin over the N=1e6 bar 6.2–7.7 (L=120), against 8.8–9.0 for digraph
  English; panel-R51-14 (EN_LETTER, LA_LETTER) restores +1.1 to +2.9."
- **§1, pf_v4_12 row:** "letter-wise M3L/coin plants 0.968–0.994."
- **§2a key-family rows:** no verdict moves. Their register conditional should read "panel-R36 (letter-wise English/Latin
  measured at power ≥ 0.98, margin reduced by 1.3–2.6 at L=120)."
- **§3, 'Registers outside the twelve':** letter-wise English/Latin move from unmeasured to measured (through proxies) and
  are now available as registers.
- **C-01 SKELETON:** "negative under letter counts as well (565/2,896, chance); still power 0 under the favoured M3L
  shuffle."
- **R45-W1-LENGTH-MULTISET (c), R46-P1 deficit rows:** "under letter counts LP2's multiset is central English (p 0.86) and
  the 2-length share is not low (p 0.14). The deficit is dissolved (R50-L3), and replicated here on W1's own corpora."
- **Word-indexed schedule rows:** "CONDITIONAL on letter-wise plaintext with printed spacing in true order. Under the
  favoured M3L (book-scope shuffle) and under digraph plaintext with letter-counted spacing (drift to chance at about 50
  words), power 0."
- **R44-W2A2-7GRAM:** "conditional on rune-count spacing. Under letter counts the vocabulary is 3-letter words written
  letter-wise; not re-run."

## 5. Conditionals and limits

**Conditionals.**
- **Key space:** bash 4.2 orbit seeds (plants and null).
- **Transition:** keyskip1/keyskip2 only. `free` is not measured.
- **Registers:** panel-R36 and panel-R51-14.

**Limits.**
- 60 plants per pipeline cell: a 60/60 cell has a Wilson lower bound of 0.94.
- The bar14 shift has SE of about 0.6 at L=120 and about 1 at L=240 (only about 450 draws there).
- The plant text is held-out halves of the training corpora (EN_LETTER, LA_LETTER) plus one out-of-corpus English (KJV).
  It is not LP1-style prose.
- Only M3L and coin encoders were tested.
- The SKELETON control is a simplified in-order plant, not R46's full LP2 layout render.
- The S2 C engine (beam 64) was not re-measured.

## Files

`PREREG.md`, `prereg.sha256`, `lw.py` (map, corpora, M3L encoder), `r51h.py` (harness over round41 `i1lib`),
`build_panel14.py` → `models/` (gitignored) + `out_build14.json`, `calib_pf14.py` → `calib_pf14.json`,
`calib_pf14_attempt1_failedcheck.json`, `frozen_op14.json`, `screen_power.py`/`.json`, `null14.py`/`.log`/
`null14_stream.jsonl` → `null14.json`, `pipeline_power.py`/`.log`/`pipeline_raw.jsonl`, `judge.py` → `results.json`,
`rerun_skeleton.py`/`.json`/`.log`, `rerun_multiset.py`/`.json`, `rerun_composition.py`/`.json`, `drift.py`/`.json`,
`ledger_row.py` → `ledger_row.json`.
