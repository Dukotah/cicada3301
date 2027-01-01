# R53-G2 GPU — PREREG (written 2027-01-01, before any full sweep run)

This lane executes **Round 53 (C29) Lane G2** (`Dukotah/cicada3301#83`): re-scoring the **entire** Round 36 `S2` (`keyskip1 'exact'`) coverage window (`state_after`, strict superset of `state_before` and the `1,895,835,690` roadmap figure) on **`panel-R51-14`** (14 registers, adding `EN_LETTER` and `LA_LETTER` to `panel-R36`'s 12 registers), while simultaneously recording `panel-R36` 12-register scores for exact regression continuity.

## Aiming Test (Round 53 doctrine, Q1–Q5)

1. **Q1 — What would a hit look like?**
   A 32-bit `Py2.7 MT19937` seed whose `random29` stream (`ks[i] = int(random() * 29)`) decoded under `keyskip1 'exact'` (`pair=0, max_skip=3, offset=0, sign=-1, beam_w=64, L=120`) scores above the pre-registered `panel-R51-14` family-wise null bar:
   - **Primary bar (`panel-R51-14`, `null14.json`, `L=120, N=1e6`):** `bar14 = 10.6777`.
   - **Legacy continuity bar (`panel-R36` 12-reg, `null14.json`):** `bar12 = 10.4645`.
   - **Legacy `S2` claim bar (for comparison & flagging):** `claim_bar_s2 = 7.6341931878728095`.
   - **Candidate archival bar:** `save_bar = 6.5` (every seed with `pmax14 >= 6.5 || pmax12 >= 6.5` is saved with full `float64` scores and argmax registers, plus overflow counter checking zero silent drops).
   - **Adjudication rule:** No `L=120` screen score is ever certified as a solve in this PR. Any candidate with `pmax14 >= 7.6342` (and certainly `>= 10.6777`) is re-decoded at `L=240` on the reference Python oracle and listed as `flagged-for-oracle`.

2. **Q2 — Why this exact lane & scope?**
   Round 36/42 advanced `VOL-S2-COMPLETE` (`keyskip1 'exact'`) to `1,950,696,430` seeds (`45.4182%` of `2^32`) under the 12-register `panel-R36` (`round36/S1-s2-window/state_after/STATUS.json`). Adding `EN_LETTER` and `LA_LETTER` (`panel-R51-14`) changes the maximum score only if a seed decrypts to one of the two new epistolary/prose registers; re-scoring the full `state_after` window eliminates the `panel-R36 → panel-R51-14` blind spot over the already-swept 45.42% while preserving exact `panel-R36` regression checks (e.g., `325254043` → `7.125634315257355`).

3. **Q3 — Seed space (fixed before full run):**
   Strict union of the 6 Round 36 `state_after` worker intervals (`round36/S1-s2-window/state_after/STATUS.json`), totaling **`1,950,696,430` seeds (`45.4181905%` of `2^32`)**:
   - w0: `[0, 328,686,333)` (`328,686,333` seeds)
   - w1: `[715,827,882, 1,040,747,175)` (`324,919,293` seeds)
   - w2: `[1,431,655,764, 1,755,896,913)` (`324,241,149` seeds)
   - w3: `[2,147,483,646, 2,472,374,267)` (`324,890,621` seeds)
   - w4: `[2,863,311,528, 3,186,858,917)` (`323,547,389` seeds)
   - w5: `[3,579,139,410, 3,903,551,055)` (`324,411,645` seeds)

   Note: `r36_state_before` (`1,895,728,884`) and the roadmap reference (`1,895,835,690`) are both strict subsets of `r36_state_after` (`1,950,696,430`).

4. **Q4 — Canonical inputs, exact checksums & model parity:**
   - `g2_qtab.f64` (`456,976` `float64` quadgrams): SHA-256 `6bcdf75f9e6e1ad95b78a1c7821df48b3fb3896872260c648bfdb9963146ff7c`
   - `g2_lmt14.f32` (`24,389 × 14` `float32` transposed panel): SHA-256 `f81d4134bd1631ffc45773d202e7d5df20f74465bf633bb72b480ccfd6a7a967`
   - Official `panel-r36.npz`: SHA-256 `a0682f0c39978d75c4c9e6f491e3d046a1da5ee29501d3ec951c69ca3a5bbe6c`
   - Official `panel_lm.f32`: SHA-256 `e46d4bb73d16adeb02262361325b2a6ff578ae436b1374a7725a0a240f7e9928`
   - Official `english_quadgrams.txt`: SHA-256 `fb82963d1fc4a64b9fc6121f8ca88139fd5b15083dddc9a59f8b14bdb8fe4062`
   - Official Gutenberg `#5160` (`mabinogion_exact.txt`): SHA-256 `80dc6f0d8efc8398a2d1cc8cdf17237020c881cf4fbd2412dfa37ec8be19a5ed`
   - `panel-R51-14` exact rebuild checks: `12`-block agreement `max|dmu|=7.089e-9`, `max_rel_dsd=1.729e-8`; `EN_LETTER` and `LA_LETTER` vs `out_build14.json`: `max|dmu|=0.000000, max|dsd|=0.000000`.
   - `L=120` interpolation: `mu120 = interp(log(120), log(grid), mu)`, `sd120 = exp(interp(log(120), log(grid), log(sd)))` (`max|dmu|=0.0`, `max|dsd|=6.94e-18` vs `engine.dat`).

5. **Q5 — Pre-sweep validation gates & kill condition:**
   Before starting the full sweep, `run_g2_gpu.py --preset selftest` **must pass on the target GPU (`NVIDIA GeForce RTX 4060`, `sm_89`, NVRTC 13.0)**:
   - `V1` (`S1 pair=1`): `64/64` seeds exact vs `engine.dat` (`|dpmax| <= 1e-12`, `|dbeam| <= 1e-12`, exact plaintext, `ptr_end`, `n_skips`, `nchars`).
   - `V2` (`S1 pair=1`): plant seed `777` exact (`pmax12 = 17.931158509762`).
   - Published anchors: `S2` `325254043` (`7.125634315257355`), `S2` `1288211095` (`7.839010536552472`), `S2` `35563892` (`7.670723299260`), `S1` `2149309687` (`6.825835461843649`).
   - Held-out `S2 exact` plants: `EN_LETTER_heldout` (`1234567891`, `pmax14 = 20.402009`), `LA_LETTER_heldout` (`3000000017`, `pmax14 = 18.983674`).
   - **Natural exact-skip `S2` planted control** (addressing Round 36's Caveat): seed `2027001337` (`EN_LETTER` with 5 natural `exact` skip events / 7 skips, `ptr_end=126`, `pmax14 = 19.811732`, `arg14 = EN_LETTER`, `117/120` true runes recovered).
   - Histogram conservation check (`sum(hist14) == sum(hist12) == count`) enforced on every chunk.
   - Kill condition: zero `L=240`-confirmed crossers at `bar14 = 10.6777` rejects `Py2.7-MT random29 keyskip1 'exact' (offset=0, sign=-1, max_skip=3)` over the `1,950,696,430`-seed `state_after` window on `panel-R51-14`.

## Not Covered (explicitly left open)

- **Remaining `54.5818%` of `2^32`** (`2,344,270,866` seeds outside the 6 `state_after` intervals).
- **Non-zero `offset` (`offset != 0`), `sign = +1`, `max_skip > 3`, and `beam_w > 64`.**
- **Registers outside `panel-R51-14`** (only the 12 `panel-R36` registers plus `EN_LETTER` and `LA_LETTER` are scored).
- **Full `candidates.jsonl` archival below `pmax = 6.5`** (only full `hist14[2600]` / `hist12[2600]` counts are retained below `6.5`; Round 36 already archived `[5.0, 6.5)` on `panel-R36`).
- **PRNGs other than `Py2.7 MT19937 random29`**, and **non-`exact` relations (`pair`, `skip`, `autokey`, etc.)**.
