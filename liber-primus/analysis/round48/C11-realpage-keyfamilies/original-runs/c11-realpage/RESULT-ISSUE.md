**Hypothesis:** Under C11 construction V-DELETE or V-SILENT, one of the tested key families (below), started at an LP2 section start, decrypts that section into English.

**Preregistration:** `PREREG.md` (written 2026-11-30T03:27Z). **Post-hoc, stated plainly:** the real search was run and its scores seen *before* the prereg. Only the null was registered before its output existed. Registering after seeing the real statistic cannot make a real hit look stronger; it can only test whether the real maxima sit where noise puts them.

**Null and threshold:**
- **Null:** the identical search (same code, jobs and offsets) on a surrogate LP2: uniform runes under LP2's own soft anti-repeat filter (redraw a would-be doublet with p = 0.813, seed 3301). The surrogate doublet rate is 0.645 %, against 0.664 % for LP2. A plain shuffle would add doublets and bias the null low under strict-filter decoders.
- **Statistic:** per-section max of the screen score (best beam log-likelihood per printed rune, 60-rune prefix).
- **Hit:** a real section-max above the largest null section-max that also reads as English at full decode.

**Positive control / power:**
- **Planted into each run:** English under V-DELETE (φ(primes), offset 0) and V-SILENT (panel bytes, offset 17). Both were rank-1 in their run: V-DELETE −3.286, V-SILENT −2.575. At full decode both read as English.
- **Calibration** (10 plants × 30 random wrong keys, 60-rune prefix): V-SILENT weakest correct key z = 5.4. V-DELETE median correct key z ≈ 7.6, but the weakest is z = 0.9, so screen recall for V-DELETE is about 70 %.

**Verdict and coverage:**
- **Result: no hit.** V-DELETE real max −3.838 vs null max −3.644. V-SILENT real max −4.681 vs null max −4.623. Full-decoder stage 2 on the top real candidates was also noise. **Erratum:** a string-replace bug in `stage2.py` (it looked for `PRE=40` after the search had moved to `PRE=60`) meant the stage-2 full decodes ran on **60-rune** prefixes, not the 150 runes the prereg states. No real section exceeded the null max, so stage 2 did not decide the verdict.
- **Covered:** 2,202 key jobs × 8 section starts × {+k, −k} × {plain, Atbash} × 2 variants, 158,544 decodes:
  - 12 numeric streams (primes, φ(p), φ(n), naturals, Fibonacci, π, e, √2, golden ratio, prime gaps, squares, Gematria-prime-of-prime) at offsets 0–60;
  - the 256-byte p49–51 panel (`payload_resolved.bin`, byte-identical) forward and reversed, all 256 offsets;
  - 958 Cicada-authored key streams at offset 0 (PGP-message hex, onions, numbers, coordinates, dates, PGP texts, solved LP plaintext).
- **NOT covered:**
  - **English-only:** 4-gram over GP29 trained on `data/keys/armada19`.
  - **Section starts only:** keys starting mid-section are not tested.
  - **Stream offsets above 60;** Cicada keys at offsets other than 0.
  - **V-TWOLAYER** is not covered.
  - **Deletion + F-interrupter hybrids** are not covered. On An End (φ(primes) + 1 interrupter) the V-DELETE decoder reads "AN END WITHIN THE DEEP" and then loses alignment, because the deletion model cannot represent a key stall on a non-periodic key.
  - **V-DELETE screen recall is about 70 %.**

**Decoder sanity checks** (`challenges/examples/c11_beam_hidden.py`):
- **Zero-deletion plants decoded as V-DELETE:** recovery 0.998 (8 plants), so no phantom deletions when the construction matches.
- **Liber Primus's own solved plaintext as plant text** (official checker, seed 5, 10 plants): V-DELETE 10/10 (rec 0.928), V-SILENT 10/10 (rec 0.989).
- **Real solved ciphertext with its true key under the mismatched V-DELETE model:**
  - 03.jpg WELCOME: 0.853 (naive 0.424)
  - 14.jpg KOAN: 0.840 (naive 0.448)
  - 73.jpg AN END: 0.462, failing at the interrupter.
- **Wider depth-1 hidden search (12/3/1) vs 4/3/2:** mean recovery 0.907 → 0.921, worst plant unchanged, about 5× the run time. Not adopted.

**Page labels:** segment indices. The sections are segment 0, 3, 8, 15 (+9 runes), 23, 27, 33 (+91 runes) and 40. My script labels are pN, where segment = N − 15 (verified: all 55 segments, 12,956 runes, match `canon_segments()` exactly).

**Reproduce:** scripts and logs in [LINK]. `search.py 0 2` and `search.py 1 2` run the real search, `search_null.py` the null, and `stage2.py` the full decodes.

**AI tools used:** Claude (Anthropic, Claude Opus 5.5 via claude.ai).
