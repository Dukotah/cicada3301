# PREREG: key-family search on LP2 under hybrid constructions (V-DELETE-F, V-SILENT-F)
Written 2026-11-30T09:50:59Z, BEFORE any real or null output of this search exists.

## Instrument
challenges/examples/c11_beam_hidden_f.py: the C11 hidden-step beam extended with
(a) a soft filter (a would-be doublet is skipped w.p. 0.813, kept w.p. 0.187), and
(b) F-interrupters (a printed F may be an unencrypted plaintext F; key does not advance; prior 0.5).
Validated before this search: with known keys it reads An End 0.989, WELCOME 0.973, KOAN (circumference) 0.973;
C11 plants V-DELETE 0.834-0.958, V-SILENT 0.984-1.0; hybrid plants delete+soft+F 0.876-0.937, silent+soft+F 0.968-0.990;
right-key English score >= -5.42 vs wrong-key <= -6.03 in every set.

## Hypothesis
Under V-DELETE-F or V-SILENT-F, one of the tested key families, started at an LP2 section start, decrypts that section into English.

## Search (identical job set to the C11 search, c11-realpage/)
12 numeric streams x offsets 0-60; 256-byte panel (payload_resolved.bin) fwd/rev x 256 offsets; 958 Cicada-authored keys x offset 0;
x {+k, -k} x {plain, Atbash} x 8 section starts (segments 0, 3, 8, 15+9, 23, 27, 33+91, 40) x 2 variants.
Screen: beam 12, hidden depth 2, top-k 3/2, 60-rune prefix; statistic = best beam log-likelihood per printed rune.
Planted controls in the same run: English under delete+soft+F with phi(primes) offset 0; English under silent+soft+F with panel bytes offset 17.

## Null of the max
The identical search on a surrogate LP2 (uniform runes under the soft anti-repeat filter, p = 0.813, seed 3302).
## Decision rule
A real section is a CANDIDATE only if its section-max exceeds the largest null section-max for that variant AND its
full-strength decode (beam 320, depth 3, 150 runes) reads as English to a human. Otherwise: consistent with noise.
Candidates are flagged-for-oracle (HUMAN-ORACLE.md), never self-certified. English-only negative.
