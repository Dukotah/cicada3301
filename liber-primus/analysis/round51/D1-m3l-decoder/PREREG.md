# R51-D1 M3L-DECODER — pre-registration

_Written 2026-12-21, before the power study output and before any real-key-family decode of LP2.
Lane writes only in `analysis/round51/D1-m3l-decoder/`. No git commit. Crossers -> CROSSER.md + oracle, never a solve claim._

## Model assumed (R50-L3 M3L)
Plaintext one Latin letter per rune; c = p + s·k (mod 29), full-length keystream; output-side key-skip anti-repeat
filter (candidate cipher == previous cipher -> reject, advance key) that is cleared at every true word start; printed
spaces = true letter-count lengths, shuffled. Decoder may assume: skips only inside words; every LP2 doublet is a true
word start; word-length multiset = printed multiset; letter-wise plaintext.

**Letter -> rune map (one rune per letter):** F U/V O R C/K/Q G W H N I J P X S/Z T B E M L D A Y -> the 22 single-letter
GP runes (ᚠ ᚢ ᚩ ᚱ ᚳ ᚷ ᚹ ᚻ ᚾ ᛁ ᛄ ᛈ ᛉ ᛋ ᛏ ᛒ ᛖ ᛗ ᛚ ᛞ ᚪ ᚣ). Justification: `gematria.py` gives ᚢ = U/V, ᚳ = C/K, ᛋ = S/Z;
Q has no rune and "one letter per rune" (letter count == rune count, which is what makes the printed lengths sum to
the rune count) forbids Cicada's Q -> CW, so Q -> ᚳ (its K sound; Q is rare and always followed by U). Consequence: the
seven digraph runes (ᚦ ᛇ ᛝ ᛟ ᚫ ᛡ ᛠ) never occur in M3L plaintext. The LM is floored at log 1e-4 per symbol so a
plaintext that does use a few digraph runes is penalised, not annihilated (register conditional, below).

## Instrument (`m3l.py`)
- Letter-wise Witten-Bell 4-gram over 30 symbols (29 runes + SPACE), trained on the first 80 % of moby, pride, war, kjv
  (letter-wise). Plants come from the last 20 % (held out). Latin register: same from analysis/latin/*.txt.
- D1 decoder: beam (W = 8 primary) over (key pointer, 3-symbol LM context incl. SPACE, word length). Before each
  rune the latent choice is boundary (SPACE scored, filter cleared, no skip) or in-word (skip m = 0..3 keys iff
  self-consistent). Doublet => forced boundary. Optional hazard prior from the printed length multiset (lam_h).
- B1 baseline: same beam, no boundaries, skip allowed anywhere (beam_v3's keyskip relation), letter-wise LM without
  spaces. Isolates the M3L prior from the register change.
- B0 standing: `round33/I1-register-aware-beam/beam_v3.py` panel_max, keyskip1, panel-r36 (12 registers,
  digraph-transliterated), score = max-register panel z of the decode.
- Score: best-path log-prob, z-calibrated per window length L against random keys on LP2 windows.

## Part 1 — power study (planted M3L, known key)
Windows L = 60/120/240 starting at a plant word start. 150 English plants per L (+ 60 Latin plants per L), uniform
random key, s = -1. Null: random keys on LP2 windows at random positions (20 000 per L for D1/B1; >= 1 500 for B0).
Report: per-trial FPR at the bar, power at per-trial alpha 1e-3 (empirical) and at the family bar for T = 1e7 trials
(exponential-tail extrapolation, below). Candidate-key-family check: plant with the phi_primes stream at a random
offset in [0,1500), search all 1500 offsets x 2 signs; detection = top trial is the true one and clears bar(T=3000).
**Decision rule (fixed now):** "the M3L prior buys power" iff D1's power at bar(T=1e7) exceeds max(B0, B1) by >= 0.10
at some L where that max < 0.95, OR D1's median planted z-margin over the bar exceeds max(B0,B1)'s by >= 10 % at all
three L. Configuration for part 2 (W, lam_h, abort point) is chosen from the power study only (plants + null),
before any real-family decode, and written as an addendum.

## Part 2 — re-adjudication of high-prior key families on LP2
Starts: page ∪ section ∪ paragraph starts from `round49/r49lib.lp2_structure()` (the 32 page-turn joins affect only
word ids, not starts), restricted to starts with >= 240 runes left. Primary window L = 240. Signs ±1. rmap identity
and atbash (LP1 used atbash pages).
- F1 numeric: the 17 `t1lib.numeric_streams` (incl. phi_primes = p-1 = φ(p), primes, phi_n, …) × {v, v-1}; offsets
  [0,256) ∪ [st, ceil(1.08·st)+256) (per-section restart, or one continuous stream from LP2's start; M3L pointer drift
  is ~1.03·st).
- F2 LP1 keys/keywords: the R49-T1 word list (DIVINITY, FIRFUMFERENFE, …) as GP keys (validated eng_to_idx) and as
  letter-wise keys, all phases; constant shifts 0..28 (LP1's shift pages).
- F3 hashed Cicada phrases (R49-T1d phrase set, 14 096 forms): md5/sha1/sha256/sha512 × chain × {byte%29,
  (byte·29)>>8}; offset 0; starts = LP2 start + section starts; signs ±; identity.
- Register: English letter-wise for all; Latin letter-wise additionally for F1 identity.

**Bar (procedure fixed now, numbers computed from the null before real data is read):** a matched random-key null
runs the identical F1 grid (same starts/offsets/signs/rmaps, iid uniform keys). From the null per-trial z (D1, L = 240),
fit an exponential tail to the top 1 %: P(z > t) = 0.01·exp(-(t - t99)/β). Family-wise bar at alpha 0.05 over the
total real trial count T: bar = t99 + β·ln(0.01·T/0.05). The empirical null maximum is reported alongside. A real
trial crossing the bar => STOP, re-decode at L = 480 and 960 from the same start/offset, write CROSSER.md, report.
Per-trial best scores are persisted (per family × start × sign × rmap: best z and its offset; full z arrays as .npy).

## Aiming Test
- **Q1 hit / recognised?** A keystream from a named family decoding LP2 into letter-wise English under M3L. Planted
  exactly in that shape (letter-wise words, word-reset key-skip, family key at an offset) in part 1; power measured.
- **Q2 prior fact.** R50-L3 (`round50/L3-authorprogram/RESULTS.md`): M3L is the only zero-parameter program fitting all
  statistics but T7; printed lengths are letter counts (5/5). The key families are Cicada's own: AN END used φ(primes)
  (`SOLVED-PAGES.json`), LP1 Vigenère keywords DIVINITY / FIRFUMFERENFE, atbash/shift pages.
- **Q3 coverage x power** reported per family (trials, power at the bar from part 1).
- **Q4 null** matched random-key null on the identical grid; exponential-tail bar.
- **Q5 what a negative means** a negative closes these families only under M3L × letter-wise EN/Latin × keyskip1 with
  m <= 3 × the listed offsets/starts; stated in RESULTS "not covered".

## Addendum A — 2026-12-21, before any real-family decode (power study at L = 24/36 read; LP2 real-key data not read)
- Part-2 configuration chosen from plants + null only: **D1, W = 8, lam_h = 0, mmax = 3, L = 240**. W = 32 and the
  hazard prior change planted median z by <= 0.05 (L = 24: 8.28 / 8.32 / 8.22), so the cheapest is used.
- Speed: decodes abort at checkpoints z24 < 1.0, z48 < 2.0, z96 < 3.0 (z against the random-key null at that length;
  `calib.json`). Planted true keys sit at z24 ~ 8.3 (10th pct 7.6) and z36 ~ 10.2, so the checkpoints cost no measured
  power. An aborted trial's statistic is -99; null and real are computed identically.
- Because the checkpoints abort > 98 % of null trials, the exponential tail is fit to the **top 0.1 %** of all null
  trials (not 1 %): bar = t_q + β·ln(q·T/0.05), q = 0.001. Null = 34 iid uniform streams on the identical F1-en grid
  (= the F1-en trial count, 8.36 M). Total real trial count T = F1-en 8.36 M + F1-la 4.18 M + F2 0.33 M + F3 1.80 M
  = 14.67 M (`adj.py counts`). The Latin register (F1-la) is z-scored against its own random-key calibration; the
  bar from the EN null is applied to it too (stated as a limitation; the Latin null tail is checked descriptively).
- The power study at L = 60/120/240 was rerun at reduced size (null 8 000, B0 null 800, family plants 15) for CPU.

## Addendum B — 2026-12-21, after the null, before any real-family decode
The checkpoints left only 6 630 of 8.36 M null trials alive (0.079 % < 0.1 %), so the top-0.1 % tail is undefined.
The tail is fit to the top half of the survivors instead (k = 3 315 trials, q = k / 8.36 M ≈ 4.0e-4), same formula.
No real-key decode has been run.
