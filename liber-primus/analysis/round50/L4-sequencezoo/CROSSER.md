# R50-L4 CROSSER report (arithmetic zoo, IoC statistic) — re-checked: ARTIFACT, not a decode

Pre-registered zoo bar (PREREG Addendum B): z_IoC above the zoo-null maximum (6.72). **27 real decodes crossed**
(max 7.23). Per protocol the lane stopped, re-checked, and reports here. **No claim of a solve is made; all 27 fail the
re-check.** The OEIS sweep (part 1) has **no** crosser.

## What crossed (results_zoo.json, recheck_zoo.json)
All 27 are **F-interrupter cells (intr=1)**, 6 distinct decodes (constant key `diff[n]` repeats identically over
offsets 0..9):

| key | start | offset | cell | L | IoC·29 (intr on) | IoC intr-off twin | IoC at L=3400 | F share | LM nats/rune |
|---|---|---|---|---|---|---|---|---|---|
| diff[n] (=1, constant) | 1874 | 0–9 | v,s+1 | 1738 | 1.066 | 1.000 | 1.056 | 7.3 % | −4.31 |
| diff[n] (=1, constant) | 9640 | 0–9 | v,s+1 | 3316 | 1.049 | 0.999 | (section end) | 6.6 % | −4.30 |
| p_n (= p_n−1 with v−1) | 1207 | 2,4,5 | v−1,s+1 | 667 | 1.098–1.103 | 0.996–1.065 | 1.023–1.024 | 7.2–7.6 % | −4.13 |
| sigma(p_n−1) | 9172 | 5 | v−1,s+1 | 468 | 1.122 | 0.981 | 1.017 | 3.8 % | −4.06 |

Every planted language decode in this lane scored IoC·29 1.6–2.2 and −2.2…−2.6 nats/rune (zoo_power.json, 18/18
plants recovered at section length).

## Why it is an artifact
1. **Interrupter-branch inflation.** With intr=1 the beam may read any cipher F as a plaintext F. For a constant or
   near-constant key (diff[n] = 1, sign +1) the alternative reading of a cipher F is EA (index 28), which the LM never
   prefers, and cipher U decodes to F too, so decoded F share ≈ 2 × 3.4 % ≈ 7 %; IoC rises from F alone. The
   uniform-random-key zoo null cannot reproduce that (its alternative readings are random), which is why a
   structured key beats it. The F-excluded IoC is 1.02–1.07, and the intr-off twin is ≈1.00 in 5 of 6.
2. **Does not grow with length.** At 3,400 runes the IoC falls to 1.016–1.056; a correct key holds ≈1.7.
3. **LM says random.** −4.06…−4.31 nats/rune vs −4.2 to −4.3 for random decodes and ≈ −2.4 for language.
4. Re-decoding with 200 random keys at the same start/cell/length (recheck2.json) gives a max of 1.03–1.07; the
   crossers lie 0.03–0.07 above, all within the F-share effect.

## Lesson (instrument)
Order-free IoC with a free interrupter branch is **not** a valid statistic against a uniform-random-key null when the
candidate keys are structured: the null has to be key-structure-matched (e.g., value-relabelled keys) or the IoC must
exclude F. The OEIS part used LM z, which does not have this failure (its real/null tails match: 4,341 vs 4,272 at z ≥ 5).

## Reproduce
`wsl -d Ubuntu -- bash -lc 'cd .../round50/L4-sequencezoo && python3 prep.py && gcc -O3 -march=native -shared -fPIC -o bin/zoo2.so zoo.c -lm && python3 run_zoo.py real && python3 run_zoo.py null && python3 analyze.py zoo && python3 recheck_zoo.py && python3 recheck2.py'`
(prep.py runs under Windows python with the repo's corpora loader; it writes data/ for the WSL steps.)
