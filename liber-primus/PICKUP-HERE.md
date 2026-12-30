# PICKUP-HERE — where the work left off, and what is still open

> ## 2026-12-30 — M08 maintenance follow-up (archival hash/path evidence only)
>
> [M08 target-register evidence](../research/integrity/TARGETS.md) is verified:
> all 486 rows retained, four raw-exact / 13 raw-different / 469 missing recorded
> paths. Copies for 138 missing paths remain separate witnesses. The original
> baseline and reports are unchanged; clean-export bytes agree; 148 relevant
> tests pass. No image interpretation, payload recovery, cryptanalytic workflow
> or armada result is claimed. Older queued-M08 entries below are historical.

> ## 2026-12-30 — M07 saved capture-index handoff (archival only)
>
> [CDX provenance](../research/integrity/CDX.md): 48/52 distinct acquisition
> captures have exact saved-index witnesses; four are unmatched here. Two
> unrequested duplicate keys retain differing digest claims. Index matches do
> not authenticate payloads or date publication. The original evidence and
> completed milestones remain unchanged; 82 integrity tests pass and the clean
> export reproduces byte for byte. [M08 is queued](../research/BACKLOG.md),
> forensics-register hash/path provenance only, not started. G3 is locally
> claimed and Round 61 remains dependency-gated; no cipher search or armada
> claim was made.

> ## 2026-12-30 — Offline archive handoff (M06; not an armada round)
>
> [Complete acquisition witnesses](../research/integrity/ACQUISITION-EVIDENCE.md)
> correct M04's space-truncated log paths: **585 log-only paths in eight trees**,
> not 610 truncated tokens in nine. All 694 repaired paths have exact TSV
> witnesses; the old report and original evidence are preserved. M05 chronology
> is complete. [Research status](../research/STATUS.md) and
> [backlog](../research/BACKLOG.md) are the archival entry points. G3 is already
> claimed in the local roadmap; Round 61 remains dependency-gated. No cipher
> search was run and no armada contract is claimed complete.

_Refreshed **2026-12-20** (C23 tiers A+B crossed, S2 volunteer lane complete with one seed pending the oracle, C19 at 4/6, #64 drop-cap correction; C19, C20 tier 1 and C21 all crossed by outside contributors 2026-12-14/15, see root `PICKUP-HERE.md` and `CHALLENGES.md`; Round 49 filed 2026-12-11, T1 PHP/bash/keyskip2 completed 2026-12-12; C5b crossed 2026-12-07; three instrument challenges opened 2026-12-06; outside crossings 2026-11-30; Round 48 / M1 independent pass 2026-11-27; Round 47 closeout 2026-11-25; Round 46 closeout 2026-11-24; Round 45 closeout 2026-11-24; Round 45 kickoff 2026-11-23; Round 44 closeout 2026-11-11). Read this first, then [`ELIMINATION-LEDGER.md`](ELIMINATION-LEDGER.md)

> ## 2026-12-27 — Rounds 52–61 pre-aimed and open for claim: [`docs/ARMADA-ROADMAP.md`](../docs/ARMADA-ROADMAP.md).
>
> Ten forecast rounds, each with Aiming Test, lanes, do-not-rerun rows and a handoff contract. Claim on the round's
> `[armada]` issue. 52 (M3L vs coin), 53 (side-channel + S2 re-score on panel 14), 59 (page-mark census) and 60
> (transcription re-reads) have no dependency.

> ## 2026-12-22 — Round 51 (letter-wise instruments) filed. Read `analysis/round51/PAPER.md`.
>
> - **Instruments are fine on letter-wise plaintext** (R51-I1/D1). Use panel-R51-14 (`round51/I1-lettercount-instruments/build_panel14.py`) and bar14 for new adjudication.
> - **M3L is leading, not identified** (R51-R1). Do not lean on "86 doublets = word starts" until a statistic with real power separates M3L from the coin filter (best now: 14 %).
> - **Withdrawn from the Round 50 list below:** the A/I one-letter-word constraint (invalid under shuffled spacing).
> - **Side-channel:** draw→length exact test done for 9 generators over time + small seeds (`round51/S1-sidechannel-resume/`); remaining: Py3 `randrange`, numpy `randint`, full 2³². Unshuffle needs a register-matched statistic first.
> - **Word-indexed key-schedule rows** (R37 U2b/U3, R38-C1, R39-C1, R38-C2-G3, R47-L2, R41 R14) are conditional on in-order spacing (R51-I1 inventory).
> - **T7:** partial-reset prediction (filter stays on in runes ≈2750–4375, clears near 3139/3851) — check against any candidate key.
>
> ## 2026-12-21 — Round 50 (fresh eyes) filed. Read `analysis/round50/PAPER.md`.
>
> - **Printed word lengths are Latin-letter counts** (R50-L3, replicated, red-teamed). Rebuild printed-length instruments (R8 skeleton, R45-W1, length-scheduled key lanes) with letter counts; add a letter-wise English/Latin register to panel-R36 and re-measure standing margins.
> - **Unused constraints:** under the M3L program each of the 86 doublets starts a true word; 1-length printed words are A/I (~318 positions). Feed both to key-family decoders as filters.
> - **The 19 % leak as a fingerprint** (R50-L2 notes §5): compute natural leaks of filters run in another representation (Latin letters, prime values, bytes before mod 29); follow up lag-1 difference d=9/d=17.
> - **Side-channel sweep resumable** (`round50/L1-spacegen/run2.sh`): remaining generators, small seeds, per-section shuffles, Py3.
> - **Instrument cautions:** line-start runes are glyph-width biased (R50-L5); IoC on an F-interrupter branch needs a structure-matched null (R50-L4 CROSSER.md).

> ## 2026-12-20 — open next steps from today's adjudications (owner actions; nothing here is running)
>
> - ~~**S2 oracle gate (NOT run).**~~ **DONE 2026-12-20: seed 1288211095 is a NOISE-CROSSER** (`analysis/round27/ORACLE-1288211095.md`,
>   driver `oracle_s2_crosser.py`): parity C vs Python 0.0 under panel-R36; hitfn20 gate at L=240 FAIL clause 1, pmax 5.222 vs
>   bar 7.634 (-2.41 z); panel-R36 at L=240 5.222 / beam_v3 6.139 vs bar of record 10.05. `VOL-S2-COMPLETE` is now `negative`
>   (conditional, mixed instrument); `MEASURED-CEILING.md` rows updated. aadct (#68) independently reported z 3.006 on their own
>   instrument (not used). Remaining optional: re-score the Round 19-judged 44.14 pp under panel-R36. Original todo kept below.
> - ~~**S2 oracle gate (NOT run).**~~ Volunteer S2 is complete (36/36 shards, `VOL-S2-COMPLETE`, `volunteer/COVERAGE.md`), but seed
>   **1288211095** (shard S2-010, pmax 7.839 vs claim bar 7.634) is flagged-for-oracle. Run it through the oracle gate per
>   `HUMAN-ORACLE.md` (same route as `analysis/round27/ORACLE-35563892.md`: hitfn20 at L=240, parity) before calling the lane
>   negative. Then update `VOL-S2-COMPLETE` and `MEASURED-CEILING.md` (its "about 48 % of the Py2.7-MT `exact` space not excluded"
>   line). Even after a NOISE verdict the negative is mixed-instrument: only ~56 pp of 2³² under panel-R36, 44.14 pp under the
>   Round 19 panel.
> - **Kit todo (not fixed):** `volunteer/verify_shard.py --full` requires identical histograms, so it would reject a genuine
>   aarch64/clang run such as PR #67's (candidate lists bit-identical, histogram bins ±1 from platform FP). Compare candidate lists
>   and totals exactly and histograms with a ±1-per-bin tolerance, or document the platform pin.
> - **C23 (PR #61, y22t19053, merged 2026-12-21):** mirror the contributor's `c23-models-v2` model bundle to a Dukotah release (so the
>   graded engine stays reproducible); ~~**reseal Tier D** with a key text outside that bundle (the sealed D is burned)~~ **Tier D
>   resealed 2026-12-20** (v2: new nonce, new texts, key 0.283 word-pair coverage vs the bundle's Latin model; v1 kept VOID as
>   `challenges/c23/tierD-v1-VOID.txt`; CHALLENGES.md §C23 "Tier D reseal"); next: grade the contributor's engine on v2 D, and decide
>   C and E; write the A/B reveal record when the owner OKs. Then run the decoder over LP2 under keyskip with panel-R36 registers as
>   plaintext models (CHALLENGES.md C23 "What a crossing changes"); that run decides the five reopened text-specific
>   running-key rows (see `R49-C23-BLIND-RUNNINGKEY-KEYSKIP.crossing_changes`).
> - **C19:** 4 of 6 targets reproduced (branchjosh-arch, PRs #53 and #60); `R11-N1-NUMBER-CHANNEL` and `R26-C-SEMANTIC-SEED-ZOO`
>   remain open.
> - **R22-D drop-cap set corrected** (#64, arbelonson-source): use Round 44 P1's 13 drop-caps + pages 56, 57; R22's
>   `illuminated_runes_read` string is wrong. Verdict unchanged; the R22 order/identity tests were not re-run on the corrected set.

> ## Round 49 (2026-12-11) — STOP NAMING THE GENERATOR. Read `analysis/round49/SYNTHESIS.md`.
>
> - **Key reuse (D1): negative.** Every section pair and page pair tested for a shared keystream, generator-agnostic.
>   Measured why page-level depth can hide: the plaintext-difference stream carries 0.012-0.083 nats/rune and the key-skip
>   filter shifts alignment every ~15 runes. **Use a paired real-data control for any pairwise statistic** — uniform random
>   streams gave z 6-15 false "hits" on real pages.
> - **Order-free recognizer (T1).** IoC of a self-consistent skip decode sees transposed, atbash'd/shifted and any-language
>   plaintext; the standing 24-rune screen and L=120 panel do not see transposed plaintext. Numeric streams (incl. φ(p)) at
>   every offset to 25,000 from 61 starts, keywords, 14,096 hashed phrases, ± F-interrupters: 0 flags (~142 M decodes).
> - **PHP mt_rand full 2^32 (T1e), sign −1: negative** (2026-12-12). 4,294,967,296 seeds; 74,448 screen-passers; one
>   reached 1.351 at L=240 and fell to 1.049 at L=480; 0 flags. Sign +1, canonical twist and `% 29` remain.
> - **bash 4.2 orbit under the order-free recognizer: negative** — 2 ABIs × 2 signs × keyskip1/2 × 77.6 M seeds, stage-2
>   best 1.103-1.124 vs bar 1.30 (`bash_confirm.json`). **Keyskip2 (± interrupters) for numeric streams and keywords:
>   negative** (stage-2 best 1.237 vs its own null 1.230).
> - **Every library text as a running key at every offset (T1c)**: 84 of 99 texts done, 551 M decodes, 0 flags (stage-2 best
>   1.149 vs random 1.144). Finish: `python run_texts.py` (resumes), `python texts_confirm.py`, `python ../ledger_rows.py`. Built-in control: LP's own ciphertext as key finds LP2 at
>   IoC 29.0 (masked).
> - **Spaces (W1/W2):** LP2's word lengths carry less order than prose in any of 10 languages and are not copied from any of
>   106 library texts.
> - **Binding conditional:** all T1 decoders assume output-side key-skip; V-DELETE / V-SILENT (R48/M1) are not represented.

> ## C5b CROSSED (2026-12-07, one day after it opened) — 86 doublet positions DO carry the information. Issue #30.
>
> - **Jben34 (Jad) crossed C5b** with a *normalized alternating-session marginal likelihood*: a dynamic program that marginalizes
>   over the initial slow/fast state and all 15 hidden change points, with generalized Gauss-Laguerre quadrature for the
>   length-weighted rate renormalization. Our sealed runs at `--streams 200` per class: seed 17559429790464058818 → false-win 0.045,
>   power **0.840** (Wilson 0.783–0.884); seed 1945530633613479919 → 0.045, **0.870** (0.816–0.910); pooled over 400 streams per class
>   **0.855** (0.817–0.886). Their pre-submission claim was 85.5 % / 4.5 % — it reproduced to three digits on seeds they never saw.
>   Ledger `R48-C5B-SESSION-DETECTOR`; artifact `challenges/examples/c5b_normalized_jben34.py`; logs in `analysis/round48/C5b-crossing/`.
> - **What it settles.** On the identical streams the free change-point scan (the published state of the art) scores 0.595 and the
>   plug-in oracle *handed the true change points* scores 0.920 — so marginalizing the change points recovers most of the oracle's
>   power without seeing them. The instrument question #19 left open is answered: 86 doublet positions carry enough information to tell
>   a session mechanism from chance, so a session mechanism for T7 is **not unfalsifiable in principle**. R45-T1's "not separable at
>   n = 86" must not be read as "no statistic can separate them".
> - **What it does not settle, and the next two asks (both put to the contributor in #30).** The detector hardcodes the gate's
>   published prior (15 cuts, contrast 1.8, alternating), so its power under a differently shaped session structure is **unmeasured** —
>   until that is measured this is a detector for this alternative, not an instrument for session structure. And nothing here says LP2
>   carries a session structure: that is **C18** (#32), still unclaimed and still the audit we cannot do from the inside.
> - **Side finding for every challenge:** `challenges/_sandbox.py` runs submissions under `python -I`, which does not see user
>   site-packages, so a file importing scipy/numba fails to load *after* the checker has spent its stream-building time. Noted in
>   `CHALLENGES.md`; install such deps with `python -m pip install --no-user`.

> ## Outside contributions (2026-11-30 / 12-01) — C11 CROSSED, C5's gate BROKEN. Read `CHALLENGES.md` and issues #19, #21.
>
> - **C11 crossed by Carcey** (#21): an exact hidden-step beam over (key pointer, previous cipher symbol, 4-gram LM context) reads
>   V-DELETE and V-SILENT with the key in hand. Our sealed runs, held-out text disjoint from its LM training books: V-DELETE 36/40 and
>   37/40 (pooled 73/80, Wilson 0.830–0.957), V-SILENT 40/40 twice, control 80/80, wrong-key bar 1.00. **Open item (1) below is half
>   done:** `R48-M1-C11-ALT-CONSTRUCTION-BASELINE` `reopens_if` is satisfied; the re-adjudication of the beam negatives under both
>   constructions is **C16**, which opens when the decoder is committed (`challenges/examples/`; its PR was requested). V-TWOLAYER stays
>   0/40 and is now **C13** (recover it, or exhibit a second reading at no greater shift cost; a free shift costs ~230 jumps vs the truth's ~40).
> - **C5's finish line is broken** (#19, PR #24 merged, `R48-C5-FINISH-LINE-FALSEPOS`): a tuned 4-parameter modulated-renewal generator
>   meets it on 17/20 flat-filter streams rejection-sampled to carry T7 by chance (`challenges/c5_gate_falsepos_check.py`). The evidence
>   ratio does not discriminate at n = 86. Not evidence that T7 is chance. C5 struck; **C5b** must score a prediction outside the doublet
>   positions and ship with a measured false-win rate (brief in `CHALLENGES.md`; the contributor is drafting a proposal).
> - **Rule on us, now in `CHALLENGES.md`:** no finish line ships uncalibrated against chance. **C14** (break a finish line) and **C15**
>   (finish one of the 13 compute-shaped `never-run`/`partially-run` rows) are standing. C2 and C3 now run submissions isolated
>   (`challenges/_sandbox.py`); C5 was the last in-process checker and is struck.

> ## Round 48 / M1 independent pass (2026-11-27) — THE LEAK IS NOT A COIN: filed. Read `analysis/round48/M1-INDEPENDENT-PASS.md` first.
>
> One lane, run as a fresh attempt outside the Round 48 plan below (which is **not started**). No solve; OTP-class unchanged.
>
> - **The pinned coin (`supp` 0.813) is a fit, not a mechanism** (`R48-M1-LEAK-MECHANISM-CENSUS`). A zero-parameter no-repeat picker over
>   m symbols (29 print; the others are silent but remembered) predicts N·(m−29)/((m−1)·29) doublets: 79 / 89 / 99 for m = 35 / 36 / 37
>   vs 86. A strict filter + 18.7 % deletion and a strict filter under a slow second layer also fit. None is separable from the coin
>   by any ciphertext test: all are the same process on the printed runes (RESULTS §1 addendum). Redraw-once (15), redraw-until-different (0), byte-level (398) and Latin-letter (115) rules are rejected.
> - **T7 is not a by-product** of any admitted mechanism (≤ 0.5 % of replicates reach r1 0.380).
> - **LP2 is not raw generator output** for Perl `drand48`, bash 4.2 (LP64/ILP32), glibc, CPython 2.7, MSVC, ANSI, minstd × all 2³² seeds ×
>   m 29–40 × 2 reductions × 2 rune orders × any alignment (`R48-M1-GENERATOR-REPRODUCTION`: 0 exact 14-rune hits, plants 24/24), nor with
>   1–2 extra draws at each word start (`R48-M1-GENERATOR-REPRODUCTION-WORDSTART`, 5 generators, plants 15/15).
> - The printed separators are not the picker's silent symbols (23/86 doublets straddle a word break; 19 expected by chance).
>
> - **The reference beam reads none of the alternatives** (`R48-M1-C11-ALT-CONSTRUCTION-BASELINE`): correct key in hand, 0/40 under
>   deletion, silent symbols and two layers (keyskip control 40/40). Published as challenges **C11** (decoder) and **C12** (generator hunt).
>
> **Open, in order:** (1) a decoder for the three alternative constructions (C11; `beam_v3` not yet run on them), then re-adjudicate
> the beam negatives under them. (2) Count the solved
> pages' plaintext alphabet (runes + the separators, punctuation and digits actually used) against the 35–37 prediction. (3) No further
> generator sweep without an artifact naming the generator or seed width. (4) The Round 48 plan of record below.

> ## Round 47 closeout (2026-11-25) — CLOSE THE CAVEATS, OPEN THE HEAVY LIFTS: filed. Read `analysis/round47/SYNTHESIS.md` first.
>
> **Findings.**
> - **Transcription:** a third blind reader (T2) reads S1's 27 window-line family glyphs, 26/27 = canon. Disputed gpos **276, 5054,
>   6054 go to canon**. **gpos 9877** (canon D; S1 and T2 read M; template D 0.969) is `canon-error-candidate`, **flagged for the
>   oracle**, not applied. An M there would make an MM doublet with 9876, so the doublet rate favours canon D about 5.3 : 1 (R47-X1).
>   Bounds: O/A/AE ≤ 4.6 %, M/D ≤ 19.9 % (13.4 % if upheld).
> - **All R45-voided word rows are now measured** (L1 in R46 + L2 here): R38-C2-G3 re-run under fragment conventions C0/CS/CE
>   (768 decodes, all below bars, power 1.00 under (a)/(b)); R38-WORDNET, R38-FREQRANK, R39-SENSE power measured 1.00 through their
>   own glue; real CS/CE re-runs below bars.
> - **(b′) is a decoder limitation, not an information barrier, for bounded key families.** With the key in hand the (b′) loss is the
>   decoder's, not the information's (segmentation beam 0.962 / 0.976, R47-X1). With an unknown key from a 65,536-key family, ranking
>   + arrangement beam recovers 78–88/100 (R47-H2). Word-indexed negatives can be re-adjudicated with an arrangement-aware decoder.
> - **V-BACK** (backstepping rejection loop) is a gap in `beam_v3`: correct key scored as noise, 0/40. Closable: one backstep relation
>   recovers 32/40 (dev seed). No evidence LP2 uses it.
> - **Public challenges C7 (corpus forge), C8 (non-English adjudicator), C9 (V-NULL loop decoder)** are in `CHALLENGES.md` with
>   checkers that run submissions isolated in a `python -I` child (R47-H2; all X1 cheats now fail). **C10 is retired** pending
>   Round 48 (its pre-registered rule put the finish line at 1.10).
> - **OTP-class unchanged.** LEDGER: **420 rows**.
>
> ### Round 48 plan (SYNTHESIS §4) — CONTINUE, narrow, in-house
>
> 1. Backstep-aware beam: add a BACK relation to `beam_v3`, certify on the C3 gates and sealed V-BACK plants, then re-adjudicate the
>    beam-based negatives under V-BACK.
> 2. Arrangement-aware decoder for word-indexed rows under (b′) where the key family is bounded (U2b first, then R41 W1–W4, G3, lexicon rows).
> 3. Relaunch C10 with a finish line that passes its own rule.
> 4. Oracle / high-resolution ruling on gpos 9877.
> 5. R46 §4.5 hygiene carry-overs: rebuild `stones/dataset.npz`; canonical lineage for 2 separators + 5 grid cells; wire
>    `check_prereg_stamps.py` into CI; consensus-clustering check before reusing O/A/AE candidates.

> _Superseded in part by the Round 47 closeout above:_ Round 47 plan items 1–2 below are done (9877 still open for the oracle);
> R38-C2-G3 is re-run and the lexicon rows' power is measured; "every word-indexed row is at ≤ 0.033 power under (b′)" is a
> statement about each row's own printed-length decoder, not blindness.
> ## Round 46 closeout (2026-11-24) — REPAIR THE WORD INSTRUMENTS, TEST THE TWO LEADS: filed. Read `analysis/round46/SYNTHESIS.md` first.
>
> **Findings.** One correct printed-word loader (`analysis/round46/L1-word-loader/words.py`, 2,896 LP2 words) re-measured the ten
> R45-reopened rows (dated R46 note on each; statuses left as recorded):
> - **R41-R14 is re-run and negative at full power.** Its old page power was ≈ 0.64 (weakened, not blind; R46-X1).
> - **SKELETON is at chance.** It is conditional on in-order spaces.
> - **R37 U2b/U3 and the 7-gram hold.** The R38/R39 lexicon rows have identical real decodes; their glue power is not measured.
> - **R38-C2-G3 was not re-run.** R40-R31 is not word-indexed.
> - **If the printed lengths are not the plaintext's (b′),** every word-indexed row is at ≤ 0.033 power.
>
> The **2-rune deficit replicates across the whole text**, but whether it is extreme for English is register-dependent (T1
> uninformative; *Paradise Lost*). The line-break lead stays descriptive. **`stones/alignment.json` is repaired** (v1 kept;
> 86/86 classifier disagreements resolved), and the "450 O/A/AE" count is a clustering-basin artefact (258-glyph stable core;
> doctrine R5 example amended). A **second blind reader** finds 0/279 canon errors (bound ≤ 2.1 % pooled; O/A/AE ≤ 5.2 %,
> M/D ≤ 14.8 %). **OTP-class unchanged.** LEDGER: 384 → 400 rows at R46 close.
>
> ### Round 47 plan (SYNTHESIS §4) — CONTINUE, narrow
>
> 1. Blind re-read of S1's 4 remaining disputed positions (gpos 276, 5054, 6054, 9877) and the 27 window-line family glyphs.
> 2. Re-run R38-C2-G3 through `words.py`, with a stated fragment convention. Plant the R38/R39 lexicon glue.
> 3. Lead (i): collect Greek/Hebrew/Norse and more archaic-verse reference corpora. Then pre-register a held-out test with its
>    outlier handling fixed in advance; no post-hoc re-analysis.
> 4. Lead (ii): more LP1-like word-aware data. Re-plant through `struct()/summ()`.
> 5. Hygiene: rebuild `stones/dataset.npz` from the v2 map; settle the canonical lineage for 2 separators and 5 grid cells;
>    wire `check_prereg_stamps.py` into CI.

> _Superseded in part by the Round 46 closeout above:_ the Round 45 plan below is done. "Ten word-indexed rows are reopened"
> now has per-row verdicts. The R41 "25–91 % page recovery" now has a measured page power of ≈ 0.64.
> ## Round 45 closeout (2026-11-24) — THE SPACES ARE NOT THE WORDS: filed. Read `analysis/round45/SYNTHESIS.md` first.
>
> **Findings.** LP2's printed word breaks are **not the plaintext's words in order**, at any scale (`R45-W1-ORDER-SCOPE`,
> power 1.00; X1-upheld). The standing instrument stack (beam_v3/pf_v4/panel-R36/bars_v3) is **space-blind by
> construction**, so the core negatives are unaffected. **Ten word-indexed rows are reopened** (conditional on in-order
> spaces; list in `ELIMINATION-LEDGER.md` Round 45 and `R45-I1-DECOY-SPACE-REOPEN-LIST`); R41's word-sum self-key also had a
> line-break loader bug (25–91 % page recovery even with true spaces). Transcription **verified** where it matters (S1/S1b).
> **T7 hardened but unexplained:** not a rate change, no mechanism reproduces it, top-gap concentration is chance-level (X1).
> `HUMAN-ORACLE.md` §3 amended (word-salad order is not by itself grounds for `NOISE-CROSSER`). LEDGER: **384 rows**.
>
> ### Round 46 plan (SYNTHESIS §4) — CONTINUE, narrow
>
> 1. **One correct printed-word loader** (W1 rule: `- . & $ §` and numerals break; `/` and `%` do not). Re-run R41 W1–W4
>    with it, and recheck R37 U2b/U3, with **planted shuffled-within-sentence controls on LP2's real layout**.
> 2. **Pre-register** the 2-rune-word test (LP2 15.5 % vs ≥ 19.7 % English) and the line-break test (71 % in-word vs LP1 53 %).
> 3. **Repair `analysis/stones/alignment.json`** from S1's `corrected_map.json`.
> 4. **A second independent reader** for the look-alike classes (O/A/AE, M/D), fully blind — closes S1's single-reader caveat.
> 5. **T7:** no generation-model sweep is warranted; separating mechanisms needs an independent stream of filtered
>    events, and none is known.
>
> Housekeeping: Fable52 scripts hard-code external paths (`X1-redteam/AUDIT.md` §6); PREREG addenda must carry a sha256
> stamp in the run log (T1's practice).

> _Superseded in part by the Round 45 closeout above:_ the kickoff's "T7 ... is distributed rate heterogeneity" (R45-T1: no
> rate change; R45-X1: neither one void nor distributed is established) and "lanes ... are open" (all filed).
> ## Round 45 kickoff (2026-11-23) — THE SPACES ARE NOT THE WORDS. Plan of record: `analysis/round45/CAMPAIGN-PLAN.md`.
>
> **Printed LP2 word breaks carry no word-order grammar** (adjacent word-length MI z≈+0.5 vs solved-LP +7.4 at 875 words;
> found by FlareZ123, replicated by the Fable 5.2 pass in `analysis/fable52/`). Every lane that reads the printed spaces as the
> plaintext's words in order is now conditional (`R45-IMPORT-WORDLEN-GRAMMAR` lists them). M0 folded 14 rows into `LEDGER.json`
> (**365 rows**): FlareZ123 exact all-key bounds on D-03 (periodic maps), D-04 (predecessor tables), R12-C1 (plaintext history m=4–7),
> the doublet-as-marker reading, plus agreements (p0 red 13, pp49–51, p27:93) and one rejection (p50 leading-zero enrichment).
> **T7 stays live:** it is distributed rate heterogeneity (not one void; "1,649-rune doublet-free span" = three gaps 400/712/537 with two
> doublets inside), it survives chapter/page/word-line conditioning, and the line-occupancy null that seemed to explain it is saturated
> (power 0.04). Lanes I1 (decoy-space audit), W1 (what are the spaces), T1 (T7 mechanism), S1 (transcription audit), X1 (red team)
> are open. Details: `analysis/round45/M0-imports/RESULTS.md`, `docs/CROSS-LEDGER.md` (FlareZ123 added).

> ## Community update (2026-11-17) — T7 independently REPLICATED; page numbering fixed
>
> **njloof/cicada-lp2-sweeps campaign #10 replicated B3/T7** with its own nulls (p=0.0006) and localized it _(localisation superseded by R45-X1: the top-gap concentration is what chance produces at this r)_: not smooth
> drift but a localized slip-rate change: three consecutive large doublet gaps (400/712/537 vs ~151 typical) spanning
> stream pos 2739–4388, internal doublets at 2740/3140/3852 ("doublet-free void" was a mislabel, corrected per njloof
> #13, 2026-11-19; read "replicated" as "reproduced": same 86 sites, independent nulls). R45's T7 lane should plant
> LOCAL gap structure and add a gap-length statistic (logged in the `R44-W2B3-D01-FALSIFIER` row notes). **Page numbering (#14):** segment index =
> book page − 1 from 50 on; book p50 has no runes; book p55 = seg 54 and is transcribed; "canon p55" = book p56 (AN END).
> See `data/PAGE-NUMBERING.md`. Campaign VII hex marked superseded at idx 45/50/246. New: `CONTRIBUTING.md`,
> `docs/OPEN-LANES.md`, `docs/CROSS-LEDGER.md`, issue templates — outside agents now have a claim/submit path.

> ## Round 44 closeout (wave 1 2026-11-09, wave 2 2026-11-09→11) — THE PAGE AS A PHYSICAL OBJECT: filed. Read `analysis/round44/SYNTHESIS.md` first.
>
> **The scaled armada: Fable planned a 16-cell matrix, sub-agents swept it, judgment stayed at X1.** 22 cells
> ran across 2 waves; every decode family is a **powered negative (8–19 bar-units)** EXCEPT one live positive.
> **B3 / T7 — the anti-repeat filter's slip rate is NON-STATIONARY across the book** (per-1,000-rune doublet
> blocks [8,3,7,2,6,9,10,8,11,2,9,6,5], gap autocorr +0.380, battery p=0.0010; X1's own independent
> permutation null p=0.00025). Filed `measured`, never certified — a generation-process anomaly, the single
> best-aimed Round 45 lane (needs an ordering-sensitive statistic + smooth-heterogeneity plant; ties to the
> A-LOCUS/D-01 stack). **Everything else closed:** wave 1 P1 red-ink census corrected+read in full (187→213
> red runes) / P2 p15 grid / P3 punctuation / P4 blob-pads / R1 51-key resets — all NEGATIVE, and the UNIQUE
> boundary-crossing 7-gram confirmed. Wave 2 A2 killed both 7-gram cipher readings incl. the new p55 crib;
> C2 killed all-pairs page-keying (6.4M decodes); B1 hash-stride, B2 cuneiform, A4 chained, C8 delta-k≥7 all
> NEGATIVE; C3 mirror residue byte-exactly identified; C5 stationarity powered 0.075→0.975; C6 short pages
> at honest bars NEGATIVE + found **canon p55 is ciphertext** (premise fix for 4 sweeps); A1 built the
> short-stream null (L<13 recognizer floor → 30-bit dot stream stays measured-only). `LEDGER.json` **348 rows**,
> 0 unsound. **HUMAN-ORACLE QUEUE (owner, ~10 min each, nothing certified):** B4 p55 "ghost tree"
> (`W2-B4-trees/ORACLE-T4-p55-ghost/`), C1 figural-motif fire (`W2-C1-motifs/ORACLE-S1S3/`), B3 T7
> (`W2-B3-doublet-sites/ORACLE-T7-QUEUE.md`).
> **RESUME-LANE TAIL (in flight across sleep cycles — not yet filed):** A3 reset+skip full grid (sweep running),
> C4 stego ARM-G (ARM-D done clean/unfiled, ARM-G partial), C7 audio (page ~45/55), C9 homophonic
> (~1422/2001 rows), B4 S3 deconvolution (running). All under the new **dead-man rule** (>30-min arms heartbeat;
> no wave closes over a cell with no closing stamp — binding from R45). They file into a follow-up commit.
> **Next:** `analysis/round44/SYNTHESIS.md` §6 — Round 45 is narrow by design (T7 follow-on + oracle reads +
> a short-recognizer instrument lane + fold the tail). Owner decisions still pending: WATCH band, R13 DIRECTION,
> KDF sign-off, `with_degenerate` default, N5/N4 bundle. **S1 snapshot export already LAPSED (R43-D1).**

> ## Round 43 closeout (lanes 2026-11-03, X1 + closeout 2026-11-05) — FIRST PRINCIPLES: THE FRESH ARMADA: filed. Read `analysis/round43/SYNTHESIS.md` first.
>
> No survivor — the product is a **measurement of the hypothesis space**. Six blind agents (X1-audited
> BLIND-CLEAN; primary material only, no ledger/analysis/web) independently re-derived the central verdict
> (6/6 on the output-aware chained/filtered cipher; the doublet suppression, the pp49–51 payload and the
> 05.jpg magic square all re-found blind). X0 adjudicated their 34 deduplicated hypotheses against the
> ledger: **17 CITED (zero letter-stream items missed — the strongest external validation the elimination
> record has had), 9 REOPEN (all self-disclosed edges), 7 NEW + 1 split — every NEW item is a
> never-represented PHYSICAL-PAGE channel** (red ink at 4/6 convergence; the p15 4×4 grid; punctuation
> identity; onion blobs as per-page pads; …). **F5b-T:** the recovered onion-2 timing channel is witness-
> consistent (112/255 intervals attested, exact agreement at every overlap) and **NEGATIVE as keystream**
> (plant 3/3, 1,906,740 cells, best pmax 5.36 vs bar 18.10; X1 NO-ERROR-FOUND). **D1:** the R42-S1 export
> LAPSED — the Vercel project was deleted ~24 min before the lane ran, snapshots + sandbox destroyed;
> verdict unaffected (local shas); lesson filed: pull load-bearing artifacts into the repo before a lane
> closes. **F6:** payload×onion-blobs, blob structure, page-56-hash-as-key all null; T4 blobs identified
> (complete JPEGs). **F5a/F5b** (committed 11-03): Wayback leg closed R36-O2's caveat; the IRC hunt
> recovered the timing channel + confirmed 0-57 ordering byte-exact. `LEDGER.json` **309 rows**, 0 unsound;
> full gate green. **Next:** `analysis/round44/CAMPAIGN-PLAN.md` — THE PAGE AS A PHYSICAL OBJECT (P1
> red-ink channel first). Owner decisions still pending: WATCH band, R13 DIRECTION, KDF sign-off,
> `with_degenerate` default, N5/N4 bundle.

> ## Round 42 closeout (lanes 2026-11-02, X1 + closeout 2026-11-03) — THE WASTING ASSET AND THE OPEN CELLS: filed. Read `analysis/round42/SYNTHESIS.md` first.
>
> No survivor. **S1** recovered the S2 window-2 end state **byte-exact** from the expiring snapshot (sha-verified
> STATUS.json): 0 claim-bar hits, best 7.3071 vs the 7.6342 claim bar; 2³² cursor coverage 47.95 → **52.05 %**
> (mixed-instrument — only 7.9 pp is panel-R36-judged). The Round 38 recovery debt is paid. **S3** built the real
> bash 3.2 binary from the pinned tarball (`RANDOM=1` first-20 = verification.json 20/20) →
> `R40-B1-BASH32-RANDOM-AUTOSEED` flips partially-run → **negative** (real-binary L1). **The three "blocked"
> artefact cells all ran, all negative at 12-register power:** C1 R35 keytexts (23 intact texts, best 5.479 vs bar
> 17.42 — and **10 of the 33 are corrupt globalgrey 404 captures**, recorded not-covered-pending-refetch); C2 R36
> dated pads (523 MB, best 5.003 vs 16.94); C3 the 43 auto keys re-derived from the present raw, MIDISCV+WORKING
> reproduce (best 5.496 vs 17.09). Cells H7×F4, H8×F4, H7×F9 + 43-B1 → **TRIED (panel-R36)**. **X1: 23/23
> independent checks PASS, 0 fails**; one bounded FOUND-DEVIATION — the C lanes planted no fresh controls through
> their own glue (declared pre-output; negatives 11–12 below bar; binding rule for future artefact lanes).
> `LEDGER.json` **304 entries**, 0 errors, 0 unsound negatives; `check_ceiling.py` PASS.
> **S2 (PHP retry) and I1 (WATCH band + widened screen) were NOT run in Round 42** — they head Round 43; the whole
> B2 offset remainder (110.5 of 116 cells) stays gated behind the widened (k≤3–4) screen's measured power.
> **TIME-SENSITIVE:** the S1 full candidate lists live only sandbox-side — snapshot
> `snap_Rw1QyGFA39to1dV9rR8qA8WJEgm6` **expires ~2026-11-09** (persistent sandbox `r42-s1-recovery` also holds
> them). Export to the laptop or record a deliberate lapse (Round 43 lane D1). Summaries + shas are already local.
> **Owner decisions pending:** WATCH band (pmax > 7.10 → L=240 decode + human look); the snapshot export-or-lapse;
> R13 DIRECTION open→negative; KDF noise-crosser sign-off; `with_degenerate` SWEEPROW default; the N5/N4 L=240
> bundle read.
> **Next:** `analysis/round43/CAMPAIGN-PLAN.md` — FIRST PRINCIPLES: THE FRESH ARMADA (owner-directed 2026-11-03,
> supersedes the same-day "screen and remainder" draft; that draft's lanes defer to Round 44). Blind re-derivation
> agents on primary material only + total physical-channel inventory + the hand-feasibility constraint, all behind
> a ledger-diff firewall (X0: cite the row or PREREG as new — never re-run eliminated lists); plus the
> verified-open stored-material threads (the R36-O2 Wayback leg that was BLOCKED not searched; payload-as-
> ciphertext; the 256B payload × the 256B onion-2/3/4 RSA hex cross never run; T2/T3 blob identification). D1
> snapshot export-or-lapse still first (~2026-11-09).

> ## Round 41 closeout (coordinator + X1 parts A/B, 2026-11-02) — THE BAR OF RECORD: filed. Read `analysis/round41/SYNTHESIS.md` first.
>
> No survivor. **I1** refit the twelve-register null on the real sweep-survivor population: the bar of record is
> `bars_v3(family="survivor12")` — ≈9.34–9.44 at actual N, 10.46–10.49 at N=1e6 (an upper bracket; true 1 % level
> ≈7.1–10.5); all 34 Round 36–40 best rows re-judged, **0 cross** (stored best 7.10 sits ≥2.3 below); the withdrawn KDF
> flag stays withdrawn (6.528 vs 7.438). Every null12 "actual-N" number in rows and on `MEASURED-CEILING.md` is
> superseded and patched (`check_ceiling.py` PASS). **B2** filed from X1's corrected text: four LP64 offset/sign cells of
> the bash 4.2 orbit (77.6 M seeds each; offset 3 half), 0 flagged, best 6.831 vs 9.344; the misaligned control is
> relation-specific (offset 1: keyskip1 10/15, keyskip2 0/15) — only 4.7 % of the 116-cell offset×sign×ABI axis is
> measured, and offsets ≥3 need a widened (>2-skip) screen before they can be swept honestly. **C1** re-scored R14/R15
> from the recovered campaign7 code (archived bests reproduce exactly): both **negative** under matched nulls, 120/120 +
> 144/144 plants recognised; cells H4×F3, L2×F3, L15×F2 → TRIED; R44 killed by its own control (0.743–0.815 < 0.90).
> **X1 part B found the round's blind spot:** C1's "artefact absent" checks ran in a fresh clone where gitignored corpora
> don't exist — **four cells are NOT blocked**: the R35 keytexts (33 texts), R36 dated pads (523 MB), 43-B1 OSINT raw
> (all six year files) and the R44 expand books are all present in the canonical tree, three with zero network. Also
> X1-B: a float32 tie recount at R14-b1000/P (p 0.854 vs 0.833, decision unchanged; page-level nulls need blocks <
> page length), and the documented full pytest gate had been red since Round 32 (repaired; CI runs a subset — run the
> full gate). `LEDGER.json` **299 entries**, 0 errors, 0 unsound negatives.
> **Sandbox lanes S1/S2/S3 were NOT run in Round 41.** **TIME-CRITICAL:** the S2 window-2 snapshot
> `snap_ff0SWU76EW32OqbWJvp00fnORypR` (window open since 2026-11-01 00:00 UTC) **expires ~2026-11-06** — recover it and
> export the R36/after-window-1 lists FIRST, before any other Round 42 work.
> **Owner decisions pending:** the WATCH band (rows with pmax > 7.10 get an L=240 decode + human look — recommended
> before the next mass sweep); R13 DIRECTION open→negative; KDF noise-crosser sign-off; `with_degenerate` SWEEPROW
> default; the N5/N4 L=240 bundle read.
> **Next:** `analysis/round42/CAMPAIGN-PLAN.md` — THE WASTING ASSET AND THE OPEN CELLS (S1/S2/S3 before the snapshot
> dies; the four unblocked artefact cells C1–C3; WATCH band + widened screen I1; B2 remainder deferred behind it).

> **Round 40 X1 (red-team, 2026-10-31):** B1 (bash 3.2 / 4.0 / 4.1 / 5.1), B3 (English-era grids), C1 (46 cells) and I1 (re-plants) are filed; no survivor; `LEDGER.json` now holds **290 entries**; `MEASURED-CEILING.md` refreshed (`check_ceiling.py` PASS). X1 FOUND-ERROR (all bounded; `analysis/round40/X1-redteam/RESULTS.md`). **Sandbox lanes S1/S2 were not run in Round 40; lane B2 (key offsets) was still sweeping and is not audited.** **Time-critical (unchanged):** recover S2 window 2 from snapshot `snap_ff0SWU76EW32OqbWJvp00fnORypR` after 2026-11-01 00:00 UTC and before ~2026-11-07, export the lists, then persistent-session windows; the PHP retry persists control and FPR first. **Owner decisions pending:** whether R13 DIRECTION moves from `open` to `negative`; the KDF noise-crosser (adjudicated by the coordinator, X1 concurs); whether the null12 bars are refit on the survivor population. **Still open:** the R14/R15 re-score from the archived code; the five other blocked C1 cells; bash 3.2 binary check; the 5.1 PIE orbit; B2 offsets.

> **Round 39 X1 (red-team, 2026-10-31):** read [`MEASURED-CEILING.md`](MEASURED-CEILING.md) first (what is excluded at what power, and what is not). P1/T1/C1 are filed, I1 too; no survivor; `LEDGER.json` now holds **262 entries**. X1 FOUND-ERROR on the page and checker (all bounded; `analysis/round39/X1-redteam/RESULTS.md`). **Sandbox lanes S1/S2 were not run in Round 39.** **Time-critical (unchanged):** recover S2 window 2 from snapshot `snap_ff0SWU76EW32OqbWJvp00fnORypR` after 2026-11-01 00:00 UTC and before ~2026-11-07, export the lists, then persistent-session windows; the PHP retry persists control and FPR first. **Owner decisions pending:** the N5/N4 L=240 bundle read; whether the page's scope edits stand; whether `with_degenerate` becomes the SWEEPROW default. **Still open:** the 18 F5 cells' clue-specific readings (now PARTIAL, not NEVER); the 14 EN_MODERN-only controls re-planted in LATIN/GREEK/EN_NOVOWEL; `skip_by_two` re-runs of the SHA/KDF/public-pad grids; the Marsaglia CDROM (77 of 756 units); O4 `matrix.md` table bodies still say NEVER 68 (true after Round 39: 0 NEVER, 25 PARTIAL).

> **Round 38 X1 (red-team, 2026-10-31):** S1/S2/C1/C2/I1/I2 are filed; no survivor; `LEDGER.json` now holds **256 entries**. X1 FOUND-ERROR x12 (all bounded) -> `analysis/round38/X1-redteam/RESULTS.md`. **Time-critical:** recover S2 window 2 from snapshot `snap_ff0SWU76EW32OqbWJvp00fnORypR` after the Vercel quota resets (2026-11-01 00:00 UTC) and before ~2026-11-07, and export the R36/after-window-1 lists (snapshots expire ~2026-11-06). **Owner decision pending:** the N5/N4 L=240 oracle bundle (`round38/C2-never-cells/n5n4/oracle/bundle.json`; expected NOISE-CROSSER, matched-null p 0.16 / 0.74). **Still open:** 18 NEVER F5 (semantic) cells and sense-similarity readings of "meaning" (C1 tested only the first-synset file offset); 34 O4 cells closed only as "no operation stated"; a page-matched null for the V2 geometry render; the pre-registered I1 D2 never run; O4 `matrix.md` table bodies still say NEVER 68 (true after Round 38: 18).

> **Round 37 X1 (red-team, 2026-10-30):** the untried clue readings (C1/C2/C3) and the 12-register plumbing (T1) are filed; no survivor; `LEDGER.json` now holds **244 entries**. X1 FOUND-ERROR x5 -> `analysis/round37/X1-redteam/RESULTS.md`. **Still open:** the semantic reading of "their meaning is the road" (19 NEVER F5 cells) and C1's skipped literal alternatives (lagged cipher-word pointer, printed-line sums, C-2016-6/7); N5 top rows at L=240; a power-adequate U8 glyph recognizer; O4 `matrix.md` still says NEVER 68 (true: 60 after Round 37). **Time-critical:** the sandbox S2 window lists expire ~2026-11-06 and are not exported. I1 (free null) and I2 (pf_v4_12 orbit re-screen) were audited last and filed: I1 measured (free licensed at L=240 for 10 registers, L=400/729 for 12; O3 cell = noise), I2 negative (every register screen power >= 0.952, 0 flagged).

> **Round 36 closeout (coordinator, 2026-10-30):** B1 landed — the whole persisted bash orbit (276,242 rows)
> re-decoded under the 12-register panel-R36: **0 flagged**, best 7.065 (seed 1354603465 again) vs 8.04 bar; reach
> GREEK 0.91 / HEBREW 0.68 / NORSE 0.64 because pf_v4 was frozen on nine registers → Round 37 I2 recalibrates it.
> Read `analysis/round36/SYNTHESIS.md`. **Next:** `analysis/round37/CAMPAIGN-PLAN.md` — THE UNTRIED READINGS: the
> composed map → road → direction rule, LP1's own numbers as a key schedule, the 2016 clauses as seeds (O4 U1–U3), the
> recognizer/index/geometry readings (U4/U7/U8), the English-only clue readings re-scored under the repaired
> instrument (U5/U6), 12-register tooling, an L-matched `free` null.

> ## Round 36 (2026-10-30) — THE 12-REGISTER PANEL, THE RE-GATE, AND THE CLUE AUDIT: filed (B1 still sweeping at X1's audit). Read `analysis/round36/X1-redteam/RESULTS.md` first.
>
> No survivor, no crosser. **I1** Greek/Hebrew/Norse registers pass the power gate (1.000 at L=120/240) and no existing register loses power.
> **P1** panel-R36 (12 registers, built from disk, 53 hashed inputs, byte-reproducible under three hash seeds, sha `a0682f0c…`) is the recorded S2 gate;
> the Round 19 gate is retired (`P1-panel-r36/GATE-CHANGE.md`: S2 rows after it are a NEW measurement). **S1** engine self-test 64/64 exact, then one 35-min sandbox
> window: **+54,967,546 seeds, 0 crossers, best 7.1256** — but the 45.418 % cursor coverage is MIXED-instrument (44.138 % Round 19-gated + **1.28 % panel-R36**).
> **B2** the four PHP cells re-run awake with rows persisted: 0 flagged, best 6.608 vs 7.941; its tier-b seeds are the first 199 blocks of the SAME
> `default_rng(3301)` stream R32-B2 already drew 318 blocks from (no new key space, higher screen power). **I2** pf_v4 power ≥0.94 on ILP32/PHP. **I3** the two-margin D5c rule
> FAILS at L=150 (SEAL_PASS=false; pause seal work). **O3** the recurring near-miss (bash 4.2 seed 1354603465, 7.068) is the order statistic of the sweep (NOISE; held-out windows at null level).
> **O2** no alternate-format source found (Wayback leg unsearched). **O4** clue-coverage matrix: 68 NEVER cells of 140 applicable (X1: ≥2 misclassified), 53 English-only/legacy; top untried readings in `O4-clue-coverage/untried.md`.
> **X1** found hash-seed-dependent Hebrew mapping in I1, the mixed-instrument S1 wording, B2's wrong patch id and shared seed stream, two O4 cells.
> **Next (Round 37):** see `analysis/round36/X1-redteam/RESULTS.md` section 7 (U1–U3 composed clue readings; re-score the R10/R11/R22-C streams under the 12-panel; S2 windows; PHP remainder; deferred tooling fixes).
>
> ## ~~Round 35~~ (2026-10-30) — THE SKIP-TOLERANT SCREEN: shipped (the "Next:" at its end is superseded by Round 36 above). Read `analysis/round35/SYNTHESIS.md` first.
>
> No survivor. **I1** `pf_v4` (Viterbi over ≤2 key skips in the first 24 runes, nine-register lse) lifts natural-rate
> head-screen power to **0.95–0.99 in every register** (EN_NOVOWEL 0.98; pf_v3-equivalent was 0.65–0.78), FPR 8.4e-4,
> at 10.9× the cost. **B1** both bash 4.2 `$RANDOM` auto-seed orbits (77.6 M seeds each, fraction 1.000) re-screened
> with it and decoded by beam_v3 under the observed null: **0 flagged**; best 7.068 (seed 1354603465, keyskip2 — the
> same near-miss since Round 32) vs 8.06 actual-N bar. Rows persisted (276 k). The bash orbit is now a negative at
> reach ≈0.95–0.99 across the nine registers. **P1** original KJV + Mabinogion restored byte-exact (capsule now PASS);
> **the Welsh corpus is unrecoverable** (no source ever recorded; 4b3fd926…, 524,561 B) → the Round 19 panel cannot
> be rebuilt → **S2 stays parked; S1 skipped with cause.** **I3** the pre-registered linear D5c rule FAILS at
> L=150/300/400 on new keys → retired; SEAL_PASS=false. **B2** the last unmeasured payload legs (R30-B1 T2/folly,
> R30-B2 folly/2.jpg) measured under the promoted canon: unchanged. **X1** corrected the coordinator's R34-B1 write-up
> (bash rows had not been persisted; PHP tier was mostly prefiltered; 0.061 % was a sleep artefact).
>
> **Next:** `analysis/round36/CAMPAIGN-PLAN.md` — Greek/Hebrew/Norse registers (absent since Round 32) → 12-register
> panel → re-adjudicate the persisted R35-B1 survivors; a NEW recorded panel to re-gate the S2 engine (Welsh-free,
> governance change recorded) → S2 window on the sandbox; pf_v4 power on ILP32/PHP keystreams + PHP tier awake with
> rows persisted; a D5c successor pre-registered on independent keys.

> ## Round 34 (2026-10-29/30) — CLOSE THE LOOP: shipped. Read `analysis/round34/SYNTHESIS.md` first.
>
> No survivor. **B1** screened the FULL bash 4.2 `$RANDOM` auto-seed orbit (both ABIs, 77.6 M seeds each) with a
> register-aware head prefilter and decoded 162 k survivors with the register-aware beam under an observed null: 0
> flagged (best 7.068 = the Round 32 near-miss seed again, vs 8.12 actual-N bar). PHP prior-dense tier full, uniform
> tier 0.061 % of 2³². **The remaining hole is the head screen:** 37–51 % of true-key heads contain a key skip and
> pass the screen at only 0.19–0.34 (X1) → orbit reach ≈0.65–0.70, not the beam's 0.98. Round 35 I1 = skip-tolerant
> screen. **I1** v3 has an observed Gumbel null (`round34/I1-v3-null/bars_v3.py`; L≥120, keyskip1/2 only).
> **P1 + coordinator:** `canon_256.bin` is now the R19-C1 resolved payload (every re-runnable reader re-fed first,
> none changed; superseded bytes kept); capsule manifest refreshed, verifier CRLF-tolerant (INTACT-FAIL 13 → 2 labelled
> substitutes). **S1 (Vercel sandbox):** fixed grind27/28 compile clean and pass 4/4 resume tests on copies — **S2
> resume is blocked only by the missing Round 19 panel (sha 14a23d36…)**; PHP 5.6 `mt_srand(1); mt_rand()` =
> 1244335972 matches `php_mt.py`; Ghostscript band tightened to **9.05–9.14** (9.04 ships the ICC file but does not
> embed it). **I3:** D5c calibrates at L=120/180/240/400 (recipe 1, `m_NV≈0.055·L`, post-hoc); SEAL_PASS=false.
> **X1:** I2's "0.998 prefilter power" was an artefact of skip-free plants (operative ≈0.66); I1's "not Gumbel" alarm
> was a like-for-like error; Round 33 I2's "earned" relations struck.
>
> **Next:** `analysis/round35/CAMPAIGN-PLAN.md` — skip-tolerant head screen + bash orbit re-screen; restore the Round 19
> panel byte-exact (fetch original corpora) and, if it matches, resume S2 for a stated window on the sandbox;
> pre-registered D5c rule; the R30-B1/B2 T2/folly payload legs.

> ## Round 33 (2026-10-29) — THE REGISTER-AWARE BEAM: shipped. Read `analysis/round33/SYNTHESIS.md` first.
>
> No survivor. The beam now searches all nine registers (`round33/I1-register-aware-beam/beam_v3.py`, panel-max
> design): **EN_NOVOWEL recovery 0.72 → 1.000** with the correct key, no other register loses > 0.012, 1.4–2.3× cost.
> Every stored survivor row of R32-B1 (bash `$RANDOM`) and R32-B2 (PHP `mt_rand`) re-decoded through it: 404,284 rows,
> coverage 1.00 of stored survivors, 0 flagged (best 7.068 vs modelled bar 8.373). **The orbits were never searched
> with a NOVOWEL-aware prefilter (0.47 power) — that is Round 34 B1.** The Round 18 `skip_by_two` doublet prior
> (0.84 %) does not replicate (≈0.60 % for every construction incl. keyskip1) — superseded, relation kept.
> Corrected payload bytes flip nothing in B-04/E-01/E-02 (R17 not re-runnable). Issue #12 separator correction landed
> (two gaps, outside provenance); p27:93 = U; LP1 read-gate failure is image coverage (one 75-rune block), not
> substitution. X1: the Round 32 C-engine patch could never have compiled — fixed, still **unbuilt**; S2 stays
> do-not-resume. SEAL_PASS=false (D5c holds at L=240, fails at L=120).
>
> **Next:** `analysis/round34/CAMPAIGN-PLAN.md` — v3 null of record, NOVOWEL-aware prefilter + the two orbits under
> v3, payload promotion done safely (five more readers + capsule manifest), D5c `m_NV(L)`, and a Linux sandbox for the
> C engine / PHP 5 reference / Ghostscript render kill test.

> ## Round 32 (2026-10-28) — INSTRUMENT & RED-TEAM armada: shipped. Read `analysis/round32/SYNTHESIS.md` first.
>
> Eight lanes, all with passing positive controls, all filed in `LEDGER.json` (290 rows as of the R40 X1 merge, 2026-10-31; was 262 at R39 X1, was 256 at R38 X1, 244 at R37 X1, 220 at R36 X1, 181 when written; 0 errors).
> No survivor. What changed is the **instrument**, not the board:
> - **I1** the three-relation decoder already existed (`round19/I1/driftbeam.py`); it now has a measured power
>   envelope — planted `skip_by_two` recovers 1.00 under `advance=2` (legacy relation: 0.30). **Vowel-dropped
>   English is still not recovered by any relation (0.72)** → Round 33 #1.
> - **I2** nine-register panel rebuilt (Welsh/KJV/Mabinogion corpora were missing; `fetch_sources.py --welsh`
>   now restores them). Historical negatives B-04 / R16-KDF / R16-PRNG / R17 re-scored at survivor level: nothing
>   clears the escalate bar — but only English-ranked heads were ever stored, so the sweeps keep an English-only
>   conditional (restated in their rows).
> - **I3** R3 is now a hard validator check (round >= 19, sweep-declaring rows); `threshold_for(n, segment_len=L)`
>   scales with L; null curve refit on 6 points (exponent -0.546 +/- 0.041).
> - **I4** `SEAL_PASS=false` stands; learned gates that look perfect are register detectors. Post-hoc rule D5c clears
>   0.90/0.10 on one L=240 split — unreplicated, NOT adopted.
> - **B1** bash 4.2 `$RANDOM` auto-seed orbit (77.6M x 2 ABIs) prefiltered in full, 192k survivors decoded under
>   keyskip1+2: 0 flagged (prefilter-lossy, power 0.47–0.74). **B2** PHP `mt_rand`, both twists x 2 reductions x
>   2 relations: prior-dense tier fully decoded + 0.97 % uniform sample of 2^32: 0 flagged. Remaining 99.03 %
>   → `R28-L4` queue (~71 h at laptop rate). **B3** R28-L3 filed `inconclusive` (bulk store never reached this
>   machine); glibc `gen=0` prior-dense first-fire: 0 flagged over 48k seeds.
> - **X1** FOUND-ERROR on all seven standing claims (see banner below and `round32/X1-redteam/RESULTS.md`).
>
> **Open for the owner:** (1) `C-CANON-PAYLOAD-3BYTES` — promote `payload_resolved.bin` or restate `not_covered`
> (X1 §3, both written); (2) build + test the patched `grind27.c`/`grind28.c` before resuming S2 (no C toolchain
> here); (3) confirm X1's 8 drafted `not_covered` texts; (4) R30-A1/A2/B1/B2/C1 still carry `not_covered: null`.

> **Round 34 X1 (2026-10-29) red-team corrections** (details and citations: `analysis/round34/X1-redteam/RESULTS.md`):
>
> - **R34 I2's "the real ciphertext head is skip-free" is WRONG.** `U[:40]` (and `U[:120]`) really have zero doublets, but a key skip is *invisible* in the emitted ciphertext (it happens when the candidate rune would equal the previous one). In 600 R32-style plants per cell, 37-51 % of heads contain a skip inside m = 18-24 and that holds even among plants whose cipher head has no doublet. The operative prefilter power of I2's screen is **about 0.66 EN_NOVOWEL / 0.71 EN_MODERN at FPR 1e-3, not 0.998**; R32-B1's 0.47 NOVOWEL is *not* a plant artefact (re-run reproduces 0.555-0.62). B1's reach must be stated from the with-skip column. A skip-tolerant head screen is the open lever.
> - R34 I1's "Q5 fired" compared v3's z-scored `pmax` with R32 I3's raw quadgram exponent (-0.55); z-normalisation adds ~+0.5, predicting ~-0.05 (observed -0.105 / -0.136): a false alarm, not evidence of a non-Gumbel tail. The Gumbel bars hold (conservative) at L <= 240 and are not shown conservative at L = 400.
> - R33 I2's "earned" relations (`keyskipk`, `decode_with_resets`) are **struck**: the doublet prior is non-discriminating, so nothing is earned (completeness ritual, last in queue).
> - Ghostscript render band is now **9.05-9.14** (R34 S1); ~~9.04-9.14~~ was file-in-tree evidence, S1 measured ICC embedded in the jpeg output (9.04 does not embed it). Synthetic page only; O1 is live, not solved.
> - Capsule: the 13 INTACT-FAIL items are settled (`analysis/round34/X1-redteam/manifest_decision.md`): 9 CRLF checkout noise (fix the checker), `runes.canonical` stale by the issue-12 edit, `tests/validate.py` grew by exactly the Round 19 AN-END guard (refresh the manifest), `kjv`/`mabinogion` are Round 32 I2's substitute copies. Payload rename: GO (P1, nothing flipped); `C-CANON-PAYLOAD-3BYTES` stays `open` until the coordinator renames.

> **Round 33 X1 (2026-10-29):** the R32 `grind27.c`/`grind28.c` patch had a syntax error (raw newline in a string literal) - fixed, still UNBUILT; **S2: do not resume until compiled and tested**. Owner chose Option A on `C-CANON-PAYLOAD-3BYTES` (file move pending, coordinator). p27:93 machine-resolved to U (B2). The `0.84 %` skip_by_two doublet prior is superseded (full-length 0.595 % = keyskip1). D5c replicates at L=240, fails at L=120. See `analysis/round33/X1-redteam/RESULTS.md`.
>
> **Round 32 X1 (2026-10-28) corrections applied throughout this file and the other nav docs:** GS bound 9.04-9.14; Py2.7-MT coverage is per-relation; transcription claim LP2-typeface-only with p27:93 still needing a human; seed 35563892 now has an S2-lane (`exact`) re-screen (NOISE at L=240) -- the 'one unresolved flag' on S2 is discharged at the one-seed level. **Before resuming S2, build the patched `P1-engine/grind27.c` (hit-restore on resume) and test it against the parked state.** Coordinator decision still open: `C-CANON-PAYLOAD-3BYTES`.
and query [`LEDGER.json`](LEDGER.json) `coverage`/`not_covered` (never the bare `status`)._

## Reopen under the repaired instrument (R36 audit, 2026-10-30)

_These foreclosures rest on English-only, legacy-decoder, or nine-register measurements. Under the repaired instrument
(register-aware `beam_v3` + `pf_v4` head screen + observed null + the 12-register panel) each is cheap to re-measure.
Costs are estimates from stated throughputs (pf_v4 56.6k heads/s; v3 ~3.7 decodes/s free relation), not measurements.
Source: `analysis/round36/AUDIT-inhibitors.md` "Re-open candidates". Before running any of them, check the lane is not live and pre-register it._

| Candidate | Ledger row(s) | Why it is cheap | Rough cost |
|---|---|---|---|
| Round 11 lenses N1 (48 configs), N2, N3, N4, N5, S1, S2 | `R11-N1..N5-NUMBER-CHANNEL`, `R11-S1-NUMBER-CHANNEL`, `R11-S2-NUMBER-CHANNEL` (backfilled R36 audit) | English-only, legacy skip-beam; a few hundred decodes in total | minutes to ~1 h |
| R22-C (185 operations) | `R22-C-LITERAL-IMPERATIVES` | judged under the nine-register panel and driftbeam only | under 1 h |
| The 74 ornament bands x 12 registers | `R19-FINITE-ORNAMENT-REGISTER` | band lengths 8-314 (median 89), English registers underpowered; Hebrew/Greek now exist (R36 I1) | minutes |
| B-04 / R16-KDF / R16-PRNG / R17 source regeneration + pf_v4 head screen + v3 on survivors | `B-04`, `R16-KDF`, `R16-PRNG`, `R17-PUBLIC-PAD` | `not_covered` names the v3 re-decode of the source decodes; R17's English trigram prefilter kept only the top 40 per sign | ~6.2 M decodes at pf_v4 speed: minutes to hours; needs glue per generator |
| R28-L1 pads (24,080 rows), R12-A1 | `R28-L1-CICADAOS-PADS-DENSE-PAIR`, `R12-C1` | offsets covered 0.006 % and 0.0003 % | ~2 h of v3 |
| R26-B keytext remainder: pages 20/22/25/27/29 and sign +1 (and R12-C2 never-run) | `R26-B-KEYTEXT-RUNNINGKEY-SKIPAWARE`, `R12-C2` | identical-in-kind re-run of an already validated instrument; `R12-C2` has `threshold_fixed_in_advance:false` | hours |

Not cheap, noted: the exact Viterbi/DP decoder (Round 3 H1/H2, never executed) is a medium build; R20-SMARS (679 Marsaglia units, 21 CPU-h) is gated.

---

## Historical (Rounds 28-30 state and IN-FLIGHT blocks; superseded - kept for the reasoning)
_Archived in place by the R36 audit (2026-10-30) rather than moved, so existing links keep working. Every "IN-FLIGHT" / "NOTHING IS RUNNING" statement from here to "The one-paragraph state of the board" is historical._

> ## ~~🛑 NOTHING IS RUNNING.~~ SUPERSEDED (R36 audit, 2026-10-30): true on 2026-10-05 only; Round 36 sweeps (B1, B2) are active. Historical text, kept for the reasoning. Read this before any block below that says IN-FLIGHT.
>
> Every sweep in this repository was killed by a host reboot on **2026-09-15** and **none has
> been resumed**. Every PID in the tree is dead. Until 2026-10-05 this document and the ledger
> both still described three of them as in-flight, which told anyone arriving that those
> branches were being handled. They are not. They are **parked and available**:
>
> | branch | real state |
> |---|---|
> | **R27 / S1** (Py2.7-MT 2³², `pair`) | **genuinely COMPLETE — NULL.** All 2³² seeds scored once; 3 claim-bar crossers all oracle-adjudicated NOISE-CROSSER. ~~Closed; needs nobody.~~ SUPERSEDED (R36 audit, 2026-10-30): bounded, not closed - `pair` relation only, English-plant power only, R19 panel unrebuildable; ledger row is `partially-run`. |
> | **R27 / S2** (same space, `exact`) | **STOPPED at 44.14 %** (1,895,728,884 / 2³² seeds). Resumable. One unresolved flag on seed 35563892 to check first. |
> | **R28 / L4** (25-cell generator queue) | **NEVER FIRED.** Zero authoritative coverage. The chainer that was waiting on S2 died with it. |
> | **R28 / L3** (string-seed amd64 dict) | **sweep FINISHED** (all 11 items, 2,500,207 seeds, best pmax 6.3148, no survivors) but ~~**never written up** — no RESULTS.md, no ledger row. Cheapest open item here.~~ SUPERSEDED (R36 audit): ledger row `R28-L3-PY27-STR-AMD64-DICT` exists (`inconclusive`, filed in Round 32 B3). |
>
> Exact coverage numbers, the committed state files that prove them, and the resume route for
> each: **[`handoff/PARKED-SWEEPS.md`](handoff/PARKED-SWEEPS.md)**. Ledger rows
> `R27-CPORT-MT32-FULLSWEEP` and `R28-L4-UNSWEPT-GENERATORS-QUEUE` were moved off `in-flight`
> on 2026-10-05 to `partially-run` and `never-run` respectively; the ledger now carries **no**
> `in-flight` row, because nothing is in flight.
>
> **Why it stopped, stated plainly:** not because the branches were finished or judged
> worthless. The work ran out of machine and out of instrument. S2 wanted ~9 more hours on
> hardware that rebooted; L4 wanted 15–19 days of six-core wall. The lanes that would actually
> move the verdict now need capability this project does not have — see
> [`handoff/PARKED.md`](handoff/PARKED.md), each item with a testable threshold for when you
> are good enough to unpark it, and `AGENTS.md` §8.

> ## ⚡ Rounds 29–30 (2026-09-28): the attack pivoted OFF the ciphertext onto the CONTAINER — one real positive.
>
> After R28, two "active attack" armadas were run (no more ciphertext-only sweeps). **Round 29** (5 lanes,
> `analysis/round29/`): onion-image large-dictionary stego crack (24,078 extractions, **0 hits** — and the
> record was corrected: the onion chain had *never* actually been key-attacked; the "5×5-rune" page is
> onion2 not onion3); opaque-blob two-time-pad cross-XOR (**NULL**, only 3 blobs are truly random —
> 2.jpg-payload, folly, canon_256); rune-107/229 chroma-as-bitstream (**NULL**, constant red ink =
> decoration); **image forensics (POSITIVE)**; OSINT people-hunt (mruzuki = zero-footprint burner, dead end).
> **Round 30** (8 lanes, `analysis/round30/`, each adversarially verified): the big new fact is that
> **the 2014 LP master is a machine-rendered PDF** — its embedded ICC profile is **byte-identical to
> Ghostscript 9.06's Artifex `srgb.icc`** (toolchain narrowed to GS ~~9.04–9.14~~ → 9.05–9.14 (render level, R34-S1: 9.04 ships the e409cef1 srgb.icc file, which was R18-L1's evidence, but its jpeg device does not embed it; 9.05 first does; one synthetic page, gcc-15 build, no pin inside 9.05–9.14) (9.00–9.02 measured non-matching; 9.03 unmeasured; 9.15–9.21 byte-identical but post-date the May-2014 dump); A3 POSITIVE). Everything else
> NULL/consolidation: rune glyphs are a deterministic vector font with no variant channel (A1); no sub-pixel
> positioning channel (A2); the 3 random blobs carry no keyed-symmetric plaintext (B1) and no RSA/OpenPGP
> structure (B2); no attributable artist (C1); the 6 contested pp49-51 bytes resolved from the render →
> **canon_256 unchanged** (E1). **OTP-class verdict UNCHANGED + reinforced.** Ledger 162→**171**, unsound=0,
> validate.py 5/5. See `analysis/round30/SYNTHESIS.md`. Live threads are now all OFF-repo: recover the source
> PDF/PS (would name the `/BaseFont` typeface + expose TJ kerning), pin the exact GS release, close art
> attribution via reverse-image/Wayback. (Committed and pushed since; `validate.py` is now 6/6, not 5/5, and the ledger is at 172.)

> ## ⚡ Round 27: S1 is COMPLETE (first full-space sweep in project history) — NULL. S2 is STOPPED at 44.14 %.
>
> **(Status corrected 2026-10-05. The block below was written while S2 was live and still reads
> that way; S2 died with the 2026-09-15 reboot at 44.14 % coverage and was never resumed.
> Treat every "IN-FLIGHT" / "is sweeping" below as "parked, resumable" —
> [`handoff/PARKED-SWEEPS.md`](handoff/PARKED-SWEEPS.md) §1 has the numbers and the resume route.)**
>
> The R25 Py2.7-MT branch — the only internally-runnable verdict-changer — is being **finished**,
> not sampled, by the bit-exact C port `grind27` (gate **GO**: V1 64/64 vectors |Δ|=0,
> planted-screen margin 12.9, false-reject 0/6; red-team **NO-ERROR-FOUND** on the gate).
>
> **S1 (pair/keyskip2) COMPLETED 2026-09-08: all 2³² = 4,294,967,296 seeds scored exactly once**
> (histogram sums to 2³² exactly). 392,131 flags at 1.31× the Gumbel prediction (K2 pass); three
> claim-bar crossers — 35563892 (7.6707), 348625413 (7.6001), 86514964 (7.4210) — **all
> oracle-adjudicated NOISE-CROSSER** (hitfn20 clause-1 FAIL at L=240: 4.96/4.53/5.78 vs bar
> 7.384; parity Δ=0.0 on all three). **K4 discharged**: 10,971 flags (all 8,971 ≥ hard gate
> 5.8835 + 2,000 random) batch re-scored in Python at **max |C−Python| = 0.0**. Lane verdict
> ([`analysis/round27/S1-CLOSEOUT.md`](analysis/round27/S1-CLOSEOUT.md)): **S1 NULL — the
> Py2.7-MT 2³² integer-seed space under the pair relation contains no key; ~~branch EXHAUSTED~~** (SUPERSEDED R36 audit: pair relation only; English plants only; panel unrebuildable)
> (conditional on the 3 named conditionals: this seed space, this transition model, the
> 9-register adjudicator). Oracle records: `analysis/round27/ORACLE-{35563892,348625413,86514964}.md`.
>
> **S2 (keyskip1 'exact', full 2³²) is PARKED at 44.14 % — it was IN-FLIGHT** per
> [`analysis/round27/sweep_plan.json`](analysis/round27/sweep_plan.json) — detached via `setsid`
> (survives session exit), ~11 h at sustained throughput. Full docs:
> [`analysis/round27/SYNTHESIS.md`](analysis/round27/SYNTHESIS.md) ·
> [`analysis/round27/MONITORING.md`](analysis/round27/MONITORING.md) ·
> [`analysis/round27/PREREG.md`](analysis/round27/PREREG.md).
>
> **Check status:**
> ```bash
> cd /mnt/c/Users/dukot/projects/cicada3301/liber-primus/analysis/round27/P1-engine && ./grind27 --status --run-dir run
> ```
>
> **If `run/HIT-CANDIDATE.json` grows a new S2 hit:** a seed's screen pmax cleared the S2 CLAIM
> bar 7.6341931878728095. It is a **flag, not a verdict** — adjudicate exactly like the three S1
> crossers (`analysis/round27/oracle_crosser.py`, adapting C_PMAX/claim bar for S2): Python
> re-score parity, 3-clause `analysis/round20/HITFN/hitfn20.py` with
> `analysis/round19/I2/adjudicate.py` as adjudicator of record; even HIT=True stays
> **FLAGGED-FOR-ORACLE, never auto-certified** (R21-L1).
>
> **If the process died** (check `ps -p "$(cat analysis/round27/sweep.pid)"`): resume is proven
> exact (no gap, no double-count; the completed S1 is skipped) — use the resume block in
> `MONITORING.md`. Kill only by PID, never `pkill -f`.
>
> **When S2 finishes:** batch-re-score its `run/candidates.jsonl` rows through Python stage_b
> (pattern: `analysis/round27/s1_batch_parity.py`; K4: any C-vs-Python pmax disagreement > 1e-6
> voids parity — halt), validate S2's own planted control (its null does NOT count without it;
> `GRIND27_S2_CONTROL_OK=1` gates the lane), then convert ledger row
> **R27-CPORT-MT32-FULLSWEEP** (in-flight; S1 portion already recorded complete) into the
> completed null or the flagged survivor. Until then the OTP-class verdict is **UNCHANGED —
> hardened by the S1 null**.

> ## Round 28 — INTERIM CLOSEOUT 2026-09-15 (round OPEN: S2 sweeping, grind28 queue armed)
>
> Interim synthesis: [`analysis/round28/SYNTHESIS-INTERIM.md`](analysis/round28/SYNTHESIS-INTERIM.md).
> Ledger merged **157 → 162** (`R28-L1/L2/L5/R` + in-flight `R28-L4-UNSWEPT-GENERATORS-QUEUE`);
> `validate_ledger.py` Unsound-negatives = **0**; `R12-A1.not_covered` filled per the T1 patch.
> Lane state:
> - **L1** (pad-densification + pair relation) — **CLOSED, NEGATIVE** (`R28-L1-CICADAOS-PADS-DENSE-PAIR`):
>   24,080/24,080 rows, best 5.606 vs claim 7.384/7.634, 23 screeners all stage-B collapsed, 0 flagged.
> - **L2** (contested-bytes) — **CLOSED** (`R28-L2-CONTESTED-BYTES`). *Read half FINAL: canon stands*
>   (independent blind instrument = A-04 on all 11 conflict cells incl. the 3 byte flips;
>   186/209/210/211 first-verified; payload remains `round19/C1/payload_resolved.bin`).
>   *Decode half NEGATIVE*: 21,628,416 decodes, 0 ≥ family bar −5.7923, best −6.350 inside the null.
> - **L3** (string-seed Py2.7 amd64 dictionary) — **IN-FLIGHT**, PID **689907**
>   (`setsid nice -n 15 python3 sweep28.py --budget 345600`, resumed 21:34 PDT 09-15).
>   Tier-0 cells ×5 complete-NULL; tier-1 r29_pair ~347k words, best 6.095. Live: `L3/progress28.json`.
>   Coordinator decision of record (red-team D3): left running — measured cost ~4 %/thread at nice 15;
>   T5's prescription amended to "niced single-thread lanes tolerated". Row files at lane close.
> - **L4** (grind28: PHP both twists / glibc gen=0 / S3, 25 gated 2³² cells) — **QUEUED**
>   (`R28-L4-UNSWEPT-GENERATORS-QUEUE`, in-flight, ZERO coverage claimed). Frozen in
>   `L4/queued_cells.json` = merged `sweep_plan_r28.json` (set-verified); ≈15–19 days 6-core when fired.
> - **L5** (payload-micro E-01w/E-02v/H-03r) — **CLOSED, NEGATIVE** (`R28-L5-PAYLOAD-MICRO`);
>   the community "3301 in the 2012 P.S. digits" claim RESOLVED as a layout artifact.
> - **R** (red-team ×2) — **CLOSED** (`R28-R-REDTEAM`, audit). Pass 1: T2/T3/T4 NO-ERROR-FOUND;
>   T1 + T5 FOUND-ERROR (process-class). Pass 2 (`R-redteam/RESULTS.md`, 2026-09-16Z):
>   **ERRORS-FOUND-NONE-SCIENTIFIC** — every lane headline reproduces from raw artifacts,
>   0 dropped candidates (incl. the audited premature-grind28 orphan), 6 defects D1–D6 dispositioned
>   in SYNTHESIS-INTERIM.md.
>
> **Post-S2 auto-chainer — ARMED & running:** `analysis/round28/chain_after_s2.sh`, PID
> **701073** (`chainer.pid`; relaunched 2026-09-16T05:02Z after a host outage killed grind27
> 494140 at 41.7 % — chainer resumed it cleanly, checkpoint continuity verified). S2 = grind27
> PID **701083** (`round27/sweep.pid`), ~43 % at ~76k seeds/s → exits in hours. Chainer logic:
> polls `round27/sweep.pid` every 60 s; if grind27 dies with `lanes_completed` lacking `S2` →
> resumes it (`GRIND27_S2_CONTROL_OK=1`, pgrep double-launch guard); when S2 completes → writes
> `round28/S2-COMPLETE.marker` **first**, then launches the 25-cell grind28 queue
> (`setsid nice -n 10`, run dir `round28/run/` — physically separate from S2's,
> HIT-CANDIDATE copied + FLAGGED-FOR-ORACLE, progress → `round28/chain.log`).
>
> **How to STOP it all** (kill by PID only, never `pkill -f`):
> `kill $(cat analysis/round28/chainer.pid)` **first** (else it resumes what you stop), then
> `kill $(cat analysis/round28/grind28.pid)` if the queue is live (checkpointed, resumable),
> then — only if you truly mean to halt S2 — `kill $(cat analysis/round27/sweep.pid)`
> (resume recipe in `round27/MONITORING.md`). L3: `kill $(cat analysis/round28/L3/sweep28.pid)`
> (resumes from `progress28.json`). Never touch `round27/P1-engine/run/`.
>
> **Final-closeout checklist** (converts INTERIM → final; list also in SYNTHESIS-INTERIM.md):
> (1) S2 done → planted-control validation + candidates batch parity + **S2-lane oracle
> adjudication of crosser 35563892** (S1 verdict NOISE — must be recorded, not inherited) →
> convert `R27-CPORT-MT32-FULLSWEEP`; (2) queue runs → per-cell `stage_a28.py` parity +
> oracle on every crosser → convert `R28-L4-…-QUEUE`; (3) L3 close → own row;
> (4) apply red-team **D1** chainer `flock` patch at next chainer restart + the **D4**
> 8-row `not_covered` hygiene pass (`R/T1-PATCH-PROPOSALS.md` §3); (5) final SYNTHESIS.md.

Binding: [`liber-primus/ARMADA-DOCTRINE.md`](ARMADA-DOCTRINE.md). For a NEW solver deciding
where to spend effort (rather than picking up this project's own threads), read
[`handoff/SOLVER-STRATEGY-2026.md`](handoff/SOLVER-STRATEGY-2026.md). Trust anchor:
`python liber-primus/tests/validate.py` → `ALL VALIDATIONS PASSED` (5/5), passing through
Round 25 and re-verified 2026-08-31 (`pytest -m "not network"` 85 passed).
`validate_ledger.py` Unsound-negatives = **0**. `LEDGER.json` now holds **290 entries** (R40 X1-merge count; was 262 at R39 X1, 256 at R38 X1, 244 at R37 X1, 220 at R36 X1, 162 when this line was written)
(R22-A/B/C/D/R, R23-A2, R24 ×5, R25 merged, the ten Round-20 lanes filed 2026-08-31, Round 26 ×4
[R26-A/B partially-run, R26-C negative, R26-D audit], **R27-CPORT-MT32-FULLSWEEP [in-flight]**
— S1 complete with a measured-exhaustion NULL, S2 still sweeping — and the Round-28 interim
merge of 2026-09-15: **R28-L1/L2/L5 negative, R28-R audit, R28-L4 queue in-flight**, see the
block above).

**The Round 23 seed at the bottom of
[`analysis/NEXT-ARMADA-ROADMAP.md`](analysis/NEXT-ARMADA-ROADMAP.md) ("ROUND 23 SEED") has been
RUN.** Its one scoped task — the printed-line-geometry acrostic — came back a clean,
control-validated NULL (Round 23), and the seed's own decision line therefore stands: **the
active work sits at a natural stopping point at the tested resolution.** Rounds 24 and 25 then
did the two things that judgment leaves open — Round 24 discharged the L7-A/L7-B instrument
conditionals (the negatives hold under the corrected scorers and the skip-aware decoder), and
Round 25 began the owner-elected grind of the last runnable branch (the Py2.7-MT 2³² tail),
**parked at 0.5015 % coverage, 0 hits, fully resumable**.

> **Round 26 is CLOSED (2026-08-31).** Merged, validated (Unsound-negatives = 0), trust anchor
> 5/5. Four lanes under `analysis/round26/` (SYNTHESIS: [`analysis/round26/SYNTHESIS.md`](analysis/round26/SYNTHESIS.md)):
> **A** fired the built-but-never-swept R19 generators — first-ever scored decodes for **Perl** (G2,
> was zero seeds) and **TeX** (G4, was zero decodes), plus the Py2.7 reducers on the **distinct
> amd64-w64 / non-zero-offset / `skip_by_two`** axis R21-L3 never ran; all control-validated at
> 1.000 recovery, 0 clears over the prior-dense front (dense-from-0 baseline tail still running at
> close-out → row is **partially-run**/interim). **B** executed R12-C2's staged-but-never-run
> 33-keytext running-key sweep skip-aware: **0/1,562** clears, 3 of 9 pages complete at 4 offsets,
> large pages honestly capped into `not_covered` (**partially-run**). **C** enumerated a bounded
> **323-value corpus-semantic seed set × 7 generators × 2 decoders = 4,274 rows at 100 % coverage**
> (incl. the page-56 totient/prime ladder), control min recovery 0.9917, best screen −6.578
> (flat-random), **0 escalated** (**negative**). **D** red-team: **NO-ERROR-FOUND**, coverage×power
> reproduced from raw rows, no silent re-run, no FP-inflation, two MINOR hygiene defects noted.
> **0 oracle flags, no stop-and-alert. OTP-class verdict UNCHANGED — hardened along three
> previously un-swept axes, not overturned.** One loose thread: Lane A's dense-from-0 baseline
> sweep (`analysis/round26/A/sweep.py`) is still running in the background; it only extends the
> same null and finalizes `control.json` on completion.

---

## The one-paragraph state of the board

The standing verdict is unchanged: **LP2 0–54 is OTP-class** — statistically indistinguishable
from a one-time pad under every tested class, with a soft anti-repeat rewrite (~83% suppression)
acting on the ciphertext output. Rounds 18–25 did not move that; they moved the *instrument*, the
*measured status of branches inside it*, and **which of the signed-hint channels have actually
been read.** Round 18 proved the old magnet was broken; Round 19 rebuilt it (drift-tolerant
decoder, nine-register adjudicator, recalibrated nulls — no verdict flips); Round 20 found the sieve
that would make the enumerable-PRNG sweeps affordable **infeasible**; Round 21 found the no-oracle
seal **provably leaky** (best fold 0.80 vs a 0.90 bar → **HIT auto-certification WITHHELD; survivors
flagged-for-oracle**), swept one more Py2.7 slice clean, and measured the `n_skips` window at
**≥ ~6000 runes**. **Round 22 turned away from the letter-stream PRNG branch and, for the first
time, read every channel the signed hints point at** — the hidden message *inside the already-solved
plaintext* (X2, Lane A), the *numbers-as-direction* turtle render (G1, Lane B), the
*koans-as-operations* (X1/X3/X4, Lane C), and the *art-as-data* drop-cap channel (S3, Lane D) — and
**all four came back clean, control-validated NEGATIVES**, with the red-team lane (R) returning
**NO-ERROR-FOUND**. Combined with Round 11 (N1–N5, S1–S2), **every roadmap lens the hints name has
now been read at least once at the tested resolution.** The "we never even looked at the hinted
channels" objection is now **largely closed.** The two branches that could still hide the true pad
are untouched by any of this and remain exactly where they were: the **PRNG/seed tail** (built
byte-exact, unswept, **bounded — not closed**) and the **`/dev/urandom` branch** (untouchable by
construction). The completeness-critic's verdict that round: **the sharpest surviving reopener is
Lane A's printed-line-geometry acrostic — the one representation R22-A could not build — and after
that single cheap task the honest prior on the remaining reopeners is low.**

**Since then (2026-08-30/31):** **Round 23** ran exactly that task — the printed-line acrostic at
the true page-image line breaks, geometry from the same transcription `validate.py` trusts — and
it is a **clean, control-validated NULL** (48 reads, Phase-0 recovery 2/2 = 1.000, 0 family-wise
survivors). Every roadmap-named lens is now read. **Round 24** killed 5 of 8 candidate lanes at
its planning gate and ran the three survivors: the strongest prior B-04 slice re-adjudicated
under **matched-runic + genuinely language-aware scorers** (L7-A axis — clean NULL, 20,480
decodes ×2 lanes), the **`skip_by_two`-capable decoder** re-decode plus its broadening across 7
generator axes (L7-B axis — 245,975 + 113,432 keys, 0 hits, no beam-based negative reopens), and
the date-indexed-pad lane (**premise fails at Step 0**: the unsolved runic pages carry no PGP
signature). **The two conditionals hanging over every historic negative since Round 18 are now
measured through, and the negatives hold.** **Round 25** is the owner-elected compute grind of
the one runnable branch left — the Py2.7-MT 2³² seed tail under the skip-aware decoder —
**PARKED 2026-08-31 at 0.5015 % of 2³² (21,539,647 words), 0 hits, best pmax 6.826 vs bar
7.384**, resumable per-worker from the committed `progress_w{0..5}.json` checkpoints
(`analysis/round25/compute-tail/RESULTS-parked.md`).

---

## What Rounds 23–25 shipped (details)

| round | verdict | one line |
|---|---|---|
| **23** A2 printed-line acrostic | **CLEAN NULL, control-validated** | The last roadmap-named reopener, read at true resolution: 48 reads ({line,word} × {first,last} × {fwd,rev} × {5 pages + concat}) over the validated geometry; family bar −3.597, best real read −6.22; the single per-cell crosser is below the expected-FP count and gibberish. [`analysis/round23/SYNTHESIS.md`](analysis/round23/SYNTHESIS.md) |
| **24** C1 + C1-EXT register axis | **NULL — negatives HOLD** | Matched-runic scorer + language-aware Latin/Greek/OE-poetic/Enochian panels (each proven to beat the English scorer on its own planted language) over the strongest B-04 slice: 0 survivors. The English-only negatives were not hiding a non-English plaintext there. [`analysis/round24/SYNTHESIS.md`](analysis/round24/SYNTHESIS.md) |
| **24** C2 + C2-EXT relation axis | **NULL — no negative reopens** | The `pair`/`keyskip2` decoder (100% plant recovery on `skip_by_two` where the beam gets 25.8%, own bar 7.384) over the top-prior slice + bash/perl/tex/sha-keytexts/offsets/drift-cousin: 359,407 keys total, 0 hits, 8/8 + all controls validated. |
| **24** C8 date-indexed pad | **UNAVAILABLE at Step 0** | The unsolved runic pages carry **no PGP signature**, so the timestamp→offset join key does not exist; steelman probe (630 tests vs the NIST beacon) null anyway. |
| **25** compute-tail | **PARKED, 0 hits at 0.5015 %** | Owner-elected checkpointed grind of the Py2.7-MT 2³² tail; planted-seed control passes every invocation; a live drill proved the HIT path stops all 6 workers. ~25–32 wall-days remain at CPython speed; a GPU/C port does it in hours. [`analysis/round25/SYNTHESIS.md`](analysis/round25/SYNTHESIS.md) |

---

## What Round 22 shipped

| lane | roadmap | verdict | one line |
|---|---|---|---|
| **A** self-embedded read | X2 | **NULL, control-validated** | 3,508 selection functions (every-k / reversed / diagonal folds) over the 5 rig-solved pages' DECRYPTED plaintext; Phase-0 planted-acrostic recovery **1.000**; **0 family-wise survivors** (6 per-cell FPs vs 3.5 by chance = noise). "Seek within" as an acrostic-of-the-solution is clean-negative. **Sharpest reopener:** first-rune-of-each-PRINTED-LINE acrostic using real page-image line geometry (this lane had only the concatenated transliteration). `sweep_results.json`. |
| **B** turtle + spatial | G1, G3 | **CLEAN NULL, 0 flagged-for-oracle** | The value / π(p) / φ(p) stream drawn as a turtle path across **72 render combos**; Phase-0 planted square fires 5/6 geometry stats; 6 shape-stat p<0.01 candidates all fail Bonferroni (2.3e-5) as multiple-comparisons noise; G3 base32/onion/lat-long **POINTER_FOUND=False**. Already merged R22-B + R22-C into `LEDGER.json`. **Reopeners:** G2 non-turtle 2D/columnar reads, other moduli/step-fns, 3D lifts. `g3_results.json`. |
| **C** literal imperatives | X1, X3, X4 | **NEGATIVE, 0 survivors** | **185 enumerated operations** (decimation, cipher-iterate, interleave, reversal, running-key, prime-value/index/totient keystreams) under the 9-register panel-max bar; all 4 Phase-0 controls recover 1.000 (X3b/X4 held-out 1.000). 4 keyed decodes cleared 0.90 recovery but were **correctly rejected at panel-max** — the exact hallucination the recovery gate exists to catch. **X4-totient re-adjudicates Round-11 N5 under the repaired instrument, re-confirms NEGATIVE.** `ledger.json`. |
| **D** illustration / drop-cap | S3 | **NEGATIVE (min p=0.18); RUNNABLE** | First LP2 drop-cap catalog (15/58 illuminated, runes `SLXHXFUMDSFAINGP` _(wrong drop-cap set: corrected 2026-12-20, #64 — 15 initials on 13 pages, see Round 44 P1; verdict unchanged)_); presence/order/gap/centroid/identity clear no p<0.01 Bonferroni bar; controls 4/4 + page0=S. **NOT blocked on assets — page scans are in-repo.** **Reopener:** figural-motif channel (crosses/trees/shrouded-corpse/mayflies) not yet coded as data. `features.json`. |
| **R** red-team | R6 | **NO-ERROR-FOUND** | Independently reconfirmed B's family-wise 0-survivor (P(≥6)=0.072, noise; the 4.7σ 'components' candidate is a discrete-stat z-tail artifact). No lane silently re-reads a Round-11 negative; all nulls seed-3301; no −5.5 relapse; no lane on an unvalidated instrument. One low-severity non-blocking disclosure gap (B's G3 coord-pair ~ Round-11 N2 route (d)) — **fix applied** (B now cites N2). `RESULTS.md`. |

Standing OTP-class verdict unchanged. All five lanes' positive controls fired first; `validate.py`
5/5 before and after; `validate_ledger.py` Unsound-negatives = 0. Merged as `LEDGER.json` entries
**R22-A-SELFEMBEDDED-READ / R22-B-TURTLE-SPATIAL-RENDER / R22-C-LITERAL-IMPERATIVES /
R22-D-ILLUSTRATION-DROPCAP / R22-R-REDTEAM** (130 → 135).

---

## What Round 21 shipped

| lane | verdict | one line |
|---|---|---|
| **L1** seal (real-mode no-oracle proxy) | **KILL — gate provably leaky** | The disjoint-fold proxy lifts correct-key EN_NOVOWEL catch from the single-cut **0.33 → 0.80** (genuine-safe, k=5/min) / **0.87** ceiling (genuine-unsafe), but **no cell reaches the pre-registered 0.90** and the winning cell's false-reject drifts **0.00 → 0.167** on a fresh held-out surrogate. Positive controls fired first (45/45 hallucination reproduction, 15/45 single-cut baseline, 20/20 genuine panel). **Consequence: Round 21 HIT auto-certification WITHHELD — bar-clearing survivors are flagged-for-oracle.** Seal open to a *non-fold* family. `catch_surface.json`. |
| **L3** Py2.7 reducers + amd64 map | **CLEAN NEGATIVE** | **884,000 words**, 0 hits, across `grb5_mod`/`grb5_rej`/`shuffle29` (i386) + `random29` (amd64 2-word init) — the reducer axis + 64-bit ABI map S-G3 left open. **4/4 positive controls recover 1.000 (pmax 28.3, rank-1)**; best decode **pmax 6.248 vs the 7.634 bar** (1.39 below). All 45,975 prior-dense words covered per config. **Bounded, not closed** (>99.99% flat-prior tail ≈61 core-days + 2⁶⁴ amd64 image + inherited S-G3 gaps). `reducers_sweep.jsonl`. |
| **L2** `n_skips` crossover length | **MEASURED — L\*=6000** | On the exact `keyskip1` relation, `n_skips` crosses from non-separating to separating at **L\*=6000** (bracket (3600,6000], holds at 9000/12956); correct-key overtakes the wrong-key *mean* at L≈1000 but clears the 1% right *tail* only at 6000. **Any whole-book / concatenated-page n_skips adjudication needs a window ≥ ~6000 runes.** `drift` "separation" is a LEFT-tail artifact; `skip_by_two` is beam-unrepresentable (crossover None). Plant recovery ≥0.998 at every L; R20 endpoints reproduced. `nskips_crossover.json`. |
| **L5** red-team | **MIXED** | Confirms the **L1 KILL** independently; **NO-ERROR-FOUND** on (b) no silent re-run of foreclosed lanes, (c) the 2.5×10⁶ sieve × panel-max FP inflation is **not** re-introduced (fold machinery FP-neutral, sweeps unscreened), (d) the row gate is honest (score alone can never be a HIT). FP-inflation conditional stands exactly as R left it in Round 20, binding on any FUTURE screened sieve only. |

Standing OTP-class verdict unchanged. All four lanes' positive controls fired first and passed;
`tests/validate.py` 5/5 before and after; `validate_ledger.py` Unsound-negatives = 0. Merged as
`LEDGER.json` entries **R21-L1-SEAL / R21-L2-NSKIPS-CROSSOVER-LENGTH / R21-L3-PY27-REDUCERS /
R21-L5-REDTEAM-SEAL** (126 → 130).

---

## What Round 20 shipped

| lane | verdict | one line |
|---|---|---|
| **P1** sieve | **INFEASIBLE** | Best simultaneous survival at ≥100× reduction on CY + half-vowel English = **0.667** (Wilson95 UB 0.85 < 0.90 bar). The multi-register lever *works* — it lifts vowel-dropped English **0.000→0.800**, half-vowel **0.067→0.667**, Welsh **0.300→0.733** off the English-only floor — but cannot reach 0.90 on a 24–32-rune decrypt head. `survival_surface.json` published. |
| **P2** `n_skips` null | **2 of 3 PASS** | `nskips_null.json` built (seed 3301, order-preserving) + `SWEEPROW/2` wired; the positive control does **not** separate at page-window lengths (separation appears only at full-book scale). |
| **P3** null/seed/drift | **PASS ×3** | Panel-max direct null `panelmax20.json` (correct-key power **1.00** / wrong-key 0.00 on LP1_REAL/LATIN/OE/half-vowel); seed prior `seedprior20.json` (**433** candidates, rank 1 = **1325734783**); drift re-baseline confirms OE `pmax` shortfall (13.543 vs 13.842) and the fragile-decode-channel bound. |
| **R** red-team | **NO-ERROR-FOUND / FOUND-ERROR (latent)** | No power leak on a structured wrong-key null (survival 0.000). **But** sieve × panel-max FP interaction inflates the survivor FP to **0.025/decode** vs the nominal **1e-8** — a 2.5×10⁶ inflation any future sieve must correct. |
| **N1** PDF/font hunt | **NEGATIVE** | No surviving LP PDF/PostScript with a runic text-layer or embedded font subset in 195 local PDFs or across the 4 named mirrors; the S-TEX `allrunes` promotion trigger did **not** fire. |
| **N2** haplography | **NO-ERROR-FOUND** | ~20 doublet-site merges do **not** reopen autokey; the positive refutation is hardened. |
| **C** closeout | **DONE** | L1-prior corrections propagated to source; nav docs + this file. |

Because Phase S was hard-gated on **P1∧P2∧P3 all PASS** and P1 failed, **no S-lane scored a single
decode.** The PRNG sweeps are exactly where Round 19 left them.

---

## What is still OPEN (ranked after Round 22; per-item updates through Round 25 marked inline)

> **Completeness-critic finding (this round's roadmap Phase-6 pass).** The six untouched roadmap
> lenses that justified Round 22 — **S3, X1–X4, G1-turtle** — are **now all read** (Round 22 lanes
> A/B/C/D), each a control-validated NEGATIVE. Combined with Round 11 (N1–N5, S1–S2), **every roadmap
> lens the signed hints name has been read at least once at the tested resolution.** The
> high-prior novel-channel budget is therefore mostly spent — what remains are **resolution gaps
> inside those reads**, not new channels. The doctrine's optimism clause (§5) is real, but all three
> of this project's past reopenings came from **auditing an instrument or a closure**, never from one
> more framing of an already-read channel — and two of the three Round-23 threads (D2, B2) are the
> latter. **The one thread worth running is A2** (item 0): a first-rune-of-each-PRINTED-LINE acrostic
> using the real page-image line geometry, the single representation R22-A could not build and the
> most conventional hiding spot for a self-embedded message. It is cheap (a transcription task + a
> re-run of R22-A's validated sweep) — **an afternoon, not an armada.** See
> `analysis/NEXT-ARMADA-ROADMAP.md` → "ROUND 23 SEED" for the honest-prior judgment.

0. ~~**[highest surviving novelty × prior] A2 — printed-line-geometry acrostic (from R22-A
   `not_covered`).**~~ **RUN — Round 23 closed it: CLEAN NULL, control-validated**
   (`analysis/round23/A2-line-acrostic/`, ledger `R23-A2-LINE-ACROSTIC`). The original text is
   kept below because its reasoning still ranks D2/B2 correctly (both remain un-run and
   low-expectation). R22-A read every-k / diagonal / substring selections of the concatenated solved
   plaintext and returned a control-validated NULL, but it could **not** reach the one representation
   a human calligrapher's message would most likely use: **the first rune of each PRINTED LINE (and
   per-word) acrostic, using the true page-image line breaks + word spacing.** R22-A had only the
   concatenated transliteration; the physical layout is unreconstructed. This reuses R22-A's
   validated acrostic recognizer (recovery 1.000) — only the input geometry changes — so it needs
   just a line-break transcription of the 5 solved pages plus a re-pointed Phase-0 control. **The
   single place a self-embedded read could still hide.** Then D2 (figural-motif channel, gated on
   building a control-validated motif extractor first) and B2 (non-turtle 2D/columnar reads at true
   line width, Lane G2) are cheap-to-run but **low-expectation** — see the Round 23 seed.

1. **~~S-G3 Python 2.7 `random.seed(<string>)`~~ — the reducer + amd64-map axis is now SWEPT
   (Round 21 L3, CLEAN NEGATIVE).** 884,000 words across `grb5_mod`/`grb5_rej`/`shuffle29` (i386) +
   `random29` (amd64 2-word init), 0 hits, best pmax 6.248 vs 7.634. **What remains is a
   stated-fraction negative that is bounded, not closed:** >99.99% of each config's 2³² flat-prior
   tail (~61 core-days for all four full enumerations), the full 2⁶⁴ amd64 hash image, and the
   inherited S-G3 family gaps — other decoder relations (`skip_by_two`/`keyskip2`), non-panel
   registers, PYTHONHASHSEED/`-R` randomized hash, WichmannHill, float/jumpahead seeds, Python
   2.6/2.5. `random29/i386-1word` was already S-G3-covered (round20) and was deliberately **not**
   re-run. Reopens the moment someone spends the core-days or validates a new Py2.x seed family.
   Measured in `analysis/round21/L3-py27-reducers-plus-64bit-map/`.
   _Update (Rounds 24–25):_ the `skip_by_two`/`keyskip2` relation gap named here is now covered
   for the prior-dense slices (R24 C2 + C2-EXT, 359,407 keys, 0 hits), and the `random29` flat
   tail is being ground directly — Round 25 parked at **0.5015 % of 2³²**, resumable
   (`analysis/round25/compute-tail/`).

2. **The no-oracle held-out SEAL is provably leaky — HIT auto-certification is WITHHELD (Round 21
   L1, KILL).** No disjoint-fold cell in the swept grid reaches ≥0.90 catch at ≤0.10 false-reject on
   held-out data (best 0.80 genuine-safe / 0.87 ceiling; held-out false-reject 0.167). **Until a
   no-oracle gate that clears 0.90 exists, any bar-clearing real-mode survivor from any sweep is
   flagged-for-oracle, never auto-certified as a solve.** The fold family alone is bounded at
   ~0.82–0.87; the seal is **still open to a NON-fold proxy** — a longer decrypt head than the 24–32
   rune head that capped R20 P1, a per-register fold bar, or a learned self-consistency gate. A
   `keyskip1`-relation hallucination population (the exact-preset overfits used here do not populate
   the relation axis) would also extend the surface. Measured in
   `analysis/round21/L1-seal-realmode-proxy/` (`catch_surface.json`).

3. **Fix the sieve × panel-max FP inflation (R's Round-20 FOUND-ERROR) before trusting any screened
   sweep.** Screened survivors carry a **2.5×10⁶ FP inflation** against the nominal panel-max bar.
   Any future P1-style sieve must either re-derive the null *on the screened population* or apply the
   measured correction. Until then, sweep **unscreened** (as R21 L3 did) or carry the inflation as an
   explicit conditional. **Round 21 L5 confirmed this item is NOT re-introduced** — R21's sweeps are
   unscreened and the fold machinery is FP-neutral (exactly one pmax evaluation per decode) — so it
   stands exactly as R left it, binding on any FUTURE screened sieve only.

4. **The sieve itself — is 0.90-at-100× the right bar?** P1 is infeasible *for that gate*. A future
   round could (a) lower the reduction target (e.g. 30× instead of 100×) if compute allows, (b) use a
   longer decrypt head than 24–32 runes (the signal ceiling that capped the hard registers), or
   (c) accept a per-register sieve with published leakage. `round20/P1/survival_surface.json` has the
   full surface to decide with numbers.

5. **P2's `n_skips` separation appears only at full-book scale — Round 21 L2 measured the
   crossover length: L\* = 6000 (≈11–12 pages) on the exact `keyskip1` relation.** At page-window
   lengths the statistic does not separate planted from wrong-key; it first clears the FPR=0.01
   two-sided bar at **L=6000** (bracket (3600, 6000], holds at 9000/12956), while the correct-key
   footprint overtakes the wrong-key *mean* already at L≈1000 but does not clear the 1% right *tail*
   until 6000. So any concatenated-page / whole-book `n_skips` adjudication must use a window of
   **≥ ~6000 runes** before `n_skips` **alone** is valid; below that, combine with the P3a panel-max
   score or enlarge the window. **Two channels do NOT give this crossover honestly and must not be
   read as page-scale discriminators:** the `drift` permissive beam fabricates huge wrong-key skip
   counts so the correct key sits in a LEFT-tail artifact at every L; and `skip_by_two` (R18 L7-B)
   the beam cannot represent, recovering 0 skips. Measured in
   `analysis/round21/L2-nskips-crossover-length/` (`nskips_crossover.json`, RESULTS.md); plant
   recovery ≥0.998 at every L; R20 endpoints (L=400 no-sep, L=12956 sep@0.999) reproduced.

6. **The remaining enumerable families stay sieve-gated and unswept:** bash `$RANDOM` (77.6M
   auto-seeded orbit, ~28 min), Perl 5.14 (2³², ~34 h full or a stated-fraction sample), TeX LCG
   one-cycle (~18 h), Marsaglia held units (679 units, ~21 CPU-h). None is closed. Each reopens the
   moment a sieve reaches the target *or* the coordinator accepts an unscreened stated-fraction sweep.
   *(Note: the doctrine and the completeness-critic both counsel against leading Round 22 with these —
   they are more of the same letter-stream sweep at a flat prior; queue them behind item 0.)*
   _Update (2026-08-31):_ their **prior-dense fronts** were swept clean under the skip-aware
   decoder in R24 C2-EXT (bash/perl/tex axes, 0 hits); the full tails remain compute-only.
   Two housekeeping sub-items surfaced by the Round-21 synthesis (filed late) also live here:
   **(a)** Round 21's planned **L4** never ran — the glibc `gen=0` full-32 row
   (`LEDGER.json:R19-G3-CORRECTION`) is still the one open row, and `gen=7`/`gen=8` are still
   un-re-adjudicated through I1+I2; **(b)** Round 21's planned **L6** never ran — the sieve
   reopening decision from `round20/P1/survival_surface.json` (carry Perl/TeX/Marsaglia as
   stated-fraction unscreened samples, or name the lowered feasible operating point) costs no
   compute and has now been deferred twice.

7. **The `/dev/urandom` branch is untouched and untouchable.** If the pad was a CSPRNG or hardware
   draw, nothing in any round recovers it. A clean negative on the enumerable families does **not**
   touch this branch — it only shrinks the "cheap seeded PRNG" hypothesis. This branch is real and may
   be the true one (doctrine §5); leave it untouched.

---

## Open governance item the coordinator must decide (C-canon)

**Should the 3 changed payload bytes (idx 45, 50, 246 → `payload_resolved.bin`) become canonical?**
Round 19 C1 corrected them and re-ran B-05 clean, but **B-04 / R16-KDF / R17 are input-sensitive
downstream** of the payload bytes. Lane C **flags but does not decide** this. If promoted to canon,
those three lanes must be re-checked against the new input and their `LEDGER.json` coverage restated.
Tracked as `LEDGER.json:C-CANON-PAYLOAD-3BYTES` (status `open`).

---

## One transcription candidate flagged for a human (C-eyeball)

> **[X1/R32 scope note]** "Transcription closed / verified three ways" holds for the **LP2 typeface only**: T1's
> pooled G-READ-ALL FAILED (1,879/1,976 = 95.09 %, bar 99 %; LP1 94.60 % recall, undiagnosed). **p27:93 (U→B, margin 5,
> smallest in corpus; `round19/T1/RESULTS.md` line 414/488) is STILL UNRESOLVED and still needs a human to look at the glyph.**

**T1 p27:93, U→B, margin 5.** This is the single weakest transcription disagreement Round 19's T1
audit surfaced (canon upheld 450/450 overall, but this cell's margin is thin). It wants a human eye
on the actual glyph, not another automated pass. Not load-bearing for any current verdict, but worth
resolving before the next transcription-dependent sweep.

---

## ~~Do NOT re-run (foreclosed)~~ Measured bounds (SUPERSEDED R36 audit: see `ELIMINATION-LEDGER.md` "Measured bounds and their reopen conditions" and "Reopen under the repaired instrument" above)

Published-keytext/running-key (doublet-excluded by mechanism); the number channel (Round 11, 7 lenses
NULL); OSINT/AN-END retrieval (unreachable by construction); attribution-to-a-name (359-word corpus
< floor); stego/LSB/OutGuess/red-rune re-runs; autokey/ciphertext-feedback (positively refuted — the
one live reopener, A-03 haplography, was checked NEGATIVE by Round 20 N2); any ciphertext-only sweep
under a flat prior, a rigid decoder, or an English-only scorer. Before opening any lane, query
`LEDGER.json` `coverage`/`not_covered`, not `status`.
