# L2 COLD-READ — pre-registration (written before any real-text decryption test)

Lane: Round 50, L2, anchor-free. Inputs used: `data/krisyotam_runes.txt` (pages split on `%`; pages 0–54 = 12,956 runes = the unsolved body; pages 55/56 = the solved "An End" / "Parable"), `src/lp/gematria.py`, `SOLVED-PAGES.json`, English text (moby/pride/war) transliterated to runes by my own `english.py`.

## Already looked at before this file (disclosed)
Descriptive stats only (stats1–5.py): unigram chi2, IoC, lag-1..6000 difference/sum distributions, period IoC 1..599, word-length distribution, positional distributions, start/end-aligned kappa at page/section/paragraph/sentence/line starts (raw z only; no null yet). No decryption attempts were run.

## TEST 1 — key reuse ("depth") at structural restart points
Hypothesis: the key restarts at page / section / paragraph / sentence / line starts (as solved-page keys restart per section), so two segments are enciphered in depth.
Statistic: kappa (rune-equality rate) between all pairs of segments aligned at their starts (and at their ends), first 300 runes per pair.
Null: same statistic with segment boundaries replaced by random cut points (same count, same length distribution), 200 replicates.
Bar (fixed now): depth claimed only if real kappa exceeds the 99.5th percentile of the null for that alignment family (Bonferroni over 10 families -> 0.05 overall). English-in-depth predicts kappa*29 ~ 1.76, i.e. far above any null.

## TEST 2 — mechanism of the doublet hole (descriptive/model fit, not a decryption)
Observed: lag-1 equal-rune rate 0.66% vs 3.45% expected, identical within words and across word breaks.
Models simulated with English plaintext (solved-page text + corpus): (a) uniform OTP, (b) OTP + "re-roll if doublet" with leak q, (c) English running key, (d) plaintext autokey lag 1, (e) progressive key k_i = a + b*i, (f) "zero-letter" difference cipher c_i = c_{i-1} + g(p_i,k_i), g(z,k)=0.
Bar: a model is "compatible" only if all of: unigram chi2 within its central 99% band, lag-1 equality rate within its 99% band, within/across-word doublet ratio within its 99% band. Reported, not used to claim a solve.

## TEST 3 — Cicada-style mathematical key streams (positive-controlled)
Family: p = c (op) k(n), k(n) = S(n+s) mod 29, S from a library of ~25 integer sequences (primes, primes-1 = phi(prime) [the "An End" method], phi(n), n, n^2, triangular, Fibonacci, Lucas, digits of pi/e/sqrt2/phi, 3301-digits, prime gaps, sigma(n), prime values of the Gematria in order, squares of primes, Collatz lengths, ...), op in {c-k, k-c, c*k^-1 (k!=0)}, applied to (i) the rune stream and (ii) the lag-1 difference stream d_i = c_i - c_{i-1}; interrupter rule in {none, F-rune passes through without consuming key}; key reset at {global start, every section, every page}; offset s in 0..2999.
Score: mean trigram log-prob (English-in-runes model) over the first <=150 decrypted runes of each segment. English ~ -2.34, uniform random ~ -4.76.
Positive control (must pass before the real run counts): plant 150 runes of solved-page plaintext, encipher with 6 randomly chosen (sequence, op, stream, interrupter, offset) combos incl. F interrupters; the search must return the planted combo as top hit with score above the bar.
Null: identical full search on 3 shuffled copies of each segment; null_max = max over all.
Bar (fixed now): CROSSER iff a real segment's best score >= max(null_max + 0.15, -3.60). Anything below is a NULL result for this family.

If any test crosses its bar: stop, write CROSSER.md, report; no solve is claimed.
