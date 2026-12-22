# Round 51 — build the instruments Round 50 says are missing, then aim them

_Opened 2026-12-21. Coordinator: Claude (Opus 5.5). Same rules as Round 50 (fresh eyes; planted control before any
negative; threshold fixed before real data; crossers go to the oracle; nothing existing deleted)._

## Starting point (Round 50, `analysis/round50/PAPER.md`)

- LP2's printed word lengths are **Latin-letter counts** (R50-L3, replicated, red-teamed).
- **M3L** (plaintext written one letter per rune; anti-repeat filter cleared at every true word start; true lengths
  printed in shuffled order) is the only zero-parameter program of ten that fits every statistic but T7.
- Correction to R50 §7 item 2: under M3L the printed spacing is shuffled, so "1-length printed words are A/I at
  ~318 positions" does **not** hold positionally. Dropped. What M3L does give a decoder: (i) the key-skip filter
  operates only *inside* words, (ii) every surviving doublet is a true word start, (iii) the plaintext word-length
  **multiset** is known exactly (it is the printed one), (iv) plaintext is letter-wise.

## Lanes

| lane | aim | budget class |
|---|---|---|
| **D1 M3L-DECODER** | A decoder that uses (i)-(iv): segmentation-aware beam where a word boundary is a latent state, the filter is strict inside words and reset at boundaries, scored with a letter-wise LM. Measure its power against beam_v3 at short windows; then re-adjudicate the highest-prior key families (Cicada numeric streams incl. φ(p), LP1 keys/keywords, hashed Cicada phrases) at all structural starts. | instrument + bounded high-prior |
| **I1 LETTER-COUNT INSTRUMENTS** | Add letter-wise English and Latin registers to the panel; re-measure the margins of standing panel-R36 negatives against letter-wise plants; rebuild every printed-length instrument (R8 skeleton, R45-W1, length-scheduled key lanes, R47 (b′) arrangement decoder) with letter counts and say which ledger rows change. | instrument / closure audit |
| **T1 T7 + LEAK** | Can M3L produce T7 if the plaintext's local word density varies (LP1-like koans, lists, verse, mixed genres)? Predicts a link between doublet clustering and true short-word stretches. Plus the leak fingerprint: natural leak of filters run in another representation vs M3L's word-count prediction. | mechanism |
| **S1 SIDE-CHANNEL RESUME** | Finish R50-L1's uncovered spaces with the existing `sg.c`/`sh.c`: Perl/glibc/bash/MSVC draw→length, PHP5 beyond 10 M, small seeds [0,2^25), per-section shuffles, Python 3 / numpy shuffles. | completeness |
| **R1 RED-TEAM** | Attack Round 50: M3L's identifiability (does anything else fit as well?), letter-count conclusion vs a non-English letter register, L4's 33 %-scale null, L1's bar of z=10; and audit D1/I1 instruments as they land. | red team |

Compute: 8 cores / 15 GB shared. S1 ≤ 2 cores; other lanes ≤ 1.5 cores average. Lanes write files only.
