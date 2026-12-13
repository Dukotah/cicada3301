<!-- DRAFT for CHALLENGES.md. Not merged: insert the table row after C18 and the section after the C18 section. -->

## "At a glance" row

| **C21** | Blind re-solve of LP1 *(calibration)* | decoding people, cryptanalysts | days | `challenges/c21_blind_lp1.py` | all 12 LP1 sections recovered from 60-rune windows with no key material (qualifier: ≥ 80 % at 120 runes) | in-house baseline **11–12 / 12 at 120 runes** (qualifier met), **10–11 / 12 at 60 runes**; Vigenère and unknown-offset streams are the gaps |

## Section

## C21 — Blind re-solve of LP1

Every LP2 negative here rests on pipelines that were validated by being **handed the answer**:
`tests/validate.py` gives the Vigenère key (DIVINITY, FIRFUMFERENFE) and brute-forces only shifts, and the
AN-END anchor is handed the φ(prime) stream. Nobody had shown the same tooling can rediscover Cicada's *own* methods
from the ciphertext alone (we searched `LEDGER.json` for blind / LP1 / solved / holdout rows: R45-W1-BOUNDARY-LEAKAGE,
R44-R1-SEVENGRAM and R45-S1-CANON-ERROR-RATE are about spaces, key resets and transcription; none is an end-to-end
re-solve). If a pipeline cannot find LP1 with no key, its LP2 negatives are weaker than we claim. This is the
calibration on real Cicada-made ciphertext.

**Task:** you get the ciphertext of the **12 solved LP1 sections** (plain shift, atbash + shift, Vigenère with a keyword and
F-rune interrupters, and the φ(prime) stream), as unlabelled rune-index lists in an order shuffled from the seed, with
section boundaries given. No titles, no page numbers, no method. Submit a **directory** holding `solve.py` with

```python
def solve(sections: list[list[int]]) -> list[list[int] | None]   # one list of rune indices (0-28) per section, or None
```

```bash
python challenges/c21_blind_lp1.py --self-test                          # oracle 12/12, do-nothing 0, cheats rejected
python challenges/c21_blind_lp1.py challenges/examples/c21_baseline     # the in-house baseline, window 60
python challenges/c21_blind_lp1.py challenges/examples/c21_baseline --window 120
python challenges/c21_blind_lp1.py my_dir --seed <maintainer seed>
```

**Rules, in the checker's own words.**

* **Isolation.** `solve` runs once in a `python -I` child (`challenges/_sandbox.py`) with a **wall-clock budget of 900 s**
  for the whole call, one process. An audit guard denies it any repo file outside its own directory (so no
  `SOLVED-PAGES.json`, no `lp`, no `skipdecode`), the network and subprocesses.
* **No key material.** Before it runs, every file in your directory is scanned. Rejected: the keywords DIVINITY,
  FIRFUMFERENFE or CIRCUMFERENCE in any `.py` file in any case, split, runic or respelled form; any integer or rune
  literal equal to those keys' gematria forms (6 in a row) or to 12 runes of LP1 ciphertext (a lookup table); **any
  file with ≥ 25 exact characters of LP1 plaintext** (A-Z folded, K=C V=U Z=S Q=C); imports outside numpy and the standard
  library list in the checker, or `eval` / `exec` / `getattr` / `__import__`-style escapes.
* **Generic corpora are allowed**, but a wordlist, quadgram table or language model must ship as a file inside your
  directory, so the overlap scan can read it. Keeping LP text out of it is your job. Generic arithmetic keystream
  *families* (primes, totients, polynomials, Fibonacci) are allowed; a constant that exists only because of an LP1 page is not.
* The scan and the guard are not a proof. Every crossing is code-reviewed before credit.

**Windows.** LP2 negatives were certified at L = 120 and 240, so the scored run (`--window 60`, the default) cuts every
section longer than 60 runes to a seeded random window: key phase, keystream start and F positions are unknown, as they would
be for an LP2 page, and the input differs per seed. `--window 120` is the **qualifier tier**; `--window 0` gives whole sections.

**Check:** per section, normalised LCS against the plaintext the published method yields (F interrupters removed) ≥ **0.90**
= recovered. The report gives recovered / total, the same **per method class** (so you can see which of Cicada's methods a
pipeline can and cannot find) and every section's LCS (the partial board).

**Finish line:** at `--window 60` on a sealed seed, **all 12 sections**, then code review. At `--window 0` or ≥ 100, ≥ 80 %
(10 of 12) is the **qualifier**: a pipeline that misses it cannot claim its LP2 negatives were tested by a decoder that
sees Cicada's own methods. The qualifier is not open: the in-house baseline already clears it, so the original "80 % blind"
line is met in-house and the open line is the harder one.

**The baseline (current best).** `challenges/examples/c21_baseline/` is deliberately plain: shift and atbash with a quadgram
gate; a stream stage over generic sequences with greedy F-interrupter decisions; Vigenère by lag-coincidence key length,
column-frequency initial key and quadgram hill-climb with F toggles; a found key tried at every phase on the sections still
unsolved. It runs in 5–25 s and finds a length-13 key blind. Four seeds each:

| window | recovered / 12 | plain shift | atbash + shift | Vigenère + F | φ(prime) stream |
|---|---|---|---|---|---|
| whole sections | 11, 11, 11, 11 | 20/20 | 12/12 | 8/12 | 4/4 |
| 120 (qualifier) | 12, 11, 11, 11 | 20/20 | 12/12 | 9/12 | 4/4 |
| **60 (open)** | 11, 10, 10, 10 | 20/20 | 12/12 | 8/12 | **1/4** |

What this says: on LP1 the generic tools are enough, which is evidence for, not against, our LP2 negatives *for the method
families LP1 uses*. What the baseline misses is informative: Vigenère with interrupters when the key search lands in a local
optimum, and any arithmetic stream whose **start offset is unknown** (it only tries offset 0). Both are conditions an LP2 page
would impose.

**Before you start.** Caveats we want you to know: (1) the stream family list in the baseline was chosen knowing Cicada's lore
("the primes are sacred, the totient function is sacred"), so a stricter blind reading scores it lower on that class; (2) the 12
sections are all classical, so passing says nothing about OTP-class ciphertext; (3) the shuffle alone is weak sealing, and the
seeded windows are what stop a ciphertext fingerprint from carrying over between seeds; (4) the truth (`c21_lp1_truth.json`) is in
the repo, so the plaintext-overlap scan is what keeps it out of submissions, and code review is the backstop. **What a crossing
changes:** it adds a *blind* qualifier to the recovery side of `L7-B-BEAM-ENVELOPE`, and a pipeline that passes the 120-rune tier
is the one future ledger negatives should cite.
