# R50-L5 RED-TEAM — RESULTS (2026-12-21)

No plaintext lead, so there is no LEAD.md. Every claim below was re-tested from the raw transcription with this lane's own loader
(`l5lib.py`), which is independent of `r49lib`. That loader asserts the same 12,956-rune stream and finds 594 printed lines.
Verdicts are FOUND-ERROR or NO-ERROR-FOUND. "Confirmed" is never used.

## Summary table

| # | claim attacked | test | verdict | numbers |
|---|---|---|---|---|
| 1a | precheck: doublets suppressed across word gaps (0.79 %) as well as inside words (0.63 %) | 4 segmentations (r49; page turn = break; line turn = break; clause `.` not a break); Fisher test; 500 filtered-stream nulls | **NO-ERROR-FOUND** | gap rate 0.78–0.80 %, in-word 0.62–0.63 % in every segmentation. Gap vs chance z = −7.6 to −8.4. In-word vs gap Fisher p = 0.32–0.37 (rates equal). |
| 1b | precheck: "LP2 not over-uniform" | same null at supp 0.8075 plus a marginal-corrected bigram χ² | **NO-ERROR-FOUND** | unigram 26.4 (54.8th pct); off-diagonal bigram 841 (77.8th pct); marginal-corrected bigram 785 (82nd pct); null doublets 88.4 ± 9.0 vs 86 |
| 1c | precheck inference: "so the filter ran on a stream with no space symbol; the printed spaces are a separate layer" | logic check | **FOUND-ERROR (inference)** | Equal suppression across gaps is exactly what the standard Cicada build gives: spaces are carried through, and the filter compares each rune with the *last emitted rune*. The data exclude only a filter whose "previous symbol" register can hold the space. They do not show that the spaces are a separate layer. |
| 2 | "LP2 is OTP-class" (no structure a full-length filtered random key would not make) | 14 test families, family-wise nulls (below) | **NO-ERROR-FOUND** for key structure | No family survives correction. The one real non-uniformity (rune at line start, χ² 81.4, p = 4e-7) is **typesetting**: glyph width predicts it, r = 0.73, split-half ρ = 0.62. See §2. |
| 3 | "the filter is machine-applied, not hand-applied" (lag-2..8 bleed z = +0.65; 4/86 doublets across a line turn) | simulated a hand process (check "the rune I just wrote" on a continuous worksheet, laid out into lines afterwards, miss rate varying by session) | **FOUND-ERROR (inference)** | Power of the two cited statistics against that hand process: **0.033** (bleed) and **0.057** (line-cross), which is the false-positive rate. P4 (Round 17) itself labelled rule application UNDERPOWERED (0.110). The layout was set by glyph width (§2), so the line-scope test can only show that the filter came before layout. |
| 4 | transcription of runes and separators | krisyotam vs relikd vs rtkd_master: runes, word breaks, line breaks, clause marks | **NO-ERROR-FOUND** | 12,956/12,956 runes identical. Word-break positions are identical at all 12,955 gaps in both comparisons (2,895 breaks), and so are line turns. Clause-mark class differs at 26 gaps (relikd's ⁜/⁘ usage) and at 5 gaps (rtkd); none of these changes word segmentation. Caveat: all three share one 2017 root. |
| 5 | shared assumptions | see §5 | 1 minor issue, 1 caution | r49 joins words across page turns that have no separator (32 joins). Line-start runes are biased by glyph width, so any line-position instrument needs a width-aware null. |
| 6 | (coordinator extra) L3: "LP2 printed lengths are Latin-letter counts, not GP rune counts" | 15 registers × 3 counting conventions × 5 segmentations; line-turn merge test; LP1 control | **NO-ERROR-FOUND** | See §6. Letters beat runes in all 10 English registers. The result survives minimal digraphs and 4 of 5 segmentations. The LP1 control goes the right way (runes win). |

## 1. Pre-checks (`t1_precheck.py`, `t1_precheck.json`)

All four segmentations give the same picture (table above). Whether the `/` line marks and the page turns count as word breaks
makes no difference.

The relikd transcription prints an explicit `•` at line ends where a word ends, and it agrees with krisyotam at all 12,955 gaps (T4).
So ignoring `/` and `\n` is correct.

The inference in 1c is over-read. A filter that skips separators when it looks for "the previous rune" (`last_c` is updated only when
a rune is emitted) produces equal in-word and across-gap suppression. The space layer can be the plaintext's own spacing. L3's M3L
still needs its spaces shuffled, but that comes from the length statistics, not from this pre-check.

## 2. OTP-class battery (`t2_battery.py` + `t2_battery_part2.py` → `t2_battery.json`; follow-ups t2b–t2h)

Nulls:
- **G**: filtered random streams (soft anti-repeat filter, supp 0.8075) laid into the real layout.
- **S**: circular shift of the real stream against the layout (300 shifts).

"fw p" is the family-wise empirical p, where each family's max or min statistic is compared with the same statistic on the null streams.

| family | test | real | null / fw p |
|---|---|---|---|
| A | lag k = 2..12,556: coincidence z; χ² of c[i+k]−c[i]; χ² of c[i+k]+c[i]; affine c[i+k] = m·c[i]+t (m = 2..26, k ≤ 1500) | max \|z\| 4.22 @6002; min p 1.4e-4 / 3.8e-5 / 2.5e-5 | fw p **0.27 / 0.97 / 0.37 / 0.67** (30 G-nulls) |
| A' | 106 layout lags (line lengths, page lengths, page-start offsets) | min diff p 0.0083, max \|z\| 2.70 | Bonferroni 0.88 |
| B | periodic column χ², periods 2..2000 | max z 3.63 @ p = 30 | fw p 0.033 on 30 nulls. Rechecked on 300 nulls: z = 2.90, carried by the second half only (1.25 / 2.89), and 15/60/90 equally high. **Noise**. |
| C | rune and lag-1 difference vs col, char-col, line-in-page, page, section, paragraph, word first/last/length/position, parity, i mod 29 (28 tests, S-null) | only **line first/last \| rune z = 5.27** and col \| rune z = 3.31 stand out | see the line-start row below |
| C* | **first rune of a printed line**: χ² 81.4 / 28 df, p = 4.1e-7 (ᛠ 38 vs 20.5, ᛈ 33, ᛞ 32; ᚱ 6, ᛁ 9). Last rune: 26.6, normal | per-rune glyph widths fitted from the 558 full lines (fit sd 3.4 %; widths ᛁ 0.46 … ᛠ 1.72) | corr(width, line-start excess) r = **0.73** (p = 8e-6). Split-half (widths fitted on even lines, tested on odd lines) ρ = **0.62** (p = 3e-4). **Greedy line wrap pushes wide glyphs to line starts. Layout, not key.** The column effect drops to z = 1.9 without col 0, and that remainder is the same width effect. |
| D | 2D: vertical and diagonal neighbours by rune column and by character column (coincidence, diff χ², sum χ²; 200 G-nulls) | 6 cells | all p ≥ 0.10 |
| E | the 86 doublets vs col, line, page, section, word position, rune identity, clustering (gap CV) | min p 0.30; rune identity p = 0.46; CV 0.945 vs 0.980 | none |
| F | Gematria prime sums of words, lines, pages, sections, paragraphs: fraction prime, sum mod 2..13, 29, 31; index sum mod 29 (94 tests, S-null) | min p 0.013 | Bonferroni > 1 |
| G | every page pair × every relative offset × {forward, reversed} × {b = a + t, b = −a + t} | min p 1.8e-7 | fw p **0.90** (10 G-nulls; null minima 3e-9 … 1.8e-7) |
| I | periodogram of the 29 rune indicators plus the prime-value series | max 12.17 | fw p 0.54 (100 nulls) |
| K | lag-1 difference distribution over the 28 non-zero values (all / in word / across gap) | p 0.038 / 0.16 / 0.21 | none after correction |
| t2b | Kasiski repeat counts (3- to 6-grams), longest repeat, most similar page-pair composition (anagram or transposition test) | rep4 129 vs 125.7; longest 6 (p 0.11); min page-pair χ² 7.24 (p_lo 0.04, pages 23/33) | none |
| t2c *(post hoc)* | repeats whose printed word-break pattern is also identical | 5-grams: 5 of 6 (null 0.81, p = 0.0075). The one 6-gram, `ᛞᛄᚢ-ᛒᛖᛁ` at rune 6555 (p27) and runes 12950–55 (the last 6 runes of LP2), has the same segmentation in both places | The statistic was chosen after looking. Breaks are independent of runes (t2d: all 8 G-tests p ≥ 0.05). No depth at lag 6395 (6 coincidences in the preceding 240 vs 8.3 expected, ±4 shifts 6–14). Whole-word repeats (t2e) are null. **Chance.** |

**Lag-scan power (`t2_control.py`).** English plaintext plus a random key, with one key stretch reused at lag 6000. Power against the
family-wise 5 % bar is 0 at 600 runes, 0.05 at 1500, 0.8 at 3000 and 1.0 at 6900. The global scan therefore excludes only
book-scale key reuse. Page-scale reuse is family G's job, and R49-D1 measured that key-skip desync caps the power there.

## 3. Machine vs hand (`t3_handmodel.py`, `t3_handmodel.json`)

The hand model was 300 streams of a person who keeps a continuous ciphertext worksheet, rejects "same as the rune I just wrote",
misses at 10 % or 30 % per session (sessions 300–1500 runes long), and is typeset into the real line layout afterwards.

| statistic | machine | hand | power |
|---|---|---|---|
| lag-2..8 bleed z | 0.20 ± 0.98 | 0.27 ± 0.93 | 0.033 |
| doublets crossing a line turn | 4.8 % ± 2.2 | 4.5 % ± 2.3 | 0.057 |
| per-page doublet-rate dispersion | 1.01 | 1.39 | 0.48 (real 1.09) |

The cited evidence says that the pad's *randomness* has no human recency signature. P4 (Round 17) showed that with power. It does not
say who or what applied the lag-1 rule.

Two pieces of evidence point toward a non-constant applier: the soft 80.75 % rate (a coded `if c == prev` is 100 %) and T7's
non-stationarity. R48-M1 already showed that the "coin" is a fit, not a mechanism. The phrase "machine-applied, not hand-applied"
should read: "pad entropy not human; rule applier undetermined; applied before layout".

## 4. Transcription (`t4_separators.py`, `t4_separators.json`)

These are exact gap-by-gap comparisons on the unsolved stream (rtkd aligned at master rune 2797). Look-alike or rare runes show no
swap signature: the unigram extremes are ᛇ 399 (z −2.3), ᚹ 401 and ᛟ 492 (z +2.2), and the total χ² of 26.4 sits at the 55th
percentile of filtered streams. The independent blind re-read (cicada-ioc §38) already found 0 rune disagreements. It was not checked
here for separators.

## 5. Other shared assumptions

- `r49lib.lp2_structure()` does not break words at `%`. 32 page turns have no separator on either side, so 32 words are joined across them.
  Line turns end mid-word 70 % of the time, so a join is plausible. Any spacing lane should still report both conventions. The effect is
  small: f2 15.5 % → 15.9 %, the precheck is unchanged, and L3's G changes from 101 to 85 vs letters and from 275 to 244 vs runes.
- **Line-start runes carry a glyph-width bias** (§2 C*). Acrostic, line-reset or "key restarts per line" instruments
  (e.g. Round 22's open "printed-line-geometry acrostic") need a width-aware null. A uniform or shuffled null will make false positives
  at line starts.
- Rune order, the GP index mapping, the sign convention and the 55-segment canon (book page 50 = token table) are all pinned by
  `tests/validate.py` and `data/PAGE-NUMBERING.md`. Nothing was found against them.

## 6. Coordinator extra — L3's letter-count claim (`t6_lettercount.py`, `t6b_linespan.py`)

G is the multinomial G-statistic of the LP2 length histogram (1..12+) against each register; lower is a better fit.

| register | letters | runes, full digraph set | runes, TH/NG/ING only |
|---|---|---|---|
| moby / war / pride | **27 / 27 / 66** | 152 / 135 / 119 | 144 / 121 / 122 |
| KJV / Mabinogion / Self-Reliance | **243 / 189 / 67** | 476 / 378 / 225 | 417 / 328 / 219 |
| King in Yellow / Book of the Law | **78 / 301** | 234 / 582 | 216 / 534 |
| Agrippa 1651 / Blavatsky (archaic, occult) | **56 / 115** | 181 / 389 | 179 / 421 |
| Latin 28233 / Latin 218 / German Faust | 919 / 1229 / 259 | 767 / 1072 / 255 | 874 / 1226 / 255 |

- **Digraph handling is not the cause.** With only TH and NG, rune counts still lose by 55–330. THE = ᚦᛖ alone carries the 2-length excess (rune f2 0.22–0.29 vs letters 0.16–0.21; LP2 0.155).
- **Segmentation.** Letters vs runes under each LP2 variant:

  | segmentation | letters | runes |
  |---|---|---|
  | r49 | 101 | 275 |
  | page turn = break | 85 | 244 |
  | clause `.` not a break | 250 | 469 |
  | drop words spanning a line turn | 28 | 104 |
  | every line turn = break | 257 | 265–279 |

  Only the last variant erases the gap. It is refuted by `t6b`: the 388 words that span a line turn have mean length 6.03, against
  5.99 expected under size-biased sampling (p = 0.37, histogram matches). So no word breaks are hidden at line turns.
- **Control.** LP1's printed lengths (694 words, verified rune counts) fit runes (G 10–13) better than letters (30). The instrument
  detects rune counting when it is there.
- LP2's lengths differ strongly from LP1's (G = 181).
- No rune-count register comes close: the best is pride at 119, against letters at 26.5.
- The Cicada koan and 2012/13 texts are too short (752 and 314 words) to use.
- L3's own caveat stands: no convention fits absolutely (letters G ≈ 85–101, p < 0.001; excess of long words).

## Files

All in `liber-primus/analysis/round50/L5-redteam/`:

- loader: `l5lib.py`
- tests: `t1_precheck.py`, `t2_battery.py`, `t2_battery_part2.py`, `t2b_repeats.py`, `t2c_segrepeat.py`, `t2d_breakdep.py`,
  `t2e_wordrepeats.py`, `t2f_linestart.py`, `t2g_col_excl.py`, `t2h_period30.py`, `t2_control.py`, `t3_handmodel.py`,
  `t4_separators.py`, `t6_lettercount.py`, `t6b_linespan.py`
- one `.json` per test, plus `results.json` (built by `build_results.py`) and `ledger_row.json`

Reproduce: `python -X utf8 <script>.py` in this order: `t2_battery.py 30 300`, then `t2_battery_part2.py 30 300`, then the others
(each under 5 minutes, except the battery at about 20 minutes).
