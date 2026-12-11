# Реестр гипотез — что проверено, а что нет

_Сгенерировано `analysis/hypothesis_register.py` 2026-12-11 из `analysis/map-ledger.jsonl`. Не редактировать руками: правьте реестр командой `map_ledger.py claim|experiment`, потом пересоберите._

Карта (`LP2-KNOWN-MAP.md`) рассказывает по темам, реестр (`map-ledger.jsonl`) хранит истину, а этот файл отвечает на вопрос, с которого начинается рабочий день: **эта идея уже мертва, и если нет — чем её убить?**

| раздел | записей |
|---|---:|
| ОТКРЫТО | 17 |
| ПРОВЕРЕНО | 25 |
| ЗАКРЫТО С ГРАНИЦЕЙ | 17 |
| ОПРОВЕРГНУТО | 15 |
| НЕ ПРОВЕРЕНО | 57 |
| экспериментов всего | 28 |
| **всего записей** | **159** |

## ОТКРЫТО — гипотезы, которые ещё живы

Каждая строка — то, что не закрыто, и чем это решается. Это рабочая очередь.

| id | утверждение | детали, число, граница |
|---|---|---|
| `K-EX-08` | CPython 2.7 `random` stream (integer seeding object) | kernel parity 0 vs CPython; plant recovered 8 192/8 192; full 2³² sweep started · lane 198/199 specs + `parity_py27`/`plant_py27` |
| `K-EXT-01` | The book as a rendered PDF/JPEG set | machine-rendered, no text layer; page masters available locally; recovery of the *source* (PS/TeX/PDF) is the highest-value external door |
| `K-EXT-06` | Cicada's own signed messages (key `7A35090F`) | the only channel through which a true external pad could be published |
| `K-GEN-02` | glibc, other state-generation conventions | 0 % · — |
| `K-GEN-08` | Upstream R28-L4 queue (25 cells: PHP twists, glibc variants, bash/Perl tails) | **0 %** · — |
| `K-OPEN-01` | A pad or key stream generated from something outside the book (external object, event stream, physical source) | no sweep can reach it; the OTP bound (K-EX-01) does not exclude it · source-artifact hunt for the PDF/TeX/PS original (K-EXT-01) |
| `K-OPEN-02` | A decoder-blind construction: the true key exists but every beam scores it as noise | upstream R47: with the **correct** key, beam recovery is 0/40 under deletion / silent / two-layer variants, while keyskip is 40/40 · rebuild the decoder around the construction (V-BACK / C11 / C13) |
| `K-OPEN-03` | Running key over texts the ~200-text sweep did not contain | R26-B never covered all pages, some texts were 404s, `R12-C2` never ran · re-run with a verified keytext corpus |
| `K-OPEN-04` | The unconsumed part of the PHP/PRNG key space | upstream: R28-L4's 25 cells were **never run**; PHP tier coverage ≈ 0.06 % of 2³² · GPU sweep of the L4 queue |
| `K-OPEN-06` | A transcription error at gpos 9877 | flagged for oracle (D vs M, prior 5.3:1 for D) · re-read the master image at that position |
| `K-OPEN-07` | The silent pages: 5 × 5 magic square on page 16 (rows/cols/diagonals = 3301), code pages (page 66: 256 two-digit codes, page 67: 104) | purpose never established; not covered by any negative we hold · pointer/value schemes against those two tables |
| `K-OPEN-08` | A second layer (two-layer construction) | upstream R48 keeps `V-TWOLAYER` (C13) explicitly undone · implement C13 |
| `K-OPEN-09` | Recovering the solved pages' skip structure | they are the only place where plaintext and ciphertext are both known with their skips, i.e. the best direct test of the anti-repeat filter; they are absent from the transcriptions and must be transcribed from the page masters (lane 185's segmentation machinery exists) · named route, not attempted |
| `K-OPEN-10` | A global alignment search for the deletion class (upstream C11) | the only route for a mechanism upstream cannot rule out; ceiling 0.590 per word, but it needs a beam/DP over (ciphertext position, keystream position) and cannot be turned into a keystream re-map, so it runs at CPU speed rather than GPU · lane 204 numbers + upstream R48 |
| `K-OPEN-11` | What the 244 single-rune tokens (K-STAT-11) are: inserted filler, or spurious separators left by the margin | they cannot be plaintext one-letter words — English has 1.5 % of tokens of one letter and the solved page has none; they carry no rune preference (χ² = 28.0 on 28 df); dropping them is the better repair (TVD 0.1065 vs 0.1192 for merging them forward) · remove them and re-run the word-level instruments (lane 193 WVR, l… |
| `K-OPEN-13` | Of the 492 bare line ends, which are word boundaries cannot be decided from token lengths | lane 208: the two transcriptions place separators almost identically (the union adds four boundaries over 2 941), so consensus cannot recover them. lane 209: no mixing fraction alpha in 0..1 makes LP2's length distribution look like English, while the PARABLE control demands alpha near 0. Deciding needs the page maste… |
| `K-OPEN-14` | What produces the 5.2x suppression of adjacent equal runes, and is it in the cipher or in the transcription? | reopens K-OPEN-05, which K-STAT-18 had closed on a misread null. The census cannot separate a cipher-side re-draw from a transcription that merged a doubled glyph, because both produce the same count; the discriminating evidence is the page masters, where a doubled rune is either drawn or not. Prediction if it is tran… |

## ПРОВЕРЕНО — измерено здесь, число указано

Не пересказ: у каждого пункта есть артефакт, и `check` следит, что он не изменился после того, как утверждение записали.

| id | утверждение | детали, число, граница |
|---|---|---|
| `K-COR-16` | The enciphered stream carries 86 doublets, which is the community's number | 86 of 12 955 adjacent pairs = 0.664%. The 89 we had been quoting came from positional counting over a stream that was missing Y. K-COR-10 and K-AUD-01 therefore close in the community's favour: the manuscript figure was right and our 89 was the artefact. |
| `K-COR-17` | LP2 token lengths sit inside the range of English registers, so length is not evidence of a non-English plaintext | rune lengths per word: KJV 3.794, Mabinogion 3.845, Emerson 4.094, LP2 with breaks joined 4.460, and the known-plaintext PARABLE 4.750. The earlier 0.63-rune gap was measured against the KJV alone; against the book's own register it disappears. What stays open is which English register the nulls should use, not whethe… |
| `K-COR-19` | AN END (slot 55) is not cleartext: it is ciphertext under a totient keystream with F interrupters, and the rig reproduces it | tests/validate.py recovers 73.jpg (LP2 p56, our slot 55) as k_i = (p_i - 1) mod 29 over consecutive primes, shift-down, with every F a candidate null, hitting all seven expected words at score -4.57. So the map's 'AN END, not ciphertext' is wrong and the page is the one known-plaintext pair inside the unsolved block.… |
| `K-COR-20` | The suppressed pairs were not neutralised by insertion, by a fixed increment, or by a word-level rule | insertion would have to turn each AA into an ABA, but ABA pictures stand at 441 against 446.7 expected (z -0.25); 'on collision step to the next symbol' would pile about 360 into one transition and the largest cell carries 29 against 15.3; and the suppression is not lexical: within-word 64 of 10 179 (z -15.59) with a… |
| `K-COR-22` | The token census is 2 777 tokens at 4.665 runes per word, and the widely quoted 2 945 / 4.460 does not reproduce under any segmentation we hold | four variants on the enciphered block: rule A per slot 2 777 tokens / 4.665; rule A over the whole file 2 764 / 4.753; rule A with the single-rune merge 2 777 / 4.665; every line independent 3 316 / 3.907; and the relikd transcription under rule A 2 913 / 4.509. None is 2 945 / 4.460, and neither is the 3 066 that K-S… |
| `K-COR-23` | The 256-entry code table is confirmed verbatim, and its first field is not uniform: 0 appears 60 times, 1 58, 2 65, 3 56, and 4 only 17 | 32 rows x 8 columns = 256 entries, 161 distinct, in the relikd transcription. The second symbol comes from a 60-value class, 0-9 A-Z a-x, of which 59 occur: f is absent throughout, so the earlier note that said 'a-w without f' had the range wrong in one direction and right in the other. The first field is the new part… |
| `K-COR-24` | The two transcriptions coincide rune for rune, so the '+232 tail' discrepancy no longer exists and K-COR-08's page-range caveat is superseded by the stronger statement | krisyotam 13 136 runes and relikd 13 136 runes, delta +0, streams identical, with the relikd chunks ordered by numeric first page (p0-2, p3-7, p8-14, p15-22, p23-26, p27-32, p33-39, p40-53, p54-55, p56, p57). K-COR-09 described a +232 difference; it is zero at the current files, so that record described an older state… |
| `K-EX-12` | Any additive keystream whose monogram is that of human-language text is excluded by the monogram alone, at 23 sigma or better | c = p + k mod 29 with p and k independent forces the ciphertext monogram to be their convolution. Convolving the book's register with an English key predicts IoC x 29 = 1.0130 at the weakest, and the corpus reads 0.99984 +- 0.00057, so the class dies by mechanism rather than by exhaustion: no further keytext is worth… |
| `K-EXT-07` | A parallel public campaign already holds the anti-repeat finding, already screens keystreams under both anti-repeat models, and has 0 candidates | `pnotisdev/cicada3301`, STATUS.md generated from docs/registry.toml, updated 2026-10-21: 56 families excluded, 33 partly, 3 untestable at LP2's effect size, 8 open, 23 phenomena observed, and 'Candidates that survived whole-section verification: 0'. It states its own corpus as 'LP2 (sections 0.7-0.15, 12,956 runes)',… |
| `K-EXT-08` | The only image-based test of the merge hypothesis does not support it, and its published count of 372 image doublets is an upper bound, not a measurement | `work/doublet_audit.py` correlates adjacent glyph bitmaps on the page masters and calibrates on count-matched lines. Its result file has doublet similarities 0.844-1.000 (median 0.994) against a highest non-doublet of 0.953, so the separation is not clean and the threshold that actually fires is the fallback percentil… |
| `K-INST-12` | An iid null understates the tail of a family's score distribution; a family must be judged against a null drawn from its own generator | judged against 30 iid uniform streams, 80 of 1 065 hash decodes sat above the null maximum and the best read z +4.5, which looks like a flag. Judged against 40 hash streams from random secrets of the same shape the null is wider (sd 0.078-0.082 against 0.075) and the same three families land at family p = 1.0 / 0.019… |
| `K-STAT-12` | Single-rune tokens are 2.99% of LP2 tokens, indistinguishable from English prose, so there is no population of null runes | KJV 2.52%, Emerson 3.22%, Mabinogion 3.17%. The 7.96% figure was the Y-deletion artefact; with it goes the question K-OPEN-11 was asking, because the single-rune tokens were never a property of the text. |
| `K-STAT-13` | The doublet deficit is global, not localised at word boundaries: the word-internal claim does not survive a permutation null | inside words 0.634% against 0.767% at seams, ratio 1.21, while 200 permutations that keep token lengths and separator positions and permute only the runes give a ratio band of 0.83-1.27. K-STAT-05 compared against random text instead of against the corpus's own arrangement, which makes a global deficit look localised.… |
| `K-STAT-14` | Word validity and the first-rune IoC ratio are unaffected by the segmentation repair | validity of tokens longer than two runes is 0.8% (null band 0.5-1.4%, solved-page control 0.750); first/interior IoC 0.998 (band 0.995-1.005). Together with K-STAT-10 and K-STAT-06 this is a reproduction under a corrected corpus, not a new finding. |
| `K-STAT-15` | The ciphertext monogram is uniform to within 0.06%, and the sampling error of that statement is 0.00057 in IoC x 29 units | 13 136 runes: IoC x 29 = 1.00197, bias-corrected 0.99984; Monte-Carlo null (4 000 flat corpora of the same length) 1.00213 +- 0.00057. The estimator is biased upward by (N-1)/n, which is why the null is measured instead of assumed: an analytic guess put the sd at 0.0175, thirty times too loose, and would have turned a… |
| `K-STAT-16` | Every one of the 55 enciphered pages is individually flat: no page uses a different construction | per-page IoC x 29 against a per-page Monte-Carlo null; worst /z/ = 2.13 across 55 tests against an expected maximum near 2.83, and the Bonferroni bar for 55 tests is 5.3. A monoalphabetic page would read near 1.5 (/z/ in the hundreds). This kills the 'page X was solved with a weaker cipher' family before any page-spec… |
| `K-STAT-17` | The ciphertext has no repeated 8-gram and no repeat longer than chance, so the key is not reused anywhere in the book and Kasiski is not available | longest repeated substring is 6 runes (positions 6555 and 12950), exactly what a rune permutation produces (5-6 across 20 draws); zero 8-grams occur twice. Consequence: methods that need a repeated key fragment or a coincident passage have nothing to work with, and a crib cannot be located by matching repeats. |
| `K-STAT-19` | No two pages share a keystream, so the key does not restart on every page | over all 1 485 page pairs the statistic IoC x 29 of c_A - c_B at equal offsets reads 1.15658, against a uniform null of 1.15632 +- 0.00127 (z = +0.2) and 1.2392 +- 0.1156 for the shared-key prediction measured at the same lengths (standard error of the mean about 0.003, so the observation is ~27 sigma below it). AN EN… |
| `K-STAT-20` | The LP2 block suppresses an adjacent repeated rune by a factor of 5.2: 86 doublets in 12 901 adjacent pairs where any independent stream gives 446 | uniform null 446.3 +- 20.8 (z -17.32) and within-page permutation null 446.9 +- 20.6 (z -17.53), so it is not a frequency artefact; 41 of 55 pages individually below -2 sigma and none above +2; per-page counts fit Poisson(1.56) with a maximum of 5 and no second mode, so it is one homogeneous mechanism and not a mixtur… |
| `K-STAT-22` | T7 is not an artefact of null choice: the p-values that retired it were read from the wrong column of the same artifact | lane 195 reports three separate nulls -- uniform, uniform_W (definition W, the 60 within-word doublets) and encoder -- and the retiring numbers (0.126/0.487/0.745/...) are the uniform_W row. The statistic they were compared against is the S definition, ac1 = +0.380, whose p under the encoder null is 0.00398 and under… |
| `K-STAT-23` | The anti-repeat filter is a single global biased coin: agnostic to position and to symbol, with retention 0.193 +- 0.038 (skip 0.807 +- 0.038) | position: no residue class mod 2..12 carries the survivors (m=5: 18/20/22/15/11, p=0.378; best of the sweep m=11 at p=0.033 uncorrected over 11 tests), and the word-start and distance-from-word-start profiles are at expectation. Symbol: the 86 survivors spread over the 29 runes exactly as random placement by row share… |
| `K-STAT-24` | The doublet count is 86 in 12 901 adjacent pairs (0.6666 %), and the 89 that circulated here was an artefact | recomputed from the corpus at the current alphabet: 86 doublets over 12 901 in-pair positions; the additive control reads 3.3732 % against the quoted 3.464 %. The 89 came from a hand-written rune literal that dropped Y, which is K-INST-11's failure mode; K-STAT-13 had already corrected the count to 86 while K-STAT-02… |
| `K-STAT-25` | The doublet deficit is homogeneous across word lengths: per-bucket rates 0.24-0.89 %, homogeneity chi-square 4.4 on 10 df | within-word pairs grouped by word length, doublets against the pooled share (0.00629) rather than against 1/29. Rates by length 2..12: 0.24, 0.69, 0.71, 0.60, 0.41, 0.65, 0.85, 0.57, 0.54, 0.33, 0.89 %. The distinction matters methodologically: testing each bucket against 1/29 gives chi-square 235.5 on 10 df and would… |
| `K-STAT-26` | Repeated whole words do not exceed a within-word shuffle null at any minimum length | recomputed: 260 repeats at minlen 1, 175 at 2, 20 at 3 and 0 at 4, against null means 267.9 / 184.3 / 17.0 / 0.5 and 95th percentiles 284.1 / 201.1 / 27.0 / 2.0, the null shuffling runes inside each word so lengths and the monogram are preserved. The map's older figures (488 / 197 / 16 / 0) differ because the segmenta… |
| `K-STR-11` | The Parable arithmetic is verified from our own corpus: 1259 + 1031 + 1229 are the three sentence sums, their product is 1,595,277,641, and its reversal is prime | the three sentences of the PARABLE sum under the Gematria prime valuation to 1259 (LIKE THE INSTAR TUNNELING TO THE SURFACE), 1031 (WE MUST SHED OUR OWN CIRCUMFERENCES) and 1229 (FIND THE DIVINITY WITHIN AND EMERGE). Two traps sit in the derivation and both are load-bearing: the heading PARABLE is not part of any sent… |

## ЗАКРЫТО С ГРАНИЦЕЙ — опровергнуто, но только в указанных пределах

Граница — часть утверждения. Расширять её — новая работа, а не пересказ.

| id | утверждение | детали, число, граница |
|---|---|---|
| `K-EX-01` | One-time pad / uniformly random keystream | ciphertext-only entry is information-theoretically closed; no statistic can open it · OTP theorem; `LP2-PLAN…` §11 |
| `K-EX-05` | glibc `random()%29`, state-generation 0, full key space | 2³² = 4 294 967 296 seeds; best −13.0298 against bar −12.0602; 0 hits · lane 198 |
| `K-EX-06` | PHP `mt_rand` under three reductions of standard MT seeding (drift decoder) | 378.9 M seeds, best −4.7842 vs readable −4.24, 0 flags · lane 186 |
| `K-EX-07` | PHP's **actual** `mt_rand()%29` stream (mt_srand seeding + `RAND_RANGE` scaling), both eras | 6 lanes × 12–30 M seeds, best −4.78…−4.80, 0 flags; parity vs `php-cli 8.5.4` bit-exact (0/20 000 mismatches) · lanes 188/190, running lane |
| `K-EX-09` | TeX-era timestamp seeds (vdelete era) | best −3.4801 against bar −3.4302 → below the bar; 0 flags crossing · `analysis/tex_vdelete_era.log` |
| `K-EX-11` | PHP mt_rand under the three standard reductions, both eras, is a completed negative | 378.9 M seeds (six lanes of 63.15 M), best -4.78..-4.80 against the readable level, zero flags. Bounded: the sweep covers the three document reductions of mt_srand seeding and not an arbitrary seeding object, so an exotic pre-hash is not excluded. |
| `K-EX-13` | Number-theoretic keystreams, plain additive, both signs: swept and negative | 16 generators, 4 survive the flatness prefilter, all decode to noise (-7.47 against a shuffled-stream null of -7.48; readable -4.24). Bounded in two ways: the interrupters the book uses on AN END (every F a candidate null) are not modelled here, and the generator list is finite -- digits of pi/e/sqrt2 are included, OE… |
| `K-EX-14` | Arithmetic keystreams with the interrupter mechanism: no page decodes | four prefiltered streams times both signs times 55 pages, greedy F-null decisions: best page -6.877, median -7.51, readable -4.24, nothing above -5.5. Bounded: the decisions are greedy, not a beam, so this says 'greedy finds nothing', not 'no decision set works' -- the honest next step is a beam on the few pages where… |
| `K-EX-15` | Hash-expanded keystreams from book-grounded secrets: negative, and the bound is the secret list | 1 926 streams, best full decode -7.46 against readable -4.24. Bounded in the way that matters: the hash constructions are exhaustive (three standard expansions, three hashes, both signs, unbiased symbol extraction), but the secret list is 107 entries -- this says nothing about a secret that is not a word or number the… |
| `K-EX-16` | The glibc family was swept with a decoder blind to the deletion class, so the same 2^32 is being re-swept with the exact deletion DP | K-EX-05 closed glibc random()%29 over the full 2^32 with the keyskip instrument, whose measured power on the deletion class is 0.000 (lane 196). The exact V-DELETE DP exists and runs at 4-7 k seeds/s, so a full-range vdelete sweep costs about 200 hours; it is running for glibc with a checkpoint. Until it finishes, the… |
| `K-EX-17` | The chain/differential class is refuted: the first difference of LP2 is not a language | if c_i = c_i-1 + p_i then the first difference is the plaintext, so its monogram must look like a language; it measures IoC x 29 = 1.0266 against ~1.7 needed, quadgram score -7.463 which is noise, and the second difference is flatter still (1.0026). The same model also fixes the doublet rate to the plaintext frequency… |
| `K-EX-18` | Every keystream independent of the plaintext is excluded as the LP2 block's direct keystream: for c = p + k with any plaintext, P(c_i = c_i+1) is exactly 1/29, and the book gives 1/150 | this closes by mechanism, not by search, the whole seed-sweep class at once -- glibc, MT19937, PHP, hash chains, primes, totient and the arithmetic families -- because no choice of seed inside those families can change the doublet rate. Two escape routes remain and they are not equivalent: (a) an output step that depe… |
| `K-EX-19` | Under a skip-on-repeat mechanism every statistic computed on pointwise alignment loses its power, so a plain keystream sweep is uninformative about the key space, not evidence about it | their measurement: a tableau/transition-table statistic that gives z 34-42 on a planted stream falls to z 1.2 once the 81% skip rule is applied. The mirror of it on the decoding side: with a skip-on-repeat cipher even the correct key admits two valid readings wherever k[j+1] - k[j] = c[i] - c[i-1], about 6-7% of posit… |
| `K-EX-21` | The hash-expanded keystream family is closed under the skip mechanism for all three expansions and both signs | supersedes the hash half of K-EX-20, which covered chain expansion at sign -1 only. 1 065 decodes per family against matched nulls: chain -7.080 vs -6.998 expected, counter -6.981 vs -7.013, digest29 -7.032 vs -7.004, sign +1 chain in the same band. All at chance and none within 1.4 of the candidate bar. K-EX-20's ari… |
| `K-GEN-09` | Generator streams in the aggregate (upstream R48-M1) | ≈ 8.2 × 10¹¹ streams walked, 0 hits, 60 near-misses ≤ 11 runes · — |
| `K-INST-10` | A sweep flag is not a candidate: flags must be decoded before they are counted | the tex vdelete-era sweep raised 70 screening flags and its best raw score (-3.4801) sits above the readable level of the plain scorer, yet decoding all 70 gives readability max -6.188 against -6.264 for random same-family keys (English ~-2.2). The trap: the bigram DP manufactures TH/THE-shaped fragments, so the decod… |
| `K-INST-11` | Six analysis scripts still carry hand-written rune literals that drop Y, but none of them feeds a recorded claim | audited every .py under analysis/ for rune sets of eight or more symbols: lane_172, lane_175, lane_178, lane_183, round20/N1/control and structure_analysis omit U+16A3. None is cited in the ledger, so no recorded verdict depends on them -- but a rerun of any of them would repeat the defect, and the crib lanes among th… |

## ОПРОВЕРГНУТО — было в обороте, потом снято

Оставлено намеренно: чтобы формулировка не вернулась в оборот второй раз.

| id | утверждение | детали, число, граница |
|---|---|---|
| `K-COR-04` | Book page 55 | `AN END`, 85 runes, not ciphertext · slot 55 |
| `K-COR-09` | The "+232 tail" corpus discrepancy | book page 50 has no runes (numeral table), so later pages shift one slot; slots 40–52 = relikd's 3 008 exactly · `analysis/lane_191_*` |
| `K-COR-12` | A line break splits a word and **carries no marker** in either transcription | proof is the solved page: `INSTAR T` + `UNNELING`, `OWN C` + `IRCUMFERENCES`, `TH` + `E`. Rule A (a line joins the previous line unless that line ends with a separator) returns the PARABLE's 20 tokens with **zero** single-rune artefacts. Corpus under rule A: **3 066 tokens, 12 508 runes, mean 4.080** (relikd) / 2 956,… |
| `K-COR-15` | Correct corpus: 13 136 runes, 12 956 of them enciphered, 2 945 tokens, mean 4.460 runes per word, 2.99% single-rune tokens | the alphabet is lp.gematria.GEMATRIA, 29 runes including Y = U+16A3. A hand-written literal that dropped Y deleted 452 runes and produced the earlier 12 508 / 3 066 / 4.080 / 7.96% figures. Both transcriptions hold exactly the 29 Gematria runes and no other glyph. |
| `K-EX-03` | Additive running key over ~200 texts, skip-aware, both signs, both atbash, all offsets | closure is **by exhaustion of ~200 texts**, not by mechanism: a correct running key decodes to −4.45…−4.70 while wrong texts sit at −5.75…−5.88 (power 95–98 %) · upstream R10/R12-D1 + R26-B (partially run) |
| `K-EX-20` | The arithmetic and hash families are closed under the skip mechanism as well, so the soundness hole K-EX-19 opened for them is now patched | lane 214 and lane 218 closed both families with decoders that assume 1:1 key alignment; the block refutes that assumption, and a rigid decode of a correctly enciphered page reads -6.69 to -6.88 where the skip-aware beam returns -3.995, so those nulls were unsound in principle. Re-decoded with the validated skip-aware… |
| `K-OPEN-05` | T7 — clustering of long inter-doublet gaps | r = +0.380, p = 0.0010 (independent check 0.00025); it is the only measured structure with no generative explanation · ordering-sensitive statistic with a smooth-heterogeneity plant |
| `K-OPEN-12` | The visible tokenisation is **not** the plaintext word division (or the plaintext is not English) | after the segmentation repair the tokens are still **0.63 runes longer** per word than English encoded into runes (4.346 vs 3.721), with a systematic excess from length 6 upward. Under a boundary-preserving substitution the token lengths *would* be the plaintext word lengths, and they are not · a second class of inser… |
| `K-STAT-02` | Doublet rate (adjacent equal runes), whole corpus | **0.678 %** (89 / 13 135 pairs) · `analysis/lane_189*` |
| `K-STAT-04` | Doublet deficit is uniform across word lengths | 0.39–1.21 % in every bucket (lengths 3–9) against ≈3.4 % per-bucket nulls · `analysis/lane_194c_by_length.py` |
| `K-STAT-05` | Doublet deficit is **word-internal**, with only a mild relaxation at word seams | inside words 0.693 %, across a boundary 1.001 %, ratio 1.44, null median 1.00 / p95 1.17 / max 1.30 → p < 0.005 · `analysis/lane_194_word_position.py` |
| `K-STAT-08` | Repeated whole words do not exceed the null | 488 (minlen 1, null 490), 197 (2, null 199), 16 (3, null 12, p95 19), 0 (4, null 0) · `analysis/lane_197_word_repeats.py` |
| `K-STAT-11` | **7.96 % of ciphertext tokens are a single rune** (244 of 3 066); the solved PARABLE page has **0 of 20** | spread over the alphabet in proportion to the monogram: observed/expected 0.54–1.61, χ² = **28.0 on 28 df** exactly, i.e. *no* privileged null rune; positions are identical in both transcriptions (K-COR-13), so it is a property of the text · `analysis/lane_205_corpus_segmentation.py` |
| `K-STAT-18` | T7 is a null-choice artefact: it lives against the uniform null and dies against the encoder null | ac1 = 0.3800 (uniform null -0.0100 +- 0.1077, z = +3.6) and rho1 = 0.267 (z = +2.6) are the whole of the evidence; under the encoder null that runs the same encoding machinery the six statistics give p = 0.126, 0.487, 0.745, 0.347, 0.068, 0.200, and the dispersion statistic the claim was originally stated on matches t… |
| `K-STR-05` | The plaintext PARABLE's three sentence sums are prime (1259 / 1031 / 1229) and the product's reversal is prime | product = 1 595 277 641; all-prime triple is 1-in-352 for prose of that size · `analysis/lane_199_parable_arithmetic.py` |

## НЕ ПРОВЕРЕНО — в обороте, но здесь не аудировано

Ни подтверждать, ни повторять, пока не проверено: это самая дешёвая работа в проекте.

| id | утверждение | детали, число, граница |
|---|---|---|
| `K-AUD-01` | "86 doublets, confirmed by two independent transcriptions" | we count 89 in our transcription (85 + 4 + 0) |
| `K-AUD-02` | "PRNG and hash-key ciphers are excluded" | not excluded — they are a **live** lane with partial coverage only (K-GEN-02…08) |
| `K-AUD-03` | "the big-book running key method gets dumber as the book grows" | true as a power statement (more offsets ⇒ higher wrong-key maximum), and it is exactly why bars must grow with the corpus; it is **not** an exclusion of the class |
| `K-AUD-04` | "the 0.66 % doublet rate must be designed to suppress repeats" | we agree on the rate (0.678 %) and we can now also say **where**: suppression is word-internal (K-STAT-05), which a naive "skip the key" story does not predict by itself |
| `K-AUD-05` | "AI/ML will crack it" (UC-GAN, CSA transliteration solvers) | those systems need a *known* cipher family or a *known* language pair; the OTP bound (K-EX-01) plus the flat monogram (K-STAT-09) gives them nothing to optimise |
| `K-AUD-06` | "the magic square / code pages are decorative" | not established either way — they are simply unmeasured by us (K-OPEN-07) |
| `K-AUD-07` | `SOLVED-PAGES.json` records each solved page's plaintext *and* its method, so plaintext can be paired with its ciphertext | it cannot, and the reason is now settled: the transcriptions contain **no solved page at all** (lane 201) |
| `K-COR-01` | Book pages (slots) transcribed | 57 · `data/krisyotam_runes.txt`, `analysis/lane_191_*` |
| `K-COR-02` | Runes in the whole transcription | 13 136 · same |
| `K-COR-03` | Unsolved runes (book pages 0–54) | **12 956** · same |
| `K-COR-05` | Book page 57 (slot 56) | `PARABLE`, 95 runes, **plaintext**, must never be scored as ciphertext · `analysis/lane_193*` rediscovered it unprompted at 53.8 % word validity vs ≤ 9.1 % everywhere else |
| `K-COR-06` | Sentence punctuation | `.` separates sentences; printed lines break mid-word, so line-based grouping is a layout artefact · `analysis/lane_199_parable_arithmetic.py` |
| `K-COR-07` | Word count and mean word length | 3 226 words / 4.07 runes (`-` only) or 3 344 / 3.90 (`.` also a separator) · `analysis/lane_197_word_repeats.py` |
| `K-COR-08` | Two independent transcriptions agree on page range 0–49 | per-range delta **+0** · `analysis/lane_191_*` vs relikd chunks |
| `K-COR-10` | Community claim: 86 doublets, reproduced by two independent transcriptions | our count is **89** (85 inside lines + 4 across line breaks + 0 across page breaks) · `analysis/lane_189*` |
| `K-COR-11` | The 57 slots are the 55 enciphered pages + `AN END` + `PARABLE`; the five solved pages are absent from every transcription | 12 956 + 85 + 95 = 13 136 = the whole corpus; word validity under all 58 affine maps over all slots peaks at 0.200 against a 0.538 control; a substitution-invariant scan finds minimum 5-8 violations of 24 positions across ~26 000 windows per page, with zero windows at <=2 · `analysis/lane_201_affine_sweep_wvr.py` |
| `K-COR-13` | The two transcriptions are the **same rune stream**; only separator placement is an opinion | 12 508 runes in both, byte-identical (after ordering the relikd chunks by numeric page — lexicographic order puts `p15-22` before `p3-7` and misaligns everything downstream); token starts 3 066 vs 2 956, shared 2 956, Jaccard 0.964; single-rune positions 244 vs 230, shared 230, Jaccard 0.943 · same script |
| `K-COR-14` | The 256-entry code table is present **verbatim** in the relikd transcription (32 rows × 8 columns) and is what krisyotam replaced with its 18 `&` and 9 `$` placeholders | the entries are not decimal: first symbol ∈ {0,1,2,3,4}, second from a 60-symbol alphanumeric set (`0-9 A-Z` plus `a-w` without `f`); 161 distinct of 256, so not a permutation · `data/sources/relikd_p40-53.txt`, `analysis/LANE-205-SEGMENTATION.md` §4 |
| `K-EX-02` | Simple substitution, Vigenère (all periods), autokey, chain addition | excluded by IoC + doublet + word-structure constraints · upstream ledger; our K-STAT-01/02 agree |
| `K-EX-04` | Word-level codebook | K-STR-04 · lane 197 |
| `K-EX-10` | Word-level and first-position structure variants (acrostic, per-word keystream reset) | K-STAT-06/07 · lane 194a |
| `K-EXT-02` | Community claim: every page carries an OutGuess payload | foreclosed: the shared 1 417-byte prefix is reproduced by a blank control (lanes 70, 94) |
| `K-EXT-03` | Payload as meta-parameters (`canon_256.bin`, pp49–51) | contested bytes resolved from master images by ink-height calibration; `canon_256.bin` stands, the `_decpref` variant refuted; the mod-29 stream is unambiguous over 32 variants |
| `K-EXT-04` | `HINTS-NEVER-USED.md` list (2012 P.S. number, wisdom/foolishness files, missing primes in the telnet connection, trailing-space anomalies, onion cookie hashes, maps) | an inventory of untouched hints; nothing in it is closed by us |
| `K-EXT-05` | The PARABLE audio precedent (`761.mp3` ID3 tags, 2013) | the parable first appeared in ID3 metadata of a guitar track a year before the book |
| `K-GEN-01` | glibc `random()%29`, gen 0 | **2³² = 100 %** · −13.0298 vs −12.0602 |
| `K-GEN-03` | PHP standard MT, three reductions | 378.9 M seeds · −4.7842 vs −4.24 |
| `K-GEN-04` | PHP actual `mt_rand` stream | ≈ 40–48 % of two timestamp eras (running) · −4.78…−4.80 |
| `K-GEN-05` | CPython 2.7 MT (`init_by_array`, 2³² object) | 0.75 % and climbing (2 slices of 6) · −4.80 |
| `K-GEN-06` | TeX (vdelete era) | ≈ 92 % · −3.4801 vs −3.4302 |
| `K-GEN-07` | Upstream's panel-gated S2 (Py2.7 `pair`/exact) | 52.054 % under mixed instruments, 0 crossers · 7.3071 vs 7.6342 |
| `K-INST-01` | Book-length scorer (`lp.score`, readable ≈ −4.24, noise ≈ −7.25) | calibrated: plants recover at −2.5…−4.8; a wrong-key sweep sits at −7.3 |
| `K-INST-02` | GPU drift-aware decoder (W = 4, supp = 0.8129, r ≤ 2), four generator families | parity gates pass (php 0/20 000 mismatches, py27 = 0); plants recovered |
| `K-INST-03` | Round-19 nine-register panel (`grind27`) | **eight of nine rows reproduce bit-exactly** from Gutenberg R19 corpora + the frozen Welsh substitute; CY's R19 input (4b3fd926, 524 561 B) is lost, so the 64/64 gate is unreachable |
| `K-INST-04` | Consequence of K-INST-03 | V1 = 55/64, V2 planted = bit-exact; R27-S2 must **not** be resumed from its parked checkpoint; adopt panel-R36 (bars 4.394 / 4.717) |
| `K-INST-05` | Rune sums / primes (Miller-Rabin, deterministic below 3.3 × 10²⁴) | calibrated against the PARABLE: reproduces 1259 / 1031 / 1229 and the prime reversal |
| `K-INST-06` | Power of our own decoder, measured per construction class | 200 trials, z vs 1024 nulls, bar z>5: **keyskip1 1.000**, keyskip2 0.265, **del2/del3 0.000**, free012 0.005, layer_sum 1.000, **layer_k1 0.000**, **vback 1.000**, **vdelete 0.000** · `analysis/lane_196_power_audit.py/.json`, lane 196 |
| `K-INST-07` | The two instruments fail on disjoint classes | our drift decoder scores vback at power 1.000 (z +11.3) where upstream's beam recovers the correct key 0/40; conversely upstream's panel gate covers registers and constructions (vdelete) that we score at 0.000 · lanes 196 + upstream R47 |
| `K-INST-08` | `del_k` (every k-th keystream rune discarded) is decidable, not blind | generating the consumed sequence (`lane_driver` spec field `gap`) takes power 0.000 -> **1.000**: plant recovered at rank 1 of 8192 for k = 1/2/3, z +65 · `analysis/lane_202_gap_family.py` |
| `K-INST-09` | The deletion class (`vdelete`, power 0.000) carries a strong signal but no cheap decoder | ceiling with the true alignment **0.590** of words read as English subsequences; the per-word shortcut scores the true key 0.100 against a null median 0.113 (91/120 nulls at or above truth), because per-word freedom multiplies the null faster than it helps the truth · `analysis/lane_204_vdelete_probe.py`, lane 204 |
| `K-STAT-01` | Index of coincidence × 29 | **0.99987** (uniform = 1.000) · recomputed here from `canonical_lines()` |
| `K-STAT-03` | Doublet rate for an additive-keystream control | 3.464 % · same lane, same code path |
| `K-STAT-06` | First rune of a word is not privileged | first/IoC interior = **1.003** (1.000 predicted) · same script |
| `K-STAT-07` | Word-position χ² = 58.0 is noise | 200-corpus null: median 41.4, p95 65.6 → p = 0.100 · same script |
| `K-STAT-09` | Monogram distribution | flat; no frequency attack · `analysis/CONTINUOUS-FORMULATION-RESULTS.md` §§1–4 |
| `K-STAT-10` | Word validity of the ciphertext (16 785-word rune lexicon, len > 2) | **1.1 %** vs random-stream null median 0.9 % / max 1.3 %; solved plaintext controls 52–88 % · `analysis/lane_193*` |
| `K-STR-01` | Word boundaries are preserved by the cipher | `-` separators are word boundaries; the first rune of a word carries no structure; no word-level transposition of runes · lanes 192 / 194a |
| `K-STR-02` | The cipher substitutes **position by position inside words** | combination of K-STR-01, K-STAT-06, K-STAT-08 · lanes 192–197 |
| `K-STR-03` | The doublet deficit is mechanism-side, not key-side | a soft anti-repeat rewrite sets the doublet rate regardless of how the keystream was built; the same conclusion is upstream's R10/R12-D1 retraction · lane 194c + upstream R10/R12-D1 |
| `K-STR-04` | No word-level codebook | K-STAT-08, with a planted codebook scoring 30 vs null p95 19 (power demonstrated) · lane 197 |
| `K-STR-06` | That arithmetic does **not** extend to the enciphered pages | 0 / 53 pages have all sentence sums prime; within-page-shuffle null median 0, p95 1 → p = 1.000 · same script |
| `K-STR-07` | ≥ 4 mechanisms reproduce the doublet statistic equally well, and none is preferred by the data | upstream R48-M1: ≥ 4 constructions give 86 doublets at N = 12 956 and are indistinguishable · upstream round 48 |
| `K-STR-08` | No prime-sum habit at **word** scale | natural rate 15.0 % (Self-Reliance) and 11.3 % (Mabinogion); the parable gives 6/23 = 26.1 % (P = 0.119 / 0.039) · `analysis/lane_200_sacred_primes.py` |
| `K-UNK-01` | Whether an external pad exists at all |  |
| `K-UNK-02` | The exact construction (additive vs deletion vs silent vs two-layer) |  |
| `K-UNK-03` | The plaintext language/register of the unsolved pages |  |
| `K-UNK-04` | Whether T7 (K-OPEN-05) reflects the generator or the book's typography |  |

## Эксперименты — чем именно решалось

| id | вопрос | вердикт | артефакт |
|---|---|---|---|
| `EXP-205-SEGMENTATION` | How does the transcription divide words, and does the split bias word-level bars? | pass | `` |
| `EXP-206-FLAG-DECODE` | Are the 70 screening flags of the tex vdelete-era sweep plaintexts? | negative | `` |
| `EXP-208-ALPHABET` | Is the corpus alphabet the 29 Gematria runes, and what did a wrong rune list cost? | pass | `` |
| `EXP-209-WORD-STATS` | Do the word-level instruments move once the tokenisation and the alphabet are repaired? | negative | `` |
| `EXP-211-PHP-SWEEP` | Does PHP's actual mt_rand stream, under the three standard reductions and both eras, produce a readable key? | negative | `` |
| `EXP-212-MONOGRAM-BOUND` | Can the monogram distribution separate a uniform keystream from an English-text one, without sweeping any key? | pass | `` |
| `EXP-213-PAGE-UNIFORMITY` | Is any single page of LP2 internally inconsistent with the construction the rest uses? | negative | `` |
| `EXP-213-REPEATS` | Are there repeated substrings long enough to betray a reused key, a duplicated passage or a Kasiski-style period? | negative | `` |
| `EXP-214-T7-VERDICT` | Does T7 (the clustering of long inter-doublet gaps) survive every admissible null? | negative | `` |
| `EXP-215-ARITHMETIC` | Is the unsolved block enciphered with a number-theoretic keystream, the family the book itself demonstrates on AN END? | negative | `` |
| `EXP-216-INTERRUPTERS` | Does the book's own interrupter mechanism rescue the arithmetic streams? | negative | `` |
| `EXP-217-SHARED-KEY` | Does the keystream restart on every page, as it does on AN END? | negative | `` |
| `EXP-218-BEAM` | Point the rig's own interrupter beam at the arithmetic streams, so the family is closed by search instead of by a greedy pass | negative | `` |
| `EXP-219-DOUBLETS` | Does LP2 repeat a rune next to itself as often as an iid stream must? | pass | `` |
| `EXP-219-HASH` | Is the keystream a hash expansion of a short book-grounded secret? | negative | `` |
| `EXP-220-ABA` | Were the missing doublets neutralised by inserting a symbol between them? | fail | `` |
| `EXP-221-TRANSITIONS` | Is the whole 29x29 off-diagonal block flat, and does the collision get resolved by a fixed increment? | pass | `` |
| `EXP-222-CHAIN` | Is the block a chain/differential cipher, where the first difference is the plaintext? | negative | `` |
| `EXP-223-BOUNDARY` | Is the no-repeat rule lexical, i.e. does it apply inside words only? | fail | `` |
| `EXP-224-SCHEDULE` | Are the surviving doublets at a periodic position, i.e. is the filter a schedule rather than a coin? | negative | `` |
| `EXP-225-SYMBOLS` | Does the filter exempt some runes, which would put the survivors on a few symbols? | fail | `` |
| `EXP-226-ARITH` | Do the arithmetic keystreams of lane 214 decode under the skip mechanism, where the rigid decoder was blind? | negative | `` |
| `EXP-226-CONTROL` | Under the measured skip mechanism, does the skip-aware beam still have the power its negatives claim? | pass | `` |
| `EXP-226-HASH` | Do the book-grounded hash streams of lane 218 decode under the skip mechanism? | negative | `` |
| `EXP-226-HASH-ALL` | Do all three hash expansions decode under the skip mechanism, judged against a null matched to the family? | negative | `` |
| `EXP-227-PARABLE` | Do the three sentences of the PARABLE really sum to 1259 / 1031 / 1229 under Gematria Primus, and is 1,595,277,641 what their product is? | pass | `` |
| `EXP-AUDIT-1` | Do the claims the ledger still carries as unverified survive being recomputed from the files we actually hold? | pass | `` |
| `EXP-AUDIT-2` | Do the corpus-comparison and word-level claims survive recomputation? | pass | `` |

