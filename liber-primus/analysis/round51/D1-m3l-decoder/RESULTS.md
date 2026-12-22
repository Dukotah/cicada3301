# R51-D1 M3L-DECODER — RESULTS

_2026-12-21. PREREG.md (sha256 in `prereg.sha256`, 21:02 PST) was written before any output. Addenda A and B were
written before any real-key decode. **No crosser and no readable plaintext. LP2 is not solved.** No CROSSER.md._

## Headline

1. **The M3L prior buys little power.** A segmentation-aware beam that uses all four M3L facts (D1) beats a plain
   letter-wise keyskip beam (B1) by about 0.4–0.5 z at 24–36 runes (about 5 %). At 60 runes the three decoders are level.
   At 120–240 runes D1 is *below* B1 and beam_v3 (B0) in z, because its freedom to choose segmentations widens its own
   null. With the key known, all three detect planted letter-wise M3L English at power 1.0 from 36–60 runes up.
   - The pre-registered rule is met only formally, at L = 24: power at the T = 10⁷ bar is 0.79 for D1 against 0.55
     for B1.
   - That gap mostly comes from noise in the tail fit, not from a better score. D1h and D1 with W = 32 have the same
     median z (8.22 / 8.32 against 8.28) and reach 0.95.
   - Read the rule as **"about equal"**.
2. **beam_v3 already reads letter-wise English.** The standing digraph-trained panel (B0) scores planted letter-wise
   M3L English at median z 13.0 at 60 runes (power 0.98 at a 10⁷-trial bar) and 1.0 from 120 runes up. So standing
   panel-R36/beam_v3 negatives at windows of 60 runes or more are **not** voided by the letter-wise register. At 24–36
   runes they are weaker (power 0.21 / 0.63).
3. **Re-adjudication under D1 found nothing.** 14.67 M trials covered: Cicada numeric streams incl. φ(p) = p−1, primes,
   φ(n), π/e/φ digits and others, each as v and v−1, at 61 structural starts, both signs, identity and atbash, with
   offsets for both a per-section restart and one continuous stream; also LP1 keys and keywords, constant shifts, and
   hashed Cicada phrases. All were read with letter-wise English, and the numeric streams also with letter-wise Latin.
   - Results: **0 crossers** of the pre-fixed bar z = 9.51. The best real trial reached 5.48 (F1, digits_pi), against a
     null maximum of 5.08 over 8.36 M matched null trials.
   - Tail counts on equal trial counts: z ≥ 4 is 37 real against 55 null; z ≥ 3 is 632 against 887. The real data
     look like the null, or slightly below it.
   - Planted controls through the identical pipeline: 12/12 M3L plants and 8/8 coin-filter plants recovered, at
     z 20.4–28.0.
4. **This does not rest on M3L alone** (coordinator / R1 request). Under the coin filter with letter-wise plaintext
   and no word reset, D1's assumptions are false: doublets can fall inside words and skips can fall at word starts.
   D1 still decodes correctly, because the true path stays admissible; it only loses 1–3 % of z.

## Power table (known key, planted held-out letter-wise English; median z, power at the per-decoder T = 10⁷ bar)

| L | D1 (M3L) | D1h (+hazard) | B1 (keyskip, letter LM) | B0 (beam_v3 panel) | D1 coin plants | B1 coin | B0 coin |
|---|---|---|---|---|---|---|---|
| 24 | 8.28 (0.79) | 8.22 (0.95) | 7.80 (0.55) | 7.65 (0.21) | 8.12 (0.80) | 7.90 (0.61) | 7.36 (0.20) |
| 36 | 10.18 (1.00) | 10.20 (1.00) | 9.77 (1.00) | 9.72 (0.63) | 10.07 (1.00) | 9.80 (1.00) | 9.80 (0.70) |
| 60 | 13.22 (1.00) | 13.07 (1.00) | 12.91 (1.00) | 13.03 (0.98) | 12.77 (1.00) | 12.87 (1.00) | 13.00 (1.00) |
| 120 | 18.45 (1.00) | 18.68 (1.00) | 18.79 (1.00) | 19.61 (1.00) | 17.91 (1.00) | 18.68 (1.00) | 19.92 (1.00) |
| 240 | 26.13 (1.00) | 26.08 (1.00) | 29.28 (1.00) | 30.95 (1.00) | 25.29 (0.99) | 29.20 (1.00) | 31.65 (1.00) |

**False-positive rate.**
- Null sizes: 20 000 random-key LP2 windows per L for D1/B1 at L = 24/36 and 8 000 at L = 60/120/240; 1 500 / 800
  for B0.
- Per-decoder bars at T = 10⁷ come from an exponential tail fit to the top 1 %: 6.6–9.7. No null draw reached its
  bar (null maxima 3.4–4.7).
- B0's null has the heaviest tail.

**Decode accuracy.** D1's best-path rune accuracy with the known key is 1.00 in every cell; ≥ 95 % in 100 % of plants.

**Candidate-key-family search.** The φ(primes) stream was planted at an unknown offset in [0, 1500), and all
1 500 offsets × 2 signs were searched. Detection means the true (offset, sign) comes out on top and clears bar(T = 3000).
- D1: 40/40 at L = 24 and 36; 15/15 at L = 60, 120 and 240.
- B1: 39/40 at L = 24; 40/40 and 15/15 elsewhere.

**Latin plants** (register check). Median z for the English-LM D1, the Latin-LM D1la, and B0:

| L | D1 (EN LM) | D1la (Latin LM) | B0 |
|---|---|---|---|
| 60 | 8.86 (0.83) | 12.85 (1.0) | 13.55 (1.0) |
| 240 | 17.0 | 25.6 | 32.3 |

The register matters more than the M3L prior. My letter-wise Latin LM (Caesar plus Newton's Principia) is weaker than
panel-R36's LATIN register. `latin_12472.txt` turned out to be French and was excluded.

## Coverage × power (part 2; L = 240; per-trial power for the true key at the bar ≈ 1.0 for EN, from plants)

| family | trials | best real z | units | real n(z ≥ 4) |
|---|---|---|---|---|
| F1 numeric × EN | 8 360 056 | 5.48 (digits_pi, start 6761) | 34 streams | 37 |
| F1 numeric × Latin | 4 180 028 | 4.78 | 34 | 11 |
| F2 LP1 keys/keywords/shifts (GP and letter-wise) | 325 252 | 4.69 (gp_ALLTHINGSSHOULDBEENCRYPTED) | 173 | 1 |
| F3 hashed phrases (14 096 forms) | 1 804 288 | 5.35 (md5 chain mod) | 8 cells | 19 |
| **total** | **14 669 624** | **5.48** | | **bar 9.51 · null max 5.08 / 8.36 M** |

**F1 grid.**
- 17 `t1lib.numeric_streams`, each as v and v−1, so 34 streams.
- 61 page, section and paragraph starts (`r49lib.lp2_structure`). Its 32 page-turn word joins do not move starts.
- Offsets [0, 256) ∪ [st, 1.08·st + 256): 61 471 offset-start pairs per stream.
- Signs ±1; identity and atbash.

**F3 grid.**
- The R49-T1d phrase set, hashed with md5, sha1, sha256 and sha512.
- Chain expander, reduced by byte % 29 and by (byte·29) >> 8.
- Offset 0 only, at the LP2 start and section starts (8), both signs.

**Display of the best real trial** (digits_pi, z 5.48): `HORD TU UERS YY RER[ᚦ]WEET BPLE …`. This is noise, with
digraph runes the letter-wise model forbids.

The bar is conservative. The exponential tail fit (Addendum B) predicts a median null maximum of 7.48 at 8.36 M
trials, but the observed null maximum is 5.08, so the real tail is closer to Gaussian. **Even an empirical bar of
about 5.1–5.3 would admit only F1 at 5.48.** That is 0.4 above a null maximum taken from an equal-sized sample, at
real < null tail counts: not a signal.

## Three conditionals (what the negative is conditional on)

1. **Key space.**
   - Covered: exactly the F1/F2/F3 grids above.
   - Mechanism: keyskip1 with ≤ 3 consecutive rejections, decode p = c − s·k (s = ±1), L = 240 from structural starts.
   - Search shortcuts: beam W = 8, and aborts at z24 < 1, z48 < 2, z96 < 3. Planted keys sit far above these
     (z24 ≈ 8), so the aborts cost no measured power.
   - Not covered: other offset windows, CTR-mode and nibble hashes, OEIS (that is R50-L4), F-interrupters, keyskip2.
2. **Transition model (M3L conditional, stated explicitly).**
   - D1 assumes M3L: a doublet means a word start, and there is no skip at a word start. R51-R1 finds M3L favoured
     only about 7–9 : 1 over the coin, picker and deletion models with letter-wise spacing.
   - **Measured robustness:** under the coin filter (no word reset; 0.15–1.4 in-word doublets per plant) D1 loses
     1–3 % of z and still recovers 8/8 pipeline plants above the bar.
   - So the negative holds under **M3L and the coin filter**.
   - Not measured here: the picker (m = 36) and the 18.7 % deletion model. Deletion removes ciphertext symbols, which
     no keyskip decoder represents (R48-C11 hidden-step).
3. **Register.**
   - Letter-wise English: 4-gram, Witten-Bell, trained on moby, pride, war and kjv, floored at 1e-4. Letter-wise
     Latin for F1 only.
   - A digraph-transliterated plaintext (M3 rather than M3L) is penalised by the floor. Its power was not measured
     here; beam_v3 covers that register.
   - The Latin LM is weaker than panel-R36 LATIN.
   - F1-la is z-scored against its own Latin calibration but uses the EN-null bar. Its tail counts (z ≥ 4: 11 in
     4.18 M) are consistent with the null rate.

## Not covered
- The picker and deletion leak models.
- Digraph-register power for D1.
- Other non-English registers: OE, DE, CY and others.
- Non-structural starts.
- Offsets outside the F1 windows (e.g. a keystream continued from LP1).
- F-interrupters.
- Hashed phrases beyond chain-mode mod and scale at section starts.
- OEIS under D1 (beam_v3 / L4 already covers it with skip-awareness).
- Windows shorter than 240 in part 2.

## Reopens if
- A decoder/LM materially better at ≤ 36 runes appears. That is the only regime where the register or M3L moved power.
- A new key family with a measured prior appears.
- M3L is refuted in favour of a deletion model, which needs a hidden-step decoder.
- Evidence appears that LP2's plaintext uses digraph runes, or a non-English letter-wise register.

## Files
- **Instrument and studies:** `m3l.py` (instrument), `power.py` (part 1), `coin_power.py` (coin-filter robustness),
  `adj.py` (part 2: calib / pc / null / bar / real), `pipeline.sh`, `real.sh`, `build_results.py`, `smoke.py`.
- **Results:** `PREREG.md`, `prereg.sha256`, `power_24_36.json`/`.log`, `power_60_240.json`/`.log`, `coin_power.json`,
  `calib.json`, `pipeline_pc.json`, `BAR.json`, `results.json`.
- **Per-trial bests:** `trial_best.csv.gz` (family × start × sign × rmap best z and offset/phrase).
- **Logs and row:** `real.log`, `pipeline.log`, `ledger_row.json`.
- **Derived and rebuildable** (should be gitignored): `out/` (48 MB; per-unit json + .npy z arrays) and `lm_*.npy`.
- `power.log` is the first, killed full-size run. Its L = 24/36 results are the ones in `power_24_36.json`.
