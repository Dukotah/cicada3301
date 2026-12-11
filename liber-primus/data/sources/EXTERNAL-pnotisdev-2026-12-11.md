# External state of the art — extracted, with sources and dates

Fetched 2026-12-11 from a public repository that runs a much larger campaign on the same
question. Stored here because our map must not re-derive what is already gated elsewhere,
and because every claim below is quoted rather than paraphrased.

## Source

* Repository: `https://github.com/pnotisdev/cicada3301`
* `STATUS.md` (94 490 bytes) — self-described as *generated from `docs/registry.toml` by
  `scripts/build_overview.py`, updated 2026-10-21*. Its own summary line: **"Nothing in LP2
  is solved."**
* `work/doublet_audit.py` and its result `work/tmp/phase4/doublet_audit.json`
* `work/proposals/survivor_doublets/README.md`
* `work/ocr.py` — rune OCR of the original page masters (`work/orig/NN.jpg`)
* `work/kscreen/` — Rust keystream screen with a CUDA port

Their corpus statement matches ours exactly: *"LP2 (sections 0.7-0.15, 12,956 runes)"*.

## What they say about the anti-repeat property

> "The anti-repeat rule suppresses 81% of would-be repeats; the 86 that survive should
> distribute over words in a model-specific way"
> — `work/proposals/survivor_doublets/README.md`

> "(anti-repeat rule); boundary-blind; the surviving in-word doublets are consistent with the
> coin model (G 3.0 against 9.4 for uniform; informational, one synthetic control)"

> "with the 81% skip rule the same statistic falls to z 1.2"
> — on the H2 tableau/transition-table statistic, i.e. the skip rule *destroys* that test's
> power

> "with a skip-on-repeat cipher even the right key gives two valid readings whenever
> k[j+1] - k[j] = c[i] - c[i-1], at 6-7% of positions on English; a greedy reader without
> language checks loses sync after 21-125"
> — attributed there to a community member, 2026-10-21. This is the same desynchronisation
> our K-EX-18 derives, with an explicit ambiguity count.

Their `kscreen` engine is described as screening "IoC under both anti-repeat models".

## What they say is closed

Their at-a-glance table: 56 excluded, 33 partly excluded, 3 untestable at LP2's effect size,
8 open, 3 "explained puzzle furniture", 23 "observed in LP2",
**0 candidates survived whole-section verification**. Their decision rule: IoC 1.40 on a
300-rune window, planted keys 1.6-2.06, random keys top out near 1.37 at 10^10 decodes, and a
hit counts only after whole-section verification with positive *and* null controls.

Excluded families include, with best-screen-vs-null numbers: ciphertext feedback
`c_i = a*c_(i-1) + p_i + k` (1.415 vs 1.320), per-rune periodic sign templates of period 2-5
(1.400 vs 1.318), word-level key-sign rules (1.388 vs 1.370), key running backward (1.387 vs
1.335), library × 28 key multipliers (1.381 vs 1.318), decimated library and π/e/φ/√2
(1.375 vs 1.355), LP2's own word-length and word-sum streams (1.374 vs 1.379), hash streams
of the 12 944 words of the solved text (1.371 vs 1.364).

## What they list as left to do

| item | cost they give |
|---|---|
| Unkeyed insertions (one extra rune per word consuming no key value) and extra key advance at separators / line / page breaks | 285-400 CPU-hours for the full scan |
| Pointer-direction sign mechanism, 18 conventions | 247 h for all 18 |
| Remaining layer2 slices (20 streams × 30 keywords, period 2-14) | ~3 h |
| H1: library × keyword (L ≤ 20) with a drift-tracking decoder | first slice complete and gated |
| H2: tableau / transition-table ciphers with a statistic invariant to the table | blocked: z falls 34-42 → 1.2 under the skip rule |
| OEIS 40-51-term sequences, pages, headings | not costed |
| Texts not yet downloaded as key sources: **Liber AL, the Rune Poem, RAND's Million Digits** | not costed |
| Relabelling by a keyword-mixed outer alphabet (σ) | built and controlled; the affine part is covered by the multipliers row |

## Their doublet audit, and what it does not settle

`work/doublet_audit.py` is the right design: compare the bitmap correlation of adjacent
glyphs on the page masters, calibrate on lines whose glyph count matches the transcription,
and then count image doublets everywhere.

Its result file, `work/tmp/phase4/doublet_audit.json`:

* canon doublets on their unsolved pages: **82** (ours: 86 over 55 pages — different page
  range and transcription, same order of magnitude)
* bitmap similarity of the 74 matched canon doublets: min **0.844**, median 0.994, max 1.000
* highest similarity among matched *non*-doublet pairs: **0.953**
* threshold the code falls back to: **0.860**
* image doublets reported: **372**

The separation is **not clean** — the lowest real doublet (0.844) sits below the highest
non-doublet (0.953) — so the threshold branch that fires is the fallback
`percentile(doublet sims, 1)`, and 372 doublets counted at that threshold include runes that
merely look alike. 372 is an upper bound, not a count, and as published it does not answer
the merge question.

The file carries a cleaner signal that was not tabulated. `extra_lines` lists every aligned
line whose glyph count disagrees with the transcription:

* 57 such lines; in **47** the image has **fewer** glyphs than the canon, in **10** it has
  **more**, and the largest gap is 2 glyphs.
* A transcriber who merged a doubled rune makes the image have **more** glyphs — the minority
  direction. And in all 10 of those lines the highest adjacent-glyph similarity is
  ≤ 0.932 (values: 0.617-0.932), whereas a genuine doubled rune reads 0.98-1.00 in this very
  file. So the minority direction shows no doublet signature at all.

Consequence: the "the transcription merged doubled runes" reading gets no support from the
one independent image-based test that exists, from either its direction or its similarity
signature. It is not refuted outright, because OCR under-segmentation confounds the majority
direction, but the cipher-side reading is the only one left standing — which is what
K-OPEN-14 records.

## What our map closes for them, in return

Two of their open items are already closed here, by mechanism rather than by search:

* **"Texts not yet downloaded as key sources: Liber AL, the Rune Poem, RAND's Million
  Digits."** The first two are human-language text, and K-EX-12 excludes any additive
  keystream whose monogram is that of human language at ≥ 23σ (KJV keytext +32σ, Mabinogion
  +34σ, book register +23σ) — the corpus monogram is 0.99984 ± 0.00057 against a predicted
  1.0130 at the weakest. So no additional prose keytext, however obscure, can be the answer,
  and downloading it is wasted effort. RAND's Million Digits is *not* covered: it is a
  uniform pad, i.e. K-EX-01 territory, unreachable from the ciphertext alone.
* **Their H2 is blocked by the skip rule (z 34-42 → 1.2).** That is general, not specific to
  the tableau family: it is ours as K-EX-19, and it means the negatives of every
  pointwise-alignment screen on both sides are statements about model power, not about the
  key space.

Conversely, the item that neither side has done and that the census now demands is the
*skip-aware* decoder: a search over (ciphertext position, key position) where a collision
consumes an extra key symbol. Ours is recorded as K-OPEN-10 (upstream C11), theirs as the
"unkeyed insertions" row at 285-400 CPU-hours. Their engine's two anti-repeat models are the
state of the art for the *forward* direction; nobody has the alignment search at scale.
