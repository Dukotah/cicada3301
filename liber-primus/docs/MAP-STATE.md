# LP2 — map state (generated)

_Generated from `analysis/map-ledger.jsonl` by `analysis/map_ledger.py build`._
_Do not edit by hand: append a record and rebuild. Narrative map: `docs/LP2-KNOWN-MAP.md`._
_Schema follows `mak777uh/marfagenez` `kg/claims.jsonl`: epistemic + evidence pinned by sha256 + relations._

claims: **162** — bounded 43, established 59, open 20, superseded 36, unverified 4

experiments: **53**

## Frontier

| signal | count | meaning |
|---|---|---|
| claims without evidence | 28 | not admissible as established |
| evidence artifacts drifted | 3 | the file changed after the claim was pinned |
| refuted claims still cited | 0 | a live claim leans on a superseded one |

Without evidence: K-COR-04, K-EX-03, K-EX-05, K-EX-06, K-EX-08, K-OPEN-01, K-OPEN-02, K-OPEN-03, K-OPEN-04, K-OPEN-05, K-OPEN-06, K-OPEN-07, K-OPEN-08, K-OPEN-09, K-OPEN-10, K-GEN-02, K-GEN-08, K-GEN-09, K-EXT-01, K-EXT-03, K-EXT-04, K-EXT-05, K-EXT-06, K-INST-03, K-UNK-01, K-UNK-02, K-UNK-03, K-UNK-04

Drifted:
* K-COR-12 — analysis/lane_205_corpus_segmentation.py (changed)
* K-STAT-11 — analysis/lane_205_corpus_segmentation.py (changed)
* K-STAT-18 — analysis/lane_195_t7_ordering.py (changed)

## Do not repeat: rejected or bounded

* **K-AUD-02** — bounded negative: "PRNG and hash-key ciphers are excluded"
  * not excluded — they are a **live** lane with partial coverage only (K-GEN-02…08) · [promoted unverified -> bounded 2026-12-11] true only in the narrow reading. As a *direct* keystream every plaintext-independent source is excluded by mechanism (K-EX-18): P(c_i = c_i+1) is exactly 1/29 for any of them and the book reads 1/150. As a *coverage* statement it is false: glibc gen 0 (K-GEN-01), PHP (K-GEN-03/04), CPython (K-GEN-05), TeX (K-GEN-06) and the hash expansions under the skip-aware beam (K-EX-21) are swept, but glibc's other state conventions (K-GEN-02) and upstream's 25-cell queue (K-GEN-…
* **K-AUD-05** — **rejected**: "AI/ML will crack it" (UC-GAN, CSA transliteration solvers)
  * those systems need a *known* cipher family or a *known* language pair; the OTP bound (K-EX-01) plus the flat monogram (K-STAT-09) gives them nothing to optimise · [promoted unverified -> superseded 2026-12-11] withdrawn as unfalsifiable rather than refuted. It makes no prediction that could fail, and the thing it assumes is absent: an ML search needs structure to optimise, and the OTP bound (K-EX-01) together with the flat monogram and flat bigrams (K-STAT-15, K-STAT-20's off-diagonal, K-STAT-23) leaves nothing at first or second order. The published attempts need a known cipher family or a k…
* **K-AUD-06** — bounded negative: "the magic square / code pages are decorative"
  * not established either way — they are simply unmeasured by us (K-OPEN-07) · [promoted unverified -> bounded 2026-12-11] split verdict. The code table is *not* obviously arbitrary: its first field is 60/58/65/56/17, chi-square 29.4 on 4 df, p about 6e-6, which is hard to get from a decorative list (K-COR-23). The 5 x 5 square on page 16 remains unmeasured by us, so 'decorative' is unsupported for the table and undecided for the square; both stay under K-OPEN-07
* **K-AUD-07** — **rejected**: `SOLVED-PAGES.json` records each solved page's plaintext *and* its method, so plaintext can be paired with its ciphertext
  * it cannot, and the reason is now settled: the transcriptions contain **no solved page at all** (lane 201) · [promoted unverified -> superseded 2026-12-11] the premise fails twice over: `SOLVED-PAGES.json` exists neither in data/ nor in analysis/, and the transcriptions contain no solved page at all, so plaintext cannot be paired with ciphertext from them (K-COR-11). The pairing is done from the annotated corpus instead, which is what tests/validate.py does when it re-derives the five known solves
* **K-COR-04** — **rejected**: Book page 55
  * `AN END`, 85 runes, not ciphertext · slot 55
* **K-COR-06** — **rejected**: Sentence punctuation
  * `.` separates sentences; printed lines break mid-word, so line-based grouping is a layout artefact · `analysis/lane_199_parable_arithmetic.py` · [promoted unverified -> superseded 2026-12-11] sentence punctuation is settled inside K-STR-06's recomputation, and the line-break reading is K-COR-12's
* **K-COR-07** — **rejected**: Word count and mean word length
  * 3 226 words / 4.07 runes (`-` only) or 3 344 / 3.90 (`.` also a separator) · `analysis/lane_197_word_repeats.py` · [promoted unverified -> superseded 2026-12-11] the census is K-COR-22/25's; these two figures split words at line breaks
* **K-COR-08** — **rejected**: Two independent transcriptions agree on page range 0–49
  * per-range delta **+0** · `analysis/lane_191_*` vs relikd chunks · [promoted unverified -> superseded 2026-12-11] K-COR-24 establishes the stronger statement: the two transcriptions are the same stream over all 57 slots, not just pages 0-49
* **K-COR-09** — **rejected**: The "+232 tail" corpus discrepancy
  * book page 50 has no runes (numeral table), so later pages shift one slot; slots 40–52 = relikd's 3 008 exactly · `analysis/lane_191_*`
* **K-COR-10** — **rejected**: Community claim: 86 doublets, reproduced by two independent transcriptions
  * our count is **89** (85 inside lines + 4 across line breaks + 0 across page breaks) · `analysis/lane_189*` · [promoted unverified -> superseded 2026-12-11] superseded by K-STAT-24: the community's 86 is right and our 89 was the Y-deletion artefact
* **K-COR-11** — **rejected**: The 57 slots are the 55 enciphered pages + `AN END` + `PARABLE`; the five solved pages are absent from every transcription
  * 12 956 + 85 + 95 = 13 136 = the whole corpus; word validity under all 58 affine maps over all slots peaks at 0.200 against a 0.538 control; a substitution-invariant scan finds minimum 5-8 violations of 24 positions across ~26 000 windows per page, with zero windows at <=2 · `analysis/lane_201_affine_sweep_wvr.py` · [promoted unverified -> unverified 2026-12-11] pinned by the provenance audit: 2 of 2 quoted numbers occur in analysis/CONTINUOUS-FORMULATION-RESULTS.md -- located, not recomputed · [promoted unverified -> superseded 2026-12-11] the census arithmetic is verified and the affine word…
* **K-COR-12** — **rejected**: A line break splits a word and **carries no marker** in either transcription
  * proof is the solved page: `INSTAR T` + `UNNELING`, `OWN C` + `IRCUMFERENCES`, `TH` + `E`. Rule A (a line joins the previous line unless that line ends with a separator) returns the PARABLE's 20 tokens with **zero** single-rune artefacts. Corpus under rule A: **3 066 tokens, 12 508 runes, mean 4.080** (relikd) / 2 956, 4.231 (krisyotam). A tokeniser that breaks at every line break gives 3 518 tokens, mean 3.555, 14.35 % single-rune · `analysis/lane_205_corpus_segmentation.py`, `analysis/LANE-205-SEGMENTATION.md`
* **K-COR-13** — **rejected**: The two transcriptions are the **same rune stream**; only separator placement is an opinion
  * 12 508 runes in both, byte-identical (after ordering the relikd chunks by numeric page — lexicographic order puts `p15-22` before `p3-7` and misaligns everything downstream); token starts 3 066 vs 2 956, shared 2 956, Jaccard 0.964; single-rune positions 244 vs 230, shared 230, Jaccard 0.943 · same script · [promoted unverified -> unverified 2026-12-11] pinned by the provenance audit: 2 of 2 quoted numbers occur in analysis/LANE-205-SEGMENTATION.md -- located, not recomputed · [promoted unverified -> superseded 2026-12-11] the stream identity is established independently by K-COR-24 (delta +0…
* **K-COR-15** — **rejected**: Correct corpus: 13 136 runes, 12 956 of them enciphered, 2 945 tokens, mean 4.460 runes per word, 2.99% single-rune tokens
  * the alphabet is lp.gematria.GEMATRIA, 29 runes including Y = U+16A3. A hand-written literal that dropped Y deleted 452 runes and produced the earlier 12 508 / 3 066 / 4.080 / 7.96% figures. Both transcriptions hold exactly the 29 Gematria runes and no other glyph.
* **K-COR-23** — **rejected**: The 256-entry code table is confirmed verbatim, and its first field is not uniform: 0 appears 60 times, 1 58, 2 65, 3 56, and 4 only 17
  * 32 rows x 8 columns = 256 entries, 161 distinct, in the relikd transcription. The second symbol comes from a 60-value class, 0-9 A-Z a-x, of which 59 occur: f is absent throughout, so the earlier note that said 'a-w without f' had the range wrong in one direction and right in the other. The first field is the new part: counts 60/58/65/56/17 against 51.2 each is chi-square 29.4 on 4 df, p about 6e-6, driven entirely by the digit 4 being used at a third of the expected rate. Since 4 x 64 = 256, a four-group reading with 4 as an overflow marker is tempting but the group totals 60/58/65/56 do not…
* **K-COR-27** — **rejected**: The 256-entry code table is a byte written in mixed radix: value = 60 * digit + symbol index spans exactly 0..255, the digit census is 60/58/65/56/17 against the predicted 60/60/60/60/16 (chi-square 0.81 on 4 df), and digit 4 occurs in 17 of 17 cells only with second symbols from the hexadecimal range -- which is what staying under 256 forces
  * K-COR-23 called digit 4 an anomaly on the strength of chi-square 29.4 on 4 df (p ~ 6e-6) against 51.2 per digit, and that null was wrong: the notation is four groups of sixty over a 60-symbol alphabet plus a sixteen-tail, so 4*60 + 16 = 256 and the expected census is what the table actually shows. The restriction is not a habit but arithmetic -- 60*4 = 240, so digit 4 may only take indices 0..15 -- and it holds in every one of the 17 digit-4 cells, which is the independent confirmation that the reading is the intended one. The table is therefore a 256-code rendition of the bytes 0..255, and i…
* **K-EX-01** — bounded negative: One-time pad / uniformly random keystream
  * ciphertext-only entry is information-theoretically closed; no statistic can open it · OTP theorem; `LP2-PLAN…` §11
* **K-EX-02** — bounded negative: Simple substitution, Vigenère (all periods), autokey, chain addition
  * excluded by IoC + doublet + word-structure constraints · upstream ledger; our K-STAT-01/02 agree · [promoted unverified -> bounded 2026-12-11] argued from measurements we now hold: a substitution leaves IoC x 29 unchanged, and the block reads 1.00203 where English reads ~1.7 (K-STAT-28), so substitution is out; a periodic Vigenere key is a plaintext-independent keystream and is out by mechanism (K-EX-18); chain addition is out on its own census (K-EX-17)
* **K-EX-03** — **rejected**: Additive running key over ~200 texts, skip-aware, both signs, both atbash, all offsets
  * closure is **by exhaustion of ~200 texts**, not by mechanism: a correct running key decodes to −4.45…−4.70 while wrong texts sit at −5.75…−5.88 (power 95–98 %) · upstream R10/R12-D1 + R26-B (partially run)
* **K-EX-04** — bounded negative: Word-level codebook
  * K-STR-04 · lane 197 · [promoted unverified -> bounded 2026-12-11] the word-level codebook negative is K-STR-04's, whose planted control scores 30 against a null p95 of 19 -- so the negative has demonstrated power
* **K-EX-05** — bounded negative: glibc `random()%29`, state-generation 0, full key space
  * 2³² = 4 294 967 296 seeds; best −13.0298 against bar −12.0602; 0 hits · lane 198
* **K-EX-06** — bounded negative: PHP `mt_rand` under three reductions of standard MT seeding (drift decoder)
  * 378.9 M seeds, best −4.7842 vs readable −4.24, 0 flags · lane 186
* **K-EX-07** — bounded negative: PHP's **actual** `mt_rand()%29` stream (mt_srand seeding + `RAND_RANGE` scaling), both eras
  * 6 lanes × 12–30 M seeds, best −4.78…−4.80, 0 flags; parity vs `php-cli 8.5.4` bit-exact (0/20 000 mismatches) · lanes 188/190, running lane
* **K-EX-09** — bounded negative: TeX-era timestamp seeds (vdelete era)
  * best −3.4801 against bar −3.4302 → below the bar; 0 flags crossing · `analysis/tex_vdelete_era.log`
* **K-EX-10** — bounded negative: Word-level and first-position structure variants (acrostic, per-word keystream reset)
  * K-STAT-06/07 · lane 194a · [promoted unverified -> bounded 2026-12-11] the first-position and per-word variants are excluded by K-STAT-29 (chi-square 29.9 on 28 df, ratio 1.006) plus K-STAT-08's word-level negatives
* **K-EX-11** — bounded negative: PHP mt_rand under the three standard reductions, both eras, is a completed negative
  * 378.9 M seeds (six lanes of 63.15 M), best -4.78..-4.80 against the readable level, zero flags. Bounded: the sweep covers the three document reductions of mt_srand seeding and not an arbitrary seeding object, so an exotic pre-hash is not excluded.
* **K-EX-13** — bounded negative: Number-theoretic keystreams, plain additive, both signs: swept and negative
  * 16 generators, 4 survive the flatness prefilter, all decode to noise (-7.47 against a shuffled-stream null of -7.48; readable -4.24). Bounded in two ways: the interrupters the book uses on AN END (every F a candidate null) are not modelled here, and the generator list is finite -- digits of pi/e/sqrt2 are included, OEIS-style sequences are not.
* **K-EX-14** — bounded negative: Arithmetic keystreams with the interrupter mechanism: no page decodes
  * four prefiltered streams times both signs times 55 pages, greedy F-null decisions: best page -6.877, median -7.51, readable -4.24, nothing above -5.5. Bounded: the decisions are greedy, not a beam, so this says 'greedy finds nothing', not 'no decision set works' -- the honest next step is a beam on the few pages where greedy lifted the score most.
* **K-EX-15** — bounded negative: Hash-expanded keystreams from book-grounded secrets: negative, and the bound is the secret list
  * 1 926 streams, best full decode -7.46 against readable -4.24. Bounded in the way that matters: the hash constructions are exhaustive (three standard expansions, three hashes, both signs, unbiased symbol extraction), but the secret list is 107 entries -- this says nothing about a secret that is not a word or number the book itself puts on the page.
* **K-EX-16** — bounded negative: The glibc family was swept with a decoder blind to the deletion class, so the same 2^32 is being re-swept with the exact deletion DP
  * K-EX-05 closed glibc random()%29 over the full 2^32 with the keyskip instrument, whose measured power on the deletion class is 0.000 (lane 196). The exact V-DELETE DP exists and runs at 4-7 k seeds/s, so a full-range vdelete sweep costs about 200 hours; it is running for glibc with a checkpoint. Until it finishes, the statement 'glibc is excluded' covers keyskip and periodic deletions, not arbitrary ones.
* **K-EX-17** — bounded negative: The chain/differential class is refuted: the first difference of LP2 is not a language
  * if c_i = c_i-1 + p_i then the first difference is the plaintext, so its monogram must look like a language; it measures IoC x 29 = 1.0266 against ~1.7 needed, quadgram score -7.463 which is noise, and the second difference is flatter still (1.0026). The same model also fixes the doublet rate to the plaintext frequency of rune F, demanding 0.0067 against 0.022 for English (~12 sigma). Both signs and both orders are covered
* **K-EX-18** — bounded negative: Every keystream independent of the plaintext is excluded as the LP2 block's direct keystream: for c = p + k with any plaintext, P(c_i = c_i+1) is exactly 1/29, and the book gives 1/150
  * this closes by mechanism, not by search, the whole seed-sweep class at once -- glibc, MT19937, PHP, hash chains, primes, totient and the arithmetic families -- because no choice of seed inside those families can change the doublet rate. Two escape routes remain and they are not equivalent: (a) an output step that depends on the plaintext (a re-draw filter), which consumes the underlying stream and so desynchronises a fixed-seed scan after about 29 runes -- the mean waiting time to the first collision under geometric(1/29) -- meaning a straight scan can never show more than a few dozen correct…
* **K-EX-19** — bounded negative: Under a skip-on-repeat mechanism every statistic computed on pointwise alignment loses its power, so a plain keystream sweep is uninformative about the key space, not evidence about it
  * their measurement: a tableau/transition-table statistic that gives z 34-42 on a planted stream falls to z 1.2 once the 81% skip rule is applied. The mirror of it on the decoding side: with a skip-on-repeat cipher even the correct key admits two valid readings wherever k[j+1] - k[j] = c[i] - c[i-1], about 6-7% of positions on English, and a greedy reader without a language check loses sync after 21-125 runes. This is K-EX-18's desynchronisation seen from the other end. Practical consequence for the rig: negatives from decoders that assume pointwise c = p + k (the plain and drift screens) do no…
* **K-EX-20** — **rejected**: The arithmetic and hash families are closed under the skip mechanism as well, so the soundness hole K-EX-19 opened for them is now patched
  * lane 214 and lane 218 closed both families with decoders that assume 1:1 key alignment; the block refutes that assumption, and a rigid decode of a correctly enciphered page reads -6.69 to -6.88 where the skip-aware beam returns -3.995, so those nulls were unsound in principle. Re-decoded with the validated skip-aware beam: 16 arithmetic generators x 2 signs give best -7.124 against a null max of -7.165, and 1065 hash decodes (107 secrets x 3 hashes, chain expansion) give best -7.080 against an expected noise maximum of -7.063. Both at chance. Bound: the hash patch covers chain expansion, sign…
* **K-EX-21** — bounded negative: The hash-expanded keystream family is closed under the skip mechanism for all three expansions and both signs
  * supersedes the hash half of K-EX-20, which covered chain expansion at sign -1 only. 1 065 decodes per family against matched nulls: chain -7.080 vs -6.998 expected, counter -6.981 vs -7.013, digest29 -7.032 vs -7.004, sign +1 chain in the same band. All at chance and none within 1.4 of the candidate bar. K-EX-20's arithmetic half stands (best -7.124 against a null max of -7.165). Bound: prefix 900 of 12 956 runes, beam width 32, max 3 skips, 107 secrets -- so the secret list, not the construction or the decoder, is what limits this
* **K-EX-22** — bounded negative: The block-linear (Hill) class is excluded at every key by the doublet census, and the page-16 square's matrix is not a Hill key for the block: on KJV-in-runes at the corpus length, 200 random invertible 5x5 matrices mod 29 produce 445.5 +- 28.2 doublets (min 367) against the measured 86, z = -12.8, and the square's matrix used as the key scores -7.4718 where random keys give -7.4955 +- 0.0159 with a max of -7.4590 over 200 draws
  * Two independent measurements, one of which needs no key search. The doublet argument is structural: for a fixed matrix on non-overlapping 5-blocks every output symbol is a non-zero linear functional of the block, so P(repeat) is 1/29 whatever the key and whatever the plaintext (the empirical ceiling, 3.33 % for the readable baseline, is above 1/29 anyway). Hill is therefore the first class this project has excluded without running a decoder: the census alone does it. The direct decode confirms the same thing from the other side -- the square's matrix lands at the 6.5th percentile of random ke…
* **K-EX-23** — bounded negative: A prime-indexed self-key is excluded: k_i = book[prime_i mod N] and its three natural variants decode to at best -7.4551 against a matched null of -7.5039 +- 0.0190 whose maximum is -7.4498
  * The construction was not covered by anything we held: K-EX-12 is an additive concatenated keytext, K-EX-18 is a plaintext-independent stream and a book-indexed stream is derived from the book, K-COR-19 excludes only the residue stream (prime_i - 1) mod 29 that solves AN END. The null matters here and a naive one would have lied: index streams are not iid, so the control uses the same prime sequence at a random phase, which preserves every structural property except the choice of phase. Readable is -4.018 and noise -7.497.
* **K-EX-24** — bounded negative: The 256-byte payload is opaque to every surface test: no magic number at any offset (the single 0x99 is what one byte of chance looks like in 256 bytes), no text in any of the 512 case-ambiguous transcriptions (best printable share 104 of 256, longest printable run 5, zero variants with a run of 12 or more), none in eight reading orders, and its rune reading scores -7.3753 against a null of -7.4892 +- 0.1427
  * This is what a negative on a payload should look like: the tests are cheap and exhaustive over the transcription freedom we actually have. The nine cells where the transcriber's own decimal rendering disagrees with the notation are all case-ambiguous glyphs (I/i, l/L, O/o, W/w), which bounds the enumeration at 2^9 rather than the 2^41 that a naive case sweep over the whole table would imply.
* **K-EX-25** — bounded negative: The 256-byte payload is no elementary stream: it matches the totient stream that solves AN END at 18 of 256 symbols and the primes mod 29 at 21 of 256, both exactly the expected maximum of a 256-offset search, with prime and totient bytes at 4-5 of 256 and the digits of pi, e and phi at 15-19 of 256 in three encodings
  * The reference rate makes this easy to read: two unrelated mod-29 sequences of 256 symbols agree 8.8 times on average with sd 2.9, so 18 and 21 look like signal only until one remembers that the search is over 256 offsets -- the expected maximum of 256 draws is about 18. Both land there, which is what a null maximum looks like. Byte comparisons are harsher still: one match per offset is chance, and the best observed is 5. The 16-bit readings (both endiannesses) show no length field and no header.
* **K-EX-26** — bounded negative: Re-running the payload-as-key test on the three bytes the code pages correct changes nothing: the skip-aware beam gives -6.732 for the corrected payload against -6.744 for the canonical file, both far below the -5.5 confirm bar, and the period-256 corpus reading gives -7.242 against -7.232 at beam width 64
  * Campaign XVIII's negative (best -6.756, zero hits over -5.5) was measured on canon_256.bin. Lane 235 established that the book itself reads three of those bytes differently -- the case pairs 1l, 0l, 3I -- so the test was re-run rather than assumed, with the same instrument and the same 55 pages, both signs and both atbash states. Three symbols of 256 move the best score by 0.012 in the corrected direction and in the same place (page 15, sign -1, atbash on), which is what a key difference of three positions should do. The bound is the reduced beam width on the whole-corpus reading.
* **K-EX-27** — bounded negative: The payload is not an RSA modulus and not any of the three 2048-bit onion objects: as a big integer it is 2048 bits with the top bit set but its low byte is 0x50, so it is even and cannot be a modulus, and it agrees with rsahex_avowy_3301, rsahex_cu343_761 and rsahex_fv7ly_1033 at 3, 1 and 1 bytes of 256 in either direction
  * The width is the reason this needed doing: 2048 bits is exactly the RSA material the operators published, and three 256-byte files in analysis/armada_osint/onions_ibotpeaches are named for it. Both readings are dead by arithmetic rather than by taste -- a modulus must be odd, and this is even in big-endian and would drop to 2047 bits in little-endian. The same search shows where the blob already lived in this repository: analysis/round18/L5-payload/payload_resolved.bin is byte-identical, so the object has been in hand since round 18 under a different name.
* **K-EXT-02** — bounded negative: Community claim: every page carries an OutGuess payload
  * foreclosed: the shared 1 417-byte prefix is reproduced by a blank control (lanes 70, 94) · [promoted unverified -> bounded 2026-12-11] foreclosed on our side: the shared 1 417-byte prefix is reproduced by a blank image control, which is what makes 'every page carries a payload' untenable
* **K-EXT-09** — bounded negative: The code pages arbitrate the contested bytes: of 34 renderings of the payload, canon_256.bin (identical to p256_00.bin) is uniquely closest at 253 of 256, every variant that departs from it at the seven non-case offsets loses one to five more matches, and the only three surviving differences are the case pairs 1l, 0l, 3I where the code pages read lowercase l, lowercase l and uppercase I
  * `analysis/pp49_51/variants/` holds 32 renderings plus two canonical files, and the contested offsets across them are exactly {25, 45, 50, 165, 175, 182, 199, 215, 237, 246}. The code pages are an independent rendering of the same glyphs in a notation with its own bounded ambiguity (nine cells, all case pairs), so the agreement spectrum is a test and not a vote: the mismatch counts run 3, 4, 5, 6, 7, 8, 9 in strict order of how many of those offsets a variant flips, with canon_256.bin alone at 3. That confirms the ink-height resolution at every contested offset except the three case pairs -- a…
* **K-EXT-10** — **rejected**: The contested-cell list is ten, not seven, and the three extra cells are undecidable from the masters: offsets 45, 50 and 246 (cells 1l, 0l, 3I) were never adjudicated, all three differ by exactly 26 — the A->a step of the alphabet — and the campaign's own ink calibration measures the printed bare stroke at 8 px wide and 67-68 px tall whether the transcription calls it I or l, so the payload is ambiguous across eight mutually indistinguishable readings
  * This is a correction to K-EXT-09, which is the claim I made one lane earlier. The evidence that fixed it is the campaign's own sentence: CONTESTED-BYTES-RESOLVED.md adjudicates 25, 165, 175, 182, 199, 215 and 237, and states that capital I and lowercase l are drawn with identical ink — 'a property of the printed page, not a limit of the classifier'. None of 45, 50 or 246 is in that list, so the code-page reading there is a transcriber convention competing with another transcriber convention. All eight readings are valid byte strings, all have 161 distinct values (the birthday expectation), so…
* **K-EXT-12** — **rejected**: The PDF page index is not an address for a book page: identity has to be established by content each time. PDF page 67 is the code table (community 66.jpg), but PDF 58 is not the long rune page the label 57.jpg describes and PDF 34 is not the magic-square page, so no constant offset relates the two numbering schemes
  * This closes a route before anyone spends a session on it. The obvious plan for the 86 doublets is to render the page a doublet sits on and look at whether the glyph is drawn once or twice -- but that needs the address, and the address does not exist yet. Line-count heuristics do not rescue it either: at 200 dpi a dense rune page collapses into one dark band under any threshold that keeps the glyph strokes, so the printed line structure has to be segmented properly rather than inferred. The way forward is a content-based index (segmentation plus glyph counting, or the page index of a project t…
* **K-GEN-01** — **rejected**: glibc `random()%29`, gen 0
  * **2³² = 100 %** · −13.0298 vs −12.0602 · [promoted unverified -> unverified 2026-12-11] pinned by the provenance audit: 2 of 2 quoted numbers occur in analysis/CONTINUOUS-FORMULATION-RESULTS.md -- located, not recomputed · [promoted unverified -> superseded 2026-12-11] restates K-EX-05, which carries the sweep's own bound
* **K-GEN-03** — **rejected**: PHP standard MT, three reductions
  * 378.9 M seeds · −4.7842 vs −4.24 · [promoted unverified -> unverified 2026-12-11] pinned by the provenance audit: 1 of 1 quoted numbers occur in analysis/CONTINUOUS-FORMULATION-RESULTS.md -- located, not recomputed · [promoted unverified -> superseded 2026-12-11] restates K-EX-06, which carries the sweep's own bound
* **K-GEN-04** — bounded negative: PHP actual `mt_rand` stream
  * ≈ 40–48 % of two timestamp eras (running) · −4.78…−4.80 · [promoted unverified -> bounded 2026-12-11] the sweep is live and its coverage is the log: 1.94 % of 2^32 on both PHP-actual slices, best -4.8103, zero flags, eta ~93 h
* **K-GEN-05** — bounded negative: CPython 2.7 MT (`init_by_array`, 2³² object)
  * 0.75 % and climbing (2 slices of 6) · −4.80 · [promoted unverified -> bounded 2026-12-11] the sweep is live: 37.59 % of the two CPython 2.7 slices at ~51 k seeds/s, best -4.7902, zero flags, eta ~5.3 h
* **K-GEN-06** — **rejected**: TeX (vdelete era)
  * ≈ 92 % · −3.4801 vs −3.4302 · [promoted unverified -> unverified 2026-12-11] pinned by the provenance audit: 2 of 2 quoted numbers occur in analysis/tex_vdelete_era.log -- located, not recomputed · [promoted unverified -> superseded 2026-12-11] restates K-EX-09, whose artifact is analysis/tex_vdelete_era.log
* **K-GEN-07** — bounded negative: Upstream's panel-gated S2 (Py2.7 `pair`/exact)
  * 52.054 % under mixed instruments, 0 crossers · 7.3071 vs 7.6342 · [promoted unverified -> unverified 2026-12-11] pinned by the provenance audit: 1 of 3 quoted numbers occur in analysis/LP2-PLAN-BY-IMPACT-2026-12.md; not located: 52.054, 7.3071 -- located, not recomputed · [promoted unverified -> bounded 2026-12-11] upstream-reported and never run by us; recorded so the gap is visible, not as a result
* **K-GEN-09** — bounded negative: Generator streams in the aggregate (upstream R48-M1)
  * ≈ 8.2 × 10¹¹ streams walked, 0 hits, 60 near-misses ≤ 11 runes · —
* **K-INST-02** — bounded negative: GPU drift-aware decoder (W = 4, supp = 0.8129, r ≤ 2), four generator families
  * parity gates pass (php 0/20 000 mismatches, py27 = 0); plants recovered · [promoted unverified -> unverified 2026-12-11] pinned by the provenance audit: 1 of 1 quoted numbers occur in analysis/CONTINUOUS-FORMULATION-RESULTS.md -- located, not recomputed · [promoted unverified -> bounded 2026-12-11] the drift-aware GPU decoder exists and is exercised by the running sweeps; its coverage claim is bounded by what those logs report
* **K-INST-04** — **rejected**: Consequence of K-INST-03
  * V1 = 55/64, V2 planted = bit-exact; R27-S2 must **not** be resumed from its parked checkpoint; adopt panel-R36 (bars 4.394 / 4.717) · [promoted unverified -> unverified 2026-12-11] its numbers trace to no artifact on disk (4.394, 4.717); treat the number as remembered, not measured, until someone re-runs the lane · [promoted unverified -> superseded 2026-12-11] its bars 4.394 / 4.717 trace to no artifact on disk, so the consequence it draws is remembered rather than measured; it must be re-derived before use
* **K-INST-06** — bounded negative: Power of our own decoder, measured per construction class
  * 200 trials, z vs 1024 nulls, bar z>5: **keyskip1 1.000**, keyskip2 0.265, **del2/del3 0.000**, free012 0.005, layer_sum 1.000, **layer_k1 0.000**, **vback 1.000**, **vdelete 0.000** · `analysis/lane_196_power_audit.py/.json`, lane 196 · [promoted unverified -> unverified 2026-12-11] pinned by the provenance audit: 4 of 4 quoted numbers occur in analysis/CONTINUOUS-FORMULATION-RESULTS.md -- located, not recomputed · [promoted unverified -> bounded 2026-12-11] per-class power figures come from the engine that produced them and are used as the caveat on every negative in the map
* **K-INST-07** — bounded negative: The two instruments fail on disjoint classes
  * our drift decoder scores vback at power 1.000 (z +11.3) where upstream's beam recovers the correct key 0/40; conversely upstream's panel gate covers registers and constructions (vdelete) that we score at 0.000 · lanes 196 + upstream R47 · [promoted unverified -> unverified 2026-12-11] pinned by the provenance audit: 2 of 2 quoted numbers occur in analysis/CONTINUOUS-FORMULATION-RESULTS.md -- located, not recomputed · [promoted unverified -> bounded 2026-12-11] the disjointness of the two instruments' blind spots is a reading of the same power audit
* **K-INST-08** — bounded negative: `del_k` (every k-th keystream rune discarded) is decidable, not blind
  * generating the consumed sequence (`lane_driver` spec field `gap`) takes power 0.000 -> **1.000**: plant recovered at rank 1 of 8192 for k = 1/2/3, z +65 · `analysis/lane_202_gap_family.py` · [promoted unverified -> unverified 2026-12-11] pinned by the provenance audit: 2 of 2 quoted numbers occur in analysis/CONTINUOUS-FORMULATION-RESULTS.md -- located, not recomputed · [promoted unverified -> bounded 2026-12-11] del_k decidability is a statement about the instrument, demonstrated in the lane that built it
* **K-INST-09** — bounded negative: The deletion class (`vdelete`, power 0.000) carries a strong signal but no cheap decoder
  * ceiling with the true alignment **0.590** of words read as English subsequences; the per-word shortcut scores the true key 0.100 against a null median 0.113 (91/120 nulls at or above truth), because per-word freedom multiplies the null faster than it helps the truth · `analysis/lane_204_vdelete_probe.py`, lane 204 · [promoted unverified -> unverified 2026-12-11] pinned by the provenance audit: 4 of 4 quoted numbers occur in analysis/CONTINUOUS-FORMULATION-RESULTS.md -- located, not recomputed · [promoted unverified -> bounded 2026-12-11] the deletion class carries signal but no cheap decoder;…
* **K-INST-10** — bounded negative: A sweep flag is not a candidate: flags must be decoded before they are counted
  * the tex vdelete-era sweep raised 70 screening flags and its best raw score (-3.4801) sits above the readable level of the plain scorer, yet decoding all 70 gives readability max -6.188 against -6.264 for random same-family keys (English ~-2.2). The trap: the bigram DP manufactures TH/THE-shaped fragments, so the decoded noise reads plausible at a glance. Rule: a flag enters the queue only after its text is produced, and its bar is the decoded control, not the raw score.
* **K-INST-11** — bounded negative: Six analysis scripts still carry hand-written rune literals that drop Y, but none of them feeds a recorded claim
  * audited every .py under analysis/ for rune sets of eight or more symbols: lane_172, lane_175, lane_178, lane_183, round20/N1/control and structure_analysis omit U+16A3. None is cited in the ledger, so no recorded verdict depends on them -- but a rerun of any of them would repeat the defect, and the crib lanes among them produced negatives that were once believed informally. New lanes take the alphabet from lp.gematria only.
* **K-OPEN-05** — **rejected**: T7 — clustering of long inter-doublet gaps
  * r = +0.380, p = 0.0010 (independent check 0.00025); it is the only measured structure with no generative explanation · ordering-sensitive statistic with a smooth-heterogeneity plant
* **K-OPEN-12** — **rejected**: The visible tokenisation is **not** the plaintext word division (or the plaintext is not English)
  * after the segmentation repair the tokens are still **0.63 runes longer** per word than English encoded into runes (4.346 vs 3.721), with a systematic excess from length 6 upward. Under a boundary-preserving substitution the token lengths *would* be the plaintext word lengths, and they are not · a second class of inserted material exactly two runes long; or a non-English register check (upstream R36 registers) against the corrected distribution
* **K-OPEN-14** — bounded negative: What produces the 5.2x suppression of adjacent equal runes, and is it in the cipher or in the transcription?
  * reopens K-OPEN-05, which K-STAT-18 had closed on a misread null. The census cannot separate a cipher-side re-draw from a transcription that merged a doubled glyph, because both produce the same count; the discriminating evidence is the page masters, where a doubled rune is either drawn or not. Prediction if it is transcription: the block is ~360 runes longer than the transcription and every decoder built on it is misaligned at those points. Prediction if it is the cipher: a retry step that consumes the stream, which K-EX-18 turns into the central modelling problem · [promoted open -> bounded …
* **K-OPEN-15** — bounded negative: The 256-byte payload may be the block's own key material: a periodic key with a consuming filter is precisely the escape K-EX-18 leaves open, and the book would then carry its pad internally
  * K-EX-18 excludes every plaintext-independent keystream by the doublet census, but its escape (a) is an output step that depends on the plaintext and consumes the stream -- and a 256-byte cyclic key under the measured 0.807 filter is that. A rigid decode cannot test it (it desynchronises at the first collision, mean wait 29 runes), which is exactly K-OPEN-02's decoder-blindness. The decisive cheap route is the known-plaintext pair: 73.jpg is solved by the totient stream, so its alignment can be reconstructed exactly, and then c - p mod 29 at the aligned positions is the true key, which can be …
* **K-STAT-01** — **rejected**: Index of coincidence × 29
  * **0.99987** (uniform = 1.000) · recomputed here from `canonical_lines()` · [promoted unverified -> unverified 2026-12-11] pinned by the provenance audit: 2 of 2 quoted numbers occur in analysis/CAMPAIGN-X-FINDINGS.md -- located, not recomputed · [promoted unverified -> superseded 2026-12-11] the recorded 0.99987 does not reproduce: the measured IoC x 29 is 1.00203 (K-STAT-28)
* **K-STAT-02** — **rejected**: Doublet rate (adjacent equal runes), whole corpus
  * **0.678 %** (89 / 13 135 pairs) · `analysis/lane_189*`
* **K-STAT-04** — **rejected**: Doublet deficit is uniform across word lengths
  * 0.39–1.21 % in every bucket (lengths 3–9) against ≈3.4 % per-bucket nulls · `analysis/lane_194c_by_length.py`
* **K-STAT-05** — **rejected**: Doublet deficit is **word-internal**, with only a mild relaxation at word seams
  * inside words 0.693 %, across a boundary 1.001 %, ratio 1.44, null median 1.00 / p95 1.17 / max 1.30 → p < 0.005 · `analysis/lane_194_word_position.py`
* **K-STAT-07** — **rejected**: Word-position χ² = 58.0 is noise
  * 200-corpus null: median 41.4, p95 65.6 → p = 0.100 · same script · [promoted unverified -> unverified 2026-12-11] pinned by the provenance audit: 1 of 1 quoted numbers occur in analysis/CONTINUOUS-FORMULATION-RESULTS.md -- located, not recomputed · [promoted unverified -> superseded 2026-12-11] the recorded chi-square 58.0 does not reproduce: measured 29.9 on 28 df, and the conclusion is stronger than claimed (K-STAT-29)
* **K-STAT-08** — **rejected**: Repeated whole words do not exceed the null
  * 488 (minlen 1, null 490), 197 (2, null 199), 16 (3, null 12, p95 19), 0 (4, null 0) · `analysis/lane_197_word_repeats.py`
* **K-STAT-10** — **rejected**: Word validity of the ciphertext (16 785-word rune lexicon, len > 2)
  * **1.1 %** vs random-stream null median 0.9 % / max 1.3 %; solved plaintext controls 52–88 % · `analysis/lane_193*` · [promoted unverified -> unverified 2026-12-11] cannot be rechecked: the 16 785-word rune lexicon it rests on is not in the tree (glob for *lexicon*, *valid*word*, *rune*word*, data/*word* finds nothing). The number is not thereby wrong -- it was measured once -- but it is not reproducible, so it should not be quoted as a settled fact until either the lexicon is rebuilt or the lane is re-run against a stated word list · [promoted unverified -> superseded 2026-12-11] the 16 785-w…
* **K-STAT-11** — **rejected**: **7.96 % of ciphertext tokens are a single rune** (244 of 3 066); the solved PARABLE page has **0 of 20**
  * spread over the alphabet in proportion to the monogram: observed/expected 0.54–1.61, χ² = **28.0 on 28 df** exactly, i.e. *no* privileged null rune; positions are identical in both transcriptions (K-COR-13), so it is a property of the text · `analysis/lane_205_corpus_segmentation.py`
* **K-STAT-18** — **rejected**: T7 is a null-choice artefact: it lives against the uniform null and dies against the encoder null
  * ac1 = 0.3800 (uniform null -0.0100 +- 0.1077, z = +3.6) and rho1 = 0.267 (z = +2.6) are the whole of the evidence; under the encoder null that runs the same encoding machinery the six statistics give p = 0.126, 0.487, 0.745, 0.347, 0.068, 0.200, and the dispersion statistic the claim was originally stated on matches the smooth null at p = 0.74. With eighteen looks (six statistics, three nulls) nothing survives. Consequence: T7 stops being the book's only unexplained structure and stops justifying further spend unless a single statistic and a single null are pre-registered first.
* **K-STAT-30** — bounded negative: The 86 doublet positions carry only 3 prime positions against 10.2 expected (z = -2.4), and their gaps are prime at exactly the chance rate (21 of 85 against 20.1) -- noted, not claimed, because that z is the expected maximum over the eight prime statistics now tested
  * Recorded because the deficit direction is odd enough to be worth a line and because the number is easy to re-derive. A schedule keyed on primality would have been invisible to K-STAT-23's residue sweep, since the primes are not a residue class mod m -- hence the test. The empirical null (20 000 random position sets of the same size) reproduces the analytic expectation, 10.23 +- 3.00, so the arithmetic is sound; what is not sound is reading a 2.4-sigma minimum of eight correlated statistics as structure. If the doublet positions ever become the object of a real test, this is the number to beat.
* **K-STR-01** — bounded negative: Word boundaries are preserved by the cipher
  * `-` separators are word boundaries; the first rune of a word carries no structure; no word-level transposition of runes · lanes 192 / 194a · [promoted unverified -> bounded 2026-12-11] the separators behave like word boundaries, and that is all we can say: the first rune of a word is unprivileged (ratio 1.007 against the interior, recomputed) and whole-word repeats sit under a length-and-monogram-matched null at every minimum length (K-STAT-26). Neither null can confirm that the *cipher* preserved a boundary, because the plaintext word lengths are not recoverable: the tokens run 0.63 runes lo…
* **K-STR-02** — bounded negative: The cipher substitutes **position by position inside words**
  * combination of K-STR-01, K-STAT-06, K-STAT-08 · lanes 192–197 · [promoted unverified -> bounded 2026-12-11] a conjunction of K-STR-01, K-STAT-06 and K-STAT-26, all of which now recompute cleanly, so the composition stands as well as its parts. It is still an inference rather than a measurement: the one direct test of 'position by position' would be that ciphertext word lengths equal plaintext word lengths, and that test is blocked by the same length excess (K-COR-17, K-OPEN-12). Anything that preserves adjacency passes this pair of nulls
* **K-STR-05** — **rejected**: The plaintext PARABLE's three sentence sums are prime (1259 / 1031 / 1229) and the product's reversal is prime
  * product = 1 595 277 641; all-prime triple is 1-in-352 for prose of that size · `analysis/lane_199_parable_arithmetic.py`
* **K-STR-07** — **rejected**: ≥ 4 mechanisms reproduce the doublet statistic equally well, and none is preferred by the data
  * upstream R48-M1: ≥ 4 constructions give 86 doublets at N = 12 956 and are indistinguishable · upstream round 48 · [promoted unverified -> superseded 2026-12-11] overtaken by this session's census and superseded by K-STR-09. Upstream's 'at least four constructions give 86 doublets and are indistinguishable' was true when the only statistic was the doublet count; the joint census now separates them -- insertion (ABA 441 vs 446.7, z -0.25), a fixed increment on collision (largest transition 29 vs 15.3), a lexical rule (within 64/10 179, across 22/2 722, both suppressed), a positional schedule (n…
* **K-STR-08** — **rejected**: No prime-sum habit at **word** scale
  * natural rate 15.0 % (Self-Reliance) and 11.3 % (Mabinogion); the parable gives 6/23 = 26.1 % (P = 0.119 / 0.039) · `analysis/lane_200_sacred_primes.py` · [promoted unverified -> unverified 2026-12-11] pinned by the provenance audit: 2 of 2 quoted numbers occur in analysis/CONTINUOUS-FORMULATION-RESULTS.md -- located, not recomputed · [promoted unverified -> superseded 2026-12-11] the conclusion holds but the quoted natural rates (15.0/11.3 %) do not reproduce (13.5-15.7 % here), and the excess is now explained as a length artefact (K-STR-13)

## Still open

* **K-EX-08**: CPython 2.7 `random` stream (integer seeding object)
  * kernel parity 0 vs CPython; plant recovered 8 192/8 192; full 2³² sweep started · lane 198/199 specs + `parity_py27`/`plant_py27`
* **K-EXT-01**: The book as a rendered PDF/JPEG set
  * machine-rendered, no text layer; page masters available locally; recovery of the *source* (PS/TeX/PDF) is the highest-value external door
* **K-EXT-06**: Cicada's own signed messages (key `7A35090F`)
  * the only channel through which a true external pad could be published
* **K-GEN-02**: glibc, other state-generation conventions
  * 0 % · —
* **K-GEN-08**: Upstream R28-L4 queue (25 cells: PHP twists, glibc variants, bash/Perl tails)
  * **0 %** · —
* **K-OPEN-01**: A pad or key stream generated from something outside the book (external object, event stream, physical source)
  * no sweep can reach it; the OTP bound (K-EX-01) does not exclude it · source-artifact hunt for the PDF/TeX/PS original (K-EXT-01)
* **K-OPEN-02**: A decoder-blind construction: the true key exists but every beam scores it as noise
  * upstream R47: with the **correct** key, beam recovery is 0/40 under deletion / silent / two-layer variants, while keyskip is 40/40 · rebuild the decoder around the construction (V-BACK / C11 / C13)
* **K-OPEN-03**: Running key over texts the ~200-text sweep did not contain
  * R26-B never covered all pages, some texts were 404s, `R12-C2` never ran · re-run with a verified keytext corpus
* **K-OPEN-04**: The unconsumed part of the PHP/PRNG key space
  * upstream: R28-L4's 25 cells were **never run**; PHP tier coverage ≈ 0.06 % of 2³² · GPU sweep of the L4 queue
* **K-OPEN-06**: A transcription error at gpos 9877
  * flagged for oracle (D vs M, prior 5.3:1 for D) · re-read the master image at that position
* **K-OPEN-07**: The silent pages: 5 × 5 magic square on page 16 (rows/cols/diagonals = 3301), code pages (page 66: 256 two-digit codes, page 67: 104)
  * purpose never established; not covered by any negative we hold · pointer/value schemes against those two tables
* **K-OPEN-08**: A second layer (two-layer construction)
  * upstream R48 keeps `V-TWOLAYER` (C13) explicitly undone · implement C13
* **K-OPEN-09**: Recovering the solved pages' skip structure
  * they are the only place where plaintext and ciphertext are both known with their skips, i.e. the best direct test of the anti-repeat filter; they are absent from the transcriptions and must be transcribed from the page masters (lane 185's segmentation machinery exists) · named route, not attempted
* **K-OPEN-10**: A global alignment search for the deletion class (upstream C11)
  * the only route for a mechanism upstream cannot rule out; ceiling 0.590 per word, but it needs a beam/DP over (ciphertext position, keystream position) and cannot be turned into a keystream re-map, so it runs at CPU speed rather than GPU · lane 204 numbers + upstream R48
* **K-OPEN-11**: What the 244 single-rune tokens (K-STAT-11) are: inserted filler, or spurious separators left by the margin
  * they cannot be plaintext one-letter words — English has 1.5 % of tokens of one letter and the solved page has none; they carry no rune preference (χ² = 28.0 on 28 df); dropping them is the better repair (TVD 0.1065 vs 0.1192 for merging them forward) · remove them and re-run the word-level instruments (lane 193 WVR, lane 204 ceiling) to see whether any bar moves; or read the page masters at a handful of the agreed positions
* **K-OPEN-13**: Of the 492 bare line ends, which are word boundaries cannot be decided from token lengths
  * lane 208: the two transcriptions place separators almost identically (the union adds four boundaries over 2 941), so consensus cannot recover them. lane 209: no mixing fraction alpha in 0..1 makes LP2's length distribution look like English, while the PARABLE control demands alpha near 0. Deciding needs the page masters or a decoder-side criterion, not a length fit.
* **K-UNK-01**: Whether an external pad exists at all
  * [promoted unverified -> open 2026-12-11] a question, not a claim: it is K-OPEN-01 (an external pad), and the answer cannot come from the ciphertext at all
* **K-UNK-02**: The exact construction (additive vs deletion vs silent vs two-layer)
  * [promoted unverified -> open 2026-12-11] a question, not a claim: it is carried by K-OPEN-02 (a decoder-blind construction) and K-OPEN-10 (the skip-aware alignment search)
* **K-UNK-03**: The plaintext language/register of the unsolved pages
  * [promoted unverified -> open 2026-12-11] a question, not a claim: the register's K-COR-17 says length is not evidence of a non-English register, and K-STAT-10's word-validity test is no longer reproducible (flagged)
* **K-UNK-04**: Whether T7 (K-OPEN-05) reflects the generator or the book's typography
  * [promoted unverified -> open 2026-12-11] a question, not a claim, and it is live again: T7 was restored by K-STAT-22 after K-STAT-18 retired it on a misread null

## All claims, by section

### 0. Recorded by experiments

* **K-COR-25** [established]: The source transcription carries real word markers after all: data/krisyotam_runes.txt uses '-' for a word break (2 764 of them) and '%' for a page slot (56), and tokens read straight off those markers give 2 768 tokens, 4.681 runes per token and 3.107 % single-rune tokens -- within 0.32 % of the rule-A reconstruction the map carried
  * Every word-level claim in this project rests on a reconstruction, because the pipeline that built the censused stream strips '-' and rejoins words from line breaks. The markers were there, and they confirm the reconstruction: 9 tokens fewer, mean length 0.016 longer, single-rune share 0.098 points lower. The separator inventory is '-' 2 764, '/' 604, '.' 183, '&' 18, '$' 9, '7' 1, and the meaning of the last four is still unknown.
  * evidence: `analysis/lane_227b_word_tokens.py`*
* **K-COR-26** [established]: The corpus census arithmetic is verified end to end: 57 slots, 13 136 runes, 12 956 enciphered, slot 55 = 85 runes, slot 56 = 95 runes, and 12 956 + 85 + 95 = 13 136; the 256-entry code table is verified as 32 rows x 8 columns with 161 distinct entries, first symbols 0-4 and 59 distinct second symbols
  * What remains unverified in K-COR-11 is only the affine word-validity scan (0.200 against a 0.538 control) and the substitution-invariant violation count, which need lane 201's run and are not recomputed here. The census the whole project indexes by -- and the code table's shape -- are now measured rather than located.
  * evidence: `analysis/audit_pass4.json`*
* **K-COR-27** [superseded]: The 256-entry code table is a byte written in mixed radix: value = 60 * digit + symbol index spans exactly 0..255, the digit census is 60/58/65/56/17 against the predicted 60/60/60/60/16 (chi-square 0.81 on 4 df), and digit 4 occurs in 17 of 17 cells only with second symbols from the hexadecimal range -- which is what staying under 256 forces
  * K-COR-23 called digit 4 an anomaly on the strength of chi-square 29.4 on 4 df (p ~ 6e-6) against 51.2 per digit, and that null was wrong: the notation is four groups of sixty over a 60-symbol alphabet plus a sixteen-tail, so 4*60 + 16 = 256 and the expected census is what the table actually shows. The restriction is not a habit but arithmetic -- 60*4 = 240, so digit 4 may only take indices 0..15 -- and it holds in every one of the 17 digit-4 cells, which is the independent confirmation that the reading is the intended one. The table is therefore a 256-code rendition of the bytes 0..255, and i…
  * evidence: `analysis/lane_231c.json`*, `analysis/lane_231b.json`*, `analysis/lane_232.json`*
* **K-COR-28** [established]: The 256-entry code table is one object spread over three pages (66: 10 rows, 67: 13, 68: 9), and its values are statistically indistinguishable from 256 random bytes: distinct 161 against the birthday expectation 161.9, occupancy 95/92/49/14/6 against 94.0/94.4/47.2/15.7/3.9 (chi-square 1.47 on 4 df), entropy 7.170 bits against 6.99-7.31 for 200 uniform-byte controls
  * K-COR-27's notation stands -- value = 60*digit + symbol index spans exactly 0..255, and digit 4's rarity is the carry working. What does not stand is the reading drawn from the occupancy: a homophonic codebook would have a *chosen* occupancy, whereas 256 random bytes force the birthday distribution, and the table matches it exactly. So the silent pages carry a 256-byte (2048-bit) high-entropy blob written in the book's own notation, not a substitution table. The page split 80 + 104 + 72 = 256 is why the concatenated transcription showed 32 rows, and page 67's 'base60 (wrong!!!)' label is the …
  * evidence: `analysis/lane_232.json`*, `analysis/lane_231c.json`*
* **K-COR-29** [established]: The 256 bytes read out of the silent code pages (66-68) are the same data as analysis/pp49_51/canon_256.bin, the OutGuess payload of pages 49-51: 253 of 256 bytes identical, and all three disagreements are the case-ambiguous glyph pairs (1l / 0l / 3I against L / L / i) differing by exactly 26, the case step of the 60-symbol alphabet
  * This is the first cross-artifact identification in the project, and it settles three things at once. (1) The base-60 reading of the code table is confirmed by an independent channel at p ~ 256^-253, so K-COR-27's notation is right beyond argument. (2) The book publishes the same 2048-bit blob twice: steganographically out of pages 49-51, and openly in its own notation on pages 66-68. (3) The three disputed bytes are resolved by the code pages, which read them as lowercase l, lowercase l and uppercase I; the delta is +/-26 because that is A->a in the alphabet. The _decpref variant of the paylo…
  * evidence: `analysis/lane_235.json`*, `analysis/lane_232.json`*
* **K-COR-30** [established]: No in-tree transcription of the Liber Primus merged doubled glyphs against another: the three sources are identical at every doublet position (89 doublets in 13 135 pairs, Jaccard 1.000, zero discordant positions), so the deficit is not the signature of one careless reading
  * This is a provenance result rather than a cipher result, and it is worth recording because it removes the cheapest escape hatch from K-OPEN-14. Canon (data/krisyotam_runes.txt) and relikd (data/sources/relikd_p*.txt) both hold exactly 13 136 runes and 89 doublets and differ only in their delimiter alphabet, so they are one lineage; scream314 (data/scream314_lp.md) yields 15 934 runes because it also carries material the corpus drops, and inside the 13 118 aligned rune pairs it too has all 89 doublets and none of its own. The alignment, not the totals, is the evidence: difflib matched blocks w…
  * evidence: `analysis/lane_242_243.json`*
* **K-COR-31** [established]: The printed pages themselves almost never show two identical runes side by side: 10 such pairs in 1 236 runes over six pages (0.81 %), against the 3.45 % a random rune stream carries and against 0.32 % in the transcription of the same pages -- so the doublet deficit is in the book, not in the transcription
  * Measured without OCR: segment each printed line into glyph components, compare every pair of neighbours by normalised bitmap correlation, and require the pair to sit on one baseline with a letter-sized gap. The same comparison on non-adjacent pairs of the same pages finds 73-108 same-rune pairs per page, i.e. 3.4 % of all pairs, which is exactly the 1/29 a rune stream carries -- the detector therefore does see identical runes when they exist, and it does not see them where the deficit is. This settles the branch of K-OPEN-14 that a transcriber merging doubled glyphs would explain: such a merg…
  * evidence: `analysis/lane_249b_pairs_null.py`*, `analysis/lane_249c_control.py`*
* **K-COR-32** [established]: The printed-pair detector's false positives are word crossings, not split glyphs: every pair it fires on is two complete glyphs, but five of the ten sit 67-118 px apart, which is a word space whose marker dot was filtered out, so the last rune of one word and the same rune opening the next were counted as neighbours
  * Rendered all ten hits as a montage and looked: both halves of every pair are full-height glyphs of the same width (33-54 px, heights 113-115 px at 300 dpi), so the 'one glyph cut in two' explanation that K-COR-31 raised is dead. The real error is the gap: a letter gap on these pages is 6-23 px and a word gap is 67-118 px, and the marker dot that separates words is filtered out with the small components. Re-counted with gap <= 30 px, the printed same-word pairs are 12 in 1 236 runes (0.97 %) against 4 in the transcription (0.32 %), and with the montage's slightly stricter filter 10, so the num…
  * evidence: `analysis/lane_251_pairs_montage.py`*, `analysis/pageimg/pairs_10.png`*, `analysis/lane_252_pairs.json`*
* **K-EX-22** [bounded]: The block-linear (Hill) class is excluded at every key by the doublet census, and the page-16 square's matrix is not a Hill key for the block: on KJV-in-runes at the corpus length, 200 random invertible 5x5 matrices mod 29 produce 445.5 +- 28.2 doublets (min 367) against the measured 86, z = -12.8, and the square's matrix used as the key scores -7.4718 where random keys give -7.4955 +- 0.0159 with a max of -7.4590 over 200 draws
  * Two independent measurements, one of which needs no key search. The doublet argument is structural: for a fixed matrix on non-overlapping 5-blocks every output symbol is a non-zero linear functional of the block, so P(repeat) is 1/29 whatever the key and whatever the plaintext (the empirical ceiling, 3.33 % for the readable baseline, is above 1/29 anyway). Hill is therefore the first class this project has excluded without running a decoder: the census alone does it. The direct decode confirms the same thing from the other side -- the square's matrix lands at the 6.5th percentile of random ke…
  * evidence: `analysis/lane_228b_hill_doublets.py`*, `analysis/lane_228_hill_square.py`*
* **K-EX-23** [bounded]: A prime-indexed self-key is excluded: k_i = book[prime_i mod N] and its three natural variants decode to at best -7.4551 against a matched null of -7.5039 +- 0.0190 whose maximum is -7.4498
  * The construction was not covered by anything we held: K-EX-12 is an additive concatenated keytext, K-EX-18 is a plaintext-independent stream and a book-indexed stream is derived from the book, K-COR-19 excludes only the residue stream (prime_i - 1) mod 29 that solves AN END. The null matters here and a naive one would have lied: index streams are not iid, so the control uses the same prime sequence at a random phase, which preserves every structural property except the choice of phase. Readable is -4.018 and noise -7.497.
  * evidence: `analysis/lane_230.json`*
* **K-EX-24** [bounded]: The 256-byte payload is opaque to every surface test: no magic number at any offset (the single 0x99 is what one byte of chance looks like in 256 bytes), no text in any of the 512 case-ambiguous transcriptions (best printable share 104 of 256, longest printable run 5, zero variants with a run of 12 or more), none in eight reading orders, and its rune reading scores -7.3753 against a null of -7.4892 +- 0.1427
  * This is what a negative on a payload should look like: the tests are cheap and exhaustive over the transcription freedom we actually have. The nine cells where the transcriber's own decimal rendering disagrees with the notation are all case-ambiguous glyphs (I/i, l/L, O/o, W/w), which bounds the enumeration at 2^9 rather than the 2^41 that a naive case sweep over the whole table would imply.
  * evidence: `analysis/lane_233.json`*
* **K-EX-25** [bounded]: The 256-byte payload is no elementary stream: it matches the totient stream that solves AN END at 18 of 256 symbols and the primes mod 29 at 21 of 256, both exactly the expected maximum of a 256-offset search, with prime and totient bytes at 4-5 of 256 and the digits of pi, e and phi at 15-19 of 256 in three encodings
  * The reference rate makes this easy to read: two unrelated mod-29 sequences of 256 symbols agree 8.8 times on average with sd 2.9, so 18 and 21 look like signal only until one remembers that the search is over 256 offsets -- the expected maximum of 256 draws is about 18. Both land there, which is what a null maximum looks like. Byte comparisons are harsher still: one match per offset is chance, and the best observed is 5. The 16-bit readings (both endiannesses) show no length field and no header.
  * evidence: `analysis/lane_234.json`*
* **K-EX-26** [bounded]: Re-running the payload-as-key test on the three bytes the code pages correct changes nothing: the skip-aware beam gives -6.732 for the corrected payload against -6.744 for the canonical file, both far below the -5.5 confirm bar, and the period-256 corpus reading gives -7.242 against -7.232 at beam width 64
  * Campaign XVIII's negative (best -6.756, zero hits over -5.5) was measured on canon_256.bin. Lane 235 established that the book itself reads three of those bytes differently -- the case pairs 1l, 0l, 3I -- so the test was re-run rather than assumed, with the same instrument and the same 55 pages, both signs and both atbash states. Three symbols of 256 move the best score by 0.012 in the corrected direction and in the same place (page 15, sign -1, atbash on), which is what a key difference of three positions should do. The bound is the reduced beam width on the whole-corpus reading.
  * evidence: `analysis/lane_236.json`*
* **K-EX-27** [bounded]: The payload is not an RSA modulus and not any of the three 2048-bit onion objects: as a big integer it is 2048 bits with the top bit set but its low byte is 0x50, so it is even and cannot be a modulus, and it agrees with rsahex_avowy_3301, rsahex_cu343_761 and rsahex_fv7ly_1033 at 3, 1 and 1 bytes of 256 in either direction
  * The width is the reason this needed doing: 2048 bits is exactly the RSA material the operators published, and three 256-byte files in analysis/armada_osint/onions_ibotpeaches are named for it. Both readings are dead by arithmetic rather than by taste -- a modulus must be odd, and this is even in big-endian and would drop to 2047 bits in little-endian. The same search shows where the blob already lived in this repository: analysis/round18/L5-payload/payload_resolved.bin is byte-identical, so the object has been in hand since round 18 under a different name.
  * evidence: `analysis/lane_238.json`*
* **K-EXT-09** [bounded]: The code pages arbitrate the contested bytes: of 34 renderings of the payload, canon_256.bin (identical to p256_00.bin) is uniquely closest at 253 of 256, every variant that departs from it at the seven non-case offsets loses one to five more matches, and the only three surviving differences are the case pairs 1l, 0l, 3I where the code pages read lowercase l, lowercase l and uppercase I
  * `analysis/pp49_51/variants/` holds 32 renderings plus two canonical files, and the contested offsets across them are exactly {25, 45, 50, 165, 175, 182, 199, 215, 237, 246}. The code pages are an independent rendering of the same glyphs in a notation with its own bounded ambiguity (nine cells, all case pairs), so the agreement spectrum is a test and not a vote: the mismatch counts run 3, 4, 5, 6, 7, 8, 9 in strict order of how many of those offsets a variant flips, with canon_256.bin alone at 3. That confirms the ink-height resolution at every contested offset except the three case pairs -- a…
  * evidence: `analysis/lane_237.json`*, `analysis/lane_235.json`*, `analysis/lane_239.json`*
* **K-EXT-10** [superseded]: The contested-cell list is ten, not seven, and the three extra cells are undecidable from the masters: offsets 45, 50 and 246 (cells 1l, 0l, 3I) were never adjudicated, all three differ by exactly 26 — the A->a step of the alphabet — and the campaign's own ink calibration measures the printed bare stroke at 8 px wide and 67-68 px tall whether the transcription calls it I or l, so the payload is ambiguous across eight mutually indistinguishable readings
  * This is a correction to K-EXT-09, which is the claim I made one lane earlier. The evidence that fixed it is the campaign's own sentence: CONTESTED-BYTES-RESOLVED.md adjudicates 25, 165, 175, 182, 199, 215 and 237, and states that capital I and lowercase l are drawn with identical ink — 'a property of the printed page, not a limit of the classifier'. None of 45, 50 or 246 is in that list, so the code-page reading there is a transcriber convention competing with another transcriber convention. All eight readings are valid byte strings, all have 161 distinct values (the birthday expectation), so…
  * evidence: `analysis/lane_239.json`*, `analysis/pp49_51/CONTESTED-BYTES-RESOLVED.md`*, `analysis/lane_239.json`*
* **K-EXT-11** [established]: The page masters refute canon_256.bin at all three contested cells: at offsets 45, 50 and 246 the glyph is a bare vertical bar with no foot (so not capital L) and no dot (so not lowercase i), while the same rows print an unambiguous capital L with a visible foot. canon's readings L, L, i are therefore wrong, and the true values are the I-or-l readings {78 or 107}, {18 or 47}, {198 or 227}
  * Read by eye from the masters at 400 dpi, which is the only way this could be settled because the campaign's classifier had already found that capital I and lowercase l are drawn identically (8 px wide, 67-68 px tall). The discriminator that does work is the foot: row 3 prints both '3l' (bare) and '2L' (footed) in one line, row 30 prints both '3I' (bare, no dot) and '2L' (footed), and row 6 prints '0l' (bare). Page mapping for anyone repeating this: PDF page 67 = the book's 66.jpg = printed page 49, and the table splits 10 / 13 / 9 rows across the three pages. Consequence: the admissible paylo…
  * evidence: `analysis/lane_239.json`*, `observation of the masters, crops in analysis/pageimg/`
* **K-EXT-12** [superseded]: The PDF page index is not an address for a book page: identity has to be established by content each time. PDF page 67 is the code table (community 66.jpg), but PDF 58 is not the long rune page the label 57.jpg describes and PDF 34 is not the magic-square page, so no constant offset relates the two numbering schemes
  * This closes a route before anyone spends a session on it. The obvious plan for the 86 doublets is to render the page a doublet sits on and look at whether the glyph is drawn once or twice -- but that needs the address, and the address does not exist yet. Line-count heuristics do not rescue it either: at 200 dpi a dense rune page collapses into one dark band under any threshold that keeps the glyph strokes, so the printed line structure has to be segmented properly rather than inferred. The way forward is a content-based index (segmentation plus glyph counting, or the page index of a project t…
  * evidence: `analysis/lane_241.json`*, `analysis/pageimg/chk034.png`*, `analysis/lane_245_pageindex.json`*, `analysis/lane_245_pageindex.json`*
* **K-EXT-13** [established]: The page index exists and it is the identity: page p of the masters is (p-1).jpg of the community archive, so PDF 67 is 66.jpg, PDF 17 is 16.jpg, PDF 58 is 57.jpg, and no offset or reordering is involved outside the front matter
  * Built by content: the 75 published page images of the Liber Primus were fetched and matched to the 75 renders by normalised 48x48 signature and a Hungarian assignment. 68 of 75 pages fall on the identity with a positive margin over the runner-up; all seven exceptions are PDF pages 2-9, the front matter, where 01-05 and 07-08 are near-duplicate ceremonial pages, and there the map is a permutation of that block rather than a lost page. Two anchors are decided by structure instead of similarity: PDF 58 reproduces the band-height ratios of 57.jpg (1 : 0.140 : 0.230 against 1 : 0.136 : 0.228) whil…
  * evidence: `analysis/lane_245_pageindex.json`*, `analysis/lane_245c_structure.py`*
* **K-INST-14** [established]: A GPU lane can die silently: the process stays alive and busy while making no progress, so lane health has to be read from the log mtime and nvidia-smi, never from the process list
  * Observed 2026-12-11 at 22:46 on this machine: three sweeps froze together, 34 minutes without a log line or a checkpoint, CPU 82-92 %, GPU 0 %, while a fresh cupy matmul still completed in 0.72 s and a restart on the same slice ran at 100 % GPU. A restart from the checkpoint costs at most one chunk. The glibc two-offset space is now split into two checkpoints, gl_vdelete.json for 0..2^31 and gl_vdelete_hi.json for 2^31..2^32, so killing and restarting a lane does not redo work.
  * evidence: `analysis/record_lane253.py`*
* **K-OPEN-15** [bounded]: The 256-byte payload may be the block's own key material: a periodic key with a consuming filter is precisely the escape K-EX-18 leaves open, and the book would then carry its pad internally
  * K-EX-18 excludes every plaintext-independent keystream by the doublet census, but its escape (a) is an output step that depends on the plaintext and consumes the stream -- and a 256-byte cyclic key under the measured 0.807 filter is that. A rigid decode cannot test it (it desynchronises at the first collision, mean wait 29 runes), which is exactly K-OPEN-02's decoder-blindness. The decisive cheap route is the known-plaintext pair: 73.jpg is solved by the totient stream, so its alignment can be reconstructed exactly, and then c - p mod 29 at the aligned positions is the true key, which can be …
  * evidence: `analysis/lane_233.json`*, `analysis/lane_232.json`*, `analysis/campaign18_skip/RUN-payload-skip.log`*, `analysis/lane_236.json`*
* **K-STAT-27** [established]: With the word markers honoured, the doublet deficit is global: 22 of 2 716 word-break pairs (0.81 %) and 64 of 10 239 word-internal pairs (0.63 %) repeat, against 3.45 % for an independent stream, and the break relaxation is not significant (22 observed against 18.0 expected under the global rate, z = +1.06)
  * This re-derives K-STAT-13 on separator-aware data instead of the '-'-stripped stream the earlier lanes censused, and it closes the question K-STAT-05 raised and K-STAT-13 answered: a purely lexical filter is not what is happening, in either reading of the stream.
  * evidence: `analysis/lane_227_positions.json`*
* **K-STAT-28** [established]: IoC x 29 of the enciphered block is 1.00203, recomputed from the corpus; the 0.99987 the map carried is not reproducible and is retired
  * The provenance audit had already flagged K-STAT-01 as located, not measured: 0.99987 was found in a project document. Rebuilding it from data/krisyotam_runes.txt over the 55 enciphered slots gives 1.00203 on 12 956 runes, which is the figure the doublet work (K-EX-18, K-STAT-24) has been using all along. Nothing downstream moves, because nothing downstream used 0.99987; the map now quotes the measured value.
  * evidence: `analysis/audit_pass4.json`*
* **K-STAT-29** [established]: Word-position statistics recomputed: the first rune of a word is not privileged (IoC x 29 = 1.0084 first vs 1.0026 interior, ratio 1.006 against the claimed 1.003) and the first-versus-interior chi-square is 29.9 on 28 df, not the 58.0 the map quotes
  * Both figures came out of the audit's own rebuild on the '-' marker tokenisation: 2 768 tokens, 2 768 first runes, 10 188 interior runes. The substantive conclusion is unchanged and is in fact stronger -- 29.9 on 28 df sits at p ~ 0.36, dead centre, so the first position carries nothing -- while the map's chi-square and its 'p = 0.100 against a 200-corpus null' cannot be reproduced from these files at all.
  * evidence: `analysis/audit_pass4.json`*
* **K-STAT-30** [bounded]: The 86 doublet positions carry only 3 prime positions against 10.2 expected (z = -2.4), and their gaps are prime at exactly the chance rate (21 of 85 against 20.1) -- noted, not claimed, because that z is the expected maximum over the eight prime statistics now tested
  * Recorded because the deficit direction is odd enough to be worth a line and because the number is easy to re-derive. A schedule keyed on primality would have been invisible to K-STAT-23's residue sweep, since the primes are not a residue class mod m -- hence the test. The empirical null (20 000 random position sets of the same size) reproduces the analytic expectation, 10.23 +- 3.00, so the arithmetic is sound; what is not sound is reading a 2.4-sigma minimum of eight correlated statistics as structure. If the doublet positions ever become the object of a real test, this is the number to beat.
  * evidence: `analysis/lane_230b.json`*
* **K-STAT-31** [established]: English set in Gematria Primus produces 3.19 % adjacent equal runes, not the 6.6 % of the Latin alphabet, and the one cleartext page of the corpus (the Instar parable, 95 runes) shows 1 doublet where that control predicts 3.0
  * The rune alphabet folds TH, NG, EO, IA, IO and AE into single glyphs, so the same English that gives 6.6 % letter doublets gives 3.19 % rune doublets (data/kjv.txt transliterated, 94 825 doublets in 2 972 737 pairs). Every earlier 'English would have ~6 % doublets' comparison in this project was therefore wrong by a factor of two, including the prior attached to the deficit. The parable page is the only place in the transcription where plaintext is written directly, and its single doublet points the same way as the rest of the book but predicts nothing: 1 against an expectation of 3.0 is p = …
  * evidence: `analysis/lane_242_243.json`*
* **K-STR-12** [established]: The page-16 magic square is verified as printed: rows, columns and both diagonals all sum to 3301, the total 16 505 is 5 x 3301, the square is symmetric under 180-degree rotation, it holds 13 distinct values between 204 and 1311, and the 2025 community transcription of it is identical to the one the corpus markdown carries
  * This is the first time the 25 integers were checked rather than quoted. The published square was the only obstacle to testing K-OPEN-07 at all, and the first transcription offered by a web search (a symmetric-looking grid of 620/626/653/671/686/809 values) is fabricated: only three of its five rows sum to 3301, its columns give 3235 and 3433, and its diagonals 3403. The real square is asymmetric in row values and only pairs up under 180-degree rotation.
  * evidence: `analysis/lane_228_hill_square.py`*
* **K-STR-13** [established]: There is no prime-sum habit at word scale: the within-block shuffle, which holds every word length and the monogram fixed, reproduces LP2's 619 prime-summing words with mean 615.0 +- 19.0 (z = +0.21), and the apparent excess over English (21.1 % against 15.7 % length-standardised) is the monogram-by-length interaction plus arithmetic, not design
  * Prime sums of LP2 words came out at 619 of 2 928 = 21.1 % against 13.5 % raw and 15.7 % length-standardised for 9 531 English words transliterated into runes -- a +8.0 sigma gap that would have been the first arithmetic structure found in the enciphered block, and it dissolves under the shuffle. The mechanism is worth writing down because it will fool the next reader: every Gematria value is an odd prime, so a word of even length sums to an even number and cannot be prime unless one of its runes is ᚠ = 2. The per-length prime rates therefore alternate between roughly 0 % and 30-40 % in LP2 *a…
  * evidence: `analysis/lane_229.json`*, `analysis/lane_229_prime_words.py`*
* **K-STR-14** [established]: The sacred-prime theme leaves nothing at page scale: 14 of 55 page rune counts are prime against 10.2 expected (z = +1.20), 5 of 55 page total valuations are prime against 5.9 (z = -0.41) with 695 of 1 000 length-preserving shuffles at or above the observed count
  * Tested because the author demonstrably does valuation arithmetic -- K-STR-11 verified the PARABLE's 1259 / 1031 / 1229 and the product 1 595 277 641 with its reversal prime. Sentence scale had already failed (K-STR-06) and word scale dissolved into a length artefact (K-STR-13); the page was the last scale at which a marker could hide, and the shuffle control holds every page length and the whole multiset fixed, so the null is exact rather than approximate.
  * evidence: `analysis/lane_230.json`*

### 1. Corpus and transcription

* **K-COR-01** [established]: Book pages (slots) transcribed
  * 57 · `data/krisyotam_runes.txt`, `analysis/lane_191_*` · [promoted unverified -> established 2026-12-11] recomputed: 57 slots in data/krisyotam_runes.txt
  * evidence: `data/krisyotam_runes.txt`*, `analysis/lane_191_*`, `analysis/audit_pass4.json`*
* **K-COR-02** [established]: Runes in the whole transcription
  * 13 136 · same · [promoted unverified -> established 2026-12-11] recomputed: 13 136 runes over all 57 slots
  * evidence: `analysis/audit_pass4.json`*
* **K-COR-03** [established]: Unsolved runes (book pages 0–54)
  * **12 956** · same · [promoted unverified -> established 2026-12-11] recomputed: 12 956 runes over the 55 enciphered slots
  * evidence: `analysis/audit_pass4.json`*
* **K-COR-04** [superseded]: Book page 55
  * `AN END`, 85 runes, not ciphertext · slot 55
* **K-COR-05** [established]: Book page 57 (slot 56)
  * `PARABLE`, 95 runes, **plaintext**, must never be scored as ciphertext · `analysis/lane_193*` rediscovered it unprompted at 53.8 % word validity vs ≤ 9.1 % everywhere else · [promoted unverified -> established 2026-12-11] recomputed: slot 56 carries 95 runes and is the PARABLE, plaintext
  * evidence: `analysis/lane_193*`, `analysis/audit_pass4.json`*
* **K-COR-06** [superseded]: Sentence punctuation
  * `.` separates sentences; printed lines break mid-word, so line-based grouping is a layout artefact · `analysis/lane_199_parable_arithmetic.py` · [promoted unverified -> superseded 2026-12-11] sentence punctuation is settled inside K-STR-06's recomputation, and the line-break reading is K-COR-12's
  * evidence: `.`, `analysis/lane_199_parable_arithmetic.py`*, `analysis/audit_pass4.json`*
* **K-COR-07** [superseded]: Word count and mean word length
  * 3 226 words / 4.07 runes (`-` only) or 3 344 / 3.90 (`.` also a separator) · `analysis/lane_197_word_repeats.py` · [promoted unverified -> superseded 2026-12-11] the census is K-COR-22/25's; these two figures split words at line breaks
  * evidence: `.`, `analysis/lane_197_word_repeats.py`*, `analysis/audit_pass4.json`*
* **K-COR-08** [superseded]: Two independent transcriptions agree on page range 0–49
  * per-range delta **+0** · `analysis/lane_191_*` vs relikd chunks · [promoted unverified -> superseded 2026-12-11] K-COR-24 establishes the stronger statement: the two transcriptions are the same stream over all 57 slots, not just pages 0-49
  * evidence: `analysis/lane_191_*`, `analysis/audit_pass2.py`*
* **K-COR-09** [superseded]: The "+232 tail" corpus discrepancy
  * book page 50 has no runes (numeral table), so later pages shift one slot; slots 40–52 = relikd's 3 008 exactly · `analysis/lane_191_*`
  * evidence: `analysis/lane_191_*`
* **K-COR-10** [superseded]: Community claim: 86 doublets, reproduced by two independent transcriptions
  * our count is **89** (85 inside lines + 4 across line breaks + 0 across page breaks) · `analysis/lane_189*` · [promoted unverified -> superseded 2026-12-11] superseded by K-STAT-24: the community's 86 is right and our 89 was the Y-deletion artefact
  * evidence: `analysis/lane_189*`, `analysis/audit_pass4.json`*
* **K-COR-11** [superseded]: The 57 slots are the 55 enciphered pages + `AN END` + `PARABLE`; the five solved pages are absent from every transcription
  * 12 956 + 85 + 95 = 13 136 = the whole corpus; word validity under all 58 affine maps over all slots peaks at 0.200 against a 0.538 control; a substitution-invariant scan finds minimum 5-8 violations of 24 positions across ~26 000 windows per page, with zero windows at <=2 · `analysis/lane_201_affine_sweep_wvr.py` · [promoted unverified -> unverified 2026-12-11] pinned by the provenance audit: 2 of 2 quoted numbers occur in analysis/CONTINUOUS-FORMULATION-RESULTS.md -- located, not recomputed · [promoted unverified -> superseded 2026-12-11] the census arithmetic is verified and the affine word…
  * evidence: `analysis/lane_201_affine_sweep_wvr.py`*, `analysis/CONTINUOUS-FORMULATION-RESULTS.md`*, `analysis/audit_pass4.json`*
* **K-COR-12** [superseded]: A line break splits a word and **carries no marker** in either transcription
  * proof is the solved page: `INSTAR T` + `UNNELING`, `OWN C` + `IRCUMFERENCES`, `TH` + `E`. Rule A (a line joins the previous line unless that line ends with a separator) returns the PARABLE's 20 tokens with **zero** single-rune artefacts. Corpus under rule A: **3 066 tokens, 12 508 runes, mean 4.080** (relikd) / 2 956, 4.231 (krisyotam). A tokeniser that breaks at every line break gives 3 518 tokens, mean 3.555, 14.35 % single-rune · `analysis/lane_205_corpus_segmentation.py`, `analysis/LANE-205-SEGMENTATION.md`
  * evidence: `analysis/lane_205_corpus_segmentation.py`*, `analysis/LANE-205-SEGMENTATION.md`*, `analysis/LANE-205-SEGMENTATION.md`*
* **K-COR-13** [superseded]: The two transcriptions are the **same rune stream**; only separator placement is an opinion
  * 12 508 runes in both, byte-identical (after ordering the relikd chunks by numeric page — lexicographic order puts `p15-22` before `p3-7` and misaligns everything downstream); token starts 3 066 vs 2 956, shared 2 956, Jaccard 0.964; single-rune positions 244 vs 230, shared 230, Jaccard 0.943 · same script · [promoted unverified -> unverified 2026-12-11] pinned by the provenance audit: 2 of 2 quoted numbers occur in analysis/LANE-205-SEGMENTATION.md -- located, not recomputed · [promoted unverified -> superseded 2026-12-11] the stream identity is established independently by K-COR-24 (delta +0…
  * evidence: `analysis/LANE-205-SEGMENTATION.md`*, `analysis/LANE-205-SEGMENTATION.md`*, `analysis/audit_pass4.json`*
* **K-COR-14** [established]: The 256-entry code table is present **verbatim** in the relikd transcription (32 rows × 8 columns) and is what krisyotam replaced with its 18 `&` and 9 `$` placeholders
  * the entries are not decimal: first symbol ∈ {0,1,2,3,4}, second from a 60-symbol alphanumeric set (`0-9 A-Z` plus `a-w` without `f`); 161 distinct of 256, so not a permutation · `data/sources/relikd_p40-53.txt`, `analysis/LANE-205-SEGMENTATION.md` §4 · [promoted unverified -> established 2026-12-11] recomputed: 32 rows x 8 columns = 256 cells, 161 distinct, firsts 0-4, 59 distinct second symbols
  * evidence: `data/sources/relikd_p40-53.txt`*, `analysis/LANE-205-SEGMENTATION.md`*, `analysis/LANE-205-SEGMENTATION.md`*, `analysis/audit_pass4.json`*
* **K-COR-15** [superseded]: Correct corpus: 13 136 runes, 12 956 of them enciphered, 2 945 tokens, mean 4.460 runes per word, 2.99% single-rune tokens
  * the alphabet is lp.gematria.GEMATRIA, 29 runes including Y = U+16A3. A hand-written literal that dropped Y deleted 452 runes and produced the earlier 12 508 / 3 066 / 4.080 / 7.96% figures. Both transcriptions hold exactly the 29 Gematria runes and no other glyph.
  * evidence: `analysis/lane_205_corpus_segmentation.py`*, `analysis/lane_208_consensus_tokenisation.py`*
* **K-COR-16** [established]: The enciphered stream carries 86 doublets, which is the community's number
  * 86 of 12 955 adjacent pairs = 0.664%. The 89 we had been quoting came from positional counting over a stream that was missing Y. K-COR-10 and K-AUD-01 therefore close in the community's favour: the manuscript figure was right and our 89 was the artefact.
  * evidence: `analysis/lane_205_corpus_segmentation.py`*
* **K-COR-17** [established]: LP2 token lengths sit inside the range of English registers, so length is not evidence of a non-English plaintext
  * rune lengths per word: KJV 3.794, Mabinogion 3.845, Emerson 4.094, LP2 with breaks joined 4.460, and the known-plaintext PARABLE 4.750. The earlier 0.63-rune gap was measured against the KJV alone; against the book's own register it disappears. What stays open is which English register the nulls should use, not whether the text is English.
  * evidence: `analysis/lane_210_register.py`*
* **K-COR-19** [established]: AN END (slot 55) is not cleartext: it is ciphertext under a totient keystream with F interrupters, and the rig reproduces it
  * tests/validate.py recovers 73.jpg (LP2 p56, our slot 55) as k_i = (p_i - 1) mod 29 over consecutive primes, shift-down, with every F a candidate null, hitting all seven expected words at score -4.57. So the map's 'AN END, not ciphertext' is wrong and the page is the one known-plaintext pair inside the unsolved block. Consequence, and it is sharp: the same prime-residue stream is excluded for the rest of the block at 63 sigma, because its own mod-29 IoC x 29 is 1.0359 while the block reads 0.99984.
  * evidence: `tests/validate.py`*, `analysis/lane_214_arithmetic_streams.py`*
* **K-COR-22** [established]: The token census is 2 777 tokens at 4.665 runes per word, and the widely quoted 2 945 / 4.460 does not reproduce under any segmentation we hold
  * four variants on the enciphered block: rule A per slot 2 777 tokens / 4.665; rule A over the whole file 2 764 / 4.753; rule A with the single-rune merge 2 777 / 4.665; every line independent 3 316 / 3.907; and the relikd transcription under rule A 2 913 / 4.509. None is 2 945 / 4.460, and neither is the 3 066 that K-STAT-11 quotes, so the two numbers in circulation are from different corpus states and are mutually inconsistent as well. The conclusions they supported survive: single-rune tokens are 89 of 2 777 = 3.205 % under rule A, still inside the English band of 2.52-3.22 %, so there is no…
  * evidence: `analysis/audit_unverified.json`*
* **K-COR-23** [superseded]: The 256-entry code table is confirmed verbatim, and its first field is not uniform: 0 appears 60 times, 1 58, 2 65, 3 56, and 4 only 17
  * 32 rows x 8 columns = 256 entries, 161 distinct, in the relikd transcription. The second symbol comes from a 60-value class, 0-9 A-Z a-x, of which 59 occur: f is absent throughout, so the earlier note that said 'a-w without f' had the range wrong in one direction and right in the other. The first field is the new part: counts 60/58/65/56/17 against 51.2 each is chi-square 29.4 on 4 df, p about 6e-6, driven entirely by the digit 4 being used at a third of the expected rate. Since 4 x 64 = 256, a four-group reading with 4 as an overflow marker is tempting but the group totals 60/58/65/56 do not…
  * evidence: `analysis/audit_unverified.json`*, `analysis/lane_231b.json`*
* **K-COR-24** [established]: The two transcriptions coincide rune for rune, so the '+232 tail' discrepancy no longer exists and K-COR-08's page-range caveat is superseded by the stronger statement
  * krisyotam 13 136 runes and relikd 13 136 runes, delta +0, streams identical, with the relikd chunks ordered by numeric first page (p0-2, p3-7, p8-14, p15-22, p23-26, p27-32, p33-39, p40-53, p54-55, p56, p57). K-COR-09 described a +232 difference; it is zero at the current files, so that record described an older state and its number should not be quoted. The only remaining freedom is separator placement, which is K-COR-13
  * evidence: `analysis/audit_pass2.json`*
* **K-EXT-08** [established]: The only image-based test of the merge hypothesis does not support it, and its published count of 372 image doublets is an upper bound, not a measurement
  * `work/doublet_audit.py` correlates adjacent glyph bitmaps on the page masters and calibrates on count-matched lines. Its result file has doublet similarities 0.844-1.000 (median 0.994) against a highest non-doublet of 0.953, so the separation is not clean and the threshold that actually fires is the fallback percentile-1 value 0.860: 372 counts look-alike runes as well. The untabulated signal is in `extra_lines`: of 57 lines whose glyph count disagrees with the transcription, 47 have FEWER glyphs in the image and only 10 have MORE — a merged doubled rune requires MORE — and in those 10 the hi…
  * evidence: `data/sources/EXTERNAL-pnotisdev-2026-12-11.md`*

### 2. Statistics of the ciphertext

* **K-STAT-01** [superseded]: Index of coincidence × 29
  * **0.99987** (uniform = 1.000) · recomputed here from `canonical_lines()` · [promoted unverified -> unverified 2026-12-11] pinned by the provenance audit: 2 of 2 quoted numbers occur in analysis/CAMPAIGN-X-FINDINGS.md -- located, not recomputed · [promoted unverified -> superseded 2026-12-11] the recorded 0.99987 does not reproduce: the measured IoC x 29 is 1.00203 (K-STAT-28)
  * evidence: `analysis/CAMPAIGN-X-FINDINGS.md`*, `analysis/audit_pass4.json`*
* **K-STAT-02** [superseded]: Doublet rate (adjacent equal runes), whole corpus
  * **0.678 %** (89 / 13 135 pairs) · `analysis/lane_189*`
  * evidence: `analysis/lane_189*`
* **K-STAT-03** [established]: Doublet rate for an additive-keystream control
  * 3.464 % · same lane, same code path · [promoted unverified -> unverified 2026-12-11] pinned by the provenance audit: 1 of 1 quoted numbers occur in analysis/CONTINUOUS-FORMULATION-RESULTS.md -- located, not recomputed · [promoted unverified -> established 2026-12-11] recomputed: the additive iid control reads 3.4532 % +- 0.1556 over 200 draws at the corpus length, so the quoted 3.464 % is inside one sd. K-STAT-24's 3.3732 % is a single draw, not the centre of the distribution
  * evidence: `analysis/CONTINUOUS-FORMULATION-RESULTS.md`*, `analysis/audit_pass4.json`*
* **K-STAT-04** [superseded]: Doublet deficit is uniform across word lengths
  * 0.39–1.21 % in every bucket (lengths 3–9) against ≈3.4 % per-bucket nulls · `analysis/lane_194c_by_length.py`
  * evidence: `analysis/lane_194c_by_length.py`*
* **K-STAT-05** [superseded]: Doublet deficit is **word-internal**, with only a mild relaxation at word seams
  * inside words 0.693 %, across a boundary 1.001 %, ratio 1.44, null median 1.00 / p95 1.17 / max 1.30 → p < 0.005 · `analysis/lane_194_word_position.py`
  * evidence: `analysis/lane_194_word_position.py`*
* **K-STAT-06** [established]: First rune of a word is not privileged
  * first/IoC interior = **1.003** (1.000 predicted) · same script · [promoted unverified -> unverified 2026-12-11] pinned by the provenance audit: 2 of 2 quoted numbers occur in analysis/CONTINUOUS-FORMULATION-RESULTS.md -- located, not recomputed · [promoted unverified -> established 2026-12-11] recomputed: first-rune IoC x 29 = 1.0084 against 1.0026 interior, ratio 1.006
  * evidence: `analysis/CONTINUOUS-FORMULATION-RESULTS.md`*, `analysis/audit_pass4.json`*
* **K-STAT-07** [superseded]: Word-position χ² = 58.0 is noise
  * 200-corpus null: median 41.4, p95 65.6 → p = 0.100 · same script · [promoted unverified -> unverified 2026-12-11] pinned by the provenance audit: 1 of 1 quoted numbers occur in analysis/CONTINUOUS-FORMULATION-RESULTS.md -- located, not recomputed · [promoted unverified -> superseded 2026-12-11] the recorded chi-square 58.0 does not reproduce: measured 29.9 on 28 df, and the conclusion is stronger than claimed (K-STAT-29)
  * evidence: `analysis/CONTINUOUS-FORMULATION-RESULTS.md`*, `analysis/audit_pass4.json`*
* **K-STAT-08** [superseded]: Repeated whole words do not exceed the null
  * 488 (minlen 1, null 490), 197 (2, null 199), 16 (3, null 12, p95 19), 0 (4, null 0) · `analysis/lane_197_word_repeats.py`
  * evidence: `analysis/lane_197_word_repeats.py`*
* **K-STAT-09** [established]: Monogram distribution
  * flat; no frequency attack · `analysis/CONTINUOUS-FORMULATION-RESULTS.md` §§1–4 · [promoted unverified -> established 2026-12-11] the monogram result is K-STAT-01's, recomputed to IoC x 29 = 1.00203 on the current corpus
  * evidence: `analysis/CONTINUOUS-FORMULATION-RESULTS.md`*, `analysis/audit_unverified.json`*
* **K-STAT-10** [superseded]: Word validity of the ciphertext (16 785-word rune lexicon, len > 2)
  * **1.1 %** vs random-stream null median 0.9 % / max 1.3 %; solved plaintext controls 52–88 % · `analysis/lane_193*` · [promoted unverified -> unverified 2026-12-11] cannot be rechecked: the 16 785-word rune lexicon it rests on is not in the tree (glob for *lexicon*, *valid*word*, *rune*word*, data/*word* finds nothing). The number is not thereby wrong -- it was measured once -- but it is not reproducible, so it should not be quoted as a settled fact until either the lexicon is rebuilt or the lane is re-run against a stated word list · [promoted unverified -> superseded 2026-12-11] the 16 785-w…
  * evidence: `analysis/lane_193*`, `analysis/audit_provenance.json`*, `analysis/audit_provenance.json`*
* **K-STAT-11** [superseded]: **7.96 % of ciphertext tokens are a single rune** (244 of 3 066); the solved PARABLE page has **0 of 20**
  * spread over the alphabet in proportion to the monogram: observed/expected 0.54–1.61, χ² = **28.0 on 28 df** exactly, i.e. *no* privileged null rune; positions are identical in both transcriptions (K-COR-13), so it is a property of the text · `analysis/lane_205_corpus_segmentation.py`
  * evidence: `analysis/lane_205_corpus_segmentation.py`*, `analysis/LANE-205-SEGMENTATION.md`*
* **K-STAT-12** [established]: Single-rune tokens are 2.99% of LP2 tokens, indistinguishable from English prose, so there is no population of null runes
  * KJV 2.52%, Emerson 3.22%, Mabinogion 3.17%. The 7.96% figure was the Y-deletion artefact; with it goes the question K-OPEN-11 was asking, because the single-rune tokens were never a property of the text.
  * evidence: `analysis/lane_210_register.py`*, `analysis/lane_205_corpus_segmentation.py`*
* **K-STAT-13** [established]: The doublet deficit is global, not localised at word boundaries: the word-internal claim does not survive a permutation null
  * inside words 0.634% against 0.767% at seams, ratio 1.21, while 200 permutations that keep token lengths and separator positions and permute only the runes give a ratio band of 0.83-1.27. K-STAT-05 compared against random text instead of against the corpus's own arrangement, which makes a global deficit look localised. The global deficit itself (86 doublets against ~3.4% chance) is untouched. Consequence: the 'the anti-repeat filter acts at word boundaries' mechanism (K-AUD-04) loses its only measurement.
  * evidence: `analysis/lane_207_word_stats.py`*, `analysis/lane_207_word_stats.json`*
* **K-STAT-14** [established]: Word validity and the first-rune IoC ratio are unaffected by the segmentation repair
  * validity of tokens longer than two runes is 0.8% (null band 0.5-1.4%, solved-page control 0.750); first/interior IoC 0.998 (band 0.995-1.005). Together with K-STAT-10 and K-STAT-06 this is a reproduction under a corrected corpus, not a new finding.
  * evidence: `analysis/lane_207_word_stats.py`*
* **K-STAT-15** [established]: The ciphertext monogram is uniform to within 0.06%, and the sampling error of that statement is 0.00057 in IoC x 29 units
  * 13 136 runes: IoC x 29 = 1.00197, bias-corrected 0.99984; Monte-Carlo null (4 000 flat corpora of the same length) 1.00213 +- 0.00057. The estimator is biased upward by (N-1)/n, which is why the null is measured instead of assumed: an analytic guess put the sd at 0.0175, thirty times too loose, and would have turned a decisive bound into a shrug.
  * evidence: `analysis/lane_211_monogram_bound.py`*, `analysis/lane_211_monogram_bound.json`*
* **K-STAT-16** [established]: Every one of the 55 enciphered pages is individually flat: no page uses a different construction
  * per-page IoC x 29 against a per-page Monte-Carlo null; worst |z| = 2.13 across 55 tests against an expected maximum near 2.83, and the Bonferroni bar for 55 tests is 5.3. A monoalphabetic page would read near 1.5 (|z| in the hundreds). This kills the 'page X was solved with a weaker cipher' family before any page-specific hypothesis is tried, and it does so without assuming the construction.
  * evidence: `analysis/lane_212_page_uniformity.py`*, `analysis/lane_212_page_uniformity.json`*
* **K-STAT-17** [established]: The ciphertext has no repeated 8-gram and no repeat longer than chance, so the key is not reused anywhere in the book and Kasiski is not available
  * longest repeated substring is 6 runes (positions 6555 and 12950), exactly what a rune permutation produces (5-6 across 20 draws); zero 8-grams occur twice. Consequence: methods that need a repeated key fragment or a coincident passage have nothing to work with, and a crib cannot be located by matching repeats.
  * evidence: `analysis/lane_213_repeats.py`*, `analysis/lane_213_repeats.json`*
* **K-STAT-18** [superseded]: T7 is a null-choice artefact: it lives against the uniform null and dies against the encoder null
  * ac1 = 0.3800 (uniform null -0.0100 +- 0.1077, z = +3.6) and rho1 = 0.267 (z = +2.6) are the whole of the evidence; under the encoder null that runs the same encoding machinery the six statistics give p = 0.126, 0.487, 0.745, 0.347, 0.068, 0.200, and the dispersion statistic the claim was originally stated on matches the smooth null at p = 0.74. With eighteen looks (six statistics, three nulls) nothing survives. Consequence: T7 stops being the book's only unexplained structure and stops justifying further spend unless a single statistic and a single null are pre-registered first.
  * evidence: `analysis/lane_195_t7_ordering.py`*, `analysis/lane_195_t7_ordering.json`*
* **K-STAT-19** [established]: No two pages share a keystream, so the key does not restart on every page
  * over all 1 485 page pairs the statistic IoC x 29 of c_A - c_B at equal offsets reads 1.15658, against a uniform null of 1.15632 +- 0.00127 (z = +0.2) and 1.2392 +- 0.1156 for the shared-key prediction measured at the same lengths (standard error of the mean about 0.003, so the observation is ~27 sigma below it). AN END's fresh-stream-at-index-0 is therefore a property of that page, and the unsolved pages use a stream that runs continuously.
  * evidence: `analysis/lane_215_shared_key.py`*, `analysis/lane_215_shared_key.json`*
* **K-STAT-24** [established]: The doublet count is 86 in 12 901 adjacent pairs (0.6666 %), and the 89 that circulated here was an artefact
  * recomputed from the corpus at the current alphabet: 86 doublets over 12 901 in-pair positions; the additive control reads 3.3732 % against the quoted 3.464 %. The 89 came from a hand-written rune literal that dropped Y, which is K-INST-11's failure mode; K-STAT-13 had already corrected the count to 86 while K-STAT-02 still carried 89. The corrected rate also changes nothing downstream: K-STAT-20, K-COR-20 and K-STAT-23 all rest on the measured 86
  * evidence: `analysis/audit_unverified.json`*
* **K-STAT-25** [established]: The doublet deficit is homogeneous across word lengths: per-bucket rates 0.24-0.89 %, homogeneity chi-square 4.4 on 10 df
  * within-word pairs grouped by word length, doublets against the pooled share (0.00629) rather than against 1/29. Rates by length 2..12: 0.24, 0.69, 0.71, 0.60, 0.41, 0.65, 0.85, 0.57, 0.54, 0.33, 0.89 %. The distinction matters methodologically: testing each bucket against 1/29 gives chi-square 235.5 on 10 df and would have been read as heterogeneity, but 1/29 is the very rate the filter removes, so that statistic measures the deficit instead of its constancy. The filter therefore has one strength at every word length, which fits K-STAT-23's global-coin reading and rules out a length-dependent…
  * evidence: `analysis/audit_pass2.json`*
* **K-STAT-26** [established]: Repeated whole words do not exceed a within-word shuffle null at any minimum length
  * recomputed: 260 repeats at minlen 1, 175 at 2, 20 at 3 and 0 at 4, against null means 267.9 / 184.3 / 17.0 / 0.5 and 95th percentiles 284.1 / 201.1 / 27.0 / 2.0, the null shuffling runes inside each word so lengths and the monogram are preserved. The map's older figures (488 / 197 / 16 / 0) differ because the segmentation behind them did; the conclusion is unchanged in both. A codebook or repeated-passage construction would have to beat these nulls, and does not
  * evidence: `analysis/audit_pass2.json`*

### 3. Statistics of the enciphered block

* **K-COR-20** [established]: The suppressed pairs were not neutralised by insertion, by a fixed increment, or by a word-level rule
  * insertion would have to turn each AA into an ABA, but ABA pictures stand at 441 against 446.7 expected (z -0.25); 'on collision step to the next symbol' would pile about 360 into one transition and the largest cell carries 29 against 15.3; and the suppression is not lexical: within-word 64 of 10 179 (z -15.59) with a lexical rule demanding 0, across-boundary 22 of 2 722 (z -7.55) with the lexical rule demanding 93.9. What survives is a re-draw of the colliding symbol from the remaining 28
  * evidence: `analysis/lane_220.json`*
* **K-EX-18** [bounded]: Every keystream independent of the plaintext is excluded as the LP2 block's direct keystream: for c = p + k with any plaintext, P(c_i = c_i+1) is exactly 1/29, and the book gives 1/150
  * this closes by mechanism, not by search, the whole seed-sweep class at once -- glibc, MT19937, PHP, hash chains, primes, totient and the arithmetic families -- because no choice of seed inside those families can change the doublet rate. Two escape routes remain and they are not equivalent: (a) an output step that depends on the plaintext (a re-draw filter), which consumes the underlying stream and so desynchronises a fixed-seed scan after about 29 runes -- the mean waiting time to the first collision under geometric(1/29) -- meaning a straight scan can never show more than a few dozen correct…
  * evidence: `analysis/lane_219.json`*
* **K-STAT-20** [established]: The LP2 block suppresses an adjacent repeated rune by a factor of 5.2: 86 doublets in 12 901 adjacent pairs where any independent stream gives 446
  * uniform null 446.3 +- 20.8 (z -17.32) and within-page permutation null 446.9 +- 20.6 (z -17.53), so it is not a frequency artefact; 41 of 55 pages individually below -2 sigma and none above +2; per-page counts fit Poisson(1.56) with a maximum of 5 and no second mode, so it is one homogeneous mechanism and not a mixture of filtered and unfiltered pages; the solved pages of the same book give 49 against 61.9 expected (z -1.65), so the book's own cipher machinery does not do this and the effect is specific to the unsolved block
  * evidence: `analysis/lane_219.json`*
* **K-STAT-22** [established]: T7 is not an artefact of null choice: the p-values that retired it were read from the wrong column of the same artifact
  * lane 195 reports three separate nulls -- uniform, uniform_W (definition W, the 60 within-word doublets) and encoder -- and the retiring numbers (0.126/0.487/0.745/...) are the uniform_W row. The statistic they were compared against is the S definition, ac1 = +0.380, whose p under the encoder null is 0.00398 and under the smooth-spline null 0.002 (df 3/6) to 0.019 (df 12). So T7 stands at 2.2-3.5 sigma, not at p = 0.126, and the earlier 'T7 is dead' reading is withdrawn; the smooth-null caveat survives, because the amplitude needed to reach ac1 = 0.38 is forbidden by the gap counts (disp 145 +…
  * evidence: `analysis/lane_195_t7_ordering.json`*
* **K-STAT-23** [established]: The anti-repeat filter is a single global biased coin: agnostic to position and to symbol, with retention 0.193 +- 0.038 (skip 0.807 +- 0.038)
  * position: no residue class mod 2..12 carries the survivors (m=5: 18/20/22/15/11, p=0.378; best of the sweep m=11 at p=0.033 uncorrected over 11 tests), and the word-start and distance-from-word-start profiles are at expectation. Symbol: the 86 survivors spread over the 29 runes exactly as random placement by row share does (max 7 vs 7.0 +- 1.1, p=0.635; chi-square p=0.540). Combined with K-COR-20 (not insertion, not an increment, not lexical) and K-EX-17, this is the complete description of the rule available from the ciphertext. Two consequences: it validates the soft-suppression model Campa…
  * evidence: `analysis/lane_225.json`*

### 3. Structural conclusions about the mechanism

* **K-STR-01** [bounded]: Word boundaries are preserved by the cipher
  * `-` separators are word boundaries; the first rune of a word carries no structure; no word-level transposition of runes · lanes 192 / 194a · [promoted unverified -> bounded 2026-12-11] the separators behave like word boundaries, and that is all we can say: the first rune of a word is unprivileged (ratio 1.007 against the interior, recomputed) and whole-word repeats sit under a length-and-monogram-matched null at every minimum length (K-STAT-26). Neither null can confirm that the *cipher* preserved a boundary, because the plaintext word lengths are not recoverable: the tokens run 0.63 runes lo…
  * evidence: `analysis/audit_pass2.json`*
* **K-STR-02** [bounded]: The cipher substitutes **position by position inside words**
  * combination of K-STR-01, K-STAT-06, K-STAT-08 · lanes 192–197 · [promoted unverified -> bounded 2026-12-11] a conjunction of K-STR-01, K-STAT-06 and K-STAT-26, all of which now recompute cleanly, so the composition stands as well as its parts. It is still an inference rather than a measurement: the one direct test of 'position by position' would be that ciphertext word lengths equal plaintext word lengths, and that test is blocked by the same length excess (K-COR-17, K-OPEN-12). Anything that preserves adjacency passes this pair of nulls
  * evidence: `analysis/audit_pass2.json`*
* **K-STR-03** [established]: The doublet deficit is mechanism-side, not key-side
  * a soft anti-repeat rewrite sets the doublet rate regardless of how the keystream was built; the same conclusion is upstream's R10/R12-D1 retraction · lane 194c + upstream R10/R12-D1 · [promoted unverified -> established 2026-12-11] and it is stronger than the claim: this is arithmetic, not a measurement. With c = p + k for k independent of p, P(c_i = c_i+1) = 1/29 exactly, for any plaintext and any distribution on k, because k_i - k_i+1 must hit one fixed value. No key-side property can produce the observed 1/150, so the deficit cannot be on the key side. K-EX-18 is the same argument stated a…
  * evidence: `analysis/lane_219.json`*
* **K-STR-04** [established]: No word-level codebook
  * K-STAT-08, with a planted codebook scoring 30 vs null p95 19 (power demonstrated) · lane 197 · [promoted unverified -> established 2026-12-11] holds with its power control located: whole-word repeats sit under the null at every minimum length (K-STAT-26), and lane 197 carries the planted codebook that shows the instrument would have seen one (planted score 30 against a null p95 of 19). The bound is the one the lane states: this rules out a codebook over the *observed tokens*, not a codebook that changes the tokenisation itself
  * evidence: `analysis/lane_197_word_repeats.py`*
* **K-STR-05** [superseded]: The plaintext PARABLE's three sentence sums are prime (1259 / 1031 / 1229) and the product's reversal is prime
  * product = 1 595 277 641; all-prime triple is 1-in-352 for prose of that size · `analysis/lane_199_parable_arithmetic.py`
  * evidence: `analysis/lane_199_parable_arithmetic.py`*
* **K-STR-06** [established]: That arithmetic does **not** extend to the enciphered pages
  * 0 / 53 pages have all sentence sums prime; within-page-shuffle null median 0, p95 1 → p = 1.000 · same script · [promoted unverified -> unverified 2026-12-11] pinned by the provenance audit: 1 of 1 quoted numbers occur in analysis/CAMPAIGN-X-FINDINGS.md -- located, not recomputed · [promoted unverified -> established 2026-12-11] recomputed: 0 of 55 enciphered pages have every sentence sum prime, on 219 sentence sums of which 14.6 % are prime
  * evidence: `analysis/CAMPAIGN-X-FINDINGS.md`*, `analysis/audit_pass4.json`*
* **K-STR-07** [superseded]: ≥ 4 mechanisms reproduce the doublet statistic equally well, and none is preferred by the data
  * upstream R48-M1: ≥ 4 constructions give 86 doublets at N = 12 956 and are indistinguishable · upstream round 48 · [promoted unverified -> superseded 2026-12-11] overtaken by this session's census and superseded by K-STR-09. Upstream's 'at least four constructions give 86 doublets and are indistinguishable' was true when the only statistic was the doublet count; the joint census now separates them -- insertion (ABA 441 vs 446.7, z -0.25), a fixed increment on collision (largest transition 29 vs 15.3), a lexical rule (within 64/10 179, across 22/2 722, both suppressed), a positional schedule (n…
  * evidence: `analysis/lane_219.json`*
* **K-STR-08** [superseded]: No prime-sum habit at **word** scale
  * natural rate 15.0 % (Self-Reliance) and 11.3 % (Mabinogion); the parable gives 6/23 = 26.1 % (P = 0.119 / 0.039) · `analysis/lane_200_sacred_primes.py` · [promoted unverified -> unverified 2026-12-11] pinned by the provenance audit: 2 of 2 quoted numbers occur in analysis/CONTINUOUS-FORMULATION-RESULTS.md -- located, not recomputed · [promoted unverified -> superseded 2026-12-11] the conclusion holds but the quoted natural rates (15.0/11.3 %) do not reproduce (13.5-15.7 % here), and the excess is now explained as a length artefact (K-STR-13)
  * evidence: `analysis/lane_200_sacred_primes.py`*, `analysis/CONTINUOUS-FORMULATION-RESULTS.md`*, `analysis/lane_229.json`*
* **K-STR-09** [established]: The mechanism that produces the doublet statistic is now determined in shape: one global biased coin, retention 0.193 +- 0.038, agnostic to position, to symbol, to word length and to word boundaries
  * Upstream's R48-M1 recorded that at least four constructions give 86 doublets at N = 12 956 and are indistinguishable. That was true while the doublet count was the only statistic used. The joint census separates them: insertion would force about 360 extra ABA pictures and there are none (441 against 446.7 expected, z -0.25); a fixed increment on collision would pile the survivors into one transition and the largest cell carries 29 against 15.3; a lexical rule would leave the across-boundary pairs at chance and they are suppressed too (22 of 2 722, z -7.55); a positional schedule would put all…
  * evidence: `analysis/lane_219.json`*

### 4. Classes excluded

* **K-EX-19** [bounded]: Under a skip-on-repeat mechanism every statistic computed on pointwise alignment loses its power, so a plain keystream sweep is uninformative about the key space, not evidence about it
  * their measurement: a tableau/transition-table statistic that gives z 34-42 on a planted stream falls to z 1.2 once the 81% skip rule is applied. The mirror of it on the decoding side: with a skip-on-repeat cipher even the correct key admits two valid readings wherever k[j+1] - k[j] = c[i] - c[i-1], about 6-7% of positions on English, and a greedy reader without a language check loses sync after 21-125 runes. This is K-EX-18's desynchronisation seen from the other end. Practical consequence for the rig: negatives from decoders that assume pointwise c = p + k (the plain and drift screens) do no…
  * evidence: `data/sources/EXTERNAL-pnotisdev-2026-12-11.md`*
* **K-EX-20** [superseded]: The arithmetic and hash families are closed under the skip mechanism as well, so the soundness hole K-EX-19 opened for them is now patched
  * lane 214 and lane 218 closed both families with decoders that assume 1:1 key alignment; the block refutes that assumption, and a rigid decode of a correctly enciphered page reads -6.69 to -6.88 where the skip-aware beam returns -3.995, so those nulls were unsound in principle. Re-decoded with the validated skip-aware beam: 16 arithmetic generators x 2 signs give best -7.124 against a null max of -7.165, and 1065 hash decodes (107 secrets x 3 hashes, chain expansion) give best -7.080 against an expected noise maximum of -7.063. Both at chance. Bound: the hash patch covers chain expansion, sign…
  * evidence: `analysis/lane_226_hash.json`*
* **K-EX-21** [bounded]: The hash-expanded keystream family is closed under the skip mechanism for all three expansions and both signs
  * supersedes the hash half of K-EX-20, which covered chain expansion at sign -1 only. 1 065 decodes per family against matched nulls: chain -7.080 vs -6.998 expected, counter -6.981 vs -7.013, digest29 -7.032 vs -7.004, sign +1 chain in the same band. All at chance and none within 1.4 of the candidate bar. K-EX-20's arithmetic half stands (best -7.124 against a null max of -7.165). Bound: prefix 900 of 12 956 runes, beam width 32, max 3 skips, 107 secrets -- so the secret list, not the construction or the decoder, is what limits this
  * evidence: `analysis/lane_226_hash_counter.json`*

### 4. Classes excluded, and the bound that comes with each

* **K-EX-01** [bounded]: One-time pad / uniformly random keystream
  * ciphertext-only entry is information-theoretically closed; no statistic can open it · OTP theorem; `LP2-PLAN…` §11
  * evidence: `analysis/LP2-PLAN-BY-IMPACT-2026-12.md`*
* **K-EX-02** [bounded]: Simple substitution, Vigenère (all periods), autokey, chain addition
  * excluded by IoC + doublet + word-structure constraints · upstream ledger; our K-STAT-01/02 agree · [promoted unverified -> bounded 2026-12-11] argued from measurements we now hold: a substitution leaves IoC x 29 unchanged, and the block reads 1.00203 where English reads ~1.7 (K-STAT-28), so substitution is out; a periodic Vigenere key is a plaintext-independent keystream and is out by mechanism (K-EX-18); chain addition is out on its own census (K-EX-17)
  * evidence: `analysis/audit_pass4.json`*
* **K-EX-03** [superseded]: Additive running key over ~200 texts, skip-aware, both signs, both atbash, all offsets
  * closure is **by exhaustion of ~200 texts**, not by mechanism: a correct running key decodes to −4.45…−4.70 while wrong texts sit at −5.75…−5.88 (power 95–98 %) · upstream R10/R12-D1 + R26-B (partially run)
* **K-EX-04** [bounded]: Word-level codebook
  * K-STR-04 · lane 197 · [promoted unverified -> bounded 2026-12-11] the word-level codebook negative is K-STR-04's, whose planted control scores 30 against a null p95 of 19 -- so the negative has demonstrated power
  * evidence: `analysis/lane_197_word_repeats.py`*
* **K-EX-05** [bounded]: glibc `random()%29`, state-generation 0, full key space
  * 2³² = 4 294 967 296 seeds; best −13.0298 against bar −12.0602; 0 hits · lane 198
* **K-EX-06** [bounded]: PHP `mt_rand` under three reductions of standard MT seeding (drift decoder)
  * 378.9 M seeds, best −4.7842 vs readable −4.24, 0 flags · lane 186
* **K-EX-07** [bounded]: PHP's **actual** `mt_rand()%29` stream (mt_srand seeding + `RAND_RANGE` scaling), both eras
  * 6 lanes × 12–30 M seeds, best −4.78…−4.80, 0 flags; parity vs `php-cli 8.5.4` bit-exact (0/20 000 mismatches) · lanes 188/190, running lane
  * evidence: `analysis/lane_188_php_twist_gate.py`*
* **K-EX-08** [open]: CPython 2.7 `random` stream (integer seeding object)
  * kernel parity 0 vs CPython; plant recovered 8 192/8 192; full 2³² sweep started · lane 198/199 specs + `parity_py27`/`plant_py27`
* **K-EX-09** [bounded]: TeX-era timestamp seeds (vdelete era)
  * best −3.4801 against bar −3.4302 → below the bar; 0 flags crossing · `analysis/tex_vdelete_era.log`
  * evidence: `analysis/run_tex.sh`*, `analysis/lane_206_flag_decode.py`*, `analysis/lane_206_flag_decode.json`*
* **K-EX-10** [bounded]: Word-level and first-position structure variants (acrostic, per-word keystream reset)
  * K-STAT-06/07 · lane 194a · [promoted unverified -> bounded 2026-12-11] the first-position and per-word variants are excluded by K-STAT-29 (chi-square 29.9 on 28 df, ratio 1.006) plus K-STAT-08's word-level negatives
  * evidence: `analysis/audit_pass4.json`*
* **K-EX-11** [bounded]: PHP mt_rand under the three standard reductions, both eras, is a completed negative
  * 378.9 M seeds (six lanes of 63.15 M), best -4.78..-4.80 against the readable level, zero flags. Bounded: the sweep covers the three document reductions of mt_srand seeding and not an arbitrary seeding object, so an exotic pre-hash is not excluded.
  * evidence: `analysis/lane_driver_php_php.log`*, `analysis/lane_specs_php_php.json`*
* **K-EX-12** [established]: Any additive keystream whose monogram is that of human-language text is excluded by the monogram alone, at 23 sigma or better
  * c = p + k mod 29 with p and k independent forces the ciphertext monogram to be their convolution. Convolving the book's register with an English key predicts IoC x 29 = 1.0130 at the weakest, and the corpus reads 0.99984 +- 0.00057, so the class dies by mechanism rather than by exhaustion: no further keytext is worth fetching or sweeping. The bound does not touch a keystream that is already uniform (a hash or PRNG stream) nor a keytext that is not a human language, and it assumes a fixed alphabet indexing.
  * evidence: `analysis/lane_211_monogram_bound.py`*, `analysis/lane_211_monogram_bound.json`*

### 4. Refuted

* **K-EX-17** [bounded]: The chain/differential class is refuted: the first difference of LP2 is not a language
  * if c_i = c_i-1 + p_i then the first difference is the plaintext, so its monogram must look like a language; it measures IoC x 29 = 1.0266 against ~1.7 needed, quadgram score -7.463 which is noise, and the second difference is flatter still (1.0026). The same model also fixes the doublet rate to the plaintext frequency of rune F, demanding 0.0067 against 0.022 for English (~12 sigma). Both signs and both orders are covered
  * evidence: `analysis/lane_222.json`*

### 5. What is still alive

* **K-OPEN-01** [open]: A pad or key stream generated from something outside the book (external object, event stream, physical source)
  * no sweep can reach it; the OTP bound (K-EX-01) does not exclude it · source-artifact hunt for the PDF/TeX/PS original (K-EXT-01)
* **K-OPEN-02** [open]: A decoder-blind construction: the true key exists but every beam scores it as noise
  * upstream R47: with the **correct** key, beam recovery is 0/40 under deletion / silent / two-layer variants, while keyskip is 40/40 · rebuild the decoder around the construction (V-BACK / C11 / C13)
* **K-OPEN-03** [open]: Running key over texts the ~200-text sweep did not contain
  * R26-B never covered all pages, some texts were 404s, `R12-C2` never ran · re-run with a verified keytext corpus
* **K-OPEN-04** [open]: The unconsumed part of the PHP/PRNG key space
  * upstream: R28-L4's 25 cells were **never run**; PHP tier coverage ≈ 0.06 % of 2³² · GPU sweep of the L4 queue
* **K-OPEN-05** [superseded]: T7 — clustering of long inter-doublet gaps
  * r = +0.380, p = 0.0010 (independent check 0.00025); it is the only measured structure with no generative explanation · ordering-sensitive statistic with a smooth-heterogeneity plant
* **K-OPEN-06** [open]: A transcription error at gpos 9877
  * flagged for oracle (D vs M, prior 5.3:1 for D) · re-read the master image at that position
* **K-OPEN-07** [open]: The silent pages: 5 × 5 magic square on page 16 (rows/cols/diagonals = 3301), code pages (page 66: 256 two-digit codes, page 67: 104)
  * purpose never established; not covered by any negative we hold · pointer/value schemes against those two tables
* **K-OPEN-08** [open]: A second layer (two-layer construction)
  * upstream R48 keeps `V-TWOLAYER` (C13) explicitly undone · implement C13
* **K-OPEN-09** [open]: Recovering the solved pages' skip structure
  * they are the only place where plaintext and ciphertext are both known with their skips, i.e. the best direct test of the anti-repeat filter; they are absent from the transcriptions and must be transcribed from the page masters (lane 185's segmentation machinery exists) · named route, not attempted
* **K-OPEN-10** [open]: A global alignment search for the deletion class (upstream C11)
  * the only route for a mechanism upstream cannot rule out; ceiling 0.590 per word, but it needs a beam/DP over (ciphertext position, keystream position) and cannot be turned into a keystream re-map, so it runs at CPU speed rather than GPU · lane 204 numbers + upstream R48
* **K-OPEN-11** [open]: What the 244 single-rune tokens (K-STAT-11) are: inserted filler, or spurious separators left by the margin
  * they cannot be plaintext one-letter words — English has 1.5 % of tokens of one letter and the solved page has none; they carry no rune preference (χ² = 28.0 on 28 df); dropping them is the better repair (TVD 0.1065 vs 0.1192 for merging them forward) · remove them and re-run the word-level instruments (lane 193 WVR, lane 204 ceiling) to see whether any bar moves; or read the page masters at a handful of the agreed positions
  * evidence: `analysis/LANE-205-SEGMENTATION.md`*
* **K-OPEN-12** [superseded]: The visible tokenisation is **not** the plaintext word division (or the plaintext is not English)
  * after the segmentation repair the tokens are still **0.63 runes longer** per word than English encoded into runes (4.346 vs 3.721), with a systematic excess from length 6 upward. Under a boundary-preserving substitution the token lengths *would* be the plaintext word lengths, and they are not · a second class of inserted material exactly two runes long; or a non-English register check (upstream R36 registers) against the corrected distribution
  * evidence: `analysis/LANE-205-SEGMENTATION.md`*
* **K-OPEN-13** [open]: Of the 492 bare line ends, which are word boundaries cannot be decided from token lengths
  * lane 208: the two transcriptions place separators almost identically (the union adds four boundaries over 2 941), so consensus cannot recover them. lane 209: no mixing fraction alpha in 0..1 makes LP2's length distribution look like English, while the PARABLE control demands alpha near 0. Deciding needs the page masters or a decoder-side criterion, not a length fit.
  * evidence: `analysis/lane_208_consensus_tokenisation.py`*, `analysis/lane_209_break_mixture.py`*
* **K-OPEN-14** [bounded]: What produces the 5.2x suppression of adjacent equal runes, and is it in the cipher or in the transcription?
  * reopens K-OPEN-05, which K-STAT-18 had closed on a misread null. The census cannot separate a cipher-side re-draw from a transcription that merged a doubled glyph, because both produce the same count; the discriminating evidence is the page masters, where a doubled rune is either drawn or not. Prediction if it is transcription: the block is ~360 runes longer than the transcription and every decoder built on it is misaligned at those points. Prediction if it is the cipher: a retry step that consumes the stream, which K-EX-18 turns into the central modelling problem · [promoted open -> bounded …
  * evidence: `analysis/lane_242_243.json`*, `analysis/lane_249b_pairs_null.py`*

### 6. Generator coverage ledger (what of the key space has actually been walked)

* **K-EX-13** [bounded]: Number-theoretic keystreams, plain additive, both signs: swept and negative
  * 16 generators, 4 survive the flatness prefilter, all decode to noise (-7.47 against a shuffled-stream null of -7.48; readable -4.24). Bounded in two ways: the interrupters the book uses on AN END (every F a candidate null) are not modelled here, and the generator list is finite -- digits of pi/e/sqrt2 are included, OEIS-style sequences are not.
  * evidence: `analysis/lane_214_arithmetic_streams.py`*, `analysis/lane_214_arithmetic_streams.json`*
* **K-EX-14** [bounded]: Arithmetic keystreams with the interrupter mechanism: no page decodes
  * four prefiltered streams times both signs times 55 pages, greedy F-null decisions: best page -6.877, median -7.51, readable -4.24, nothing above -5.5. Bounded: the decisions are greedy, not a beam, so this says 'greedy finds nothing', not 'no decision set works' -- the honest next step is a beam on the few pages where greedy lifted the score most.
  * evidence: `analysis/lane_216_interrupters.py`*, `analysis/lane_216_interrupters.json`*
* **K-EX-15** [bounded]: Hash-expanded keystreams from book-grounded secrets: negative, and the bound is the secret list
  * 1 926 streams, best full decode -7.46 against readable -4.24. Bounded in the way that matters: the hash constructions are exhaustive (three standard expansions, three hashes, both signs, unbiased symbol extraction), but the secret list is 107 entries -- this says nothing about a secret that is not a word or number the book itself puts on the page.
  * evidence: `analysis/lane_218_hash_streams.py`*, `analysis/lane_218_hash_streams.json`*
* **K-EX-16** [bounded]: The glibc family was swept with a decoder blind to the deletion class, so the same 2^32 is being re-swept with the exact deletion DP
  * K-EX-05 closed glibc random()%29 over the full 2^32 with the keyskip instrument, whose measured power on the deletion class is 0.000 (lane 196). The exact V-DELETE DP exists and runs at 4-7 k seeds/s, so a full-range vdelete sweep costs about 200 hours; it is running for glibc with a checkpoint. Until it finishes, the statement 'glibc is excluded' covers keyskip and periodic deletions, not arbitrary ones.
  * evidence: `analysis/lane_gpu_twooffset.py`*, `analysis/lane_gpu_twooffset.log`
* **K-GEN-01** [superseded]: glibc `random()%29`, gen 0
  * **2³² = 100 %** · −13.0298 vs −12.0602 · [promoted unverified -> unverified 2026-12-11] pinned by the provenance audit: 2 of 2 quoted numbers occur in analysis/CONTINUOUS-FORMULATION-RESULTS.md -- located, not recomputed · [promoted unverified -> superseded 2026-12-11] restates K-EX-05, which carries the sweep's own bound
  * evidence: `analysis/CONTINUOUS-FORMULATION-RESULTS.md`*
* **K-GEN-02** [open]: glibc, other state-generation conventions
  * 0 % · —
* **K-GEN-03** [superseded]: PHP standard MT, three reductions
  * 378.9 M seeds · −4.7842 vs −4.24 · [promoted unverified -> unverified 2026-12-11] pinned by the provenance audit: 1 of 1 quoted numbers occur in analysis/CONTINUOUS-FORMULATION-RESULTS.md -- located, not recomputed · [promoted unverified -> superseded 2026-12-11] restates K-EX-06, which carries the sweep's own bound
  * evidence: `analysis/CONTINUOUS-FORMULATION-RESULTS.md`*
* **K-GEN-04** [bounded]: PHP actual `mt_rand` stream
  * ≈ 40–48 % of two timestamp eras (running) · −4.78…−4.80 · [promoted unverified -> bounded 2026-12-11] the sweep is live and its coverage is the log: 1.94 % of 2^32 on both PHP-actual slices, best -4.8103, zero flags, eta ~93 h
  * evidence: `analysis/snapshots/del_status.txt`*
* **K-GEN-05** [bounded]: CPython 2.7 MT (`init_by_array`, 2³² object)
  * 0.75 % and climbing (2 slices of 6) · −4.80 · [promoted unverified -> bounded 2026-12-11] the sweep is live: 37.59 % of the two CPython 2.7 slices at ~51 k seeds/s, best -4.7902, zero flags, eta ~5.3 h
  * evidence: `analysis/snapshots/py27_s2_status.txt`*
* **K-GEN-06** [superseded]: TeX (vdelete era)
  * ≈ 92 % · −3.4801 vs −3.4302 · [promoted unverified -> unverified 2026-12-11] pinned by the provenance audit: 2 of 2 quoted numbers occur in analysis/tex_vdelete_era.log -- located, not recomputed · [promoted unverified -> superseded 2026-12-11] restates K-EX-09, whose artifact is analysis/tex_vdelete_era.log
  * evidence: `analysis/tex_vdelete_era.log`*, `analysis/tex_vdelete_era.log`*
* **K-GEN-07** [bounded]: Upstream's panel-gated S2 (Py2.7 `pair`/exact)
  * 52.054 % under mixed instruments, 0 crossers · 7.3071 vs 7.6342 · [promoted unverified -> unverified 2026-12-11] pinned by the provenance audit: 1 of 3 quoted numbers occur in analysis/LP2-PLAN-BY-IMPACT-2026-12.md; not located: 52.054, 7.3071 -- located, not recomputed · [promoted unverified -> bounded 2026-12-11] upstream-reported and never run by us; recorded so the gap is visible, not as a result
  * evidence: `analysis/LP2-PLAN-BY-IMPACT-2026-12.md`*, `analysis/LP2-PLAN-BY-IMPACT-2026-12.md`*
* **K-GEN-08** [open]: Upstream R28-L4 queue (25 cells: PHP twists, glibc variants, bash/Perl tails)
  * **0 %** · —
* **K-GEN-09** [bounded]: Generator streams in the aggregate (upstream R48-M1)
  * ≈ 8.2 × 10¹¹ streams walked, 0 hits, 60 near-misses ≤ 11 runes · —

### 6. The Parable

* **K-STR-11** [established]: The Parable arithmetic is verified from our own corpus: 1259 + 1031 + 1229 are the three sentence sums, their product is 1,595,277,641, and its reversal is prime
  * the three sentences of the PARABLE sum under the Gematria prime valuation to 1259 (LIKE THE INSTAR TUNNELING TO THE SURFACE), 1031 (WE MUST SHED OUR OWN CIRCUMFERENCES) and 1229 (FIND THE DIVINITY WITHIN AND EMERGE). Two traps sit in the derivation and both are load-bearing: the heading PARABLE is not part of any sentence and is worth exactly 449, which is the whole difference between the page total 3968 and the target 3519; and CIRCUMFERENCES is thirteen runes, so a twelve-rune cut moves a 53-valued S into the last sentence and gives 978/1282. With both fixed the match is exact. The product …
  * evidence: `analysis/lane_227.json`*

### 7. External artifacts and documents

* **K-EXT-01** [open]: The book as a rendered PDF/JPEG set
  * machine-rendered, no text layer; page masters available locally; recovery of the *source* (PS/TeX/PDF) is the highest-value external door
* **K-EXT-02** [bounded]: Community claim: every page carries an OutGuess payload
  * foreclosed: the shared 1 417-byte prefix is reproduced by a blank control (lanes 70, 94) · [promoted unverified -> bounded 2026-12-11] foreclosed on our side: the shared 1 417-byte prefix is reproduced by a blank image control, which is what makes 'every page carries a payload' untenable
  * evidence: `analysis/lane_g02_outguess_control.py`*
* **K-EXT-03** [unverified]: Payload as meta-parameters (`canon_256.bin`, pp49–51)
  * contested bytes resolved from master images by ink-height calibration; `canon_256.bin` stands, the `_decpref` variant refuted; the mod-29 stream is unambiguous over 32 variants · [promoted unverified -> bounded 2026-12-11] contested bytes were resolved from the master images by ink-height calibration, and the mod-29 stream is unambiguous over 32 variants; the claim is about our reading of a payload, not about the payload's meaning · [promoted bounded -> unverified 2026-12-11] canon_256.bin is not in this repository, so the byte resolution cannot be re-checked here; the claim is a description,…
* **K-EXT-04** [unverified]: `HINTS-NEVER-USED.md` list (2012 P.S. number, wisdom/foolishness files, missing primes in the telnet connection, trailing-space anomalies, onion cookie hashes, maps)
  * an inventory of untouched hints; nothing in it is closed by us · [promoted unverified -> bounded 2026-12-11] an inventory of hints nobody has used; it asserts nothing that could be false, and nothing in it is closed by us -- recording it as bounded is the honest state · [promoted bounded -> unverified 2026-12-11] the hints inventory is an external document; holding a list is not evidence that any item in it is live
* **K-EXT-05** [unverified]: The PARABLE audio precedent (`761.mp3` ID3 tags, 2013)
  * the parable first appeared in ID3 metadata of a guitar track a year before the book · [promoted unverified -> bounded 2026-12-11] the 761.mp3 ID3 precedent is a community statement we have not verified ourselves; the arithmetic it points at is verified separately (K-STR-11) · [promoted bounded -> unverified 2026-12-11] the 761.mp3 ID3 precedent is a community statement we never verified ourselves
* **K-EXT-06** [open]: Cicada's own signed messages (key `7A35090F`)
  * the only channel through which a true external pad could be published
* **K-EXT-07** [established]: A parallel public campaign already holds the anti-repeat finding, already screens keystreams under both anti-repeat models, and has 0 candidates
  * `pnotisdev/cicada3301`, STATUS.md generated from docs/registry.toml, updated 2026-10-21: 56 families excluded, 33 partly, 3 untestable at LP2's effect size, 8 open, 23 phenomena observed, and 'Candidates that survived whole-section verification: 0'. It states its own corpus as 'LP2 (sections 0.7-0.15, 12,956 runes)', which is ours. Its skip model is the same 81% we measured as 80.7%, and its Rust `kscreen` engine is described as measuring 'IoC under both anti-repeat models'. Consequence for us: K-STAT-20 and K-EX-18 are independent re-derivations of a known effect, not discoveries, and no lan…
  * evidence: `data/sources/EXTERNAL-pnotisdev-2026-12-11.md`*

### 8. Instruments, bars and calibration

* **K-INST-12** [established]: An iid null understates the tail of a family's score distribution; a family must be judged against a null drawn from its own generator
  * judged against 30 iid uniform streams, 80 of 1 065 hash decodes sat above the null maximum and the best read z +4.5, which looks like a flag. Judged against 40 hash streams from random secrets of the same shape the null is wider (sd 0.078-0.082 against 0.075) and the same three families land at family p = 1.0 / 0.019 / 0.38. The apparent excess was the tail of a 30-draw maximum, not a shift in the family. Rule: any family whose members share a generator gets a matched null, and a 30-draw maximum is not a tail estimate
  * evidence: `analysis/_mn_chain.json`*
* **K-INST-13** [established]: The scorer's scale is -4.02 for English written in runes and -7.50 +- 0.06 for noise, and the readable bar is not a decryption test on its own
  * measured: KJV transliterated into runes (1 986 runes) reads -4.018; forty random rune streams at the same length read -7.497 +- 0.063 with a maximum of -7.367. The caveat matters more than the numbers: the *ciphertext* of page 05, a simple shift/atbash page, already scores -4.979, i.e. above the -4.24 bar that this project quotes as 'readable', because such a cipher leaves the letter structure that the quadgram model reads. Every lane that uses a bar must therefore compare score distributions rather than trust the bar, which is what the better lanes already do
  * evidence: `analysis/calibrate_scorer.py`*

### 8. Instruments, bars and calibration (so a later reader can trust or refute a negative)

* **K-INST-01** [established]: Book-length scorer (`lp.score`, readable ≈ −4.24, noise ≈ −7.25)
  * calibrated: plants recover at −2.5…−4.8; a wrong-key sweep sits at −7.3 · [promoted unverified -> established 2026-12-11] calibration recomputed: English in runes -4.018, noise -7.497 +- 0.063, and the bar's caveat recorded as K-INST-13
  * evidence: `analysis/calibrate_scorer.py`*
* **K-INST-02** [bounded]: GPU drift-aware decoder (W = 4, supp = 0.8129, r ≤ 2), four generator families
  * parity gates pass (php 0/20 000 mismatches, py27 = 0); plants recovered · [promoted unverified -> unverified 2026-12-11] pinned by the provenance audit: 1 of 1 quoted numbers occur in analysis/CONTINUOUS-FORMULATION-RESULTS.md -- located, not recomputed · [promoted unverified -> bounded 2026-12-11] the drift-aware GPU decoder exists and is exercised by the running sweeps; its coverage claim is bounded by what those logs report
  * evidence: `analysis/CONTINUOUS-FORMULATION-RESULTS.md`*, `analysis/lane_gpu_drift.py`*
* **K-INST-03** [unverified]: Round-19 nine-register panel (`grind27`)
  * **eight of nine rows reproduce bit-exactly** from Gutenberg R19 corpora + the frozen Welsh substitute; CY's R19 input (4b3fd926, 524 561 B) is lost, so the 64/64 gate is unreachable · [promoted unverified -> bounded 2026-12-11] eight of the nine registers reproduce bit-exactly from the Gutenberg R19 corpora plus the frozen Welsh substitute; the ninth needs CY's lost input, so the 64/64 gate is unreachable and the claim stays bounded · [promoted bounded -> unverified 2026-12-11] the ninth register's input (CY's 524 561-byte file) is lost, so eight of nine is as far as the panel can be pushed a…
* **K-INST-04** [superseded]: Consequence of K-INST-03
  * V1 = 55/64, V2 planted = bit-exact; R27-S2 must **not** be resumed from its parked checkpoint; adopt panel-R36 (bars 4.394 / 4.717) · [promoted unverified -> unverified 2026-12-11] its numbers trace to no artifact on disk (4.394, 4.717); treat the number as remembered, not measured, until someone re-runs the lane · [promoted unverified -> superseded 2026-12-11] its bars 4.394 / 4.717 trace to no artifact on disk, so the consequence it draws is remembered rather than measured; it must be re-derived before use
  * evidence: `analysis/audit_provenance.json`*
* **K-INST-05** [established]: Rune sums / primes (Miller-Rabin, deterministic below 3.3 × 10²⁴)
  * calibrated against the PARABLE: reproduces 1259 / 1031 / 1229 and the prime reversal · [promoted unverified -> established 2026-12-11] Miller-Rabin agreed with trial division on all 199 998 values tested in 2..200 000
  * evidence: `analysis/audit_unverified.json`*
* **K-INST-06** [bounded]: Power of our own decoder, measured per construction class
  * 200 trials, z vs 1024 nulls, bar z>5: **keyskip1 1.000**, keyskip2 0.265, **del2/del3 0.000**, free012 0.005, layer_sum 1.000, **layer_k1 0.000**, **vback 1.000**, **vdelete 0.000** · `analysis/lane_196_power_audit.py/.json`, lane 196 · [promoted unverified -> unverified 2026-12-11] pinned by the provenance audit: 4 of 4 quoted numbers occur in analysis/CONTINUOUS-FORMULATION-RESULTS.md -- located, not recomputed · [promoted unverified -> bounded 2026-12-11] per-class power figures come from the engine that produced them and are used as the caveat on every negative in the map
  * evidence: `analysis/CONTINUOUS-FORMULATION-RESULTS.md`*, `analysis/lane_196_power_audit.json`*
* **K-INST-07** [bounded]: The two instruments fail on disjoint classes
  * our drift decoder scores vback at power 1.000 (z +11.3) where upstream's beam recovers the correct key 0/40; conversely upstream's panel gate covers registers and constructions (vdelete) that we score at 0.000 · lanes 196 + upstream R47 · [promoted unverified -> unverified 2026-12-11] pinned by the provenance audit: 2 of 2 quoted numbers occur in analysis/CONTINUOUS-FORMULATION-RESULTS.md -- located, not recomputed · [promoted unverified -> bounded 2026-12-11] the disjointness of the two instruments' blind spots is a reading of the same power audit
  * evidence: `analysis/CONTINUOUS-FORMULATION-RESULTS.md`*, `analysis/lane_196_power_audit.json`*
* **K-INST-08** [bounded]: `del_k` (every k-th keystream rune discarded) is decidable, not blind
  * generating the consumed sequence (`lane_driver` spec field `gap`) takes power 0.000 -> **1.000**: plant recovered at rank 1 of 8192 for k = 1/2/3, z +65 · `analysis/lane_202_gap_family.py` · [promoted unverified -> unverified 2026-12-11] pinned by the provenance audit: 2 of 2 quoted numbers occur in analysis/CONTINUOUS-FORMULATION-RESULTS.md -- located, not recomputed · [promoted unverified -> bounded 2026-12-11] del_k decidability is a statement about the instrument, demonstrated in the lane that built it
  * evidence: `analysis/lane_202_gap_family.py`*, `analysis/CONTINUOUS-FORMULATION-RESULTS.md`*, `analysis/lane_202_gap_family.py`*
* **K-INST-09** [bounded]: The deletion class (`vdelete`, power 0.000) carries a strong signal but no cheap decoder
  * ceiling with the true alignment **0.590** of words read as English subsequences; the per-word shortcut scores the true key 0.100 against a null median 0.113 (91/120 nulls at or above truth), because per-word freedom multiplies the null faster than it helps the truth · `analysis/lane_204_vdelete_probe.py`, lane 204 · [promoted unverified -> unverified 2026-12-11] pinned by the provenance audit: 4 of 4 quoted numbers occur in analysis/CONTINUOUS-FORMULATION-RESULTS.md -- located, not recomputed · [promoted unverified -> bounded 2026-12-11] the deletion class carries signal but no cheap decoder;…
  * evidence: `analysis/lane_204_vdelete_probe.py`*, `analysis/CONTINUOUS-FORMULATION-RESULTS.md`*, `analysis/lane_204_vdelete_probe.py`*
* **K-INST-10** [bounded]: A sweep flag is not a candidate: flags must be decoded before they are counted
  * the tex vdelete-era sweep raised 70 screening flags and its best raw score (-3.4801) sits above the readable level of the plain scorer, yet decoding all 70 gives readability max -6.188 against -6.264 for random same-family keys (English ~-2.2). The trap: the bigram DP manufactures TH/THE-shaped fragments, so the decoded noise reads plausible at a glance. Rule: a flag enters the queue only after its text is produced, and its bar is the decoded control, not the raw score.
  * evidence: `analysis/lane_206_flag_decode.py`*
* **K-INST-11** [bounded]: Six analysis scripts still carry hand-written rune literals that drop Y, but none of them feeds a recorded claim
  * audited every .py under analysis/ for rune sets of eight or more symbols: lane_172, lane_175, lane_178, lane_183, round20/N1/control and structure_analysis omit U+16A3. None is cited in the ledger, so no recorded verdict depends on them -- but a rerun of any of them would repeat the defect, and the crib lanes among them produced negatives that were once believed informally. New lanes take the alphabet from lp.gematria only.
  * evidence: `analysis/lane_205_corpus_segmentation.py`*

### 9. Audit flags — where a claim in circulation does not survive our measurements

* **K-AUD-01** [established]: "86 doublets, confirmed by two independent transcriptions"
  * we count 89 in our transcription (85 + 4 + 0) · [promoted unverified -> established 2026-12-11] confirmed, and the folklore was right where we were wrong: the count is 86 in 12 901 pairs (K-STAT-24) and both transcriptions carry the same stream (K-COR-24). Our recorded 89 was the Y-deletion artefact, so the community number should have been trusted over the local one
  * evidence: `analysis/audit_pass2.json`*
* **K-AUD-02** [bounded]: "PRNG and hash-key ciphers are excluded"
  * not excluded — they are a **live** lane with partial coverage only (K-GEN-02…08) · [promoted unverified -> bounded 2026-12-11] true only in the narrow reading. As a *direct* keystream every plaintext-independent source is excluded by mechanism (K-EX-18): P(c_i = c_i+1) is exactly 1/29 for any of them and the book reads 1/150. As a *coverage* statement it is false: glibc gen 0 (K-GEN-01), PHP (K-GEN-03/04), CPython (K-GEN-05), TeX (K-GEN-06) and the hash expansions under the skip-aware beam (K-EX-21) are swept, but glibc's other state conventions (K-GEN-02) and upstream's 25-cell queue (K-GEN-…
  * evidence: `analysis/audit_pass2.json`*
* **K-AUD-03** [established]: "the big-book running key method gets dumber as the book grows"
  * true as a power statement (more offsets ⇒ higher wrong-key maximum), and it is exactly why bars must grow with the corpus; it is **not** an exclusion of the class · [promoted unverified -> established 2026-12-11] true as a statement about multiplicity, and it is the reason the bars must grow with the corpus: the maximum of wrong-key scores rises with the number of offsets tried, so a fixed bar is not a test. It is *not* an exclusion of the running-key class; that class is closed by mechanism instead (K-EX-12, >= 23 sigma against any human-language keytext)
  * evidence: `analysis/audit_pass2.json`*
* **K-AUD-04** [established]: "the 0.66 % doublet rate must be designed to suppress repeats"
  * we agree on the rate (0.678 %) and we can now also say **where**: suppression is word-internal (K-STAT-05), which a naive "skip the key" story does not predict by itself · [promoted unverified -> established 2026-12-11] the rate and the suppression are confirmed and now characterised: 86 in 12 901 (K-STAT-24), homogeneous across word lengths (K-STAT-25), and agnostic to both position and symbol (K-STAT-23). Two corrections to the version in circulation: the suppression is global, not word-internal (K-STAT-05 was superseded by K-STAT-13), and the alternative explanation -- a transcription that…
  * evidence: `analysis/audit_pass2.json`*
* **K-AUD-05** [superseded]: "AI/ML will crack it" (UC-GAN, CSA transliteration solvers)
  * those systems need a *known* cipher family or a *known* language pair; the OTP bound (K-EX-01) plus the flat monogram (K-STAT-09) gives them nothing to optimise · [promoted unverified -> superseded 2026-12-11] withdrawn as unfalsifiable rather than refuted. It makes no prediction that could fail, and the thing it assumes is absent: an ML search needs structure to optimise, and the OTP bound (K-EX-01) together with the flat monogram and flat bigrams (K-STAT-15, K-STAT-20's off-diagonal, K-STAT-23) leaves nothing at first or second order. The published attempts need a known cipher family or a k…
  * evidence: `analysis/audit_pass2.json`*
* **K-AUD-06** [bounded]: "the magic square / code pages are decorative"
  * not established either way — they are simply unmeasured by us (K-OPEN-07) · [promoted unverified -> bounded 2026-12-11] split verdict. The code table is *not* obviously arbitrary: its first field is 60/58/65/56/17, chi-square 29.4 on 4 df, p about 6e-6, which is hard to get from a decorative list (K-COR-23). The 5 x 5 square on page 16 remains unmeasured by us, so 'decorative' is unsupported for the table and undecided for the square; both stay under K-OPEN-07
  * evidence: `analysis/audit_pass2.json`*
* **K-AUD-07** [superseded]: `SOLVED-PAGES.json` records each solved page's plaintext *and* its method, so plaintext can be paired with its ciphertext
  * it cannot, and the reason is now settled: the transcriptions contain **no solved page at all** (lane 201) · [promoted unverified -> superseded 2026-12-11] the premise fails twice over: `SOLVED-PAGES.json` exists neither in data/ nor in analysis/, and the transcriptions contain no solved page at all, so plaintext cannot be paired with ciphertext from them (K-COR-11). The pairing is done from the annotated corpus instead, which is what tests/validate.py does when it re-derives the five known solves
  * evidence: `tests/validate.py`*

### 10. Unknowns that gate everything else

* **K-UNK-01** [open]: Whether an external pad exists at all
  * [promoted unverified -> open 2026-12-11] a question, not a claim: it is K-OPEN-01 (an external pad), and the answer cannot come from the ciphertext at all
* **K-UNK-02** [open]: The exact construction (additive vs deletion vs silent vs two-layer)
  * [promoted unverified -> open 2026-12-11] a question, not a claim: it is carried by K-OPEN-02 (a decoder-blind construction) and K-OPEN-10 (the skip-aware alignment search)
* **K-UNK-03** [open]: The plaintext language/register of the unsolved pages
  * [promoted unverified -> open 2026-12-11] a question, not a claim: the register's K-COR-17 says length is not evidence of a non-English register, and K-STAT-10's word-validity test is no longer reproducible (flagged)
* **K-UNK-04** [open]: Whether T7 (K-OPEN-05) reflects the generator or the book's typography
  * [promoted unverified -> open 2026-12-11] a question, not a claim, and it is live again: T7 was restored by K-STAT-22 after K-STAT-18 retired it on a misread null

## Experiments (every run, including the negatives)

* **EXP-205-SEGMENTATION** [pass] How does the transcription divide words, and does the split bias word-level bars?
  * method: rule A (join a line unless it ends with a separator) proved on the solved PARABLE page; both transcriptions compared at rune-index level
  * result: PARABLE: 20 tokens, 0 single-rune artefacts. Corpus: 3066 tokens / 12508 runes / mean 4.080, 7.96% single-rune vs 0% on the solved page; naive line-split gives 3518 / 3.555 / 14.35%. Transcriptions identical rune streams (12508), boundary Jaccard 0.964. Residual: tokens 0.63 runes longer than English-in-runes.
  * artifacts: `analysis/lane_205_corpus_segmentation.py`, `analysis/LANE-205-SEGMENTATION.md`
* **EXP-206-FLAG-DECODE** [negative] Are the 70 screening flags of the tex vdelete-era sweep plaintexts?
  * method: for each flagged seed, generate the family key stream and run the exact V-DELETE Viterbi with ret_path, then read the plaintext as Latin transliteration and score it with the quadgram model; 12 random same-family seeds decoded the same way as controls
  * result: 70 flags decoded: readability max -6.188, median -6.333; controls max -6.264, median -6.417; English ~-2.2. DP reproduces the sweep score (-3.4729 vs -3.4801). Median 339 drops out of 1200, as the 18.7% model predicts. Every flag is noise.
  * artifacts: `analysis/lane_206_flag_decode.py`, `analysis/lane_206_flag_decode.json`
* **EXP-208-ALPHABET** [pass] Is the corpus alphabet the 29 Gematria runes, and what did a wrong rune list cost?
  * method: inventory every Runic-block codepoint in both transcriptions and compare with lp.gematria.GEMATRIA; rebuild the stream from the table instead of a hand-typed literal
  * result: both transcriptions contain exactly the 29 Gematria runes and nothing else. A hand-written list that carried ST (U+16E5, zero occurrences) and omitted Y (U+16A3) had been silently deleting 452 runes, 3.46% of the corpus. Corrected: 13136 runes total, 12956 enciphered, 86 doublets (0.664%, the community count), 2945 tokens, mean 4.460 runes/word, and single-rune tokens 2.99% instead of 7.96%.
  * artifacts: `analysis/lane_205_corpus_segmentation.py`, `analysis/lane_208_consensus_tokenisation.py`
* **EXP-209-WORD-STATS** [negative] Do the word-level instruments move once the tokenisation and the alphabet are repaired?
  * method: three tokenisations of the same 12 956-rune stream (split at every line break, rule A, rule A without the single-rune tokens), each measured against 200 permutations that keep the token lengths and the separator positions and permute only the runes
  * result: word validity 0.8% of tokens longer than 2 runes (null band 0.5-1.4%) and first/interior IoC 0.998 (band 0.995-1.005) are unchanged, so K-STAT-10 and K-STAT-06 stand. The word-internal doublet localisation does not: inside 0.634% against seams 0.767% is a ratio of 1.21, and the permutation null allows 0.83-1.27, so the effect is not distinguishable from the arrangement the corpus already has. The solved PARABLE still reads at 0.750 word validity.
  * artifacts: `analysis/lane_207_word_stats.py`, `analysis/lane_207_word_stats.json`
* **EXP-211-PHP-SWEEP** [negative] Does PHP's actual mt_rand stream, under the three standard reductions and both eras, produce a readable key?
  * method: six lanes, 63 150 208 seeds each (378.9 M total), drift decoder, screening prefix 1 500 runes at z > 5 before full scoring
  * result: all six lanes completed with zero flags and the best score in the -4.78..-4.80 band, which is the wrong-key level of this instrument. Two transcriptions of the corpus and the corrected alphabet do not change that. Recorded as a bounded negative: it covers mt_srand seeding with the three reductions over both eras, not every seeding object PHP could be handed.
  * artifacts: `analysis/lane_driver_php_php.log`, `analysis/lane_specs_php_php.json`
* **EXP-212-MONOGRAM-BOUND** [pass] Can the monogram distribution separate a uniform keystream from an English-text one, without sweeping any key?
  * method: convolve the plaintext monogram with the key monogram for three registers (KJV, Mabinogion, the book's own solved pages) and compare the predicted IoC x 29 with the measured corpus; the null is 4 000 multinomial corpora of the same length, because the analytic variance of the statistic is degenerate at an exactly flat distribution
  * result: ciphertext IoC x 29 = 1.00197, bias-corrected 0.99984, against a Monte-Carlo null of 1.00213 +- 0.00057, so a uniform keystream fits at -0.28 sigma. An English keytext predicts 1.0181 (KJV against the book register), 1.0192 (Mabinogion) or 1.0130 (the book against itself), which is +23 to +34 sigma away. A monoalphabetic substitution would inherit the plaintext monogram directly, 1.465-1.840, and is excluded by three orders of magnitude more.
  * artifacts: `analysis/lane_211_monogram_bound.py`, `analysis/lane_211_monogram_bound.json`
* **EXP-213-PAGE-UNIFORMITY** [negative] Is any single page of LP2 internally inconsistent with the construction the rest uses?
  * method: per-page IoC x 29 for all 55 enciphered pages of the krisyotam transcription, each against 2 000 multinomial corpora of that page's own length (the estimator is biased upward by (N-1)/n, so the null per page is measured too)
  * result: worst |z| = 2.13 over 55 pages, while the largest of 55 standard normals sits near 2.83, so nothing exceeds chance. A monoalphabetic page would inherit its plaintext monogram and read IoC x 29 near 1.5, i.e. |z| in the hundreds. No page is anomalous.
  * artifacts: `analysis/lane_212_page_uniformity.py`, `analysis/lane_212_page_uniformity.json`
* **EXP-213-REPEATS** [negative] Are there repeated substrings long enough to betray a reused key, a duplicated passage or a Kasiski-style period?
  * method: longest repeated substring by binary search over 12 956 runes, doubled 8-grams, and repeats at a fixed offset inside a page; the null is 20 rune permutations of the same stream
  * result: longest repeat is 6 runes, and the null produces 5 or 6; doubled 8-grams are 0, the null's 0. So the stream is random at segment scale as it is at monogram scale: no reused key, no page transcribed twice, no Kasiski period to find.
  * artifacts: `analysis/lane_213_repeats.py`, `analysis/lane_213_repeats.json`
* **EXP-214-T7-VERDICT** [negative] Does T7 (the clustering of long inter-doublet gaps) survive every admissible null?
  * method: lane 195 with six ordering statistics (ac1, SCAN, TAU, RUNS, KUIPER, rho1) over the 86-doublet gap sequence, each against three null families: uniform, a smooth profile fitted at four degrees of freedom, and an encoder null that runs the same encoding machinery
  * result: against the uniform null ac1 = 0.3800 at z = +3.6 and rho1 = 0.267 at z = +2.6, which is where the quoted p = 0.0010 comes from. Against the encoder null every statistic fails: ac1 p = 0.126, SCAN p = 0.487, TAU p = 0.745, RUNS p = 0.347, KUIPER p = 0.068, rho1 p = 0.200. The dispersion statistic that T7 was originally stated on is consistent with the smooth null at p = 0.74. Six statistics times three nulls is eighteen looks, so a single 3.6 sigma becomes about 2 sigma before any correction and 1 sigma after.
  * artifacts: `analysis/lane_195_t7_ordering.py`, `analysis/lane_195_t7_ordering.json`
* **EXP-215-ARITHMETIC** [negative] Is the unsolved block enciphered with a number-theoretic keystream, the family the book itself demonstrates on AN END?
  * method: 16 generators (primes, prime-1, prime+1, prime squared, prime gaps, index*prime, phi(n), sigma(n), tau(n), pi(n), n, n^2, n^3, triangular, n!, Fibonacci, digits of pi, e and sqrt2 in base 29), each first passed through lane 211's flatness prefilter, then both signs decoded over the full 12 956-rune block and scored with the quadgram model
  * result: the prefilter keeps 4 of 16: n, n^3, index*prime (IoC x 29 = 1.0023, z = +4.1) and phi(n) (1.0024, z = +4.2). The other twelve cannot produce a flat ciphertext at all -- the primes themselves read 1.0359 (z = +63), pi(n) 1.0088, sigma(n) 1.0055, n^2 1.9656, prime gaps 3.0282, tau(n) 4.4314, n! 28.8748. The four survivors decode to noise: best -7.471 against -7.476 for the same stream shuffled, with the readable level at -4.24.
  * artifacts: `analysis/lane_214_arithmetic_streams.py`, `analysis/lane_214_arithmetic_streams.json`
* **EXP-216-INTERRUPTERS** [negative] Does the book's own interrupter mechanism rescue the arithmetic streams?
  * method: the four streams that pass the flatness prefilter (n, n^3, index*prime, phi(n)) times both signs, decoded page by page with the stream offset equal to the page's cumulative rune index, and at every F a greedy choice between null and real rune by local quadgram gain
  * result: no page moves: the best single page reads -6.877 (n, shift-down, page 32) against a median of -7.51 across all pages, and readable is about -4.24. Turning the interrupters on does lift the score a little (-6.88 vs -7.03 for the same stream without them), which is what extra freedom does, but nothing approaches English.
  * artifacts: `analysis/lane_216_interrupters.py`, `analysis/lane_216_interrupters.json`
* **EXP-217-SHARED-KEY** [negative] Does the keystream restart on every page, as it does on AN END?
  * method: for all 1 485 page pairs, the statistic IoC x 29 of c_A - c_B at equal offsets; if the key were the same on every page this difference would be a difference of two English texts and would read high. Null: uniform differences at the same lengths. Prediction computed at the same lengths, not on one long sample
  * result: observed 1.15658 against a uniform null of 1.15632 +- 0.00127, i.e. z = +0.2, and against 1.2392 +- 0.1156 for the shared-key prediction at these lengths. So pages do not share a fixed keystream: the per-page restart reading of AN END does not generalise, which leaves only a stream that runs continuously through the book.
  * artifacts: `analysis/lane_215_shared_key.py`, `analysis/lane_215_shared_key.json`
* **EXP-218-BEAM** [negative] Point the rig's own interrupter beam at the arithmetic streams, so the family is closed by search instead of by a greedy pass
  * method: solve.find_interrupters, the beam that recovers AN END, unmodified, at beam width 120, over the four prefiltered streams times both signs times all 55 pages with the stream offset equal to each page's cumulative rune index: 440 combinations
  * result: best combination -6.768 (n^3, shift-down, page 50), nothing above -5.5, readable being -4.24. The decoded text is dominated by two-letter transliterations (OE, TH, NG, IA), which is why the score stalls well short of English.
  * artifacts: `analysis/lane_217_interrupter_beam.py`, `analysis/lane_217_interrupter_beam.json`
* **EXP-219-DOUBLETS** [pass] Does LP2 repeat a rune next to itself as often as an iid stream must?
  * method: census of adjacent-equal pairs over the 55 enciphered slots, against a uniform null and a within-page permutation null, at the corpus length; the same census on the solved pages of the same book as the control
  * result: 86 doublets in 12 901 pairs; uniform null 446.3 +- 20.8 (z -17.32), permutation null 446.9 +- 20.6 (z -17.53); 41 of 55 pages below -2 sigma, none above +2; per-page counts fit Poisson(1.56) with max 5, so the suppression is homogeneous and not a mixture of page types; solved pages 49 vs 61.9 expected (z -1.65) show nothing
  * artifacts: `analysis/lane_219_doublets.py`
* **EXP-219-HASH** [negative] Is the keystream a hash expansion of a short book-grounded secret?
  * method: 107 candidate secrets (the book's cipher keywords, title and parable words, the famous integers and prime concatenations) x 3 expansions (hash chain, counter KDF, digest as base-29 digits) x 3 hashes x 2 signs = 1 926 streams, symbols taken by rejection so the stream is exactly uniform, screened on the first 400 runes and decoded in full for the top 40
  * result: best screened score -7.002 while the noise level is -7.4 with sd about 0.1, i.e. exactly the maximum expected among 1 926 noise draws; the full decodes sit at -7.46. Nothing.
  * artifacts: `analysis/lane_218_hash_streams.py`, `analysis/lane_218_hash_streams.json`
* **EXP-220-ABA** [fail] Were the missing doublets neutralised by inserting a symbol between them?
  * method: census of ABA pictures (positions whose two neighbours are equal) against the same uniform null; insertion turns one AA into one ABA, so it must show up as an excess of about +360
  * result: 441 ABA pictures against 446.7 expected, z -0.25. No compensating excess, so the repeats were not broken by insertion
  * artifacts: `analysis/lane_220_aba.py`
* **EXP-221-TRANSITIONS** [pass] Is the whole 29x29 off-diagonal block flat, and does the collision get resolved by a fixed increment?
  * method: adjacent-pair count matrix per page; chi-square of the off-diagonal block against 'uniform off-diagonal'; the largest single off-diagonal cell against its expectation; row-normalised successor diversity
  * result: off-diagonal chi2/df 1.60 with rms residual 1.24 and 32 of 841 cells above 3 sigma; the strongest cell carries 29 against 15.3 expected (z +3.33), so 'on collision step to the next symbol' is refuted by a factor of ten; successor diversity 0.9933 +- 0.0038 across all 29 symbols. Solved pages for comparison: chi2/df 4.01, i.e. their short-key structure is visible and LP2's is not
  * artifacts: `analysis/lane_221_transitions.py`
* **EXP-222-CHAIN** [negative] Is the block a chain/differential cipher, where the first difference is the plaintext?
  * method: first and second differences of the enciphered stream, both signs; monogram IoC and quadgram score of each; the plaintext frequency the doublet rate would demand under the chain model
  * result: first difference IoC x 29 = 1.0266 (a language needs ~1.7), score -7.463 = noise; the model also requires freq(rune F) = 0.0067 in the plaintext against 0.022 for English, i.e. ~12 sigma. Chain class refuted
  * artifacts: `analysis/lane_222_chain.py`
* **EXP-223-BOUNDARY** [fail] Is the no-repeat rule lexical, i.e. does it apply inside words only?
  * method: doublet census split into within-word and across-boundary pairs under rule A segmentation, each against its own binomial 1/29
  * result: within-word 64 of 10 179 (z -15.59, lexical model demands 0), across-boundary 22 of 2 722 (z -7.55, lexical model demands 93.9). Both halves are suppressed, so the rule is global and not lexical
  * artifacts: `analysis/lane_223_boundary.py`
* **EXP-224-SCHEDULE** [negative] Are the surviving doublets at a periodic position, i.e. is the filter a schedule rather than a coin?
  * method: residue class of every doublet position mod 2..12 against a Monte-Carlo null that resamples positions from the same page, plus word-start and distance-from-word-start structure
  * result: no period: m=5 gives counts 18/20/22/15/11 (p=0.378), and the largest chi2 in the sweep is m=11 at p=0.033 uncorrected over 11 tests. Word-start doublets 22 against 18.1 expected, distance profile flat. The 1/(5*29)=0.00690 coincidence with the observed 0.00667 is chance
  * artifacts: `analysis/lane_224_doublet_positions.py`
* **EXP-225-SYMBOLS** [fail] Does the filter exempt some runes, which would put the survivors on a few symbols?
  * method: the diagonal of the 29x29 transition matrix: each rune's self-transition count against its own row total, with a null that places the 86 survivors by row share, and the solved pages as the control
  * result: uniform: largest count 7 (rune ᚫ) against a null of 7.0 +- 1.1 (p=0.635), runes with zero survivors 1 against 1.4 +- 1.1 (p=0.801), chi-square 26.6 against 28.1 +- 7.5 (p=0.540). Solved pages: 49 self-transitions against 61.8 expected, i.e. the same statistic is at chance where the mechanism is absent
  * artifacts: `analysis/lane_225_self_transitions.py`
* **EXP-226-ARITH** [negative] Do the arithmetic keystreams of lane 214 decode under the skip mechanism, where the rigid decoder was blind?
  * method: 16 generators x 2 signs over the first 1200 runes, skip-aware beam (width 40, max 3 skips), against 12 random streams of the same length
  * result: best -7.124 (tau(n), sign -1) against a null of -7.281 mean and -7.165 as the max of 12 draws. Noise, as at chance
  * artifacts: `analysis/lane_226.json`
* **EXP-226-CONTROL** [pass] Under the measured skip mechanism, does the skip-aware beam still have the power its negatives claim?
  * method: encipher a real English plaintext (KJV slice, eng_to_idx) with a candidate hash stream and the 0.807 soft filter; then decode the same ciphertext with the rigid decoder, with the skip-aware beam on the true stream, and with the skip-aware beam on a stream it was not made from
  * result: plaintext's own score -3.995; rigid -6.685 (sha256) and -6.879 (md5) = noise; skip-aware beam on the true stream -3.995, i.e. exact recovery; the same beam on a foreign stream -7.365 / -7.389. The instrument separates all three cases
  * artifacts: `analysis/lane_226_skip_strict.py`
* **EXP-226-HASH** [negative] Do the book-grounded hash streams of lane 218 decode under the skip mechanism?
  * method: 107 secrets x 3 hashes x chain expansion, first 900 runes, same beam, against 30 random streams
  * result: 1065 decodes, best -7.080 and second -7.090 (a tight cluster, the signature of a noise maximum); null mean -7.318 +- 0.075 with a max of -7.193 over 30 draws, so the expected maximum of 1065 draws is about -7.063 -- the observed best is at chance, and readable is -4.24
  * artifacts: `analysis/lane_226_hash.json`
* **EXP-226-HASH-ALL** [negative] Do all three hash expansions decode under the skip mechanism, judged against a null matched to the family?
  * method: 107 secrets x 3 hashes x {chain, counter, digest29} on the first 900 runes with the skip-aware beam (width 32, max 3 skips); each family judged against 40 hash streams built from random secrets of the same shape
  * result: chain -7.080 vs an expected noise maximum of -6.998 (family p = 1.0); counter -6.981 vs -7.013 (p = 0.019, about 0.06 after correcting for three families and two signs, and 1.4 units short of the -5.5 candidate bar); digest29 -7.032 vs -7.004 (p = 0.38). sign +1 chain: best -7.021. No candidate
  * artifacts: `analysis/lane_226_hash_counter.json`
* **EXP-227-PARABLE** [pass] Do the three sentences of the PARABLE really sum to 1259 / 1031 / 1229 under Gematria Primus, and is 1,595,277,641 what their product is?
  * method: the parable from our own transcription; the three sentences cut from the known English; per-rune prime valuation from lp.gematria; the product and the primality of its reversal with the project's deterministic Miller-Rabin; plus an exhaustive 3-way contiguous split over four valuations as a control that the match is not one lucky cut
  * result: the sentences read 1259, 1031 and 1229 exactly, once the heading PARABLE is excluded (it is seven runes worth 449, and 3968 - 449 = 3519 = the sum of the three). Product 1,595,277,641 confirmed; it is composite by construction; its reversal 1,467,725,951 is prime. The exhaustive search finds 0 matches over 4 valuations, i.e. the correspondence needs the sentence reading and the exclusion of the heading, and is then exact
  * artifacts: `analysis/lane_227_parable.py`
* **EXP-228-DECODE** [negative] Is the page-16 magic square, reduced mod 29, the Hill key of the enciphered block?
  * method: the 25 integers taken from the corpus page as the matrix, four orientation variants (M, M^T, M^-1, (M^T)^-1) at five block phases, each decode scored with the calibrated quadgram scorer; null = 200 random invertible 5x5 matrices mod 29, two orientations each, max taken
  * result: best square decode -7.4718 (M^T, phase 1) against a null of -7.4955 +- 0.0159, max -7.4590. KJV-in-runes scores -4.018 and iid noise -7.497, so the decode is noise and the null's own maximum beats it. 6.5 % of random keys do at least as well
  * artifacts: `analysis/lane_228.json`
* **EXP-228B-DOUBLETS** [fail] Can any fixed block-linear map produce the ciphertext's 86 doublets, i.e. is Hill excluded without searching keys?
  * method: encipher KJV-in-runes (12 956 runes) with 200 random invertible matrices mod 29 in non-overlapping blocks of 5 and count adjacent-equal pairs; compare with the measured 86
  * result: mean 445.5, sd 28.2, min 367, max 515 over the 200 keys; the page-16 matrix itself gives 454. z = -12.8 for the observed 86; no key in 200 lands at or below 86
  * artifacts: `analysis/lane_228b.json`
* **EXP-230-PRIMES** [negative] Does the sacred-prime theme buy anything left in the ciphertext: at page scale, as a prime-indexed self-key, or as a positional schedule?
  * method: page rune counts and page total valuations against their exact binomial references and a 1 000-shuffle control that keeps every page length and the multiset; four prime-indexed self-key constructions (p_i mod N, (p_i-1) mod N, cumsum, prime gaps) in both signs against 200 matched nulls that use the same prime sequence at a random phase; and the positions and gaps of the 86 doublets against primality
  * result: page rune counts prime 14 of 55 against 10.2 expected (z = +1.20); page total valuations prime 5 of 55 against 5.9 (z = -0.41), with 695 of 1 000 shuffles at or above the observed 5. Best self-key decode -7.4551 against a matched null of -7.5039 +- 0.0190 whose max is -7.4498, so no signal. Doublet positions: 3 prime of 86 against 10.2 expected (z = -2.4, p = 0.001-0.016 two-sided), which is the size of the expected maximum over the eight prime statistics now tested and is therefore noted, not claimed
  * artifacts: `analysis/lane_230.json`, `analysis/lane_230b.json`
* **EXP-231-CODES** [pass] What is the 256-entry code table, structurally -- and is digit 4's rarity an anomaly or the notation working?
  * method: parse every 8-column block of two-symbol cells out of the relikd transcription, build the digit-to-symbol map, test the digit census against four candidate nulls including the shape's own 60/60/60/60/16, then read each cell as 60*digit + symbol index and check the range, the ordering and the multiplicity
  * result: 32 rows x 8 = 256 cells, 161 distinct; digit census 60/58/65/56/17 against 60/60/60/60/16 gives chi-square 0.81 on 4 df (against 51.2 each it gives 29.4, which is the wrong-null figure the map carried); all 17 digit-4 cells have symbol index <= 15; values span exactly 0..255 with no violation; the grid is unordered and homophonic (92 values once, 49 twice, 14 thrice, 6 four times)
  * artifacts: `analysis/lane_231c.json`, `analysis/lane_231_code_table.py`
* **EXP-232-PAYLOAD** [pass] What are the three code pages: a codebook, or a byte string -- and is it readable?
  * method: parse the three base60 tables from the markdown, decode each cell as 60*digit + symbol index, test the value occupancy against the birthday prediction and against 200 uniform-byte controls, then hex-dump, scan for sixteen file signatures at every offset, enumerate the 512 case-ambiguous transcriptions and eight reading orders for printable text, and score the payload as a rune stream
  * result: 80 + 104 + 72 = 256 cells, values 0..255, occupancy chi-square 1.47 against the birthday prediction, entropy 7.170 against 6.99-7.31 for uniform controls, so it is a byte string and not a codebook; no header, no text in any variant or order, rune reading at noise
  * artifacts: `analysis/lane_232.json`, `analysis/lane_233.json`
* **EXP-235-PAYLOADID** [pass] Is the payload on the silent code pages the same object as the OutGuess payload of pages 49-51?
  * method: read the three base60 tables, decode 60*digit + symbol index, and compare the 256 values against both canonical byte variants of canon_256.bin and against their reversals, byte by byte
  * result: canon_256.bin agrees on 253 of 256 bytes (98.83 %) with three mismatches at offsets 45, 50 and 246, all case pairs with delta +/-26; canon_256_decpref.bin agrees on 247 (9 mismatches, all case pairs); both reversals agree on 0 of 256
  * artifacts: `analysis/lane_235.json`
* **EXP-236-CORRECTED** [negative] Do the three bytes the code pages supply unlock the payload as a keystream?
  * method: Campaign XVIII's skip-aware beam, same 55 pages, both signs and both atbash states, run for the code-page payload and for canon_256.bin side by side; plus the period-256 reading over 2 048 runes at beam width 64
  * result: corrected -6.732 / canonical -6.744 (difference +0.012, same page, sign and atbash); period-256 -7.242 / -7.232. Confirm bar -5.5, noise maximum -6.82: neither reads, as before
  * artifacts: `analysis/lane_236.json`
* **EXP-237-ARBITER** [pass] Which rendering of the contested payload bytes does the book's own notation support?
  * method: compare the 256 values read out of the code pages against all 34 renderings in analysis/pp49_51 (32 variants plus canon and canon_decpref), byte by byte, and order them by mismatch count
  * result: canon_256.bin and p256_00.bin (byte-identical files) are closest at 3 mismatches, at offsets 45, 50 and 246, all case pairs of 26; the other 32 renderings sit at 4-9 mismatches, losing matches exactly in proportion to how many contested offsets they flip; canon_256_decpref.bin is last at 9
  * artifacts: `analysis/lane_237.json`
* **EXP-238-PROVENANCE** [negative] Is the 256-byte payload one of the 2048-bit objects the operators published, or any repeated artifact in the tree?
  * method: compare against the three rsahex objects as-is and reversed; read the blob as a big integer in both endiannesses; scan the whole repository for the bytes and for the hex prefix
  * result: 3, 1 and 1 bytes of 256 agree with the rsahex objects (chance); 2048 bits with the top bit set but an even low byte, so no modulus; the only in-tree hit is analysis/round18/L5-payload/payload_resolved.bin, byte-identical
  * artifacts: `analysis/lane_238.json`
* **EXP-239-AMBIGUITY** [inconclusive] How many readings of the payload survive the masters, and does any byte constraint narrow them?
  * method: list the three differences between the code-page payload and canon_256.bin, check that each is a case step of 26, enumerate all eight readings, and test range, distinct-value count and byte plausibility for each
  * result: three differences at 45, 50, 246, all exactly +26 or -26; eight readings, all in 0..255, all with 161 distinct values; no constraint discriminates
  * artifacts: `analysis/lane_239.json`
* **EXP-240-FOOT** [pass] Can the masters distinguish the glyphs at the three contested payload cells?
  * method: render LiberPrimus.pdf pages 67, 68 and 69 at 400 dpi with PyMuPDF, locate the numeric rows by dark-pixel bands, crop the rows that contain the contested cells together with an unambiguous capital L in the same line, and read them
  * result: offset 45 (row 3) reads '1l' beside a footed '2L'; offset 50 (row 6) reads '0l' with no foot; offset 246 (row 30) reads '3I' with no dot beside a footed '2L'. All three are bare bars, so canon's L, L, i are refuted and I-versus-l remains open
  * artifacts: `analysis/pageimg/z_r03.png`, `analysis/pageimg/q_b8.png`
* **EXP-241-INDEX** [negative] Can a doublet be addressed on the page masters, i.e. does the PDF index map to the community page labels?
  * method: map the 86 doublets back to (page, transcribed line, column) from the corpus markdown; render candidate PDF pages with PyMuPDF at 110-400 dpi and compare their content with what the label claims; count text bands as a fallback index
  * result: the doublet addressing works fine inside the transcription (149 in the raw markdown over 15 570 runes, 18 of them on the 57.jpg section), but the page identity does not: PDF 67 is confirmed as community 66.jpg, while PDF 58 is a short-line page with a decorative initial and PDF 34 is a plain 12-line rune page with no numeral grid. Band counting collapses a dense rune page into a single band at 200 dpi, so it cannot serve as an index
  * artifacts: `analysis/lane_241.json`, `analysis/pageimg/p058_top.png`
* **EXP-242-GLYPH** [negative] Can the printed glyphs be counted automatically on the masters, so the +360-rune prediction of K-OPEN-14 can be tested?
  * method: render the three code pages at 200 dpi with PyMuPDF, threshold at 140, label connected components with scipy.ndimage, filter by area and height, then optionally merge parts of one glyph; calibrate against the known cell counts 80 / 104 / 72 cells at two printed glyphs per cell
  * result: raw component counts 234 / 214 / 243 against truths 160 / 208 / 144; after the merge pass 152 / 158 / 133, with printed rows coming back at 11-14 glyphs where 16 are printed because digit and rune are merged across the cell boundary. Three variants of the pipeline bracket the truth from -24 % to +46 %, so none of them is a counter
  * artifacts: `analysis/lane_242_243.json`, `analysis/lane_242_glyph_count.py`
* **EXP-243-SOURCES** [pass] Do independent transcriptions of the unsolved pages agree about where the doublets are?
  * method: extract the rune stream from three in-tree sources, measure the doublet rate against a shuffle null, align the streams with difflib and compare the doublet masks position by position inside the matched blocks
  * result: canon and relikd are identical (13 136 runes, 89 doublets, 0.678 %); scream has 15 934 runes and in the 13 118 aligned pairs it agrees on all 89 doublets with no doublet of its own; Jaccard 1.000 against both, zero discordant positions, against a shuffle null of 3.437 +- 0.162 % (z = -17.1). The alignment cannot show independence from the printing, because a merge committed before digitisation would be shared
  * artifacts: `analysis/lane_242_243.json`, `analysis/lane_243_crosstext.py`
* **EXP-243B-CLEARTEXT** [pass] On the only page of the corpus that is direct English, does the transcription keep the double letters the plaintext has?
  * method: transliterate corpus segment 56 with the Gematria map and compare its doublet positions with the double letters of the plaintext the segment spells out
  * result: the page reads PARABLE LICE THE INSTAR TUNNELNG TO THE SURFACE WE MUST SHED OUR OWN CIRCUMFERENCES FIND THE DIUINITY WITHIN AND EMERGE, 95 runes. Its one doublet sits at index 21 and is the NN of TUNNEL, which is the page's only adjacent equal letter. A faithful transcription predicts 1; a merge at the 0.81 rate the deficit itself implies predicts 0.19, so the observation favours faithful transcription 5.3 : 1
  * artifacts: `analysis/lane_242_243.json`, `analysis/lane_243c_cleartext.py`
* **EXP-244-FINGERPRINT** [negative] Can the page index be built from line geometry alone, without the community images?
  * method: detect printed line bands on each master (row projection, relative ink floor, split of merged bands by height), measure each line's horizontal ink extent, and fit the vector against every corpus segment's rune-per-line vector under one scale factor
  * result: no: the prose pages are justified to a fixed measure, so every full line measures 665-695 px and the vectors differ only in their last entry. 12-line pages are then indistinguishable (residuals cluster at 0.023-0.033 for several segments). The route was abandoned for the image match of EXP-245-INDEX; the diagnostic is kept because the band detector it produced does work (12 bands of height ~70 on PDF 34/57) and is what the structural anchors of K-EXT-13 use
  * artifacts: `analysis/lane_244_pageindex.py`, `analysis/lane_245c_structure.py`
* **EXP-245-INDEX** [pass] Which PDF page is which community page label?
  * method: download the 75 page images of scream314/cicada3301 assets/2014/liber-primus-complete, render the same 75 pages from the project PDF at 110 dpi, normalise both to a 48x48 zero-mean unit-variance signature, solve the assignment with scipy's Hungarian method, then check the contested pages against band-height signatures
  * result: 68 of 75 assignments are the identity, with similarity 0.89-0.995 and a positive margin over the runner-up that exceeds 0.12 for every page outside the front matter; the seven deviations are PDF 2-9 (front matter) and form a permutation of that block. Structure confirms the identity on two anchors: PDF 58 = 57.jpg and PDF 67 = 66.jpg
  * artifacts: `analysis/lane_245_pageindex.json`, `analysis/lane_245_pageindex.py`
* **EXP-246-LINES** [negative] With the page index settled, can the transcription be audited against the masters line by line, and does the corpus's '%' segmentation correspond to printed pages?
  * method: band counting on the row-ink profile with a relative floor, merged bands split by height (lane_246), then peak counting with the minimum distance taken from the profile's own autocorrelation (lane_246b), both at 150 dpi, compared with the runes-per-line vector of every corpus segment
  * result: neither detector calibrates. The band detector returns a single band for the dense pages (PDF 6-14 hold 12 transcribed lines each), while the pages with wide leading separate cleanly (PDF 45-49 give exactly 12 bands of equal height, and 7 of 57 slots reproduce their line count on page i+1). The peak detector overshoots instead: 19-23 peaks for a 12-line page because each glyph carries its own ink structure, 1 087 printed lines against 604 transcribed. So the audit of the '%' slots against printed pages is not decidable with this instrument, and the apparent drift of the segments after slot 48…
  * artifacts: `analysis/lane_246_linecheck.py`, `analysis/lane_246b_peaks.py`
* **EXP-247-GLYPH300** [negative] Does the glyph counter calibrate at the archive's native 300 dpi, where EXP-242-GLYPH failed on 200 dpi renders?
  * method: connected components on the published page images 2400x3600 for labels 66/67/68, swept over thresholds 120-180, minimum areas 60-200 and minimum heights 30-50 against the known 160 / 208 / 144 printed glyphs of the code table; then a segmentation-free estimate from the letter pitch measured by autocorrelation of the column-ink profile
  * result: no. The component count is insensitive to the sweep and lands at 216 / 190 / 225, i.e. +35 %, -9 %, +56 % against the truth, so the errors do not even share a sign. The pitch estimator is worse: its autocorrelation peak carries only 0.15 of the energy and gives pitch 103-163 px, which converts the transcribed lines of five pages into 0.36-0.57 of their rune count. Neither is a counter
  * artifacts: `analysis/lane_247_counter.py`, `analysis/lane_247_pitch.py`
* **EXP-248-MARKERS** [inconclusive] Can the printed word markers be counted, to fix the word boundaries of every printed line (K-OPEN-13) and to check that the corpus's '-' markers are the printed ones (K-COR-25)?
  * method: a printed marker is a small dot of about 9x10 px and 90 px of ink at 300 dpi, measured directly on 45.jpg line 1; count exactly blobs of that signature per printed line on labels 44-51 and compare with the '-' count of the corresponding transcribed lines
  * result: inconclusive and biased high: 577 printed markers against 359 transcribed over eight pages, ratio 1.61, with single lines reporting 19-26 markers where the transcription records 4-6. Detached strokes of the runes fall inside the same size window, so the counter needs the glyph templates it was meant to replace. The calibration datum is kept: the marker is a dot, not a dash, and its signature is 9x10 px at 300 dpi
  * artifacts: `analysis/lane_248_markers.py`, `analysis/pageimg/native_45_L1.png`
* **EXP-249-PRINTDOUBLETS** [pass] Do the printed pages carry adjacent identical runes at the rate the transcription says, or at the random 3.45 %?
  * method: connected components per printed line on labels 45-50 at the archive's 300 dpi, normalised 32x24 bitmap correlation for every neighbouring pair with a baseline check and a letter-sized gap, plus the same correlation on all non-adjacent pairs as the sensitivity control
  * result: adjacent pairs above 0.95 similarity: 1, 1, 4, 1, 2, 1 over the six pages = 10 in 1 236 runes = 0.81 %, where a random stream gives 3.45 % and the transcription of the same pages records 4 doublets = 0.32 %. The control finds 73-108 same-rune non-adjacent pairs per page (3.4 % of pairs), so the detector is sensitive. The merge branch of K-OPEN-14 is dead; the printed text is the thing that avoids repeats
  * artifacts: `analysis/lane_249b_pairs_null.py`, `analysis/lane_249c_control.py`
* **EXP-250-GLYPHREAD** [negative] Can a page be read glyph by glyph from the masters, without OCR and without the transcription?
  * method: greedy clustering of every glyph component on label 45.jpg by normalised bitmap correlation (threshold 0.90), a montage of the resulting medoids, and a reading of the page as a sequence of cluster ids
  * result: the inventory itself is plausible - 27 clusters, sizes 20 down to 1, 276 components against 270 transcribed runes - but the reading is not yet a transcription: multi-stroke runes split into several components, and narrow full-height strokes (the stems of ᛁ) pass the small-width test that was meant for word markers, so the page yields 18 'markers' where the masters print 57. Both defects are in grouping, not in the correlation, which has a working sensitivity control
  * artifacts: `analysis/lane_250_glyphs.py`, `analysis/pageimg/clusters_45.png`
* **EXP-252-MARKERADJ** [inconclusive] How many adjacent identical runes do the printed pages hold once adjacency is defined by the printed markers instead of a distance threshold?
  * method: on labels 45-50 at 300 dpi: blobs of 5-26 px are the markers, components within 2 px and overlapping vertically are grouped into one glyph, words are the glyph runs between markers, and every consecutive pair inside a word is compared by normalised 40x30 bitmap correlation; the same-rune rate at distance inside the same words is the sensitivity control
  * result: 1 303 printed glyphs against 1 236 transcribed runes, 934 same-word pairs, 11 pairs above 0.95 (1.18 %) against 4 transcribed doublets (0.32 %). The control fires on 43 of 1 479 pairs at distance, i.e. 2.91 % where 3.45 % is expected, so the detector runs at 0.84 efficiency and the corrected printed rate is about 1.4 %. Inspecting the eleven: six have a clean letter gap of 3-6 px on one baseline (page 46 lines 4, 5, 7; page 47 line 12; page 50 lines 6, 7), and five are artefacts on page 50 where a component was grouped across two bands (vertical offsets 190-377 px, widths 70 px). So the print…
  * artifacts: `analysis/lane_252_marker_pairs.py`, `analysis/pageimg/hits_11_lines.png`
* **EXP-253-STALL** [pass] How do the GPU sweeps fail, and how much does a checkpointed restart recover?
  * method: compare the three running sweeps' log and checkpoint mtimes against the clock, their reported cumulative rate and nvidia-smi, then restart each from its checkpoint with setsid nohup and measure the new rate on the same slice
  * result: all three lanes froze at 22:46 while their processes kept 82-92 % CPU and nvidia-smi read 0 %: no log line and no checkpoint for 34 minutes. A checkpointed restart on the identical slice runs at 100 % GPU and 3 362 911 seeds/s where the frozen process reported 4 135/s, and the driver lane resumed exactly from its stored offsets (367 058 944 -> 367 558 656 and 1 082 886 826 -> 1 083 386 538) at 44-46 k/s. The failure is silent: a live process, a healthy-looking CPU number and a stale file. The tell is the pair (log mtime, nvidia-smi)
  * artifacts: `analysis/gl_vdelete_hi.log`, `analysis/gl_vdelete_hi.json`
* **EXP-AUDIT-1** [pass] Do the claims the ledger still carries as unverified survive being recomputed from the files we actually hold?
  * method: recompute 11 corpus-level claims from the transcription, both transcriptions and the code-table source; four segmentation variants for the token census; Miller-Rabin against trial division on the instrument
  * result: 8 verified outright. Three needed action: the doublet count (89 quoted, 86 measured -- the Y-deletion artefact), the token census (2 945 tokens at mean 4.460 does not reproduce under any of the four segmentations; rule A gives 2 777 at 4.665), and the code table, where the discrepancy was in my own parser, not the claim (the second-symbol class is 0-9 A-Z a-x, so rows containing x were rejected). Miller-Rabin agreed with trial division on all 199 998 values tested
  * artifacts: `analysis/audit_unverified.py`
* **EXP-AUDIT-2** [pass] Do the corpus-comparison and word-level claims survive recomputation?
  * method: the two transcriptions compared as rune streams with the relikd chunks ordered numerically; the doublet deficit recomputed per word-length bucket and tested for homogeneity against the pooled share (not against 1/29, which only re-states the deficit); repeated whole words against a within-word shuffle null
  * result: the transcriptions are identical rune for rune, so the '+232 tail' of the map is gone (delta +0). The deficit is uniform: per-bucket rates 0.24-0.89 % and a homogeneity chi-square of 4.4 on 10 df -- the first pass of this test used 1/29 as the reference and produced 235.5 on 10 df, which measured the deficit it was supposed to hold constant, not heterogeneity. Repeated words 260/175/20/0 against null means 267.9/184.3/17.0/0.5, so the null reading holds
  * artifacts: `analysis/audit_pass2.py`
* **EXP-AUDIT-3** [pass] Does the book-length scorer calibrate as claimed, and can the word-validity claim be rechecked at all?
  * method: score_norm on KJV transliterated into runes; on forty random rune streams of the same length; on the ciphertext of the solved pages; and a glob for the lexicon K-STAT-10 names
  * result: calibration holds: KJV in runes -4.018, random streams -7.497 +- 0.063 (max -7.367). But the ciphertext of page 05 scores -4.979, above the -4.24 readable bar, because a shift/atbash page keeps the letter structure the quadgram model reads -- so the bar alone is not a decryption test. And no word lexicon exists anywhere in the tree, so K-STAT-10 cannot be rechecked
  * artifacts: `analysis/calibrate_scorer.py`

