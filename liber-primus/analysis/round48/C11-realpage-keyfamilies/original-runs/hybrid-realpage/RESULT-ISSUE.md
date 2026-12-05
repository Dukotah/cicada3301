**Hypothesis:** Under hybrid constructions V-DELETE-F or V-SILENT-F (C11 V-DELETE / V-SILENT plus a soft anti-repeat filter and F-interrupters), one of the tested key families, started at an LP2 section start, decrypts that section into English.

**Preregistration:** `PREREG.md`, written 2026-11-30T09:50:59Z, before any real or null output of this search existed. The instrument and its validation were fixed before then.

**Instrument:** `c11_beam_hidden_f.py`, the C11 hidden-step beam extended with:
- **(a) a soft filter:** a would-be doublet is skipped with p = 0.813 and kept with p = 0.187;
- **(b) F-interrupters:** a printed F may be an unencrypted plaintext F, with the key not advancing (prior 0.5).

**Validation before the search:**
- **The known keyed LP1 pages, with their known keys and the general model (no page-specific settings):**
  - AN END (φ(primes)): 0.989
  - WELCOME (DIVINITY): 0.973
  - KOAN (circumference, FIRFUMFERENFE): 0.973
  - The plain C11 decoder scored 0.462 / 0.853 / 0.840 on the same pages.
- **No regression on C11 plants:** V-DELETE 0.834–0.958, V-SILENT 0.984–1.000.
- **Hybrid plants:** delete + soft + F 0.876–0.937; silent + soft + F 0.968–0.990.
- **Key separation:** right-key English score ≥ −5.42 against wrong-key ≤ −6.03 in every set.

**Null and threshold:**
- **Null:** the identical search on a surrogate LP2: uniform runes under the soft anti-repeat filter (p = 0.813, seed 3302).
- **Hit:** a real section-max above the largest null section-max that also reads as English at full decode (150 runes).

**Positive control / power:** planted in the same run, and rank 1 in both the real and null runs.
- **English under delete + soft + F** (φ(primes), offset 0): screen −3.322; 150-rune decode −3.015, reads "…REALITIES AND…".
- **English under silent + soft + F** (panel bytes, offset 17): screen −2.356; 150-rune decode −1.966, reads "…SOCIETIES THOUGH… CONFESS…".

**Verdict and coverage:**
- **Result: no hit.**
  - V-DELETE-F real max −3.862 vs null max −3.686.
  - V-SILENT-F real max −4.600 vs null max −4.575.
  - Stage-2 150-rune decodes of the top real candidates: best −4.034 / −4.953, gibberish.
- **Covered:** the same 2,202 key jobs as the C11 search (12 numeric streams at offsets 0–60; the 256-byte panel forward and reversed at all offsets; 958 Cicada-authored keys at offset 0) × {+k, −k} × {plain, Atbash} × 8 section starts × 2 variants: 158,544 decodes.
- **NOT covered:**
  - **English-only.**
  - **Section starts only.**
  - **Offsets above 60.**
  - **V-TWOLAYER.**
  - **Interrupters other than F.**
  - **Screen recall** for the deletion family is about 70 %.
  - **Two V-SILENT-F stage-2 candidates returned no decode** (the beam died on short wrapped hex-nibble keys).

**Page labels:** segment indices 0, 3, 8, 15 (+9), 23, 27, 33 (+91), 40 (script label pN = segment N + 15).

**Reproduce:** [LINK]. `search_f.py 0 2` / `1 2` (real), `search_f_null.py` (null), `stage2_f.py`, `validate_f.py` (solved pages), `hybrid_test.py` (plants).

**AI tools used:** Claude (Anthropic, Claude Opus 5.5 via claude.ai).
