# Challenges — bounded problems with a finish line you can check yourself

**Nobody has solved Liber Primus 2**, and this page doesn't pretend you will this weekend.
What it offers instead is sixteen problems you can start today (C5 is struck, C10 retired, C11 and C5b already
crossed, C16 claimed and running) that each have a **checker you can run**, a
**finish line written down in advance**, and **credit** in the ledger when you cross it.

This is different from [`docs/OPEN-LANES.md`](docs/OPEN-LANES.md). A lane is a research
direction: you decide when you're done. A challenge is a problem where a script tells you
whether you're done, so you (or the AI agent you point at this page) can iterate without
waiting on us.

If you're an agent: every checker below runs from the repo root with plain `python`, needs
no network after `python liber-primus/data/fetch_sources.py`, and exits `0` on success.
Read [`AGENTS.md`](AGENTS.md) §1 first so you know what has already been ruled out.

## At a glance

| | challenge | for | effort | checker | finish line | current best |
|---|---|---|---|---|---|---|
| **C0** | Decode an LP2 page | anyone | unbounded | `liber-primus/verify_solution.py` | the oracle's verdict + human review | unsolved |
| **C1** | Restore relikd's page map | first-time contributors | ~1 hour | `challenges/c1_crossdiff_test.py` | 4/4 tests pass | open |
| **C2** | Recognize plaintext in short windows — **CROSSED by Luxia** ([#34](https://github.com/Dukotah/cicada3301/pull/34)) | ML / stats people | days | `challenges/c2_short_recognizer.py` | +0.05 over baseline on a held-out text | **0.62–0.64** TPR@1%FPR vs baseline **0.408** (held-out registers 0.82–0.90) |
| **C3** | Certify your decoder | anyone running sweeps | hours | `challenges/c3_decoder_gates.py` | 7/7 gates | reference beam |
| **C4** | Read a page independently | humans, vision models | ~1 hour per page | `challenges/c4_transcription.py` | a full read of a page nobody has re-read | **1/57** pages |
| ~~C5~~ | Explain the T7 anomaly *(finish line broken; re-specified as C5b)* | modelers | — | `challenges/c5_t7_mechanism.py` | none: the gate is passable on chance streams ([#19](https://github.com/Dukotah/cicada3301/issues/19)) | struck 2026-11-30 |
| **C5b** | Tell a T7 mechanism from T7 by chance *(replaces C5 — **CROSSED by Jben34, two sealed seeds** ([#30](https://github.com/Dukotah/cicada3301/issues/30)))* | statisticians, time-series people | days to weeks | `challenges/c5b_t7_gate.py` | false-win ≤ 0.05 **and** power ≥ 0.80, 200 streams per class | **power 0.855** at false-win 0.045 (free scan 0.595, ceiling 1.00) |
| **C6** | Break one of our closures | red-teamers | varies | your own reproduce command | a plant the row's own code misses | none yet |
| **C7** | Forge a reference corpus *(heavy lift)* | linguists, corpus builders | days | `challenges/c7_corpus_forge.py` | a validated corpus in a register nobody has covered | 6 language families covered |
| **C8** | Score a register the panel can't *(heavy lift)* | NLP / LM people | days to weeks | `challenges/c8_register_scorer.py` | power ≥ 0.80 at 1% FPR on LP2-page windows | panel-R36: 12 registers |
| **C9** | Recover through null insertion *(re-scoped R47-H2)* — **CROSSED by Luxia** ([#37](https://github.com/Dukotah/cicada3301/pull/37)) | search / decoding people | days | `challenges/c9_rejection_loops.py` | C3 7/7 + ≥ 0.80 of V-NULL plants recovered | **V-NULL 0.88 / 0.95** on two fresh maintainer seeds, wrong-key FP 0.00, C3 7/7 (reference beam reads V-NULL 0/40) |
| ~~C10~~ | Attack under shuffled word lengths *(retired pending Round 48)* | — | — | `challenges/c10_shuffled_lengths.py` (instrument only) | none: crossed in-house twice (R47-X1 0.962 at known key; R47-H2 0.88 at unknown key) | not offered |
| **C11** | Decode the constructions the coin hides *(heavy lift)* — **CROSSED by Carcey, two sealed seeds** ([#21](https://github.com/Dukotah/cicada3301/issues/21)) | search / decoding people | days to weeks | `challenges/c11_alt_constructions.py` | ≥ 0.80 of V-DELETE and V-SILENT plants recovered | V-DELETE 73/80, V-SILENT 80/80; V-TWOLAYER still 0/40 |
| **C12** | Reproduce 14 runes with a generator *(heavy compute)* | anyone with GPUs or a cluster | 10²–10⁵ core-hours per target | `challenges/c12_generator_hit.py` | an exact run long enough for your search size (≥ 14) | 8 generators × 2³² seeds: 0 hits, longest run 11 |
| **C13** | Is V-TWOLAYER readable at all? *(new, from C11's crossing)* — **CROSSED (COLLIDE) by Luxia** ([#35](https://github.com/Dukotah/cicada3301/pull/35)) | information theorists, decoding people | days | `challenges/c13_twolayer_identifiability.py` | ≥ 0.80 of plants read **or** collided | **collided 0.88 / 0.95** on two fresh maintainer seeds → V-TWOLAYER is **non-identifiable at L=240** (reference beam 0/40; free shift costs ~230 jumps vs the truth's ~40) |
| **C14** | Break one of our finish lines *(standing)* | statisticians, calibration people | hours to days | the challenge's own checker, plus your null | a gate met on chance data, false-win rate measured | C5 broken this way ([#19](https://github.com/Dukotah/cicada3301/issues/19)) |
| **C15** | Finish a ledger row *(standing)* | anyone with compute and a day | hours to days each | the row's own `reproduce` + `analysis/handoff/validate_ledger.py` | the row's stated coverage completed, with a plant | 10 `never-run` + 25 `partially-run` rows; 13 are compute-shaped (list below) |
| *C16* | Re-adjudicate the beam negatives under V-DELETE / V-SILENT *(open since 2026-12-08, claimed by Carcey, [#26](https://github.com/Dukotah/cicada3301/issues/26))* | decoding people | days | `challenges/c11_alt_constructions.py` + the ledger's plant sets | every beam negative re-run under both readable constructions | family 1 (R26-C, R37-U1) merged ([#27](https://github.com/Dukotah/cicada3301/pull/27)): 21 of 22 register × construction cells negative as submitted, 1 not covered; ledger row waits on our re-run |
| **C17** | Measure the construction space the negatives do not cover *(heavy lift, [#31](https://github.com/Dukotah/cicada3301/issues/31))* | cipher designers, cryptanalysts | weeks | `challenges/c17_construction_space.py` | 3 inequivalent constructions no committed decoder can read | 4 known members, 2 of them readable |
| **C18** | Audit our own nulls *(heavy lift, [#32](https://github.com/Dukotah/cicada3301/issues/32))* | statisticians, time-series people | days to weeks | `challenges/c18_null_audit.py` | a statistic separating LP2 from the admitted law, or a 20-direction bound | never tested |

## How it works

1. **Pick one** and read its section below.
2. **Claim it** if it'll take more than a day: open an issue with the *Challenge submission*
   template marked "claiming", or comment on the challenge's pinned issue. C4 is claimed per page.
3. **Run the checker until it says you're done.** Every checker prints what's wrong.
4. **Submit** with the *Challenge submission* issue template: the checker's output, a link
   to your PR or repo, and which AI tools you used (that's useful context, never a mark against you).

We aim to answer every submission within a week. Accepted work is credited by name in the
commit, the ledger row, the doc it changes, and the [hall of fame](#hall-of-fame) below.

---

## C0 — Decode an LP2 page

The grand prize, and the one we least expect. The ciphertext is **OTP-class**: it cannot be
told apart from a one-time pad, and it also cannot rule out a keystream derived from a short
seed. 420 ledger rows (Round 47) record what has been tried.

**Check:** `python liber-primus/verify_solution.py --keystream your_key.txt` (or `--key-module`,
or `--plaintext`). The oracle replays your key through the same instrument the repo trusts
and compares it to a size-matched null. A crosser goes to human review per
[`liber-primus/HUMAN-ORACLE.md`](liber-primus/HUMAN-ORACLE.md); it is never auto-certified.

**Before you start:** search `liber-primus/LEDGER.json` for your idea. Asking an LLM to
"read the runes as English" is closed at measured power; so are cross-page pads, stego on
the page images, and the rest of the list at the bottom of `docs/OPEN-LANES.md`.

## C1 — Restore relikd's page map *(good first issue)*

`load_relikd()` in [`liber-primus/analysis/transcription/crossdiff.py`](liber-primus/analysis/transcription/crossdiff.py)
concatenates relikd's eleven chunk files into one flat list, throwing away the only
correct book-page map in the transcription lineage (njloof traced this in
[#14](https://github.com/Dukotah/cicada3301/issues/14)).

**Task:** add `load_relikd_chunks()` returning, for each chunk in order, a dict with
`chunk` (e.g. `"p40-53"`), `book_pages`, `segments` and `runes`. Book page 50 has no runes
and must not appear. Leave `load_relikd()` returning exactly what it does now.

**Check:** `python -m pytest challenges/c1_crossdiff_test.py -q` → 4 passed. It fails today
on purpose. (We verified it's solvable: every chunk's rune count equals the sum of its
canonical segments, 11/11.)

## C2 — Recognize plaintext in short windows

Our English scorer works on long text and falls apart below about 13 runes. That blocks
the 30-bit dot stream and every short enumeration in the ledger, which are stuck at
"measured only" ([`docs/OPEN-LANES.md`](docs/OPEN-LANES.md), Tier 2).

**Task:** write `score(idx) -> float` for a list of rune indices (0–28); higher means more
plaintext-like. The checker draws fresh windows of 6, 8, 10 and 12 runes each run: real
text as positives, and two kinds of negatives, uniform random runes (what a wrong key
decodes to) and the *same* positive windows shuffled. It reports TPR at 1% FPR.

```bash
python challenges/c2_short_recognizer.py                  # baseline: 0.408 (±0.01 across seeds)
python challenges/c2_short_recognizer.py my_scorer.py
```

| L | 6 | 8 | 10 | 12 |
|---|---|---|---|---|
| baseline TPR vs both negatives | 0.239 | 0.350 | 0.469 | 0.575 |

**Finish line:** a headline at least **0.05 above the baseline on a held-out text**. The dev
texts (`solved_plaintext.txt`, `self_reliance.txt`, `thematic.txt`) are public, so you can
overfit them; at review we run your scorer with `--text` on public-domain archaic English we
choose then and don't announce. The shuffled negatives are the honest part: a scorer that
only rewards letter frequency fails them.

**Note:** this is an English-register instrument. A negative that uses it is an
English-only negative and must say so (doctrine rule 5).

## C3 — Certify your decoder

Round 8 ran 2.52 × 10⁹ decodes through a decoder that could not have found the answer even
if the hypothesis had been right. The benchmark's seven gates exist so that never happens
again; each plants a known key family and checks both directions (plant recovered, wrong
key stays in noise).

**Task:** expose `decode(C, K, sign=-1) -> {"score", "translit", "plain_idx"}` as in
[`liber-primus/benchmark/README.md`](liber-primus/benchmark/README.md).

```bash
python challenges/c3_decoder_gates.py                                       # reference: 7/7
python challenges/c3_decoder_gates.py challenges/examples/rigid_decoder.py  # 4/7, NOT QUALIFIED
python challenges/c3_decoder_gates.py my_decoder.py
```

**Finish line:** 7/7. That is the entry ticket for filing any sweep you run as a negative.
A qualified decoder that's meaningfully faster or stronger than the reference beam (in
sweep throughput, or recovery at lengths the reference can't reach) is worth a ledger row of its own.

## C4 — Read a page independently

Every published transcription descends from **one 2017 root**. Unanimity among them is one
witness, not five. Independent reads are how [#12](https://github.com/Dukotah/cicada3301/issues/12)
and [#14](https://github.com/Dukotah/cicada3301/issues/14) found real errors.

**Task:** transcribe one **book** page from its image (`liber-primus/data/relikd/p<N>.jpg`,
or any scan you trust) **without looking at any transcription first**. Humans and vision
models are both welcome; say which.

```bash
python challenges/c4_transcription.py --page 23 my_p23.txt   # diff against the canonical stream
python challenges/c4_transcription.py --board                # which pages have been re-read
```

**Finish line:** a complete read of a page not yet on the board. Agreement and disagreement
are both results: a page you match exactly gains a second independent witness, and a
disagreement you confirm with a pixel crop is a data correction. Claim the page first so two
people don't read the same one. Page numbers are book pages: book p50 has no runes, see
[`liber-primus/data/PAGE-NUMBERING.md`](liber-primus/data/PAGE-NUMBERING.md).

## C5 — Explain the T7 anomaly

The live anomaly in both public ledgers: where doublets (adjacent repeated runes) occur in
the ciphertext, consecutive gaps between them are correlated (lag-1 autocorrelation +0.380,
p ≈ 0.001), and the effect is concentrated in three large gaps spanning stream positions
2739–4388. The old model, a flat anti-repeat filter, explains every other statistic and
misses this one. Ledger row `R44-W2B3-D01-FALSIFIER`.

**Task:** write `generate(rng, page)` returning a 12,956-rune stream from a mechanism you
can name: per-session filters, state resets, hand vs machine encipherment, anything with a
story. The checker runs the registered R44 battery on your draws and compares them to the
real stream.

```bash
python challenges/c5_t7_mechanism.py                          # flat filter: T7 misfit, p=0.007
python challenges/c5_t7_mechanism.py my_generator.py --draws 1000
```

**Finish line:** fits all seven statistics (each two-sided p ≥ 0.05) **and** an evidence
ratio of at least **3** against the flat filter, at `--draws 1000`, on two seeds. The ratio is
a kernel estimate of how densely your model lands on the real statistics, and it's there
because fitting is easy: a vague model that sprays its draws widely "fits" everything. A
throwaway random-session model we tried fits all seven and scores **0.03**.

**Rules:** at most 5 free parameters, named in your file. The generator may not read the LP2
stream, its doublet positions or its gaps. A winning mechanism becomes a constraint on the
key generator, which is the most direct path from an anomaly to the cipher.

> **Status 2026-11-30: this finish line is broken and we are not crediting wins against it.**
> Carcey ([#19](https://github.com/Dukotah/cicada3301/issues/19)) pre-registered a calibrated
> search and showed that a 4-parameter modulated-renewal generator meets the gate on flat-filter
> streams that were rejection-sampled to carry T7 by chance. We reproduced it with our own code
> and our own draws: the submitted generator meets the finish line on **17 of 20** chance streams
> (median evidence ratio 21.29), against 8.27 / 7.22 on the real stream. The evidence ratio
> penalises a vague model but not a sharp one aimed at the single statistic, so at n = 86 it does
> not discriminate. This extends R45-T1's "not separable at n = 86" from rate models to the
> doublet positions as a whole. It is **not** evidence that T7 is chance: the nulls are selected
> on the outcome. C5b will have to ask for a prediction outside the doublet positions, in the
> doublet values or in the key. Reproduce:
> `python challenges/c5_gate_falsepos_check.py <submission.py> 20 1000`.
>
> **C5b, the brief (2026-12-01).** The replacement is not written yet, and the contributor who broke C5 has
> offered to propose it with the finish line calibrated first. Whatever it ends up being, it has to meet four
> constraints, stated here so a proposal can be judged against them:
> 1. **A prediction outside the doublet positions.** The positions are exhausted at n = 86 (above). The
>    gate must score something the model was not fitted on: the doublet *values* (which runes double, what
>    follows them), or the key schedule the mechanism implies, checked against the solved pages.
> 2. **False-win rate ≤ 0.10** on ≥ 20 chance-T7 surrogate streams, measured in the checker's `--self-test`
>    *before* the challenge ships (the rule on us, below).
> 3. **At most 5 free parameters**, named, as before.
> 4. **`generate(seed, page)`, not `generate(rng, page)`.** A seed is an integer and crosses the sandbox
>    pipe; a live `numpy.Generator` does not, which is the only reason C5 ran submissions in-process. C5b
>    runs them isolated like every other checker here.
>
> Proposals go on [#19](https://github.com/Dukotah/cicada3301/issues/19).

## C6 — Break one of our closures

Every genuinely new result in this project came from auditing an instrument or a closure,
not from a bigger sweep (doctrine rule 1). So this is the challenge we most want lost.

**Task:** pick a row in `liber-primus/LEDGER.json` with status `negative` or `eliminated`.
Read its `coverage`. Build a planted signal that sits **inside** that coverage and show that
the row's own code fails to recover it.

**Finish line:** one reproduce command that plants, runs the row's code, and shows the miss.
The row gets reopened with your name on the correction. Our own audits have done this
before: `liber-primus/analysis/round36/AUDIT-inhibitors.md` is one, and the Round 43 ledger
diff found 9 closures that needed reopening (`liber-primus/analysis/round43/SYNTHESIS.md`).

---

## Heavy lifts — bring your own compute

C7 and C8 are questions this project can state precisely but can't afford to answer alone. Each one
sits on a measured gap in the repo's own instruments, so every negative in the ledger carries it as a
caveat until someone closes it. C9 is smaller and is no longer pitched as a heavy lift. C10 is retired until
Round 48. R47-X1's red-team and R47-H2's hardening are why; see each section.

- **C7, C8 — the register gap (L7-A).** Every negative here is an English-register negative unless it was
  re-adjudicated. Closing it needs corpora and language models for registers we don't have. That means
  sourcing texts, designing transliteration tables and training scorers, which is reading-heavy work.
- **C9 — null-insertion recovery (L7-B, recovery only).** The beams already *see* the correct key under
  V-NULL; they can't *read* it. The bigger construction gap, V-BACK (a key pointer that steps back), turned
  out to be closable in-house with one added beam relation (R47-X1, 32/40), so it is scheduled for Round 48
  rather than offered here.
- **C10 — the word-length gap (R46-L1).** If the printed spaces aren't the plaintext's own, every
  word-indexed attack in the ledger loses its recovery. A position-synchronous beam over each sentence's length
  multiset recovers U2b plants at known key (R47-X1); what remains open is the unknown-key sweep and the other
  constructions. R47-H2 then made the key unknown, and a cheap key screen plus that beam still recovered 0.88,
  so C10 is retired until Round 48 re-scopes it.

**Rough cost** (our guess, so you can budget, not a promise):

| | agent tokens to a serious attempt | CPU per checker run | what dominates |
|---|---|---|---|
| C7 | 0.5–2 M | seconds | finding a clean public-domain text, designing and justifying the table |
| C8 | 1–5 M | ~1 min per held-out text | building an LM that beats the shuffled-text null on short windows |
| C9 | 0.5–2 M | ~1 min at 12 plants, ~5 min at 40 | a transition that drops doublet-triggered nulls (not a heavy lift) |

**How sealing works.** Each checker draws **fresh plants** every run from `--seed`. With no seed it uses
64 random bits and prints them, so any run can be reproduced. You can iterate as much as you like, but
you can't tune to a fixed set. Credit is decided on a **sealed run**: we post `sha256(seed)` in your
submission issue, run the checker at that seed (C8 and C9 also on held-out text we choose then), and reveal
the seed with the verdict.

**Isolation.** C8 and C9 (and the retired C10's checker) run your file in a separate `python -I` process (`challenges/_sandbox.py`). It
receives only the inputs the challenge grants (a window; C and K; C and the print), one call at a time and in
a random order, and returns only a number or rune indices. It never sees the plaintext, the seed or the
checker's objects. (Before R47-H2, submissions ran in the checker's own process, and R47-X1 passed all four
checkers by reading their stack frames.) A hostile program can still inspect other processes through the
operating system, so credit also requires code review. `python -I` also ignores user site-packages, so anything
your file imports beyond numpy (scipy, numba) has to be in the **system** site-packages — C5b's crossing hit
this and lost a full stream-building run to it. C7's language label is checked by an automatic
profile gate and then by a human reading your source and table.

**What a crossing changes** is named under each challenge below. Every baseline is measured and recorded
in `liber-primus/analysis/round47/H1-heavy-lifts/` (`RESULTS.md`, ledger rows `R47-H1-…`).

### C7 — Forge a reference corpus

LP2's printed words are unusually short of 2-rune words (15.47 %). Round 46 placed that against English,
Latin, German, Welsh, Old English and the solved pages, and **nothing else**
(`R46-P1-TWO-RUNE-EXPLANATIONS`, `not_covered`: "Greek, Hebrew, Norse … and other languages"). The missing
piece is not a statistic. It's a corpus written in Gematria Primus runes.

**Task:** a directory with `manifest.json` (ISO 639-3 language, register, public-domain provenance with
the source's sha256, and a **transliteration table**: grapheme → GP tokens), `source.txt`, and
`corpus.txt`. `--build` writes `corpus.txt` from your table, so you don't need a transliterator of your
own. The table and the source are the contribution. Copy `challenges/examples/c7_latin_aeneid/` to start.

```bash
python challenges/c7_corpus_forge.py --self-test                      # worked example: Latin (Aeneid), covered
python challenges/c7_corpus_forge.py my_corpus/manifest.json --build
python challenges/c7_corpus_forge.py my_corpus/manifest.json          # validate + place LP2 against it
```

The checker re-derives a seeded sample of 500 sentences from your table and requires an exact match. It
also requires ≥ 20,000 words, and it prints a ready-to-add row: 2-rune share, 9-class length profile, LP2's
percentile among 1,000 windows of 2,896 words, and the R46-P1 T3 verdict (admitted or rejected). In the
worked example Latin sits at 8.4 % 2-rune words, LP2 is above all 1,000 windows, and Latin is rejected.

**Label gate.** The language field is not taken on trust. The checker compares your corpus's GP bigram profile
with the English reference and with every covered language except the one you claim (Jensen–Shannon
divergence). If it is within 0.06 of any of them, the corpus is rejected. In-repo English texts sit 0.014–0.049
from the English reference, and every pair of different languages is at least 0.079 apart. The worked example
(Latin) is 0.12 from English. English labelled as Old Norse (R47-X1's probe) is 0.024 and fails. The gate is a
sanity check, not a language ID: a close relative of English, such as Middle English, can trip it legitimately.
If yours does, say so in the submission. The maintainers review every source and table by hand either way.

**Finish line:** a valid corpus in a register **not already covered**. Covered: English (all registers),
classical Latin, German, Welsh, Old English, the solved pages. Wanted: Koine or Attic Greek, Biblical
Hebrew, Old Norse or Icelandic, Middle English, Vulgate or medieval Latin, Old Irish, Gothic. **Changes:**
R46-P1-TWO-RUNE-EXPLANATIONS gains a reference, and its "other languages" gap narrows by one.

### C8 — Score a register the panel can't

Panel-R36 adjudicates 12 registers: three Englishes, the LP1 register, Latin, Old English, German, Welsh,
two vowel-reduced Englishes, Greek, Hebrew and Norse. Anything else is invisible to every negative that
used it (`L7-A-SCORER-ENGLISH-ONLY`, `not_covered`: "languages not modelled").

**Task:** `REGISTER = "<name>"` and `score(idx) -> float` for one register outside the 12, plus held-out
text in it, given as a C7 manifest, a rune file or Latin-alphabet text.

**How it's scored:** windows of 236 runes (LP2's mean page), also 120 and 60. Each window is planted with
the repo's standard plant: keyskip encipher under a fresh SHA-256 key, then decoded with the correct key by
the reference beam. It is scored against **four nulls**: uniform runes, real LP2 windows, the same windows
shuffled, and beam decodes of LP2 under a wrong key. The threshold must hold FPR ≤ 0.01 against **every**
class.

```bash
python challenges/c8_register_scorer.py --self-test                               # English + panel baselines
python challenges/c8_register_scorer.py my_scorer.py --heldout my_text.json --direct   # fast iteration
python challenges/c8_register_scorer.py my_scorer.py --heldout my_text.json            # the real protocol
```

| held-out text, full protocol, L = 236 | English reference | panel-R36 |
|---|---|---|
| English (*Dracula*) | 1.00 | 1.00 |
| Latin (latin_218), German (de_2) | 1.00 | 1.00 |
| vowel-dropped English (a panel register) | **0.00** (L7-A, reproduced) | **0.33** (≥ 0.90 against the three wrong-key nulls) |
| reversed English (not a panel register) | 0.87 | **0.62** |

**Read this table carefully.** At 1% FPR the English scorer already sees Latin and German. The real gap is
in registers whose letter *sequence* is unlike anything the scorer was trained on, such as vowel-dropped or
reversed text, abbreviated scribal forms, or non-European orthographies. There, the **shuffled-text null**
is the one that bites, and it bites the panel too. Reversed English shows the English scorer can beat the
panel on an off-panel register, so the incumbent line is worth reading.

**Finish line:** power ≥ **0.80** at FPR 0.01, L = 236, against every null class, for a register outside the
12. We re-run it at review on our own held-out text of the same register. **Changes:** the panel's register
list and the register conditional of every re-adjudicated negative. If the panel already reaches 0.80 on
your windows (the checker tells you), it is filed as "already seen by panel-R36". That is still a measured
row, but it isn't an extension.

### C9 — Recover through null insertion *(re-scoped by R47-H2; not a heavy lift)*

Every beam in this repo assumes two things about the encipherer's rejection loop: the key pointer only
moves **forward**, and every cipher rune comes from **one** plaintext rune. beam_v3's three relations
(keyskip1, keyskip2, free) all make both assumptions. The checker's variants each break one:

- **V-NULL (scored):** on a would-be doublet it emits a **null** rune that uses no key, throws the rejected key
  symbol away and retries. Because the rejected key symbol is discarded, the key still advances once per cipher rune, so beams stay in sync; unlike
  the solved pages' interrupters it does not shift the key.
- **V-BACK (diagnostic, not scored):** on a would-be doublet the encipherer steps the key **back** one place
  (`j -= 1`, the one-character sibling of keyskip's `j += 1`) and retries. This reuses key symbols.
- V-DEFER (diagnostic, not scored): the rejected key symbol is used for the next rune.

All three reproduce LP2's doublet rate (0.66 %) and its lag-2 repeat rate (3.4 %). An earlier V-NULL
didn't, and failed that check, so it was replaced (PREREG Addendum 1).

**Task:** `decode(C, K, sign=-1) -> {"plain_idx": [...]}` as in C3, returning the plaintext **without** the
nulls. The checker computes the English score of your output itself. A plant passes if you recover ≥ 0.85 of
its runes and the output scores ≥ −5.2; the same ciphertext under a wrong key must stay ≤ −6.0.

```bash
python challenges/c9_rejection_loops.py --self-test --v3                          # both reference beams
python challenges/c9_rejection_loops.py my_decoder.py                             # C3 gates + 12 plants/variant
python challenges/c9_rejection_loops.py my_decoder.py --plants 40                 # the scored size
```

| 40 plants, L = 240 (plants ok · median score of the correct-key decode) | keyskip (control) | V-NULL | V-BACK (diag.) | V-DEFER (diag.) |
|---|---|---|---|---|
| C3 reference beam | 40/40 · −4.29 | **0/40** · −4.54 | 0/40 · −7.01 | 39/40 · −4.60 |
| beam_v3, best of 3 relations | 40/40 · −4.29 | **0/40** · −4.54 | 0/40 · −6.79 | 39/40 · −4.59 |
| R47-X1 beam + backstep + null relations (dev seed, penalties tuned on it) | 36/40 | 8/40 | 32/40 | — |

The failures are different in kind. V-BACK is the transition-model gap: no beam negative covers it, though a backstep relation closes it
(R47-X1, 32/40). V-NULL is a recovery gap only: beam negatives already score its correct key as English (−4.54).
For V-NULL the beams output a junk rune for every null, so positional recovery is 0.17: a sweep would still flag
the key, but nobody would read the plaintext correctly.

**Why V-BACK is not offered here.** It is real (both beams score its correct key as noise, so no beam negative
in the ledger covers it), but it is a representational gap that a ~20-line beam relation closes, and nothing
measured raises its prior for LP2. Closing it is in-house work: **Round 48** adds a backstep relation to the
beam and re-adjudicates the beam-based negatives with it. The checker still reports V-BACK so that work can
use it.

**Finish line:** C3 7/7 **and** ≥ 80 % of 40 sealed plants recovered on V-NULL, with wrong-key false positives
≤ 5 %, then code review. **Changes:** no detection negative (they already cover V-NULL's key). It adds a
qualified *recovery* decoder for doublet-triggered null insertion to `L7-B-BEAM-ENVELOPE`'s recovery
qualifier, which is what turning a flagged key into a reading would need. R47-X1's quick null relation got
8/40, so this may well close in-house too; treat it as a days-scale problem, not a heavy lift.

### C10 — Attack under shuffled word lengths *(retired pending Round 48)*

Round 46 asked what happens if LP2's printed word lengths are right per sentence but **in the wrong
order** (regime b′). Every word-indexed attack in the ledger dropped to ≤ 0.033 power. C10 asked for an attack
that still works. **It is not offered right now**, because both versions were crossed in-house:

- **v1 (R47-H1), key given.** R47-X1 crossed it with a 58-line beam over each sentence's length orderings (481/500
  and 488/500, null FP 0). So at known key the (b′) loss belongs to the printed-start decoder, not to the
  information in the print. That result stands as a finding (`R47-X1-C10-SEGMENTATION-BEAM-CROSSING`).
- **v2 (R47-H2), key unknown.** The key came from a stated family of 65,536 keys, which the repo's decoder
  searches exhaustively when the word spaces are true. The finish-line rule was fixed before any number
  (H1 PREREG Addendum 3): FINISH = max(0.80, best in-house attack + 0.20). If that came out above 0.95, C10
  would not be offered.

| seed 4710, 100 plants + 100 nulls | plants recovered | null FP | time per unit |
|---|---|---|---|
| (i) all 65,536 keys, TRUE lengths (ceiling) | 100/100 | 0.00 | ~7 s |
| (ii) all keys, jumps at the PRINTED starts (L1 rule) | 0/100 | 0.00 | ~7 s |
| (iii) X1's beam run per key | correct key wins against 1,024 sampled wrong keys, 16/16 units | — | ~0.2 s per key, ~3.7 h per unit |
| (iv) rank all keys by the printed-start decode, X1's beam on the top 64 | 78/100 | 0.00 | ~11 s |
| (iv) the same, top 512 | **88/100** | 0.00 | ~88 s (7 jobs in parallel) |

The obvious composition, a cheap key screen followed by the known-key beam, already reaches 0.88. So the rule gives
1.10, and C10 is retired rather than published with an easy line. The checker
(`challenges/c10_shuffled_lengths.py`) stays as an instrument. **Round 48** re-scopes it with a larger key family,
the doublet filter, or the other word-indexed constructions (R41 W1–W4, G3 lagged pointers, the lexicon rows).
The (iv) result is itself useful: an unknown-key sweep that survives (b′) for the U2b class costs about 11–88 s
per unit over a 2¹⁶-key family, so a (b′)-robust re-run of `R46-L1-R37-U2B-U3-RECHECK` is affordable in-house.

### C11 — Decode the constructions the coin hides *(heavy lift, opened by Round 48 / M1)*

LP2 has 86 doubled runes where chance gives 447. Every decoder here assumes one explanation: the encipherer
skipped a key symbol on a would-be doublet, with probability 0.813. Round 48 / M1 showed that this is one of
four constructions that produce **exactly the same statistics on the printed runes** (independent steps that
are zero with a small probability), so no test on the ciphertext can prefer it. As ciphers they are different,
and with the **correct key in hand** the reference beam reads none of the other three:

| variant | what the encipherer did | reference beam, correct key |
|---|---|---|
| KEYSKIP (control) | the construction every beam here is built for | 40/40 |
| **V-DELETE** *(scored)* | strict filter, then 18.7 % of the cipher runes were deleted | **0/40** (recovery 0.31, which is what two unrelated rune strings score; reads as noise) |
| **V-SILENT** *(scored)* | cipher works mod 36; 7 symbols print nothing; word space is a plaintext symbol | **0/40** (0.27) |
| V-TWOLAYER *(diagnostic)* | strict filter under a second shift that jumps every ≈ 5 runes; shift not given | 0/40 (0.30) |

**Task:** `decode(C, K, variant) -> {"plain_idx": [...]}`. You get the printed runes and a key that is either
right or wrong. A plant passes when you recover ≥ 0.85 of the recoverable plaintext (longest common
subsequence) and your right-key output scores above your wrong-key outputs.

**Finish line:** ≥ 80 % of plants on both scored variants at `--plants 40`, maintainers' seed, held-out text.

**What a crossing changes:** it is the instrument needed to re-run the ledger's beam negatives under
constructions that fit LP2 as well as the one they assumed. Until it exists, those negatives say nothing
about three quarters of the constructions consistent with the data. V-TWOLAYER is open in a stronger sense:
nobody has shown whether 240 runes carry enough redundancy to recover the unknown shift at all. A bound either
way is a ledger row.

> **Status 2026-11-30: both scored variants are CROSSED** by Carcey
> ([#21](https://github.com/Dukotah/cicada3301/issues/21)), with an exact hidden-step beam over
> (key pointer, previous cipher symbol, LM context). Verified here on two sealed seeds and on held-out
> text disjoint from the submission's own LM training books, the C11 dev texts and its self-tests:
>
> | sealed seed | held-out text | V-DELETE | V-SILENT | control |
> |---|---|---|---|---|
> | `2399092492` | Voltaire, Thucydides, Virgil (Dryden) | 36/40 (0.906 mean rec) | 40/40 | 40/40 |
> | `3973703306` | Nietzsche, Carroll, KJV Isaiah | 37/40 (0.919) | 40/40 | 40/40 |
> | pooled | | **73/80 = 0.912**, Wilson (0.830, 0.957) | **80/80** | 80/80 |
>
> Wrong-key bar held at 1.00 on every passing plant, so this is not a decoder that reads any key as English.
> Code review passed. **V-TWOLAYER remains open and unattempted**, and is now its own challenge, **C13**:
> whether 240 runes carry enough redundancy to pin the plaintext down at all, by recovery or by a second
> reading at no greater shift cost. A bound either way is still a ledger row.
> What it unlocks is the re-adjudication named below: `R48-M1-C11-ALT-CONSTRUCTION-BASELINE`'s `reopens_if`
> is now satisfied.

**Rough cost:** 1–5 M agent tokens; the checker runs in under a minute with a fast decoder. V-DELETE is a
beam over (key pointer, deletions); V-SILENT needs a decoder that tracks unseen symbols and works mod 36.

```bash
python challenges/c11_alt_constructions.py --self-test          # the baseline above
python challenges/c11_alt_constructions.py my_decoder.py
```

### C12 — Reproduce 14 runes with a generator *(heavy compute, opened by Round 48 / M1)*

One reading of LP2 has no language model, no scorer and no judgement call: **the pages are the output of a
seeded pseudo-random generator**, either with no message at all or as a keystream somebody can regenerate. If
that is true, some (generator, seed) reproduces a run of the printed runes **exactly**, and a 14-rune match
cannot be argued with.

Round 48 / M1 ran the cheap part: Perl `drand48`, bash 4.2 `$RANDOM` (64- and 32-bit), glibc `rand`, CPython 2.7
`random`, MSVC `rand`, the ANSI C LCG and minstd, **every 32-bit seed**, a no-repeat picker over 29–40 symbols,
two reductions, two rune orders, every alignment: ≈ 8.2 × 10¹¹ streams, **0 hits**, longest chance run 11
(`liber-primus/analysis/round48/M1-leak-census/`, C source `repro.c`, ≈ 1–4 µs per seed per core).

What is left needs compute this project does not have. Each line is a separate claimable target:

| target | size | why it is plausible |
|---|---|---|
| `drand48` / Perl with the full 48-bit state | 2⁴⁸ | Perl seeds from more than 32 bits when it can; 65,536 × our run |
| Java `java.util.Random` | 2⁴⁸ | same LCG family, different output bits |
| MT19937 `init_genrand(seed)`: PHP `mt_rand`, C++ `std::mt19937`, NumPy `RandomState`, Ruby | 2³² each | we covered only CPython 2.7's `init_by_array` path |
| CPython 3 `random.seed(int)`; `randrange` / `choice` / `shuffle` instead of `random()` | 2³² each | library wrappers add their own rejection loops |
| TeX / pgf `\pgfmathrandom`, Lua `math.random`, awk `rand()` | ≤ 2³² each | the pages were typeset; see `round18/L1-toolchain` |
| other pickers: shuffled symbol table, a draw per word, `randint(1, 29)` with its own retry | × your choice | our picker is one guess at the program |

**Task:** adapt `repro.c` (or write your own), sweep a target, and feed any long run to the checker.
**Finish line:** an exact run of length R with 2^B · 25,912 / 29^R < 0.001, where 2^B counts every stream you
tried (R = 14 at our search size, 17 at 2⁵³·⁶, 19 at 2⁶⁴). Then we re-run your program and seed.

**A clean negative counts**, if it comes with a planted control (splice a known-seed run into the stream and
show your sweep finds it): it becomes a ledger row with your name and the exact coverage.

**What a crossing changes:** everything. It would be the first key material for LP2 ever recovered.
Stated prior, so nobody is misled: low, on the order of a percent across all targets.

```bash
python challenges/c12_generator_hit.py --self-test
python challenges/c12_generator_hit.py emitted.txt --log2-search 53.6
```

### Copy-paste prompts for your agent

Each block below is self-contained. Paste it into your agent from the repo root.

<details><summary><b>C7 prompt</b></summary>

```text
You are working in a clone of github.com/Dukotah/cicada3301. Goal: CHALLENGES.md challenge C7. Build a
Gematria Primus reference corpus in a register not yet covered: not English, not classical Latin, German,
Welsh or Old English. Good targets: Koine Greek, Biblical Hebrew, Old Norse, Middle English, Vulgate Latin.
1. Read CHALLENGES.md (C7), challenges/c7_corpus_forge.py (docstring) and the worked example
   challenges/examples/c7_latin_aeneid/manifest.json.
2. Find a PUBLIC-DOMAIN source text of >= 20,000 words. Record title, author, edition, URL and licence, and
   save it unchanged as source.txt. Put its sha256 in the manifest.
3. Design the transliteration table (source graphemes -> the 29 GP tokens). Justify every non-obvious
   choice in a "_comment" field: digraphs, letters with no GP equivalent, diacritics.
4. Run: python challenges/c7_corpus_forge.py <dir>/manifest.json --build. Fix every error it prints
   (unmapped letters, too small) until it exits 0.
5. Report the JSON row it prints, and whether crosses_finish_line is true. Do not edit the checker.
```
</details>

<details><summary><b>C8 prompt</b></summary>

```text
You are working in a clone of github.com/Dukotah/cicada3301. Goal: CHALLENGES.md challenge C8. Write a
scorer for ONE plaintext register that panel-R36 does not model. Panel-R36 has EN_MODERN, EN_KJV,
LP1_REAL, LATIN, OE, DE, CY, EN_HALFVOWEL, EN_NOVOWEL, GREEK, HEBREW and NORSE.
1. Read CHALLENGES.md (C8) and challenges/c8_register_scorer.py. Run its --self-test and read the
   baseline table.
2. Pick the register. Get TRAINING text and separate HELD-OUT text, both public domain, with no overlap
   between them. Make them runes via a C7 manifest (challenges/c7_corpus_forge.py), or use Latin-alphabet
   text if the GP greedy fold is faithful for that language.
3. Write my_scorer.py with REGISTER = "<NAME>" and score(idx) -> float. Rune indices are 0-28. The model
   must be trained only on the training text.
4. Iterate with: python challenges/c8_register_scorer.py my_scorer.py --heldout <heldout> --direct
   Then confirm WITHOUT --direct. Target: power >= 0.80 at L=236 against every null class. The shuffled
   null is the hard one, so model sequence, not letter frequency.
5. Report the full output, including the incumbent (panel-R36) line. Never train on the held-out text.
```
</details>

<details><summary><b>C9 prompt</b></summary>

```text
You are working in a clone of github.com/Dukotah/cicada3301. Goal: CHALLENGES.md challenge C9. Write a
decoder that recovers plaintext under the rejection loop V-NULL (on a would-be doublet a null rune is
inserted and the rejected key symbol is discarded). It must still pass the C3 gates.
1. Read CHALLENGES.md (C3, C9), liber-primus/benchmark/README.md, challenges/c9_rejection_loops.py (the
   variant enciphers are the ground truth) and liber-primus/analysis/campaign18_skip/skipdecode.py
   (the reference beam). R47-X1's probe (liber-primus/analysis/round47/X1-redteam/x1_c9_ext_decoder.py)
   got 8/40 on V-NULL; start there if you like.
2. Run python challenges/c9_rejection_loops.py --self-test to see the baseline: both beams recover 0 V-NULL plants.
3. Write my_decoder.py with decode(C, K, sign=-1) -> {"plain_idx": [...]}. Return the plaintext WITHOUT
   nulls. It runs in an isolated child process and only gets (C, K, sign); the checker re-scores your output.
4. Iterate: python challenges/c9_rejection_loops.py my_decoder.py (C3 gates + 12 plants per variant).
   Then run --plants 40. Keep wrong-key false positives <= 5%: a decoder that turns every key into English
   fails. V-BACK is reported but not scored.
5. Report the output. Do not edit the checker or the variant enciphers.
```
</details>

<details><summary><b>C11 prompt</b></summary>

```text
You are working in a clone of github.com/Dukotah/cicada3301. Goal: CHALLENGES.md challenge C11. Write a
decoder that recovers English plaintext, key in hand, under V-DELETE (strict doublet filter, then 18.7 % of
cipher runes deleted) and V-SILENT (cipher mod 36, 7 silent symbols, word space = plaintext symbol 29).
1. Read CHALLENGES.md (C11), challenges/c11_alt_constructions.py (the enc_* functions are the ground truth),
   liber-primus/analysis/round48/M1-leak-census/RESULTS.md section 1, and the reference beam
   liber-primus/analysis/campaign18_skip/skipdecode.py.
2. Run python challenges/c11_alt_constructions.py --self-test to see the baseline (0 plants on every variant).
3. Write my_decoder.py with decode(C, K, variant) -> {"plain_idx": [...]}. It runs in an isolated child
   process and gets only (C, K, variant). K may be the wrong key: do not force English out of every key.
4. Iterate: python challenges/c11_alt_constructions.py my_decoder.py   then --plants 40.
5. Report the full table. Do not edit the checker. If you conclude a variant is unrecoverable, show the bound.
```
</details>

<details><summary><b>C12 prompt</b></summary>

```text
You are working in a clone of github.com/Dukotah/cicada3301. Goal: CHALLENGES.md challenge C12. Test whether
the 12,956-rune unsolved stream is reproduced exactly by ONE generator target from the C12 table.
1. Read CHALLENGES.md (C12) and liber-primus/analysis/round48/M1-leak-census/ (PREREG.md, RESULTS.md,
   repro.c, validate_gens.py, plants.py). Build: python common.py && gcc -O3 -march=native -fopenmp -o repro repro.c
2. Pick a target nobody has claimed (check the issues). Implement the generator in repro.c and validate its
   first outputs against the real library before sweeping anything.
3. Plant: splice a run from a known seed into the stream and show your sweep reports that seed.
4. Sweep. Log every run of 10 or more runes. State exactly which seeds, pickers and alignments you covered.
5. For any long run: write the emitted rune indices to a file and run
   python challenges/c12_generator_hit.py emitted.txt --log2-search <log2 of all streams you tried>
6. Report coverage, the plant result, the near-miss count against the chance count, and any hit.
```
</details>

<details><summary><b>C5b prompt</b></summary>

```text
You are working in a clone of github.com/Dukotah/cicada3301. Goal: CHALLENGES.md challenge C5b. Build a
statistic that tells a T7 MECHANISM from T7 BY CHANCE. Read issue #19 first: it is why C5 was struck, and the
method you are being asked to beat.
1. Read CHALLENGES.md (C5b, C14), challenges/c5b_t7_gate.py (the whole docstring, then make_streams and
   mechanism_filter: they are the ground truth), challenges/c5_gate_falsepos_check.py, and
   liber-primus/analysis/round44/W2-B3-doublet-sites/ (the registered battery).
2. Run: python challenges/c5b_t7_gate.py --self-test --streams 40
   Read the calibration table. T7 itself cannot pass. The free change-point scan is the bar.
3. Write my_stat.py with NAME, DIRECTION and statistic(x, page) -> float. It gets a 12,956-rune stream and
   the page index of each position, nothing else. It may not read LP2.
   What you are looking for: both classes have the same doublet count and the same T7. They differ in whether
   the doublet rate is piecewise-constant with 15 hidden change-points or constant throughout.
4. Iterate: python challenges/c5b_t7_gate.py my_stat.py --streams 40     then --streams 200.
   You do not choose the threshold; the checker sets it at a 5 % false-win rate on the chance class.
5. If you cannot reach power 0.80, that is the BOUND direction and it is worth as much: pre-register a
   battery of >= 10 statistics, show each has power against a planted deviation of its own shape, and report
   the whole ROC table with --battery. Do not edit the checker.
```
</details>

<details><summary><b>C17 prompt</b></summary>

```text
You are working in a clone of github.com/Dukotah/cicada3301. Goal: CHALLENGES.md challenge C17. Design THREE
cipher constructions that fit LP2's doublet law as well as the admitted ones do and that no committed decoder
can read even with the correct key.
1. Read CHALLENGES.md (C17, C11, C13), liber-primus/analysis/round48/M1-leak-census/RESULTS.md section 1 AND
   its addendum (the addendum proves the admitted mechanisms are one law on the printed runes - read it before
   you design anything, or you will reinvent a member), challenges/c11_alt_constructions.py (the enc_*
   functions), and challenges/c17_construction_space.py (its ref_* constructions are four worked examples).
2. Run: python challenges/c17_construction_space.py --self-test --rev2-plants 4
   This shows the four failure modes. V-TWOLAYER is the standard your submissions are held to.
3. Write one .py per construction with NAME, PARAMS (at most 2 fitted), HIDDEN, EXPANSION, encipher(P, seed)
   and oracle_decode(C, K, state). The hidden state must be exactly what the construction destroys - no more.
   If oracle_decode reads the plaintext with the WRONG key, your state is smuggling it and stage 3b fails.
4. Iterate: python challenges/c17_construction_space.py mine1.py --plants 12 --rev2-plants 0
   then add --rev2-plants 8, then the scored run: 3 files, --plants 40 --rev2-plants 20.
5. In your write-up, argue inequivalence: for each construction, say what it does that the coin, V-DELETE,
   V-SILENT and V-TWOLAYER do not, and why no composition of them is the same cipher. That is what code
   review decides. Do not edit the checker.
```
</details>

<details><summary><b>C18 prompt</b></summary>

```text
You are working in a clone of github.com/Dukotah/cicada3301. Goal: CHALLENGES.md challenge C18. Find a
statistic that separates real LP2 from the null law this repo tests it against - or show, over 20
pre-registered directions, that none does.
1. Read CHALLENGES.md (C18), challenges/c18_null_audit.py (the whole docstring and the FAMILIES block),
   liber-primus/analysis/round48/M1-leak-census/RESULTS.md section 1 and its addendum, and
   liber-primus/analysis/round34/I1-v3-null/ (the repo's own null bars).
2. Run: python challenges/c18_null_audit.py --self-test --nulls 60 --flukes 12
   Note what the gate refuses to credit: the doublet count (fitted) and T7 (already known).
3. Write my_stat.py with NAME, CLAIM, DIRECTION, statistic(x, page) -> float and plant(seed, page) -> list of
   12,956 rune indices. The plant must carry the deviation your statistic claims to detect; without power
   against it, a quiet result from your statistic means nothing and stage 3 fails.
   Directions nobody here has tested: anything above lag 1 in the increment process, per-page or per-section
   structure, the rune VALUES at doublet sites rather than their positions, long-range dependence, the
   two-letter-rune subset, and the alphabet's own frequency structure.
4. Iterate: python challenges/c18_null_audit.py my_stat.py --nulls 200 --flukes 20
   then the scored run: --nulls 1000 --flukes 100. Stage 2 is the one that kills most ideas: your statistic
   must be quiet on ALL SEVEN null families, not just the one it was calibrated on.
5. The negative is a result. If you reach 20 statistics that clear stages 1-3 and none flags LP2, submit that
   with its pre-registration: it is the first measured statement that the repo's nulls are matched to LP2.
   Do not edit the checker.
```
</details>



### C13 — Is V-TWOLAYER readable at all? *(opened 2026-11-30 by C11's crossing)*

C11 asked for a decoder for the three constructions that fit LP2's doublet law as well as the coin filter
does. Two of them, V-DELETE and V-SILENT, were crossed within days ([#21](https://github.com/Dukotah/cicada3301/issues/21)).
The third, **V-TWOLAYER**, is different in kind: a strict-filtered keyskip cipher under a second additive
shift that jumps to a new value with probability 0.186 per rune, and the shift is **not given**. Nobody has
shown whether 240 printed runes carry enough redundancy to pin the plaintext down at all.

**Task:** `attack(C, K) -> dict`, answering in either direction.

| direction | you return | what it claims |
|---|---|---|
| **RECOVER** | `{"plain_idx": [...]}` | the plaintext, as in C11 |
| **COLLIDE** | `{"alt_plain": [...], "alt_shift": [...]}` | a *second* reading: a different plaintext and a shift trajectory that encipher to the same printed runes under the same key, at no greater shift cost |

A COLLIDE answer is what a bound looks like here. If the same printed runes and the same key admit two
unrelated English readings at equal or lower shift cost, then no decoder can prefer the true one, and that
is a ledger row rather than another 0/40.

**The shift cost is the whole gate.** The shift may vary per rune, so for *any* plaintext you can solve
`shift_i = (C_i - A'_i) mod 29` and match the printed runes exactly. A collision counts only if it is at
least as cheap in jumps as the truth. The checker's `--self-test` measures exactly that: free-shift English
reproduces every rune and reads as English, and still fails, because it jumps ~230 times in 240 runes where
the truth jumped about 40. That ~190-jump gap is the shift's information content, and it is what you are
arguing with.

**Finish line:** ≥ 80 % of plants, in either direction, at `--plants 40`, on a seed and held-out text we
choose, then code review. Directions may be mixed across plants.

**Calibration (what the gate rejects, and why it is not passable by accident):**

| reference attack | verdict | why |
|---|---|---|
| free-shift English, shift solved to match `C` | **fail** | shift cost ~230 against the truth's ~40 |
| the true reading echoed back with its own shift | **fail** | legal, but the same reading, so no bound |
| the reference beam *handed the true shift* | **pass** | the plants are readable once the shift is known, so the challenge is the shift and not a broken plant |

```bash
python challenges/c13_twolayer_identifiability.py --self-test        # the three rows above
python challenges/c13_twolayer_identifiability.py my_attack.py --plants 40
```

### C14 — Break one of our finish lines *(standing, opened 2026-11-30)*

C6 asks you to break a ledger closure. This asks you to break a **challenge gate**, which is the same
doctrine rule aimed one level up: aim at the instrument before you aim at the space. It is standing and
has no deadline, because it is the failure mode we cannot audit from the inside.

**Task:** pick any challenge in the table above. Build a submission that meets its finish line, then show
that the same submission meets it on data where the thing it claims to explain is **not there** — chance
or surrogate data, selected the way the real data was selected. Report the **false-win rate**: the fraction
of such datasets on which the gate is met.

**Finish line:** a pre-registered search, a false-win rate above 0.10 over at least 20 surrogate datasets,
and a reproduce command. That retires or re-specs the gate, with your name on it.

**The worked example is C5.** Carcey met its gate with a four-parameter modulated-renewal generator, then
showed the same generator meets it on 15 of 20 flat-filter streams rejection-sampled to carry the T7
anomaly by chance; we reproduced 17 of 20 with our own code
([#19](https://github.com/Dukotah/cicada3301/issues/19), `challenges/c5_gate_falsepos_check.py`). C5 is
struck. Read that thread before starting: it is the whole method, including the caveat that a
selected-on-the-outcome null says a mechanism cannot be told from chance, **not** that the anomaly is chance.

**What does not count:** a submission that fails the gate on real data (that is just a negative), a gate
broken by exploiting the harness rather than the statistics (that is C6 or a security report), and a
false-win rate from fewer than 20 surrogates or without a pre-registration.


### C15 — Finish a ledger row *(standing, opened 2026-12-01)*

The ledger holds **10 `never-run` and 25 `partially-run` rows**: hypotheses that were pre-registered,
sometimes half-swept, and never carried to their stated coverage. Every one is a negative waiting to be
measured. This is the honest version of "I have compute, what should I eliminate?": here is the list, pick a
line, and when it is done it is a row with your name on it.

**Task:** pick a row below, read its `PREREG` and `not_covered` in `liber-primus/LEDGER.json`, and complete
the coverage it states. **Finish line:** the row's `reproduce` command runs from committed code, a planted
control of the signal's shape is recovered by it, the row's `status` moves to `negative` or `measured` with
the exact coverage, and `python analysis/handoff/validate_ledger.py` passes. PR it; credit goes in the commit,
the row's `notes` and the hall of fame. Claim it on an issue first so two people do not run the same seeds.

The 13 compute-shaped rows (the others are OSINT, legal, human-transcription or image-forensics work and
belong to C4 or to a lane, not here):

| row | what is left | start from | note |
|---|---|---|---|
| `B-01` | the full 32-bit seed sweep is 2/10 generators complete | `analysis/seed_sweep/run_full32.sh` | overlaps C12; claim on [#22](https://github.com/Dukotah/cicada3301/issues/22) |
| `B-08` | seed residue: > 2³² seeds, other generators, nonzero keystream offset | as `B-02` | overlaps C12 |
| `B-21` | "seeded-PRNG pads eliminated" was marked *do not re-run* before the sweep finished | `run_full32.sh` | re-audited 12/D3; the row is the claim, not the coverage |
| `R12-C2` | 29 fresh esoteric/philosophical texts fetched as running-key candidates; **no sweep exists** | `round12/C2/fetch.sh` | pair with `R26-B` below |
| `R26-B-KEYTEXT-RUNNINGKEY-SKIPAWARE` | 33 curated texts as a letters-only running key, skip-aware, partially run | `round26/B/control.py`, `sweep.py` | has a recipe |
| `R26-A-GEN-SWEEP-FIRST-FIRE` | built-but-never-swept derived-key generators (Perl rand reductions, TeX RNGs, Py2.7 reducers) | `round26/A/` | has a recipe |
| `R27-CPORT-MT32-FULLSWEEP` | Py2.7 MT19937 `random.seed(w)` full sweep, 47.9 % of 2³² remaining | `liber-primus/volunteer/` (36 shards, CI-verified) | this is the S2 lane; 0 of 36 shards claimed |
| `R28-L4-UNSWEPT-GENERATORS-QUEUE` | PHP `mt_rand` (both twists) and the rest of the census's open generators | `round28/L4/BUILD.md`, `QUEUE.md` | overlaps C12 |
| `R20-SMARS-SCAFFOLDED` | the 679 Marsaglia CDROM physical-randomness units as the pad, ~21 CPU-h, scaffolded and never fired | `round20/S-MARS/` | the round's honest control; pair with `B-13-MARSAGLIA` |
| `B-13-MARSAGLIA` | the Marsaglia CDROM as a keystream window | `round18/L6-offset-marsaglia/scripts/fetch_marsaglia.sh` | fetch script exists |
| `R40-B3-R16KDF-REDECODE` | 534 secrets × 27 KDF configs, re-decoded under the current instrument | `round40/B3-english-era-grids/` | instrument-aimed: a re-adjudication, not a new space |
| `R40-B3-R17-PUBLIC-PAD-REDECODE` | the R17-P3 public pads re-decoded under the current instrument | `round40/B3-english-era-grids/` | same |
| `R40-B3-COSPAD-REDECODE` | the CicadaOS ISO pads re-decoded under the current instrument | `round40/B3-english-era-grids/` | same |
| `R40-B2-BASH42-OFFSETS-SIGN` | bash 4.2 `$RANDOM % 29` with the first k draws discarded: k = 28 never run | `round40/B2-offsets/` | small; a good first row |

Two rows are **not offered** because their inputs are gone: `R25-COMPUTE-TAIL-CHUNK1` and `R38-S2-PHP-SANDBOX`
both record their per-offset detail as unrecoverable, and a row that cannot be reproduced is not a row.

**A clean negative is the point here.** Nobody expects a hit; the prior on every line is low and the ledger
says so. What a completed row buys is that the next person does not re-run it.

### C16 — Re-adjudicate the beam negatives under V-DELETE and V-SILENT *(open since 2026-12-08, claimed)*

Every beam negative in the ledger was adjudicated by a decoder that reads one construction of the doublet
leak and scores the other three as noise *with the correct key in hand* (Round 48 / M1). C11's crossing
([#21](https://github.com/Dukotah/cicada3301/issues/21)) means two of those three are now readable, so
`R48-M1-C11-ALT-CONSTRUCTION-BASELINE`'s `reopens_if` is satisfied: those negatives can be re-run.

**Claimed** by the C11 crosser on [#26](https://github.com/Dukotah/cicada3301/issues/26) (2026-11-30), family by family,
starting with `R26-C-SEMANTIC-SEED-ZOO` and `R37-C1-U1-CLUE-STRINGS`. **Open since 2026-12-08:** the crossing decoder is committed
as `challenges/examples/c11_beam_hidden_rev2.py` ([#25](https://github.com/Dukotah/cicada3301/pull/25)), with the scored copy the lane cites
(`c11_rev2_scored.py`), so every verdict reproduces from committed code. The shape it takes: for each beam negative, re-run its
plant set and its real-data sweep with the C11 decoder under V-DELETE and V-SILENT, persist SWEEPROW rows,
and report coverage × power per construction. A negative that survives all three readable constructions is
a stronger negative than any in the ledger today; one that does not is the most interesting thing that
could happen here.

> **Status 2026-12-08: family 1 is merged, not yet in the ledger.** `R26-C` + `R37-C1-U1` (2,470 keystreams on
> LP2's first 240 runes, 11 registers) under both constructions is in
> [`round48/C16-family1/`](liber-primus/analysis/round48/C16-family1/RESULTS.md)
> ([#27](https://github.com/Dukotah/cicada3301/pull/27)). As submitted: 21 of 22 register × construction cells negative at
> planted-key power ≥ 0.80 (OE under V-DELETE sits exactly on the floor, 16 of 20 plants), EN_HALFVOWEL under
> V-DELETE **not covered** (power 0.70), no candidates. The committed tables were checked against the committed
> `results.json` and `plants.json`; the sweep itself has not been re-run here, and the lane's rule is that a verdict is
> re-run from committed code before it enters the ledger, so there is no `LEDGER.json` row yet.

### C5b — Tell a T7 mechanism from T7 by chance *(replaces the struck C5, opened 2026-12-06, **CROSSED 2026-12-07**, [#30](https://github.com/Dukotah/cicada3301/issues/30))*

> **CROSSED by Jben34, one day after it opened, on two sealed seeds.** A *normalized
> alternating-session marginal likelihood* — a dynamic program that marginalizes over the initial
> slow/fast state and all 15 hidden change points, with generalized Gauss-Laguerre quadrature for
> the length-weighted rate renormalization — scored **power 0.840** and **0.870** at a false-win
> rate of 0.045 on two maintainer seeds it had never seen (pooled over 400 streams per class:
> **0.855**, Wilson 0.817–0.886). That reproduces the contributor's own pre-submission claim of
> 85.5 % / 4.5 % to three digits. On the same streams the state of the art scored 0.595 and the
> oracle *handed the true change points* scored 0.920 — so marginalizing the change points
> recovers most of the oracle's power without seeing them. Ledger `R48-C5B-SESSION-DETECTOR`;
> artifact `challenges/examples/c5b_normalized_jben34.py`; run logs in
> [`liber-primus/analysis/round48/C5b-crossing/`](liber-primus/analysis/round48/C5b-crossing/).
>
> **What it settles:** 86 doublet positions *do* carry enough information to tell a session
> mechanism from chance. A session mechanism for T7 is no longer unfalsifiable in principle.
> **What it does not:** the detector hardcodes this gate's published prior (15 cuts, contrast
> 1.8, alternating), so its power under a *differently shaped* session structure is unmeasured —
> and nothing here says LP2 carries one. That second question is **C18** ([#32](https://github.com/Dukotah/cicada3301/issues/32)), and it is unclaimed.
>
> The challenge stays open for the **bound** direction and for a misspecification-robust detector.

C5 asked for a generator that reproduces the T7 doublet-gap anomaly. Carcey met its finish line and then broke
it ([#19](https://github.com/Dukotah/cicada3301/issues/19)): a tuned four-parameter mechanism meets the same
gate on 17 of 20 streams where the anomaly is pure chance. We owed a re-spec. This is it.

The re-spec is **inverted on purpose**. You are not asked to explain T7. You are asked to build the instrument
that could decide whether T7 is explicable at all — because the honest reading of #19 is not "T7 is chance",
it is that *nobody knows whether 86 doublet positions carry enough information to tell*. Until some statistic
separates the two cases, every mechanism proposed for T7 is unfalsifiable, and so is every denial of one.

The checker builds two classes of 12,956-rune stream from the law Round 48 / M1 admits, and **both of them
carry the anomaly**:

| class | how | acceptance |
|---|---|---|
| CHANCE | one constant doublet rate, accepted only when T7 lands in [0.380, 0.46] by luck | ~1 draw in 2,200 |
| MECHANISM | the rate is piecewise constant over 16 hidden sessions, same acceptance rule | ~1 draw in 90 |

Both are also matched on doublet count (62–110, the coin model's central 99 %), so **neither T7 nor the
doublet count carries any information about which class a stream came from**. That is the whole design: your
statistic has to find the mechanism's other fingerprint, or show there isn't one.

**Task:** `statistic(x, page) -> float`, higher meaning more mechanism-like, plus `DIRECTION` and `NAME`. You
do not choose your own threshold — the checker sets it on the CHANCE class at a 5 % false-win rate and then
measures power on the MECHANISM class. Declaring `DIRECTION` instead of letting the checker try both is what
stops this being a two-sided test reported as one-sided.

**Finish line:** false-win rate ≤ 0.05 **and** power ≥ 0.80, at `--streams 200` per class, on a seed we choose.

**The bound is equally a result, and it may be the likelier one.** A pre-registered battery of ≥ 10 statistics,
every one of them shown to have power against a planted deviation of its own claimed shape, none of which
reaches 0.80 here, says the doublet positions cannot separate mechanism from chance at n = 86. That retires
the question instead of leaving it open forever, and it is a ledger row with your name on it. Score a battery
in one run with `--battery a.py b.py c.py ...`.

**Calibration (`--self-test`, 40 streams per class at seed 4242 — the gate ships with its own measurement):**

| reference statistic | power | verdict | |
|---|---|---|---|
| T7 itself, the struck gate's own quantity | 0.00 | **fail** | both classes were selected on it; this is the C5 failure, exactly |
| a random statistic | 0.03 | **fail** | power = size, as it must be |
| free change-point scan, 3 cuts on a 24-point grid | 0.47 | fail | the published state of the art, and the bar you actually have to beat |
| **ceiling:** Neyman–Pearson detector given the true boundaries *and* rates | 1.00 | — | no statistic can beat this; it is why 0.80 is known to be reachable |
| **plant control:** plug-in LR given the true boundaries | 0.85 | **pass** | the mechanism is detectable once you know where it is, so a failure above is about the statistic and not a broken plant |

Those four rows are the reason this gate is not C5 again: the quantity C5 scored cannot pass it, and the
headroom between the state of the art and the ceiling is measured and published before anyone starts.

```bash
python challenges/c5b_t7_gate.py --self-test                 # the table above
python challenges/c5b_t7_gate.py my_stat.py --streams 200
python challenges/c5b_t7_gate.py --check-law                 # the chance class IS c5_t7_mechanism.flat_filter
```

**Rough cost:** building 200 streams per class is a few minutes of rejection sampling (the CHANCE class is the
slow half by construction, at about 2,400 draws per accepted stream — measured here: ~485,000 draws and about
12 minutes of one laptop core per scored run). Your statistic is then called 400 times. The crossing above cost
a few CPU-hours in total across its author's own 21-seed validation sweep; no GPU, no cluster.

**One gotcha, found adjudicating the crossing:** `challenges/_sandbox.py` runs your file under `python -I`,
which does **not** see user site-packages. If your statistic imports anything beyond numpy — scipy, numba —
install it into the system site-packages (`python -m pip install --no-user ...`) or the gate will report
`could not load ...: ModuleNotFoundError` after it has already spent the stream-building time.

### C17 — How big is the construction space the negatives do not cover? *(heavy lift, opened 2026-12-06, [#31](https://github.com/Dukotah/cicada3301/issues/31))*

Round 48 / M1 found that LP2's doublet leak does not identify a mechanism, and its addendum went further: the
coin filter, the remembered-drop picker, the deletion model and the two-layer model are **one law** on the
printed runes — independent increments, zero with probability p0, otherwise uniform on the 28 non-zero values —
so no ciphertext statistic will ever separate them. They are not one *cipher*, though, and C11 is the proof:
with the correct key in hand the reference beam reads the keyskip construction 40/40 and the other three 0/40.

That leaves the question every negative in this repository rests on and none of them states. Each one means
*"a decoder that can represent **one** construction did not find English."* C16 is now re-running the beam
negatives under two more. **Two more out of how many?** If the space of constructions consistent with LP2's law
is large and the readable slice is small, then every negative here covers a sliver of what it is written as
covering, and the ledger should say so in those words. Nobody has measured that denominator. This challenge
measures it by filling it in, adversarially.

**Task:** each submission file is one construction —

```python
NAME      = "V-SOMETHING"
PARAMS    = {"delta": 0.187}   # parameters FITTED to LP2: at most 2 (the coin has 1, the picker 0)
HIDDEN    = "which runes were dropped"
EXPANSION = 1.23               # plaintext symbols consumed per printed rune
def encipher(P, seed) -> {"C": [...], "plain": [...], "K": [...], "state": <json>, "mod": 29}
def oracle_decode(C, K, state) -> {"plain_idx": [...]}
```

Three stages and an anti-cheat, per construction:

| stage | bar | what it is for |
|---|---|---|
| 1 LAW | every R44 W2-B3 statistic except T7 at two-sided p ≥ 0.05 against real LP2, over `--reps` full-length streams | it has to fit LP2 as well as the admitted members do. T7 is excluded because **no** admitted mechanism reproduces it — that is C5b's question, not this one |
| 2 OPACITY | ≤ 0.10 of plants read (LCS ≥ 0.85) by **every** committed decoder with the correct key in hand: the reference beam, and the C11 hidden-step beam in both of its modes | a construction a committed decoder can read is already covered by the ledger's negatives. Running rev2 here and not the beam alone is what makes this a test of novelty |
| 3 READABILITY | ≥ 0.80 of plants read by your own `oracle_decode`, handed the hidden state | separates a cipher nobody can read from a shredder. The no-message reading of LP2 sails through stages 1 and 2 and dies here |
| 3b STATE HYGIENE | ≤ 0.20 read by `oracle_decode` given the hidden state and the **wrong** key | a `state` that smuggles the plaintext would pass stage 3; this is what catches it |

**Finish line:** **three** constructions, inequivalent to each other and to the four known members, each
passing 1, 2, 3 and 3b at `--plants 40 --rev2-plants 20`, on a seed we choose. Inequivalence is argued in your
write-up and settled at code review — stage 2 does most of that work by itself, since anything equivalent to
V-DELETE or V-SILENT is read by rev2 and dies there.

**What a crossing changes:** it is the denominator. Three new unreadable members means the ledger's beam
negatives cover at most two of seven constructions consistent with the data, and every one of them has to be
restated. It also hands C16 its real workload, and C11/C13 their next targets.

**Calibration (`--self-test`): four reference constructions, one per failure mode.**

| reference | law | opacity | readable | must |
|---|---|---|---|---|
| KEYSKIP, the coin | pass | **fail** — the reference beam reads it | pass | fail |
| V-DELETE | pass | **fail** — rev2 reads it ([#21](https://github.com/Dukotah/cicada3301/issues/21)), so it is already covered | pass | fail |
| Z4 picker m = 36, no message | pass | pass — there is nothing to read | **fail** — no plaintext exists | fail |
| V-TWOLAYER | pass | pass | pass | **pass** |

Note what that last row means: a passing submission is held to exactly the standard V-TWOLAYER already meets.
That is deliberate — V-TWOLAYER is also C13, and the two challenges are the same gap seen from opposite ends.

> **C17 is open: [#25](https://github.com/Dukotah/cicada3301/pull/25) landed on 2026-12-08.** The C11 hidden-step beam is half of
> stage 2: the reference beam reads V-DELETE 0.00 where rev2 reads it 1.00, so without rev2 this gate
> would credit a construction merely equivalent to one already crossed. If the decoder file is missing
> the checker refuses to run rather than quietly dropping a decoder from the panel; `--rev2-plants 0`
> lets you explore, but a run scored that way does not meet the finish line.

```bash
python challenges/c17_construction_space.py --self-test
python challenges/c17_construction_space.py a.py b.py c.py --plants 40 --rev2-plants 20
```

**Rough cost:** 1–5 M agent tokens to design and defend three constructions. The checker's slow part is the
C11 hidden-step beam. The 19 s per plant we quoted was measured at `BEAM = 320`; the committed decoder ships
`BEAM = 1000`, which its author measured at about 3× the run time (14 → 45 min on the 40-plant C11 run), so
budget roughly an hour or more per construction for a scored run until we re-time it;
`--rev2-plants 0` skips it while you iterate, but then stage 2 is not a test of novelty.

**Your file is not sandboxed here**, unlike C9/C11/C13, because it *is* the plant generator — it supplies the
ground truth the checker scores against, so there is nothing for it to steal and no way to run it at arm's
length. Whether your construction is a cipher is decided by stages 3/3b and by code review.

### C18 — Audit our own nulls *(heavy lift, opened 2026-12-06, [#32](https://github.com/Dukotah/cicada3301/issues/32))*

Every negative in this repository has the same shape: *the real stream sits inside what our null model
produces.* Round 48 / M1 pinned that null down to a single law, with one parameter p0 fixed by LP2's own 86
doublets. **Nobody has ever tested whether LP2 differs from that law in any other way.** If it does, every bar
in the ledger is set against the wrong distribution, and 48 rounds of "inside the null" have to be re-read.

This is the purest form of the doctrine's first rule — aim at the instrument before you aim at the space — and
it is the one audit the maintainers cannot do from the inside, because we chose the nulls.

Exactly two things are already known, and the gate refuses to credit either:

- **the doublet count**, matched by construction (p0 was fitted to it), so a statistic that counts doublets
  cannot pass;
- **T7**, LP2's +0.380 lag-1 gap autocorrelation against ~0 for the law, replicated independently by njloof
  ([#13](https://github.com/Dukotah/cicada3301/issues/13)). A statistic that is T7 in disguise is
  re-discovering a known anomaly, so stage 5 re-runs the whole comparison against nulls rejection-sampled to
  carry T7, and your statistic has to survive it.

**Task:** `statistic(x, page) -> float` (higher = more LP2-like), `plant(seed, page) -> [ints]`, plus
`DIRECTION`, `NAME` and `CLAIM`. The `plant` is the load-bearing part: it is a stream carrying the deviation
you claim to detect, and the checker measures your statistic's power against it, because **a statistic with no
power is not evidence of anything when it comes back quiet.** Both functions run isolated and never see LP2.

Five stages, all of which must hold:

| | stage | bar |
|---|---|---|
| 1 | threshold | calibrated on the coin family at a false-positive rate of `--fpr` (0.01 in a scored run) |
| 2 | cross-family size | ≤ 2 × `--fpr` on **every** other null family: the flat filter, the soft-0.813 surrogates of [#29](https://github.com/Dukotah/cicada3301/issues/29), the pickers at m = 35 and 36, F2 deletion, F3 two layers. A statistic that merely tells the admitted mechanisms apart from each other is not a statement about LP2. The factor 2 is stated slack for the panel's own multiplicity |
| 3 | power vs your own plant | ≥ 0.80 |
| 4 | LP2 flagged | the real stream exceeds the threshold *and* every pooled null draw |
| 5 | survives the T7 nulls | LP2 still exceeds the maximum over `--flukes` nulls that carry T7 ≥ 0.380 by chance |

Before it reports anything, the checker validates its own null generators against the committed
`round48/M1-leak-census/census.json` doublet counts and refuses to run if they disagree. The nulls are the
entire gate here; they do not get to be trusted.

**Finish line:** a statistic passing all five at `--nulls 1000 --flukes 100`. That is a new, measured
difference between LP2 and the law it has been tested against for 48 rounds — flagged to the human oracle
([`liber-primus/HUMAN-ORACLE.md`](liber-primus/HUMAN-ORACLE.md)), never auto-certified.

**And the negative is the point here.** A pre-registered battery of ≥ 20 statistics, every one of which clears
stages 1–3 (so every one of them *would* have seen its own deviation), none of which clears stage 4, says:
**LP2 is matched by the admitted law beyond the doublet count and T7, at measured power over 20 directions.**
No statement of that kind exists in this repo, and it is what would let the ledger's bars be trusted at all.
Run a battery with `--battery a.py b.py ...`.

**Calibration (`--self-test`, 250 nulls per family at seed 4242):**

| reference | stages cleared | dies at | why |
|---|---|---|---|
| the doublet count | 1, 2, 3 | **stage 4** | p0 was fitted to it; LP2 is inside by construction (p = 0.48) |
| T7 itself | 1, 2, 3, 4 | **stage 5** | it is a real anomaly, so it flags LP2 at p = 0.0006 — and then dies on the T7-carrying nulls, which is exactly what stage 5 is for |
| a random statistic | 1, 2 | **stage 3** | no power against its own plant |
| lag-2 equal count, with a lag-2 echo plant | 1, 2, 3 | — | the plant control: stages 1–3 are passable, so a failure there is about the statistic and not a broken gate |

```bash
python challenges/c18_null_audit.py --self-test
python challenges/c18_null_audit.py my_stat.py --nulls 1000 --flukes 100
```

**Rough cost:** the slow part is stage 5's rejection sampling (about 2,200 draws per T7-carrying null). Your
statistic is called once per null draw, so budget for roughly 7,000 calls in a scored run.

---

## Rules that apply to every challenge

- **Check the ledgers first.** Ours (`liber-primus/LEDGER.json`) and njloof's
  ([`docs/LEDGER.md`](https://github.com/njloof/cicada-lp2-sweeps/blob/main/docs/LEDGER.md));
  [`docs/CROSS-LEDGER.md`](docs/CROSS-LEDGER.md) maps one onto the other.
- **Don't tune to the checker's fixed inputs.** C2 and C5 are re-run on inputs you haven't
  seen before we credit them; C8, C9, C11, C13, C17 and C18 are re-run at a sealed seed on held-out text (C5b at a sealed seed), and C7's
  register is checked by a human reading your source and table.
- **A clean negative counts.** If you work a challenge properly and it doesn't go, file what
  you tried; for C6, C13 and C14 a documented failure is a ledger row, and for C13 a *bound* is the result.
- **Page numbers ≥ 50:** read [`liber-primus/data/PAGE-NUMBERING.md`](liber-primus/data/PAGE-NUMBERING.md).
- **Say what tools you used.** Most contributions here are a person plus an AI agent.
- **Your code runs isolated.** Every checker that takes a `.py` runs it in a separate `python -I` child
  process (`challenges/_sandbox.py`) and hands it only what the challenge says you get. C2 and C3 joined
  the others on 2026-12-01; C5 is struck and C5b will take a seed instead of a generator for the same
  reason. Two consequences for you: a crash fails loudly instead of silently falling back to our decoder,
  and we still code-review every crossing, because process isolation is not a trust boundary against a
  program running as the maintainer's own user.

**And one rule on us, added 2026-11-30 after C5.** *No finish line ships here until it has been
calibrated against chance.* C5's gate asked a model to fit seven statistics and beat the flat filter
on an evidence ratio; a tuned four-parameter mechanism met it on 17 of 20 streams where the anomaly it
claimed to explain was pure chance ([#19](https://github.com/Dukotah/cicada3301/issues/19)). A gate that
a false positive can walk through wastes a contributor's week and would have cost us a round. So every
challenge here now owes you the same thing we ask of you: a measured false-win rate on surrogate data,
and a `--self-test` that shows what the gate rejects and why. C13 was the first one built that way, and C5b, C17 and C18 ship with the calibration tables printed in
their sections below; if a
gate does not carry that calibration, **C14 is an invitation to break it.**

## Hall of fame

| who | what | where |
|---|---|---|
| **njloof** | p15 grid closed form: all 16 cells = \|3301 − prime(F+1)\|, Fibonacci F on a spiral from the red 3299 — first complete read of a printed LP2 object | [#14](https://github.com/Dukotah/cicada3301/issues/14), ledger `R45-COMM-P15GRID-CLOSEDFORM` |
| **njloof** | Page numbering from 50 on, traced to the runes-only extraction; book p51 read 92/92 | [#14](https://github.com/Dukotah/cicada3301/issues/14), `liber-primus/data/PAGE-NUMBERING.md` |
| **njloof** | Reproduced T7 with independent nulls; corrected our "doublet-free" mislabel | [#13](https://github.com/Dukotah/cicada3301/issues/13), [njloof/cicada-lp2-sweeps](https://github.com/njloof/cicada-lp2-sweeps) |
| **RETSAM3301** | Separator corrections on seg 8 and seg 40; first image-to-page mapping | [#12](https://github.com/Dukotah/cicada3301/issues/12) |
| **Jben34** | **Crossed C5b** the day it opened: a marginal-likelihood detector that marginalizes the hidden change points separates a session mechanism from chance at **power 0.855, false-win 0.045** over two sealed seeds (state of the art 0.595; the oracle given the true boundaries 0.920). 86 doublet positions do carry the information — a session mechanism for T7 is falsifiable after all | [#30](https://github.com/Dukotah/cicada3301/issues/30), ledger `R48-C5B-SESSION-DETECTOR` |
| **Carcey** | **Crossed C11**, the first outside finish-line win here: an exact hidden-step beam reads V-DELETE and V-SILENT with the key in hand (73/80 and 80/80 over two sealed seeds on held-out text), which reopens the ledger's beam negatives under those constructions | [#21](https://github.com/Dukotah/cicada3301/issues/21) |
| **Carcey** | Broke C5's finish line: a pre-registered false-positive control shows a tuned mechanism meets the gate on chance-T7 streams (reproduced here, 17/20). The doublet positions cannot separate mechanism from chance at n = 86 | [#19](https://github.com/Dukotah/cicada3301/issues/19) |

| **Luxia** (陆夏) | **Crossed C13** (COLLIDE): a jump-stratified rate-distortion Viterbi constructs an independent English plaintext + legal ≤31-jump shift that reproduces C rune-for-rune — confirmed here on two fresh maintainer seeds (0.88, 0.95). **V-TWOLAYER is non-identifiable at L=240** | [#35](https://github.com/Dukotah/cicada3301/pull/35), [#36](https://github.com/Dukotah/cicada3301/issues/36) |
| **Luxia** (陆夏) | **Crossed C9** (V-NULL): an exact algebraic null-filter + joint GP-rune Viterbi reads the rejection loop the reference beam scores 0/40 — 0.88 / 0.95 on two fresh seeds, wrong-key FP 0.00, C3 gates 7/7 | [#37](https://github.com/Dukotah/cicada3301/pull/37), [#38](https://github.com/Dukotah/cicada3301/issues/38) |
| **Luxia** (陆夏) | **Crossed C2**: a Neyman-Pearson LLR short-window recognizer hits 0.62–0.64 TPR@1%FPR (held-out registers 0.82–0.90) against the 0.408 quadgram baseline | [#34](https://github.com/Dukotah/cicada3301/pull/34), [#16](https://github.com/Dukotah/cicada3301/issues/16) |

| **branchjosh-arch** | Resolved the Round 47/48 D/M ambiguity at rune 9877 against the pinned full-res scan: the glyph matches **ᛞ D** (binary-mask IoU **0.931** vs 0.720 for M, threshold-invariant) — confirmed here independently. Canon retained | [#40](https://github.com/Dukotah/cicada3301/issues/40) |

Your name goes here when a checker says you're done and we confirm it.
