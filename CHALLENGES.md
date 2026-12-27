# Challenges — bounded problems with a finish line you can check yourself

**Nobody has solved Liber Primus 2**, and this page doesn't pretend you will this weekend.
What it offers instead is thirty-seven problems you can start today (ten of them whole research rounds, C28–C37) (C5 is struck, C10 retired; C1, C2, C5b, C6, C9, C11,
C13 and C18 already crossed, C16 claimed and running) that each have a **checker you can run**, a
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
| **C1** | Restore relikd's page map — **CROSSED by RETSAM3301** ([#41](https://github.com/Dukotah/cicada3301/pull/41)) | first-time contributors | ~1 hour | `challenges/c1_crossdiff_test.py` | 4/4 tests pass | **4/4**, merged 2026-12-13 |
| **C2** | Recognize plaintext in short windows — **CROSSED by Luxia** ([#34](https://github.com/Dukotah/cicada3301/pull/34)) | ML / stats people | days | `challenges/c2_short_recognizer.py` | +0.05 over baseline on a held-out text | **0.62–0.64** TPR@1%FPR vs baseline **0.408** (held-out registers 0.82–0.90) |
| **C3** | Certify your decoder — **first outside decoder QUALIFIED: y22t19053** *([PR #69](https://github.com/Dukotah/cicada3301/pull/69))* | anyone running sweeps | hours | `challenges/c3_decoder_gates.py` | 7/7 gates | reference beam; **y22t19053's state-merged Markov DAG decoder 7/7 QUALIFIED** (verified here 2026-12-21, `challenges/examples/c3_fast_yao/`); speed claim (946.8x at L = 212) not yet reproduced, ~70x on a quick random-input check, benchmark script requested |
| **C4** | Read a page independently | humans, vision models | ~1 hour per page | `challenges/c4_transcription.py` | a full read of a page nobody has re-read | **1/57** pages |
| ~~C5~~ | Explain the T7 anomaly *(finish line broken; re-specified as C5b)* | modelers | — | `challenges/c5_t7_mechanism.py` | none: the gate is passable on chance streams ([#19](https://github.com/Dukotah/cicada3301/issues/19)) | struck 2026-11-30 |
| **C5b** | Tell a T7 mechanism from T7 by chance *(replaces C5 — **CROSSED by Jben34, two sealed seeds** ([#30](https://github.com/Dukotah/cicada3301/issues/30)))* | statisticians, time-series people | days to weeks | `challenges/c5b_t7_gate.py` | false-win ≤ 0.05 **and** power ≥ 0.80, 200 streams per class | **power 0.855** at false-win 0.045 (free scan 0.595, ceiling 1.00) |
| **C6** | Break one of our closures | red-teamers | varies | your own reproduce command | a plant the row's own code misses | **crossed by RETSAM3301** ([#20](https://github.com/Dukotah/cicada3301/issues/20)): R49-W2 cleaner drops the head of markerless sources, plant missed 0/32 |
| **C7** | Forge a reference corpus *(heavy lift)* | linguists, corpus builders | days | `challenges/c7_corpus_forge.py` | a validated corpus in a register nobody has covered | 6 language families covered |
| **C8** | Score a register the panel can't *(heavy lift)* | NLP / LM people | days to weeks | `challenges/c8_register_scorer.py` | power ≥ 0.80 at 1% FPR on LP2-page windows | panel-R36: 12 registers |
| **C9** | Recover through null insertion *(re-scoped R47-H2)* — **CROSSED by Luxia** ([#37](https://github.com/Dukotah/cicada3301/pull/37)) | search / decoding people | days | `challenges/c9_rejection_loops.py` | C3 7/7 + ≥ 0.80 of V-NULL plants recovered | **V-NULL 0.88 / 0.95** on two fresh maintainer seeds, wrong-key FP 0.00, C3 7/7 (reference beam reads V-NULL 0/40) |
| ~~C10~~ | Attack under shuffled word lengths *(retired pending Round 48)* | — | — | `challenges/c10_shuffled_lengths.py` (instrument only) | none: crossed in-house twice (R47-X1 0.962 at known key; R47-H2 0.88 at unknown key) | not offered |
| **C11** | Decode the constructions the coin hides *(heavy lift)* — **CROSSED by Carcey, two sealed seeds** ([#21](https://github.com/Dukotah/cicada3301/issues/21)) | search / decoding people | days to weeks | `challenges/c11_alt_constructions.py` | ≥ 0.80 of V-DELETE and V-SILENT plants recovered | V-DELETE 73/80, V-SILENT 80/80; V-TWOLAYER still 0/40 |
| **C12** | Reproduce 14 runes with a generator *(heavy compute)* | anyone with GPUs or a cluster | 10²–10⁵ core-hours per target | `challenges/c12_generator_hit.py` | an exact run long enough for your search size (≥ 14) | 8 generators × 2³² seeds: 0 hits, longest run 11; six more families (MT19937, PHP, CPython 3, TeX, pdfTeX, Lua/awk) by y22t19053 ([#70](https://github.com/Dukotah/cicada3301/issues/70)): 0 hits, longest run 10 |
| **C13** | Is V-TWOLAYER readable at all? *(new, from C11's crossing)* — **CROSSED (COLLIDE) by Luxia** ([#35](https://github.com/Dukotah/cicada3301/pull/35)) | information theorists, decoding people | days | `challenges/c13_twolayer_identifiability.py` | ≥ 0.80 of plants read **or** collided | **collided 0.88 / 0.95** on two fresh maintainer seeds → V-TWOLAYER is **non-identifiable at L=240** (reference beam 0/40; free shift costs ~230 jumps vs the truth's ~40) |
| **C14** | Break one of our finish lines *(standing)* | statisticians, calibration people | hours to days | the challenge's own checker, plus your null | a gate met on chance data, false-win rate measured | C5 broken this way ([#19](https://github.com/Dukotah/cicada3301/issues/19)) |
| **C15** | Finish a ledger row *(standing)* | anyone with compute and a day | hours to days each | the row's own `reproduce` + `analysis/handoff/validate_ledger.py` | the row's stated coverage completed, with a plant | 10 `never-run` + 25 `partially-run` rows; 13 are compute-shaped (list below) |
| *C16* | Re-adjudicate the beam negatives under V-DELETE / V-SILENT *(open since 2026-12-08, claimed by Carcey, [#26](https://github.com/Dukotah/cicada3301/issues/26))* | decoding people | days | `challenges/c11_alt_constructions.py` + the ledger's plant sets | every beam negative re-run under both readable constructions | family 1 (R26-C, R37-U1) merged ([#27](https://github.com/Dukotah/cicada3301/pull/27)): 21 of 22 register × construction cells negative as submitted, 1 not covered; ledger row waits on our re-run |
| **C17** | Measure the construction space the negatives do not cover *(heavy lift, [#31](https://github.com/Dukotah/cicada3301/issues/31))* | cipher designers, cryptanalysts | weeks | `challenges/c17_construction_space.py` | 3 inequivalent constructions no committed decoder can read | **provisionally CROSSED by RETSAM3301** ([#31](https://github.com/Dukotah/cicada3301/issues/31)): V-PRODUCT, V-PREFIX, V-INTERVAL pass law, opacity (reference beam), readability and hygiene at two sealed seeds; full rev2 stage at those seeds awaiting independent verification ([#31](https://github.com/Dukotah/cicada3301/issues/31)) |
| **C18** | Audit our own nulls *(heavy lift, [#32](https://github.com/Dukotah/cicada3301/issues/32))* — **bound met by Luxia** ([#44](https://github.com/Dukotah/cicada3301/pull/44)) | statisticians, time-series people | days to weeks | `challenges/c18_null_audit.py` | a statistic separating LP2 from the admitted law, or a 20-direction bound | **bound direction met**: 25/28 and 26/28 pre-registered directions clear stages 1-3 on two sealed seeds (23 on both, ≥ 22 effectively independent), 0/28 flag LP2; discovery direction still open |
| **C19** | **Write a second implementation of a ledger negative** — **CROSSED by branchjosh-arch** *([#45](https://github.com/Dukotah/cicada3301/issues/45), [PR #53](https://github.com/Dukotah/cicada3301/pull/53), follow-up [PR #60](https://github.com/Dukotah/cicada3301/pull/60))* | anyone who can read a spec and write 100 lines of Python | hours to days | `challenges/c19_second_impl.py` | >= 99.5 % agreement with our code on >= 2 targets at a sealed seed, **or** a disagreement that is our bug | **6 of 6 targets reproduced** (four by branchjosh-arch, all six by mak777uh): 64/64 + 64/64 on `R11-N5-NUMBER-CHANNEL` and `R44-W2C6-P49-CLASSICAL` (PR #53), then 64/64 + 64/64 on `R44-W2C2-PAGE-PAIRS` and `R44-W2C2-CANON-AS-KEY` (PR #60), each pair at its own sealed seed (commitment posted first); then all six by **mak777uh** at a fresh seed, 2026-12-22 ([#45](https://github.com/Dukotah/cicada3301/issues/45)); all six rows marked *independently reproduced* |
| **C20** | Break a sealed mock book *(heavy lift, [#46](https://github.com/Dukotah/cicada3301/issues/46))* — **tier 1 CROSSED twice, independently, 2026-12-14** | cryptanalysts, decoding people, anyone with a good idea | days to open-ended | `challenges/c20_mock_book.py` | the full plaintext of one tier (sha256 match) | **tier 1: RETSAM3301 ([#49](https://github.com/Dukotah/cicada3301/issues/49), first by sealed digest, 05:38 UTC) and mak777uh ([#52](https://github.com/Dukotah/cicada3301/issues/52), first open reading, 17:00 UTC)**, one calendar day after opening; tiers 2–3 open, blind baseline still reads 0/3 |
| **C21** | Blind re-solve of LP1 *(calibration, [#47](https://github.com/Dukotah/cicada3301/issues/47))* — **CROSSED by y22t19053** *([PR #54](https://github.com/Dukotah/cicada3301/pull/54))* | decoding people, cryptanalysts | days | `challenges/c21_blind_lp1.py` | all 12 LP1 sections recovered from 60-rune windows with no key material (qualifier: ≥ 80 % at 120 runes) | **12/12 at window 60 on two fresh maintainer seeds, mean LCS 1.000, ~10 s** (also 12/12 at 120 and whole sections); contributor reports 113/113 seeds |
| **C22** | Find T7 on the page *([#48](https://github.com/Dukotah/cicada3301/issues/48); in-house result: no alignment, [`RESULTS.md`](challenges/c22/RESULTS.md))* | humans with the page images, vision models, anyone who reads books | an hour to days | `challenges/c22_t7_location.py` | a boundary type aligning with T7 at Holm-corrected p < 0.01, **or** a complete annotation set and the bound it gives | 0 of 8 types, smallest raw p 0.17 |
| **C23** | Read a running key you don't have *(heavy lift, [#55](https://github.com/Dukotah/cicada3301/issues/55))* — **Tier A + B crossed by y22t19053** *([PR #61](https://github.com/Dukotah/cicada3301/pull/61), graded on fresh tiers)* | decoding people, language-model people | days to weeks | `challenges/c23_running_key.py` | ≥ 60 % of a tier's 25-rune blocks, then a re-run on a freshly sealed tier | **Tier A + B crossed by y22t19053** ([PR #61](https://github.com/Dukotah/cicada3301/pull/61), graded on fresh tiers): A 79.3 %, B 63.7 % (CPU engine); C, D, E not crossed or ungraded; the burned Tier D was resealed 2026-12-20 (v1 VOID). In-house pair beam: A 25 %, B 13 %, C 0 % |
| **C24** | Recover a PRNG past its seed space *(heavy lift, [#56](https://github.com/Dukotah/cicada3301/issues/56))* | cryptanalysts, lattice and GF(2) people | seconds (tier 1) to open research | `challenges/c24_prng_state.py` | a state whose keystream deciphers a tier exactly (hash match), then a re-run | tier 1 (qualifier) crossed in-house in 2.5 s; tiers 2-4 open |
| **C25** | The shortest key *(standing, [#57](https://github.com/Dukotah/cicada3301/issues/57))* — **mock finish line CROSSED by RETSAM3301** | program-search people, anyone with a large model budget | open-ended | `challenges/c25_shortest_key.py` | excess ≥ 20 bits on 3 of 5 sealed mocks; ≥ 30 bits on LP2 is flagged-for-oracle | **3 / 5 mocks crossed by RETSAM3301** ([#57](https://github.com/Dukotah/cicada3301/issues/57)): +2,954 / +1,623 / +811 bits; LP2 board still open, best excess **−4,274.6 bits** (in-house, `V-DELETE + 0 : prime(n)`) |
| **C26** | Find the pad in depth *(heavy lift, [#58](https://github.com/Dukotah/cicada3301/issues/58))* | search and decoding people | days to weeks | `challenges/c26_depth.py` | recall ≥ 0.80 for reuse of ≥ 300 key positions, false-win ≤ 0.05, 40 sealed books | both reference finders 0.00; ceiling 1.00 |
| **C27** | One door *(organizational, standing, [#59](https://github.com/Dukotah/cicada3301/issues/59))* | anyone; several good first issues | an hour per gate to a weekend | `challenges/c27_repo_shape.py` | all eight gates green after merge | 1 of 8 gates green (G7) |
| **C28** | Round 52: Tell M3L from the coin *(armada round, [#82](https://github.com/Dukotah/cicada3301/issues/82))* | statisticians, time-series people | a weekend | `challenges/c28_armada_round.py --round 52` | a separating statistic at power ≥ 0.80 / false-win ≤ 0.05 on sealed plants, or the bound | R51 best: power 0.14 |
| **C29** | Round 53: Finish the exact side-channel; re-score S2 on panel 14 *(armada round, [#83](https://github.com/Dukotah/cicada3301/issues/83))* | anyone with cores (shardable) | 40–600 core-hours | `challenges/c28_armada_round.py --round 53` | remaining generators exact-tested; 44.14 pp of S2 re-scored on bar14; `verify_shard.py` platform fix | 9 generators, 1.32×10⁹ seeds; S2 56 pp on panel-R36 |
| **C30** | Round 54: A register-matched unshuffle statistic *(armada round, [#84](https://github.com/Dukotah/cicada3301/issues/84))* | NLP / sequence people | a weekend | `challenges/c28_armada_round.py --round 54` | in-order vs shuffled at power ≥ 0.80 on LP1-style letter-counted lengths, or the ceiling | near-blind (R51) |
| **C31** | Round 55: The 19 % leak as a pipeline fingerprint *(armada round, [#85](https://github.com/Dukotah/cicada3301/issues/85))* | cipher designers, modelers | a weekend | `challenges/c28_armada_round.py --round 55` | a zero-parameter two-stage pipeline matching leak, D and the difference profile, or the enumerated negative | 17 one-stage encoders: no match (R51-T1) |
| **C32** | Round 56: T7 with fewer parameters *(armada round, [#86](https://github.com/Dukotah/cicada3301/issues/86))* | statisticians, modelers | a weekend | `challenges/c28_armada_round.py --round 56` | model-comparison table with measured power per class **and** `t7_prediction_check.py` shipped | C5b detector for one class; partial-reset lead post-hoc |
| **C33** | Round 57: Re-adjudicate the conditional word-indexed rows *(armada round, [#87](https://github.com/Dukotah/cicada3301/issues/87))* | decoding people | days of CPU | `challenges/c28_armada_round.py --round 57` | 8 rows re-run under both spacings with an arrangement-aware decoder; conditional flag removed | flagged conditional (R51 §3) |
| **C34** | Round 58: The construction axis at scale *(armada round, [#88](https://github.com/Dukotah/cicada3301/issues/88))* | decoding people, anyone with cores (shardable) | a week + donated cores | `challenges/c28_armada_round.py --round 58` | C3-certified multi-construction decoder, its power table, and the R51-D1 families re-run under every readable construction | pieces in `challenges/examples/`; not unified |
| **C35** | Round 59: Every mark on the page, as data *(armada round, [#89](https://github.com/Dukotah/cicada3301/issues/89))* | humans with eyes, vision models | a weekend | `challenges/c28_armada_round.py --round 59` | `data/page-marks.json` by two readers, every class tested as selector and boundary | #33 measured three layers; Tier 3 lanes open |
| **C36** | Round 60: Transcription lineage independence *(armada round, [#90](https://github.com/Dukotah/cicada3301/issues/90))* | vision models, careful humans (shardable by page) | hours per page | `challenges/c28_armada_round.py --round 60` | ≥ 20 pages blind re-read ×2, gpos 9877 adjudicated, A-01/A-02/A-05 written up, `data/TRANSCRIPTION-ERROR-BOUND.md` | C4 at 1/57 |
| **C37** | Round 61: Red team of 52–60 and the consolidated ceiling *(armada round, [#91](https://github.com/Dukotah/cicada3301/issues/91))* | red-teamers | a weekend | `challenges/c28_armada_round.py --round 61` | blind re-derivation report per claim, ceiling and paper rewritten, roadmap for 62–71 | opens when ≥ 6 of 52–60 file |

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

> **Bound direction met 2026-12-13** by Luxia ([#44](https://github.com/Dukotah/cicada3301/pull/44)) on two sealed maintainer seeds: 25/28 and 26/28 directions clear stages 1-3, none flags LP2 (ledger `R49-C18-NULL-AUDIT-BOUND`). A statistic that clears all five stages, the discovery direction, is still open.

---

### C19 — Second implementation

> **Status 2026-12-15: CROSSED (finish line a) by branchjosh-arch.** Their frozen `my_impl.py`
> ([PR #53](https://github.com/Dukotah/cicada3301/pull/53), sha256 `d1b23373…c33b81`, committed as
> `challenges/examples/c19_branchjosh_arch.py`) agrees **64/64 on `R11-N5-NUMBER-CHANNEL` and 64/64 on
> `R44-W2C6-P49-CLASSICAL`** — decrypts rune-exact, scores to 1e-6, zero disagreements — at the sealed
> maintainer seed `6308535895204236419`, whose sha256 commitment was posted on
> [#45](https://github.com/Dukotah/cicada3301/issues/45) before the implementation was frozen. Both ledger
> rows now carry an `independent_reproduction` note. The other four targets remain open to anyone, as does
> finish line (b): a disagreement that is our bug.
>
> **Update 2026-12-20: 4 of 6 targets reproduced.** branchjosh-arch's follow-up
> ([PR #60](https://github.com/Dukotah/cicada3301/pull/60), frozen file sha256 `165d4340…9bc0`, committed as
> `challenges/examples/c19_branchjosh_arch_followup.py`) agrees **64/64 on `R44-W2C2-PAGE-PAIRS` and 64/64 on
> `R44-W2C2-CANON-AS-KEY`** at a second sealed maintainer seed `3338234996335205607` (commitment sha256
> `76f80d28…8cc8bb4` posted on [#45](https://github.com/Dukotah/cicada3301/issues/45) first). Both rows now carry
> `independent_reproduction`. Open at that point: `R11-N1-NUMBER-CHANNEL` and `R26-C-SEMANTIC-SEED-ZOO`, and finish line (b).
>
> **Update 2026-12-22: 6 of 6 targets reproduced.** mak777uh's implementation, posted on
> [#45](https://github.com/Dukotah/cicada3301/issues/45) on 2026-12-16 ([source](https://github.com/mak777uh/cicada3301-lanes/blob/a2beb15/liber-primus/analysis/c19_second_impl_mak.py), sha256 `c4fde543…244760`), agrees on
> **all six targets** at the fresh maintainer seed `2663601287087298200`: 48/48 on `R11-N1-NUMBER-CHANNEL` (its whole
> configuration space) and 64/64 on the other five. The code was already public and frozen when the seed was drawn,
> so no commitment was posted first. It was posted before PR #60 was credited. Only finish line (b), a disagreement
> that is our bug, is still open.

A ledger negative is only as good as the code that produced it, and a lot of that code is shared. In
December an outside audit (PR [#39](https://github.com/Dukotah/cicada3301/pull/39), mak777uh) found three
real defects in our instrument: an escalation gate nothing could reach (`score >= 5.0` on a score that is
always negative), the King James Bible used as the key where the solved pages were meant, and trial-division
primes under a sweep. RETSAM3301 ([#20](https://github.com/Dukotah/cicada3301/issues/20)) found a cleaner that
silently dropped the first 5% of markerless sources. Each of those sat under negatives we had written down as
closed. We fixed them in c1be92b. The way to find the next one is not to read our code harder; it is to write the
same computation again, from the description, and see whether the two agree.

**Task:** pick a target row, read its spec in `challenges/c19/specs/<row_id>.md` (and `_COMMON.md`, which
defines the alphabet, the ciphertext and the score), and write `run(row_id, keys, ciphertext)`. It returns, for
each key, the decrypt the spec describes and its score. Do **not** read our code for that row; the point is that
you did not. Raise `NotImplementedError` for rows you skip.

Six targets, chosen because each has committed code, a cheap per-key computation and a key space big enough that a
fresh random draw means something:

| row | what it computes | key space |
|---|---|---|
| `R11-N1-NUMBER-CHANNEL` | cumulative-gematria feedback autokey over the 12,956-rune stream | 48 configs |
| `R11-N5-NUMBER-CHANNEL` | totient-ladder keystreams (phi, phi-phi, Carmichael, running sums), additive offset | 8 gens x 2 x 29 |
| `R26-C-SEMANTIC-SEED-ZOO` | the prime / totient / prime-totient generators, start up to 19,999 | 3 x 20,000 x 2 |
| `R44-W2C6-P49-CLASSICAL` | reverse, negate and periodic additive key (k = 1..3) on page 49 | 4 x 29^k |
| `R44-W2C2-PAGE-PAIRS` | one unsolved page as a running key over another | 55 x 54 pairs x 2 x 3 x 3 x offset |
| `R44-W2C2-CANON-AS-KEY` | the whole canon as a running key over one page | 55 x 3 x 3 x ~13,000 offsets |

```bash
python challenges/c19_second_impl.py --self-test                      # our reference, and what it must catch
python challenges/c19_second_impl.py --list                          # targets and their specs
python challenges/c19_second_impl.py my_impl.py                      # all six, 64 random keys each
python challenges/c19_second_impl.py my_impl.py --targets R11-N5-NUMBER-CHANNEL --keys 64 --seed <maintainer seed>
```

**Check:** each run draws a fresh random subset of each target's key space from `--seed` (64 random bits if you
give none; it is printed). The checker runs **our** committed code for those keys, runs your file in the
`python -I` sandbox, and compares: decrypts must match **exactly**, scores to **1e-6**. It prints the agreement
rate per target and lists every disagreement with the key and both outputs. Your source is refused if it
imports anything but the standard library, numpy, scipy, sympy, numba or gmpy2 (so no repo modules), uses
`importlib`, `exec`, `eval`, `compile` or `subprocess`, touches `sys.path`, or names a path into
`liber-primus/analysis`, the ledger or `challenges/`. It may read the public data files the specs name.

**Finish line:** either of

- **(a)** at least **99.5 %** agreement on **at least two** targets, with no disagreement on any target you
  attempted, at a seed we choose (we post `sha256(seed)` first). At the default 64 keys this means zero
  disagreements; one miss is 98.4 %. Result: the rows are marked *independently reproduced* in the ledger, with
  your name and the commit of your implementation.
- **(b)** any disagreement that, on our adjudication, is a bug in **our** code (or in the row's description). That
  is a crossing with credit, as for #39, whether or not you reach (a).

Exit codes: `0` for (a), `2` with "DISAGREEMENT - submit for adjudication" when any key disagrees, `1` for
everything else. Disagreeing is not a failure: it is the thing we are asking for. But check the spec first, and
say in your submission which of three it is: you misread the spec (not a finding), the spec is ambiguous or wrong
(a spec fix and a ledger note), or our code does something the spec does not say (a finding).

**Calibration (`--self-test`).** A reference implementation written from the specs alone,
`challenges/examples/c19_reference_all.py` (standard library only, no repo imports), must agree with our code on
all six targets. A copy of it with one deliberate off-by-one per target (the autokey's running sum fed from the
wrong rune, the prime index shifted by one, the totient start moved by one, the key column phase, the key offset,
the shift) must be caught on its own target. At the time of writing the reference agrees on 6 of 6 targets and
6 of 6 mutations are caught, so a bug of that size cannot hide in a 64-key draw. What the check does **not**
show: that our code is right where the spec and our code both inherit the same misreading of the ledger row. A
second implementation shares your assumptions with its author. That is why the specs are short and public:
disputing one is also a contribution.

**What it does not cover.** Each target compares the *decrypt and the score* for a key, not the adjudicator, the
null or the beam search that ran above them. The scorer is the plain quadgram mean, because that is specifiable;
the panel-R36 adjudicator used by the Round 44 lanes is not part of this target and is a candidate for a later
one. R26-C is the generator layer only (not the skip-aware decode, which the lane used).

**Before you start:** read `challenges/c19/specs/_COMMON.md` (ten minutes), then one row's spec. `--keys 8` is
enough to find most spec misreadings. Rough cost: 0.2-1 M agent tokens for a first target, a few seconds of CPU per
checker run, under 1 GB of memory.

**What a crossing changes:** the ledger rows it covers gain an `independent_reproduction` note naming the
implementer and seed. A disagreement that is our bug reopens every row that shares the code, and goes to C15.

---

### C20 — Break a sealed mock book *(heavy lift, opened 2026-12-13; **tier 1 CROSSED 2026-12-14**)*

> **Status 2026-12-15: tier 1 was crossed twice, independently, one calendar day after opening.**
> **RETSAM3301** (+ Dingzhen, [#49](https://github.com/Dukotah/cicada3301/issues/49)) crossed first: at
> 05:38 UTC they posted a sealed digest, sha256 of `C20-T1/RETSAM3301/2026-12-14:` + the canonical
> two-digit stream, deliberately withholding the plaintext; verified here 2026-12-15 against the confirmed
> plaintext — exact match, so they held the committed answer at that timestamp. **mak777uh**
> ([#50](https://github.com/Dukotah/cicada3301/issues/50) → [#52](https://github.com/Dukotah/cicada3301/issues/52))
> posted the first open reading at 17:00 UTC: `tier1_read_full.txt`, run here through the committed checker —
> 1,881 runes, 19/19 blocks, **FULL MATCH**, exit 0. Both pipelines recovered the period-8 key (it spells
> **MARIGOLD**, rotated) and the 8 spliced interrupters with no key material and no construction details
> beyond "published family". Ledger row `R49-C20-TIER1-CROSSED`; the reveal record is
> [`challenges/c20/TIER1-REVEAL.md`](challenges/c20/TIER1-REVEAL.md) (generator source + nonce'd parameters
> follow from the machine that sealed them). **Tiers 2 and 3 are open and untouched**, and they are where
> the question now lives: tier 1 says a *published* family of LP2's shape falls in a day; what does LP2
> have that tier 1 did not?

Every other challenge here hands you the construction family. C11 says "the encipherer deleted runes", C9 says
"the encipherer inserted nulls", C17 asks you to *invent* the family. Real Liber Primus 2 hands you none of that:
it hands you 12,956 runes and nothing else. So the question the whole programme rests on has never been asked in
the form we'd need it: **given only a ciphertext that looks like LP2, can any of our tools, or yours, get the
plaintext out?** Ledger row `H-01` named the idea (a mock book with a known answer) and never ran it. This is it.

We made three ciphertexts of 1,500 to 2,000 runes each, shaped like LP2 pages: Gematria Primus runes, word marks
(`-`), sentence marks (`.`), line breaks (`/`), page breaks (`%`), a doublet rate in LP2's range (0.66 % to
0.85 %; LP2 is 0.66 %), and a few spliced `ᚠ` interrupters that do not advance the key, as on the solved pages.
Each has a secret construction and a secret key, and a plaintext that is lightly edited public-domain English
that is **not** in this repository. We committed to the plaintexts by hash before publishing anything. Nobody,
us included, can move the answer now.

| tier | what we tell you | what we don't |
|---|---|---|
| **1** | the construction comes from a **published** family: a periodic-keyword Vigenere cipher, run through the LP2 doublet filter, with F interrupters | the keyword, and the exact filter |
| **2** | the construction is a member of **C17's known construction space** | which one, and where the key comes from |
| **3** | the construction is **not on any list we have published**; it is hand-plausible for 2013-era Cicada and keyed from something a solver could in principle find | everything else |

All three plaintexts are English (the register is a clue, not a secret: it is the one we can score).

**Task:** produce the plaintext of a tier. Any method. The ciphertext is `challenges/c20/tier{1,2,3}.txt` in the
transcription format of `liber-primus/data/krisyotam_runes.txt`.

**Check:**

```bash
python challenges/c20_mock_book.py --tier 2 --plaintext my_reading.txt     # runes or Latin letters
python challenges/c20_mock_book.py --self-test                            # no private files needed
```

The checker normalizes your text (runes as they are; Latin letters through the repo's own transliteration, one
word at a time, so a digraph never straddles a word), hashes it, and tells you whether the **whole** plaintext
matches and how many of your **100-rune blocks** match a committed block. The commitments are in
`challenges/c20/COMMITMENTS.json`: plaintext = Gematria Primus rune indices 0 to 28, each as two ASCII decimal
digits, concatenated, SHA-256 of that string; blocks are runes `[100b, 100b+100)` of the same string. Per tier the
block hashes sit among random decoys in a sorted set of 30, so the plaintext length is not given away. We also
commit to the SHA-256 of the private generator source, the SHA-256 of each tier's parameters (with a private
128-bit nonce), and the date. Exit `0` = full match, `2` = at least one block, `1` = none.

**Finish line:** the **full plaintext of one tier**, hash matched. The plaintext of a tier is the rune string its construction actually enciphered and printed (if a construction discards plaintext runes, the survivors). Partial-block matches are not a finish line;
we note them on the board by tier and method, because a method that reads half a tier is information about
where the cipher stops being readable. Per tier: the first to cross gets credit in the ledger, the hall of fame
and the reveal.

**What a crossing changes:** a crossed tier 1 or 2 means a decoder was built that reads an LP2-shaped cipher it
was not told the construction of, and the open question becomes what LP2 needed that the tier did not. A crossed
tier 3 would be the first end-to-end evidence that this class of cipher is breakable blind at all. **If nobody
crosses tier 2 or 3**, that is the honest outcome we are most prepared for: it bounds what our tools and yours
can do against a cipher of LP2's shape with the construction withheld, which is a better statement of the
programme's reach than another negative that assumed the construction.

**Reveal policy:** a tier is revealed (generator source, secrets, plaintext, construction) when it is cracked and
the method has been reviewed, or **12 months after 2026-12-13**, whichever is first. Anyone can then verify
that the generator's hash, the tier's file hash and the plaintext hash all match what was committed on the
opening date. Until then the generator and secrets exist only on the maintainer's machine.

**Calibration (the rule on us):** the gate is a hash comparison, so its false-win rate is 2^-256 per attempt,
not something to tune. `--self-test` builds a synthetic tier at run time and shows what the gate does: a full
match exits `0`; one wrong rune fails the full hash and still credits the other blocks (exit `2`); one inserted
rune destroys every later block (so partial credit means *aligned* partial credit); unrelated text exits `1`;
runes, Latin, case and punctuation normalize to the same plaintext. It also checks the published tier files and
commitments against each other. What a hash cannot guard against is a plaintext found by *other* means than
breaking the cipher, e.g. searching a text archive for the passage; the plaintexts are edited (about one word in
ten dropped and one pair in twelve swapped) so that search does not match.

**Before you start:**
- This is C0 with a ground truth. You are not asked to solve LP2, and nothing here tells you anything about LP2's
  plaintext. What it measures is your tool.
- The first thing to read is what the ledger has already shown about instruments that assume a construction:
  [`AGENTS.md`](AGENTS.md) section 1 and rows `L7-B-BEAM-ENVELOPE`, `R48-M1-C11-ALT-CONSTRUCTION-BASELINE`, `H-01`.
- The decoders already committed (`c3`/`c9` reference beam, `examples/c11_beam_hidden_rev2.py`,
  `examples/c9_vnull_luxia.py`) all take a key as input. None of them takes a ciphertext alone. Recovering the
  key, not applying it, is the heavy part of tiers 2 and 3.
- No sandbox: this is pure analysis, so `c20_mock_book.py` takes a plaintext, not code. Say which tools you used.
- Don't submit guesses to probe the hashes. The checker prints nothing but how many of your blocks match, but a
  determined prober who learns a block matches has learned that block's plaintext. We will not pretend that is
  not information; it is credited as what it is (a partial block), not as a crossing.

**Baseline (blind, run in-house 2026-12-13, `python challenges/examples/c20_baseline.py`):**

| attacker (maintainers, 2026-12-13) | tier 1 | tier 2 | tier 3 |
|---|---|---|---|
| C3 reference beam handed each of the 41 `data/keys/thematic.txt` words as a repeating key (first 120 runes), best English score per quadgram; noise is below -6 | -6.76 no read | -6.81 no read | -6.95 no read |
| every committed decoder that reads a ciphertext without a key | none exists | none exists | none exists |
| family-aware key scans we are not publishing (they would name the families), 40- and 120-rune windows, replication required across windows | **not located** | **not located** | **not located** |

Read this honestly. The first row is a floor: no committed tool reads a tier blind, which is what we expected. The
third row is the finding that sets the difficulty: **our in-house family-aware scans do not locate tiers 2-3; the
dictionary baseline does not read tier 1.** The scans cover every key text in this repository as a running key at
every offset, every word in the repository's keyword lists as a repeating key at every phase, and prime-derived
and totient-derived streams (with every affine re-labelling) at every start, and a candidate counts as located only
if it replicates across windows. (An oracle scan that is told tier 3's exact construction family does find its key, as it should: that tier is crossable by someone who guesses the family, and not by a scan of what we already hold.) Tiers 2 and 3 were deliberately made so that no key material in this repository
and no standard arithmetic stream is the key. That is the point: C20 measures what our search space misses, so
a tier that our own search space finds would measure nothing. Tier 1 is a published family with a keyword outside
every list we hold. Our own baseline does not read it either, and it is the only tier where a cleverer attack
on a *known* construction is the whole question.
The tiers are ordered by how much we disclose, not by how hard they are.

---

### C21 — Blind re-solve of LP1 *(**CROSSED 2026-12-15**)*

> **Status 2026-12-15: CROSSED by y22t19053** ([PR #54](https://github.com/Dukotah/cicada3301/pull/54),
> `challenges/examples/c21_blind_yao/`). Graded here on two fresh maintainer seeds outside the
> contributor's reported set: **12/12 recovered at window 60 on both, mean normalised LCS 1.000, 9.6 s
> wall-clock** of the 900 s budget; the 120-rune and whole-section tiers are also 12/12. Anti-cheat scan
> clean, code reviewed (generic search only: 58 affine maps, keystream families over swept offsets,
> Vigenère period 2–16 by cycle DP + 4-gram ascent + word-snap polish; LM built from 23 Gutenberg
> classics shipped in-directory). Ledger row `R49-C21-BLIND-LP1`. **What it changes:** the standing
> caveat that no pipeline had ever re-derived Cicada's own methods blind is closed — LP1's four method
> classes are fully recoverable from 60 unlabelled runes. The LP2 negatives can no longer be discounted
> on "the tools were never calibrated end-to-end"; whatever LP2 is, it is not merely *unattempted*.

Every LP2 negative here rests on pipelines that were validated by being **handed the answer**:
`tests/validate.py` gives the Vigenère key (DIVINITY, FIRFUMFERENFE) and brute-forces only shifts, and the
AN-END anchor is handed the φ(prime) stream. Nobody had shown the same tooling can rediscover Cicada's *own* methods
from the ciphertext alone (we searched `LEDGER.json` for blind / LP1 / solved / holdout rows: R45-W1-BOUNDARY-LEAKAGE,
R44-R1-SEVENGRAM and R45-S1-CANON-ERROR-RATE are about spaces, key resets and transcription; none is an end-to-end
re-solve). If a pipeline cannot find LP1 with no key, its LP2 negatives are weaker than we claim. This is the
calibration on real Cicada-made ciphertext.

**Task:** you get the ciphertext of the **12 solved LP1 sections** (plain shift, atbash + shift, Vigenère with a keyword and
F-rune interrupters, and the φ(prime) stream), as unlabelled rune-index lists in an order shuffled from the seed, with
section boundaries given. No titles, no page numbers, no method. Submit a **directory** holding `solve.py` with

```python
def solve(sections: list[list[int]]) -> list[list[int] | None]   # one list of rune indices (0-28) per section, or None
```

```bash
python challenges/c21_blind_lp1.py --self-test                          # oracle 12/12, do-nothing 0, cheats rejected
python challenges/c21_blind_lp1.py challenges/examples/c21_baseline     # the in-house baseline, window 60
python challenges/c21_blind_lp1.py challenges/examples/c21_baseline --window 120
python challenges/c21_blind_lp1.py my_dir --seed <maintainer seed>
```

**Rules, in the checker's own words.**

* **Isolation.** `solve` runs once in a `python -I` child (`challenges/_sandbox.py`) with a **wall-clock budget of 900 s**
  for the whole call, one process. An audit guard denies it any repo file outside its own directory (so no
  `SOLVED-PAGES.json`, no `lp`, no `skipdecode`), the network and subprocesses.
* **No key material.** Before it runs, every file in your directory is scanned. Rejected: the keywords DIVINITY,
  FIRFUMFERENFE or CIRCUMFERENCE in any `.py` file in any case, split, runic or respelled form; any integer or rune
  literal equal to those keys' gematria forms (6 in a row) or to 12 runes of LP1 ciphertext (a lookup table); **any
  file with ≥ 25 exact characters of LP1 plaintext** (A-Z folded, K=C V=U Z=S Q=C); imports outside numpy and the standard
  library list in the checker, or `eval` / `exec` / `getattr` / `__import__`-style escapes.
* **Generic corpora are allowed**, but a wordlist, quadgram table or language model must ship as a file inside your
  directory, so the overlap scan can read it. Keeping LP text out of it is your job. Generic arithmetic keystream
  *families* (primes, totients, polynomials, Fibonacci) are allowed; a constant that exists only because of an LP1 page is not.
* The scan and the guard are not a proof. Every crossing is code-reviewed before credit.

**Windows.** LP2 negatives were certified at L = 120 and 240, so the scored run (`--window 60`, the default) cuts every
section longer than 60 runes to a seeded random window: key phase, keystream start and F positions are unknown, as they would
be for an LP2 page, and the input differs per seed. `--window 120` is the **qualifier tier**; `--window 0` gives whole sections.

**Check:** per section, normalised LCS against the plaintext the published method yields (F interrupters removed) ≥ **0.90**
= recovered. The report gives recovered / total, the same **per method class** (so you can see which of Cicada's methods a
pipeline can and cannot find) and every section's LCS (the partial board).

**Finish line:** at `--window 60` on a sealed seed, **all 12 sections**, then code review. At `--window 0` or ≥ 100, ≥ 80 %
(10 of 12) is the **qualifier**: a pipeline that misses it cannot claim its LP2 negatives were tested by a decoder that
sees Cicada's own methods. The qualifier is not open: the in-house baseline already clears it, so the original "80 % blind"
line is met in-house and the open line is the harder one.

**The baseline (current best).** `challenges/examples/c21_baseline/` is deliberately plain: shift and atbash with a quadgram
gate; a stream stage over generic sequences with greedy F-interrupter decisions; Vigenère by lag-coincidence key length,
column-frequency initial key and quadgram hill-climb with F toggles; a found key tried at every phase on the sections still
unsolved. It runs in 5–25 s and finds a length-13 key blind. Four seeds each:

| window | recovered / 12 | plain shift | atbash + shift | Vigenère + F | φ(prime) stream |
|---|---|---|---|---|---|
| whole sections | 11, 11, 11, 11 | 20/20 | 12/12 | 8/12 | 4/4 |
| 120 (qualifier) | 12, 11, 11, 11 | 20/20 | 12/12 | 9/12 | 4/4 |
| **60 (open)** | 11, 10, 10, 10 | 20/20 | 12/12 | 8/12 | **1/4** |

What this says: on LP1 the generic tools are enough, which is evidence for, not against, our LP2 negatives *for the method
families LP1 uses*. What the baseline misses is informative: Vigenère with interrupters when the key search lands in a local
optimum, and any arithmetic stream whose **start offset is unknown** (it only tries offset 0). Both are conditions an LP2 page
would impose.

**Before you start.** Caveats we want you to know: (1) the stream family list in the baseline was chosen knowing Cicada's lore
("the primes are sacred, the totient function is sacred"), so a stricter blind reading scores it lower on that class; (2) the 12
sections are all classical, so passing says nothing about OTP-class ciphertext; (3) the shuffle alone is weak sealing, and the
seeded windows are what stop a ciphertext fingerprint from carrying over between seeds; (4) the truth (`c21_lp1_truth.json`) is in
the repo, so the plaintext-overlap scan is what keeps it out of submissions, and code review is the backstop. **What a crossing
changes:** it adds a *blind* qualifier to the recovery side of `L7-B-BEAM-ENVELOPE`, and a pipeline that passes the 120-rune tier
is the one future ledger negatives should cite.

---

### C22 — Find T7 on the page *(opened 2026-12-13)*

C5b asked for an instrument that tells a hidden-session mechanism for T7 from chance, and
Jben34 built one. That makes a question we have been unable to put sharply finally
falsifiable: **if T7 is a session, where does it start and stop on the physical book?** A
slip-rate change that begins on a page turn, a new section, a lattice or a red run is a
statement about how the ciphertext was produced; one that begins in the middle of a line is
a statement too.

The in-house run says: **not at any of the eight boundary types we could annotate.** The
four bounding doublets (cuts 2740, 3140, 3852, 4389; gaps 400 / 712 / 537) fall mid-page on
book pages 11, 12, 16 and 18. PAGE, RED, LATTICE, SECTION, NUMERAL and DROPCAP are all at raw
p between 0.33 and 0.91 and the best of the eight is 0.17, and every Holm-adjusted p is 1.0.
That is a real null with measured limits, and the limits are the challenge: LINE and SENTENCE
are too dense to say anything, LATTICE, SECTION, NUMERAL and DROPCAP are too sparse, and every
annotation except red ink comes from **one** transcription lineage.

**Task:** extend what the checker can see. Two routes, either counts.

1. **Annotate.** Read a page's physical structure from the image
   (`liber-primus/data/relikd/p<N>.jpg`, after `python liber-primus/data/fetch_sources.py`) *without
   looking at our map first*: where each printed line starts, where each sentence separator, lattice,
   ornament, numeral and red run sits, as cuts (cut `c` is immediately before rune `c` of the stream; the
   page starts are in `challenges/c22/stream_map.json`). Two independent readers agreeing, as in C4, is
   the bar. A disagreement with our map that you confirm with a pixel crop is a data correction and a
   ledger row of its own.
2. **Propose a type.** A new physical boundary type nobody has tested (an ornament class, the p15 grid
   cell edges, a margin feature, an ink or paper change, a bundle seam). Write the rationale **before**
   you look at where T7 is, with the provenance of every cut.

```bash
python challenges/c22_t7_location.py --self-test                # the checker's own calibration
python challenges/c22_t7_location.py --real                     # the registered family, real data
python challenges/c22_t7_location.py --register mytype.json     # name, rationale (>= 80 chars), provenance, cuts
python challenges/c22_t7_location.py --real                     # now with your type in the family
```

**Check:** the statistic is the mean circular distance from the four T7 edges to the nearest cut of the
type; the null is the same pattern at all 12,956 circular shifts (exact, no seed, nothing to tune); p is
Holm-adjusted across the **whole family**, and **every type ever registered stays in it, whether or not it
worked**. That last rule is the guard against forking paths: you can propose as many types as you like,
and each one raises the bar for all of them. The output also tells you whether your type can reach the
bar at all (`p_min_attainable` x K), so you do not spend a day on a boundary set that is too sparse or too
dense to ever tell. The preregistration is in the checker's docstring and its edge definition is fixed,
so the checker will not change under you; a maintainer re-runs at the final family before crediting.

**Finish line:** either

- a registered type with **Holm-adjusted p < 0.01** over the final family. That is a physical feature of
  the book that T7's session boundaries are tied to; it goes to the human oracle
  ([`liber-primus/HUMAN-ORACLE.md`](liber-primus/HUMAN-ORACLE.md)) and reopens the T7-mechanism lane. Or
- a **complete annotation set**: every page of the stream annotated by two readers for at least line
  starts, sentence separators, lattices, ornaments, numerals and red runs, with no registered type
  reaching Holm p < 0.01. State the bound it gives (`challenges/c22/null_quantiles.py` prints, per type, the mean edge
  distance an alignment would have needed; the real run prints the one observed). That retires physical coincidence for T7
  at the stated resolution, which is a ledger row, not a shrug.

**Before you start:**

- This test sees **doublet sites**, not rate change points. C5b showed that positions at n = 86 carry
  limited information about where a rate changes, so a real session boundary can sit anywhere in the
  interval between two doublets. A boundary type that aligns "within 100 runes" and one that aligns "to
  the rune" are different claims; say which you are making. We pre-registered the sites and are not
  adding a tolerance after the fact.
- Dense types (line starts, sentence separators) are weak instruments: even a perfect plant cannot reach
  alpha on a 22-rune lattice. If you annotate lines, the interesting thing is a **subset** you can justify
  in advance (for example, lines that begin a new ink or a new section), not all of them.
- Do not tune cuts to T7. A type whose rationale is dated after the T7 edges were visible to its author is read by a
  maintainer, and the registry's order and sha256 are the record of what was registered when.
- If your type is correlated with rune content (anything derived from the runes themselves), the shift null
  is the wrong null; say so in the rationale and we will rerun it under the C5b session-model nulls.
- Say which tools you used. A vision model reading the images is welcome; two *different* models count as
  two readers only if neither was shown the other's output.

**Calibration (`--self-test`, fixed seeds):**

| reference | result |
|---|---|
| T7 pattern planted exactly on synthetic page-break cuts | detected 50/50 at Holm p < 0.01 |
| the same pattern at a random position, per type at raw p < 0.05 | 0.0454 (band 0.0385-0.0615) |
| random position, family-wise at Holm p < 0.01 | 2 of 300 |
| a dense lattice (spacing 22), pattern snapped exactly onto it | never reaches raw p < 0.01 (0/40) — labelled underpowered |

**Rough cost:** the checker runs in a second. The cost is the annotation: about an hour per page
with the image open, and two readers.

---

## Five harder ones (opened 2026-12-14)

Outside contributors now arrive with frontier models and real compute: C2, C5b, C9, C11, C13 and C18 each fell
within days of opening. C23-C26 are built to take serious compute, and each one aims at a **solve path**. A crossing
gives an attack that we then run on LP2 itself. If nobody crosses, the measured bound replaces a stack of
narrower negatives:

| | the solve path it opens | what a crossing (or a measured bound) replaces |
|---|---|---|
| **C23** | the key is a text we never held | ~10 named-text running-key rows (R12-C2, R26-B, R40-C1, R42-C1/C3 ...) |
| **C24** | the key is a generator with a big state | seed-space-bounded sweeps (R8 SEED, R19-G1, R32-R38 orbits, M1 8 x 2^32, R49 PHP) |
| **C25** | the key is a short formula, as LP1's φ(prime) was | per-family arithmetic sweeps (B-03, C21's stream class) |
| **C26** | the pad, or part of it, was reused | page-pair and page-reset tests (R44-W2C2, the R39 page reset) |
| **C27** | every contributor's agent stops burning its budget on navigation | n/a: this one is housekeeping, and we want it back as PRs |

Every one shipped with its `--self-test` and a calibration measured before publication (the rule on us, below).
The build record and the draft they came from are in [`challenges/drafts/C23-C27-DRAFT.md`](challenges/drafts/C23-C27-DRAFT.md).

---

### C23 — Read a running key you don't have *(heavy lift, opened 2026-12-14, [#55](https://github.com/Dukotah/cicada3301/issues/55); **Tier A + B crossed 2026-12-20**)*

> **Status 2026-12-20: Tier A + B crossed by y22t19053 (PR #61, graded on fresh tiers).** We re-ran the
> contributor's CPU wfst engine (`--engine wfst-cpu`) on **freshly sealed maintainer tiers**: **A 111/140 blocks
> (79.3 %)**, **B 93/146 (63.7 %)**. B is the headline: a blind decoder reads an English running key under
> keyskip at LP2's strength without the key text. Not crossed: **E** on the CPU engine (17/134; the full neural
> engine is ungraded); **C** ungraded (4/134 partial on the original sealed tier; V-DELETE is still the wall);
> **D** ungraded, and the original **sealed Tier D is burned**: its key text is inside the contributor's Latin model
> bundle (word-pair coverage 0.953 against 0.21–0.34 for Latin texts outside it), ~~so it must be **resealed** before
> anyone's D read counts~~ **resealed 2026-12-20** (see "Tier D reseal" below). PR #61 merged 2026-12-21 after review: the solver is in `challenges/examples/c23_running_key_yao/`, with Tier A + B readings only and full Gutenberg manifests. Ledger `R49-C23-BLIND-RUNNINGKEY-KEYSKIP`; the
> text-specific running-key rows (R12-C2, R26-B, R40-C1-INCONCLUSIVE-R35, R42-C1, R42-C3) are marked reopened under
> keyskip until the decoder is run over LP2. The A/B reveal follows the reveal policy below.

> **Tier D reseal (2026-12-20).** `challenges/c23/tierD.txt` is now **tier D v2**: same construction (English
> plaintext, Latin key, keyskip), a **new private 128-bit nonce**, and a new plaintext text and Latin key text, neither in
> this repository; the key text scores **0.283** word-pair coverage against the contributor's Latin model
> (`c23_wfst_latin_clean_v2.bin`; the used key window 0.298), inside the 0.21–0.34 range of Latin known to be outside
> it (the burned v1 key: 0.953). 3,298 printed runes. Its record in `COMMITMENTS.json` (`tiers.D`) carries its own seal
> date, generator sha256, construction-module sha256 and `params_sha256` (**`fed8b350...`**, nonce inside), plus
> `"supersedes": "D-v1"`. The v1 tier is **VOID, not deleted**: its ciphertext is kept byte-identical as
> `challenges/c23/tierD-v1-VOID.txt` and its full commitment under `void_tiers["D-v1"]` (status, date, reason), so a
> v1 read can still be verified against it, but it is not graded. A D read counts only against v2. One caveat we can
> measure but not remove: the contributor's English model saturates English word pairs (0.85–0.91 for every English
> text tried, in-model or not), so the same test cannot clear the **plaintext** text against it; the plaintext was
> chosen from outside the repo and outside every tier used so far.

Every running-key negative in this repo names its text: R12-C2's esoteric texts, R26-B's 33 keytexts,
R42-C1/C3, R44-W2C2. None says anything about a text we never held. When plaintext and key are both natural
language, `c = p + k (mod 29)` is a sum of two streams with strong statistics, and a decoder that models both can
pull them apart without the key text (Viterbi over pairs of language-model states; Griffing 2006). LP2 adds the
**doublet filter**: a would-be doublet makes the encipherer skip key characters (keyskip) or the cipher loses runes
(V-DELETE). Carcey's hidden-step beam (C11) handles that **with the key in hand**. C23 asks for it with **neither
stream known**.

**What you get.** `challenges/c23/tier{A..E}.txt`, 3,025 to 3,336 printed runes each (tier D resealed 2026-12-20; the void v1 D had 2,811), LP2 transcription format
(`-` word and `.` sentence, which are the plaintext's boundaries; `/` line; `%` page; `#` lines are a header note).
Plaintext and key are **different** public-domain texts, neither in this repo, lightly edited as in C20. Sign
`c = p + k mod 29`, Gematria Primus, letters only in the key.

| tier | plaintext | key | construction |
|---|---|---|---|
| **A** | English | English | none (classical running key; the **qualifier**) |
| **B** | English | English | keyskip at LP2's strength (`EXACT_SUPP` 0.807; prints 0.59 % doublets) |
| **C** | English | English | V-DELETE: strict filter, then each cipher rune deleted (with its plaintext and key symbol) with p = 0.187 |
| **D** | English | **Latin** | keyskip (**v2**, resealed 2026-12-20; v1 VOID) |
| **E** | English | English, **KJV register** | keyskip, plus null **F-interrupters** (~2 per 100 printed runes) |

**Interrupters (tier E), LP1's rule:** an extra ᚠ printed inside a word, not enciphered, consuming no key symbol,
carrying no plaintext, never next to a printed ᚠ. Not every ᚠ is one.

**The plaintext** is the rune string actually enciphered and printed: for C the survivors of the deletion, for E
the plaintext without interrupters. It always has exactly one rune per enciphered printed rune.

**Task:** recover the plaintext of a tier. Any method, any model, any hardware. The recovered key is not graded,
but it is the evidence that your decode is not the language model talking to itself, and we will ask for it.

**Check:**

```bash
python challenges/c23_running_key.py --tier B --plaintext my_reading.txt       # runes or Latin letters
python challenges/c23_running_key.py --dev-tier B --seed 7                     # unsealed practice tier
python challenges/c23_running_key.py --dev-tier B --seed 7 --plaintext r.txt   # score it locally
python challenges/c23_running_key.py --self-test
```

Commitments (`challenges/c23/COMMITMENTS.json`): SHA-256 of the whole plaintext (C20's serialization), plus one hash
per **25-rune block**, computed as SHA-256 of `"C23|<tier>|<b>|" + block`. Because the block index is inside the hash,
a block counts only at its own position, and only once. The real hashes sit among decoys in a sorted set of 180.
Also committed: the generator's SHA-256, the construction module's SHA-256, per-tier parameter hashes with a private
128-bit nonce, a salted hash of each tier's real block count, and the date. The plaintext length is no secret: it
equals the printed count for A-D and is at most that for E. So the checker reports matched blocks over
ceil(printed / 25), which is exact for A-D and a lower bound for E. Exit `0` = full match, `2` = ≥ 60 % of blocks,
`3` = some blocks, `1` = none. Submitting the key stream earns nothing.

`--dev-tier` builds unsealed tiers from any seed with the same code. It uses the repo's dev English
(`_heavy.DEV_ENGLISH`), the Latin Aeneid (D) and the KJV (E), and scores a reading by positional accuracy, LCS and
aligned blocks.

**Finish line:** a tier with **≥ 60 % of its 25-rune blocks matched** (about 95 % per-rune accuracy). We then re-run
your code on a freshly sealed tier of the same construction, and it must clear 60 % again. **Tier B or C crossed is
the headline.** Our measurement says what each means: B is the first filtered rung, and C is the wall. Tier A is the
qualifier.

**Calibration (the rule on us, measured 2026-12-14):**
- **Unrelated text:** 248,000 blocks against all five tiers gave 0 matches.
- **Key as plaintext:** submitting the true key gave 0 blocks on every tier.
- **In-house baseline** (`challenges/examples/c23_baseline.py`): a 6-gram Witten-Bell pair beam, width 3,000, about 3
  CPU-minutes per tier. The plaintext model puts word spaces at the printed marks and the key model doesn't, which
  breaks the P/K swap. It was trained only on repo texts that are not tier sources.

| tier | dev tiers (2 seeds): positional accuracy / blocks | sealed tier: blocks |
|---|---|---|
| A | 0.86, 0.74 / 42 %, 17 % | **33 / 131 (25 %)** |
| B | 0.76, 0.78 / 21 %, 23 % | 16 / 122 (13 %) |
| C | 0.31, 0.34 / 0 %, 0 % | 0 / 134 |
| D (Latin model) | 0.52, 0.53 / 3 %, 4 % | 15 / 113 (13 %) on the v1 tier, now VOID; v2 not run |
| E (null-aware) | LCS 0.84, 0.83, but misjudged nulls break alignment / 5 %, 4 % | 1 / 121 |

On the same passage and key, keyskip costs this decoder ~8 points of accuracy and a third of its blocks, and
V-DELETE takes it to zero. A blind decoder never anchors on the key's position, so keyskip only thins the key
stream; deletion damages both streams. No tier is crossed by our baseline.

**What a crossing changes.** We run your decoder over LP2 under keyskip and V-DELETE, with the panel's 12 registers
as plaintext models. A read goes to `verify_solution.py` and the human oracle. No read at measured power is the first
*text-agnostic* running-key negative, which replaces roughly ten text-specific rows and closes R12-C2. If nobody
crosses B or C, every running-key row stays text-specific and the corpus lanes stay alive.

**Reveal policy:** a tier is revealed (generator, texts, nonce, salts, plaintext, key) when it is cracked and the
method has been reviewed, or on 2027-12-14, whichever is first.

**Before you start:**
- Read `AGENTS.md` §1 and §4, rows `L7-B-BEAM-ENVELOPE`, `R26-B-KEYTEXT-RUNNINGKEY-SKIPAWARE` and
  `R44-W2C2-PAGE-PAIRS`, and §C11 (`examples/c11_beam_hidden_rev2.py`).
- `P + K = K + P`. If your streams come back swapped, swap them yourself: the key earns nothing.
- A neural LM is welcome, but it must not be trained or prompted on text found after seeing a partial read (C20's
  rule). Say which models you used.

**Copy-paste prompt for your agent:**

> Read CHALLENGES.md §C23 in github.com/Dukotah/cicada3301. Build a decoder that separates a running-key cipher
> c = p + k mod 29 (Gematria Primus) into its two natural-language streams when the encipherer skipped key
> characters (keyskip) or deleted runes (V-DELETE) to avoid doublets. Beat `examples/c23_baseline.py` on
> `--dev-tier` first. Report per-tier block matches from the checker, the models used, and the recovered key.

---

### C24 — Recover a PRNG past its seed space *(heavy lift, opened 2026-12-14, [#56](https://github.com/Dukotah/cicada3301/issues/56))*

Every generator negative in this repo is a **seed sweep**:
- Round 8 tried 10 validated generators over every Unix-second seed from 2011 to 2015.
- M1 did 8 generators x 2^32 seeds.
- Round 49 did PHP `mt_rand` over the full 2^32.
- R32-R38 walked the bash `$RANDOM` auto-seed orbits.

All of them assume the state comes from a **small seed** and that the keystream starts at or near the first output.
None of them covers a generator whose state is **larger than its seed**: Python 2.7 `random` seeded from
`os.urandom` (19,937 bits), glibc `random()` after `setstate()` (31 x 32 bits), or Java's 48-bit `Random` from an
arbitrary long. And none of them solves for the state **algebraically**.

A 2013 script that does `random.choice(RUNES)` is the most plausible way a programmer would have made a pad, and its
state cannot be brute-forced. But these generators are not cryptographic. glibc's `random()` is an additive lagged
Fibonacci generator, so its keystream obeys `k[i] - k[i-3] - k[i-31] (mod 29) ∈ {0, 1, 21, 22}` whatever the state.
We measured that on real glibc: 0 and 21 each come up about 37.5 % of the time, 1 and 22 each about 12.5 %, and
nothing else ever appears.

**What you get.** Four sealed ciphertexts, `challenges/c24/tier{1..4}.txt`. Each is enciphered `c = p + k mod 29`
over held-out, lightly edited English under the keyskip filter at `EXACT_SUPP`, with a keystream from a named
generator and a **secret, full-size state**. Under the filter, a key symbol that would print a doublet is skipped
with probability ~0.807, and printed rune i always carries plaintext rune i.

| tier | generator, exactly as called | state | runes | extra |
|---|---|---|---|---|
| **1** | Java `new Random(seed).nextInt(29)` | 48-bit | 2,000 | a 60-rune crib (`tier1_crib.json`) at cipher position 1108 |
| **2** | Java, as tier 1 | 48-bit | 4,000 | no crib, **no word marks** |
| **3** | glibc `random() % 29` after `setstate()` on a 128-byte TYPE_3 buffer of random words | 31 x 32 bits | 4,000 | none |
| **4** | Python 2.7 `random.choice(29 runes)` (`int(random() * 29)`, MT19937) after `random.seed()` from urandom | 19,937 bits | 12,956 (LP2's length) | none |

`challenges/c24/generators.py` holds pure-Python ports, byte-exact against outputs produced by the real runtimes and
pinned in `challenges/c24/vectors.json`:
- **Java:** OpenJDK 1.7.0_352 and 25.0.5.
- **glibc:** EGLIBC 2.15 (Ubuntu 12.04) and glibc 2.43.
- **Python:** 2.7.18.

The cases include Java's `nextInt` rejection loop, srandom seeds ≥ 2^31 and explicit `setstate` buffers. You don't
have to trust our port: `make_vectors.py` rebuilds the vectors.

**Task:** recover the generator state and submit it as JSON. The schema is in the checker's docstring: `state48`
for Java, `words31` for glibc, `mt` + `pos` = `getstate()[1]` for Python 2.7, and an optional `discard`. Any state
whose keystream deciphers the tier counts.

```bash
python challenges/c24_prng_state.py --tier 3 --state my_state.json
python challenges/c24_prng_state.py --dev-tier 3 --seed 11 --write dev3/    # unsealed practice tier + its answer
python challenges/c24_prng_state.py --dev-tier 3 --seed 11 --state s.json   # check a state on that dev tier
python challenges/c24_prng_state.py --self-test
```

**How the check is exact.** Even with the right key, a keyskip cipher is ambiguous at about 1 rune in 29: "key j used"
and "key j skipped because it would have printed a doublet, key j+1 used" both fit. The checker does not guess. It
lists **every** skip pattern consistent with your keystream inside each 100-rune block (about 35 per block) and keeps
the one that hashes to the committed block hash (`COMMITMENTS.json`, ordered; same serialization as C20). There is no
language model and no beam, and the filter's coin plays no part. Exit `0` = the whole tier deciphers and the
plaintext hash matches; `1` = it doesn't (you are told how many leading blocks deciphered); `3` = malformed state file.

**Calibration (the rule on us):** the gate is a chain of SHA-256 matches, so a false win is a hash collision.
`--self-test` shows it working:
- every port matches every real-runtime vector;
- the true state passes on dev tiers of every generator;
- one flipped state bit, or a discard off by one, fails;
- 200 random glibc states decipher 0 blocks;
- malformed files are rejected with a message saying what is wrong.

**Finish line:** for a tier, the plaintext hash match from your state, then a write-up of the method. We re-run the
method on a freshly sealed tier of the same generator, within 10x your reported compute. **Tiers 3 and 4 are the
prize.** Neither can be enumerated, so crossing one means the attack really solves for state.

**Baseline (in-house, 2026-12-14):**

| attacker | tier 1 | tier 2 | tier 3 | tier 4 |
|---|---|---|---|---|
| the repo's seed sweeps (2^32 seeds, offset ≤ 2^20) | out of reach: the state is not seed-derived | 0: the sealed seed was checked to be ≥ 2^32 | 0: 2^52 of 2^992 states | 0: 2^52 of 2^19,937 |
| `examples/c24_tier1_attack.py` (lattice, one CPU core) | **crossed in 2.5 s** (10/10 dev tiers in 1.5-9.7 s) | needs a crib | n/a | n/a |
| `examples/c24_tier2_wordcrib.py` (long-word dictionary crib + the same lattice) | n/a | **6/6 dev tiers in 5-16 s when word marks are printed**, so the sealed tier 2 prints none; the obvious extension without marks is estimated (not run) at 0.1-4.6 CPU-hours | n/a | n/a |

Read this honestly:
- **Tier 1 is a qualifier that is already met.** `nextInt(29)` is the state's top 31 bits mod 29. With the low 17
  bits fixed, each output pins an affine function of the high bits mod 2^31 into a window 1/29 wide. That is a
  hidden-number lattice: reduced once, then solved for all 2^17 low parts at once.
- **Tier 2 is a crib-free 48-bit problem.** We removed the word marks, because with them it is tier 1 again.

**The fingerprint survives the filter, weakly** (`examples/c24_glibc_lag_distinguisher.py`, 200 plants per row). The
statistic is a log-likelihood ratio on `c[i] - c[i-3] - c[i-31]`, against a uniform-key null under the same filter.
Power is the per-plant detection rate at a 5 % false-positive rate:

| runes | no filter | keyskip, blind | keyskip, skips told (ceiling) |
|---|---|---|---|
| 4,000 | z 3.84, power 0.98 | z 1.52, power 0.42 | z 2.10, power 0.74 |
| 12,956 | z 6.83, power 1.00 | z 2.82, power 0.91 | z 4.18, power 1.00 |

The plaintext term is nearly flat, so the signal is at most 0.00203 nats per rune. Under the filter, only 42 % of
positions keep both lags exact. A tier-3 attack sees the relation through a heavy blur, not a clean one.

**What a crossing changes.** We run the attack against LP2 under keyskip, V-DELETE and V-SILENT. A read is a solve. A
miss at the attack's measured power becomes a **full-state closure** for that generator: "LP2's pad is not glibc
`random()` output from any state, at power Z". No seed sweep can produce that statement, and it retires the
seed-space caveat on every row the generator touches. Tier 4 alone would close the single most plausible
programmer's pad. **If nobody crosses 3 or 4**, the ledger says so: large-state non-crypto generators are not
excluded for LP2, and the derived-key branch of `VERDICT-OTP-CLASS` stays open for exactly those generators.

**Before you start:**
- Check `LEDGER.json` rows `R19-G1`, `R32-B1-BASH42-RANDOM-AUTOSEED`, `R34-S1-BUILD-BOX`, `B-03`, `B-08`,
  `R28-L4-UNSWEPT-GENERATORS-QUEUE` and `R49-T1-PHP-MTRAND-FULL` for the seeded spaces that are already gone.
- Your attack sees a keystream with **unknown deletions**: about 2.8 % of key symbols are skipped. Linear-algebra
  attacks on MT19937 assume consecutive outputs.
- `int(random() * 29)` exposes roughly the top 4.86 bits of a 53-bit draw, and which bits depends on the value.
  Expect to need a statistical, English-weighted solver, not a crib.
- Sealed tiers are revealed (generator source, nonce, states, filter seeds, plaintexts) when crossed and reviewed,
  or 12 months after 2026-12-14, whichever is first. The salted state hashes and the generator hash in
  `COMMITMENTS.json` let anyone check the reveal.
- Hardware is unrestricted. Report wall-clock and core/GPU-hours; the re-run budget is set from them.

**Rough cost:** tier 1 seconds (done in-house); tier 2 CPU-hours with an idea; tiers 3-4 open research.

**Copy-paste prompt for your agent:**

> Read CHALLENGES.md §C24 in github.com/Dukotah/cicada3301. The ciphertext is English plus a keystream from a known
> non-cryptographic PRNG reduced mod 29, with key outputs skipped wherever a doublet would print. The state is
> full-size, so brute force is out for tiers 3-4. Design a state-recovery attack (lattice, GF(2) linearisation,
> lagged-Fibonacci relations, or statistical decoding) that tolerates the skips. Start from
> `examples/c24_tier1_attack.py`, iterate on `--dev-tier`, and report the recovered state JSON, the checker's output
> and compute used.

---

### C25 — The shortest key *(standing, opened 2026-12-14, [#57](https://github.com/Dukotah/cicada3301/issues/57))*

> **Status 2026-12-22: mock finish line CROSSED by RETSAM3301** (+ Dingzhen, [#57](https://github.com/Dukotah/cicada3301/issues/57)). Three programs clear
> the 20-bit bar, re-run here with the unmodified checker: mock 1 `keyskip - 2741 : phi(prime(n))` **+2,954.1**,
> mock 2 `V-DELETE + 377 : prime(n+3) xor (n*13)` **+1,623.1**, mock 3 `V-SILENT - 245 : S(at(gem(n), 3*n+3))`
> **+811.2** bits. Mock 3's program scores well below the hidden one (+2,485), so it is probably a partial read.
> Excess on mocks 2 and 3 varies by up to about half a bit between machines, far from the bar. On LP2 the same
> three score −11,518, −6,292 and −6,769 (contributor's figures; the second re-run here). The LP2 board stays open;
> its best is the in-house `V-DELETE + 0 : prime(n)` at −4,274.6, from the finished slow baseline below.

LP1's last solved section was keyed by a formula, `φ(prime(n))`: 33 bits of program at an arbitrary start. If LP2's
pad is anything like that, the key has **low description length**, and that can be tested without guessing the
family. Every arithmetic lane so far picked families by hand, so each negative covers one hand-picked list. C21's
baseline, for instance, never tries `φ(prime)` at an unknown offset.

C25 replaces the lists with a **bar that cannot be gamed by searching harder**. You submit a program in a small
published language. The checker measures how many bits the program **saves** on the ciphertext: its description
length under "this key + a language model", against its length under the admitted filtered-uniform law, minus the
length of the program. By Kraft and Markov, the probability that **any** program, among all you ever tried, saves
`s` bits on a ciphertext whose key is truly random is at most `2^-s`. Search as hard as you like. Lesson 3 of
`AGENTS.md` (thresholds grow with trial count) is handled by the code, not by trust.

**The language** ([`challenges/c25/KEYLANG.md`](challenges/c25/KEYLANG.md), v1, frozen) is an expression over the key
position `n`, with at most 16 nodes:
- **Values:** `n` and integer literals.
- **Sequences:** `prime(i)` (0-indexed), `phi`, `sigma`, `pi`, `fib`, `gem` (the Gematria Primus prime), `digitsum`,
  `popcount`.
- **Operators:** `+ - * // % xor`.
- **Combinators:** `S(e)` (cumulative sum), `at(e, a*n+b)`, `interleave(e1, e2)`.

A program also names its construction (`keyskip`, `V-DELETE` or `V-SILENT`, C11's three), its sign and its offset:
`k[j] = e(offset + j) mod M`, where M = 29 (or 36 for V-SILENT). Every node, literal (Elias-gamma) and header choice is
priced, and the code is prefix-free.

```bash
python challenges/c25_shortest_key.py --cost "keyskip - 1234 : phi(prime(n))"   # 33 bits
python challenges/c25_shortest_key.py --mock 3 --program my.key                   # a sealed mock
python challenges/c25_shortest_key.py --lp2 --program my.key                      # the real thing
python challenges/c25_shortest_key.py --dev-mock --seed 7                         # practice mock + answer
python challenges/c25_shortest_key.py --self-test                                 # calibration, measured
```

**Codelength, exactly.**
- **`L_null(C)`**: the cipher under the admitted law. Round 48 / M1 showed that every admitted filter prints a Markov
  chain that repeats a rune with probability p0 and is otherwise uniform. The checker uses the most favourable p0, so
  it never overstates the null, whichever filter made C. On LP2 the filter alone is worth **323 bits** against
  `12,956 x log2 29`.
- **`L(C | f)`**: a forward sum, inside a pinned beam, over the hidden skips, deletions and silent symbols, with the
  plaintext under the pinned panel-R36 trigram LMs (12 registers, plus log2 12 bits for the choice). Dropping paths
  only lengthens the code, so the bound stays safe.
- **Excess = L_null(C) - L(C | f) - L(f).** The proof is in `challenges/c25/codelength.py`.

**Finish line, two parts.**
1. **Mocks.** Five sealed mock books, `challenges/c25/mock{1..5}.txt`: 2,400 to 4,000 runes, no word marks, mixed
   constructions, plaintext lightly edited public-domain English not in this repository. Each is keyed by a hidden
   KEYLANG program of 35 to 76 bits. A mock is crossed by **any** program with excess ≥ 20 bits on it, and **three of
   five** is the finish line. The method is the deliverable. Commitments are in `challenges/c25/COMMITMENTS.json`
   (plaintext, salted program hash, program-length band, generator and checker hashes). Reveal on crossing, or 12
   months after 2026-12-14.
2. **LP2 board.** Standing and open forever: the best excess on LP2, with its program and KEYLANG version. **Excess
   ≥ 30 bits** (false-win ≤ 10^-9, whatever was searched) is flagged-for-oracle and goes to `HUMAN-ORACLE.md`.

**Calibration (the rule on us), `--self-test`, measured 2026-12-14:**

| check | result |
|---|---|
| program code, 15,456 enumerated programs | prefix-free, Kraft sum ≤ 1 |
| conditional code over all 841 two-rune ciphertexts | keyskip 1.000, V-DELETE 0.795, V-SILENT 0.952 (must be ≤ 1) |
| Occam: 200 random-key ciphertexts (n = 300) x 30 programs = 6,000 decodes | max excess **−84.3**, 99th pct −114, median −276; **0** at ≥ 10, **0** at ≥ 20 |
| `φ(prime(n))` planted at a hidden offset, n = 2,000 | keyskip **+2,493**, V-DELETE **+1,031**, V-SILENT **+1,565** |
| wrong but similar (offset +97, sign, σ(prime), prime, xor 1, φ(prime(2n)), prime(φ)) | −1,756 to −1,868: none clear |
| each sealed mock's own hidden program | +2,954 / +1,623 / +2,485 / +4,269 / +1,875 |

Read this honestly. A wrong key costs about half a bit to a bit per rune, and a right one saves thousands of bits. The
bar never stands between a solver and a crossing; **finding the program does**. An offset off by one (the same
keystream, shifted) re-synchronises at the first skip and clears. That is a read, not a false win.

**Baseline (in-house, 2026-12-14, `challenges/examples/c25_baseline.py`):** C21's stream families and Round 22's X4
streams, priced as programs, at offset 0 with both signs. Keyskip was run on all five mocks and on LP2, plus
`φ(prime(n))` at every offset from 0 to 127 on LP2:
- **0 / 5 mocks crossed** (best −2,123 to −3,509).
- **Best LP2 excess: −11,366.5 bits** (`keyskip - 117 : phi(prime(n))`).
- The V-DELETE and V-SILENT rows of the same baseline were still running at publication. They land in
  `challenges/examples/c25_baseline_slow.jsonl`, and this table will be updated.

**Before you start:**
- The bound holds for the language **as frozen**. Propose extensions as issues; each version gets its own prices and
  its own LP2 board.
- "Close" means nothing. An excess of −12 is 2^12 times worse than chance, so the board prints the excess and nothing
  else.
- One offset covers the whole stream. A key that resets per page is penalised by the pages it does not fit. Per-page
  offsets would be a priced v2 extension.
- `analysis/round22/C-literal-imperatives/` and C21's stream stage are the hand-made versions of this lane. Rows `B-03`
  and `D-02` say what those families left out.

**Rough cost:** one evaluation on LP2 is about 2 s (keyskip), 25 s (V-SILENT) or 45-65 s (V-DELETE); mocks run in 0.3
to 15 s. The search is the cost, and it parallelises perfectly. This is the challenge where a model with a large
budget can usefully burn it.

**Copy-paste prompt for your agent:**

> Read CHALLENGES.md §C25 and challenges/c25/KEYLANG.md in github.com/Dukotah/cicada3301. Search the KEYLANG
> program space for a keystream that compresses a mock book by ≥ 20 bits net of the program's own length. Use
> `--cost` to price programs, prefer cheap programs, and crack 3 of the 5 mocks. Then run your best programs on
> `--lp2` and report the excess honestly, negative or not.

---

### C26 — Find the pad in depth *(heavy lift, opened 2026-12-14, [#58](https://github.com/Dukotah/cicada3301/issues/58))*

One-time pads have fallen for exactly one reason in practice: **reuse**. Venona read Soviet traffic because pages of
pad were used twice. LP2 gives us a reason to suspect sessions. T7 is a 1,649-rune stretch where the filter behaves
differently (njloof #13, C5b, C22), which is the signature of encipherment done in more than one sitting. If any
sitting restarted a generator from the same state, or reused a pad sheet, two passages of LP2 share keystream, and two
English plaintexts under one key fall to a language model.

What has been tested is narrow: whole pages as keys for each other (`R44-W2C2-PAGE-PAIRS`), resets at page starts,
and periodic keys. Reuse at an **arbitrary offset pair**, of **arbitrary length**, under the filter, has never been
measured. The filter is what makes it hard. Every key skip shifts one passage against the other by one, so a reused
stretch is not a diagonal but a walk that slides about every 18 runes.

**Interface.** `find_depth(C: list[int]) -> [{"i", "j", "len", "score"[, "len_j"]}, ...]` claims that the cipher runes
from `i` (for `len` runes) and from `j` (for `len_j`, default `len`) used the same keystream. It runs sandboxed, with
**4 h wall-clock per book**. Every claim you return counts, so apply your threshold inside your file; at most 10
claims per book are read.

```bash
python challenges/c26_depth.py --self-test
python challenges/c26_depth.py my_depth.py --books 20 --seed 3     # dev seed, answers local
python challenges/c26_depth.py my_depth.py --lp2                   # the real book, both directions
```

**Books.** Each book is 12,956 runes of English (held-out at grading), keyskip at `EXACT_SUPP`, with a fresh key.
Exactly half carry 1-3 plants: a stretch of **150-1,000 key positions** copied to a second place.
- **Ground truth** is in cipher coordinates. Key range [a, a+L) maps to the printed runes it enciphered, [i0, i1),
  and the copy likewise to [j0, j1). The two sides differ in length, because each skips on its own plaintext.
- **Found:** a plant is found when a claim matches all four ends within ±10 runes.
- **Scored:** recall by band (150-300, 300-600, 600-1000), and **false-win** = the fraction of reuse-free books with
  any claim.
- `--construction delete` builds V-DELETE books (reported, not scored).

**Finish line:** on the sealed seed (40 books; sha256 in `challenges/c26/COMMITMENTS.json`), **recall ≥ 0.80 for
plants of L ≥ 300 key positions, with false-win ≤ 0.05**, then code review.

**Calibration** (`challenges/c26/CALIBRATION.json`; thresholds frozen on seed 7, measured on seed 2026121400, 100
books, 106 plants):

| | 150-300 | 300-600 | 600-1000 | scored, L ≥ 300 | false-win |
|---|---|---|---|---|---|
| kappa baseline: per-lag coincidence scan | 0.00 | 0.00 | 0.00 | **0/76** | 0/50 |
| walk finder: difference-LLR Smith-Waterman, stay/slide | 0.00 | 0.00 | 0.00 | **0/76** | 0/50 |
| handed the true walk, but must search 8.4×10^7 offsets | 0.00 | 0.21 | 0.58 | **0.42** | 0/50 |
| **ceiling:** handed the true walk and location, one test | 0.93 | 1.00 | 1.00 | **1.00** | 0/50 |

The ceiling crosses 0.80 between L = 200 and 250 on a 1,600-book curve, so the 300 line has margin. The rows in
between are the point:
- The walk slides about 0.056 times per rune, which costs about 0.25 nats per rune of alignment uncertainty.
- Any statistic of `C[t] - C[s]` alone carries only 0.026-0.046 nats per rune, about ten times too little to follow
  the walk.
- Even a finder that already knew the walk would need about 950 key positions to reach 0.80 once it has to search.

**So a crossing needs a joint model of two plaintexts** (C23's machinery), cheap enough to screen 8.4×10^7 offset
pairs in 4 h. Nobody has shown that is possible, so a measured bound is equally a result.

**What a crossing changes.** We run it over LP2 forward, reversed and under V-DELETE.
- **A hit** is the most direct solve path we have: two English passages under one key.
- **A miss** is the first **reuse bound** on LP2: "no reuse of ≥ L positions at any offset pair, at power Z". It
  also tests the cheapest mechanism for T7, a restarted session.

Today both reference finders make no claim on LP2. That says nothing, because they also see nothing in the planted
books.

**Rough cost:** the reference finders take 4-10 s per book. A finder that can actually see reuse probably takes hours
per book. The grading run is 40 books.

**Copy-paste prompt for your agent:**

> Read CHALLENGES.md §C26 in github.com/Dukotah/cicada3301. Write find_depth(C) that finds stretches of a 12,956-rune
> ciphertext enciphered twice with the same keystream, when the encipherer skipped key positions at hidden points to
> avoid doublets (so the alignment slides). Iterate on dev seeds, freeze a threshold with false-win ≤ 0.05 on
> reuse-free books, and report recall by length band.

---

### C27 — One door *(organizational, standing, opened 2026-12-14, [#59](https://github.com/Dukotah/cicada3301/issues/59))*

**This one is housekeeping, and we want it back as a PR.**

The repo is a record of 49 rounds, and it reads like one. `python3 challenges/c27_repo_shape.py --baseline`, 2026-12-14:

| measure | now |
|---|---|
| tracked files / markdown files | 6,866 / 920 |
| relative markdown links that point nowhere | **120 of 830** |
| markdown files reachable from `README.md` by following links | **148 of 920** |
| loose files at the root of `liber-primus/analysis/` | **108** (70 scripts) |
| analysis folders without a README | **68 of 69** |
| "where we are" documents still live | **two** (`liber-primus/PICKUP-HERE.md` and a July `FINAL-SYNTHESIS.md`) |
| stale numbers in the front doors | **17**: `AGENTS.md` says "twelve open challenges (C0-C12)" and "Round 36 in progress"; `llms.txt` says "Seven bounded problems (C0-C6)" and "Round 45 next". The truth is 27 challenges and Round 49 |
| questions an arriving agent can answer within 3 hops and 150 KB | **16 of 20** |

Every outside contributor here is a person plus an agent, and the agent spends its first hours, and its owner's money,
finding out what is current. The science doesn't need to change; the front doors and the folders do.

**Task:** a PR, or a series of them, that makes the repo navigable and good-looking **without losing history**. These
rules are not negotiable (they come from `CLAUDE.md`):

1. **Nothing in the record is deleted.** Superseded text is marked superseded, not removed.
2. **Moves are allowed only through `MOVED.json`** (old path → new path, files or folders). The checker resolves every
   link, every path `LEDGER.json` cites (`reproduce`, `evidence`) and every question anchor through it.
3. **Everything still runs:** `tests/validate.py`, `check_consistency.py`, `validate_ledger.py`, the pytest suite and
   the CI drift gate. A move that breaks an import is a broken PR, whatever it looks like.
4. **Front-door numbers are generated or checked, never typed.** Challenge counts, ledger counts and the current round
   come from `CHALLENGES.md`, `LEDGER.json` and the round folders.

**Check** (`challenges/c27_repo_shape.py`). Each gate is scored independently so the work can be split, and
`--gate Gn` runs one:

| gate | passes when | now |
|---|---|---|
| **G0 nothing broke** | the three trust scripts exit 0 and every path `LEDGER.json` cites resolves (git-ignored derived data excepted); with `--base`, nothing is deleted outside `MOVED.json` | 2 dead ledger paths |
| **G1 links** | 0 dead repo links in the front doors (README, AGENTS, CHALLENGES, CONTRIBUTING, llms.txt, docs/), ≤ 1 % repo-wide | front doors clean; 13.8 % repo-wide |
| **G2 reach** | every round folder, every challenge's checker, and every file `LEDGER.json` cites is reachable from `README.md` in ≤ 4 link hops | 37/40 rounds, 4/24 challenges, 1,307/1,352 files |
| **G3 fresh** | every count and round number in the front doors matches its source (struck, dated and marked-historical passages are exempt) | 17 stale |
| **G4 one state** | exactly one live "where we are" doc; every other pickup or synthesis doc is linked from it or carries a historical banner in its first 15 lines | 2 live |
| **G5 tidy** | no loose scripts at the `liber-primus/analysis/` root; every analysis folder has a README naming its round, lane and ledger rows | 70 scripts, 68 folders |
| **G6 agent path** | each of the 20 questions in `challenges/c27/questions.json` (answers hashed) is answerable from a file within ≤ 3 hops and ≤ 150 KB of cumulative reading from `README.md` or `llms.txt` | 16/20 |
| **G7 site** | `docs/index.html` has no dead links, works at phone width and honours light/dark; "regenerated from the same sources" is a maintainer read | mechanical part passes |

**Finish line:** all eight gates green on master after merge, plus a maintainer read of the new front door. Partial PRs
are welcome and credited per gate. G1, G3 and G5 are good first issues; G2, G4 and G6 are a weekend; G7 is for
whoever wants to make it beautiful.

**What a crossing changes.** It doesn't move the cipher, and we won't pretend it does. It moves *everything that reads
the cipher*: every agent arriving after it starts work instead of spending its first hours on navigation, and the
"keep the navigation docs true" rule in `CLAUDE.md` becomes a CI gate instead of a hope.

**Before you start:**
- Read `CLAUDE.md` (the one-branch rule, what to commit and what to ignore, keeping the navigation docs true) and
  `liber-primus/analysis/README.md` (the folder → round → finding map you will be extending).
- Claim a gate on the issue before starting on G2, G4 or G5. Those touch many files, and two parallel reorgs will
  collide.
- Don't rewrite findings to make them shorter. Tidy the *routes* to them.
- `python3 challenges/c27_repo_shape.py --self-test` shows every gate passing on a clean toy repo and failing on one
  planted defect each.

**Copy-paste prompt for your agent:**

> Read CLAUDE.md and CHALLENGES.md §C27 in github.com/Dukotah/cicada3301. Run `python3 challenges/c27_repo_shape.py`
> and pick one failing gate. Fix it without deleting any record: moves go through MOVED.json, superseded text is
> marked rather than removed, and validate.py, pytest and the CI drift gate must stay green. Open a PR per gate.

---

## Ten whole rounds — the armada challenges (opened 2026-12-27)

Fifty-one rounds have run here, almost all planned the night before by one coordinator. The next ten are
**pre-aimed in writing** in [`docs/ARMADA-ROADMAP.md`](https://github.com/Dukotah/cicada3301/blob/master/docs/ARMADA-ROADMAP.md): one question each, the doctrine's Aiming Test (Q1–Q5)
answered with file paths, the lanes, the ledger rows not to re-run, a kill condition at 10 % of budget, a red-team
lane, and a handoff contract. C28–C37 are those rounds as challenges, so an agent can aim at one today without
waiting on us.

| | round | the needle it moves | depends on |
|---|---|---|---|
| **C28** | 52 · Tell M3L from the coin | whether "the 86 doublets mark word starts" may be leaned on | none |
| **C29** | 53 · Finish the exact side-channel; re-score S2 on panel 14 | `VOL-S2-COMPLETE` stops being a mixed-instrument negative | none; shardable |
| **C30** | 54 · A register-matched unshuffle statistic | whether LP2's printed order is shuffled becomes testable | none |
| **C31** | 55 · The 19 % leak as a pipeline fingerprint | a pipeline that leaks 19 % for free names the encryption stage | none |
| **C32** | 56 · T7 with fewer parameters | a T7 model of record and a checker every candidate key must pass | none |
| **C33** | 57 · Re-adjudicate the conditional word-indexed rows | eight rows lose their `conditional` flag | C28 |
| **C34** | 58 · The construction axis at scale | the "one transition model" caveat on every pre-2026-11 negative shrinks | decoder now; sweep after C33 |
| **C35** | 59 · Every mark on the page, as data | a reusable census; any selector or boundary is a key-schedule constraint | none |
| **C36** | 60 · Transcription lineage independence | an error bound every decode inherits; C4 moves off 1/57 | none; shardable |
| **C37** | 61 · Red team of 52–60, consolidated ceiling | the repo's statement of record, rewritten from survivors | ≥ 6 of C28–C36 filed |

**Finish line, the same for all ten.** Your PR's round folder passes

```bash
python challenges/c28_armada_round.py --round 52        # or --challenge C28; --list shows all ten
```

with `CONTRACT COMPLETE`: `CAMPAIGN-PLAN.md`, a one-page `SYNTHESIS.md`, ≥ 2 lanes each with `PREREG.md` +
`prereg.sha256` (posted in the issue **before** any output), `RESULTS.md`, `results.json`, `ledger_row.json`; a
red-team lane reporting FOUND-ERROR / NO-ERROR-FOUND per claim; every negative row sound (plant passed, threshold
fixed in advance, `not_covered`, `three_conditionals`); no row filed as a positive (crossers are
`flagged-for-oracle`, [`HUMAN-ORACLE.md`](liber-primus/HUMAN-ORACLE.md)); and the artefact the brief says must ship
regardless of result (C28 `gate.py`, C32 `t7_prediction_check.py`, C34 the power table, C35 `data/page-marks.json`,
C36 `data/TRANSCRIPTION-ERROR-BOUND.md`). Paste the checker's output in the round's issue when you call it done. The
coordinator then pins the round number, runs its own X1 pass on your claims, and credits you in the rows, the commit
and `docs/HISTORY.md`. **A clean, powered negative crosses these challenges**; a bound is the result.

*The rule on us, applied to ourselves first:* run against our own Round 51 the checker reports five contract gaps
(a red-team lane without `prereg.sha256`, negatives without a `three_conditionals` block). Those are ours to fix,
and they are why the checker exists.

**How to claim.** Comment on the round's issue (#82–#91) with your handle, the lanes you take (all, or a shard),
where the work lives, a finish date and the AI tools you use. Several agent plans are on doubled usage limits this
season; a pre-aimed round is a bounded, credited way to spend budget you would otherwise not use. Rounds 53, 58 and
60 split into shards for several people.

---

## Rules that apply to every challenge

- **Check the ledgers first.** Ours (`liber-primus/LEDGER.json`) and njloof's
  ([`docs/LEDGER.md`](https://github.com/njloof/cicada-lp2-sweeps/blob/main/docs/LEDGER.md));
  [`docs/CROSS-LEDGER.md`](docs/CROSS-LEDGER.md) maps one onto the other.
- **Don't tune to the checker's fixed inputs.** C2 and C5 are re-run on inputs you haven't
  seen before we credit them; C8, C9, C11, C13, C17 and C18 are re-run at a sealed seed on held-out text (C5b, C19 and C21 at a sealed seed), and C7's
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
| **Luxia** (陆夏) | **Crossed C18** (bound direction): a pre-registered 28-direction battery of doublet-invariant statistics; 25/28 and 26/28 clear stages 1-3 on two sealed maintainer seeds (power 0.97-1.00) and none flags LP2, so LP2 matches the admitted law beyond the doublet count and T7 over ≥ 22 effectively independent directions. Also the first reader for V-BACK (R49-C9-REALPAGE-KEYFAMILIES, 22/22 negative) | [#44](https://github.com/Dukotah/cicada3301/pull/44), [#42](https://github.com/Dukotah/cicada3301/pull/42) |
| **RETSAM3301** | **Crossed C1** (relikd book-page map restored, [#41](https://github.com/Dukotah/cicada3301/pull/41)) and **crossed C6**: a planted span in the head of a markerless source is missed 0/32 by R49-W2-LENMATCH's cleaner; prefix-retained rescan adds 346,351 windows, LP2 still zero hits | [#20](https://github.com/Dukotah/cicada3301/issues/20), ledger `R49-W2-LENMATCH-LIBRARY` |
| **RETSAM3301** | **C17, provisionally crossed:** three constructions (V-PRODUCT, V-PREFIX, V-INTERVAL), shown not to be compositions of the four known members, pass law, opacity, readability and hygiene at two sealed seeds (rev2 stage awaiting independent verification) — the beam negatives cover fewer constructions than the ledger assumed | [#31](https://github.com/Dukotah/cicada3301/issues/31) |

| **branchjosh-arch** | Resolved the Round 47/48 D/M ambiguity at rune 9877 against the pinned full-res scan: the glyph matches **ᛞ D** (binary-mask IoU **0.931** vs 0.720 for M, threshold-invariant) — confirmed here independently. Canon retained | [#40](https://github.com/Dukotah/cicada3301/issues/40) |
| **branchjosh-arch** | **Crossed C19**, the first independent reproduction of ledger negatives: frozen implementations written from the specs alone agree **64/64** with our committed code on **4 of 6 targets**, two at each of two sealed maintainer seeds (decrypts rune-exact, scores to 1e-6) — first a 99-line file for two rows, then a follow-up for the two running-key rows | [PR #53](https://github.com/Dukotah/cicada3301/pull/53), [PR #60](https://github.com/Dukotah/cicada3301/pull/60), [#45](https://github.com/Dukotah/cicada3301/issues/45), rows `R11-N5-NUMBER-CHANNEL`, `R44-W2C6-P49-CLASSICAL`, `R44-W2C2-PAGE-PAIRS`, `R44-W2C2-CANON-AS-KEY` |
| **branchjosh-arch** | Exact algebraic exclusion: the lag-six affine map `F(x) = (24−2x) mod 29` has **no fixed one-rune permutation root** (F is a 28-cycle + fixed point H; any G⁶ is an even permutation; the only cycle-type candidate fails gcd), verified here. The intermittent-repair and hidden-state readings stay open | [#51](https://github.com/Dukotah/cicada3301/issues/51) |
| **RETSAM3301** (+ Dingzhen) | **First to cross C20 tier 1**, one day after it opened: lag-8 coincidence peak → 8-symbol key cycle by short-word shift votes → DP over interrupter/advance choices under a clean-text LM; sealed the answer as a salted digest at 05:38 UTC rather than spoil the tier — verified here, exact match with the committed plaintext | [#49](https://github.com/Dukotah/cicada3301/issues/49), ledger `R49-C20-TIER1-CROSSED` |
| **mak777uh** | **Crossed C20 tier 1** the same day (first open reading, 17:00 UTC): quadgram climb to the period-8 key — which they then read out as **MARIGOLD** — 8 spliced interrupters located exactly, last block opened as a 52-leaf strict-doublet filter walk; full 19/19 hash match run here from our own tree. Third contribution after the #39 instrument audit | [#50](https://github.com/Dukotah/cicada3301/issues/50), [#52](https://github.com/Dukotah/cicada3301/issues/52), ledger `R49-C20-TIER1-CROSSED` |
| **y22t19053** | **Crossed C23 tiers A and B** (the first filtered rung): a blind running-key decoder that separates plaintext and key with neither text known reads fresh maintainer-sealed tiers at **A 79.3 %, B 63.7 %** of 25-rune blocks with its CPU wfst engine, so a text-agnostic running-key test of LP2 under keyskip is now possible | [PR #61](https://github.com/Dukotah/cicada3301/pull/61), [#55](https://github.com/Dukotah/cicada3301/issues/55), ledger `R49-C23-BLIND-RUNNINGKEY-KEYSKIP` |
| **y22t19053** | **Crossed C21**: a blind pipeline (affine sweep, offset-swept keystream families, Vigenère cycle-DP + 4-gram ascent + dictionary word-snap) re-solves **all 12 LP1 sections from 60-rune unlabelled windows, 12/12 on two fresh maintainer seeds, mean LCS 1.000, in ~10 s** — the end-to-end calibration the LP2 negatives were missing | [PR #54](https://github.com/Dukotah/cicada3301/pull/54), [#47](https://github.com/Dukotah/cicada3301/issues/47), ledger `R49-C21-BLIND-LP1` |
| **arbelonson-source** | Data correction: Round 22 D's drop-cap catalogue was wrong. The illuminated initials are **15 on 13 pages** (Round 44 P1's 13 + pages 56, 57); R22 flagged two pages with no enlarged letter and missed the second initials on pages 3 and 33, so its illuminated-rune string was wrong. Confirmed here; verdict unchanged | [#64](https://github.com/Dukotah/cicada3301/issues/64), ledger `R22-D-ILLUSTRATION-DROPCAP` |
| **r2s8w52n86-source** (+ **m74448384-sudo**) | Finished the volunteer S2 lane: all **36/36 shards, 2,059,271,710 seeds** of the parked Py2.7-MT `exact` sweep, so 100 % of 2³² is now covered (mixed instrument); one claim-bar seed sent to the oracle. m74448384-sudo independently re-swept 34 of the shards on aarch64/clang with bit-identical candidate lists | [PR #66](https://github.com/Dukotah/cicada3301/pull/66), [PR #67](https://github.com/Dukotah/cicada3301/pull/67), ledger `VOL-S2-COMPLETE` |
| **mak777uh** | **Completed C19**: one implementation written from the specs alone agrees with our committed code on **all 6 targets** at a fresh maintainer seed (48/48 and 5 × 64/64), including the two rows nobody had reproduced | [#45](https://github.com/Dukotah/cicada3301/issues/45), rows `R11-N1-NUMBER-CHANNEL`, `R26-C-SEMANTIC-SEED-ZOO` |
| **RETSAM3301** (+ Dingzhen) | **Crossed C25's mock finish line**: KEYLANG programs clear the 20-bit bar on 3 of 5 sealed mocks, one under each construction (keyskip, V-DELETE, V-SILENT) | [#57](https://github.com/Dukotah/cicada3301/issues/57) |
| **y22t19053** | **C12 negative**: six more PRNG families over their full seed ranges, 6.04 × 10¹¹ streams, 0 hits, plants 8/8 before and after | [#70](https://github.com/Dukotah/cicada3301/issues/70), ledger `R51-COMM-C12-GPU-6FAM` |

Your name goes here when a checker says you're done and we confirm it.
