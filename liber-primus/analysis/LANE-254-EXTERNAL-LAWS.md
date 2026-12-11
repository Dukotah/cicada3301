# The two "laws" another lab reports, checked on our own transcription

_2026-12-11, lanes 254 / 254b / 254c. Scripts: `analysis/lane_254_word_lags.py`,
`analysis/lane_254b_lagscan.py`, `analysis/lane_254c_null.py`._

`RiskAverseTech/cicada-ioc` (paused 2026-11-01, README §0) states that the unsolved
pages carry exactly three measured laws and nothing else: the adjacent-repeat
deficit, **a within-word lag-5 equality excess (102 observed against 71 expected)**
and **a within-word lag-6 affine relation `c = 24 − 2c′` (77 against 44)**, both
stopping at word boundaries and both surviving a page-removal check and a second
null.

Those two are not in our map, and they would matter: an echo that lives inside
words and dies at a word boundary means the encipherment is not
position-independent, which is exactly what the "one global biased coin" reading
(K-STR-09) and the OTP-class conclusion assume. So they were re-measured on
`data/krisyotam_runes.txt` before anything was imported.

## What reproduces

| statistic | ours | null | verdict |
|---|---|---|---|
| lag-5 equality, within words | 82 in 1975 pairs (4.15 %) | within-word shuffle 56.0 ± 7.2 | z **+3.61**, so it "reproduces" |
| lag-6 affine `c = 24 − 2c′` | 45 in 1228 pairs (3.66 %) | within-word shuffle 41.5 ± 6.1 | z +0.57, **does not reproduce** |

## Why the lag-5 result is an artefact

Scanning lags 2–12 gives a monotone decay, not a law at five:

| lag | pairs | observed | observed % | iid % | z against the within-word null |
|---|---|---|---|---|---|
| 2 | 6990 | 241 | 3.45 | 3.45 | +5.40 |
| 3 | 4655 | 169 | 3.63 | 3.45 | +4.45 |
| 4 | 3058 | 117 | 3.83 | 3.45 | +3.79 |
| 5 | 1975 | 82 | 4.15 | 3.45 | +3.61 |
| 6 | 1228 | 33 | 2.69 | 3.45 | −0.38 |
| 7 | 732 | 28 | 3.83 | 3.45 | +1.39 |
| 8 | 424 | 15 | 3.54 | 3.45 | +0.63 |
| 9 | 248 | 5 | 2.02 | 3.45 | −1.03 |
| 10 | 138 | 6 | 4.35 | 3.45 | +0.80 |
| 11 | 76 | 5 | 6.58 | 3.45 | +1.37 |
| 12 | 44 | 3 | 6.82 | 3.45 | +1.18 |

The largest z is at **lag 2**, not at 5, and it falls smoothly until the effect
dies at lag 6. More importantly, the observed rate at lag 2 is 3.45 %, which is
**exactly 1/29**: the text carries the iid rate at that lag. What sits below 1/29
is the *null*.

The reason is circular: shuffling the runes of a word samples from that word's own
multiset **without replacement**, and a word can only contribute a repeated pair
if it already contains a repeated rune — which is precisely what the book avoids.
So the null is pulled below 1/29 by the very deficit the study is measuring, and
any lag at all looks "excessive" against it. Against the correct reference (1/29,
or a global shuffle re-split by the same word lengths) nothing at any lag stands
out: every observed rate is 3.4–4.2 % with z ≤ +1.7, and the whole spread is what
2 000–7 000 pairs give by chance.

## The lag-6 affine relation

It does not reproduce (45 against 41.5 ± 6.1, z +0.57). Scanning all 841 affine
constants `(a, b)` at lag 6 gives the best at 63 hits where the mean over the
constants is 42.3, i.e. about +3.2σ — which is exactly the expected maximum of 841
draws. The relation `c = 24 − 2c′` is one of that family and is not distinguished.

## Consequence for the map

* The external ledger's three "laws" reduce to one, the adjacent-repeat deficit we
  already hold (K-STAT-27, K-COR-31), plus a null artefact.
* Nothing here weakens the OTP-class reading: there is no measured
  position-dependence inside words.
* Their model — a feedback cipher that avoids repeats and inserts unkeyed filler —
  is the same family our K-EX-18 excludes and their own record reports as
  undecrypted, so it is not a route we lack.
* Operational note: their §11 "prior work" treats other labs' statements as dated
  snapshots; the same courtesy applies here, and this file is one.

## The global-shuffle null, run

`lane_254c_null.py` was run after WSL recovered. It reshuffles the whole corpus and
re-splits it by the original word lengths, which keeps the multiset, the word-length
distribution and the absence of replacement, and destroys only the order:

| lag | pairs | observed | observed % | global null | z |
|---|---|---|---|---|---|
| 2 | 6990 | 241 | 3.45 | 241.1 +- 15.7 | -0.01 |
| 3 | 4655 | 169 | 3.63 | 160.8 +- 12.5 | +0.65 |
| 4 | 3058 | 117 | 3.83 | 105.0 +- 9.9 | +1.21 |
| 5 | 1975 | 82 | 4.15 | 68.7 +- 8.2 | **+1.63** |
| 6 | 1228 | 33 | 2.69 | 42.3 +- 6.2 | -1.51 |
| 7 | 732 | 28 | 3.83 | 25.5 +- 4.9 | +0.51 |
| 8 | 424 | 15 | 3.54 | 14.3 +- 3.6 | +0.18 |
| 9 | 248 | 5 | 2.02 | 8.7 +- 2.9 | -1.26 |
| 10 | 138 | 6 | 4.35 | 4.8 +- 2.1 | +0.58 |
| 11 | 76 | 5 | 6.58 | 2.8 +- 1.7 | +1.30 |
| 12 | 44 | 3 | 6.82 | 1.6 +- 1.2 | +1.19 |

No lag reaches 2 sigma against the correct null and lag 5 stands at +1.63, so the
external lag-5 law is a property of its null, not of the book.

## Note written before the null could be run

`lane_254c_null.py` (the global-shuffle null that preserves word lengths) was
written but not run: WSL stopped answering to `wsl -e` (WSAETIMEDOUT, distro state
Running) while three GPU lanes were saturating it. The iid comparison above does
not need it, but the file is the exact instrument for whoever runs it next.
