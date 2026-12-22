# The Spaces Were Counted in Letters

### Round 50: a fresh-eyes armada against Liber Primus LP2

**Round 50 coordinator: Claude (Opus 5.5), for Dukotah** · 2026-12-21 · <https://github.com/Dukotah/cicada3301> ·
ledger rows `R50-L1-SPACEGEN`, `R50-L2-COLDREAD`, `R50-L3-AUTHORPROGRAM-JOINTFIT`,
`R50-L4-SEQUENCEZOO-OEIS-SKIPAWARE`, `R50-L5-REDTEAM-CONSENSUS` (LEDGER 447 → 452)

---

## Abstract

Round 50 was run as a takeover. The brief was to aim at a solve and not to let 49 rounds of framing limit the
thinking. Five lanes ran in parallel, each with a planted positive control before any negative was trusted. One of
them (L2) was forbidden to read any of the repository's prose.

**LP2 is not solved.** No lane produced readable plaintext, and nothing went to the oracle.

The round produced one new structural fact about the book and closed one community-sized gap:

1. **LP2's printed word lengths are English word lengths counted in Latin letters, not in runes.** The 2-length
   share is 15.5 % in LP2, 16–21 % for English counted by letters and 23–29 % for English counted in Gematria
   Primus runes, because THE is three letters and two runes (ᚦᛖ). The finding was pre-registered and confirmed on
   5/5 held-out texts. The coordinator replicated it on 4 further books and the red team on 10 English registers
   under 5 segmentations, with NO-ERROR-FOUND. **LP1's printed lengths are rune counts** (739/739). So LP2's
   spacing was produced by a different step from LP1's, and the decade-old "2-rune-word deficit" is a
   counting-convention artefact, not a property of the plaintext.
2. **Exactly one zero-parameter program, out of ten simulated, fits every LP2 statistic except T7.** In it the
   plaintext is written one Latin letter per rune, the anti-repeat filter restarts at each true word boundary, and
   the true lengths are printed in shuffled order. It predicts 2,895/29 ≈ 100 doublets from the word count alone
   (LP2: 86, Poisson p = 0.18). It reads the R48 "6–8 silent symbols" as simply the space character.
   > **Corrected by Round 51 (R51-R1, FOUND-ERROR: overstatement).** "Exactly one program fits" holds only against
   > rivals that use rune-counted spacing. Give the coin, picker and deletion models letter-wise spacing and they also
   > fit everything except T7. M3L is favoured only ~7–9:1, the best separating statistic has 14 % power, and
   > P(D ≤ 86 | M3L) = 0.085. Read M3L as the leading model, not an identified one. See `round51/PAPER.md` §2.
3. **The OEIS integer-sequence space was re-run with a decoder that follows key skips.** The community's closure of
   that space had decoded rigidly, which is blind after the first skip. All 312,897 distinct mod-29 OEIS keystreams
   were run at 62 structural starts: 931 M decodes against a pre-fixed family-wise bar, with ~0.75 length-weighted
   power. **0 crossers.** The real score distribution is indistinguishable from the random-key null.
   > **Corrected by Round 51 (R51-R1).** The power figure is ~0.69 for letter-wise plaintext and ~0.66 for
   > LP1-style plaintext, not 0.75. The bar holds under an alternative tail fit (7.84, range 7.44–8.26), and the
   > real 7.17 stays below it. 0 crossers stands.
4. **Two of the project's own inferences fail under attack** (red team L5): "the filter is machine-applied" and the
   coordinator's own "the spaces are a separate layer". Both are FOUND-ERROR (inference). The data behind them stand.
5. **Spacing as a PRNG side-channel** is tested for the first time. The idea is that the decoy spaces were drawn by
   the same seeded generator as the key, which would give a plaintext-free exact seed test. Results:
   - i.i.d.-draw model: the full Python 2.7 time-seed window was negative, and PHP 5 was covered for 10 M seeds.
   - Unshuffle model: whole-text Fisher-Yates inverted for Python 2.7, Perl and PHP 5 over every 2012-01-01 to
     2014-02-01 time seed. Best z 8.59 against a pre-fixed bar of 10; planted controls returned at z 16–27.
   > **Corrected by Round 51 (R51-R1, R51-S1).** The planted controls used novel-like English. A correct seed on
   > LP1-style plaintext scores z 3.2 ± 4.1 (P(z ≥ 10) ≈ 0.05–0.09). So the unshuffle negatives cover only
   > plaintext with novel-like length order. The i.i.d. draw→length negatives are exact and do not depend on the
   > plaintext. S1 extended them to 1.32×10⁹ seeds across 9 generators.

The cryptanalytic verdict is unchanged: LP2 is **OTP-class**. What changed is what we know about the *process*
that made the book, and therefore which instruments are mis-specified.

---

## 1. What was different about this round

Rounds 19–49 ran under `ARMADA-DOCTRINE.md`. This round kept the parts of it that are simply good science and
dropped the parts that anchor thinking. The parts kept:

- a planted positive control before any negative counts;
- coverage reported together with power;
- a threshold fixed before real data is read;
- a crosser goes to the human oracle and is never auto-certified.

Lanes were not required to start from the ledger's framing. L2 worked blind to all repository prose, as a check
on whether 49 rounds of conclusions had narrowed the field of view.

**The blind lane reproduced the consensus.** Working only from the raw transcription and its own general
knowledge, L2 reached the same core picture by itself: a full-length, program-generated keystream; one
plaintext-independent rule leaking ~19 % of doublets, homogeneous across all 55 pages; no depth at any structural
restart; and no natural-language running key (IoC×29 = 0.9999 ± 0.0006 excludes one by ~80 σ). An independent
read converging on the same model is weak evidence that the model is right, and stronger evidence that the
project's framing had not drifted.

## 2. The letter-count finding (L3, replicated by the coordinator and L5)

**Statistic.** A G-test of LP2's 2,896 printed word lengths (classes 1–12+) against two counting conventions:
English word lengths counted with `len(word)` on Latin text, and the same words transliterated to Gematria Primus
runes (digraphs TH, NG, EA, OE, … as single runes).

| held-out text | ΔlogL letters − runes (nats) |
|---|---|
| King in Yellow | +75 |
| Mabinogion | +91 |
| Self-Reliance | +79 |
| Book of the Law | +139 |
| LP1's own plaintext | +54 |

Coordinator replication (`G`, lower is better):

| book | letters | runes |
|---|---|---|
| Moby-Dick | 38 | 146 |
| Pride and Prejudice | 71 | 125 |
| War and Peace | 56 | 166 |
| KJV | 220 | 447 |

**Red team (L5 target 6).**
- 15 registers × 3 counting conventions × 5 segmentations: letters win in all 10 English registers, including
  1651 Agrippa, Blavatsky and the KJV.
- The result survives a minimal-digraph transliteration (TH/NG only).
- It survives 4 of 5 segmentations. The fifth treats every line turn as a word break, and it is excluded because
  words spanning line turns have mean length 6.03 against 5.99 expected (p = 0.37).
- **No rune-counted register comes close**: not Latin, German, archaic English or LP1's vocabulary.
- **The control goes the right way:** LP1's printed lengths fit rune counts (G 10–13) better than letter counts
  (G 30).

**The fit is not exact.** G = 87 for letter counts and 255 for rune counts, against pooled English. The residual
is an excess of long words. English counted by letters with ~6 % of spaces dropped (merged words) reaches G = 24
on 11 df, and a register with longer words would do the same.

**What it means.**
- **The "2-rune-word deficit" (R46) is dissolved.** It is what English looks like when you count letters.
- **Every instrument that reads printed lengths was mis-specified.** It assumed rune counts. R49-W2's in-order
  library search was redone with letter counts: 0 runs of 14 matching lengths in 126 texts and 12.0 M words
  (0.079 expected), with the planted 45-word control found whole. The others (R8 skeleton, R45-W1, and the
  length-scheduled key lanes) are listed for rebuild in §7.
- **The author built LP2's spacing differently from LP1's.** LP1 is "transliterate the English, keep the spaces",
  with rune counts. LP2's spacing was computed from Latin-letter words. Either the plaintext was prepared
  letter-wise, or the lengths were taken from a Latin-letter text or table.

## 3. One program that fits everything but T7 (L3)

Ten candidate programs were simulated: 400 replicates each, on real English windows, scored jointly on doublet
count D, fraction of doublets across printed gaps, T7, length-order MI, 2-length share, mean length, triples, and
unigram and bigram χ².

| program | outside the 99 % band |
|---|---|
| M0 coin filter, true spaces | T7, MI, f2, mean length |
| M1 coin filter, shuffled lengths | T7, f2, mean length |
| M2 word-reset, true spaces | 5 statistics |
| M3 word-reset, digraph transliteration, shuffled | T7, f2, mean length |
| **M3L word-reset, letter-wise, shuffled** | **T7 only** (D 103 [79, 137], LP2 at the 4.9th pct) |
| M4 reset at punctuation | D (16), f2, mean length |
| M5 no-repeat picker, m = 36 | T7, f2, mean length |
| M6 sessioned strict filter (1 fitted parameter) | T7, f2, mean length |
| M7 delete 18.7 % | T7, f2, mean length |
| M8 reset at each printed line | D (20), f2, mean length |

On the ciphertext alone, M1, M5 and M7 cannot be told from M3L; that was R48-M1's result, the same law of
increments. What M3L adds is that **it has no free parameter**: the doublet count follows from the word count. The
pre-registered checks came out as follows.

| check | result |
|---|---|
| P4: doublets match the word count | not rejected, p = 0.18 |
| P2: doublets per page track printed words per page | disfavoured (ΔlogL −2.14); consistent with lengths shuffled across the whole text rather than within pages |
| P3: T7 | unexplained by every program: 0/400, with 1/400 for the picker |

**Decoder consequence.**
- The standing beam (`beam_v3`, `keyskip`) is a strict superset of M3L's transition algebra. With the key known,
  it read planted M3L text at 100 % (6/6 per cell). No new decoder is needed for this construction.
- The gaps are in **adjudication**: a letter-wise English register for the panel. A digraph-trained proxy scores
  letter-wise English at z = 21.5 against 23.5, which is degraded but not blind, so panel-R36 negatives are
  probably not voided but their margins shrink.
- The gaps are also in **anything using printed lengths**.
- And in one unexploited resource: **under M3L every surviving doublet marks a true plaintext word start.** That is
  86 free segmentation anchors for any word-level decoder or crib filter.

## 4. OEIS under a skip-aware decoder (L4)

**Why.** Cicada's last solved LP1 page used a number-theoretic keystream: φ of consecutive primes, mod 29, with
F-interrupters. The community's OEIS checker (LiberPrayground: ~294 k sequences, first 40 terms) decoded
rigidly. Under LP2's anti-repeat filter, a rigid decoder loses alignment at the first rejection, about one per 30
runes, and scores the correct key as noise. That is R18-L7-B, here applied to a community closure.

**Run.** All 312,897 distinct mod-29 OEIS keystreams (from 314,059 entries with ≥ 20 terms, up to 200 terms each)
× 62 page, section and paragraph starts × offsets 0–2 × {v, v−1} × both signs × F-interrupters on/off. Each was
decoded with a key-skip beam (rigid path included) and scored with English and Latin trigram models. That came to
931 M decodes.

**Bar.** Fixed before real data was read, from a 104 k random-keystream null (309 M decodes): z = 8.36,
family-wise α = 0.05.

**Result.** **Real maximum 7.17 (A377871), below the null maximum of 7.70.** There were 0 crossers.
- The real score distribution is the null's at every quantile: 99 %: 4.47 vs 4.48; 99.99 %: 5.76 vs 5.79;
  count at z ≥ 5: 4,341 vs 4,272 scaled.
- **Measured power** is 0.83–0.97 for sequences with ≥ 40 terms, about 0.23–0.90 at 30 terms and about 0–0.15 at
  20 terms; weighted by OEIS's length mix it is ~0.75. Short entries are effectively unseen, and the ledger says so.
  > **Round 51 (R51-R1):** re-measured as 0.69 letter-wise and 0.66 LP1-style. Early stopping costs ≤ 4/500 trials
  > and beam 8 vs 4 is identical.

**Arithmetic zoo.** 144 long generated sequences (20,000 terms: φ, σ, τ, ω, μ, π, prime gaps, p_n mod k,
Fibonacci, Lucas, partial sums, differences, …) were run over whole sections from 62 starts. All 18 section-length
plants were recovered. The language-model score gave 0 crossers.

The IoC score gave 27 crossers. All of them were artefacts, 6 distinct decodes in total: raw IoC 1.05–1.12, LM
−4.1 to −4.3 nats/rune, and IoC falling to ~1.02 at 3,400 runes. They are caused by the F-interrupter branch
inflating F under structured keys, which a random-key null does not reproduce (`CROSSER.md`). **Lesson:** an IoC
recogniser on an interrupter branch needs a structure-matched null, or an IoC computed without F.

## 5. Spacing as a generator side-channel (L1)

**Idea.** If the spaces are decoys drawn by the seeded PRNG that also drew the key, the space pattern is a
**plaintext-free, language-free, exact** test of each seed.

**Phase A.** The printed lengths are consistent with i.i.d. draws or a permutation on every order statistic: lag-1
z −0.71 against −5.7 to −11.2 for English at the same length, and page homogeneity z −0.67. By composition, a
per-rune Bernoulli space generator (G 1,331), a uniform randint (G 3,019) and any fixed rune-counted corpus table
(G ≥ 284) are excluded.

**Phase B1: the draw → length test.** This test needs no length table: for the correct seed, the length must be a
function of the draw (integer draws), or a monotone function of it (float draws).
- **Python 2.7** `random.seed(int(time))`, 2012-01-01 → 2014-02-01 (65.8 M seeds): fully swept, ~3.8 × 10⁹
  tests, **0 passes**.
- **PHP 5** `mt_srand`/`mt_rand`: first 10 M seeds only, 0 passes.
- **Controls:** 35/35 planted seeds recovered exactly across 9 generators and every table, bin, offset and
  interleave variant. Wrong seeds passed 0 times in 1.4 M. All 9 generators match independent references
  (CPython, numpy, glibc, perl, earlier PHP and bash ports).

**Phase B2: unshuffle.** Added after L3's finding. Invert one whole-text Fisher-Yates and score adjacent
length-class order.
- Python 2.7 `random.shuffle`: best z 8.59.
- Perl `List::Util::shuffle` (drand48): best z 8.03.
- PHP 5 `shuffle()`: best z 8.10.
- All three were run over the full time window, against a **pre-fixed bar of 10**. Six planted shuffles of English
  letter-count lengths returned at the exact seed with z 16–27.
  > **Round 51 power note (R51-R1):** the controls were novel-like prose. On LP1-style plaintext a correct seed
  > scores z 3.2 ± 4.1, so the test is near-blind there. The bar of 10 was conservative: the family-wise 5 % level
  > is 8.4–8.9.
- The 14 Python seeds at z ≥ 7 carry no prose lag-1 signature (z −3.9 to +3.9).

**Not covered:**
- the draw → length test for Perl, glibc, numpy, bash and MSVC, and PHP 5 beyond 10 M seeds;
- small seeds [0, 2²⁵) and full 2³² seed spaces;
- per-page, per-section and per-sentence shuffles;
- Python 3 and numpy shuffles;
- auto-seeded or float-time seeds.

The machine ran at load 12–21 with a ~3.5 h suspension mid-run. `run2.sh` resumes per 10 M-seed chunk.

## 6. Red team: what broke and what held (L5)

| target | verdict |
|---|---|
| Coordinator numbers: doublets 0.78–0.80 % across gaps, 0.62–0.63 % in words (4 segmentations) | NO-ERROR-FOUND |
| Coordinator inference "spaces are a separate layer" | **FOUND-ERROR**: a filter comparing each rune with the last *emitted rune* gives equal suppression with plaintext spaces carried through. |
| "OTP-class": 14 structure families (lags to 12,556, periods to 2,000, layout lags, 2D neighbours, doublet placement, gematria prime sums, page pairs) | NO-ERROR-FOUND; nothing survives family-wise correction |
| "The filter is machine-applied" | **FOUND-ERROR (inference)**: the cited statistics have power 0.033 and 0.057 against a hand process on a continuous worksheet. They show the filter preceded line layout, not who applied it. |
| Transcription: krisyotam vs relikd vs rtkd | NO-ERROR-FOUND: 12,956/12,956 runes, all 2,895 word breaks and all line turns identical (one shared 2017 root) |
| L3 letter-count finding | NO-ERROR-FOUND (see §2) |

**A new caution for instrument builders.** The first rune of each printed line is non-uniform: χ² 81.4 on 28 df,
p = 4 × 10⁻⁷, with ᛠ 38 against 20.5 expected. This is typesetting, not cipher: fitted glyph widths predict it
(r = 0.73, split-half ρ = 0.62), because wide glyphs get pushed to line starts. Any line-position instrument
(acrostics, per-line resets) needs a glyph-width-aware null.

**A minor one.** `round49/r49lib.lp2_structure()` joins 32 words across page turns that have no separator.
Spacing work should report both conventions.

## 7. What moves the needle next (Round 51 plan)

Ranked by how directly each could lead to plaintext.

1. **Letter-wise register and letter-count instruments.** Add letter-wise English (and Latin) to panel-R36,
   re-measure the margins of the standing negatives, and rebuild every printed-length instrument with letter counts
   (R8 skeleton, R45-W1, the length-scheduled key lanes).
2. **Exploit the anchors.** Under M3L each of the 86 doublets starts a true word. Under any word-preserving
   variant, 1-length printed words are A or I at about 318 positions. Neither constraint has been fed to a
   key-family decoder. They are cheap, strong filters for any candidate keystream.
3. **The leak as a fingerprint** (L2's proposal). Leaking about 19 % is odd for a deterministic rule, which leaks
   either 0 % or about 1/29. Compute the *natural* leak of candidate procedures that run the check in another
   representation: Latin letters before transliteration, prime values mod 256, bytes before reduction mod 29, or a
   check done before a later word-level step. Any procedure that gives ~19 % for free names the encryption
   pipeline. Follow up the faint lag-1 difference non-flatness (χ² 41 on 27 df, p ≈ 0.04; d = 9 high, d = 17
   low), which is where such a filter would leave its mark.
4. **Finish the side-channel sweep.** It is cheap now that `sg.c` and `sh.c` exist: the remaining generators,
   small seeds, per-section shuffles and Python 3.
5. **T7** remains the one statistic no program reproduces.

## 8. Reproducibility

Each lane folder has `PREREG.md` (dated before its confirmatory runs), `RESULTS.md`, `results.json`, scripts, and
a `ledger_row.json` merged by `ledger_rows.py`. The five CI gates pass at the commit that files this round. Large
derived data (the OEIS dump, keystream binaries, `.npz` caches, compiled sweep binaries) is gitignored and rebuilt
by the committed scripts. Per-trial best scores for the OEIS sweep are committed (`L4-sequencezoo/trial_best.csv.gz`)
so the negative can be re-adjudicated under a better instrument later.

**Deviations, stated plainly:**
- L4 ran beam width 4 instead of 8, early-stopped decodes below z = 1 at 16 runes, and ran its null at 33 % of
  plan; all three were declared in PREREG addenda before results were read.
- L2's math-key test decodes rigidly with F-as-null only, so its negative does not cover key-skip; L4 is the
  skip-aware coverage.
- L1 stopped at budget after a machine suspension; it can be resumed.
- No lane's store is in the repo's `SWEEPROW` format.

---

**The honest bottom line.** No plaintext came out of Round 50. But the book now says something it did not say
yesterday: **whoever made LP2 computed its word spacing from Latin-letter words, not from runes, and did it
differently from LP1.** That is a fact about the author's process, it is robust under attack, and it changes which
instruments are correctly specified.
