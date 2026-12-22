# R50-L3 AUTHOR-PROGRAM — PREREG

_Written 2026-12-21 before any confirmatory real-data run. Exploratory work done before this file and labelled as such:
`explore.py` / `explore.log` (LP2 joint statistics; word-length histograms of moby/pride/war/kjv under two
transliterations; LP1 solved-cipher doublet counts). Those four corpora are therefore NOT used for the confirmatory
length test below._

## Aiming Test
1. **Instrument/closure audited:** the "coin" leak model and the printed-space layer. M1 (R48) proved the admitted leak
   models are one law on the ciphertext, so they can only be separated through *covariates* (printed words, lines,
   pages, sections) and *gap order* (T7). This lane asks which simple 2013 program produces all oddities jointly.
2. **Finite object:** a short list of generative programs (below), each simulated from real English plaintext with a
   uniform key; LP2's 12,956 runes / 2,896 printed words / 86 doublets.
3. **Positive control:** (i) every simulator is checked against a literal reference encoder (`encode_literal`) on
   planted text (doublet law equality); (ii) for any decoder claim, a planted key under the mechanism must be read.
4. **Power:** reported per statistic as the simulated 1–99 % band; a mechanism is "rejected" by a statistic only if
   LP2 lies outside its central 99 % (two-sided 0.5 % tails), 400 replicates.
5. **What changes if positive:** a surviving mechanism names the decoder and the plaintext convention.

## Mechanisms (all: uniform key, key-skip no-repeat filter on the rune stream)
- M0 COIN-TRUE: coin (s = 0.8075), printed spaces = true word boundaries.
- M1 COIN-SHUF: coin, printed lengths = the true lengths in shuffled order.
- M2 WR-TRUE: filter state (`last`) cleared at every true plaintext word boundary (per-word encryption call, or a
  space symbol passing through the filter), strict inside words; printed = true boundaries.
- M3 WR-SHUF: as M2, printed lengths = true lengths shuffled. M3L: same with letter-wise (no-digraph) transliteration.
- M4 PUNCT-RESET: state cleared only after punctuation.
- M5 Z4 picker m = 36 (silent symbols at random), printed = shuffled true lengths.
- M6 SESSION-WR: LP2's 8 `$` sections; each section independently strict (0 leak) w.p. q or WR otherwise; q fixed
  by matching the mean D to 86 (one fitted parameter, reported as such).
- M7 DELETION (F2) and M8 LINE-RESET (state cleared at each of LP2's 593 printed lines) as references.

Statistics (joint vector): D, fraction of doublets across a printed gap, T7, triples, printed-length MI z, f1/f2/f3,
mean printed length, unigram chi², off-diagonal bigram chi². Joint verdict: a mechanism SURVIVES if LP2 is inside the
central 99 % for every statistic it predicts (no multiplicity correction; this can only over-reject).

## Confirmatory predictions (real data; thresholds fixed here)
- **P1 (spacing convention).** Printed LP2 word lengths fit English *letter-count* (no-digraph) lengths better than
  English *rune-count* (Cicada digraph) lengths. Test on held-out texts NOT seen in exploration: data/keys/
  king_in_yellow, mabinogion, self_reliance, book_of_the_law, and LP1 solved plaintext. Statistic: multinomial
  log-likelihood of LP2's length multiset (lengths 1..11, 12+) under each text's distribution (+0.5 smoothing).
  CONFIRMED iff letter-count wins in ≥ 4 of 5 texts.
- **P2 (doublets track words, not runes).** Under WR with locally-preserved word counts, per-page doublet count
  ∝ printed words/29; under coin ∝ runes·p0. Poisson log-likelihood per page (zero free parameters for WR: rate 1/29
  per word start; coin: p0 fitted globally). Reported as ΔlogL; "supports WR" iff ΔlogL ≥ 2, "supports coin" iff ≤ −2.
- **P3 (T7).** LP2's T7 percentile under each surviving mechanism (no new bar; descriptive replication of R45).
- **P4 (rate per boundary).** Under M3, D ~ Poisson(n_words/29). With n_words = 2,896 printed words, two-sided
  Poisson p for D = 86 is reported; M3 is rejected iff p < 0.01.
