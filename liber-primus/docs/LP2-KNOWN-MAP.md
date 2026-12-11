# LP2 — map of what is known

_Living document, separate from the plan. Plan and queue: `analysis/LP2-PLAN-BY-IMPACT-2026-12.md`.
Last revision: 2026-12-11, covering lanes up to **199** and upstream `Dukotah/cicada3301` up to
**round 48**._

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
| K-COR-07 | Word count and mean word length | 3 226 words / 4.07 runes (`-` only) or 3 344 / 3.90 (`.` also a separator) | `analysis/lane_197_word_repeats.py` | **superseded by K-COR-12** — both figures split words at line breaks |
| K-COR-08 | Two independent transcriptions agree on page range 0–49 | per-range delta **+0** | `analysis/lane_191_*` vs relikd chunks | settled |
| K-COR-09 | The "+232 tail" corpus discrepancy | book page 50 has no runes (numeral table), so later pages shift one slot; slots 40–52 = relikd's 3 008 exactly | `analysis/lane_191_*` | settled |
| K-COR-10 | Community claim: 86 doublets, reproduced by two independent transcriptions | our count is **89** (85 inside lines + 4 across line breaks + 0 across page breaks) | `analysis/lane_189*` | `unverified` — see K-AUD-01 |
| K-COR-11 | The 57 slots are the 55 enciphered pages + `AN END` + `PARABLE`; the five solved pages are absent from every transcription | 12 956 + 85 + 95 = 13 136 = the whole corpus; word validity under all 58 affine maps over all slots peaks at 0.200 against a 0.538 control; a substitution-invariant scan finds minimum 5-8 violations of 24 positions across ~26 000 windows per page, with zero windows at <=2 | `analysis/lane_201_affine_sweep_wvr.py` | settled |
| K-COR-19 | AN END (slot 55) is **ciphertext**, not cleartext | `tests/validate.py` recovers 73.jpg as k_i = (p_i − 1) mod 29 over consecutive primes, shift-down, every `F` a candidate null: 7/7 expected words at −4.57. It is the **only known-plaintext pair inside the unsolved block**. Sharp consequence: that same prime-residue stream is excluded for the rest of the block at 63σ — its own mod-29 IoC × 29 is 1.0359 against the block's 0.99984 | `tests/validate.py`, `analysis/lane_214_arithmetic_streams.py` | settled |
| K-COR-12 | A line break splits a word and **carries no marker** in either transcription | proof is the solved page: `INSTAR T` + `UNNELING`, `OWN C` + `IRCUMFERENCES`, `TH` + `E`. Rule A (a line joins the previous line unless that line ends with a separator) returns the PARABLE's 20 tokens with **zero** single-rune artefacts. Corpus under rule A: **3 066 tokens, 12 508 runes, mean 4.080** (relikd) / 2 956, 4.231 (krisyotam). A tokeniser that breaks at every line break gives 3 518 tokens, mean 3.555, 14.35 % single-rune | `analysis/lane_205_corpus_segmentation.py`, `analysis/LANE-205-SEGMENTATION.md` | **superseded by K-COR-15** — the figures came from a rune list that dropped `ᚣ` |
| K-COR-13 | The two transcriptions are the **same rune stream**; only separator placement is an opinion | 12 508 runes in both, byte-identical (after ordering the relikd chunks by numeric page — lexicographic order puts `p15-22` before `p3-7` and misaligns everything downstream); token starts 3 066 vs 2 956, shared 2 956, Jaccard 0.964; single-rune positions 244 vs 230, shared 230, Jaccard 0.943 | same script | **superseded by K-COR-15** — same rune-list error; the stream agreement itself holds |
| K-COR-14 | The 256-entry code table is present **verbatim** in the relikd transcription (32 rows × 8 columns) and is what krisyotam replaced with its 18 `&` and 9 `$` placeholders | the entries are not decimal: first symbol ∈ {0,1,2,3,4}, second from a 60-symbol alphanumeric set (`0-9 A-Z` plus `a-w` without `f`); 161 distinct of 256, so not a permutation | `data/sources/relikd_p40-53.txt`, `analysis/LANE-205-SEGMENTATION.md` §4 | settled; feeds K-OPEN-07 |
| K-COR-15 | Correct corpus, after fixing the alphabet | **13 136 runes, 12 956 enciphered, 2 945 tokens, mean 4.460 runes/word, 2.99 % single-rune tokens**. The alphabet is `lp.gematria.GEMATRIA` (29 runes, `Y` = U+16A3); a hand-written literal that carried `ᛥ` and omitted `ᚣ` had been deleting 452 runes (3.46 %) from every measurement | `analysis/lane_205_corpus_segmentation.py`, `analysis/lane_208_consensus_tokenisation.py`, `docs/MAP-STATE.md` | settled |
| K-COR-16 | Doublet count | **86** of 12 955 adjacent pairs = 0.664 % — the community's number. Our earlier 89 came from positional counting over a stream missing `ᚣ`, so K-COR-10 and K-AUD-01 close in the community's favour | `analysis/lane_205_corpus_segmentation.py` | settled |
| K-COR-17 | Token lengths against English **registers**, not just the KJV | rune lengths per word: KJV 3.794, Mabinogion 3.845, Emerson 4.094, LP2 (breaks joined) 4.460, the known-plaintext PARABLE 4.750. Length is therefore not evidence of a non-English plaintext; what stays open is which register the nulls should use | `analysis/lane_210_register.py`, `analysis/lane_208_consensus_tokenisation.py` | settled |

## 2. Statistics of the ciphertext

| id | fact | value | evidence | status |
|---|---|---|---|---|
| K-STAT-01 | Index of coincidence × 29 | **0.99987** (uniform = 1.000) | recomputed here from `canonical_lines()` | settled |
| K-STAT-02 | Doublet rate (adjacent equal runes), whole corpus | **0.678 %** (89 / 13 135 pairs) | `analysis/lane_189*` | settled |
| K-STAT-03 | Doublet rate for an additive-keystream control | 3.464 % | same lane, same code path | settled |
| K-STAT-04 | Doublet deficit is uniform across word lengths | 0.39–1.21 % in every bucket (lengths 3–9) against ≈3.4 % per-bucket nulls | `analysis/lane_194c_by_length.py` | settled |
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
| K-STAT-06 | First rune of a word is not privileged | first/IoC interior = **1.003** (1.000 predicted) | same script | settled |
| K-STAT-07 | Word-position χ² = 58.0 is noise | 200-corpus null: median 41.4, p95 65.6 → p = 0.100 | same script | settled |
| K-STAT-08 | Repeated whole words do not exceed the null | 488 (minlen 1, null 490), 197 (2, null 199), 16 (3, null 12, p95 19), 0 (4, null 0) | `analysis/lane_197_word_repeats.py` | settled |
| K-STAT-09 | Monogram distribution | flat; no frequency attack | `analysis/CONTINUOUS-FORMULATION-RESULTS.md` §§1–4 | settled |
| K-STAT-10 | Word validity of the ciphertext (16 785-word rune lexicon, len > 2) | **1.1 %** vs random-stream null median 0.9 % / max 1.3 %; solved plaintext controls 52–88 % | `analysis/lane_193*` | settled |
| K-STAT-12 | Single-rune tokens | **2.99 %** of LP2 tokens, against KJV 2.52 %, Emerson 3.22 %, Mabinogion 3.17 % — indistinguishable from prose, so there is no population of null runes | `analysis/lane_210_register.py` | settled |
| K-STAT-11 | **7.96 % of ciphertext tokens are a single rune** (244 of 3 066); the solved PARABLE page has **0 of 20** | spread over the alphabet in proportion to the monogram: observed/expected 0.54–1.61, χ² = **28.0 on 28 df** exactly, i.e. *no* privileged null rune; positions are identical in both transcriptions (K-COR-13), so it is a property of the text | `analysis/lane_205_corpus_segmentation.py` | **superseded by K-STAT-12** — 7.96 % was the `ᚣ`-deletion artefact |

## 3. Structural conclusions about the mechanism

| id | fact | value | evidence | status |
|---|---|---|---|---|
| K-STR-01 | Word boundaries are preserved by the cipher | `-` separators are word boundaries; the first rune of a word carries no structure; no word-level transposition of runes | lanes 192 / 194a | settled |
| K-STR-02 | The cipher substitutes **position by position inside words** | combination of K-STR-01, K-STAT-06, K-STAT-08 | lanes 192–197 | settled |
| K-STR-03 | The doublet deficit is mechanism-side, not key-side | a soft anti-repeat rewrite sets the doublet rate regardless of how the keystream was built; the same conclusion is upstream's R10/R12-D1 retraction | lane 194c + upstream R10/R12-D1 | settled |
| K-STR-04 | No word-level codebook | K-STAT-08, with a planted codebook scoring 30 vs null p95 19 (power demonstrated) | lane 197 | settled |
| K-STR-05 | The plaintext PARABLE's three sentence sums are prime (1259 / 1031 / 1229) and the product's reversal is prime | product = 1 595 277 641; all-prime triple is 1-in-352 for prose of that size | `analysis/lane_199_parable_arithmetic.py` | settled (arithmetic) / suggestive (deliberate) |
| K-STR-06 | That arithmetic does **not** extend to the enciphered pages | 0 / 53 pages have all sentence sums prime; within-page-shuffle null median 0, p95 1 → p = 1.000 | same script | settled |
| K-STR-08 | No prime-sum habit at **word** scale | natural rate 15.0 % (Self-Reliance) and 11.3 % (Mabinogion); the parable gives 6/23 = 26.1 % (P = 0.119 / 0.039) | `analysis/lane_200_sacred_primes.py` | settled as a null at word scale; the sentence scale stays as K-STR-05 |
| K-STR-07 | ≥ 4 mechanisms reproduce the doublet statistic equally well, and none is preferred by the data | upstream R48-M1: ≥ 4 constructions give 86 doublets at N = 12 956 and are indistinguishable | upstream round 48 | settled upstream, not reproduced here |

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
| K-OPEN-07 | The silent pages: 5 × 5 magic square on page 16 (rows/cols/diagonals = 3301), code pages (page 66: 256 two-digit codes, page 67: 104) | purpose never established; not covered by any negative we hold | pointer/value schemes against those two tables | open, low prior |
| K-OPEN-08 | A second layer (two-layer construction) | upstream R48 keeps `V-TWOLAYER` (C13) explicitly undone | implement C13 | open |
| K-OPEN-09 | Recovering the solved pages' skip structure | they are the only place where plaintext and ciphertext are both known with their skips, i.e. the best direct test of the anti-repeat filter; they are absent from the transcriptions and must be transcribed from the page masters (lane 185's segmentation machinery exists) | named route, not attempted | open |
| K-OPEN-10 | A global alignment search for the deletion class (upstream C11) | the only route for a mechanism upstream cannot rule out; ceiling 0.590 per word, but it needs a beam/DP over (ciphertext position, keystream position) and cannot be turned into a keystream re-map, so it runs at CPU speed rather than GPU | lane 204 numbers + upstream R48 | open, costed |
| K-OPEN-11 | What the 244 single-rune tokens (K-STAT-11) are: inserted filler, or spurious separators left by the margin | they cannot be plaintext one-letter words — English has 1.5 % of tokens of one letter and the solved page has none; they carry no rune preference (χ² = 28.0 on 28 df); dropping them is the better repair (TVD 0.1065 vs 0.1192 for merging them forward) | remove them and re-run the word-level instruments (lane 193 WVR, lane 204 ceiling) to see whether any bar moves; or read the page masters at a handful of the agreed positions | **superseded by K-STAT-12** — there is no null-rune population to explain |
| K-OPEN-12 | The visible tokenisation is **not** the plaintext word division (or the plaintext is not English) | after the segmentation repair the tokens are still **0.63 runes longer** per word than English encoded into runes (4.346 vs 3.721), with a systematic excess from length 6 upward. Under a boundary-preserving substitution the token lengths *would* be the plaintext word lengths, and they are not | a second class of inserted material exactly two runes long; or a non-English register check (upstream R36 registers) against the corrected distribution | **superseded by K-COR-17** — the gap was against the KJV alone |
| K-OPEN-14 | **What produces the 5.2× suppression of adjacent equal runes** — a retry in the cipher, or a transcription that merged a doubled glyph? | Reopens K-OPEN-05, which K-STAT-18 had closed on a misread null. The census cannot separate the two, because both produce the same count; it can only bound the mechanism, and K-COR-20 leaves a re-draw from the remaining 28 as the only survivor of insertion, increment and lexical rules. The two readings predict different things: a transcription loss makes the block ≈ 360 runes longer than the transcription and misaligns every decoder at those points, while a cipher-side retry consumes the stream and is exactly the desynchronisation K-EX-18 describes | read the page masters at the positions where a doubled rune either is or is not drawn — the same transcription job K-OPEN-09 and K-OPEN-13 already need, so one pass answers three questions | open |
| K-OPEN-13 | The 492 bare line ends: which of them are word boundaries | not decidable from token lengths: the two transcriptions place separators almost identically (union adds 4 boundaries over 2 941, lane 208), and no mixing fraction α ∈ [0,1] makes LP2's length distribution look like English while the PARABLE control demands α ≈ 0 (lane 209) | read the page masters at a sample of the 492 positions, or decide them on the decoder side | open |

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
| K-EXT-04 | `HINTS-NEVER-USED.md` list (2012 P.S. number, wisdom/foolishness files, missing primes in the telnet connection, trailing-space anomalies, onion cookie hashes, maps) | an inventory of untouched hints; nothing in it is closed by us | `unverified` |
| K-EXT-05 | The PARABLE audio precedent (`761.mp3` ID3 tags, 2013) | the parable first appeared in ID3 metadata of a guitar track a year before the book | `unverified` |
| K-EXT-06 | Cicada's own signed messages (key `7A35090F`) | the only channel through which a true external pad could be published | open, passive watch |

## 8. Instruments, bars and calibration (so a later reader can trust or refute a negative)

| id | instrument | state | evidence |
|---|---|---|---|
| K-INST-01 | Book-length scorer (`lp.score`, readable ≈ −4.24, noise ≈ −7.25) | calibrated: plants recover at −2.5…−4.8; a wrong-key sweep sits at −7.3 | multiple lanes |
| K-INST-02 | GPU drift-aware decoder (W = 4, supp = 0.8129, r ≤ 2), four generator families | parity gates pass (php 0/20 000 mismatches, py27 = 0); plants recovered | lanes 188/190/198 |
| K-INST-03 | Round-19 nine-register panel (`grind27`) | **eight of nine rows reproduce bit-exactly** from Gutenberg R19 corpora + the frozen Welsh substitute; CY's R19 input (4b3fd926, 524 561 B) is lost, so the 64/64 gate is unreachable | `analysis/round27/P1-engine/PANEL-RECOVERY-2026-12-11.md` |
| K-INST-04 | Consequence of K-INST-03 | V1 = 55/64, V2 planted = bit-exact; R27-S2 must **not** be resumed from its parked checkpoint; adopt panel-R36 (bars 4.394 / 4.717) | same document + upstream `round36/GATE-CHANGE.md` |
| K-INST-05 | Rune sums / primes (Miller-Rabin, deterministic below 3.3 × 10²⁴) | calibrated against the PARABLE: reproduces 1259 / 1031 / 1229 and the prime reversal | lane 199 |
| K-INST-06 | Power of our own decoder, measured per construction class | 200 trials, z vs 1024 nulls, bar z>5: **keyskip1 1.000**, keyskip2 0.265, **del2/del3 0.000**, free012 0.005, layer_sum 1.000, **layer_k1 0.000**, **vback 1.000**, **vdelete 0.000** | `analysis/lane_196_power_audit.py/.json`, lane 196 | settled |
| K-INST-07 | The two instruments fail on disjoint classes | our drift decoder scores vback at power 1.000 (z +11.3) where upstream's beam recovers the correct key 0/40; conversely upstream's panel gate covers registers and constructions (vdelete) that we score at 0.000 | lanes 196 + upstream R47 | settled |
| K-INST-08 | `del_k` (every k-th keystream rune discarded) is decidable, not blind | generating the consumed sequence (`lane_driver` spec field `gap`) takes power 0.000 -> **1.000**: plant recovered at rank 1 of 8192 for k = 1/2/3, z +65 | `analysis/lane_202_gap_family.py` | settled |
| K-INST-09 | The deletion class (`vdelete`, power 0.000) carries a strong signal but no cheap decoder | ceiling with the true alignment **0.590** of words read as English subsequences; the per-word shortcut scores the true key 0.100 against a null median 0.113 (91/120 nulls at or above truth), because per-word freedom multiplies the null faster than it helps the truth | `analysis/lane_204_vdelete_probe.py`, lane 204 | settled |
| K-INST-10 | A sweep flag is not a candidate: flags must be decoded before they are counted | the tex vdelete-era sweep raised **70** screening flags and its best raw score (−3.4801) sits above the plain scorer's readable level, yet decoding all 70 gives readability **−6.188** against **−6.264** for random same-family keys (English ≈ −2.2; the DP reproduces the sweep score at −3.4729). The trap is that the bigram DP manufactures TH/THE-shaped fragments, so the decoded noise reads plausible at a glance | `analysis/lane_206_flag_decode.py`, `analysis/lane_206_flag_decode.json` | settled |
| K-INST-11 | Six scripts still carry rune literals that drop Y, none feeding a recorded claim | `lane_172`, `lane_175`, `lane_178`, `lane_183`, `round20/N1/control`, `structure_analysis` omit U+16A3; the ledger cites none of them, so no recorded verdict depends on the defect, but a rerun would repeat it — new lanes take the alphabet from `lp.gematria` only | audit | bounded |

## 9. Audit flags — where a claim in circulation does not survive our measurements

| id | claim in circulation | what we measure | verdict |
|---|---|---|---|
| K-AUD-01 | "86 doublets, confirmed by two independent transcriptions" | we count 89 in our transcription (85 + 4 + 0) | reconcile before quoting 86; a 3-doublet difference is a transcription-boundary artefact |
| K-AUD-02 | "PRNG and hash-key ciphers are excluded" | not excluded — they are a **live** lane with partial coverage only (K-GEN-02…08) | community claim is out of date; ours: `bounded`, not `settled` |
| K-AUD-03 | "the big-book running key method gets dumber as the book grows" | true as a power statement (more offsets ⇒ higher wrong-key maximum), and it is exactly why bars must grow with the corpus; it is **not** an exclusion of the class | keep the class `bounded` (K-EX-03) |
| K-AUD-04 | "the 0.66 % doublet rate must be designed to suppress repeats" | the rate is right — **0.664 %**, 86 doublets, and it now matches the community figure exactly (K-COR-16). The *where* is not: the word-internal localisation K-STAT-05 reported fails a permutation null (K-STAT-13), so the deficit is global and the 'filter acts at word boundaries' mechanism has no measurement behind it | K-COR-16 + K-STAT-13 | rate kept, mechanism retracted |
| K-AUD-05 | "AI/ML will crack it" (UC-GAN, CSA transliteration solvers) | those systems need a *known* cipher family or a *known* language pair; the OTP bound (K-EX-01) plus the flat monogram (K-STAT-09) gives them nothing to optimise | no evidence; treat as out of scope until a construction family is identified |
| K-AUD-06 | "the magic square / code pages are decorative" | not established either way — they are simply unmeasured by us (K-OPEN-07) | `open`, not "silent" |
| K-AUD-07 | `SOLVED-PAGES.json` records each solved page's plaintext *and* its method, so plaintext can be paired with its ciphertext | it cannot, and the reason is now settled: the transcriptions contain **no solved page at all** (lane 201) | **superseded by K-COR-11** |

## 10. Unknowns that gate everything else

| id | unknown | why it matters |
|---|---|---|
| K-UNK-01 | Whether an external pad exists at all | if it does, no internal sweep can succeed, and the only path is K-EXT-01 / K-EXT-06 |
| K-UNK-02 | The exact construction (additive vs deletion vs silent vs two-layer) | it decides which decoder is even powered; upstream measures 0/40 for a correct key under the wrong decoder |
| K-UNK-03 | The plaintext language/register of the unsolved pages | all our nulls are English-register; a non-English plaintext would weaken them (upstream R36 added GREEK/HEBREW/NORSE registers for this reason) |
| K-UNK-04 | Whether T7 (K-OPEN-05) reflects the generator or the book's typography | it is the only structure left with no explanation, so it is also the only internal lead |
