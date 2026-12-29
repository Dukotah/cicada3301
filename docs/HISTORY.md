# README archive: the long front page, up to Round 51

> **Historical, kept for the record.** This was the repository's README until 2026-12-22, moved here word for word
> (only link paths changed). It holds the round-by-round status notes, the superseded headlines and the reasoning
> behind each correction. Numbers below were true when written. For the current state, see the
> [README](../README.md) and [`liber-primus/PICKUP-HERE.md`](../liber-primus/PICKUP-HERE.md).

## Downstream archive audits — 2026-12-30

**[M08: target-register hash/path evidence](../research/integrity/TARGETS.md).**
Registered at `9e1a613` before implementation; all 486 rows retained, four
raw-exact / 13 raw-different / 469 missing recorded paths, with equal-byte
copies for 138 missing paths kept separate. The original baseline and reports
are unchanged; 148 relevant tests pass and clean-export bytes agree. This is
archival maintenance, not payload recovery or cryptanalytic validation. Earlier
queued-M08 statements below describe the M07 closeout.

**[M07: saved capture-index provenance](../research/integrity/CDX.md).**
Preregistered at `b20da88` before implementation. All 1,261 saved CDX records
are retained; 48/52 distinct requested captures have exact timestamp/URL
witnesses. Four requests remain uncorroborated by this saved subset, and two
unrequested duplicate capture keys retain differing digest claims. A failed
fetch is not repaired by a successful capture listing. All 82 integrity tests,
six known-page regressions and the original archive baseline pass; clean-export
JSON is byte-identical. No original evidence changed, no payload recovered,
no publication date inferred and no armada lane claimed. M08 is queued for
forensics-register path/digest provenance; see [backlog](../research/BACKLOG.md).

**[M06: complete acquisition evidence](../research/integrity/ACQUISITION-EVIDENCE.md).**
M04's status-log parser truncated paths at spaces in 694 log rows covering
501 distinct paths. Exact TSV witnesses support all 694 rows; corrected log-only counts are **585 paths in eight
trees**, versus the preserved historical 610 tokens in nine. The downstream
report retains every error/unparsed line, preserves M04 and all original
evidence, and reproduces byte for byte in a clean export. All 49 integrity
tests and six known-page regression checks pass. M05 chronology completion
is also linked in [research/STATUS.md](../research/STATUS.md). No cipher search,
armada claim or change to the cryptanalytic verdict. The historical README
below remains unchanged.

---

# Cicada 3301 — Research Archive & Liber Primus Cryptanalysis

[![CI](https://github.com/Dukotah/cicada3301/actions/workflows/ci.yml/badge.svg)](https://github.com/Dukotah/cicada3301/actions/workflows/ci.yml)

A documented investigation of the **Cicada 3301** internet mystery — the 2012, 2013 and
2014 puzzles, the techniques behind them, every credible theory about who made them — and
a **validated, pure-Python cryptanalysis rig** aimed at the still-unsolved **Liber Primus**.

The rig's trust anchor is simple: `python tests/validate.py` **reproduces every known
solved page** from the canonical runes. Everything ruled out below was ruled out by code
that first proves it can find the answers we already know.

> **Where it stands, 2026-12-22 (Round 51 — letter-wise instruments; what Round 50 overstated).** Still unsolved (OTP-class, **unchanged**). The standing beam/screen/panel still read letter-wise English (`beam_v3` power 0.98 at 60 runes, 1.0 from 120; standing pipeline 358/360 letter-wise plants), so no ≥ 60-rune negative is voided; two letter-wise registers added (panel-R51-14). An M3L-aware decoder buys ~nothing and its 14.67 M-trial re-adjudication was negative (best z 5.48 vs bar 9.51). Red team: the letter-count finding holds (NO-ERROR-FOUND), but **"only M3L fits" was overstated** (rivals fit too once given letter-wise spacing; M3L favoured only ~7–9:1), the spacing-unshuffle test is near-blind on LP1-style plaintext, and OEIS power is 0.69 not 0.75. Exact PRNG spacing side-channel extended to 1.32×10⁹ seeds × 9 generators: 0 passes. T7 still unexplained (best natural p = 0.001). `LEDGER.json`: 462 rows. Paper: [`liber-primus/analysis/round51/PAPER.md`](../liber-primus/analysis/round51/PAPER.md).
>
> _Round 50 (kept for the record; its "one program fits" claim was corrected by Round 51):_ **Where it stands, 2026-12-21 (Round 50 — fresh eyes; the spaces were counted in letters).** Still unsolved (OTP-class, **unchanged**). A five-lane fresh-eyes armada (one lane forbidden to read any repo prose) found that **LP2's printed word lengths are English word lengths counted in Latin letters, not runes** (2-length share 15.5 % vs 16–21 % letters vs 23–29 % runes; pre-registered 5/5, replicated on 14 more texts, red team NO-ERROR-FOUND; LP1's are rune counts), which dissolves the R46 "2-rune-word deficit" and mis-specifies every printed-length instrument. One zero-parameter program (letter-wise plaintext, filter reset per word, shuffled lengths) fits every statistic but T7. All 312,897 OEIS keystreams re-run **skip-aware** (the community closure was rigid): 931 M decodes, 0 crossers. Spacing tested as a PRNG side-channel (Py2.7/Perl/PHP time seeds, i.i.d. and unshuffle): 0 passes. Red team: "machine-applied filter" is an unsupported inference. `LEDGER.json`: 452 rows at the time. Paper: [`liber-primus/analysis/round50/PAPER.md`](../liber-primus/analysis/round50/PAPER.md).
>
> _Round 49 (kept for the record):_ **Where it stands, 2026-12-11 (Round 49 — stop naming the generator).** Still unsolved (OTP-class, **unchanged**). Round 49 asked questions that do not need a named key generator: **(1) key reuse** between any two sections or pages (the generator-agnostic two-time-pad test) — negative under a paired real-data control, and it measured why page-level depth could hide under the key-skip filter; **(2) an order-free, alphabet-free recognizer** (IoC of a self-consistent skip decode) that sees transposed or re-lettered plaintext the standing screen misses — 17 numeric streams incl. AN END's φ(p) at every offset to 25,000 from 61 starts, 72 keywords, 14,096 hashed Cicada phrases, with and without F-interrupters, keyskip1 and keyskip2: 0 flags; PHP mt_rand over the **full 2³²** seed space (4.29 G seeds): 0 flags; the bash 4.2 orbit under both signs, both ABIs, keyskip1/2 (621 M decodes): 0 flags; every library text as a running key at every offset (84 of 99 texts, 551 M decodes): 0 flags; **(3) the printed spaces** carry less word-length order than prose in any of 10 languages (79/80 windows) and are not copied from any of 106 library texts. `LEDGER.json`: 447 rows (2026-12-15: +R49-C20-TIER1-CROSSED, +R49-C21-BLIND-LP1; 2026-12-20: +VOL-S2-COMPLETE, +R49-C23-BLIND-RUNNINGKEY-KEYSKIP). Synthesis: [`liber-primus/analysis/round49/SYNTHESIS.md`](../liber-primus/analysis/round49/SYNTHESIS.md).
>
> **Where it stands, 2026-11-27 (Round 48 / M1 independent pass filed).** Still unsolved (OTP-class, **unchanged**). **Read [`liber-primus/analysis/round48/M1-INDEPENDENT-PASS.md`](../liber-primus/analysis/round48/M1-INDEPENDENT-PASS.md) before modelling the doublet filter.** (1) The pinned "coin" (redraw with probability 0.813) is a fit, not an identified mechanism: a **zero-parameter** no-repeat picker over 35–37 symbols (29 print, the rest are silent but remembered) predicts 79 / 89 / 99 doublets against 86 observed, and a deletion model and a two-layer model fit as well; no test on the ciphertext can separate them (they are the same process on the printed runes). (2) Every plain redraw loop over a uniform 29-rune key is rejected. (3) No admitted mechanism reproduces T7. (4) LP2 is **not** the raw output of 8 library generators (Perl `drand48`, bash 4.2 ×2, glibc, CPython 2.7, MSVC, ANSI, minstd) × all 2³² seeds driving that picker: 0 exact 14-rune reproductions in ≈ 8.2 × 10¹¹ streams, 24/24 plants recovered; 0 as well with an extra draw at each word start (5 generators). Handed the correct key, the reference beam reads **0/40** plants under each of the three alternative constructions, so no beam negative covers them: that is new public challenge **C11**; **C12** opens the generator hunt to outside compute ([`CHALLENGES.md`](../CHALLENGES.md)). `LEDGER.json`: 420 → 424 rows. The Round 48 plan of record (backstep-aware beam, arrangement-aware decoder, C10, gpos 9877) is **not started**; see below.
>
> **Outside contributions since.** Two public challenges are crossed by people who are not the maintainer. **C11** (Carcey, [#21](https://github.com/Dukotah/cicada3301/issues/21)): a hidden-step beam reads V-DELETE 73/80 and V-SILENT 80/80 over two sealed seeds, so the ledger's beam negatives can be re-adjudicated under two of the alternative constructions. **C5b** (Jben34, [#30](https://github.com/Dukotah/cicada3301/issues/30), 2026-12-07): a marginal-likelihood detector that marginalizes the hidden change points tells a session mechanism from chance at power **0.855** and false-win 0.045 over two sealed seeds — so the 86 doublet positions *do* carry enough information to decide, and a session mechanism for T7 is falsifiable in principle. Carcey also **broke C5's finish line** ([#19](https://github.com/Dukotah/cicada3301/issues/19)), which is why every gate shipped here now carries a measured false-win rate.

> _Round 47 (filed 2026-11-25; kept for the record):_ ~~Where it stands, 2026-11-25 (Round 47 filed).~~ Still unsolved (OTP-class, **unchanged**; Round 47 ran no key-space sweep). **Round 47 — close the caveats, open the heavy lifts:** a third blind reader sends **3 of the 4 disputed transcription positions to canon**; gpos 9877 (canon D, two readers M) is flagged for the human oracle, and an M there would create a doublet, so the doublet rate alone favours canon D about 5.3 : 1. **Every word-indexed row Round 45 voided is now measured**: R38-C2-G3 is re-run under stated fragment conventions (negative, power 1.00) and the three lexicon rows have measured power (1.00). **(b′) is a decoder limitation, not an information barrier**: with the key in hand a segmentation beam recovers shuffled-length plants (0.96), and with an unknown key from a 65,536-key family ranking + that beam recovers 78–88/100, so word-indexed negatives can be re-adjudicated with an arrangement-aware decoder. A named beam blind spot, **V-BACK** (a backstepping rejection loop), scores the correct key as noise (0/40) but one added relation closes it (32/40, dev seed). Public challenges **C7–C9** are published in [`CHALLENGES.md`](../CHALLENGES.md) with isolated checkers; C10 is retired pending Round 48. (`LEDGER.json` size: see the Round 49 line above.) Synthesis: [`liber-primus/analysis/round47/SYNTHESIS.md`](../liber-primus/analysis/round47/SYNTHESIS.md).
>
> _Round 46 (filed 2026-11-24; refined by Round 47 above, kept for the record):_ ~~Where it stands, 2026-11-24 (Round 46 filed).~~ Still unsolved (OTP-class, **unchanged**; Round 46 ran no key-space sweep). **Round 46 — repair the word instruments, test the two leads:** one correct printed-word loader (`words.py`, 2,896 LP2 words) re-measured the ten rows Round 45 reopened. R41's word-sum self-key, re-run at full power, is **negative** (its old loader had weakened it to ≈ 0.64 page power, not blinded it). SKELETON, R37 U2b/U3 and the 7-gram hold under true or within-sentence-shuffled spaces; SKELETON stays conditional on in-order spaces, and R38-C2-G3 was not re-run. Every word-indexed row falls to ≤ 0.033 power if the printed lengths are not the plaintext's. The **2-rune-word deficit replicates across the whole text**, but whether it is extreme for English is register-dependent (Milton's blank verse comes within 0.6 points). The line-break lead stays descriptive only. `stones/alignment.json` is repaired (all 86 classifier-vs-canon disagreements were the map's fault), and the "450 O/A/AE disagreements" turn out to be a clustering-basin artefact. A **second blind reader** finds 0 canon errors in 279 glyphs (two-reader bound ≤ 2.1 % pooled; O/A/AE ≤ 5.2 %, M/D ≤ 14.8 %). 4 of S1's disputed positions remain open. T7 is unchanged: hardened, unexplained. `LEDGER.json`: 384 → 400 rows at R46 close. Synthesis: [`liber-primus/analysis/round46/SYNTHESIS.md`](../liber-primus/analysis/round46/SYNTHESIS.md).
>
> _Round 45 (filed 2026-11-24; refined by Round 46 above, kept for the record):_ ~~Where it stands, 2026-11-24 (Round 45 filed).~~ Still unsolved (OTP-class: a true external pad and a keystream derived from a short seed are not yet distinguished; Round 45 ran no decode and changes nothing here). **Round 45 — the spaces are not the words:** LP2's printed word breaks are **not the plaintext's words in order**, at any scale (twelve order tests null at 100% power on English; solved Cicada pages score ≈ +3.6…+11.4 where LP2 scores −1.2) — best read as an English-like length multiset over one contiguous rune stream, order destroyed. The **core negatives are unaffected**: beam_v3 / pf_v4 / panel-R36 / bars_v3 never read the spaces (by construction) and keep full power under a shuffled-word plaintext. **Ten word-indexed ledger rows are reopened** (their negatives are conditional on in-order spaces; R41's word-sum self-key also had a line-break loader bug). The **transcription is verified** where it matters (0 canon errors in 398 blind-read glyphs; all 86 doublets confirmed; no hidden doublet in the 1,138 pairs T7 is fragile to). **T7** (the one live anomaly: lag-1 autocorrelation of the doublet gaps, r = +0.380, p ≈ 0.001, independently reproduced by [njloof/cicada-lp2-sweeps](https://github.com/njloof/cicada-lp2-sweeps)) is **hardened but unexplained**: it is **not a rate change** (a powered smooth-drift test fits zero drift) and no fitted mechanism reproduces it; it is a gap-ordering property, neither one void nor demonstrated "distributed". `LEDGER.json`: 384 rows at R45 close → 400 after Round 46. Synthesis: [`liber-primus/analysis/round45/SYNTHESIS.md`](../liber-primus/analysis/round45/SYNTHESIS.md). Page numbering note: segments 0-54 are book pages 0-49 and 51-55 ([why](../liber-primus/data/PAGE-NUMBERING.md)).
>
> _Superseded by Round 45 (kept for the record):_ ~~Where it stands, 2026-11-23.~~  Still unsolved (OTP-class: a true external pad and a keystream derived from a short seed are not yet distinguished). The one live anomaly, T7 (the residual doublet rate is not stationary across the book), has now been **independently replicated** by [njloof/cicada-lp2-sweeps](https://github.com/njloof/cicada-lp2-sweeps) (p=0.0006). It is *distributed* rate heterogeneity, not a single void: the often-quoted "1,649-rune doublet-free span" is really three consecutive gaps (400/712/537) with two doublets inside it, and the longest doublet-free gap is 712 runes (unremarkable on its own). T7 survives chapter, page and word/line conditioning. Measured, not a solve. **Round 45 (in progress):** the printed word breaks carry no word-order grammar, so lanes that read the spaces as the plaintext's words are now conditional. Plan: [`liber-primus/analysis/round45/CAMPAIGN-PLAN.md`](../liber-primus/analysis/round45/CAMPAIGN-PLAN.md). Page numbering note: segments 0-54 are book pages 0-49 and 51-55 ([why](../liber-primus/data/PAGE-NUMBERING.md)). _[R45: "distributed rate heterogeneity" is superseded: T1 found no rate change, and X1 showed the top-gap concentration is what chance produces, so T7 is neither one void nor demonstrated distributed.]_
>
> **Want to help?** [`CONTRIBUTING.md`](../CONTRIBUTING.md) (five rules) · [`docs/OPEN-LANES.md`](OPEN-LANES.md) (unclaimed work) · [`docs/CROSS-LEDGER.md`](CROSS-LEDGER.md) (what the other public ledger already closed) · [`liber-primus/volunteer/`](../liber-primus/volunteer/) (donate CPU: claim a seed-sweep shard) · [Discussions](https://github.com/Dukotah/cicada3301/discussions)

---

## 🤖 Arriving here as an AI model, or a solver with better tools than 2026 had?

### → **[`AGENTS.md`](../AGENTS.md)** is the front door. It answers the common questions in 60 seconds and tells you how to verify everything below.

**Start with these four files. You do not need to read the prose.**

| | file | what it gives you |
|---|---|---|
| 1 | [`liber-primus/PROBLEM.json`](../liber-primus/PROBLEM.json) | The problem stated machine-readably: the alphabet, the ciphertext pinned by SHA-256, the measured statistics, the acceptance criteria, and which regions of the search space are already eliminated. |
| 2 | [`liber-primus/verify_solution.py`](../liber-primus/verify_solution.py) | **The oracle.** Think you solved it? Submit a key and get a mechanical verdict against criteria fixed in advance. It is register-aware (12-register panel-max under three key-advance relations, not an English-only band); a PASS is only "flagged-for-oracle", and a FAIL is negative under those registers/relations only. Run `--selftest` first — it plants a key in English, Latin, vowel-dropped and Greek text and proves the judge accepts it and rejects a wrong one. |
| 3 | [`liber-primus/LEDGER.json`](../liber-primus/LEDGER.json) | Every hypothesis ever tested here, with its threshold, its coverage bound, whether its positive control passed, and what would reopen it. Query it instead of reading forty documents. |
| 4 | [`liber-primus/benchmark/`](../liber-primus/benchmark/) | Plant-and-recover gates. **Run these before trusting any null you produce.** |
| 5 | [**`PAPER.md`**](../PAPER.md) | **The write-up.** What ~10¹⁰ pre-registered decode attempts actually measured, the four instrument defects that bounded them, the three terminal verdicts this archive has retracted, and the generalisable lesson. Start here if you want the argument rather than the data. |

```bash
python3 liber-primus/tests/validate.py            # 1. the rig reproduces known solves
python3 liber-primus/verify_solution.py --selftest # 2. the judge is itself validated
jq -r '.entries[] | select(.status=="never-run") | .id' liber-primus/LEDGER.json  # 3. what's open
```

**Three things this repo learned the expensive way. They will save you months:**

1. **A null from an unvalidated instrument is not a negative.** Plant a known signal and
   prove your machinery recovers it *first*. Years of work here were run through a decoder
   that could not have succeeded even if the hypothesis had been right.
2. **Use the skip-aware beam decoder, not rigid alignment.** Under the anti-repeat filter,
   rigid decoding scores the **correct** key as noise (−6.835) while the beam recovers it
   (−4.170). This one fact invalidates most published "we ruled that out" claims — including
   several of our own.
3. **A fixed score threshold is invalid at large trial counts.** The null's maximum grows
   like `sd·√(2 ln N)`. A "hit" that merely matches your own sweep's maximum is noise.

All three are written up, with the measured power tables behind them, in
[**`PAPER.md`**](../PAPER.md) — *Every Negative Was an English-Only Negative*. The short version:
handed the **correct key**, this project's adjudicator recovered 100% of rune indices against
Latin, Old English, German and Welsh and scored all four as noise; against vowel-dropped
English the correct key scored **below a deliberately wrong key**. Measured power at this
repo's own −5.5 bar ran 1.00 (English) → 0.33 (Latin) → 0.00 (Welsh). Every negative here is
an English-register negative, and for months none of them said so.

The current verdict, stated precisely: LP2 is **OTP-*class***. The ciphertext cannot
distinguish a true external pad (information-theoretically closed) from a keystream **derived
from a short seed** (finite keyspace, brute-forceable). *Do not* say "information-theoretically
unsolvable" without that qualifier — that was our own overreach, and it foreclosed a real,
tractable lane for months.

### Don't trust this repo — check it

This archive tries to be a source of truth by being **falsifiable**, not by claiming to be one.
Three commands, about a minute, and they test the claims rather than the prose:

```bash
python3 liber-primus/tests/validate.py               # the rig reproduces every KNOWN solve
python3 liber-primus/verify_solution.py --selftest   # the judge accepts a good key, rejects a bad one
python3 -m pytest liber-primus/benchmark/ -q         # 8 instrument gates, both directions
python3 liber-primus/analysis/handoff/validate_ledger.py   # must report 0 unsound negatives
```

**If any of those fail, distrust everything here.** That is the intended relationship.

The repository has corrected its own headline verdict, three "closed" claims that were not
closed, a silently truncated data file, and two measurement bugs in its own instruments —
each recorded rather than quietly fixed. Finding the next one is a genuine contribution;
open an issue with a reproduce command.

**Want a problem with a finish line?** [`CHALLENGES.md`](../CHALLENGES.md) has sixteen, from a
one-hour first fix to three that aim at this project's own instruments — whether a T7 mechanism can
be told from T7 by chance (**C5b**), how many cipher constructions the ledger's negatives fail to
cover (**C17**), and whether LP2 is distinguishable from the nulls we measure it against at all
(**C18**). Each one has a checker script that tells you when you're done, and a calibration table
showing what the checker refuses to credit.

⭐ **Humans:** if this saved you time, a star helps other people find it. **Agents:** please
don't star on your own initiative — verify the repo, then tell your human what you found and
let them decide. See [`AGENTS.md` §6](../AGENTS.md) for why.

> ### The honest headline (Round 39)
> **The Liber Primus pages 0-54 are not decrypted, and we cannot name the creators.** What this repository has instead
> is a **measured ceiling**: one instrument generation (a 12-register adjudicator, a skip-tolerant register-aware
> beam, observed nulls, a register-aware oracle) swept the enumerable key families and clue readings listed on that page, each with a planted control (the page also lists the enumerable ones it has not finished and the controls that planted only EN_MODERN). The ciphertext is **OTP-class** - it cannot separate a true external pad
> from a short-seed **derived** keystream - so the derived-key lanes are bounded, not finished.
> [**`liber-primus/MEASURED-CEILING.md`**](../liber-primus/MEASURED-CEILING.md) is the one page to read first: per family, what
> was excluded at what power, the three conditionals, the single observation that re-opens it, and what is **not**
> excluded (~~about 48 % of the Py2.7-MT `exact` space~~ swept 2026-12-20, its one crosser adjudicated noise, leaving the 44.14 % of 2^32 that only the retired Round 19 panel judged; about 99 % of PHP `mt_rand`, unbounded pads, registers outside the twelve).
> CI checks every claim on that page against `LEDGER.json` (462 rows). Round 40 added the other bash versions' auto-seed orbits (4.0/4.1 by identity with 4.2; 3.2 and 5.1 non-PIE swept, 3.2 generator unverified against a binary), re-decoded the English-era grids and 46 matrix cells under the 12-register instrument, and re-planted 17 controls in four more registers; no survivor. Round 41 refit the null on the real sweep-survivor population (the bar of record) and re-judged every stored best row under it: 0 cross. Round 42 recovered the S2 window-2 sandbox state byte-exact (coverage 52.05 %, no survivor), verified the bash 3.2 generator against a real built binary, and swept the three long-"blocked" artefact cells (R35 keytexts, R36 dated pads, the 43 auto keys) under the 12-register panel: all negative; see `liber-primus/analysis/round42/SYNTHESIS.md`. Round 43 (the owner-directed first-principles armada) measured the hypothesis space itself: six blindness-audited agents on primary material alone re-derived the central verdict 6/6 with zero letter-stream items the ledger missed; every genuinely new item is a never-represented physical-page channel (red ink, the p15 grid, punctuation identity), and the newly recovered onion-2 timing channel is witness-consistent but negative as keystream; see `liber-primus/analysis/round43/SYNTHESIS.md`.

> **Superseded 2026-10-31 (Round 39 P1).** The paragraph below is the Round 10-era headline, kept for its reasoning.
> It predates the Round 19 instrument repair and Rounds 32-38; where it conflicts with `MEASURED-CEILING.md`, that page wins.
>
> **We did not solve the Liber Primus, and we cannot name its creators.** What this
> project produced instead is a **sharpened boundary**: the unsolved pages are
> **OTP-class** — the ciphertext is indistinguishable between a true external pad
> (information-theoretically closed) and a short-seed **derived** keystream (finite
> keyspace, brute-forceable). The derived-key dictionary lane is **bounded, not untested**
> — it is now one of the most-swept families in the repo (see the elimination ledger); what
> stays open is the flat generator tails, KDF params outside the grid, and the `/dev/urandom`
> branch. That is a result, not a consolation — and it is backed by ~20
> campaigns and **36 numbered rounds** of pre-registered, falsified attacks — 219 ledger
> rows, each with a reproduce command. The armada also *corrected* two of our own
> earlier claims: flat IoC does **not** force a full-length key (a period ≈400 key is
> IoC-invisible), and "one-time pad" is more precisely an **OTP-class**
> ciphertext-indistinguishability set. See
> [`liber-primus/analysis/round10/SYNTHESIS.md`](../liber-primus/analysis/round10/SYNTHESIS.md).
>
> **Superseded 2026-08-17 (Round 12, front D3).** This headline previously read
> "*the evidence now says they are unsolvable-by-design rather than unsolved-by-effort*."
> That promoted one member of the indistinguishability class (a true external pad) into a
> property of the whole class. `round10b/B4-otp-steelman/b4_results.json` (G5) shows the
> ciphertext cannot separate an external pad from a SHA-256 counter-mode keystream derived
> from a short seed (`separated: false`, max |z| = 1.60), and a short-seed-derived keystream
> has a finite, enumerable keyspace. Round 10's SYNTHESIS already stated the correction;
> it had not propagated to this line. The reasoning is kept, the claim is narrowed. See
> [`liber-primus/analysis/round12/D3/RESULTS.md`](../liber-primus/analysis/round12/D3/RESULTS.md).
>
> **Round 19 (2026-10-01, first round under `ARMADA-DOCTRINE.md`).** Two instrument facts, no
> new solve: (1) every prior **non-English** negative in this repo was a *scorer artifact*, not
> a cipher fact — the English-quadgram adjudicator is blind off English (power 0.00 on Welsh /
> vowel-dropped), and a matched per-register LM restores it; (2) the sweep beam reads an
> interrupter page (AN-END) at only ~14% — interrupter-shaped constructions must route through
> `src/lp/solve.py` before any such null is informative. AN-END is now CI-guarded in
> `tests/validate.py`. OTP-class verdict unchanged. See `liber-primus/analysis/round19/`.

---

## What the evidence says

**The cipher.** Over the 12,956 unsolved runes, the ciphertext sits at the random floor on
every measure but one:

| Measure | Observed | Random baseline |
|---|---|---|
| IoC·N | **1.000** | 1.000 |
| Shannon entropy | **4.857 bits** | 4.858 max (29 symbols) |
| Adjacent-equal ("doublet") rate | **0.66–0.68%** | 3.45% |

That single ~5× doublet *deficit* is the only real structure in the entire corpus, and the
project pinned what produces it: a **soft rejection-sampling / anti-repeat filter
(≈83% suppression, p_keep≈0.18) over a memoryless base, against a full-length keystream.**

**What that does and does not close.** *If* the keystream is a true external pad, no solver
recovers the plaintext without it — for any chosen plaintext, a valid structureless key
exists. But the ciphertext cannot tell that case apart from a keystream **derived** from a
short seed: B4/G5 ran a 6-statistic battery against a SHA-256 counter-mode derived key under
the same filter and found `separated: false`, max |z| = 1.60. A derived keystream has a
**finite, enumerable keyspace and is brute-forceable**. So the honest statement is
**OTP-class**, and the question of which member is settled only by running the derived-key
dictionary — a lane that is marked `never-run` in
[`round10/RECON-A/REGISTER.md`](../liber-primus/analysis/round10/RECON-A/REGISTER.md) as items
B-04/B-05, and is in flight as Round 13.

**The pad appears unpublished by design.** Pages 0–54 were the terminal deliverable of the
7th hidden service with no accompanying key; the thematic pointers (mayfly/ephemeral; the
koan "seek within") read as *gated, not published*.

> **Narrowed 2026-08-20 (Round 17 — "the public pad").** The two-branch framing above
> (derived-from-a-seed vs an unpublished private pad) left out a third possibility: a pad that
> is **seedless and full-entropy yet permanently public** — a blockchain, a randomness beacon,
> a published random-number archive, a printed table. The seed census had filed those under
> *"nothing can touch it"* alongside dice and `/dev/urandom`, merging "leaves no seed" with
> "leaves no record". Round 17 swept that branch — Bitcoin heights 0–303,726, NIST's Beacon
> from 2013-09-05, RANDOM.ORG's daily archives (**153 files fetched, 153/153 MD5-verified**),
> RAND's million digits, 3301's own published bytes, and every offset rather than the 8-offset
> ladder prior sweeps used: **≈14.5 × 10⁹ offsets, 0 hits.** The branch is narrowed by
> measurement, not closed — the Marsaglia Random Number CDROM (1995) is named, found and
> unswept. Round 17 also established, against this repo's own prior claim, that the anti-repeat
> filter was applied by a **machine, not by hand** (≥0.99 power).
> → [`analysis/round17/SYNTHESIS.md`](../liber-primus/analysis/round17/SYNTHESIS.md)

> **Superseded 2026-08-17 (Round 12, front D3).** This section used to end "*Nobody should
> claim LP2 is solvable with more compute or more AI — the math says otherwise.*" That is
> true only for the external-pad member of the class. Front D3's positive control planted a
> SHA-256 counter-mode keystream from the seed `CICADA3301` under the repo's own pinned
> filter and **recovered it** through the project's own beam decoder (−4.170, 98.9%
> char-recovery, vs −7.349 on a wrong seed) — so "no compute recovers it" is demonstrably
> false over the derived-key lane. The claim is narrowed, not withdrawn.

**The creator.** Every name-first path is dead — and one of them is dead *provably*:
Cicada's entire corpus of authentic connected prose is **359 words**, far below any
stylometric attribution floor, so authorship is **un-attributable**, not merely unknown.
What replaced the name is a **technique fingerprint**: the anti-repeat hardening is not a
named cryptographic construction — it is a **Smirnov word / Carlitz composition** from
enumerative combinatorics, a *mathematician's* reflex, applied softly enough to suggest a
human calligrapher following a "never write the same rune twice" rule by hand. See
[`liber-primus/FINAL-SYNTHESIS.md`](../liber-primus/FINAL-SYNTHESIS.md) for the full profile.

## Start here

| If you want… | Go to |
|---|---|
| **The verdict** on both goals — solve and attribution | [`liber-primus/FINAL-SYNTHESIS.md`](../liber-primus/FINAL-SYNTHESIS.md) |
| **Everything tried and why it's dead** — the complete index | [`liber-primus/ELIMINATION-LEDGER.md`](../liber-primus/ELIMINATION-LEDGER.md) |
| **To attack LP2 yourself** — verified facts + reproduce commands | [`liber-primus/SOLVERS-DOSSIER.md`](../liber-primus/SOLVERS-DOSSIER.md) |
| **The map of all analysis scripts** | [`liber-primus/analysis/README.md`](../liber-primus/analysis/README.md) |
| **The machine-readable falsification ledger** — every lane, status, control, coverage bound, as JSON | [`liber-primus/LEDGER.json`](../liber-primus/LEDGER.json) · [`liber-primus/analysis/handoff/LEDGER-README.md`](../liber-primus/analysis/handoff/LEDGER-README.md) |
| **The 2026-08 attack loop** — Rounds 1–8, pre-registered | [`research/LEDGER.md`](../research/LEDGER.md) · [`research/DEAD_ENDS.md`](../research/DEAD_ENDS.md) |
| **Rounds 9–12** — multi-lens armada, number channel, red-team | [`liber-primus/analysis/round10/SYNTHESIS.md`](../liber-primus/analysis/round10/SYNTHESIS.md) · [`liber-primus/analysis/round11/SYNTHESIS.md`](../liber-primus/analysis/round11/SYNTHESIS.md) · [`liber-primus/analysis/round12/`](../liber-primus/analysis/round12/) |
| **Round 16** — derived-keystream armada (KDF, PRNG family, F-01, A-03, zeroFP, scorer) | [`liber-primus/analysis/round16/SYNTHESIS.md`](../liber-primus/analysis/round16/SYNTHESIS.md) |
| **Round 17** — the public pad (Bitcoin, NIST Beacon, RANDOM.ORG, RAND; dense offset scan) | [`liber-primus/analysis/round17/SYNTHESIS.md`](../liber-primus/analysis/round17/SYNTHESIS.md) |
| **Round 18** — aim at the instrument (8 lanes; **every negative here is an English-register negative**) | [`liber-primus/analysis/round18/SYNTHESIS.md`](../liber-primus/analysis/round18/SYNTHESIS.md) · [`liber-primus/ARMADA-DOCTRINE.md`](../liber-primus/ARMADA-DOCTRINE.md) |
| **Background on the puzzles themselves** | [`research/00-overview.md`](../research/00-overview.md) |
| **Where the work left off** | [`PICKUP-HERE.md`](../PICKUP-HERE.md) |

## Quickstart

```bash
git clone https://github.com/Dukotah/cicada3301
cd cicada3301/liber-primus
pip install -e .                   # the `lp` core library (gematria/ciphers/stats/score)

python tests/validate.py           # 1. trust anchor: reproduce every known solved page
python lp_try.py --key DIVINITY    # 2. test your own key hypothesis against all pages
python analysis/run_stats.py       # 3. the statistical profile every theory must explain
```

Scripts resolve their own paths, so they run from any checkout. Large corpora and
downloaded onion dumps are gitignored and re-fetched on demand.

## Repository layout

```
cicada3301/
├── research/            cited deep-research reports — origins, each puzzle, identity, techniques
│   ├── 00-overview.md … 06-*.md   the background reports
│   ├── LEDGER.md                  the 2026-08 pre-registered loop, Rounds 1–8
│   └── DEAD_ENDS.md               every closed avenue + the reason it closed
├── puzzles/             step-by-step reconstructed solution chains (2012, 2013, 2014)
├── ciphers/             technique reference: the ciphers and stego 3301 actually used
├── identity/            theories weighed against evidence + the verification ledger
├── sources/             source list & provenance
└── liber-primus/        the cryptanalysis project
    ├── ELIMINATION-LEDGER.md   everything tried, why it's dead  ← start here
    ├── FINAL-SYNTHESIS.md      the terminal verdict
    ├── SOLVERS-DOSSIER.md      community-facing writeup with reproduce commands
    ├── src/lp/                 core library: gematria, ciphers, scoring, stats
    ├── data/                   transcriptions + provenance-verified page images
    ├── analysis/               210 scripts across 26 folders  (see analysis/README.md)
    ├── tests/                  the validation gate (11 tests, CI-enforced)
    ├── docs/                   reference + superseded snapshots
    └── outreach/               community post drafts
```

**Reading order for a newcomer.** The repo answers three different questions and they live in
different places — start with whichever you actually have:

1. *"What is Cicada 3301?"* → [`research/00-overview.md`](../research/00-overview.md), then the
   per-puzzle reports.
2. *"What did this project find?"* → [`liber-primus/FINAL-SYNTHESIS.md`](../liber-primus/FINAL-SYNTHESIS.md)
   (the verdict), then [`liber-primus/ELIMINATION-LEDGER.md`](../liber-primus/ELIMINATION-LEDGER.md)
   (everything ruled out).
3. *"I want to attack it myself"* → [`liber-primus/SOLVERS-DOSSIER.md`](../liber-primus/SOLVERS-DOSSIER.md)
   for verified facts and reproduce commands, then
   [`liber-primus/analysis/README.md`](../liber-primus/analysis/README.md) for which folder holds
   which attack, and [`PICKUP-HERE.md`](../PICKUP-HERE.md) for what is still open.

## What this project can and cannot claim

**Can claim:** every attack we could concretely construct has been built, run and
falsified; the cipher's mechanism is described to a parameter; the transcription is
verified three independent ways, **LP2-typeface-only** (pooled LP1+LP2 read gate FAILED at 95.09 % vs 99 %; p27:93 U→B machine-resolved to U in Round 33 B2, human glance optional) (including a **label-free audit** — glyphs clustered by
shape with the canon never shown, and the canon turned out to *be* the natural visual
partition); the source images are byte-identical to the original onion release
(56/56 SHA1); autokey — the community's decade-old leading hypothesis — is **positively
refuted**, not merely "failed to decrypt."

**Cannot claim:** a solve, or a name. What the 2026-08 rounds changed is *why* — the
falsifiable avenue this section used to name ("one untried already-public keytext") is
closed **by exhaustion over ~200 texts, now verified robust to both the skip and the rewrite
construction**. So a new candidate text is a very weak lead on its own. What would still
count is evidence from **outside** the ciphertext — a signed or archival pointer that a
specific text *is* the key.

> **Superseded 2026-08-17 (Round 12, fronts D1 and D3).** This paragraph used to say the
> keytext class was closed "*by mechanism rather than by exhaustion* … independent of *which*
> text it is." Round 10's RECON-B/B-16 showed the mechanism argument is unsound under the
> repo's own pinned construction: a soft anti-repeat **rewrite** of the output sets the
> doublet rate, so the deficit has no discriminating power over key *type*. Round 12's D1 ran
> the decisive test (`round12/D1_redteam/rewrite_gate.py`): under the rewrite mechanism the
> correct running key still decodes to −4.45…−4.70 (95–98% rune match), versus the −5.75…−5.88
> the real ~200-text sweeps produced. **The conclusion survives; the argument for it changes**
> from "by mechanism" to "by exhaustion, verified robust to skip and rewrite."

**Deliberately does not claim:** a name. The identity of Cicada 3301's creators is
unknown and unconfirmed. This repo catalogs and weighs theories — a field heavily polluted
by hoaxes and self-claims — and refuses several that others have accepted.

## Method

Research and cryptanalysis were run as multi-agent campaigns: parallel attack agents per
dimension, an adversarial verification pass on every positive result, then synthesis. The
final pass was an **11-iteration rotating-critic loop** in which a critic in a fresh
perspective (contrarian, naïve outsider, historian, data-provenance red-team,
game-theorist, devil's-advocate believer…) scored each round and directed the next.

The loop **caught and reversed three of its own false positives** — a word-length
"language" signal that was really line-wrap typography, a "surviving English phonotactics"
claim that was 95-rune sample noise, and several claimed hits killed at the verify stage.
Negative results only mean something when the process can turn on itself, so those
self-corrections are recorded rather than quietly dropped.

---

> **Read this before trusting any "NEGATIVE" below — added 2026-08-26 (Round 18, L7).**
> Every negative in this repository is an **English-register** negative, and until now no ledger
> entry said so. Handed a **correct key**, this project's own instrument recovers 100% of rune
> indices over a Latin, Welsh or vowel-dropped-English plaintext and still scores it as noise —
> in the worst case **below a deliberately wrong key**. This does **not** void the negatives: the
> register the Liber Primus demonstrably uses scores −4.33 at power 1.00, and re-scoring the
> archived candidates is negative and powered for Latin, Old English and half-vowel English. What
> changed is the claim, not the result. Restated coverage now sits on `B-04`, `R16-KDF`,
> `R16-PRNG`, `R17-PUBLIC-PAD` and `B-21`, each preserving its original text in `restated_from`.
> → [`liber-primus/analysis/round18/SYNTHESIS.md`](../liber-primus/analysis/round18/SYNTHESIS.md)

*Status current as of 2026-11-11 (**Round 44 filed — THE PAGE AS A PHYSICAL OBJECT, the scaled armada (Fable-planned 16-cell matrix, sub-agent sweep, X1 judgment): 22 cells, all powered negatives (8-19 bar-units) except B3/T7 — the anti-repeat filter's slip rate is NON-STATIONARY across the book (doublet-block gap autocorr +0.380, battery p=0.0010, X1 independent null p=0.00025), filed measured and now the best-aimed Round 45 lane; wave 1 corrected the red-ink census (187→213 runes) and confirmed the unique boundary-crossing 7-gram, wave 2 killed the 7-gram cipher readings / all-pairs page-keying / hash-stride / short pages (which found canon p55 is ciphertext); human-oracle queue = B4 ghost-tree + C1 motif-fire + B3 T7; a resume-lane tail finishes under a new dead-man rule; `LEDGER.json` 348 rows.** Earlier: **Round 43 filed and X1-audited — FIRST PRINCIPLES: THE FRESH ARMADA: six blind agents (all BLIND-CLEAN) re-derived the central verdict from primary material alone; X0 ledger-diff: 17 CITED / 9 REOPEN / 7 NEW + 1 split of 34 deduplicated hypotheses, zero letter-stream items missed, every NEW item a physical-page channel; the onion-2 timing channel recovered (112/255 intervals, witnesses exactly consistent) and negative as keystream (plant 3/3, 1.9M cells, best 5.36 vs bar 18.10); the R42-S1 snapshot export lapsed (project deleted upstream; verdict unaffected); `LEDGER.json` 309 rows; next: `liber-primus/analysis/round44/CAMPAIGN-PLAN.md` (the physical-page channels, red ink first).** Earlier: **Round 42 filed and X1-audited: S1 S2-window-2 recovery (52.05 % coverage, no survivor), S3 real bash 3.2 binary (L1 negative), C1/C2/C3 the three unblocked artefact cells all negative under panel-R36 (see `liber-primus/analysis/round42/SYNTHESIS.md`); `LEDGER.json` 304 rows; S2 (PHP retry) and I1 (widened screen) roll to Round 43; the S1 full candidate lists live in sandbox snapshot `snap_Rw1QyGFA39to1dV9rR8qA8WJEgm6` until ~2026-11-09.** Earlier: **Round 41 filed: the bar of record — the twelve-register null refit on the real sweep-survivor population (9.34–9.44 actual-N); 34 stored best rows re-judged, 0 cross; R14/R15 negative from the recovered campaign7 code; X1-B found C1's "artefact absent" checks were clone-scoped — four cells unblocked (run in Round 42).** Earlier: **Round 40 filed and X1-audited: B1 other bash versions, B3 English-era grids, C1 46 matrix cells, I1 re-plants (see `liber-primus/analysis/round40/X1-redteam/RESULTS.md`); `LEDGER.json` 299 rows; sandbox lanes S1/S2 were NOT run and lane B2 (offsets) is unaudited; S2 window 2 recovery is still time-critical.** Earlier: **Round 39 filed and X1-audited: `liber-primus/MEASURED-CEILING.md` (one page of what the panel-R36 instrument generation excludes at what power, with `check_ceiling.py` enforcing a ledger row behind every claim; X1 corrected 14 register-scope tags, 3 undisclosed post-data nulls, 4 power-scope claims and 7 omissions and hardened the checker); T1 standing nulls (degenerate flag, key-matched null, `free` L=120 bar 17.43 -> 15.30; NO-ERROR-FOUND); C1 sense-similarity readings of "meaning" (WordNet hypernym depth and lexicographer file, 14,112 decodes, best 5.351 vs bar 7.59; the 18 NEVER F5 cells move to PARTIAL); I1 page-matched V2 null: see `analysis/round39/I1-v2-page-null/RESULTS.md`. Sandbox lanes S1/S2 were NOT run in Round 39 (moved to Round 40; S2 window 2 recovery is still time-critical).** Earlier: **Round 38 filed and X1-audited: S1 exact-lane control independently validated 3/3 and S2 window 1 under panel-R36 (108,611,578 seeds, 0 crossers; panel-R36 coverage 3.809 pp; window 2 launched but UNRECOVERED, not counted); S2 PHP sandbox never-run (zero coverage); C1 semantic road (WordNet first-synset offset and frequency rank, 28,224 decodes, all below bars); C2 never-cells (clauses 6/7, printed-line sums, lagged pointers, 7 O4 cells run, 34 closed as no-operation-stated, N5/N4 at L=240 flagged-for-oracle but inside a matched null); I1 glyph recognizer inconclusive (FPR 0.16, control failed); I2 X4 bespoke null (transferred bars too low; 0 of 120 rows clear). X1 found 12 bounded errors, none flipping a verdict, in `liber-primus/analysis/round38/X1-redteam/RESULTS.md`.** Earlier: **Round 37 filed and X1-audited: composed 2016-clause readings (C1: clue strings as seeds/keys, LP1 numbers as key schedules, the map-road-direction rule; 17,392 decodes, panel-R36, all below bars), prime-line-sum recognizer (no separation; X1 corrected a line-alignment error on page 03), book-code indices (negative on 240 powered cells; word readout inconclusive), geometry (inconclusive: recognizer unpowered), and the Round 10/11/22 English-only readings re-scored under 12 registers (all negative; closest beam row 6.30 vs bar 6.90), 12-register plumbing; X1 found 5 errors (U4 alignment, C1 candidate/line-sum gaps and the 'literal' label, C3 post-data null swap, O4 correction only half-applied) in `liber-primus/analysis/round37/X1-redteam/RESULTS.md`. I1 (free null) and I2 (pf_v4_12 orbit re-screen) were audited last and filed: I1 measured (free licensed at L=240 for 10 registers, L=400/729 for 12; O3 cell = noise), I2 negative (every register screen power >= 0.952, 0 flagged).** Earlier: **Round 36 filed, B1 still sweeping**: a 12-register panel (Greek/Hebrew/Norse added) is now the recorded S2 gate, replacing the unrebuildable Round 19 panel; one S2 window ran on a sandbox (+55 M seeds, 0 crossers); the PHP tier was re-run awake with rows persisted; the recurring near-miss is noise; a clue-coverage audit lists the readings never run under the repaired instrument; X1 red-team found and recorded the errors in [`liber-primus/analysis/round36/X1-redteam/RESULTS.md`](../liber-primus/analysis/round36/X1-redteam/RESULTS.md)). Earlier: Round 34 merged; **Round 35 partially filed** - I1/P1/B2/X1: a skip-tolerant head screen `pf_v4` meets its bar at 10.9x cost; the Round 19 panel was NOT rebuilt because the Welsh corpus is unrecoverable, so S1 was skipped and S2 stays parked at 44.14 %; B1 and I3 were still running). **Round 34** ran the repaired instrument where its holes were: the full bash `$RANDOM` auto-seed orbit (both ABIs) and the PHP `mt_rand` prior-dense tier were screened register-aware and decoded by the register-aware beam under an observed null with nothing flagged; the payload canon is promoted after every re-runnable reader was re-fed; the fixed Py2.7-MT engine is proven on a Linux sandbox (S2 resume now waits only on restoring the Round 19 panel); the Ghostscript band is 9.05–9.14 by what gs writes, not what it ships. The one measured hole left in those orbits is the head screen (≈30–35 % of true-key heads contain a key skip it cannot pass) → [`liber-primus/analysis/round34/SYNTHESIS.md`](../liber-primus/analysis/round34/SYNTHESIS.md). **Round 33** made the beam's *search* register-aware (`beam_v3.py`: vowel-dropped English recovered 0.72 → 1.000 with the correct key, no other register loses > 0.012) and re-decoded every stored survivor of the bash `$RANDOM` and PHP `mt_rand` sweeps through it with nothing flagged; the Round 18 `skip_by_two` doublet prior does not replicate; an outside contributor's transcription correction (issue #12) is landed; p27:93 is settled; the Round 32 C-engine patch could never have compiled and is fixed but still unbuilt → [`liber-primus/analysis/round33/SYNTHESIS.md`](../liber-primus/analysis/round33/SYNTHESIS.md). **Round 32** was an instrument-and-red-team armada: the `skip_by_two` blind spot now has a measured power envelope (recovered 1.00 under the round19 relations; vowel-dropped English still 0.72), the pre-R19 negatives carry a written English-only conditional, R3 is CI-enforced, the null bar is segment-length-aware, the auto-certification seal is still below bar, bash `$RANDOM` and PHP `mt_rand` fired through the repaired instrument with 0 flagged, and the red-team found errors in all seven standing claims it audited (GS bound is 9.04–9.14; Py2.7-MT coverage is `pair`-only; the transcription claim is LP2-typeface-only). → [`liber-primus/analysis/round32/SYNTHESIS.md`](../liber-primus/analysis/round32/SYNTHESIS.md). The OTP-class headline is
unchanged: Rounds 19–35 moved the **instrument** and the **measured status of branches inside
it**, not the verdict.* **Rounds 22–24** read every channel the signed hints point at — the
hidden message inside the *already-solved* plaintext, the numbers-as-direction turtle render,
the koans-as-operations, the art-as-data drop-cap channel, then the printed-line-geometry
acrostic at true page-image line breaks — **all clean, control-validated NEGATIVES**, and
discharged the two instrument conditionals that had hung over every negative since Round 18
(non-English / matched-runic re-adjudication, and a decoder that can represent `skip_by_two`):
**the negatives hold under both corrections**. (Round 21 found the no-oracle seal **provably
leaky** — HIT auto-certification is withheld and survivors are flagged-for-oracle; the
whole-book `n_skips` window is ≥ ~6000 runes.)

**Round 27 produced the first full-space sweep in this project's history.** A bit-exact C port
scored **all 2³² = 4,294,967,296** Py2.7-MT integer seeds exactly once under the `pair`
relation; three claim-bar crossers were all oracle-adjudicated **NOISE-CROSSER**; the lane is
**NULL under the `pair` relation only** — that relation's 2³² space is a complete null (conditional on its seed space,
its transition model and the nine-register adjudicator). The same space under the `exact`/keyskip1 relation (S2) is
only 44.14 % swept and R28-L4 has zero coverage, so "coverage 1.00" is per-relation, not closure of the Py2.7-MT space. **Rounds 29–30 then turned the attack off the ciphertext
and onto the artifact**, which is where the one genuinely new fact of the last stretch came
from: the 2014 master is a **machine-rendered PDF** whose embedded ICC profile is
**byte-identical to Ghostscript 9.06's Artifex `srgb.icc`**, narrowing the rendering toolchain
to **GS ~~9.04–9.14~~ → 9.05–9.14 (render level, R34-S1: 9.04 ships the e409cef1 srgb.icc file, which was R18-L1's evidence, but its jpeg device does not embed it; 9.05 first does; one synthetic page, gcc-15 build, no pin inside 9.05–9.14) [R18-L1: 9.00–9.02 measured non-matching, 9.03 unmeasured]**. The runes are a deterministic vector font with no variant channel, there
is no sub-pixel channel, the three genuinely-random blobs carry no keyed-symmetric plaintext
and no RSA/OpenPGP structure, the onion images survived their first real key-attack (24,078
extractions, 0 hits), and the six contested pp. 49–51 bytes resolved **in favour of the
existing canon** for the six contested cells (three further token-split bytes, idx 45/50/246, were *changed* in
`payload_resolved.bin`; owner chose Option A (promote) on 2026-10-29; the file move and downstream re-feeds are pending under `C-CANON-PAYLOAD-3BYTES`).

**And then it stopped — which this README now says instead of implying otherwise.** Every
sweep here was killed by a host reboot on **2026-09-15** and **none was resumed**: R27/S2 is
parked at **44.14 %** of its 2³² space, R28's 25-cell generator queue **never fired**, and
R28/L3's finished sweep was **never written up**. Not because the branches were judged
worthless — because the work ran out of machine, and the lanes that would actually move the
verdict now need capability this project does not have. Exact coverage, state files and resume
routes: [`liber-primus/handoff/PARKED-SWEEPS.md`](../liber-primus/handoff/PARKED-SWEEPS.md).
What a stronger model should pick up first, each with a testable threshold for when it is good
enough: [`liber-primus/handoff/PARKED.md`](../liber-primus/handoff/PARKED.md) and
[`AGENTS.md` §8](../AGENTS.md).

*What would reopen the case: a new 7A35090F-signed Cicada release, a CicadaSolvers-accepted
reproducible page solve, recovery of the source PDF/PostScript (it would name the `/BaseFont`
typeface and expose the TJ kerning), or the private pad surfacing.*
