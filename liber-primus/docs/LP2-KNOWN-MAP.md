# LP2 — map of what is known

_Living document, separate from the plan. Plan and queue: `analysis/LP2-PLAN-BY-IMPACT-2026-12.md`.
Last revision: 2026-12-13, covering lanes up to **520** and upstream `Dukotah/cicada3301` up to
**round 48**. Sections 1–11 are the 11-December narrative and stop at lane 199; **section 12 is the
delta since**, and it is where the mechanism results live. Record counts move with every commit —
read them from `analysis/map-ledger.jsonl` (671 records at this revision), never from this header._

## How to use and extend this map

* **The machine layer is `analysis/map-ledger.jsonl` and it is the source of truth for claims.**
  `docs/MAP-STATE.md` is generated from it by `analysis/map_ledger.py build`; never edit that file.
  This document stays the narrative — the reasoning, the confounds, the "why it matters". When the two
  disagree, the ledger wins and this document is wrong.
* Schema follows `mak777uh/marfagenez` `kg/claims.jsonl`: a claim carries `epistemic`, `provenance`,
  evidence entries that pin a **source file with its sha256** and a `strength`, and `relations`.
  An experiment is its own record (`EXP-…`) with question, method, result and a `verdict`, so a
  negative result is never lost and never silently re-run.
* Every fact has a stable id (`K-COR-03`, `K-EX-07`, …). Cite the id, not the section number.
* Columns are `fact | value | evidence | status`. **Evidence must name a script or a ledger, not a
  memory.** If a number has no runnable source, its status is `unverified`.
* Status vocabulary, used strictly:
  * `settled` — measured, reproducible, and no known confound;
  * `bounded` — a negative with an explicitly named class or coverage it does **not** cover;
  * `open` — a live hypothesis;
  * `superseded` — was believed, later overturned (never deleted, so the error stays visible);
  * `unverified` — reported by the community or by a document, not reproduced here.
* **Append, never rewrite.** A corrected fact gets a new id and the old one is marked `superseded`
  with a pointer to its replacement. Deletions destroy the audit trail, which is the only thing this
  map is for.
* A lane that adds or changes a fact must add or update its row in the same commit.

---

## 1. Corpus and transcription

| id | fact | value | evidence | status |
|---|---|---|---|---|
| K-COR-01 | Book pages (slots) transcribed | 57 | `data/krisyotam_runes.txt`, `analysis/lane_191_*` | settled |
| K-COR-02 | Runes in the whole transcription | 13 136 | same | settled |
| K-COR-03 | Unsolved runes (book pages 0–54) | **12 956** | same | settled |
| K-COR-04 | Book page 55 | `AN END`, 85 runes, not ciphertext | slot 55 | **superseded by K-COR-19** — the page is ciphertext, solved by the rig |
| K-COR-05 | Book page 57 (slot 56) | `PARABLE`, 95 runes, **plaintext**, must never be scored as ciphertext | `analysis/lane_193*` rediscovered it unprompted at 53.8 % word validity vs ≤ 9.1 % everywhere else | settled |
| K-COR-06 | Sentence punctuation | `.` separates sentences; printed lines break mid-word, so line-based grouping is a layout artefact | `analysis/lane_199_parable_arithmetic.py` | settled |
| K-COR-07 | Word count and mean word length (see K-COR-22 for the current census) | 3 226 words / 4.07 runes (`-` only) or 3 344 / 3.90 (`.` also a separator) | `analysis/lane_197_word_repeats.py` | **superseded by K-COR-12** — both figures split words at line breaks |
| K-COR-08 | Two independent transcriptions agree on page range 0–49 | per-range delta **+0** | `analysis/lane_191_*` vs relikd chunks | settled |
| K-COR-09 | The "+232 tail" corpus discrepancy | book page 50 has no runes (numeral table), so later pages shift one slot; slots 40–52 = relikd's 3 008 exactly | `analysis/lane_191_*` | settled; **superseded by K-COR-24** — the delta is 0 at the current files |
| K-COR-10 | Community claim: 86 doublets, reproduced by two independent transcriptions | our count is **89** (85 inside lines + 4 across line breaks + 0 across page breaks) | `analysis/lane_189*` | `unverified` — see K-AUD-01 |
| K-COR-11 | The 57 slots are the 55 enciphered pages + `AN END` + `PARABLE`; the five solved pages are absent from every transcription | 12 956 + 85 + 95 = 13 136 = the whole corpus; word validity under all 58 affine maps over all slots peaks at 0.200 against a 0.538 control; a substitution-invariant scan finds minimum 5-8 violations of 24 positions across ~26 000 windows per page, with zero windows at <=2 | `analysis/lane_201_affine_sweep_wvr.py` | settled |
| K-COR-19 | AN END (slot 55) is **ciphertext**, not cleartext | `tests/validate.py` recovers 73.jpg as k_i = (p_i − 1) mod 29 over consecutive primes, shift-down, every `F` a candidate null: 7/7 expected words at −4.57. It is the **only known-plaintext pair inside the unsolved block**. Sharp consequence: that same prime-residue stream is excluded for the rest of the block at 63σ — its own mod-29 IoC × 29 is 1.0359 against the block's 0.99984 | `tests/validate.py`, `analysis/lane_214_arithmetic_streams.py` | settled |
| K-COR-12 | A line break splits a word and **carries no marker** in either transcription | proof is the solved page: `INSTAR T` + `UNNELING`, `OWN C` + `IRCUMFERENCES`, `TH` + `E`. Rule A (a line joins the previous line unless that line ends with a separator) returns the PARABLE's 20 tokens with **zero** single-rune artefacts. Corpus under rule A: **3 066 tokens, 12 508 runes, mean 4.080** (relikd) / 2 956, 4.231 (krisyotam). A tokeniser that breaks at every line break gives 3 518 tokens, mean 3.555, 14.35 % single-rune | `analysis/lane_205_corpus_segmentation.py`, `analysis/LANE-205-SEGMENTATION.md` | **superseded by K-COR-15** — the figures came from a rune list that dropped `ᚣ` |
| K-COR-13 | The two transcriptions are the **same rune stream**; only separator placement is an opinion | 12 508 runes in both, byte-identical (after ordering the relikd chunks by numeric page — lexicographic order puts `p15-22` before `p3-7` and misaligns everything downstream); token starts 3 066 vs 2 956, shared 2 956, Jaccard 0.964; single-rune positions 244 vs 230, shared 230, Jaccard 0.943 | same script | **superseded by K-COR-15** — same rune-list error; the stream agreement itself holds |
| K-COR-22 | **The token census, recomputed** — and the two numbers in circulation are both wrong | Four segmentations of the enciphered block: **rule A per slot 2 777 tokens / 4.665**; rule A whole file 2 764 / 4.753; rule A + single-rune merge 2 777 / 4.665; every line independent 3 316 / 3.907; relikd under rule A 2 913 / 4.509. None is 2 945 / 4.460 and none is 3 066, so those two came from different corpus states and contradict each other. The conclusions survive: single-rune tokens 89 of 2 777 = **3.205 %**, still inside the English band 2.52–3.22 %, so there is **no null-rune population**; and 4.665 is still longer than KJV 3.794, so length is still not evidence of a non-English register | `analysis/audit_unverified.py` | settled |
| K-COR-28 | **The code pages are one 256-byte payload, not a codebook** | the table is spread over three pages (66: 10 rows, 67: 13, 68: 9 = 256 cells) and its values are byte-indistinguishable from random: distinct **161** against the birthday expectation **161.9**, occupancy 95/92/49/14/6 against 94.0/94.4/47.2/15.7/3.9 (χ² = **1.47** on 4 df), entropy **7.170** bits against 6.99–7.31 for 200 uniform-byte controls. So the notation (K-COR-27) stands while the homophone reading does not: a chosen codebook would not match the birthday distribution this exactly | `analysis/lane_232.json` | settled |
| K-COR-29 | **The code pages carry the OutGuess payload of pages 49–51** — the project's first cross-artifact identification | the 256 values read out of pages 66–68 are the same bytes as `analysis/pp49_51/canon_256.bin`: **253 of 256 identical**, and all three disagreements are case-ambiguous glyph pairs (`1l`, `0l`, `3I` against `L`, `L`, `i`) differing by exactly **26**, the case step of the 60-symbol alphabet. So the base-60 reading is confirmed by an independent channel at p ~ 256⁻²⁵³, the book publishes the same 2048-bit blob twice (steganographically and openly), and the three disputed bytes are resolved in the code pages' favour. The `_decpref` variant is refuted again, 9 mismatches against 3 | `analysis/lane_235.json` | settled |
| K-COR-30 | **No transcription disagrees with another about where the doublets are** | canon (13 136 runes, 89 doublets) and relikd are identical to the rune and differ only in their delimiter alphabet, so they are one lineage; scream314, which carries 15 934 runes, agrees inside the 13 118 aligned pairs on all 89 doublets and contributes none of its own. Jaccard of the doublet masks 1.000 against both, zero discordant positions, against a shuffle null of 3.437 ± 0.162 % (z = −17.1). A merge committed before the first digitisation would be shared by all three, so this removes the careless-reading explanation and not the printed-page one | `analysis/lane_242_243.json` | established |
| K-COR-31 | **The printed pages avoid adjacent identical runes as well** — 10 such pairs in 1 236 runes (0.81 %) against the 3.45 % of a random stream | measured without OCR: glyph components per printed line on labels 45–50, normalised bitmap correlation for every neighbouring pair, baseline and letter-gap checks. The sensitivity control is what makes it count: the same comparison on non-adjacent pairs finds 73–108 same-rune pairs per page, i.e. 3.4 % of pairs, exactly 1/29. So the deficit is in the book, not in the transcription, and the 'transcriber merged the doubles' branch of K-OPEN-14 is dead. Loose end: the print shows 0.81 % where the transcription records 0.32 %, i.e. about six doubles per six pages that the transcription may have dropped, or six split glyphs miscounted | `analysis/lane_249b_pairs_null.py` | established |
| K-COR-32 | **The printed-pair detector's false positives are word crossings, not split glyphs** | all ten hits rendered: both halves are full-height glyphs (33–54 px wide, 113–115 px tall at 300 dpi), so the "one glyph cut in two" reading is dead; five of them sit 67–118 px apart, which is a word space whose marker dot was filtered out. With a letter gap of 6–23 px the printed same-word count is 12 in 1 236 runes (0.97 %) against 4 transcribed (0.32 %), or 10 with the stricter filter, so it is 10–17 and not a decimal. K-COR-31's conclusion holds: 0.97 % is still a third of 3.45 %. What it opens is that the transcription may have lost part of the doubles | `analysis/lane_252_pairs.json` | established |
| K-EX-24 | **The payload is opaque to every surface test** | no file signature at any offset (the single 0x99 is one byte of chance in 256), no text in any of the **512** case-ambiguous transcriptions (best printable share 104 of 256, longest printable run 5, zero variants with a run of 12+), none in eight reading orders, and its rune reading scores −7.3753 against a null of −7.4892 ± 0.1427 | `analysis/lane_233.json` | bounded |
| K-STAT-24 | **The doublet count is 86 in 12 901 pairs (0.6666 %)**, and 89 was an artefact | Recomputed at the current alphabet; the additive control reads 3.3732 % against the quoted 3.464 %. The 89 came from a hand-written rune literal that dropped Y (K-INST-11's failure mode), and K-STAT-13 had already corrected the count while K-STAT-02 still carried it. Nothing downstream moves: K-STAT-20/23 and K-COR-20 all rest on 86 | `analysis/audit_unverified.json` | settled |
| K-COR-24 | **The two transcriptions coincide rune for rune** — delta +0 | krisyotam 13 136 and relikd 13 136, streams identical, relikd chunks ordered by numeric first page (p0-2, p3-7, p8-14, p15-22, p23-26, p27-32, p33-39, p40-53, p54-55, p56, p57). K-COR-09's '+232 tail' is **zero** at the current files, so that number describes an older state and must not be quoted. The only remaining freedom between them is separator placement (K-COR-13) | `analysis/audit_pass2.py` | settled |
| K-STAT-25 | **The doublet deficit is homogeneous across word lengths** | Per-bucket rates 0.24, 0.69, 0.71, 0.60, 0.41, 0.65, 0.85, 0.57, 0.54, 0.33, 0.89 % for lengths 2–12, homogeneity χ² = **4.4 on 10 df** against the *pooled* share. The methodological point is the trap in it: testing each bucket against 1/29 gives χ² 235.5 on 10 df, which reads as heterogeneity and is not — 1/29 is the very rate the filter removes, so that statistic measures the deficit instead of its constancy. One filter strength at every length, as K-STAT-23's global coin requires | `analysis/audit_pass2.py` | settled |
| K-STAT-26 | **Repeated whole words stay under a within-word shuffle null** | 260 / 175 / 20 / 0 repeats at minimum length 1…4 against null means 267.9 / 184.3 / 17.0 / 0.5 and p95 284.1 / 201.1 / 27.0 / 2.0, the null shuffling runes inside each word so lengths and the monogram survive. The map's older 488 / 197 / 16 / 0 differ only because the segmentation did; the reading holds in both | `analysis/audit_pass2.py` | settled |
| K-COR-14 | The 256-entry code table is present **verbatim** (verified 32 × 8 = 256, 161 distinct — see K-COR-23 for the field statistics) in the relikd transcription (32 rows × 8 columns) and is what krisyotam replaced with its 18 `&` and 9 `$` placeholders | the entries are not decimal: first symbol ∈ {0,1,2,3,4}, second from a 60-symbol alphanumeric set (`0-9 A-Z` plus `a-w` without `f`); 161 distinct of 256, so not a permutation | `data/sources/relikd_p40-53.txt`, `analysis/LANE-205-SEGMENTATION.md` §4 | settled; feeds K-OPEN-07 |
| K-COR-15 | Correct corpus, after fixing the alphabet | **13 136 runes, 12 956 enciphered, 2 945 tokens, mean 4.460 runes/word, 2.99 % single-rune** | `analysis/lane_205_corpus_segmentation.py` | **superseded by K-COR-22** — the rune counts hold, but 2 945 / 4.460 does not reproduce under any of four segmentations; rule A gives 2 777 / 4.665, and the K-STAT-11 figure of 3 066 is a third, mutually inconsistent value |
| K-COR-16 | Doublet count | **86** of 12 955 adjacent pairs = 0.664 % — the community's number. Our earlier 89 came from positional counting over a stream missing `ᚣ`, so K-COR-10 and K-AUD-01 close in the community's favour | `analysis/lane_205_corpus_segmentation.py` | settled |
| K-COR-17 | Token lengths against English **registers**, not just the KJV | rune lengths per word: KJV 3.794, Mabinogion 3.845, Emerson 4.094, LP2 (breaks joined) 4.460, the known-plaintext PARABLE 4.750. Length is therefore not evidence of a non-English plaintext; what stays open is which register the nulls should use | `analysis/lane_210_register.py`, `analysis/lane_208_consensus_tokenisation.py` | settled |
| K-COR-25 | **The word markers are in the source, and the reconstruction matches them** | `data/krisyotam_runes.txt` uses `-` for a word break (**2 764**) and `%` for a slot (56); tokens read straight off the markers give **2 768 tokens / 4.681 runes / 3.107 % single-rune**, within 0.32 % of the rule-A reconstruction (2 777 / 4.665 / 3.205 %). So every word-level claim rests on a reconstruction that is now checked against measurement rather than assumed. Separator inventory: `-` 2 764, `/` 604, `.` 183, `&` 18, `$` 9, `7` 1 — the last four are still unidentified | `analysis/lane_227b_word_tokens.py` | settled |
| K-STAT-27 | **The doublet deficit is global, measured on separator-aware data** | 22 of 2 716 word-break pairs (0.81 %) and 64 of 10 239 word-internal pairs (0.63 %) repeat, against 3.45 % for an independent stream; the break relaxation is not significant (22 observed against 18.0 expected under the global rate, z = +1.06). This re-derives K-STAT-13 on the stream that keeps the `-` markers, which the earlier census did not | `analysis/lane_227_positions.json` | settled |
| K-COR-26 | **The census arithmetic is verified end to end** | 57 slots, 13 136 runes, 12 956 enciphered, slot 55 = 85, slot 56 = 95, and 12 956 + 85 + 95 = 13 136; the code table is 32 × 8 = 256 cells with 161 distinct entries, first symbols 0–4 and 59 distinct second symbols. The affine word-validity scan inside K-COR-11 is *not* recomputed and stays unverified | `analysis/audit_pass4.json` | settled |

## 2. Statistics of the ciphertext

| id | fact | value | evidence | status |
|---|---|---|---|---|
| K-STAT-28 | **IoC × 29 = 1.00203**, recomputed from the corpus | 12 956 enciphered runes; the 0.99987 the map carried does not reproduce and is retired | `analysis/audit_pass4.json` | settled |
| K-STAT-02 | Doublet rate (adjacent equal runes), whole corpus | **0.678 %** (89 / 13 135 pairs) | `analysis/lane_189*` | **superseded by K-STAT-24** — the count is 86 in 12 901 pairs and the 89 was the Y-deletion artefact |
| K-STAT-03 | Doublet rate for an additive-keystream control | **3.4532 % ± 0.1556** over 200 iid streams at the corpus length, so the quoted 3.464 % sits inside one sd and K-STAT-24's 3.3732 % is one draw, not the centre | `analysis/audit_pass4.json` | settled |
| K-STAT-04 | Doublet deficit is uniform across word lengths | 0.39–1.21 % in every bucket (lengths 3–9) against ≈3.4 % per-bucket nulls | `analysis/lane_194c_by_length.py` | settled; **superseded by K-STAT-25** — recomputed, with the correct reference |
| K-STAT-05 | Doublet deficit is **word-internal**, with only a mild relaxation at word seams | inside words 0.693 %, across a boundary 1.001 %, ratio 1.44, null median 1.00 / p95 1.17 / max 1.30 → p < 0.005 | `analysis/lane_194_word_position.py` | **superseded by K-STAT-13** — the null compared against random text, not against the corpus's own arrangement |
| K-STAT-13 | The doublet deficit is global, not localised at word boundaries | inside words 0.634 % against 0.767 % at seams, ratio 1.21, while 200 permutations that keep token lengths and separator positions and permute only the runes allow 0.83-1.27 — not distinguishable. K-STAT-05 compared against random text rather than against the corpus's own arrangement, which turns a global deficit into an apparent local one. The global deficit itself (86 doublets against ~3.4 % chance) is untouched | `analysis/lane_207_word_stats.py`, `analysis/lane_207_word_stats.json` | settled |
| K-STAT-15 | The monogram is uniform to within 0.06 %, and the statement's own sampling error is 0.00057 | 13 136 runes: IoC × 29 = 1.00197, bias-corrected 0.99984; Monte-Carlo null from 4 000 flat corpora of the same length is 1.00213 ± 0.00057. The estimator is biased upward by (N−1)/n, so the null is measured, not assumed — an analytic guess put the sd at 0.0175, thirty times too loose | `analysis/lane_211_monogram_bound.py`, `analysis/lane_211_monogram_bound.json` | settled |
| K-STAT-16 | Every one of the 55 enciphered pages is individually flat | per-page IoC × 29 against a per-page Monte-Carlo null: worst |z| = 2.13 across 55 tests, expected maximum near 2.83, Bonferroni bar 5.3. A monoalphabetic page would read near 1.5 (|z| in the hundreds), so no page uses a weaker cipher | `analysis/lane_212_page_uniformity.py` | settled |
| K-STAT-17 | No repeated 8-gram, and no repeat longer than chance | longest repeated substring 6 runes (positions 6555, 12950) against 5–6 in 20 rune permutations; zero 8-grams occur twice. So the key is not reused anywhere in the book, no page is transcribed twice, and Kasiski has nothing to work with | `analysis/lane_213_repeats.py` | settled |
| K-STAT-18 | T7 is a null-choice artefact | ac1 = 0.380 (z = +3.6) and rho1 = 0.267 (z = +2.6) against the uniform null are the whole of the evidence; under the encoder null the six statistics give p = 0.126, 0.487, 0.745, 0.347, 0.068, 0.200, and the dispersion statistic T7 was stated on matches the smooth null at p = 0.74. Eighteen looks leave nothing standing, so T7 is no longer the book's unexplained structure | `analysis/lane_195_t7_ordering.json` | **superseded by K-STAT-22** — the retiring p-values were read from the `uniform_W` column, i.e. the null of a *different* statistic, and under the encoder null T7 reads p = 0.0040 |
| K-STAT-19 | No two pages share a keystream | over 1 485 page pairs, IoC × 29 of c_A − c_B at equal offsets reads **1.15658** against a uniform null of 1.15632 ± 0.00127 (z = +0.2) and 1.2392 ± 0.1156 for the shared-key prediction at the same lengths. So AN END's fresh stream at index 0 is that page's property, and the unsolved pages run one stream continuously | `analysis/lane_215_shared_key.py` | settled |
| K-STAT-20 | The doublet deficit is 17σ, homogeneous, and specific to the unsolved block | 86 doublets in **12 901** adjacent pairs; the uniform null at the corpus length is 446.3 ± 20.8 (z = −17.32) and a **within-page permutation** null is 446.9 ± 20.6 (z = −17.53), so it is not a frequency artefact. Per-page counts are **Poisson(1.56) with a maximum of 5 and no second mode**, so it is one homogeneous mechanism, not a mixture of filtered and unfiltered pages. The solved pages of the same book give 49 against 61.9 (z = −1.65), so the book's own cipher machinery does not do this. The raw count has been in the map since K-STAT-02/13; what is new is the permutation null, the homogeneity, and the mechanism exclusions below | `analysis/lane_219_doublets.py`, `analysis/lane_219.json` | settled |
| K-STAT-22 | **T7 is not a null-choice artefact** — the p-values that retired it came from a different statistic's null | lane 195 carries three nulls: `uniform`, `uniform_W` (definition W, the 60 within-word doublets) and `encoder`. The retiring numbers 0.126/0.487/0.745/… are the **`uniform_W`** row, compared against the S-definition statistic ac1 = +0.380. Under the encoder null that statistic reads **p = 0.00398**, and under the smooth-spline null 0.002 (df 3/6) to 0.019 (df 12). T7 therefore stands at **2.2–3.5σ** and the earlier "T7 is dead" reading is withdrawn. The smooth-null caveat survives in a different form: the amplitude needed to reach ac1 = 0.38 costs disp 145 ± 72 against the observed 15.9, so a smooth rate cannot produce it | `analysis/lane_195_t7_ordering.json`, `analysis/lane_195_t7_ordering.py` | settled |
| K-COR-20 | The suppressed pairs were **not** neutralised by insertion, by a fixed increment, or by a word-level rule | insertion would have to turn each AA into an ABA, but ABA pictures stand at **441 against 446.7 expected** (z = −0.25), so there is no compensating excess at all; "on collision step to the next symbol" would pile ≈ 360 into one transition and the largest cell carries **29 against 15.3** (z = +3.3); and the rule is not lexical — within words **64 of 10 179** (z = −15.59, a lexical rule demands 0) and across boundaries **22 of 2 722** (z = −7.55, a lexical rule demands 93.9). What survives is a re-draw of the colliding symbol from the remaining 28 | `analysis/lane_220_aba.py`, `analysis/lane_221_transitions.py`, `analysis/lane_223_boundary.py` | settled |
| K-STAT-23 | **The filter is one global biased coin** — agnostic to position and to symbol, retention 0.193 ± 0.038 | Position: no residue class mod 2…12 carries the survivors (m = 5 → 18/20/22/15/11, p = 0.378; the best of the sweep is m = 11 at p = 0.033 uncorrected over 11 tests), and the word-start and distance-from-word-start profiles are at expectation, so the tempting 1/(5·29) = 0.00690 against the observed 0.00667 is chance. Symbol: the 86 survivors spread over the 29 runes exactly as random placement does (largest 7 against a null of 7.0 ± 1.1, p = 0.635; χ² p = 0.540). With K-COR-20 and K-EX-17 this is the complete description the ciphertext allows. Two consequences: it *validates* the soft-suppression model Campaign XVIII was built on instead of leaving it a guess (its 0.83 is 0.6σ from the measured 0.807, so nothing downstream needs re-running), and it kills the one reading that would have leaked plaintext — a filter merely skipped where the plaintext doubles needs p_i = p_i−1 *and* k_i = k_i−1, about 9 survivors, not 86 (25σ away) | `analysis/lane_224_doublet_positions.py`, `analysis/lane_225_self_transitions.py` | settled |
| K-STAT-29 | **The first rune of a word is not privileged**, and the map's χ² does not reproduce | first-rune IoC × 29 = **1.0084** against 1.0026 interior, ratio 1.006; the first-versus-interior χ² is **29.9 on 28 df** (p ≈ 0.36, dead centre), not the 58.0 and the 'p = 0.100' the map carried | `analysis/audit_pass4.json` | settled |
| K-STAT-31 | **English in runes has 3.19 % doublets, not the 6.6 % of the Latin alphabet** — and the book's one cleartext page reads in runes | `data/kjv.txt` transliterated into Gematria gives 94 825 doublets in 2 972 737 pairs; the fold of TH, NG, EO, IA, IO, AE into single glyphs halves the letter rate, so every earlier "English would show ~6 %" prior in this project was off by a factor of two. The Instar parable (corpus segment 56, 95 runes, "PARABLE LICE THE INSTAR TUNNEL NG TO THE SURFACE WE MUST SHED OUR OWN …") holds 1 doublet against the control's 3.0 expected — and its single doublet is the **NN of TUNNEL**, the page's only adjacent equal letter: a faithful transcription predicts 1 there, a merge at the 0.81 rate the deficit implies predicts 0.19, so the page favours faithful transcription 5.3 : 1 (EXP-243B-CLEARTEXT) | `analysis/lane_242_243.json` | established |
| K-STAT-32 | **The external lag-5 law is an artefact of its null** | RiskAverseTech/cicada-ioc reports a within-word lag-5 excess (102 against 71) as one of the book's three laws; here the effect "reproduces" against a within-word shuffle (82 against 56.0 ± 7.2, z +3.61) but decays monotonically from lag 2 (z +5.40) and dies at lag 6 (−0.38), and the observed lag-2 rate is 3.45 % = 1/29 exactly. The null is circular: shuffling a word's own runes can only produce a repeated pair in a word that already has one, which the book avoids, so the null sits at 2.57 %. Against the global-shuffle null that keeps word lengths every lag 2–12 lies within |z| ≤ 1.63 | `analysis/LANE-254-EXTERNAL-LAWS.md` | established |
| K-STAT-33 | **The external lag-6 affine relation does not reproduce** | c = 24 − 2c′ gives 45 hits against 41.5 ± 6.1 (z +0.57), and the best of the 841 affine constants reaches 63 where the mean is 42.3 — the expected maximum of 841 draws. No affine echo to build a decoder on | `analysis/LANE-254-EXTERNAL-LAWS.md` | established |
| K-STAT-07 | Word-position χ² = 58.0 is noise | the recorded statistic does not reproduce: measured 29.9 on 28 df, and the conclusion is stronger than claimed | `analysis/audit_pass4.json` | **superseded by K-STAT-29** |
| K-STAT-08 | Repeated whole words do not exceed the null | 488 (minlen 1, null 490), 197 (2, null 199), 16 (3, null 12, p95 19), 0 (4, null 0) | `analysis/lane_197_word_repeats.py` | settled; **superseded by K-STAT-26** — recomputed; the older counts differ only by segmentation |
| K-STAT-09 | Monogram distribution | flat; no frequency attack | `analysis/CONTINUOUS-FORMULATION-RESULTS.md` §§1–4 | settled |
| K-STAT-10 | Word validity of the ciphertext (16 785-word rune lexicon, len > 2) | **1.1 %** vs random-stream null median 0.9 % / max 1.3 %; solved plaintext controls 52–88 % | `analysis/lane_193*` | settled; **flagged** — the 16 785-word lexicon it rests on is not in the tree, so the number cannot be rechecked by anyone until the lane is re-run against a stated word list |
| K-STAT-12 | Single-rune tokens | **2.99 %** of LP2 tokens, against KJV 2.52 %, Emerson 3.22 %, Mabinogion 3.17 % — indistinguishable from prose, so there is no population of null runes | `analysis/lane_210_register.py` | settled |
| K-STAT-11 | **7.96 % of ciphertext tokens are a single rune** (244 of 3 066); the solved PARABLE page has **0 of 20** | spread over the alphabet in proportion to the monogram: observed/expected 0.54–1.61, χ² = **28.0 on 28 df** exactly, i.e. *no* privileged null rune; positions are identical in both transcriptions (K-COR-13), so it is a property of the text | `analysis/lane_205_corpus_segmentation.py` | **superseded by K-STAT-12** — 7.96 % was the `ᚣ`-deletion artefact |

## 3. Structural conclusions about the mechanism

| id | fact | value | evidence | status |
|---|---|---|---|---|
| K-STR-01 | Word boundaries are preserved by the cipher | `-` separators are word boundaries; the first rune of a word carries no structure; no word-level transposition of runes | lanes 192 / 194a | settled | bounded — two nulls pass (first rune ratio 1.007, whole-word repeats under the null), but they cannot show that the *cipher* preserved a boundary: the plaintext lengths are unrecoverable (K-COR-17) |
| K-STR-02 | The cipher substitutes **position by position inside words** | combination of K-STR-01, K-STAT-06, K-STAT-08 | lanes 192–197 | settled | bounded — the conjunction of three now-verified nulls; its one direct test is blocked by the same length excess |
| K-STR-03 | The doublet deficit is mechanism-side, not key-side | a soft anti-repeat rewrite sets the doublet rate regardless of how the keystream was built; the same conclusion is upstream's R10/R12-D1 retraction | lane 194c + upstream R10/R12-D1 | settled | settled, and stronger than stated — this is arithmetic: with c = p + k for k independent of p, P(c_i = c_i+1) is exactly 1/29 for any plaintext and any key law, so no key-side property can give 1/150 (K-EX-18 is the same proof) |
| K-STR-04 | No word-level codebook | K-STAT-08, with a planted codebook scoring 30 vs null p95 19 (power demonstrated) | lane 197 | settled | settled — K-STAT-26 recomputes clean, and the planted-codebook control (30 against a null p95 of 19) is located in lane 197 |
| K-STR-11 | **The Parable arithmetic is verified from our corpus**, with both traps named | The three sentences sum to **1259** (LIKE THE INSTAR TUNNELING TO THE SURFACE), **1031** (WE MUST SHED OUR OWN CIRCUMFERENCES) and **1229** (FIND THE DIVINITY WITHIN AND EMERGE); product 1 595 277 641; the product is *composite by construction*, so the sacred-prime reading can only attach to the reversal 1 467 725 951 (prime) or to the three sums individually (all prime). Two traps are load-bearing and neither is in the usual telling: the heading PARABLE belongs to no sentence and is worth exactly **449**, which is the whole gap between the page total 3968 and the target 3519; and CIRCUMFERENCES is **thirteen** runes, so a twelve-rune cut moves a 53-valued S into the last sentence and yields 978/1282. The exhaustive control over 4 valuations x all 3-way contiguous splits finds **0** matches, so the correspondence is the sentence reading and nothing looser. Lane 199 computed the integers first; what is new here is the derivation from the corpus with the traps, and that the ledger no longer disagrees with this table | `analysis/lane_227_parable.py`, `analysis/lane_227.json` | settled |
| K-STR-05 | The plaintext PARABLE's three sentence sums are prime (1259 / 1031 / 1229) and the product's reversal is prime | product = 1 595 277 641; all-prime triple is 1-in-352 for prose of that size | `analysis/lane_199_parable_arithmetic.py` | **superseded by K-STR-11** — the ledger carried it as *unverified* while this row said "settled (arithmetic)", and the register exposed the disagreement; now re-derived from the corpus with both derivation traps made explicit |
| K-STR-06 | That arithmetic does **not** extend to the enciphered pages | recomputed: **0 of 55** enciphered pages have every sentence sum prime, over 219 sentence sums of which 14.6 % are prime (the map's 0 of 53 is the same verdict on a slightly different page set) | `analysis/audit_pass4.json` | settled |
| K-STR-13 | **There is no prime-sum habit at word scale**, and the cross-language gap is arithmetic, not design | LP2 reads 619 of 2 928 = 21.1 % prime-summing words against 15.7 % length-standardised English (+8.0σ), but the within-block shuffle — every word length and the monogram held fixed — reproduces it at 615.0 ± 19.0, z = **+0.21**. The reason it looks real: every Gematria value is an odd prime, so a word of even length sums to an even number and cannot be prime unless it contains ᚠ = 2, which makes the per-length rates alternate between ~0 % and 30–40 % in LP2 *and* in English | `analysis/lane_229.json` | settled |
| K-STR-09 | **The mechanism is determined in shape: one global biased coin**, retention 0.193 ± 0.038, agnostic to position, symbol, word length and word boundary | Upstream's R48-M1 recorded ≥ 4 constructions producing 86 doublets and indistinguishable — true while the count was the only statistic. The joint census separates them: insertion would force ~360 extra ABA pictures and there are none (441 vs 446.7, z = −0.25); a fixed increment would pile the survivors into one transition (largest cell 29 vs 15.3); a lexical rule would leave across-boundary pairs at chance (they are suppressed, 22/2 722, z = −7.55); a positional schedule would concentrate them in one residue class (m = 5: 18/20/22/15/11, p = 0.378); a per-symbol exemption would concentrate them on a few runes (χ² p = 0.540). What the census does *not* fix is the purpose, nor whether the re-draw is in the cipher or in the transcription (K-OPEN-14) | `analysis/lane_219.json`, `analysis/lane_225.json` | settled |
| K-STR-07 | ≥ 4 mechanisms reproduce the doublet statistic equally well, and none is preferred by the data | upstream R48-M1: ≥ 4 constructions give 86 doublets at N = 12 956 and are indistinguishable | upstream round 48 | settled upstream, not reproduced here | **superseded by K-STR-09** — true while the doublet count was the only statistic; the joint census separates the four |

## 4. Classes excluded, and the bound that comes with each

| id | class | bound / bar | evidence | status |
|---|---|---|---|---|
| K-EX-01 | One-time pad / uniformly random keystream | ciphertext-only entry is information-theoretically closed; no statistic can open it | OTP theorem; `LP2-PLAN…` §11 | bounded (unavoidable) |
| K-EX-12 | Any additive keystream whose monogram is that of human-language text | c = p + k mod 29 with p ⟂ k forces the ciphertext monogram to be their convolution. Convolving the book's register with an English key predicts IoC × 29 = 1.0130 at the weakest; the corpus reads 0.99984 ± 0.00057, so the class is **excluded by mechanism at ≥ 23σ** (KJV keytext +32σ, Mabinogion +34σ). No further keytext is worth fetching or sweeping. Does not touch a keystream that is already uniform (hash/PRNG) or a non-human-language keytext | `analysis/lane_211_monogram_bound.py` | settled |
| K-EX-13 | Number-theoretic keystreams, plain additive, both signs | 16 generators, 4 survive the flatness prefilter (`n`, `n^3`, `index*prime`, `φ(n)`); the primes themselves read IoC × 29 = 1.0359 (z = +63), π(n) +15, σ(n) +10, n² +1694, prime gaps +3558, τ(n) +6020, n! +48903, so they are discarded before decoding. The four survivors decode to noise: −7.471 against −7.476 for the same stream shuffled, readable −4.24 | `analysis/lane_214_arithmetic_streams.py` | bounded |
| K-EX-14 | Arithmetic keystreams **with** the interrupter mechanism | closed by search, not by a heuristic: the rig's own beam (`solve.find_interrupters`, the one that recovers AN END) over 440 page/stream combinations gives best −6.768 and nothing above −5.5, readable being −4.24 | `analysis/lane_217_interrupter_beam.py` | settled |
| K-EX-15 | Hash-expanded keystreams from book-grounded secrets | 107 secrets × 3 expansions (chain, counter KDF, digest-as-base-29) × 3 hashes × both signs = 1 926 streams, symbols by rejection so the stream is exactly uniform: best screened −7.002, the expected maximum of 1 926 noise draws (noise −7.4 ± 0.1), full decodes −7.46. Bounded — the constructions are exhaustive, the secret list is not | `analysis/lane_218_hash_streams.py` | bounded |
| K-EX-02 | Simple substitution, Vigenère (all periods), autokey, chain addition | excluded by IoC + doublet + word-structure constraints | upstream ledger; our K-STAT-01/02 agree | settled |
| K-EX-03 | Additive running key over ~200 texts, skip-aware, both signs, both atbash, all offsets | closure is **by exhaustion of ~200 texts**, not by mechanism: a correct running key decodes to −4.45…−4.70 while wrong texts sit at −5.75…−5.88 (power 95–98 %) | upstream R10/R12-D1 + R26-B (partially run) | **superseded by K-EX-12** — closed by mechanism at 23 sigma, not by trying texts |
| K-EX-04 | Word-level codebook | K-STR-04 | lane 197 | settled |
| K-EX-05 | glibc `random()%29`, state-generation 0, full key space | 2³² = 4 294 967 296 seeds; best −13.0298 against bar −12.0602; 0 hits | lane 198 | bounded |
| K-EX-16 | glibc was swept with a decoder blind to the deletion class | K-EX-05 closed the full 2^32 with the keyskip instrument, whose power on the deletion class measures 0.000 (lane 196). The exact V-DELETE DP runs at 4–7 k seeds/s, so a full-range vdelete sweep costs ~200 h; it is now running for glibc with a checkpoint. Until it lands, 'glibc is excluded' covers keyskip and periodic deletions only | `analysis/lane_gpu_twooffset.py` | bounded |
| K-EX-06 | PHP `mt_rand` under three reductions of standard MT seeding (drift decoder) | 378.9 M seeds, best −4.7842 vs readable −4.24, 0 flags | lane 186 | bounded |
| K-EX-07 | PHP's **actual** `mt_rand()%29` stream (mt_srand seeding + `RAND_RANGE` scaling), both eras | 6 lanes × 12–30 M seeds, best −4.78…−4.80, 0 flags; parity vs `php-cli 8.5.4` bit-exact (0/20 000 mismatches) | lanes 188/190, running lane | bounded, coverage partial — see K-OPEN-04 |
| K-EX-08 | CPython 2.7 `random` stream (integer seeding object) | kernel parity 0 vs CPython; plant recovered 8 192/8 192; full 2³² sweep started | lane 198/199 specs + `parity_py27`/`plant_py27` | open, in progress |
| K-EX-09 | TeX-era timestamp seeds (vdelete era) | best −3.4801 against bar −3.4302 → below the bar; 0 flags crossing | `analysis/tex_vdelete_era.log` | bounded |
| K-EX-10 | Word-level and first-position structure variants (acrostic, per-word keystream reset) | K-STAT-06/07 | lane 194a | settled |

| K-EX-19 | **Any statistic computed on pointwise alignment, once the skip rule is real** | Their measurement: a tableau/transition-table statistic reads z 34-42 on a planted stream and falls to **z 1.2** with the 81 % skip rule applied. So power, not the key space, is what the rule destroys — and the same argument runs backwards on our side: negatives from decoders that assume pointwise `c = p + k` (plain and drift screens) do not bound the key space while the skip rule is unmodelled. Only skip-aware instruments (keyskip, V-DELETE) carry information, and their silence is consistent with a wrong key *or* a wrong model | `data/sources/EXTERNAL-pnotisdev-2026-12-11.md` | bounded |
| K-EX-20 | Arithmetic and hash keystreams **with** the skip mechanism | The first two families closed with 1:1 alignment (K-EX-13/15) were unsound in principle once K-EX-19 landed. A planted control fixes the scale: the *same* ciphertext made with a hash stream and the 0.807 filter reads **−6.69/−6.88** under the rigid decoder and **−3.995** under the skip-aware beam — exact recovery — with a foreign stream at −7.37. Re-decoded with that beam: 16 arithmetic generators × 2 signs give best **−7.124** against a null max of −7.165; 1 065 hash decodes give best **−7.080** against an *expected* noise maximum of −7.063. Both at chance. Bound: the hash patch covers chain expansion, sign −1, first 900 runes — counter/digest29 at full length and sign +1 are still only covered by the unsound rigid nulls | `analysis/lane_226_skip_strict.py`, `analysis/lane_226_hash.json` | bounded |
| K-EX-22 | **The block-linear (Hill) class, and the page-16 square as its key** | the first class excluded **without running a decoder**. For a fixed 5×5 matrix over Z29 on non-overlapping blocks, every output symbol is a non-zero linear functional of the block, so P(repeat) is 1/29 whatever the key: encrypting KJV-in-runes (12 956 runes) with 200 random invertible matrices gives **445.5 ± 28.2** doublets (min 367) against the measured **86**, z = −12.8. The direct decode agrees: the square mod 29 (det 10, invertible) scores **−7.4718** at its best orientation against a random-key null of −7.4955 ± 0.0159 whose max is −7.4590, i.e. an ordinary key. Bound: `c = M·p` with one fixed matrix over the whole block; a per-page key, or a keyed *permutation* of the alphabet, is not covered | `analysis/lane_228b_hill_doublets.py`, `analysis/lane_228_hill_square.py` | bounded |
| K-EX-17 | The chain / differential class | if c_i = c_i−1 + p_i then the first difference *is* the plaintext. Its monogram reads IoC × 29 = **1.0266** against the ~1.7 a language needs, its quadgram score is −7.463 (noise), and the second difference is flatter still (1.0026). The model also fixes the doublet rate to the plaintext frequency of rune F, demanding **0.0067 against 0.022** for English (~12σ). Both signs, both orders | `analysis/lane_222_chain.py` | bounded |
| K-EX-18 | **Any keystream independent of the plaintext, as the block's direct keystream** | for c = p + k with *any* plaintext, P(c_i = c_i+1) is exactly 1/29; the book gives 1/150. So glibc, MT19937, PHP, hash chains, primes, totient and the arithmetic families are excluded **by mechanism, not by search**, and no choice of seed inside them can move the doublet rate (K-STAT-20). Two escapes and they are not equivalent: (a) an output step that depends on the plaintext and consumes the stream, which desynchronises a fixed-seed scan after ≈ 29 runes — the mean of the geometric(1/29) waiting time to the first collision — so a straight scan can never show more than a few dozen correct runes, and its silence is *explained* rather than unlucky; (b) a mechanism where the ciphertext depends on its own previous symbol. Additive sweeps stay meaningful only if the filter turns out not to consume | `analysis/lane_219_doublets.py`, `analysis/lane_219.json` | bounded |

## 5. What is still alive

| id | hypothesis | why it survives | cheapest decisive test | status |
|---|---|---|---|---|
| K-OPEN-01 | A pad or key stream generated from something outside the book (external object, event stream, physical source) | no sweep can reach it; the OTP bound (K-EX-01) does not exclude it | source-artifact hunt for the PDF/TeX/PS original (K-EXT-01) | open |
| K-OPEN-02 | A decoder-blind construction: the true key exists but every beam scores it as noise | upstream R47: with the **correct** key, beam recovery is 0/40 under deletion / silent / two-layer variants, while keyskip is 40/40 | rebuild the decoder around the construction (V-BACK / C11 / C13) | open — highest-value |
| K-OPEN-03 | Running key over texts the ~200-text sweep did not contain | R26-B never covered all pages, some texts were 404s, `R12-C2` never ran | re-run with a verified keytext corpus | open |
| K-OPEN-04 | The unconsumed part of the PHP/PRNG key space | upstream: R28-L4's 25 cells were **never run**; PHP tier coverage ≈ 0.06 % of 2³² | GPU sweep of the L4 queue | open |
| K-OPEN-05 | T7 — clustering of long inter-doublet gaps | r = +0.380, p = 0.0010 (independent check 0.00025); it is the only measured structure with no generative explanation | ordering-sensitive statistic with a smooth-heterogeneity plant | **reopened as K-OPEN-14** — superseded by K-STAT-18, which K-STAT-22 in turn withdraws |
| K-OPEN-06 | A transcription error at gpos 9877 | flagged for oracle (D vs M, prior 5.3:1 for D) | re-read the master image at that position | open |
| K-OPEN-07 | The silent pages: 5 × 5 magic square (page 16), code pages (66–68) | purpose never established, but all of it is now measured. **The square** is verified as printed (K-STR-12) and its one cryptographic reading is dead: as a Hill key it decodes to noise and the class is excluded by the doublet census at every key (K-EX-22). **The code pages are not three tables but one 256-cell payload** — 80 cells on page 66, 104 on page 67, 72 on page 68 — written in a base-60 byte notation (K-COR-27/28) and it is the same 2048-bit blob OutGuess extracts from pages 49–51 (K-COR-29). It is no elementary stream (K-EX-25) and it does not read as a keystream under the measured filter (K-EX-26). What remains is what the 2048 bits are *for*, and that question needs a hint from outside the book | compare against the remaining OutGuess payloads; look for the payload's provenance in the 2012–2014 release archives | open, narrowed four times |
| K-OPEN-15 | The 256-byte payload as the block's own keystream | **measured and null.** The payload is `canon_256.bin` (K-COR-29), and Campaign XVIII already ran it skip-aware: 4 variants × 2 signs × 2 atbash × 55 pages, best **−6.756** against a noise maximum of −6.82, 0 hits, plus a period-256 key over the whole corpus. Lane 234 adds that it is no elementary stream either — totient 18 of 256 and primes mod 29 21 of 256, both exactly the expected maximum of a 256-offset search, and prime/totient bytes and the constants at chance. Bound: the corrected three bytes were not re-run; they change 3 of 256 key positions | `analysis/campaign18_skip/RUN-payload-skip.log` | bounded |
| K-EX-25 | **The payload is no elementary stream** | totient (the AN END key) 18 of 256 symbols, primes mod 29 21 of 256 — both exactly the expected **maximum** of a 256-offset search (mean 8.8, sd 2.9, so the max of 256 draws is ≈ 18); prime and totient bytes 4–5 of 256; π, e and φ digits 15–19 of 256 in three encodings; no 16-bit length field in either endianness | `analysis/lane_234.json` | bounded |
| K-EX-26 | **The three corrected bytes change nothing** | Campaign XVIII's negative was measured on `canon_256.bin`; re-running the same skip-aware beam on the payload the code pages give yields **−6.732** against **−6.744** (difference +0.012, same page 15, sign −1, atbash on), and the period-256 corpus reading −7.242 against −7.232 at beam width 64. Confirm bar −5.5: neither reads | `analysis/lane_236.json` | bounded |

| K-OPEN-08 | A second layer (two-layer construction) | upstream R48 keeps `V-TWOLAYER` (C13) explicitly undone | implement C13 | open |
| K-OPEN-09 | Recovering the solved pages' skip structure | they are the only place where plaintext and ciphertext are both known with their skips, i.e. the best direct test of the anti-repeat filter; they are absent from the transcriptions and must be transcribed from the page masters (lane 185's segmentation machinery exists) | named route, not attempted | open |
| K-OPEN-10 | A global alignment search for the deletion class (upstream C11) | the only route for a mechanism upstream cannot rule out; ceiling 0.590 per word, but it needs a beam/DP over (ciphertext position, keystream position) and cannot be turned into a keystream re-map, so it runs at CPU speed rather than GPU | lane 204 numbers + upstream R48 | open, costed |
| K-OPEN-11 | What the 244 single-rune tokens (K-STAT-11) are: inserted filler, or spurious separators left by the margin | they cannot be plaintext one-letter words — English has 1.5 % of tokens of one letter and the solved page has none; they carry no rune preference (χ² = 28.0 on 28 df); dropping them is the better repair (TVD 0.1065 vs 0.1192 for merging them forward) | remove them and re-run the word-level instruments (lane 193 WVR, lane 204 ceiling) to see whether any bar moves; or read the page masters at a handful of the agreed positions | **superseded by K-STAT-12** — there is no null-rune population to explain |
| K-OPEN-12 | The visible tokenisation is **not** the plaintext word division (or the plaintext is not English) | after the segmentation repair the tokens are still **0.63 runes longer** per word than English encoded into runes (4.346 vs 3.721), with a systematic excess from length 6 upward. Under a boundary-preserving substitution the token lengths *would* be the plaintext word lengths, and they are not | a second class of inserted material exactly two runes long; or a non-English register check (upstream R36 registers) against the corrected distribution | **superseded by K-COR-17** — the gap was against the KJV alone |
| K-OPEN-14 | **What produces the 5.2× suppression of adjacent equal runes** — a retry in the cipher, or a transcription that merged a doubled glyph? | Reopens K-OPEN-05, which K-STAT-18 had closed on a misread null. The census cannot separate the two, because both produce the same count; it can only bound the mechanism, and K-COR-20 leaves a re-draw from the remaining 28 as the only survivor of insertion, increment and lexical rules. The two readings predict different things: a transcription loss makes the block ≈ 360 runes longer than the transcription and misaligns every decoder at those points, while a cipher-side retry consumes the stream and is exactly the desynchronisation K-EX-18 describes | read the page masters at the positions where a doubled rune either is or is not drawn — the same transcription job K-OPEN-09 and K-OPEN-13 already need, so one pass answers three questions | open |
| K-OPEN-13 | The 492 bare line ends: which of them are word boundaries | not decidable from token lengths: the two transcriptions place separators almost identically (union adds 4 boundaries over 2 941, lane 208), and no mixing fraction α ∈ [0,1] makes LP2's length distribution look like English while the PARABLE control demands α ≈ 0 (lane 209) | read the page masters at a sample of the 492 positions, or decide them on the decoder side | open |

> **Evidence added (lanes 242–243).** Chased as far as the data allow without a working glyph counter. Two of the three ways to decide it are now spent: an in-tree transcription that merged doubles against another is excluded (K-COR-30, Jaccard 1.000), and the automatic glyph census does not calibrate — raw component counts land at 234 / 214 / 243 against the code pages' truth of 160 / 208 / 144, and the merge pass at 152 / 158 / 133, so the predicted +360 runes cannot be measured this way (`analysis/lane_242_glyph_count.py`). Still open, with two named routes: a template-matching or OCR pass that reproduces 160 / 208 / 144 within 2 %, or a by-eye count of adjacent identical glyphs on ~10 printed lines at 400 dpi — 0–2 doubles in 300 pairs means the transcription is faithful, 8–10 means it is not.

## 6. Generator coverage ledger (what of the key space has actually been walked)

| id | generator family | coverage | best vs bar | status |
|---|---|---|---|---|
| K-GEN-01 | glibc `random()%29`, gen 0 | **2³² = 100 %** | −13.0298 vs −12.0602 | done (lane 198) |
| K-GEN-02 | glibc, other state-generation conventions | 0 % | — | open |
| K-GEN-03 | PHP standard MT, three reductions | 378.9 M seeds | −4.7842 vs −4.24 | done (lane 186) |
| K-GEN-04 | PHP actual `mt_rand` stream | ≈ 40–48 % of two timestamp eras (running) | −4.78…−4.80 | in progress |
| K-GEN-05 | CPython 2.7 MT (`init_by_array`, 2³² object) | 0.75 % and climbing (2 slices of 6) | −4.80 | in progress |
| K-GEN-06 | TeX (vdelete era) | ≈ 92 % | −3.4801 vs −3.4302 | in progress |
| K-GEN-07 | Upstream's panel-gated S2 (Py2.7 `pair`/exact) | 52.054 % under mixed instruments, 0 crossers | 7.3071 vs 7.6342 | partial, upstream |
| K-GEN-08 | Upstream R28-L4 queue (25 cells: PHP twists, glibc variants, bash/Perl tails) | **0 %** | — | open |
| K-GEN-10 | **What the coverage above can and cannot mean** | K-EX-18 applies to every row in this table: an independent keystream fixes P(c_i = c_i+1) at 1/29 and the book reads 1/150, so a straight-seed scan over any of these families can only be right if the block's generator has no consuming output step. If it has one, a scan desynchronises at the first collision (geometric(1/29), mean 29) and reports noise for every seed — which is exactly what all of these rows observed. The rows are not wasted, but their silence no longer has to be read as 'the key is elsewhere': it is equally consistent with 'the decoder shape is wrong' | `analysis/lane_219_doublets.py`, K-EX-18 | **new constraint** |
| K-GEN-09 | Generator streams in the aggregate (upstream R48-M1) | ≈ 8.2 × 10¹¹ streams walked, 0 hits, 60 near-misses ≤ 11 runes | — | bounded |

## 7. External artifacts and documents

| id | artifact | what is known | status |
|---|---|---|---|
| K-EXT-01 | The book as a rendered PDF/JPEG set | machine-rendered, no text layer; page masters available locally; recovery of the *source* (PS/TeX/PDF) is the highest-value external door | open |
| K-EXT-02 | Community claim: every page carries an OutGuess payload | foreclosed: the shared 1 417-byte prefix is reproduced by a blank control (lanes 70, 94) | settled |
| K-EXT-03 | Payload as meta-parameters (`canon_256.bin`, pp49–51) | contested bytes resolved from master images by ink-height calibration; `canon_256.bin` stands, the `_decpref` variant refuted; the mod-29 stream is unambiguous over 32 variants | settled (lane 185) |
| K-EXT-09 | **The code pages arbitrate the contested payload bytes** — for the seven cells where ink decides | of 34 renderings in `analysis/pp49_51`, `canon_256.bin` (identical to `p256_00.bin`) is closest at **253 of 256**, and the mismatch spectrum runs 3, 4, 5, 6, 7, 8, 9 in strict order of how many contested offsets a variant flips — so at 25, 165, 175, 182, 199, 215 and 237 the independent channel confirms the ink-height verdict, and `canon_256_decpref.bin` is refuted again at 9. Bound: the three cells where the two channels still differ are *not* decidable this way (K-EXT-10) | `analysis/lane_237.json` | bounded |
| K-EXT-11 | **The masters refute `canon_256.bin` at all three contested cells** | at offsets 45, 50 and 246 the glyph is a **bare vertical bar — no foot (so not capital L), no dot (so not lowercase i)** — while the same rows print an unambiguous footed `2L`. canon's readings `L`, `L`, `i` are therefore wrong, and the live values are the I-or-l readings **{78 or 107}, {18 or 47}, {198 or 227}**. Read by eye at 400 dpi, because the campaign's classifier had already shown that capital I and lowercase l are drawn identically; the discriminator that works is the foot | `analysis/pageimg/z_r03.png`, `analysis/pageimg/q_b8.png` | settled |
| K-EXT-12 | **The PDF page index is not an address** | PDF 67 is confirmed as the code table (community 66.jpg) by content, but PDF 58 is a short-line page with a decorative initial where the label 57.jpg names a long rune page, and PDF 34 carries no numeral grid where 16.jpg does — so no constant offset relates the two numbering schemes, and band counting collapses a dense rune page into one band at 200 dpi. Any master-reading task needs a content-based index (segmentation plus glyph counting) before it can address a position | `analysis/lane_241.json` | bounded |
| K-EXT-13 | **The page index exists and it is the identity** — page p of the masters is (p−1).jpg, so PDF 67 = 66.jpg, PDF 17 = 16.jpg, PDF 58 = 57.jpg | the 75 published page images were fetched and matched to the 75 renders by a normalised 48×48 signature and a Hungarian assignment: 68 of 75 land on the identity with a positive margin, and all seven exceptions are PDF 2–9, the ceremonial front matter, where they form a permutation of that block. Two anchors are decided by structure rather than similarity — PDF 58 reproduces the band-height ratios of 57.jpg (1 : 0.140 : 0.230 against 1 : 0.136 : 0.228, while 59.jpg gives 1 : 11.8 : 5.8) and PDF 67 reproduces the six-band ratio vector of 66.jpg to the third decimal. **This unblocks any position-addressed work**: K-OPEN-06's flagged glyph, K-OPEN-11's 244 single-rune tokens and K-OPEN-14's merge question can now be read off a page instead of guessed | `analysis/lane_245_pageindex.json` | established |
| K-EXT-14 | **No public lab reports a solve as of 2026‑12‑11**, and the four ledgers read converge on the same fingerprint | Dukotah/cicada3301 is this project's framing; Leo‑Y‑Zhang/LiberPrimusAnalysis (September 2026) reaches the same statistics and the same conclusion that only a chain cipher reproduces them, which is our K-EX-18 family, already excluded; Pitchfork-and-Torch/liber-research burns eight families in 2026‑08 plus transposition passes on onion ranges, all NULL_ATTACK; RiskAverseTech/cicada-ioc paused 2026‑11‑01 with 84 sections and no plaintext. Nothing to import except the two laws checked in K-STAT-32/33 | `analysis/LANE-254-EXTERNAL-LAWS.md` | established |

> **Decided (lane 249).** The transcription branch is closed: the print itself holds 0.81 % adjacent identical pairs against the 3.45 % a random stream carries (K-COR-31), measured by bitmap correlation with a same-rune sensitivity control that fires at exactly 1/29 at distance. What remains open is only the mechanism — K-STR-09's global biased coin, retention 0.193 — and its decoder-side consequence K-EX-18.

> **Correction (lane 245).** This row is superseded. "No constant offset" was inferred from two pages that did not look like what their labels were expected to show — PDF 34 was compared against 16.jpg, which the identity mapping never claims, and PDF 58 was read as a short-line page while 57.jpg is its structural twin. The order is the identity outside the front matter (K-EXT-13), so the missing index is not missing any more.
| K-EXT-10 | **The payload is ambiguous across eight readings, and the masters cannot narrow it** | the contested list is ten cells, not seven: offsets 45, 50 and 246 (cells `1l`, `0l`, `3I`) were never adjudicated, all three differ by exactly **26** — the A→a step — and the campaign's own calibration measures the printed bare stroke at **8 px wide, 67–68 px tall whether it is called I or l** (*"a property of the printed page, not a limit of the classifier"*). All eight readings are valid byte strings with 161 distinct values, so nothing in the data prefers one; the skip-aware decode is invariant across the pair tested (K-EX-26) | `analysis/lane_239.json` | settled |
| K-EX-27 | **The payload is no modulus and no published 2048-bit object** | as a big integer it is 2048 bits with the top bit set but its low byte is 0x50, so it is **even** and cannot be a modulus; against the three rsahex onion objects it agrees at **3, 1 and 1 bytes of 256** in either direction. The only in-tree occurrence is analysis/round18/L5-payload/payload_resolved.bin, byte-identical | `analysis/lane_238.json` | bounded |
| K-EX-28 | **The payload is not a rigid cyclic key** — period 256 is excluded | a periodic key of period L leaves the plaintext's coincidence rate at lag L whatever the key is, so K-OPEN-15's reading can be tested without the key or a decoder: exact profile over all 13 040 lags by FFT autocorrelation, 40 shuffles. Lag 256 gives IoC×29 = 0.98897 against a null of 0.99396 (z = −0.10), and 512 / 1024 / 2048 / 4096 give −0.69 / +1.82 / −0.33 / −1.64. Bounded, and the bound matters: if the anti-repeat filter consumes keystream on a collision, the alignment shifts about every 29 runes and periodicity dies, so the drifting version is untouched and the known-plaintext alignment on the totient page stays the route with power | `analysis/lane_256_period.json` | bounded |
| K-EXT-04 | `HINTS-NEVER-USED.md` list (2012 P.S. number, wisdom/foolishness files, missing primes in the telnet connection, trailing-space anomalies, onion cookie hashes, maps) | an inventory of untouched hints; nothing in it is closed by us | `unverified` |
| K-EXT-05 | The PARABLE audio precedent (`761.mp3` ID3 tags, 2013) | the parable first appeared in ID3 metadata of a guitar track a year before the book | `unverified` |
| K-EXT-07 | `pnotisdev/cicada3301` — a much larger parallel campaign on the same question | Updated 2026-10-21, generated from its own registry: **56 families excluded, 33 partly, 3 untestable at LP2's effect size, 8 open, 0 candidates surviving whole-section verification**. Its corpus line is ours to the rune (*"LP2 … 12,956 runes"*). Two facts matter for us: it states the anti-repeat property as *"the anti-repeat rule suppresses **81 %** of would-be repeats"* — our 80.7 %, derived independently — and its Rust `kscreen` engine already scores keystreams under **both** anti-repeat models. So K-STAT-20 and K-EX-18 are re-derivations of a known effect, not discoveries, and no lane of ours should spend time re-establishing the suppression. It also carries the decoding-side mirror of K-EX-18: *"with a skip-on-repeat cipher even the right key gives two valid readings … at 6-7 % of positions on English; a greedy reader without language checks loses sync after 21-125"* | `data/sources/EXTERNAL-pnotisdev-2026-12-11.md` | settled |
| K-EXT-08 | The page masters, and the one image-based test of the merge hypothesis | Their `work/doublet_audit.py` correlates adjacent glyph bitmaps on the original scans — the right design — but its threshold does not separate the classes: doublet similarities run 0.844-1.000 (median 0.994) against a highest non-doublet of **0.953**, so the value that fires is the fallback 0.860 and its **372 image doublets are an upper bound, not a count**. The signal they did not tabulate is the *direction* of count disagreement: of 57 lines off by a glyph, **47 have fewer** glyphs in the image and only **10 more** — merging requires *more* — and in those 10 the highest adjacent similarity is 0.617-0.932 against 0.98-1.00 for a real doublet, i.e. no doublet signature. Verdict: the merge reading gets no support from either test, and OCR under-segmentation confounds the majority direction so it is not refuted outright | `data/sources/EXTERNAL-pnotisdev-2026-12-11.md` | settled |
| K-EXT-06 | Cicada's own signed messages (key `7A35090F`) | the only channel through which a true external pad could be published | open, passive watch |

## 8. Instruments, bars and calibration (so a later reader can trust or refute a negative)

| id | instrument | state | evidence |
|---|---|---|---|
| K-INST-01 | Book-length scorer (`lp.score`, readable ≈ −4.24, noise ≈ −7.25) | calibrated: plants recover at −2.5…−4.8; a wrong-key sweep sits at −7.3 | multiple lanes |
| K-INST-02 | GPU drift-aware decoder (W = 4, supp = 0.8129, r ≤ 2), four generator families | parity gates pass (php 0/20 000 mismatches, py27 = 0); plants recovered | lanes 188/190/198 |
| K-INST-03 | Round-19 nine-register panel (`grind27`) | **eight of nine rows reproduce bit-exactly** from Gutenberg R19 corpora + the frozen Welsh substitute; CY's R19 input (4b3fd926, 524 561 B) is lost, so the 64/64 gate is unreachable | `analysis/round27/P1-engine/PANEL-RECOVERY-2026-12-11.md` |
| K-INST-04 | Consequence of K-INST-03 | V1 = 55/64, V2 planted = bit-exact; R27-S2 must **not** be resumed from its parked checkpoint; adopt panel-R36 (bars 4.394 / 4.717) | same document + upstream `round36/GATE-CHANGE.md` |
| K-INST-13 | **The scored scale, measured — and why the readable bar is not a decryption test** | KJV transliterated into runes (1 986 runes) reads **−4.018**; forty random rune streams at the same length read **−7.497 ± 0.063**, max −7.367. The caveat is the useful part: the *ciphertext* of page 05, a simple shift/atbash page, already scores **−4.979**, above the −4.24 bar this project calls readable, because such a cipher leaves the letter structure the quadgram model reads. So a bar is meaningful only across score *distributions*, never on its own — which is why the better lanes compare distributions | `analysis/calibrate_scorer.py` | settled |
| K-INST-05 | Rune sums / primes (Miller-Rabin, deterministic below 3.3 × 10²⁴) | calibrated against the PARABLE: reproduces 1259 / 1031 / 1229 and the prime reversal | lane 199 |
| K-INST-06 | Power of our own decoder, measured per construction class | 200 trials, z vs 1024 nulls, bar z>5: **keyskip1 1.000**, keyskip2 0.265, **del2/del3 0.000**, free012 0.005, layer_sum 1.000, **layer_k1 0.000**, **vback 1.000**, **vdelete 0.000** | `analysis/lane_196_power_audit.py/.json`, lane 196 | settled |
| K-INST-07 | The two instruments fail on disjoint classes | our drift decoder scores vback at power 1.000 (z +11.3) where upstream's beam recovers the correct key 0/40; conversely upstream's panel gate covers registers and constructions (vdelete) that we score at 0.000 | lanes 196 + upstream R47 | settled |
| K-INST-08 | `del_k` (every k-th keystream rune discarded) is decidable, not blind | generating the consumed sequence (`lane_driver` spec field `gap`) takes power 0.000 -> **1.000**: plant recovered at rank 1 of 8192 for k = 1/2/3, z +65 | `analysis/lane_202_gap_family.py` | settled |
| K-INST-09 | The deletion class (`vdelete`, power 0.000) carries a strong signal but no cheap decoder | ceiling with the true alignment **0.590** of words read as English subsequences; the per-word shortcut scores the true key 0.100 against a null median 0.113 (91/120 nulls at or above truth), because per-word freedom multiplies the null faster than it helps the truth | `analysis/lane_204_vdelete_probe.py`, lane 204 | settled |
| K-INST-10 | A sweep flag is not a candidate: flags must be decoded before they are counted | the tex vdelete-era sweep raised **70** screening flags and its best raw score (−3.4801) sits above the plain scorer's readable level, yet decoding all 70 gives readability **−6.188** against **−6.264** for random same-family keys (English ≈ −2.2; the DP reproduces the sweep score at −3.4729). The trap is that the bigram DP manufactures TH/THE-shaped fragments, so the decoded noise reads plausible at a glance | `analysis/lane_206_flag_decode.py`, `analysis/lane_206_flag_decode.json` | settled |
| K-INST-11 | Six scripts still carry rune literals that drop Y, none feeding a recorded claim | `lane_172`, `lane_175`, `lane_178`, `lane_183`, `round20/N1/control`, `structure_analysis` omit U+16A3; the ledger cites none of them, so no recorded verdict depends on the defect, but a rerun would repeat it — new lanes take the alphabet from `lp.gematria` only | audit | bounded |

## 9. Audit flags — community claims, adjudicated

Seven statements were in circulation and quoted here without ever being settled. They are now
decided against a specific measurement each, and the adjudication lives in the ledger with its
reason. Two of them matter more than the others: **K-AUD-01 is a case where the folklore was
right and we were wrong** (86 doublets, not our 89), and **K-AUD-07's premise fails** — the file
it names does not exist in this repository.

| id | claim in circulation | verdict | why |
|---|---|---|---|
| K-AUD-01 | "86 doublets, confirmed by two independent transcriptions" | **confirmed** | 86 in 12 901 pairs (K-STAT-24) and both transcriptions carry the same stream (K-COR-24). Our recorded 89 was the Y-deletion artefact — the community number should have been trusted over the local one |
| K-AUD-02 | "PRNG and hash-key ciphers are excluded" | **true only in the narrow reading** | as a *direct* keystream every plaintext-independent source is excluded by mechanism (K-EX-18); as a *coverage* claim it is false — glibc's other state conventions (K-GEN-02) and upstream's 25-cell queue (K-GEN-08) are unswept |
| K-AUD-03 | "the big-book running key method gets dumber as the book grows" | **true, but it is not an exclusion** | the maximum of wrong-key scores rises with the number of offsets, which is why bars must grow with the corpus. The running-key class is closed by mechanism instead (K-EX-12, ≥ 23σ) |
| K-AUD-04 | "the 0.66 % doublet rate must be designed to suppress repeats" | **confirmed, with two corrections** | rate 0.667 % (K-STAT-24), homogeneous across word lengths (K-STAT-25), agnostic to position and symbol (K-STAT-23). The suppression is **global, not word-internal** (K-STAT-05 → K-STAT-13), and the transcription-merge alternative gets no support (K-EXT-08) |
| K-AUD-05 | "AI/ML will crack it" | **withdrawn as unfalsifiable** | it predicts nothing that could fail, and what it assumes is absent: an ML search needs structure to optimise, and the OTP bound (K-EX-01) with flat monogram and flat bigrams (K-STAT-15, K-STAT-23) leaves none at first or second order |
| K-AUD-06 | "the magic square / code pages are decorative" | **split verdict, and neither artifact is unmeasured now** | the code table is a byte notation with a homophonic 256-code layout (K-COR-27), which is more structure than decoration implies but still proves no purpose; the square is verified as printed (K-STR-12) with its Hill reading excluded at every key (K-EX-22). "Decorative or non-cryptographic" survives without being proved. Both stay under K-OPEN-07 |
| K-AUD-07 | "`SOLVED-PAGES.json` records each solved page's plaintext *and* its method" | **premise fails twice** | the file exists in neither `data/` nor `analysis/`, and the transcriptions contain no solved page at all (K-COR-11). The pairing is done from the annotated corpus, which is what `tests/validate.py` does when it re-derives the five known solves |

## 10. Unknowns that gate everything else

| id | unknown | why it matters |
|---|---|---|
| K-UNK-01 | Whether an external pad exists at all | if it does, no internal sweep can succeed, and the only path is K-EXT-01 / K-EXT-06 |
| K-UNK-02 | The exact construction (additive vs deletion vs silent vs two-layer) | it decides which decoder is even powered; upstream measures 0/40 for a correct key under the wrong decoder |
| K-UNK-03 | The plaintext language/register of the unsolved pages | all our nulls are English-register; a non-English plaintext would weaken them (upstream R36 added GREEK/HEBREW/NORSE registers for this reason) |
| K-UNK-04 | Whether T7 (K-OPEN-05) reflects the generator or the book's typography | it is the only structure left with no explanation, so it is also the only internal lead |

## 11. The page-16 square, measured — and the class it kills

The square had been quoted for a decade and never checked. It is now read out of the corpus
markdown (the source of record) and cross-checked against the 2025 community transcription,
which is **identical**:

    434 1311  312  278  966
    204  812  934  280 1071
    626  620  809  620  626
   1071  280  934  812  204
    966  278  312 1311  434

Every row, column and both diagonals sum to **3301**; the total is **16 505 = 5 × 3301**; the
grid is symmetric under 180-degree rotation; it holds **13 distinct values** between 204 and
1311. The layout as printed is *not* the symmetric grid that circulates in secondary sources:
one web summary offered a square of 620/626/653/671/686/809 values whose columns give 3235 and
3433 and whose diagonals give 3403 — it is fabricated, and it would have poisoned any test built
on it (K-STR-12).

**The one cryptographic reading, and why it is dead.** Twenty-five integers over a 29-symbol
alphabet is a 5×5 Hill key, and Hill was in none of the excluded lists. Reduced mod 29 the
matrix has determinant 10, so it is invertible and usable. Two measurements:

1. **Without a key.** For a fixed matrix on non-overlapping 5-blocks, every output symbol is a
   non-zero linear functional of the block, so P(repeat) is 1/29 whatever the key is.
   Enciphering KJV-in-runes at corpus length with 200 random invertible matrices gives
   **445.5 ± 28.2** doublets (min 367, max 515) against the measured **86**: z = −12.8, and no
   key in 200 lands near 86. The class is excluded by the census alone — the first class in the
   project killed without running a decoder.
2. **With the key.** Four orientations (M, Mᵀ, M⁻¹, (Mᵀ)⁻¹) at five block phases: best
   **−7.4718**, against a 200-key null of −7.4955 ± 0.0159 whose **maximum** is −7.4590. Readable
   is −4.018 and noise −7.497, so the square's matrix reads as an ordinary random key, and 13 of
   200 random keys do better.

What that leaves: the square is not the block's Hill key, and no block-linear map can be. The
non-linear readings — the 25 numbers as a code, a pointer table, a keystream selector, an
instruction — are untouched by this and remain under **K-OPEN-07**.

## 12. What the sacred-prime theme does and does not buy

The theme is not folklore: the author demonstrably computes with the valuation. The PARABLE's
three sentences sum to **1259 / 1031 / 1229**, their product is **1 595 277 641**, and the
product's reversal is prime — exact to the digit, with two traps in the derivation (K-STR-11).
So the question is not whether primes matter to this book, but where, and that is now a
measured list rather than an opinion.

| scale or construction | measurement | verdict |
|---|---|---|
| sentence sums per page | 0 of 55 pages have every sentence sum prime; 219 sentence sums, 14.6 % prime | nothing (K-STR-06) |
| word sums | 619 of 2 928 = 21.1 % against 15.7 % length-standardised English, but the within-block shuffle reproduces it at 615.0 ± 19.0, z = +0.21 | nothing — it is a length/parity artefact (K-STR-13) |
| page rune counts | 14 of 55 prime against 10.2 expected, z = +1.20 | nothing (K-STR-14) |
| page total valuations | 5 of 55 prime against 5.9 expected, z = −0.41; 695 of 1 000 length-preserving shuffles at or above the observed 5 | nothing (K-STR-14) |
| prime-indexed self-key, four constructions × two signs | best −7.4551 against a matched null (same primes, random phase) of −7.5039 ± 0.0190 whose max is −7.4498 | excluded (K-EX-23) |
| prime-residue keystream, `(prime_i − 1) mod 29` | it is the **solve of AN END / 73.jpg**, and its own IoC × 29 = 1.0359 against the block's 1.00203 | excluded for the rest at 63σ (K-COR-19) |
| prime-step transposition | a permutation keeps the text's own adjacency statistics, and a permuted stream measures 446.9 ± 20.6 doublets against the observed 86 | excluded by the census, no experiment needed (K-STAT-20) |
| doublet positions / gaps | 3 prime positions of 86 against 10.2 expected (z = −2.4); gaps prime 21 of 85 against 20.1 | noted, not claimed — that is the expected maximum over eight prime statistics (K-STAT-30) |

What it *does* give, and this is the part worth keeping:

1. **A proven property of the author's toolkit.** Valuation arithmetic is in the book, verified.
2. **One confirmed use of primes as key material**, and it is on the only page whose plaintext we
   hold: AN END is enciphered with consecutive-prime residues mod 29. The open question is
   therefore not "are primes used" but "why there, and what stream does the other 55 pages use",
   which points at the external-pad branch (K-OPEN-01), not at a second arithmetic scan.
3. **A warning instrument that generates false positives by construction.** Every Gematria value
   is an odd prime, so a word of even length sums to an even number and cannot be prime unless it
   contains the rune worth 2. Any statistic on sums therefore has hard parity structure, and any
   "sacred prime" finding that does not standardise by length is measuring the length
   distribution. That is how the folklore around this theme survives, and it is now written down
   where the next reader will trip over it.

What would put primes back on the table is not a new scan but a different object: primes as a
**pointer scheme** into the code pages (K-OPEN-07), or as a seed for a second-stage expansion
rather than a residue stream — and the second of those is already bounded by K-EX-15 and K-EX-21
for every book-grounded secret we have.

## 13. The repeat deficit: what it is, what it costs, and what can and cannot be decoded

Section 2 records that the block suppresses adjacent repeated runes by a factor of five (K-STAT-20).
That suppression turned out to be the most informative single fact in the book, and this section is
the working summary so that a later reader does not have to rediscover it.

**Shape.** It is lag 1 and nothing else: 104 adjacent equal runes against 462.9 expected from
shuffling each page's own runes (ratio 0.225, z = −16.95), while every lag from 2 to 25 sits at ratio
1.00 and the book's own Vigenère pages are flat (ratio 0.719, z = −1.06). So about three quarters of
the runes that would have repeated their predecessor were replaced, and nothing else about the
stream was touched (K-STAT-21).

**Cost.** A repair is not a cosmetic detail. On 1 096 runes of this book's own decrypted text,
encrypted with a 13-rune key and then repaired at the observed rate, key recovery falls from 0.616 of
the plaintext to 0.059, and the key from 8 of 13 slots to none (K-COR-53). That is the quantitative
reason the twelve-year public record, and this map's own earlier negatives, contain no solve: every
keyed attack searched a landscape the encoder had already scrambled.

**The repair is invertible.** If the encoder wrote something else instead of a rune equal to its
predecessor, then the plaintext at that position is what the *previous* written rune implies:
p = c(i−1) − k(i). A decoder offering both branches recovers a repaired page completely - 13 of 13
key slots and 0.808 of the plaintext on the simulation above, where the naive decoder recovered 0.059
(K-COR-54). If the mechanism is instead a *transcription* merge, the plaintext there is lost and the
stream has still moved on; that decoder exists too and its own round trip drifts by a rune at each
merge, scoring 0.229 against the kept runes, which is why the text alone cannot decide between them
(K-COR-61; K-OPEN-14, which wants the page images).

**What the model closes, and what it does not.** With the repair inside the decoder: the AN END
totient stream and the prime stream decrypt nothing, at any number of draws eaten per repair (0 to 3),
any phase, either sign (K-COR-56, EXP-303); the eight authenticated clock timestamps, as MT19937,
SHA-256 and drand48, decrypt nothing (K-COR-60). What it *does not* close is any repeated key: six
local searches, including exact log-sum-exp EM, fail to recover ciphertexts this model itself
generated, because a repair shifts the key phase and a free repair branch lets a decode out-score the
true key (K-COR-57, K-COR-59). So "page X is not Vigenère" from lane 291 is a statement about that
search, not about the book - the map marks it bounded and this section is why.

**Certificates, because scores lie.** The rune-bigram score ranks but does not certify: a page with no
decipherment outscores the book's own Vigenère page (K-COR-50). Lexicon coverage with two-letter words
does not certify either, and a four-gram letter model has a margin of −0.05 (EXP-293, EXP-294). What
certifies is a decode carrying *adjacent* dictionary words from the corpus's own English: the koan
page gives five adjacent pairs and a fourteen-rune phrase, and every noise candidate in fifty-eight
pages gives zero (K-COR-55).

**What is left, in this order.** (1) Sweep the build window with the two-draw decoder instead of the
straight scan the earlier sweeps used - the pipeline exists and costs one dynamic program per seed per
page (K-OPEN-18). (2) Exhaustive search over keys of length four to six, where the repair makes local
ascent useless but enumeration is still finite (K-OPEN-19). (3) A crib: any phrase known to sit on a
page turns the repair into a nuisance parameter instead of the central unknown. (4) The page images,
for K-OPEN-14 and for the whole glyph-census chain (K-OPEN-09, K-OPEN-13).

## 14. Three things the map did not know: where the suppression lives, how fine the period search really was, and what a six-rune key costs

**The suppression is blind to words.** The lag-1 deficit had two candidate authors and they disagree
about one thing — whether words exist. A redraw on the symbol stream sees only runes; a spelling rule
of the kind runic writing uses for its geminates lives inside words and would say nothing about the
junction between two. Splitting the corpus's 13 815 lag-1 adjacencies on that line settles it: inside
words 107 equal pairs of 13 084 where the pages' own monograms give 451.13 (ratio 0.2372, z −16.49),
across the 731 word junctions 6 of 25.17 (ratio 0.2384, z −3.89). The same ratio to the third decimal
on a sample four times smaller, and flat per rune as well — every frequent rune sits between −4.0 and
−3.5 sigma of its own expectation, so the redraw does not care which rune repeated (K-COR-68,
EXP-324-ANATOMY). Both facts are exactly what the repair model of section 13 assumes and neither had
ever been shown. The merged-glyph reading is boundary-blind too and is not touched by this; it is dead
on its own round trip (K-COR-61).

**The older periodogram was the weak one.** The lag-coincidence spectrum could only see whether
`c_i == c_i+d`. For a periodic key the whole difference `c_i − c_i+d` is key-free at every multiple of
the period, so the chi-square over all twenty-nine classes is a strictly more sensitive periodogram on
the same pairs — and the repair's dilution of alignment can be charged against it explicitly. Power
first: the book's own cleartext, enciphered with a period-13 key and put through the same repair, cut
to the corpus's own length, reaches 574.8 at d = 13; the permutation null over the same 299 lags (400
shuffles keeping every page's monograms and length) has median 53.4, 95th percentile 62.8, maximum
79.0. The corpus's largest value is 59.9 at d = 11, family-wise p = 0.125, with 49.7, 48.2, 46.3
behind it — the smooth tail of a null and not a peak (K-COR-69, EXP-325-DIFFSPEC). So no period from
2 to 300, and this time the silence has a measured sensitivity: the test is ten times finer than the
corpus's maximum.

**The next key length was a wall — and the wall was the wrong one.** 29⁶ = 594 823 381. The first estimate
put a page at 31 hours, and it came from a screen that pooled twenty windows from several pages at six
phase shifts: it measured pooling, not enumeration (EXP-326-SIXCOST). The per-page prefix screen of lanes
318/319 costs a fixed handful of operations per key, and timed before the corpus was touched it runs at
387 732 keys a second — 25.6 minutes for one page's whole key space, 24.7 hours for the fifty-eight pages,
about six under seven shards, each measured at 213 000–223 000 keys/s under contention (K-INST-17,
EXP-340-RATE). Lane 340 is therefore walking the space now, sharded by page, with lane 319's gate: the same
code is run over a page generated from a known six-rune key, and the result counts as a negative only if
that key survives the screen. Five-rune keys are at page 48 of 60 (control at rank 1), four-rune keys are
closed (K-COR-64).

## 15. What is running, and what each run settles

Three lanes are in flight, and each is written down here with the gate that makes its silence mean something,
because a negative without a gate is the failure mode this map keeps correcting.

**Short repeating keys, five and six runes (lanes 319, 340).** The gate for the five-rune lane is a page made
from a known five-rune key, which comes back at rank 1 and is recovered at 0.956 of the plaintext; for the
six-rune lane the same question was answered in a minute rather than half an hour by scoring a known key
against six million random ones — the true key scores −8.4554 where the random keys average −14.6959 with a
maximum of −9.6440, so its rank is below 297 of 594 823 381 against the KEEP of 300 (EXP-341-SIXGATE). A
negative from either lane closes "the page is a repeating key of that length under the repair", and nothing
else: it says nothing about a key of seven runes, about a key that changes per page, or about the repair
itself being absent.

**The deletion class over a PRNG family (glibc now, tex next).** Gate: a corpus-length plant enciphered with
the family's own stream and 18.7 per cent of its runes dropped is recovered at rank 1 of 4 096 — glibc
−2.7965, py27 −2.8176, tex −2.8031 — and the result is judged against a bar computed from the instrument's
own cells (all-cell null −3.5827 ± 0.0167, bar −3.429 at z_N 9.07 for 2³² cells), not against a Gaussian
five (EXP-336-VDELETE-PLANT, EXP-337-VDELETE-GATES). A negative here closes "the pad is `random()%29` of
glibc, or the build window's seconds as tex's seed, under a deletion of up to four per window", over the whole
seed range — and it is the one lane that could actually produce a decryption, which is why it also carries the
stop rule: the queue halts the moment a family ends above its bar.

**What none of them settles.** No lane in flight tests a pad the book does not contain traces of, and the
block's flat monograms and flat bigrams leave nothing else to search: K-COR-69 closed every rigid period to
300, K-COR-64/65 closed repeating keys to four runes, K-COR-66/67 closed the page's own line and the image
bytes, K-COR-70 closed the book's own text as a running pad. If all three come back empty the honest summary
is narrower than "we are stuck": it is that the searchable space around this block is now walked, and what is
left is outside it — an external pad, the images, or a construction nobody has proposed yet.

---

## 12. Delta since 11 December: the mechanism, and what it reopens

Appended, in the style of the rest of the map: the rows below are the load-bearing facts from lanes
200–520. Sections 1–11 above state the position as of lane 199 and are **not** rewritten.

| id | fact | value | evidence | status |
|---|---|---|---|---|
| K-INST-129 | the drop machinery is model slack | read with their printed keys, 03.jpg needs **1** dropped key rune in 394 and 14.jpg **0** in 319, where five shuffles need 34–62 | `lane_509_doublets.py` | settled |
| K-INST-130 | the missing doublets are the unsolved blocks' alone | solved 11/355 = 3.10 % (z −0.36), cleartext 2.46 %, unsolved 88/12 985 = **0.678 % (z −17.3)** | same | settled |
| K-INST-132 | the corpus **repairs** a repeat, it does not delete a rune | retention 0.197 against the independent 0.193; the rival filtered-key reading predicts 3.36 %, 26× too many | `lane_508_skip_rule.py` | settled |
| K-INST-136 | a repair cannot be inverted deterministically from ciphertext and key | no gate of that form can work; the class is closed | `lane_510_gated.py` | settled |
| K-INST-138 | the repair mechanism is inverted **exactly** | Viterbi over phase, repair allowed only where `c_i == prev_c − k[j] + k[j+1]`, prior 0.028: recovery **1.0000** on six plants | `lane_514_repair_hmm.py` | settled |
| K-INST-139 / 143 | the repair-aware search reaches six, eight and twelve | hit 1.00 at 95 s / 178 s / 447 s; text recovery at twelve 0.842 is an unrotated-decode floor | `lane_515_repair_search.py` | settled |
| K-INST-140 | the coincidence screen is dead under the repair model | with the true key supplied it scores 0/6 and 0/10 — the repair removes exactly the events it counts | `lane_516_coincidence.py` | settled |
| K-INST-141 | the negative medians were **not** an artefact of the null | a segment-preserving null gives +0.2669 against the shuffle's +0.2675; under the repair decoder the top blocks sit **above** their nulls | `lane_517_matched_null.py` | settled |
| K-INST-142 | repeat suppression is real but overdispersed | pooled 0.1965 over 56 blocks, χ² 301.1 on 55 dof, Spearman +0.150, range 0.107–0.691, sharp boundary at the unsolved run | `lane_518_retention.py` | settled |
| K-INST-128 | no twelve- or fourteen-rune repeating key under the complete mechanism | 12 median −13.2615, 14 median −13.1958; all five top blocks lose to their own shuffles | `lane_503_corpus.py` | settled |
| K-INST-119 / 125 | the cheap search's reach | 12/14 at 256 restarts, 15 at 1024, 17 at 1024 (hit 1.00, 432 s); 18 not at 64 | `lane_503_em_climb.py` | settled |
| K-INST-123 | no self-key family | chain addition lags 1–8 and plaintext autokey lags 1–2, both signs: 2 240 tests, max excess +0.1848 where genuine cleartext gives +0.4267 | `lane_504_selfkey.py` | settled |
| K-INST-124 | no candidate is a number list | 54 of 56 twelve-rune candidates, 22–29 distinct runes, top-ten share 0.532–0.682 | `lane_505_register.py` | settled |
| K-INST-127 | no near miss among the stored candidates | 142 candidates, longest shared run with the book's cleartext = **0** | `lane_506/507` | settled |
| K-INST-134 | the GPU deletion sweep was testing a rejected construction | `lane_gpu_twooffset.py` is V-DELETE; stopped at 15.5 % of 2³², best −3.4623 against bar −3.4164 | `lane_gpu_twooffset.py` | settled |
| K-INST-135 | the payload is not the AN END page's keystream | one 4-rune match under `b%29` at offset 153 dies under the other three mappings | `lane_512b_payload_stability.py` | settled |
| K-INST-147 | the **stream** decoder is exact | 1.0000 on four fixtures after two local fixes: the quadgram table is oldest-rune-first (measured 2.08 nats of separation against 0.35 reversed), and a repaired position takes the stream rune **advanced by its own repair** | `lane_519b_stream.py` | settled |
| K-INST-148 | the periodic decoder does not share that off-by-one | 1.0000, zero wrong positions at key lengths 6 and 8 on lane 513's encoder | `lane_519e_check.py` | settled |
| K-INST-149 | the reopened branch's six families are the real generators | glibc and drand48 against libc, MT19937 against 1791095845, Java against `seed_sweep/ref.py`, py27 against CPython's C module, ANSI against arithmetic; the py27 seeding was wrong until this check | `lane_520b_familycheck.py` | settled |
| K-INST-150 | the reopened branch has an instrument with measured power | a genuine encipherment reads **−11.37** per window at recovery 1.0000; 200 wrong seeds read −13.88 median, −13.75 max; 0.07 s/seed/page | `lane_520_families.py` | settled |
| K-OPEN-18 | K-EX-18's exclusion of plaintext-independent keystreams is **withdrawn** | the doublet deficit is a repair signature, so a raw PRNG stream plus the repair rule produces it too; the generator branch is open again | `map-ledger.jsonl` | open |

Two consequences that a reader of sections 1–11 would otherwise miss:

* **The body is a different instrument from the prologue.** Five independent differences (doublet
  suppression 5×, no bare F at −14σ, no short period, a different role for the interrupters, and
  solved pages that repair nothing) mean solved pages calibrate transcription and instrument parity,
  **not** the body's mechanism. A negative measured on 03/04 does not transfer to the body without
  saying so.
* **The search space is now named.** Entry is through the key space, and the key space is
  filtered/repairing streams, not uniform OTP: the corpus is statistically distinguishable from
  uniform (Δc leaking on repair positions) and the plaintext survives enciphering. What is left is
  the generator families under the repair rule (lane 520, running), the phase-continuity question
  across page boundaries, and the external doors (source PDF/TeX, the code pages, the images) that no
  rune-stream instrument can see.

**One optimisation that does not pay, recorded so it is not re-attempted.** Vectorising the stream
decoder over the repair axis is *slower*, not faster: the axis is only `R + 1 ≈ 22` wide, so sixteen
NumPy operations of length 22 per position cost more than the ~84 000 scalar operations they replace
(measured 0.78 s against 0.15 s per fixture decode), and the first version also scored worse because
the boundary transitions have to be dropped, not zeroed. What would pay is batching over *seeds*
(state `(seed, repairs, code)`), not over repairs; that is unbuilt. The scan's current rate is
~1.2 cells a minute, so the full 56 pages × 6 families × 2 variants grid is an overnight campaign,
checkpointed per cell and resumable.
