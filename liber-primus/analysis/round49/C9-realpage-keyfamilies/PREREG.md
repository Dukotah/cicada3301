# PREREG: Real-LP2 Section-Starts Key-Family Sweep under V-NULL and V-BACK (C9 Constructions)

**Author:** Luxia (陆夏, `zhangkaige1226@gmail.com`, GitHub `eighthball888`)  
**AI collaboration:** Developed with Google Antigravity under the contributor's direction.  
**Pre-registration guarantee:** This document, `c9_screen.c`, and `run_c9_realpage.py` are committed to `eighthball888/cicada3301` (`c9-realpage-keyfamilies` branch) **before running `--mode search` on real LP2 or any surrogate stream**.

---

## 1. Motivation & Hypothesis (Armada Doctrine Q1–Q5)

In PR #35, maintainer Dukotah invited pointing the C9 machinery at the **real LP2 section starts** rather than planted windows alone. Meanwhile, Round 48 / PR #28 (`C11-realpage-keyfamilies`, issue #29) covered `V-DELETE` and `V-SILENT` across 2,202 key jobs × 8 section starts × 11 registers, leaving the two C9 rejection loops — **`V-NULL`** (null insertion + discard, where the repo's reference beam reads `0/40`, newly solved in PR #37 / `R49-C9-VNULL-DECODER`) and **`V-BACK`** (backstep `j -= 1`, where both `skipdecode` and `beam_v3` read `0/40`, noted as an open Round 48/49 gap in `challenges/c9_rejection_loops.py`) — uncovered over this real-page key-family grid.

**Falsifiable hypothesis:** Under `V-NULL` or `V-BACK` (mod 29, `supp = 0.813`), at least one of the 2,202 key jobs below, started at one of LP2's 8 canonical section starts (sign $\pm 1$, Atbash off/on), decrypts that section's first 240 runes into one of the 11 language registers of `panel-R36`.

---

## 2. Exact Coverage & Conditionals (Q3, Q4)

- **Key space (2,202 jobs, identical to `round48/C11-realpage-keyfamilies/rpkf.py`):**
  - 12 numeric streams × offsets `0–60` (no wrap, `L = 800`): `primes`, `phi(p)`, `phi(n)`, `naturals`, `fib`, decimal digits of `pi`, `e`, `sqrt(2)`, `golden`, `prime_gaps`, `squares`, `primes_gem` (`732` jobs).
  - `p49–51` resolved panel (`inputs/panel256.pkl`), forward & reversed × offsets `0–255` (wrapped, `512` jobs).
  - 958 Cicada-authored key streams (`inputs/cicada_keys_raw_f.pkl`) × offset `0` (wrapped, `958` jobs).
  - All values reduced mod 29; both signs `sign in {-1, +1}`; Atbash `0/1`.
- **Cipher windows:** Canonical LP2 (`_common.unsolved_stream()`, 12,956 runes), 8 canonical section starts at unsolved segments `0, 3, 8, 15 (+9), 23, 27, 33 (+91), 40` (stream indices `0, 729, 1874, 3612, 5506, 6527, 8051, 9640`), window length `WIN = 240`. Total `70,464` alignments per stream (`422,784` across REAL + 5 surrogates).
- **Transition models (`c9_screen.c`):**
  - `V-NULL`: exact global 2nd-order Viterbi MAP over the sparse algebraic null-admissibility DAG (`max_run = 4`, zero beam pruning; exact generative log-likelihood per printed rune using `LOG_NULL = ln(supp/28)` and `LOG_SURV = ln(1-supp)`).
  - `V-BACK`: backstep-aware beam (`max_back = 3`; `beam_w = 24` in Stage-1 screen, `beam_w = 256` in Stage-2 confirmation; exact generative transition penalty `LOG_SUPP = ln(supp)` and `LOG_SURV = ln(1-supp)`).
- **Registers (11):** `EN_MODERN, EN_KJV, LATIN, OE, DE, CY, EN_HALFVOWEL, EN_NOVOWEL, GREEK, HEBREW, NORSE` using the repo's exact committed `liber-primus/data/panels/panel-r36.npz` trigram log-probabilities (converted to natural log nats/rune). `LP1_REAL` is excluded as too short for held-out plants.

---

## 3. Positive Controls, Null of the Max & Decision Rule (Q1, Q5)

- **Planted gate (`--mode gate`, run before `--mode search`):** 20 held-out plants per `(variant, register)` drawn from the 30% held-out tail of `testhalves-r36.npz`, encrypted with random keys from the 2,202-job set using `challenges/c9_rejection_loops.py`'s exact `enc_null` / `enc_backstep`. Gate passes when median LCS recovery (first 10 plants) $\ge 0.70$.
- **Null of the max:** The identical `70,464`-alignment × 11-register search on **5 matched soft-0.813 surrogate LP2 streams** (`seeds 7301–7305`, identical generator to `rpkf.py`). Each `(variant, register)` bar is its maximum across all 5 surrogates.
- **Power:** Fraction of the 20 planted controls whose Stage-1 screen score strictly exceeds the surrogate null bar (`floor >= 0.80` for an informative negative).
- **Hit criterion:** Any real alignment beating its register's null bar is a *candidate*; Stage 2 runs on all candidates plus the top-2 real screens per register (plus `challenges/examples/c9_vnull_luxia.py` English word-Bayes confirmation on `EN_MODERN`/`EN_KJV`). A candidate whose Stage-2 score meets or exceeds the planted 5th percentile (2nd lowest of 20) AND reads as language is flagged to `HUMAN-ORACLE.md`, never self-certified.

---

## 4. Not Covered
- Windows other than the 8 canonical section starts (or offsets > 60 for numeric keys / > 0 for Cicada keys).
- Hybrid `F`-interrupter variants, `V-TWOLAYER` (bounded in `R49-C13-TWOLAYER-COLLIDE`), and non-additive ciphers.
- Plaintext registers outside the 11 tested registers of `panel-R36`.
