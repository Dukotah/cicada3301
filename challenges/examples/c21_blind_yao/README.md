# C21 Blind 60-Rune Classical Cipher Solver (`challenges/examples/c21_blind_yao`)

Author: Jason Yao (2026-12-15)

## Overview

A self-contained, zero-key-material blind cryptanalysis pipeline for 29-rune Gematria Primus ciphertext windows (`solve(sections)`), operating strictly under `python -I` single-process sandbox isolation (`numpy` + Python standard library only).

### Files in This Submission Directory
- `solve.py` — Periodic Vigenere + F-interrupter blind solver (exact treewidth-2 cycle dynamic programming, 1D-delta 1/2/3-column GP-rune 4-gram coordinate ascent, anchor-hashed dictionary word-snap basin hopping, Minimum Description Length period selection, and arbitrary-phase cross-section key reuse) and top-level `solve(sections)` driver.
- `lm.py` — Loader and scorer for the public-domain GP-rune interpolated 4-gram + Viterbi word-segmentation language model, affine shift/Atbash stage, and unknown-offset arithmetic keystream forward-Viterbi + beam F-interrupter stage.
- `gp_ngrams.txt` — Plain-ASCII GP-rune 1-gram, 2-gram, 3-gram, and 4-gram counts sorted monotonically by descending count.
- `gp_words.txt` — Top 25,000 plain-ASCII GP-rune English word forms sorted monotonically by descending count.

### Language Model Provenance & Hygiene
Built strictly from 23 public-domain Project Gutenberg classics (King James Bible selections, Melville, Plato, Shakespeare, Homer, Poe, Bunyan, Bacon, Gibbon, Aristotle, Mill, Shelley, Stoker, Cervantes, Grimm, Thucydides) with zero Cicada texts, zero Liber Primus material, and zero Emerson texts. Latin text is folded to the 22-letter Gematria Primus inventory (`V -> U`, `K/Q -> C`, `Z -> S`) and tokenized with a 2:1 mixture of greedy digraph parsing (`TH, EO, NG, OE, AE, IA, EA`) and phonetic GP aliases (`ING -> NG`, `IO -> IA`).

### Method Stages
1. **Affine Shift / Atbash (`lm.stage_shift`)**: Evaluates all 58 `(atbash, shift)` candidates and accepts only when both absolute joint LM score and margin over the runner-up shift clear strict separation thresholds.
2. **Unknown-Offset Arithmetic Keystreams + F-DP (`lm.stage_stream`)**: Scans generic number-theoretic sequences (`prime`, `prime - 1`, `prime + 1`, `totient`, `n`, `n^2`, `triangular`, `fib`, `2^n`) across unknown start offsets `0..5000`, both signs, and optional Atbash using a vectorized forward Viterbi DP over unencrypted `F` (`0`) skip/advance transitions, followed by exact 4-gram + word-LM beam refinement.
3. **Blind Periodic Vigenere + F-Interrupters (`solve.stage_vigenere`)**:
   - Retains unencrypted `F` (`0`) runes in place during language-model evaluation so English words containing `F` score intact, stripping null-mask positions only when emitting the final C21 output sequence.
   - Screens candidate interrupter masks and extracts diverse multi-root initial keys via exact `O(L * 29^3)` cycle dynamic programming over GP-rune bigrams across periods `L in 2..16`.
   - Refines keys via vectorized 1D-delta 1/2/3-column climbs and partial-word dictionary snap proposals under the joint `0.50 * rune_4gram + 0.50 * word_segmentation` objective, penalized by `0.50 * (L * ln 29 / N)` for MDL period selection.
   - Cross-tests discovered Vigenere keys across all cyclic phases with exact F-interrupter beam search on remaining non-shift sections under zero-key-overfit MDL comparison.
