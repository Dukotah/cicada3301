# Round 49 — STOP NAMING THE GENERATOR (2026-12-11)

_One-session armada run by Claude (Opus 5.5) at the owner's request: "think of a new way of thinking about this
problem". Lanes: D1, T1 (a-e), W1, W2. Ledger 427 → 434 (`ledger_rows.py`). No solve._

## The reframe

Forty-eight rounds share one loop: **name a key generator → decrypt → ask whether ordered language comes out.** Every
negative covers one generator family at a time, and the instrument that judges "language" reads n-gram ORDER. This
round asks two questions that do not require naming the generator, and one that does not require reading order:

1. **Is any keystream re-used inside LP2?** (D1) A shared key cancels in the difference of two segments,
   whatever produced it: the two-time-pad test, generator-agnostic.
2. **Would the instrument even see a correct key if the plaintext were transposed or re-lettered?** (T1) A
   recognizer that reads only the *letter-frequency shape* of the decode (IoC) is blind to order and to any fixed
   relabelling of the alphabet, so it sees ordered text, transposed text, atbash/shifted text and every natural
   language alike, and it is cheap enough (76,000-150,000 decodes/s on 12 cores) to re-sweep whole families.
3. **What are the printed spaces?** (W1, W2) If they are not plaintext word boundaries in order, every
   word-indexed reading of LP2 is conditional.

## What came back

| lane | question | answer |
|---|---|---|
| **D1** | key reuse between any two of 8 sections / 55 pages | **Negative** under a paired real-data control. New measurement: a plaintext-difference stream carries only 0.012-0.083 nats/rune, so under the key-skip filter (alignment changes every ~15 runes) a two-time pad is close to unrecoverable at page length; detectable from ~700 runes only if the filter does not desync the key. Lesson: uniform random streams are not a valid null for pairwise statistics on real LP2 pages (they produced z 6-15 "hits" that a reversed-page control erases). |
| **T1 instrument** | does the standing pipeline see transposed plaintext? | **Partly blind** (measured): panel z on true transposed plaintext 7-12 at L=120 (mostly below the bar of record), 10-17 at L=240; the 24-rune head screen does not separate it. The IoC recognizer separates correct keys by ~20 sd in all 12 registers, ordered or transposed. |
| **T1a** | 17 numeric streams (incl. AN END's φ(p)) × every offset 0-24,999 × 61 starts × both signs; 72 keywords; with and without F-interrupters | **Negative**, 0 flags; stage-2 best 1.21 vs bar 1.30 (random-key stage-2 best 1.144). ~104 M decodes. |
| **T1d** | 14,096 Cicada phrase forms × 4 hashes × 2 expanders × 3 reductions | **Negative**, 0 flags over full windows (37.9 M decodes). A 76-rune last-page artifact (1.68) sits below its own random null (1.74). |
| **T1e** | PHP 5.x mt_rand(0,28), **full 2^32 seeds** (standing coverage ~1 %) | **In progress** at the time of writing (see `T1-orderfree/php_php_scale_s-1.json`, ledger row `R49-T1-PHP-MTRAND-FULL`); 0 flags so far. |
| **W1** | is LP2's spacing as orderless as any language's prose? | LP2 word-length order MI z = 0.02; 79 of 80 prose windows across 10 registers show order (z ≥ 2.7); Cicada's own solved English ≈ 6.0 at the same length. The composition is English/German-like. The spaces behave like **permuted or decoy** word boundaries. |
| **W2** | are the lengths copied in order from any library text? | **Negative**: 0 runs of ≥ 14 matching lengths in 106 texts / 17.5 M words (chance 0.07); the control finds a solved page's 45 words exactly. |

## What did not run, and why

The session's memory reaper stopped the job chain partway (the laptop has ~7 GB). Per the harness's instruction the
session did not restart it on its own. **Ready to run, code and selftests committed:**
- `T1-orderfree/bash_of.py`: the bash 4.2 $RANDOM orbit (77.6 M seeds × 2 ABIs × 2 signs × keyskip1/2) under the
  order-free recognizer (selftest 12/12 transposed plants, generator byte-identical to round19/G1);
- `T1-orderfree/run_texts.py`: all 97 library texts + LP1 as running keys at **every** offset from every section
  start (the standing keytext lanes covered 4 offsets per text);
- keyskip2 for the numeric and keyword families, the interrupter-variant null;
- PHP sign +1, the canonical twist and the `% 29` reduction.

`bash T1-orderfree/pipeline.sh` runs the queue (~6 h on 12 cores, needs ~1.5 GB free).

## Conditionals that bind every T1 row

All T1 decoders assume the **output-side key-skip** filter. Round 48/M1 showed that V-DELETE and V-SILENT (a
no-repeat picker over 35-37 symbols with silent ones) fit the doublet statistics equally well; those constructions
are not represented here. Decoders follow ≤ 2 consecutive rejections (≤ 4 for PHP), losing ~0.5 % of windows.

## Honest bottom line

LP2 is still unsolved. Nothing this round found is a lead to a plaintext. What it changes:
- the key-reuse question is now asked and answered (negative), with a measured reason why page-level depth could
  hide under key-skip;
- every Cicada-style number stream, keyword and hashed phrase is now covered against transposed and re-lettered
  plaintext and against F-interrupters, at all offsets and starts, not only the ordered-English reading;
- PHP mt_rand moves from ~1 % toward full coverage;
- the printed spaces are shown, across 10 languages, not to behave like in-order word boundaries.

No published advance in cryptanalysis (quantum or otherwise) breaks a one-time pad: if LP2's key is truly random,
it is information-theoretically closed. The only way in is a key that was *derived* from something finite (a seed,
a phrase, a text, a re-used pad), and that is the space this round kept shrinking.
