# Liber Primus — Elimination Ledger

**Purpose.** A single, complete, reproducible record of *everything that has been
tried* against the unsolved Liber Primus pages (LP2, onion7 `0`–`55`) and *why each
was eliminated* — written so the next researcher (human or agent) can use this repo
as footing instead of re-running dead ends. If you are here to attack LP2, **read
this file first**, then go to the deeper doc each row points to.

> **Trust anchor.** Every negative result below is only meaningful because the rig
> is validated: `python tests/validate.py` reproduces *every known solved page*
> (2012/2013 puzzles + solved LP pages) from the canonical runes. Run it first. If
> it passes, the tooling that produced these eliminations is sound.

---

## The one-paragraph honest verdict

From the **ciphertext alone**, the unsolved runic pages are **OTP-class**: a full-length
keystream whose output was deliberately filtered to avoid writing the same rune twice in a
row (~83% suppression — Campaign XI). "OTP-class" is a precise claim and it is weaker than
"one-time pad": the ciphertext is **indistinguishable between a true external pad
(information-theoretically closed) and a short-seed *derived* keystream (finite keyspace,
brute-forceable)**. The derived-key dictionary lane is **bounded, not untested** — it is now
one of the most-swept families in the repo (R16-KDF 692k configs; R20/21/25/27 Py2.7-MT
pair-decoder over [0,2³²) at coverage 1.00 / power 1.00 **under the `pair` relation only (R27-S1)** — the same
space under the `exact`/keyskip1 relation (R27-S2) ~~is PARKED at 44.14 % (1,895,728,884 / 2³²; R35-P1: resume still blocked, the Welsh corpus behind the engine's panel gate is unrecoverable) with one unresolved
flag (seed 35563892)~~ **[superseded 2026-12-20: swept to 100 % of 2³² by the volunteer lane, its one crosser 1288211095 adjudicated NOISE-CROSSER (`analysis/round27/ORACLE-1288211095.md`); negative under its three conditionals, mixed instrument (44.14 pp Round 19 panel only); `VOL-S2-COMPLETE`]**, and the R28-L4 25-cell generator queue has ZERO coverage; "coverage 1.00" is a per-relation
figure, not closure of the Py2.7-MT space [X1/R32 restatement]; R24/R26 semantic-seed zoo 323/323
incl. 3301 / 0x7A35090F / page hashes / primes / totients; R19-L2 confirmed the standing null
with a DK-PC2 positive control). What remains open is enumerated in R19-L2's `not_covered`
(flat generator tails beyond the prior-dense slices, KDF params outside the grid, un-modelable
registers) plus the `/dev/urandom` branch, which is closed by construction. The transcription
is **not** the blocker (verified three independent ways) [X1/R32 scope: the reader gate passed on the **LP2 typeface only** (G-READ-LP2 180/180); pooled G-READ-ALL FAILED at 95.09 % vs the 99 % bar (LP1 recall 94.60 %, un-diagnosed, 75 of 89 misses in one section); p27:93 (U→B, margin 5) is flagged for human review and UNRESOLVED; the 3-byte payload canon question (C-CANON-PAYLOAD-3BYTES) is open]. If the
keystream is a true external pad, the only path to a solve is **external** — the key itself,
most plausibly via the never-recovered "AN END" deep-web page — because for any chosen
plaintext a valid structureless key exists. If instead it is derived from a short seed, the
keyspace is enumerable and compute *does* apply.

> **⚠️ Superseded 2026-08-17 (Round 12, front D3 — FOUND-ERROR).** This paragraph previously
> ended: *"it is information-theoretically unsolvable **without the external key** … Nobody
> should claim LP2 is 'solvable with more compute / more AI' — the math says otherwise."*
> That promoted **one member** of an indistinguishability class (a true external pad) into a
> property of the whole class. `analysis/round10b/B4-otp-steelman/b4_results.json` (G5) shows
> the ciphertext cannot separate an external pad from a SHA-256 counter-mode keystream derived
> from a short seed — `"separated": false`, max |z| = 1.60 across the 6-statistic battery — and
> a short-seed-derived keystream has a finite, enumerable keyspace. D3's positive control
> planted such a keystream (seed `CICADA3301`) under the repo's own pinned soft anti-repeat
> filter and **recovered it** through the project's own beam decoder (−4.170, 98.9%
> char-recovery, vs −7.349 on a wrong seed), so "no compute recovers it" is demonstrably false
> over that lane. Round 10's `SYNTHESIS.md` already stated the correction ("OTP-*class*, not a
> unique external pad"); it had never reached this headline. The reasoning is kept; the claim is
> narrowed, not withdrawn. See `analysis/round12/D3/RESULTS.md`. The settling test is
> **RECON-A item B-04** (derived-key dictionary), in flight as Round 13.

**What this project can honestly claim:** every attack *we could concretely construct*
has been run and falsified, and the cipher's mechanism is now described to a
parameter — which appears to be *ahead* of the published community state of the art
(which still stops at "autokey/custom"). **What it cannot claim:** a solve, or a name.

> **Update 2026-08 (Rounds 1–8).** This section used to end "…cannot claim that the space
> of all conceivable external keytexts is exhausted." Round 7 closed that — **by exhaustion
> over ~200 texts, now verified robust to both the skip and the rewrite construction** — and
> **Round 8** then measured the pad's **entropy** (2.52×10⁹ seeded-PRNG decodes, 0 hits)
> rather than only observing the absence of key structure. See the Rounds index below.
>
> > **⚠️ Corrected 2026-08-17 (Round 12, fronts D1 and D3).** This update used to read "*Round 7
> > closed that **by mechanism** rather than by exhaustion: any keytext is dead both rigidly
> > (doublet-excluded) and skip-aware (un-anchorable), independent of which text it is.*" Round
> > 10's RECON-B/B-16 showed the mechanism half is unsound under the repo's *own* pinned
> > construction: a soft anti-repeat **rewrite** of the output sets the doublet rate, so the
> > deficit carries no discriminating power over key *type* and "dead rigidly
> > (doublet-excluded)" does no work. Round 12's D1 ran the decisive test
> > (`analysis/round12/D1_redteam/rewrite_gate.py`): under the rewrite mechanism the correct
> > running key still decodes to **−4.45…−4.70 (95–98% rune match)**, versus the **−5.75…−5.88**
> > the real ~200-text sweeps actually produced — so the sweeps *do* cover the rewrite model and
> > no real keytext was hiding at ~−4.5. **The conclusion survives; the argument for it changes**
> > from "by mechanism, independent of text" to "by exhaustion over ~200 texts, verified robust
> > to skip and rewrite." A genuinely new candidate text is therefore a weak lead, not a dead
> > one. Three verified-absent texts (Blake's *Jerusalem* / *Milton* / *The Four Zoas*) were
> > killed at Round 7's Gate #1 on the mechanism argument alone and were never run.

---

## Statistical profile (the thing every attack must explain)

Reproduce: `python analysis/run_stats.py`. Over 12,956 unsolved runes:

- **IoC·N = 1.000** — at the random floor. Perfectly flat, not merely "near random."
- **Doublet rate 0.66%** vs 3.45% random — a ~5× *deficit* (the one real anomaly).
- **Consecutive differences** `c[i]−c[i−1] mod 29` flat-random **except a hole at 0**.
- Shannon entropy ≈ 4.857 bits (max for 29 symbols ≈ 4.858).

Any proposed mechanism must reproduce **both** IoC·N ≈ 1.000 **and** doublet ≈ 0.66%.
Almost everything fails one or the other.

---

## Master elimination table

Grouped by attack family. "Where" = the deeper writeup + the reproduce command.

### A. Key-guessing / running keys
| Attack | Verdict | Why it's ruled out | Where |
|---|---|---|---|
| Every **periodic key**, length 1–40 (Friedman/column-freq, both directions, +Atbash) | ❌ dead | Best score −5.8 = gibberish; validated to recover a known 7-symbol key from synthetic ct | `attack.py vigauto` |
| **Running keys** from the referenced texts (Mabinogion, Self-Reliance, King in Yellow, Book of the Law, Agrippa) + solved-page plaintext | ❌ dead | All offsets, both directions, +Atbash → nothing | `attack.py runningkey` |
| **Cicada-thematic esoterica** as running keys (Mathers/Kabbalah Unveiled, alchemical/Gnostic sources) | ❌ dead | Best −6.049, near-random band | Campaign III `analysis/foundation/` |
| **Expanded thematic corpus** (15 verified texts: Tao Te Ching, Bhagavad Gita, Meditations, Zarathustra, I Ching, Beowulf, Poe/Gold-Bug, Gilgamesh, Dhammapada, Walden, Whitman, Rubáiyát, Gibran, Augustine, Sun Tzu) | ❌ dead | Content-verified; all offsets/signs/Atbash; best −6.048, 0 over threshold | Campaign XII `analysis/CAMPAIGN-XII-FINDINGS.md` |
| **Armada corpus — 82 more never-tested texts** across 10 lanes (Hermetica/alchemy, occult/magick, Kabbalah/Gnostic, world scripture, Norse/runic, English canon, philosophy, math/science, cypherpunk, mysticism/poetry: Corpus Hermeticum, Kybalion, full Crowley Liber set, Enochian Calls, Book of Enoch, Zohar, Koran, Eddas, Paradise Lost, Euclid, Principia, manifestos, Rumi…) | ❌ dead | 13-agent Workflow; verified sources; best −5.809, 0 over threshold, verify phase found nothing | Campaign XIII `analysis/CAMPAIGN-XIII-FINDINGS.md` |
| **Cicada's own PGP prose** as key material | ❌ dead | nothing readable | ARMADA-20 `analysis/ARMADA-20-FINDINGS.md` |
| **Number-theoretic keystreams** (primes, φ, iterated φ, prime gaps, cumsums, page-seeded, all Fibonacci-mod-29 seeds) | ❌ dead | nothing | `attack.py keystream`, `analysis/doublet_probe.py` |
| **PRNG keystreams** (BBS / LCG / Mersenne Twister seeded) | ❌ dead | nothing | ARMADA-20 |
| **Mechanistic reason keytext-hunting was doomed** | ⚠️ ~~insight~~ **superseded** | *Any* natural-English running key injects ~3.3% doublets — which are **absent**. Wrong *mechanism*, not wrong *text*. **This argument is void** — see the note below. | Campaign IV `analysis/structure/` |

> **⚠️ Superseded 2026-08-12/17 (Round 10 RECON-B/B-16, closed by Round 12 D1).** The last row
> above is kept for its reasoning but no longer carries weight. The repo's own pinned
> construction is a **soft anti-repeat rewrite of the output** (p_keep≈0.18, `FINAL-SYNTHESIS.md`),
> which erases exactly the ~3.3% doublets a natural-English running key injects. Under that model
> the deficit is set by the filter, not by the key, so it cannot discriminate key *type* at all.
> What actually closes the keytext family is the **~200-text exhaustion sweep** (best −5.75…−5.88
> against an English band of −4.0…−4.35), and Round 12's `D1_redteam/rewrite_gate.py` verified
> that sweep is robust to *both* constructions: under key-**skip** the correct key recovers at
> −4.27…−4.32 (95–100% match, the positive control) and under value-**rewrite** at −4.45…−4.70
> (95–98% match). Cite this family as *closed by exhaustion, verified robust to skip and rewrite*.

### B. Self-referential / stream ciphers
| Attack | Verdict | Why | Where |
|---|---|---|---|
| **Plaintext & ciphertext autokey** (the community's decade-old leading hypothesis) | ❌ **excluded** | Simulated directly: all 4 autokey variants sit at 3.3–4.2% doublets (random band). Autokey does **not** suppress doublets. | Campaign X `analysis/CAMPAIGN-X-FINDINGS.md` |
| **First-difference / integral** inversion | ❌ dead | Integrating normalizes doublets to ~3.55% but the underlying stream stays flat-random. Deficit IS a differencing artifact; no plaintext. | `analysis/armada/FOLLOWUP-TESTS.md` |
| **Page-on-page key reuse / in-depth** | ❌ dead | No two pages show a shared-keystream difference signal | ARMADA reports |
| **Corpus-wide periodicity / key reuse** (any lag 1–6478, period 41–2000) | ❌ dead | Prior test was per-page/no-skip only; now scanned book-wide: 0 coincidence peaks >5σ, column IoC flat (max 1.087) | Campaign XIV `analysis/campaign14/probes.py` P1–P2 |
| **Generalized-combiner feedback / many-to-few homophonic** | ❌ dead | Beyond additive autokey & bijective substitution: off-diagonal bigram χ² vs filtered null = +0.81σ (flat), no second-order structure | Campaign XIV P4 |
| **Unfiltered one-time pad** | ❌ dead | Plain pads sit at ~3.45% doublets too — the deficit needs **active** suppression | Campaign X |

### C. Different cipher classes
| Attack | Verdict | Why | Where |
|---|---|---|---|
| **Fractionation** (bifid / Polybius) | ❌ dead | Every period gives doublet 3.6–4.6% and IoC·N 1.39–1.55 — can't reach flat 1.00 or the deficit | `analysis/OPEN-AVENUES.md` |
| **Substitution / homophonic** | ❌ dead | Preserves IoC; can't turn flat (1.00) into English (1.78) | `analysis/crypto_rigor.py` |
| **Multiplicative / prime gematria** substitution | ❌ excluded | Mechanistically ruled out, not merely unobserved | Campaign V `analysis/stones/` |
| **Transposition-only** | ❌ dead | Doublet-transparent; falsified by the *suppressed* doublet rate | `analysis/crypto_rigor.py` |
| **Block / permutation / Lehmer decode** (F-delimited) | ❌ dead | F-run lengths have no peak (modal share 0.055) | `analysis/crypto_rigor.py` A |
| **No-repeat / collision-inversion** decodes (delta≠0 family) | ❌ dead | IoC stays flat (≤1.04) | `analysis/crypto_rigor.py` C |
| **Hill 2×2 exhaustive + 3×3, crib-dragging** | ❌ dead | nothing | ARMADA-20 |

### D. Inputs & side channels (is the ciphertext even what we think?)
| Attack | Verdict | Why | Where |
|---|---|---|---|
| **Transcription correctness** (is canon a mis-read?) | ✅ verified correct | 3 independent lineages rune-for-rune identical (13136/13136); trained glyph classifier 99.2% corroborates canon; spot-audited vs authentic images | Campaign V; `analysis/transcription/TRANSCRIPTION-VERDICT.md` |
| **Independent AI-vision re-transcription** | ⚠️ not viable | Vision can't read dense ~250-rune pages (mean alignment 0.145 = noise); template matcher 69.5% < 90% gate | `analysis/vision/AVENUE-1-VISION-VERDICT.md` |
| **Image provenance** | ✅ verified authentic | 56/56 SHA1 match the archived onion7 dump; 400-DPI Artifex renders | `analysis/stego/provenance.json` |
| **Image steganography** (appended/EXIF/LSB/carve/color/OutGuess) | ❌ none | Built real OutGuess 0.4 from source (recovers known payloads) → LP2 pages carry no stego | `analysis/stego/STEGO-VERDICT.md` |

### E. The pp49–51 base-60 payload (the non-runic object)
Pages 49–51 aren't runic prose — they're a table of two-character tokens decoding to a
**2048-bit / 256-byte high-entropy binary payload**. Attacked in its own right:
| Attack | Verdict | Why | Where |
|---|---|---|---|
| Payload = a prime / clean RSA modulus | ❌ no | The big-endian integer is even | Campaign VII `analysis/pp49_51/` |
| Payload = polyalphabetic **key** over the runic pages | ❌ dead | 337,944 decryption configs, clean null | Campaign VII |
| Payload = plaintext text | ❌ no | 40% ASCII-printable, longest printable run 5 bytes | Campaign VII |
| Payload structural leads (4×64 = hash digests? relation to AN END 512-bit hash? XOR with P.S. digits?) | ❌ null | Worked, measured, reproducible — all honest nulls | Campaign IX `analysis/pp49_51/` |
| **Alt-base** readings (59/61/62/64) of the same glyph-digits used as key over the runes | ❌ null | All deep in noise (best −6.06 vs −5.2 threshold) | Campaign XI `analysis/CAMPAIGN-XI-FINDINGS.md` |
| Payload = **container/format** (PGP/gzip/zip/PNG/DER/base64…) | ❌ no | Magic-byte sniff fwd/rev/decpref clean (lone PGP flag = false positive); base64→noise | Campaign XII `analysis/campaign12/payload_forensics.py` |
| Payload = **32-byte-block hash** preimage (SHA-256/SHA3-256/blake2s) | ❌ null | 37-string Cicada dict × 3 algos × 16 blocks → 0 hits (IX did 64-byte only) | Campaign XII |
| Payload = short **repeating-key XOR** | ❌ dead | ks=12 Hamming "dip" falsified — columns at entropy ceiling, ~53% printable = random | Campaign XII |
| Payload = hidden **image / QR** | ❌ null | 2D bit-matrix autocorrelation ≈0.50 at every raster width; no periodic structure | Campaign XII |

### F. Attribution / external OSINT (where a key might physically exist)
| Attack | Verdict | Why | Where |
|---|---|---|---|
| 2017 "Beware false paths" PGP message = hidden key/pad/hash | ❌ no | `7A35090F`/`3301`/CRC are standard PGP mechanics, not cipher material | Campaign VI `analysis/osint/` |
| Any **publicly-published external key** ever existed | ❌ none found | AN END page / onion7 / international communities all dry; every solved page is self-contained | Campaigns V, VI |
| **Named author** attribution (cypherpunk lineage) | ❌ unproven | "Consistent-with, not evidence-of"; zero priority-of-knowledge leaks | Campaign VIII `analysis/attribution/` |
| **"AN END" deep-web page** (hash `36367763…c2a8b4`) recovery | ⚠️ cold | Never confirmed found; likely lost to Tor v2 deprecation (Oct 2021) | `analysis/DEEPWEB-HASH-OSINT.md` |
| **CT-log brute** for the AN END hash (was a documented long-shot) | ❌ non-viable | CT logs hold CA-issued cert domains, not page contents/v2 onions → no relevant candidates exist | Campaign XIII |
| "AN END hash = v2-onion payload" theory (monokro.me 2024) | ❌ debunked | Standard first-80-bit base32 = `gy3hoy5lon4dy6xs` ≠ theory's cherry-picked address | Campaign XIII |
| "AN END hash = ed25519/v3 onion" theory | ❌ debunked | Anachronistic — v3 onions didn't exist until 2017; AN END is 2014 | Campaign XIII |
| **Current solve state** (any page solved / key published since 2017?) | ✅ confirmed none | Independent 2022–26 sources: LP2 still unsolved, no key ever published, no authenticated 3301 activity since Apr-2017 PGP msg; Schoenberger 2023 self-claim fails the PGP gate | Campaign XIII |
| **External-artifact sweep** — pull the un-held onion images/HTML from community mirrors and re-extract | ⚠️ no new key | 2026-07-27 OSINT sweep. Downloaded the mirror set (iBotPeaches `/onions/`, archive.org per-onion, scream314, krisyotam) and re-ran extraction. **T1 onion3 5×5-rune JPG → known 2013 RSA message; T5 4gq25.jpg → known 2016 message** (both already-known payloads reproduced, not new). Broadened 60-key OutGuess sweep = null (default-key keystream artifact). **T2/T3 = unidentified high-entropy blobs, still open (low prior).** | `analysis/OSINT-SWEEP-2026-07-27.md`, `analysis/armada_osint/` |

---

## What each campaign added (index)

| # | Focus | One-line result | File |
|---|---|---|---|
| I–II | Rig + statistical baseline | IoC·N 1.000, doublet deficit found; rig validated on solved pages | `docs/FINDINGS.md`, `analysis/STATS.md` |
| Armada / 20-front | Exhaustive key/keystream assault (36+ agents) | 0 breaks; eliminated the memoryless-keystream family, differencing, page-keying, stego | `analysis/ARMADA-20-FINDINGS.md` |
| III | Transcription integrity + esoteric keys | All public transcriptions trace to one origin (rtkd/iddqd); esoterica keys null | `analysis/foundation/` |
| IV | Structure / mechanism | Doublet deficit = uniform soft no-repeat rule; **mechanistically rules out English running keys** | `analysis/structure/` |
| V | Final stones | Glyph classifier 99.2% → transcription verified; multiplicative gematria excluded; no public key | `analysis/stones/` |
| VI | OSINT key-artifact hunt | 2017 PGP carries no key; reopened pp49–51 as the one unexamined object | `analysis/osint/` |
| VII | pp49–51 payload characterized | 2048-bit high-entropy blob; not prime/RSA/key/text | `analysis/pp49_51/` |
| VIII | Attribution (cypherpunk) | No named author attributable on surviving evidence | `analysis/attribution/` |
| IX | pp49–51 structural leads | 4×64 / AN-END-hash / XOR leads all worked → null | `analysis/pp49_51/` |
| X | **Autokey excluded** | Simulated the community's leading hypothesis and disproved it (positive result) | `analysis/CAMPAIGN-X-FINDINGS.md` |
| XI | Mechanism quantified | No-repeat filter = **soft, ~83% suppression**; alt-base-as-key null | `analysis/CAMPAIGN-XI-FINDINGS.md` |
| XII | Burn-down | Payload: no format/32-byte-preimage/repeating-XOR/image; +15 verified thematic keytexts null (best −6.048) | `analysis/CAMPAIGN-XII-FINDINGS.md` |
| XIII | Armada | +82 never-tested keytexts across 10 lanes null (best −5.809); fresh OSINT confirms still-unsolved-2026, closes CT-log avenue, debunks 2 AN END onion theories; surfaces ~75-page transcription gap | `analysis/CAMPAIGN-XIII-FINDINGS.md` |
| XIV | Fable 5 red-team + probes | Fresh-eyes review caught 4 over-claims → all closed by measurement (corpus-wide periodicity P1–P2, combiner/homophonic P4); word boundaries English-like (P5); continuous stream in book order (P3); ~75-page "gap" = solved pages, no new unsolved material | `analysis/CAMPAIGN-XIV-FINDINGS.md` |
| XV | **Label-free transcription audit** | Clustered glyphs by shape with canon never shown; canon = the natural visual partition (ARI 0.75, homogeneity→0.98). First confirmation independent of the labels; only fragile locus = ᚩ/ᚪ/ᚫ (10.7%, crypto-inert) | `analysis/independent-read/` |
| XVI | Stylometry + attribution power | Cicada's connected prose = 359 words (floor ~500–1000/doc) → un-attributable; closed-set naming gate fails at 359w (62% impostor acceptance); live demo mis-names "Stallman" inside the noise band | `analysis/stylometry/` |
| XVII | **Red-team the assumption stack** | 8 fronts attacked, all sealed: page-56-hash-preimage-of-internal-object, interrupter-masked running key, plaintext-feedback autokey, crib-drag fixed-function autokey, serialization (reversed/boustrophedon), selection/acrostic, 1-bit channel, **Latin plaintext** (language-independent exclusions), **book cipher** (KJV/Mabinogion/Milton word-salad) | `analysis/CAMPAIGN-XVII-FINDINGS.md`, `analysis/red_team.py`, `analysis/latin/`, `analysis/bookcipher/` |
| OSINT-2026-07-27 | **External-artifact sweep** | Pulled the onion images/HTML we never held from community mirrors + re-extracted. No new break: T1 (onion3 5×5-rune) and T5 (4gq25) decode to already-known 2013/2016 messages; 60-key OutGuess sweep null; T2/T3 remain unidentified high-entropy blobs. Confirms the "provable hidden data" onion-image lead resolves to standard payloads. | `analysis/OSINT-SWEEP-2026-07-27.md` |
| XVIII | **Skip-tolerant re-decode (item 2c executed) + coverage armada** | Built + validated a key-skip decoder that tracks the desync the ~83% doublet filter induces (rigid misses the correct key at −7.24/8.5%, beam recovers it at −4.15/100%; FP ceiling −6.82; recall 7/8). Then re-ran **every alignment-sensitive family** under it: referenced texts (best −5.88), full 122-text corpus (best −5.808), armada18+19 literary sweeps (88 more texts, best −5.786/−5.754), **autokey under skip** (community's #1 hypothesis — 45 primers, best −6.627), ~620 Vigenère keywords (−6.021), extended numeric (−5.745), self-referential families (first-diff/integral/self-key/ct-feedback) — **all 0 hits**. Prior keytext nulls now **unconditional**; family-by-family accounting in `armada2/COVERAGE-MATRIX.md`. | `analysis/campaign18_skip/` |
| **Round 16** | **Derived-keystream armada (6 lanes, 2026-08-23)** | 0 hits across all lanes; all positive controls PASS. **KDF (key stretching):** 692,064 decodes, 27 KDF configs × 534 secrets × 3 salts × 16 decode variants, best −6.259 vs bar −5.500 — **first measured negative over key stretching**. **PRNG family (7 uncovered generators):** 52,556 decodes over PHP `mt_rand`, .NET System.Random, ISAAC, BBS, LFSR32, Geffe, best −6.347. **F-01 (LP2-as-key inversion):** 40 configs (5 targets × 4 key variants × 2 signs), best −7.032 — RECON-A `never-run` item F-01 now closed. **A-03 (haplography bound):** K_bound=26 < K_needed=93 for autokey restoral — doublet deficit is structural to this confidence. **zeroFP (3 complete tests):** E-02A/B null at FP ~1e-24/window; H-03 64 XOR trials null. **Scorer:** matched runic quadgram scorer production-ready, controls pass; POC's SD-improvement claim not reproduced. | `analysis/round16/SYNTHESIS.md` |
| **Round 18** | **Aim at the instrument (8 lanes, 2026-08-25/26)** | **Round 18 — AIM AT THE INSTRUMENT (2026-08-25/26).** Eight pre-registered lanes, every one with a positive control; **0 decodes over bar**, and the most consequential round since D3 — because four lanes found the *instruments*, not the search space, to be the limit. **L7 (FOUND-ERROR ×3):** the word "English" appears in no `coverage` field of the ledger, yet the repo's own instrument, handed a **correct key**, recovers 100% of rune indices over Latin/Welsh/vowel-dropped-English plaintext and scores it as noise — worst case **below a wrong key**. Every negative here is an **English-register** negative; B-04, R16-KDF, R16-PRNG, R17-PUBLIC-PAD and B-21 carry restated coverage (originals preserved in `restated_from`). It does **not** void them: the register LP2 uses scores −4.33 at power 1.00. Also: the beam represents exactly **one** rejection-loop implementation (a two-draw sampler reproduces LP2's doublet rate and is missed entirely), and `threshold_for()` was used outside its calibrated domain — **R17's headline −5.679 was the null's own maximum**. **L2:** the filter acts on the **ciphertext** (alternatives excluded at power 1.000), drift is **373.6 ± 19.6** draws, the SAT route is proved dead, and the filter *is* a leak **on the key** — a **language-free** screen at 3.08 sd. **L1:** the images are a two-stage `gs` → ImageMagick pipeline, `gs` bounded to **9.04–9.14**; ranked generator prior. **L5:** the 6 contested payload bytes resolved at 100% calibrated accuracy (none change) — and **3 real errors** found elsewhere in `canon_256.bin`. **L6:** 2.04×10⁹ offsets, Marsaglia CDROM hash-verified and swept for the first time. **L3:** 109 bands / 9,899 glyphs read, uncovering **256 non-runic tokens the analysis tree never held**. **L4:** C-02's *specified* detector has **FPR 0.490** — running it as written would likely have announced a false discovery. **L8:** the PGP verification table the repo never had (54/54 verify, one key) plus **433 ranked seed candidates**. | `analysis/round18/SYNTHESIS.md` |
| **Round 19** | **Repair the instrument (14 lanes, 2026-08-26)** | **Round 19 — BUILD THE NEW MAGNET, THEN FIND IT CAN'T AFFORDABLY SWEEP.** 14 pre-registered lanes; **0 decodes over bar** (no sweep was released). **I1** repaired the decoder (drift-tolerant beam, preset lam=12/max_free=2 recovers 20/20 L7-B failure cells the repo scored 0/20; `keyskip1` bit-identical to the repo beam). **I2** built a nine-register adjudicator (power ≥0.90 in 27/27 cells; Latin 0.33→1.00, Welsh 0.00→1.00) but `EN_NOVOWEL` recovery only 67–81% (a hit there is detection, not readable plaintext). **I3** recalibrated the nulls (`calib19.json`; the −5.5 bar was wrong in 14/14 historical sweeps, usually too strict; **no verdict flips**), and named two open items: a **G-PANEL failure** (needs a direct panel-max null) and the **`n_skips` null curve** as the highest-value single addition. **R1** (red-team) found the round could **not affordably sweep**: the only cheap prefilter is `round17`'s rigid, English-only `dense_scan` — the two defects the new instrument exists to repair — so Round 19 correctly did **not** run Phase 2. **G1–G4** built byte-exact generators (bash `$RANDOM`, Perl 5.14, Python 2.7, TeX LCGs) but all **HELD at the scoring boundary, 0 coverage**. **T1/T2/T3** upheld canon **450/450** from three directions (indels ≤1 at 95%, E[W]=0), found the decode channel fragile but `n_skips` robust (98.4% of margin survives k=450 substitutions). **C1** corrected **3 payload bytes** (idx 45/50/246 → `payload_resolved.bin`, voiding B-05 which re-ran clean). **C3** re-derived the PGP table (228/228 identical to R18), **corrected L1's F6/F7** (56 files / 54 messages / to 2017; toolchain changed twice) and surfaced the **Crypt::RSA** Perl fact. Ledger merged to LEDGER.json (41 new entries, 10 restated). | `analysis/round19/` (per-lane `RESULTS.md`); `LEDGER.json` |
| **Round 20** | **Build the sieve, sweep the enumerable haystack — sieve infeasible (10 lanes, 2026-08-28)** | **Round 20 — THE SIEVE IS INFEASIBLE; THE P-GATE HELD.** Five phases; the load-bearing lane **P1** (a skip-aware, multi-register prefilter) is the whole round's precondition — and it **could not be built**: best simultaneous survival at ≥100× reduction across CY + half-vowel English = **0.667** (Wilson95 upper bound 0.85 < the 0.90 bar) → **INFEASIBLE**. Because Phase S was hard-gated on P1∧P2∧P3, and P1 failed, **no S-lane scored a decode** — the enumerable PRNG sweeps (Python 2.7, bash `$RANDOM`, Perl, TeX, Marsaglia) remain **built-but-unswept, 0 coverage**, exactly as Round 19 left them. **P2** built the `n_skips` null curve (`nskips_null.json`, seed 3301) + wired `SWEEPROW/2`, but the third deliverable fell short. **P3** PASSED all three sub-tasks: the **panel-max direct null** (`panelmax20.json`, correct-key power 1.00 / wrong-key 0.00 on LP1_REAL/LATIN/OE/half-vowel), the **seed prior** (`seedprior20.json`, 433 candidates, rank 1 = 1325734783), and the **drift re-baseline** (OE `pmax` shortfall confirmed 13.543 vs 13.842; fragile-decode-channel bound holds). **R (red-team)** returned **NO-ERROR-FOUND** on the structured-null power-leak attack (structured wrong-key survival 0.000) but **FOUND-ERROR (latent)** on sieve × panel-max interaction: screened-survivor panel-max FP **0.025/decode** vs nominal 1e-8 → a **2.5×10⁶ inflation** any future sieve must correct for. **N1** — **NEGATIVE**: no surviving LP PDF/PostScript with a runic text-layer or embedded font subset in 195 local PDFs or across the four named mirrors; the S-TEX `allrunes` promotion trigger did **not** fire. **N2** — **NO-ERROR-FOUND**: ~20 doublet-site haplographic merges do **not** reopen autokey (refutation hardened). **C (closeout)** propagated the L1-prior corrections to source (F6/F7 counts, looser distro bracket, G2→Crypt::RSA) and filed this round's nav + `PICKUP-HERE.md`. **The standing verdict is unchanged:** LP2 0–54 is OTP-class; what Round 20 moved is the *measured* status of the "cheap seeded 2012-Linux PRNG" branch — the sieve that would make it affordable to sweep is now shown infeasible at the ≥100×/0.90 target, so those families stay bounded-but-unswept, not closed. | `analysis/round20/` (per-lane `RESULTS.md`); `analysis/round20/C/RESULTS.md`; `PICKUP-HERE.md` |
| **Round 21** | **Seal the gate, finish the Py2.7 reducer axis, measure the n_skips crossover (4 lanes, 2026-08-29)** | **Round 21 — THE NO-ORACLE SEAL IS PROVABLY LEAKY; ONE MORE PRNG SLICE IS CLEAN; THE n_skips WINDOW IS ~6000.** Four lanes, standing OTP-class verdict unchanged. **L1 (seal, KILL):** the no-oracle disjoint-fold proxy that Round 20's red-team flagged as leaky *improves* the catch of correct-key vowel-dropped-English hallucinations enormously (single-cut 0.33 → best fold 0.80 genuine-safe / 0.87 ceiling) but **cannot reach the pre-registered 0.90** on its own tuning-45, and on a fresh held-out surrogate the false-reject drifts to **0.167** (over the 0.10 cap). No fold cell is both ≥0.90 catch and ≤0.10 false-reject. **Consequence: Round 21 HIT auto-certification is WITHHELD — any bar-clearing survivor is flagged-for-oracle, never auto-certified.** The seal stays open to a *non-fold* proxy family (longer decrypt head, per-register bar, learned self-consistency). **L3 (Py2.7 reducers + amd64 map, CLEAN NEGATIVE):** 884,000 words screened across `grb5_mod`/`grb5_rej`/`shuffle29` (i386) + `random29` (amd64 2-word init) — the three reducers + the 64-bit ABI map S-G3 never covered — **0 hits; 4/4 positive controls recover at recovery 1.000; best decode pmax 6.248 vs the 7.634 bar** (1.39 below). The 45,975-word prior-dense front is fully covered per config. **BOUNDED, not closed:** >99.99% flat-prior tail per config (~61 core-days total), the full 2⁶⁴ amd64 image, and inherited S-G3 gaps (other decoder relations, non-panel registers, PYTHONHASHSEED/WichmannHill/Py2.6, `/dev/urandom`) all remain. **L2 (instrument, n_skips crossover):** on the exact `keyskip1` relation the `n_skips` statistic crosses from non-separating to separating at **L\*=6000** (bracket (3600,6000], holds at 9000/12956); correct-key overtakes the wrong-key *mean* at L≈1000 but clears the exact 1% right *tail* only at 6000 → **any whole-book / concatenated-page n_skips adjudication needs a window ≥ ~6000 runes before n_skips alone is valid**. The `drift` channel's apparent "separation" is a LEFT-tail artifact (wrong-key skip inflation), not a discriminator; `skip_by_two` (R18 L7-B) is beam-unrepresentable (recovery collapses, crossover None). **L5 (red-team, MIXED):** independently confirms the L1 KILL; and returns **NO-ERROR-FOUND** on (b) no silent re-run of foreclosed lanes, (c) the 2.5×10⁶ sieve × panel-max FP inflation is NOT re-introduced (fold machinery is FP-neutral, Round-21 sweeps unscreened), (d) the row gate is honest (`hitfn20.is_hit` requires clears-null ∧ recovery≥0.90 ∧ held-out≥0.90 — score alone can never be a HIT). The FP-inflation conditional stands exactly as R left it in Round 20, binding on any FUTURE screened sieve only. | `analysis/round21/` (per-lane `RESULTS.md` + `ledger.json`); `LEDGER.json` (R21-L1/L2/L3/L5); `PICKUP-HERE.md` |
| **Round 22** | **Read the four signed-hint channels for the first time (5 lanes, 2026-08-29)** | **Round 22 — THE HINTED CHANNELS ARE READ AT LAST; ALL FOUR CLEAN, CONTROL-VALIDATED NEGATIVES.** After Rounds 16–21 spent almost their whole budget on the letter-stream PRNG/seed branch, Round 22 finally coded and read the channels the *signed hints* point at — none of which had ever been run as data. **A (X2, self-embedded read, NULL):** 3,508 selection functions (every-k / reversed / diagonal folds) over the 5 rig-solved pages' DECRYPTED plaintext (not the ciphertext); Phase-0 planted-acrostic recovery **1.000**; **0 family-wise survivors** (6 per-cell FPs vs 3.5 expected by chance — noise); language-agnostic secondary panel flat. 'Seek within / test the knowledge' as an acrostic-of-the-solution is clean-negative. **B (G1-turtle + G3, CLEAN NULL):** the value/π(p)/φ(p) stream drawn as a turtle path across **72 render combos**; Phase-0 planted square fires 5/6 geometry stats; **0 flagged-for-oracle**; 6 shape-stat p<0.01 candidates all fail Bonferroni (2.3×10⁻⁵) as multiple-comparisons noise; G3 base32/onion/lat-long **POINTER_FOUND=False**. **C (X1/X3/X4, NEGATIVE):** **185 enumerated operations** (decimation ×4-phases, cipher-iterate, 4-way interleave, reversal, running-key, prime-value/index/totient keystreams) under the 9-register panel-max bar; all 4 Phase-0 controls recover 1.000 (X3b/X4 held-out 1.000); **0 survivors** — the recovery gate correctly rejected 4 keyed hallucinations (0.91–0.97 recovery, pmax 2.4–2.9 vs bar ~6.4). **X4-totient legitimately re-adjudicates Round-11 N5 under the repaired instrument and re-confirms NEGATIVE.** **D (S3, drop-cap channel, NEGATIVE):** first LP2 drop-cap catalog (15/58 illuminated pages, runes `SLXHXFUMDSFAINGP` _(wrong drop-cap set: corrected 2026-12-20, #64 — 15 initials on 13 pages, see Round 44 P1; verdict unchanged)_); presence/order/gap/centroid/identity all clear no Bonferroni p<0.01 bar (min p=0.18); controls 4/4 + page0=S. **RUNNABLE — page scans are in-repo.** **R (red-team, NO-ERROR-FOUND):** independently reconfirmed B's family-wise 0-survivor (P(≥6)=0.072, noise; the 4.7σ 'components' candidate is a discrete-stat z-tail artifact); no lane silently re-reads a Round-11 negative; no −5.5 relapse; all nulls seed-3301; every lane control-validated. One low-severity non-blocking disclosure gap (B's G3 coord-pair sub-detector ~ Round-11 N2 route (d)) — **fix applied** (B now cites N2). **Standing verdict unchanged: LP2 0–54 remains OTP-class.** What Round 22 shipped is that the "we never even looked at the hinted channels" objection is now **largely closed at the tested resolution** — message-inside-solved-plaintext, numbers-as-direction, koans-as-operations, and art-as-data are all read and clean. The sharpest surviving reopener is **A's printed-line-geometry acrostic** (real page-image line breaks, not the concatenated transliteration this lane had). | `analysis/round22/` (per-lane `PREREG.md`/`RESULTS.md`/`ledger.json`); `LEDGER.json` (R22-A/B/C/D/R, 132→135); `PICKUP-HERE.md` |
| **Round 23** | **The printed-line acrostic — one lane by design (A2, 2026-08-29/30)** | **Round 23 — THE LAST ROADMAP-NAMED REOPENER, READ AT TRUE RESOLUTION: CLEAN NULL.** The Round-23 seed (NEXT-ARMADA-ROADMAP → “ROUND 23 SEED”) judged the honest prior on every remaining hint-channel reopener LOW and authorized exactly one scoped task: **A2**, the first-rune-of-each-PRINTED-LINE (and per-word) acrostic of the 5 rig-solved pages at the TRUE page-image line breaks + word spacing — the single representation R22-A could not build, and the most conventional hiding place a human calligrapher’s self-embedded message would use. Geometry comes from the SAME transcription `tests/validate.py` trusts (`data/scream314_lp.md`, line breaks + `•` word separators preserved); plaintext-on-true-lines built by decrypting each rune IN PLACE with the exact validated transforms (interrupter ᚠ emits nothing, does not advance the key); per-page flat decode matches validate.py on all 5 pages; line counts recovered 10/10/20/8/8. **Phase-0 recovery 2/2 = 1.000** (planted line-first AND word-first acrostics at real page-06 widths recover above their size-matched bars). **Sweep: 48 reads** ({line,word} × {first,last} × {fwd,rev} × {5 pages + concat}), 1000-shuffle structure-preserving null seed 3301, family-wise bar −3.597; readable English ≈ −2.2; best real read −**6.22**. **0 family-wise survivors**; the one per-cell crosser (excess +0.025) is refuted by default — below the 0.048 expected-FP count, gibberish, stable under 5 alternate null seeds, flat on every secondary statistic. No silent re-read (distinct from R11’s ciphertext channels and R22-A’s geometry-free concatenation). **With A2 read, every Phase 1–5 roadmap lens has been read at least once at the tested resolution; the round’s own decision line: natural stopping point — remaining live branches are the PRNG/seed tail and /dev/urandom.** | `analysis/round23/` ([`SYNTHESIS.md`](analysis/round23/SYNTHESIS.md), [`A2-line-acrostic/RESULTS.md`](analysis/round23/A2-line-acrostic/RESULTS.md)); `LEDGER.json` (R23-A2-LINE-ACROSTIC, 135→136) |
| **Round 24** | **Discharge L7-A and L7-B — the two instrument axes no negative ever covered (3-of-8 lanes run, 2026-08-30)** | **Round 24 — FIX THE INSTRUMENT’S TWO KNOWN BLIND SPOTS AND RE-ADJUDICATE: THE NEGATIVES HOLD.** The Gate-#1 planning pass (`analysis/round24/PLAN.md`) killed 5 of 8 candidates before a single decode — C3 long-period polyalphabetic, C4 non-additive feedback, C5 value-stream-as-binary, C6 words-are-the-map, C7 homophonic-downward — each colliding with a positively-measured mechanism exclusion (doublet deficit, refuted autokey diagonals, degenerate nulls, flat IoC). The three survivors ran. **C1 + C1-EXT (the REGISTER axis, L7-A):** the strongest prior B-04 slice — top-40 R20-prior seeds × 16 gens × 4 reductions × sign × atbash × 2 seed-forms = **20,480 decodes** — re-adjudicated under (i) the round16 matched-runic scorer no lane had ever adopted plus an EN/LA/GR rune-trigram panel, and (ii) genuinely language-aware models for Latin, Greek, Old English poetic and Enochian, each control-validated to recover its OWN planted language 2–5× better than the English quadgram scorer (honest-availability call documented: only languages with real in-repo Latin-script mass were modelled). Control reproduces the L7-A gap exactly (planted Latin: matched-power 0.79 vs English 0.50; EN_NOVOWEL 0.00 under both — the matched scorer fixes ORTHOGRAPHY, not language). **Clean NULL both lanes; best matched −6.294 vs family bar −4.685; 0 survivors; the English-only B-04 negatives were NOT hiding a non-English survivor in this slice.** **C2 + C2-EXT (the RELATION axis, L7-B):** built the `pair`/`keyskip2` decoder that CAN represent skip_by_two (plant recovery **100%** where the beam gets 25.8%), calibrated its own claim bar (**7.384** at N=1e6), and re-decoded the top-prior seed slice — **245,975 words, 0 hits, max pmax 5.904 (1.48 below bar), wrong-key null 0/4000 full-gate FPs** — then broadened the closure across **7 axes** (bash `$RANDOM`, perl, tex pgf+lcg, the full sha256_ctr keytext dictionary, non-zero Py2.7 offsets, and the continuous free_drift/drift_at cousin under the drift decoder): **113,432 keys, 8/8 positive controls validated, 0 hits — no beam-based negative reopens over any swept axis** (closest approach 4.6 below its bar). Partial coverage stated per axis; full seed tails out of scope by PREREG. **C8 (date-indexed public pad): UNAVAILABLE at Step 0** — the join key does not exist: exactly 8 clearsigned blocks exist in the canonical corpus, all on prose/index pages; **the unsolved runic pages carry no PGP signature at all**; pipeline control-validated anyway (right-date 1.000 / wrong-date 0.03) and the fullest steelman (630 tests vs the NIST beacon) is null. **Net: the two conditionals hanging over every negative since Round 18 — “only in English” and “only one rejection loop” — are measured through on their strongest slices, and the negatives survive both corrections.** | `analysis/round24/` ([`SYNTHESIS.md`](analysis/round24/SYNTHESIS.md), [`PLAN.md`](analysis/round24/PLAN.md), per-lane `RESULTS.md`); `LEDGER.json` (R24-C1/C1-EXT/C2/C2-EXT/C8, 136→141) |
| **Round 25** | **Compute-tail: the Py2.7-MT 2³² seed grind (owner-elected, PARKED mid-sweep, 2026-08-30/31)** | **Round 25 — GRIND THE LAST RUNNABLE BRANCH, HONESTLY LOW-PRIOR, FULLY CHECKPOINTED.** Not an armada: the owner elected to spend idle compute on the one branch every preceding round agreed was still runnable and untouched — the Python-2.7 MT19937 `init_by_array([w])` 2³² seed tail (reducer random29) — through the R24 skip-aware `pair` decoder and the `hitfn20` three-clause recovery gate (any full-gate clearance is FLAGGED-FOR-ORACLE per R21-L1 and STOPS the sweep). **Parked 2026-08-31 at 0.5015% of 2³² = 21,539,647 words covered, 0 hits, 0 flagged; global best pmax 6.826 vs the pair claim bar 7.384 — deep in noise.** The coverage number is verifiable, not asserted: it reproduces exactly by summing the COMMITTED per-worker checkpoints (`progress_w{0..5}.json` = 20,787,079) + chunk-1’s 506,593 + the 245,975 excluded already-swept baseline. In-band planted-seed control PASSES every invocation (recovery 1.000, HIT=True); a live drill planted a seed in worker 0’s band, fired the HIT path, wrote HIT.json and stopped all 6 workers in 10.8 s. Remaining: ~4.27×10⁹ seeds ≈ 25–32 continuous wall-days at 6-core CPython speed (~1,650–1,966 seeds/s); a GPU/C port of the generator→decoder→scorer pipeline does 2³² in hours and is the single highest-leverage unlock if resumed. A completed null converts “probably not a cheap seeded PRNG” into “the Py2.7 random29 space is not where the pad came from” — it never touches the CSPRNG branch and never moves the OTP-class verdict. Resume: `parallel_grind.py` (per-worker cursors) / `--status`. | `analysis/round25/` ([`SYNTHESIS.md`](analysis/round25/SYNTHESIS.md), [`compute-tail/RESULTS-parked.md`](analysis/round25/compute-tail/RESULTS-parked.md)); `LEDGER.json` (R25-COMPUTE-TAIL-CHUNK1 + parked_state, 141→142) |
| **Round 26** | **The un-run lanes + the semantic seed: fire the built-but-never-swept generators, run the staged keytext sweep, enumerate semantic seeds (4 lanes, 2026-08-31)** | **Round 26 — RELEASE THE SWEEPS THREE INSTRUMENTS WERE BUILT FOR BUT NEVER RAN, AND TEST THE ONE LIVE REFRAME; ALL HARDEN.** Each lane control-validated its instrument BEFORE its sweep counted. **Lane A (un-run generators):** fired the **Perl `rand`** reductions (R19-G2 — was ZERO seeds swept) and the **TeX RNG** generators (G4-TEX — was ZERO decodes) for the first time ever, and swept the three Py2.7 reducers (grb5_mod/grb5_rej/shuffle29) on the axis R21-L3 explicitly left open — **wordsize=64 amd64 `init_by_array`, non-zero keystream offsets, and the `keyskip2` relation** (py27 w64 keystream proven ≠ i386 w32 for string seeds; does NOT touch random29, so the R25 compute-tail tail is uncollided). 8 Perl + 4 TeX + 3 Py2.7 axes, **prior-dense (347 corpus seeds) swept FIRST and empty**, controls recover their own plants at **1.000/HIT**; **0 clears, best pmax 5.438 vs 7.63/7.38 bars.** Row is **partially-run/interim** — the flat-prior dense-from-0 baseline (~42k decodes) was still running at close-out and only extends the same null. **Lane B (staged keytext sweep):** ran R12-C2's fetched-but-never-executed 33-keytext running-key sweep, **skip-aware** (rigid running-key was already doublet-excluded — the reason it must be skip-aware), keyskip1 + keyskip2; control recovers a keytext-running-key plant at **1.000 both presets**; **0/1,562 clears, best pmax 5.470 vs 5.732**, 3 of 9 pages COMPLETE at 4 offsets/text (page 23 to 86%), the large pages honestly CAPPED into `not_covered` under CPU contention (**partially-run**). **Lane C (semantic-seed reframe — the one lane with live-if-small odds):** *the puzzle was built to be solvable, so if 0–54 is a derived key the seed is SEMANTIC, not `/dev/urandom`* — enumerated a bounded **323-value corpus-semantic seed set** (primes, dates, gematria of solved words, hash nibbles, 3301, …) and fed EACH **as a SEED (not a direct key)** through a **7-generator zoo including the totient/prime ladder that reproduces solved page 05**, decoded skip-aware, certified through `hitfn20`. **323 × 7 × 2 = 4,274 rows = 100% of the enumerated set at offset 0**, control min recovery **0.9917**, best screen **−6.578** (flat-random, gap >11.5), **0 escalated, 0 oracle flags (negative).** Even the corpus-endorsed page-56 ladder yields only noise for every semantic seed. **Lane D (red-team, refute-by-default):** **NO-ERROR-FOUND** — independently reproduced all three coverage×power claims from raw rows, confirmed no lane silently re-ran a negative (A first-fires R19-G2/G4-TEX + a distinct R21-L3 axis; B first-executes R12-C2; C distinct from R16-PRNG/R16-KDF/R11), no sieve×panel-max FP-inflation (all lanes use N-scaled panelmax bars, not a fixed bar at large N), every "closed" claim an explicit swept-fraction statement; two MINOR non-fatal hygiene defects noted (a Lane A PREREG-vs-code overlap on 228 w32-identical int-seed rows that reproduces no negative, and Lane A's interim null). **Net: the derived-key branch is HARDENED along three previously un-swept axes — first-ever Perl/TeX decodes, the distinct amd64/offset/keyskip2 Py2.7 slice, the staged keytexts, and the semantic-seed reframe — 0 hits, 0 oracle flags, no stop-and-alert; OTP-class verdict UNCHANGED.** | `analysis/round26/` ([`SYNTHESIS.md`](analysis/round26/SYNTHESIS.md), per-lane `RESULTS.md`, `D/RESULTS.md`); `LEDGER.json` (R26-A/B/C/D, 152→156) |

---

## The 2026-08 pre-registered rounds (index)

Where the campaigns above ran an attack and reported the outcome, each round below had its
**hypothesis and pass/fail threshold written down before the run** — which is what let the
later rounds close whole families by mechanism instead of one candidate at a time. Full
detail: `../research/LEDGER.md`; kill reasons: `../research/DEAD_ENDS.md`.

| Round | Hypothesis | Result | Where |
|---|---|---|---|
| 1 | The doublet deficit is an artifact of the interrupters | **NEGATIVE** — intrinsic | `analysis/h1_interrupter_strip.py` |
| 2 | A period-locked fractionation signature exists in LP2 | **NEGATIVE** | `analysis/r2_fractionation_signature.py` |
| 3 | A differencing/DP decode can be anchored | **KILL at Gate #1** — un-anchorable; the ciphertext-only program is COMPLETE | `../research/LEDGER.md` |
| 4 | An external key/seed lead, or a verifiable author identity, exists | **NEGATIVE** — cold | `../research/LEDGER.md` |
| 5 | Residual doublets carry digraphic/autokey/interleave structure | **NEGATIVE** | `analysis/r5_doublet_anatomy.py` |
| 6 | Misfiled plaintext windows; transition-lattice/keel structure | **NEGATIVE** — the no-repeat rule is a *pure lag-1 identity*, no second-order structure | `analysis/r6_sieve_windows.py`, `r6_transition_structure.py` |
| 7 | Some untried already-public keytext is the key | **KILL, 0/15 unanimous** — ~~dead rigidly *and* skip-aware, independent of which text~~ → **dead by exhaustion over ~200 texts, verified robust to skip *and* rewrite** (Round 12 D1; the "independent of which text" mechanism argument is void — see §A note) | `../research/ROUND-7-GATE1-SYNTHESIS.md`, `analysis/round12/D1_redteam/RESULTS.md` |
| 8 | Five axes that were never ciphertext-only attacks (below) | **NEGATIVE ×5** | `../research/ROUND-8-RESULTS.md` |
| **16** | **Derived-keystream armada: KDF (key stretching), 7 uncovered PRNG generators, LP2-as-key inversion (F-01), haplography bound (A-03), 3 zero-FP tests, matched scorer** | **NEGATIVE ×6 lanes, 0 hits, all controls PASS** — key stretching first measured negative (692,064 decodes); PRNG family covered (52,556 decodes); F-01 resolved; A-03 K_bound=26 < K_needed=93 | `analysis/round16/SYNTHESIS.md` |

**Round 8's five axes**, each previously uncovered by "ciphertext-only complete":

| Axis | Question it asked | Result |
|---|---|---|
| **SEED** | Is the pad a seeded PRNG? Structure was measured; entropy never was. | 10 generators validated against the real libraries × both directions × every unix-second seed 2011–2015 = **2.52×10⁹ decodes, 0 hits**, best −13.13 (= the null max); +15,408 lore/string/date seeds, 0 hits. `analysis/seed_sweep/` |
| **GEOMETRY** | The pages are 400-DPI renders of a *typeset* document — only FILE-level stego had been swept. | Glyph-shape substitution dead (median nearest-neighbour Hamming distance **0.0000**); micro-spacing 1.86σ unimodal; baseline jitter fails BIC. `analysis/geometry/` |
| **PAYLOAD** | "Flat IoC" is blind to a *compressed or binary* plaintext. | 166 representations scanned for magics/armor/inflate: nothing. Byte histogram exactly uniform (χ² 246.7 / 255 df). |
| **SKELETON** | Word length is a cleartext invariant no pad touches — a known text could be identified as the **plaintext**, no key needed. | FFT scan of every offset, 51 texts / 8.2M words: 20.0% vs a 19.8% shuffled control. Negative *for that corpus*; the tool extends. `analysis/skeleton/` |
| **POINTERS** | The 86 residual doublets as a book-cipher index. | Every reading inside the random null. |

**AN-END hunt closed (2026-08).** The lost deep-web page is **unreachable by construction**:
its address is gated behind solving OTP-class LP2 0–54 (the 2014 chain grammar is "each
onion's solved content yields the next address"), `gy3hoy2…onion` is a debunked
hallucination, no genuinely-retrievable in-scope Tor-v2 corpus exists, the held corpus hashes
null across representations (2,706 tests), and the 2026 community status is a sourced
negative. `analysis/anend_hunt/FINDINGS.md`.

---

## Still genuinely open (the honest frontier)

> **⚠️ Superseded 2026-08.** Both numbered items below were closed after this section was
> written — **#1 by Round 7** (keytexts dead by mechanism, not by exhaustion) and **#2 by the
> AN-END hunt** (unreachable by construction). They are kept here unedited because the
> reasoning that *narrowed* them is still the useful record. For what is actually open now,
> see `../PICKUP-HERE.md` § "What is actually still open" — all of it external and low-prior.

**Update (Campaign XVII — assumption-stack red-team):** the eight load-bearing
premises the whole effort rested on have now each been attacked directly and hold —
key, reading order, hidden subsequence/acrostic, 1-bit channel, transcription,
fixed-function autokey, **plaintext language** (Latin sealed; the load-bearing
exclusions are language-independent), and **book cipher** (pointer schemes into
Cicada's known books yield only word-salad). What survives is therefore only the
**unbounded** (multi-rune-history feedback; a book outside Cicada's known references)
or the **external** items below. ~~The internal attack surface is closed.~~

> **⚠️ Corrected 2026-08-17 (Round 12, front D3).** "The internal attack surface is closed" is
> the wrong word for the actual state. `analysis/round10/RECON-A/REGISTER.md` registers **30
> leads, of which 16 are still marked `never-run`** (A-03, A-04, A-06, B-04, B-05, C-02, D-01,
> E-01, E-02, F-01, G-01, G-02, H-01, H-03, I-01, I-03). The honest statement is: **the internal
> attack surface is heavily swept and every family we could concretely construct has been
> falsified — but it is not closed.** The highest-prior un-run internal items are **B-04/B-05**
> (cryptographic derived-key keystreams from a Cicada seed dictionary — the lane the OTP-class
> correction above turns on, in flight as Round 13), **A-03** (haplography count-audit of the 86
> doublet sites — the cheap falsifier of the whole engineered-filter edifice; ~20 confirmed
> merges would put autokey back on the table, in flight as Round 14), **D-01** (the
> generator-fingerprint suite Campaign IV skipped) and **F-01** (LP2-as-pad inversion against
> other Cicada objects). Since this line was written, Round 11 additionally closed the
> "unbounded" *feedback* class it names (N1, control-validated) and Round 12's C1 bounded and
> falsified k-history feedback for k=2..6 — so the unbounded half is now smaller, and the
> `never-run` half is what remains.

Only two productive things remain, and both are **external** — nothing in the
ciphertext can close them:

1. **An untried already-public keytext** Cicada expected solvers to *recognize*. A
   running-key search over a real text is **falsifiable** (the right text at the right
   alignment would decrypt to readable, high-scoring English), so this is the one
   productive avenue left. We tested the *named/referenced* texts, thematic esoterica
   (Campaign III), 15 verified thematic texts (Campaign XII), **82 more across 10
   lanes (Campaign XIII)**, and **88 more literary texts skip-aware (Campaign XVIII
   armada18/19)** — ~200 named texts eliminated total, all now re-tested (or newly
   tested) under the corrected skip-alignment model — but the space of conceivable
   primary sources is not exhausted. **This is why we can't say "100%,"**
   though the frontier is now much narrower. Trivially extendable: add a slug/ID to
   `analysis/campaign12/fetch_keytexts.py` and re-run `run_sweep.py`.
2. **The "AN END" deep-web page** — the only place a key might physically exist.
   Cold trail (Tor v2 dead). CT-log brute is now **ruled out as non-viable** (Campaign
   XIII); the only tractable-but-low-prior path left is a finite lookup of archived
   v2-onion corpora. **Partly executed (OSINT sweep 2026-07-27):** the archived onion
   image/HTML corpora (iBotPeaches/archive.org/scream314/krisyotam) were pulled and
   re-extracted — the AN END page itself is not among them, and the recovered onion
   images decode to already-known messages. What remains genuinely un-examined from that
   sweep is narrow and low-prior: two unidentified high-entropy blobs (`2.jpg`/`.htaccess`
   class → T2/T3), the per-onion HTTP/port anomalies, a full-corpus whitespace re-audit at
   scale, the unconfirmed 2012 "7 images" endpoint, and the missing 2013 Columbus GA
   Shamir-share onion. See `analysis/OSINT-SWEEP-2026-07-27.md`.
2b. ~~**Word-length skeleton match**~~ — **EXECUTED (Campaign XVIII), null on high-prior
   corpus.** An OTP hides symbol values but not word boundaries (transcription keeps `-`
   separators). Slid each page's rune-count-per-word sequence over 11 high-prior texts as
   **plaintext**, scored by the high-power statistic (longest consecutive exact-length run,
   chance ≈ 0.4^R) vs an 8-shuffle control. **Strong null:** every page's real longest run
   (7–10) is at or *below* the shuffled-control ceiling (8–12) — controls often beat the
   real sequence, i.e. zero signal. Cipher-model-independent, so this holds no matter the
   keystream. Extendable to the full 122-text corpus by widening the `REF` list in
   `analysis/campaign18_skip/word_skeleton.py`. Original proposal: `analysis/campaign14/
   REDTEAM-PROPOSALS.md`.
2c. ~~**Skip-tolerant / filter-aware re-decode (soundness patch)**~~ — **EXECUTED
   (Campaign XVIII).** Built and validated a key-skip encipher model + a skip-tolerant
   beam decoder that tracks the key/plaintext desync the ~83% doublet filter induces.
   Validation is decisive: a correct key with only 6 skips scores **−7.24 (noise)** under
   the rigid test every prior campaign used but **−4.15 / 100% recovery** under the beam;
   false-positive ceiling over 400 wrong (key,offset) trials is **−6.82** vs genuine
   English −4.3 (wide margin); planted-key pipeline recall **7/8** per page. Re-ran the
   **9 directly-referenced texts** through it across all 55 pages → **clean null** (best
   −5.88, median −6.21). Then the **full 122-text corpus** (0 hits, best −5.808) and the
   armada18/19 literary sweeps (88 additional texts, 0 hits) completed under the same
   corrected model. The keytext nulls are now **unconditional**, not conditional on rigid
   alignment. See `analysis/campaign18_skip/CAMPAIGN-XVIII-FINDINGS.md` and
   `analysis/campaign18_skip/armada2/COVERAGE-MATRIX.md`.
3. ~~Transcription coverage gap~~ — **RESOLVED (Campaign XIV):** the community's ~75-page
   figure is 72 rune-pages including the **already-solved** intro/koan pages (elevated
   IoC, normal doublets). There is **no new *unsolved* material**; pages 0–55 are the
   complete unsolved corpus.

## Measured bounds and their reopen conditions
> **Retitled R36 audit (2026-10-30).** Was "Do NOT re-run (proven dead - reasons recorded above)".
> ARMADA-DOCTRINE R7 forbids "dead/closed/proven dead" as a verdict: every item below is a
> *measured bound* on one (key space, transition model, adjudicator register) triple, and
> every underlying negative is English-only (L7-A). Each item ends with what would reopen it.
> Do not re-run it AS-IS; do re-run it when the named conditional changes.

More keywords - more short/periodic keys - more number-theoretic keystreams (bounded by
the Round 11 rows `R11-N1..N5-NUMBER-CHANNEL`; reopen = register-aware beam_v3 + 12-register panel) -
~~PRNG keystreams~~ **SUPERSEDED (R36 audit): not foreclosed.** PRNG families are live lanes (bash,
PHP, Perl, TeX, Py2.7-MT: R26, R32, R34-R36, R28-L4); reopen = a generator not yet swept, or the
PHP/Perl/TeX tails in `R28-L4-UNSWEPT-GENERATORS-QUEUE`, or a re-score of `R16-PRNG` with pf_v4 + beam_v3 -
autokey/autoclave (bounded by `R11-N1-NUMBER-CHANNEL` for the feedback class; reopen = non-English
registers / skip-tolerant screen) - differencing/integration - page-on-page keying - transposition-only -
fractionation - substitution/homophonic - image stego (bounded at resolution by R8 GEOMETRY,
`R29-L1`, R30-A1/A2, R20-N1; reopen = a new capture route, not a re-extraction) - AI-vision
re-transcription - treating pp49-51 as a runic key. Each was eliminated with a reason and a
reproduce pointer *under the English-only conditional*; their ledger rows carry the coverage.

**Added by Rounds 1-8 (2026-08):** ~~**another keytext** (dead by exhaustion over ~200 texts,
verified robust to skip and rewrite - Round 7 + Round 12 D1)~~ **SUPERSEDED (R36 audit):** the
"by exhaustion/by mechanism" claim was retracted (README/PAPER, R12-D1) and R26-B ran the lane;
the keytext class is *bounded*, not closed. Reopen = the `R26-B-KEYTEXT-RUNNINGKEY-SKIPAWARE`
`not_covered` list (pages 20/22/25/27/29, sign=+1, 4 of 33 texts truncated) and `R12-C2` (never-run,
`threshold_fixed_in_advance:false`) - **integer-seeded PRNG pads over the swept generators**
(2.52x10^9 decodes, 0 hits - Round 8 SEED; bounded to ~3 % of each seed space - read the correction
below; reopen = larger/other seed spaces, or the re-decode of the source decodes with beam_v3, per the
`not_covered` of `B-04`/`R16-KDF`/`R16-PRNG`) - **glyph-shape / micro-spacing / baseline stego** in the page renders (Round 8
GEOMETRY; reopen = a different capture or a vector-level source) - **compressed or binary plaintext** (Round 8 PAYLOAD; reopen
= `R28-L5-PAYLOAD-MICRO` not_covered) - **residual doublets as
book-cipher pointers** (Round 8 POINTERS; reopen = a held book-cipher source) - the **interrupter-artifact explanation** of the
doublet deficit (Round 1; reopen = a non-doublet-deficit model) - **second-order structure in the no-repeat rule** - it is a pure
lag-1 identity (Round 6; this one is a proved identity, not a bound).

**Added by Rounds 9–12 (2026-08):** the **number/value channel** in every form Round 11 tested
(feedback autokey, prime-gap/index, number-theoretic structure, digit planes, totient ladder,
interrupter positions, separators — 7 lenses, all controls PASSED). **This foreclosure is
scoped to those seven lenses only** — the roadmap's un-run lenses (**S3** illustration/drop-cap
channel, **X1–X4** the literal-imperative operations, **G1-turtle** the spatial "direction" render)
are NOT covered by Round 11 and were the Round 22 seed (see
`analysis/NEXT-ARMADA-ROADMAP.md` → "ROUND 22 SEED"). _(Round 22 has since run **ALL SIX**:
**X1/X3/X4** (Lane C), **G1-turtle + G3** (Lane B), **X2** self-embedded read (Lane A), and **S3**
drop-cap channel (Lane D) — every one a control-validated NEGATIVE/clean-null. See the four dated
notes below. The sharpest surviving reopener is A's printed-line-geometry acrostic.)_

> **Updated 2026-08-29 (Round 22 Lane C — X1/X3/X4 executed as OPERATIONS).**
> The three literal imperatives are now **control-validated NEGATIVE** (0 survivors) and no
> longer OPEN: **X1** "do four unreasonable things" (every-4th-rune decimation ×4 phases,
> cipher-iterate ×{2,3,4}, 4-way interleave/de-interleave), **X3** "question all things / test
> the knowledge" (whole-stream reversal re-enciphered forward; solved-plaintext as running key
> over the unsolved stream, both signs), and **X4** "the words OR their numbers" (prime-value /
> prime-index / totient value as a keystream over the letter stream, ±sign ±atbash). 185
> enumerated operations over LP2 0–54, all four Phase-0 plant-and-recover controls PASSED,
> adjudicated by the repaired 9-register panel-max bar + the recovery-gated `is_hit` (never −5.5).
> The size-matched seed-3301 null was empty (0 bar-clears, 0 hits). **Notable:** four keyed
> decodes recovered above 0.90 but were correctly rejected at the panel-max clause — the exact
> hallucination pattern the recovery gate exists to catch. **X4's totient-keystream config
> re-adjudicates Round-11 N5 under the repaired instrument and re-confirms NEGATIVE**, so that
> lens was not a victim of the broken magnet. _(X2 (Lane A) and S3 (Lane D) also ran this round —
> both NEGATIVE; see their dated notes below.)_
> See `analysis/round22/C-literal-imperatives/RESULTS.md`.
> Not covered: non-zero offsets on keyed lanes, interleave/decimation widths ≠ 4, φ(φ(p))/λ(p)/
> digit-plane keystreams (Round 11 N4/N5 territory), decoder constructions outside driftbeam
> exact/drift.

> **Updated 2026-08-29 (Round 22 Lane B — G1-turtle spatial render + G3 coordinate decode).**
> "The numbers are the direction" is now **rendered and control-validated as a CLEAN NULL** (0
> flagged-for-oracle) — no longer OPEN. The value / prime-index π(p) / totient φ(p) stream of LP2
> 0–54 was drawn as a turtle path across **72 render combos** (3 streams × turn-moduli
> {4,6,8,12,29,360} × {absolute-heading, relative-turn} × {unit, value-step}) and scored by a
> 6-stat geometry detector (closure, self-intersections, bbox-fill, caging, symmetry, components)
> against a size-matched histogram-preserving seed-3301 shuffle null (200 surrogates/combo).
> **Phase-0 PASS:** the detector fires on a planted closed square (5/6 stats) and a planted
> square-wave (2 stats), so the null is interpretable. **Every LP2 render is a constrained lattice
> random walk** — no glyph, closed figure, QR/grid, or coordinate string, to the eye or the
> detector. All six shape-stat p<0.01 candidates fail the flag gate (empirical-floor ∧ z-tail
> p<Bonferroni 2.3e-5); the caging/closure departures are value-step order-dependence, not
> figures. **G3 base32/onion/lat-long pointer decode: POINTER_FOUND=False** (low-entropy base32
> run at/below the shuffle null; 0 lat/long; coord-pair rate below null — the coord-pair sub-detector
> re-touches Round-11 **N2 route (d)** with a different statistic, both NEGATIVE, cited per the
> Round-22 red-team). Novel artifact — nobody had rendered LP2's number stream before. _(X2 (Lane A)
> and S3 (Lane D) also ran this round — both NEGATIVE; see their dated notes below.)_ **Not covered
> (reopeners):** non-turtle 2D grid/columnar reads (Lane G2), moduli outside the six, step-functions
> other than unit/value, 3D lifts, L-system rewriting, interrupter-gated pen-up, per-page renders,
> and any English-prose-along-the-path (geometry-only adjudicator).
> See `analysis/round22/B-turtle-spatial-render/RESULTS.md`.

> **Updated 2026-08-29 (Round 22 Lane A — X2 self-embedded read of the SOLVED plaintext).**
> "Discover the truth inside yourself / seek within / test the knowledge" read literally as a
> **selection of the already-decrypted plaintext** (not the ciphertext) is now **control-validated
> NEGATIVE** — no longer OPEN. **3,508 selection functions** (every-k for k∈[2,40] all offsets,
> reversed every-k, diagonal/anti-diagonal folds w∈[2,60]) over the 5 rig-solved pages
> (A WARNING, SOME WISDOM, two KOANs, WELCOME; 1,887 letters / 1,769 rune indices, book order), in
> both a letter stream and a greedy rune-index stream. **Phase-0 PASS:** planted every-7th and
> width-13 diagonal acrostics both recovered as the top selection (recovery 1.000), so the
> instrument provably sees a self-embedded acrostic when present. **0 family-wise survivors**; the 6
> per-cell FPR=0.001 clears (vs 3.5 expected by chance over 3,508 tests) are statistically
> indistinguishable from noise and all unreadable gibberish (best −5.37 vs real English ~−2.2).
> Language-agnostic secondary panel (IoC·N, min-distinct-32, base32 frac, gzip ratio) shows no
> outlier. Instrument finding: width-w main diagonal ≡ every-(w+1) at offset 0, so diagonals are
> subsumed by the every-k family. **Distinct from Round 11** (which worked the CIPHERTEXT
> number/value/separator channels; this works the DECRYPTED English plaintext — red-team confirmed
> no overlap). **Not covered (the sharpest reopener):** first-rune-of-each-PRINTED-LINE acrostics
> using true page-image line-break geometry (only the concatenated transliteration was available —
> physical layout unreconstructed); the wider community-solved LP corpus beyond the 5 rig pages;
> keyword-cued / two-stage selections; non-English target registers.
> See `analysis/round22/A-selfembedded-read/RESULTS.md`.

> **Updated 2026-08-29 (Round 22 Lane D — S3 illumination / drop-cap channel).**
> "Art as data" read as the drop-cap channel is now **control-validated NEGATIVE** — no longer OPEN.
> The first **LP2 drop-cap catalog** was built from all **58 committed page scans** (colour-separable
> large red illuminated glyph — no OCR needed): **15/58** pages illuminated (count not prime, not 29),
> runes reading `SLXHXFUMDSFAINGP` _(wrong drop-cap set: corrected 2026-12-20, #64 — 15 initials on 13 pages, see Round 44 P1; verdict unchanged)_. Presence, page-order, gap structure, centroid, and illuminated-
> rune identity were tested against a size-matched seed-3301 null (10,000 shuffles); **min p = 0.18**,
> nothing clears the p<0.01 Bonferroni bar. **Phase-0 PASS:** 4/4 hand-counted pages + page-0 rune
> identity 'S' reproduced. **RUNNABLE — the page scans are in-repo**, so this was not blocked on
> assets. **Not covered (the reopener):** the **figural-motif** channel (type/count/orientation of
> crosses, trees, the shrouded-corpse figure, mayflies) is documented but NOT coded as data — it
> needs hand-annotation or a black-channel shape pass entangled with the dense-rune OCR floor. Also:
> page 57's illuminated rune is absent from `canonical_pages.json` (1-page identity gap).
> See `analysis/round22/D-illustration-dropcap/RESULTS.md`.

 • **k-history feedback
autokey, k=2..6** over 7 combiners, both signs, both orientations (Round 12 C1, 23,520 configs,
control PASSED) • **the author's own recoverable binary pads** under the skip-aware beam
(Round 12 A1 — except `DATA/560.13`, still unfetched) • **rigid-alignment re-runs of anything in
`campaign18_skip/armada2/COVERAGE-MATRIX.md`.**

**Added by Round 16 (2026-08-23):** **LP2-as-key inversion (F-01)** — the unsolved pages as
running key against all held Cicada plaintext objects in all 40 (target × variant × sign) configs
(best −7.032, all controls PASS) • **KDF-derived keystreams** over 27 KDF configs × 534 secrets ×
3 salts × 16 decode variants, 692,064 decodes — key stretching first measured negative; **do not
re-run the specific 27 KDFs × 534 secrets × 3 salts already swept** • **7 uncovered PRNG
generators** (PHP `mt_rand`, .NET System.Random, ISAAC, BBS ×2, LFSR32, Geffe) over 1,877
period-appropriate seeds × 2 signs × 2 directions, 52,556 decodes. **NOTE:** the KDF and PRNG
negatives are coverage-bounded, not family-closed — see coverage fields in LEDGER.json for what
remains open within each family.

> **⚠️ Corrected 2026-08-17 (Round 12, front D3; first flagged 2026-08-12 as RECON-B item B-21
> and never actioned until now).** The line above used to read a flat "**seeded-PRNG pads**
> (2.52×10⁹ decodes, 0 hits — Round 8 SEED)", i.e. the whole family closed. What Round 8
> actually covered, per its own census `analysis/round10/L5-seed32/CENSUS.md`, is **10
> generators over ~3% of each one's seed space** (2 of them fully at 32 bits; L5 later added 4
> validated generators — Perl/drand48, `lrand48`, Ruby MT, xorshift32 — and extended generator 0).
> The census names as **UNCOVERED and plausible**: PHP `mt_rand` (**the single highest-prior open
> generator** — PHP's MT deviates from reference MT19937 and is unreachable from generator 5),
> PHP `rand()` (partly covered), .NET `System.Random` (Knuth subtractive), **Blum–Blum–Shub as a
> real seed space** (ARMADA-20 tested 2,080 Cicada-constant configs, which is a keyword probe,
> not a sweep), **ISAAC**, **LFSR / Geffe / Gollmann** stream ciphers, KISS/MWC/WELL/lagged
> Fibonacci — plus seed spaces wider than 2³² (Java's full 48-bit `setSeed`, millisecond
> timestamps, `init_by_array` multi-word keys) and **keystream offset ≠ 0** (RECON-A/B-02), which
> multiplies *every* generator. So the honest wording is: **integer-seeded PRNG pads are excluded
> over the generators and seed ranges actually swept — a real but partial bound, not a closed
> family.** Two caveats keep it from being a live lead anyway: (a) PCG, xoroshiro and xorshift128+
> are **excluded by date** (published after LP2 was posted in Jan 2014), and (b) the *modal*
> behaviour for anyone building "a one-time pad" — `/dev/urandom`, a hardware RNG, random.org,
> dice — leaves **no seed at all** and no sweep can ever reach it. The census's own arithmetic:
> finishing the last 8 generators at full 32 bits multiplies total coverage by ~1.3×; adding PHP
> `mt_rand` multiplies it by ~1.1× and closes the highest-prior named gap. Note this is a
> *different lane* from the **cryptographic** keystreams (SHA/HMAC-DRBG/AES-CTR/RC4 from a seed
> **dictionary**) — those are RECON-A **B-04/B-05**, never-run, and the census marks them "out of
> scope for a seed sweep, by construction."

---

_Sibling docs: `SOLVERS-DOSSIER.md` (community writeup) · `docs/FINDINGS-FOR-SOLVERS.md`
(short form) · `analysis/OPEN-AVENUES.md` (ranked avenues) · `../PICKUP-HERE.md`
(resume point). This ledger supersedes their scattered "ruled-out" tables as the
single complete index._

## Welsh-original Mabinogion / Taliesin (novel_cipher lane, 2026-07-28) — NULL
The anagram convention fingerprints a Welsh-myth author; the Mabinogion had only ever
been tested as ENGLISH (Guest translation). Tested the MIDDLE-WELSH ORIGINAL as keytext.
- **Source:** archive.org `pedeirkeincymabi00will_djvu.txt` (Ifor Williams, Middle Welsh,
  769KB) + maryjones.us Llyfr Taliesin Welsh. Normalized 2 ways (Welsh W→U vowel, and
  W-kept), digraphs DD/LL/FF/RH/CH/PH/NG mapped into the 29-rune Futhorc transliteration.
  ~411K letters each. Installed at `data/keys/welsh/`.
- **Additive skip-aware running key** (validated beam gate PASS; both signs, both atbash,
  all offsets, skip-tolerant): every unsolved page 0–54 best score −5.99…−6.44, **0 hits**
  above conf −5.5. In the null regime (null-max −6.82, English −4.3, thresh −5.2).
  Confirms the additive/OTP exclusion is language-independent (as predicted).
- **Book cipher** (runes as pointers into the Welsh text — the form NOT excluded by the
  additive proof): 4 pointer schemes (per-rune word-advance, cumulative-sum word pointer,
  cumulative-sum letter pointer, first-letter-stream pointer) × idx/prime rune values ×
  both texts × all 57 pages = 912 decodes. Best overall **−6.623**, median −7.57 (noise
  floor). **0 readable English.** Reproduce: `/tmp/bookcipher.py` (self-contained).
- **Verdict:** Welsh-original hypothesis CLOSED in both additive and book-cipher forms.

## Themed-word key × no-repeat (doublet-suppressing) combiner (recon LP1-H, 2026-07-28) — NULL
LP1 recon showed every *word*-keyed solved page uses an LP-thematic word from its OWN
plaintext, spelled in Gematria-Primus runes with C→F. Hypothesis: LP2 uses the same themed
word but through a NON-ADDITIVE combiner forbidden from emitting a rune equal to the previous
ciphertext rune (a 29→28 no-repeat reduction that would itself PRODUCE the ~0.66% doublet
deficit) — dodging both the additive exclusion AND the doublet exclusion. Prior ledger entry
(crypto_rigor probe C) only measured IoC of a *keyless* rank-in-allowed(28) transform; never
swept a periodic themed key with English scoring → genuinely un-run.
- **Validation gate PASS:** combiner recovers its own planted key 100% (vs 16.5% wrong-key),
  emits 0 ciphertext doublets, recovers planted English to −4.750 vs −7.355 wrong-key; scorer
  orders known solves (p03 DIVINITY −4.10, p14 CIRCUMFERENCE −4.08, noise −8.86).
- **LP2 sweep NULL:** 58 themed keys (C→F + plain) × both signs × no-repeat over all 13
  scorable unsolved pages. Best on any ≥100-rune page **−6.88** (noise band; baseline −4.0,
  thresh −5.2, floor −7.49). Lone nominal −5.272 was a 9-rune fragment (length artifact).
- **Intrinsic nail:** the combiner is lossy (~4.4% ≈ 1/28 of English positions un-encipherable)
  → inconsistent with the author's clean, fully-recoverable solved ciphers.
- **Verdict:** CLOSED. Repro: `analysis/recon/lp1h_norepeat/lp1h_norepeat.py`.

## pp49-51 table as per-section INDEX + red-join continuity (recon LP2-H1/H2, 2026-07-28) — NULL
H1: the base-60 256-token table (canon_256) read as a per-section index/offset keyed to the
14 red-section-head pages [0,3,6,7,8,15,23,27,33,37,39,40,53,54], with the base-60 margin art
(pp34-39) as the "read in base-60" instruction. Ledger had tested the table as
key/number/text/format/preimage/XOR/image but NEVER as a section index; red heads never used
as a segmentation map (only as null cipher-selection). An index needs no keystream reset, so
NOT refuted by the cross-page continuity finding.
- **Validation gate PASS:** page map (57 seg, 12,956 unsolved runes, 594 lines), 256-token
  table, red-head list, and scorer all reproduce.
- **H1 NULL:** T1 index-concentration on red boundaries p=0.60/0.72/0.08/0.05 (sub-0.1 = tiny
  Poisson noise, fail Bonferroni). 11 decode models (per-section shift / table-key / repeating
  key / prime-offset selector / 3 gather-into-self book variants, both signs) best **−7.200**
  (~2.0 below thresh). T2 fails geometrically (base-60 first digit 0-4 can't index 13-14
  sections); T3 no pp34-39 count matches any table dimension.
- **H2 NULL:** adjacent-equal rate at 13 red joins = 0.0 vs 41 non-red = 0.0 (perm p=1.0); 3×3
  window red 0.0256 vs non-red 0.0325 — red LOWER (opposite of a reset). All-joins test was not
  diluting a sparse signal; no red-boundary reset exists.
- **Verdict:** both CLOSED. Repro: `analysis/recon/lp2h_index/h1_index.py`, `h2_redjoins.py`.

## Non-cipher framings of LP2 (rotating-loop iter 2, naive-outsider, 2026-07-29) — NULL
The whole ledger above assumes LP2 is a SUBSTITUTION cipher of an English message. Iteration 2
challenged that premise itself with three orthogonal non-cipher lenses. All NULL; artifacts in
`analysis/recon/i2_image/`, `i2_signal/`, `i2_message/`.
- **LP2-as-image (raw stream plotted, not decrypted):** every rendering (index/prime/parity/isF/
  delta at widths 29/41/79/82/113/158 + line-length shape) is pure salt-and-pepper noise. Row/col
  structure z-scores all NEGATIVE (−1.67…−0.67 = LESS structure than random shuffles), 1D
  autocorrelation zero peaks |r|>0.05 over lags 1-299, marginal chi2=26.4 (uniform). No glyph, QR
  finder pattern, or symmetry. **CLOSED.**
- **LP2-as-signal / DSP:** spectral-entropy ratio 0.9535 ≈ random control 0.9520 (whiter than real
  plaintext PARABLE 0.9005 = white noise over 29 symbols). Top peak p=0.971 (shuffles beat it 97%),
  period-29 (natural Vigenère carrier) power=1.05 = noise. No carrier/periodicity a generator would
  leave. **CLOSED.**
- **LP2 message-vs-filler UNDECIDABLE:** LP2 sits INSIDE both the English-plaintext-under-true-pad
  band AND the uniform-filler-under-pad band on all 10 statistics; the two bands OVERLAP on every
  statistic post-filter. No residual a true pad would lack (off-diagonal bigram chi2 z~0.8, no
  positional regularity surviving multiple-comparison correction). **The existence of a plaintext
  is undecidable from the ciphertext — a message is an ASSUMPTION, not a finding.**
- **Ledger correction:** prior "the only path is external: the key" phrasing silently presupposes a
  plaintext exists. Accurate statement: even the existence of plaintext is undecidable from these runes.

## Schoenberger founder-claim (attribution, iter 2, 2026-07-29) — NULL (self-asserted, unsigned)
Verified against PRIMARY court docs: consolidation order Dec 4 2025 (Hon. Redford, Court of Claims;
cases 25-000045-MM + 25-000186-MZ; plaintiff "Cicada 3301 Metaverse LLC," a Utah LLC). Order text has
ZERO occurrences of 7a35/090f/PGP/runic/Liber Primus (the author/creator/2012 hits are from an
attached unrelated Westlaw prison-grievance reprint). The Mar-2023 "Founder's Statement" CAREFULLY
does not claim authorship of the 2012 runic puzzles and never mentions 7A35090F. Nothing ties him to
the key or pre-2014 authorship. Consistent with post-2014 brand "gamejacking." Original-creator
verdict intact.

## Author-empathy: intended-path + doublet-intent discriminator (iter 3, 2026-07-29)
Stopped interrogating the runes (message-existence undecidable) and reconstructed the author's design.
- **Doublet author-intent discriminator (NEW FINDING):** solved-page PRE-encryption PLAINTEXT doublet
  rate = 3.52% (35/995 runes) = natural English rate (~3.45%); the author's own plaintext FREELY
  repeats glyphs (LL, EE, SS...). Unsolved 0-55 = 0.675% (88/13041) = ~5x suppression. Since neither
  the plaintext NOR any solved ciphertext (2.4-3.6%) suppresses doublets, the no-repeat property is a
  GENERATOR/HARDENING SIGNATURE present ONLY in the unsolved output — NOT a runic-typographic
  convention. Rules out the innocent "scribes avoid repeats" explanation; leans weak-moderate toward
  pad/deliberate-anti-statistics-hardening. Load-bearing measurement = the 995-rune LP1 plaintext.
- **Retrieval-chain reconstruction:** Cicada's authored grammar = each solved artifact's plaintext
  hands the seeker the ADDRESS of the next (2012 image->phone->book->image; 2014 onion1->RSA->
  onion2..onion7; onion7 = the 58-image index that DELIVERED pages 0-57 as a finished corpus). Thus
  pages 0-54 were the terminal DELIVERABLE of onion7 with NO accompanying key; nothing solved gates
  the START of 0-54 (LP2-STRUCTURE BRIDGE 1/3: AN END + PARABLE are book-terminal, own keystreams).
  AN END's plaintext ("WITHIN THE DEEP WEB THERE EXISTS A PAGE THAT HASHES TO 36367763...c2a8b4 / IT
  IS THE DUTY OF EUERY PILGRIM TO SEEK OUT THIS PAGE") is the ONE outward pointer, but it is
  DOWNSTREAM of 0-54 = reward/continuation, NOT the key TO 0-54. PARABLE/KOANs point INWARD (self).
- **Conclusion:** by the author's own grammar the 0-54 pad was NEVER planted in a retrievable prior
  artifact -> consistent with an OTP whose pad was scheduled for a FUTURE chain step Cicada never
  released (silent since April 2017). Decisive gate: whole-file SHA-512 of every held open blob
  (T2.bin, 2.jpg, T3==folly==wisdom 3368B) vs the AN-END target = clean NULL -> the page must be
  RECOVERED as an archived object, not computed. Pivots the frontier to a pure archival problem.

## HISTORIAN/ARCHIVIST: Tor-v2 crawl-corpora sweep for AN-END page (iter 4, 2026-07-29) — NULL (sourced)
New primary-source class checked = archival crawl corpora (distinct from the 4 community mirrors + iBotPeaches GitHub).
- **Internet Archive `.onion` items**: IA hosts items for 5 of 8 Cicada onions (auqgnxjtvdbll3pv, cu343l33nqaekrnw,
  fv7lyucmeozzd5j4, avowyfgl5lkzfj3n, ky2khlqdf7qdznac). Verified they are 2020 COMMUNITY RE-UPLOADS, not new
  captures: IA avowy `3301` blob un-hexed == repo `rsahex_avowy_3301.bin` byte-identical; IA onion7 `index.html`
  (title "133", div "331") lists only 0-57.jpg with NO next-page pointer. SHA-512 of IA index.html and of the
  256B RSA blob (raw + hex forms) vs AN-END target 36367763...c2a8b4 = all NULL.
- **onion.link/onion.city IA WARC collection** (real 2014-15 Tor2web crawls): only 4 items total, ZERO Cicada
  onions. Not a comprehensive v2 crawl; AN-END page could not survive there. Exhausted.
- **gwern Darknet Market Archives 2013-2015**: scoped to 89 markets + 37 forums ONLY (non-market Cicada page
  out of scope by construction). Excluded.
- **Public preimage status**: web sweep through 2025 confirms NO published discovery of a page hashing to the
  target. Two recent solver artifacts are unverified/irrelevant: Zenodo 18199474 ("Bruno Becker", unsigned,
  fails the 7A35090F gate) and Tumbleson Part-4 (Dec 2024, "progress slowed massively, no clear path" — no
  archival recovery). AN-END page remains UNRECOVERED; archival frontier for these corpus classes = closed.

## Historian/archivist: AN-END page recovery + era endpoints (iter 4, 2026-07-29) — NULL
Frontier is now purely archival (0-54 pad never planted internally). Chased primary sources.
- **Tor-v2 crawl corpora:** AN-END page (SHA-512 36367763...c2a8b4) NOT in any archival corpus.
  Internet Archive holds .onion items for 5/8 Cicada onions but they are 2020 COMMUNITY RE-UPLOADS
  proven byte-identical to held content (IA avowy '3301' un-hexed == repo rsahex_avowy_3301.bin;
  IA onion7 index lists only 0-57.jpg, no pointer); SHA-512 of both vs target = null. onion.link
  WARC has 0 Cicada; gwern DNM archive out of scope. **AN-END likely LOST to Oct-2021 Tor-v2
  deprecation, never mirrored.** Only residual untried class = Tor2web-proxy (onion.to/tor2web.org)
  Wayback CDX captures — longshot (address unknown).
- **Onion7 continuation pointer:** NULL — onion7 (ky2khlqdf7qdznac, the LP2 deliverer) terminates
  CLEANLY, byte-structurally identical across 2 independent captures (iBotPeaches + IA-2020):
  <title>133</title>, <div id="331">, exactly 58 images 0-57.jpg, ZERO comments/address/hash/email/
  PGP/form. Contrasts with onions 2/3/4 (each embed <!--761/1033/3301--> + 256B RSA hex) and onion6
  (PGP gate + /cgi-bin/squares form). onion7 is a pure terminal book-delivery index; chain ends here
  by design. Confirms the ONE outward pointer is AN-END's hash, absent from onion7 HTML.
- **2013 Columbus-GA Shamir 7th share DEBUNKED as key source:** threshold is 5-of-10; we already hold
  6 valid 22-byte shares → the degree-4 polynomial is over-determined, secret already known, the
  missing 7th share is deterministically REDUNDANT (just re-encodes the known Questions onion), zero
  independent information. 2012 terminus went private per-solver (individual RSA modulus) past the
  email gate; no public "7 final images" terminal page exists in primary sources.
- **AN-END hash->address derivation:** author left it UNSPECIFIED. Exact text = "WITHIN THE DEEP WEB
  THERE EXISTS A PAGE THAT HASHES TO [512-bit digest] IT IS THE DUTY OF EUERY PILGRIM TO SEEK OUT
  THIS PAGE" — a PREIMAGE/content-address instruction (find the page whose SHA-512 = x), NOT a
  derivation. No base-encoding/char-count rule anywhere in authentic Cicada text. gy3hoy5...base32 =
  debunked modern fabrication (already ledger:119 / CAMPAIGN-XIII).

## Data-provenance red-team (iter 5, 2026-07-29) — DATA CLEAN, one SCOPE gap reopened
Attacked the DATA behind every null (is the ciphertext/hash/corpus faithful to primary source?).
- **AN-END digest = clean bill-of-health:** the 128-hex `36367763...c2a8b4` is nibble-identical
  across 5+ independent witnesses (primary image 56.jpg, solved_plaintext.txt, scream314,
  tweqx/3301-hash-alarm, Boxentriq); 0 divergent nibbles. Verified it is printed LITERAL Latin hex
  on the page (never a cipher output) → all 1572+ preimage nulls ran against the CORRECT target.
- **Runic ciphertext 0-54 = clean:** 4-witness char-level diff (krisyotam vs remlong vs scream314 vs
  relikd). All 13 rune substitutions + 8 length mismatches trace to the REMLONG witness's errors, NONE
  to ours; the lone 2-2 tiebreak (p24 idx172 aesc-vs-ac) decided FOR krisyotam by direct relikd
  p24.jpg read. Correction to a prior note: os/ac/aesc (7/97/101) are NOT equal-value so a swap WOULD
  matter — but no such swap is in our text.
- **Solved corpus = provenance-tagged:** the 2013 hash blocks + 2014 magic-square posts are
  PGP-SIGNED under key 0x181F01E57A35090F (self-authenticating, not solver output); LP1/AN-END/PARABLE
  English is community-deciphered but the AN-END hash appears as literal transcribed hex. Retrieval-
  chain grammar traces to held primary captures, not wiki narrative.
- **REOPENED (scope-of-null, not data):** the AN-END hash ALGORITHM is UNSOURCED. The page says only
  "HASHES TO x"; primary source (Uncovering-Cicada PAGE_56) states verbatim "algorithm not known,
  candidates SHA-512 / BLAKE-512 / BLAKE2b." The preimage battery covered SHA-2/SHA-3/BLAKE2/original-
  BLAKE but NEVER **Skein-512-512** (itself a SHA-3 finalist), **Whirlpool**, or **Streebog-512**
  (GOST R 34.11-2012). The blake_closure "last untested hash family / COMPLETE" verdict is therefore
  unsound for the wider 512-bit space. FIX = run the whole-file preimage gate under those 3 digests
  (KAT-validated) vs every held blob + candidate object; a hit means the AN-END page is a HELD object
  and the archival-loss verdict collapses. Scheduled into loop iter 6 as the mechanical prerequisite.

## Lateral-field transplant (iter 6, 2026-07-29) — hash gap CLOSED; 3 fields harden OTP
Imported unrelated-field methods (fields the cipher lanes never used) to pages 0-54.
- **Reopened preimage gate CLOSED:** Skein-512-512 + Whirlpool + Streebog-512, each KAT-validated
  (Whirlpool 5/5 ISO 10118-3, Skein 2/2 v1.3, Streebog RFC6986), whole-file over every held blob +
  internal candidate set, 2658 byte/digest-orientation combos = CLEAN NULL. The AN-END target
  36367763...c2a8b4 is now unsourced to any held object across SHA-2/SHA-3/BLAKE/BLAKE2/shake +
  Skein/Whirlpool/Streebog. The iter-5 scope gap is closed; archival-loss verdict hardened.
- **MDL / compression-distance (info-theory) NULL:** 0-54 packs to 7868B = Shannon floor 7867.5B
  (exactly incompressible) → NOT an algorithmically-generated pad (hash-chain/PRNG would compress).
  The lone order-1 entropy dip (z=-14.6) decomposes to ONE cause: doubled-rune suppression ratio
  0.19, which MATCHES known-plaintext PARABLE (0.147) and NOT a pad (~1.0) → an English-phonotactic
  fingerprint, independent re-confirmation that English plaintext exists under 0-54.
- **Bioinformatics approximate-repeat finder (BLAST seed-and-extend, k<=3 mismatch, g<=2 indel)
  NULL:** one 6-mer repeat, zero at w>=7, longest gapped approx repeat only 7 runes — at/below the
  random 29-ary floor (sensitivity validated on a planted length-14 repeat). FALSIFIES the
  filter-induced gapped-keystream-desync hypothesis (campaign-14 flagged blind spot).
- **Word-length typology — FALSE POSITIVE, retracted:** an agent claimed an English clause-position
  length signature (z=-8); the critic reproduced z=-7.94 but disqualified it: the effect is driven by
  the '/' LINE-WRAP separator (edge-int -0.748) not the grammatical '.' clause boundary (-0.234), and
  its SIGN is OPPOSITE to English (English clause-last words LONG +0.476; cipher clause-last SHORT
  3.58). It is line-typography, NOT recoverable plaintext. Does NOT reopen message-existence; do not
  build crib-dragging on it.
- **Surviving positive:** anti-doubling fingerprint (English present, but it constrains the PAD, not
  the message). Feeds iter-7's plaintext-blind pad-restoration oracle.
- **iter-7 pad-restoration oracle (game-theorist) — NULL, and it CORRECTS the anti-doubling claim
  above.** Built a plaintext-BLIND oracle (doubling ratio D + PARABLE-learned bigram plausibility P)
  and VALIDATED it: on synthetic English-in-runes enciphered with the KNOWN AN-END phi(prime)
  generator, subtracting the correct keystream recovers English on both metrics (D=0.699==English,
  P=0.398) while every wrong/random keystream fails the P channel (~0.09 floor) — the oracle
  discriminates a correct pad from a wrong one with no language model. SWEEP of the demonstrated
  generator family {prime(n), totient(n), phi(prime)=AN-END re-seeded, Fibonacci, golden} × add/sub/
  Beaufort × strides{1,2,3} × offsets{0..39} = 1800 configs subtracted from real 0-54: **ZERO
  residuals land in the English band**; every generator RAISES D from 0.19 toward the random-control
  band (0.83–1.25), i.e. injects doublets rather than restoring English. CORRECTION: the prior
  "PARABLE English doubling = 0.147 ≈ 0-54's 0.19 → English survives" is small-sample noise (PARABLE
  is 95 runes / 1 doublet → D=0.309; a large-N quadgram English-in-runes reference has D=0.699). The
  0-54 baseline D=0.19 is BELOW the English band and its bigram plausibility P=0.095 sits at the
  RANDOM floor — the low doubling is doublet-SUPPRESSION intrinsic to the cipher mechanism (matches
  Campaign IV's diagonal doublet deficit), NOT surviving English phonotactics. The
  self-contained-deterministic-generator restoration hypothesis is FALSIFIED for the demonstrated
  family. See `analysis/recon/i7_oracle/` (sweep.py, RESULTS.txt).

## Game-theorist: plaintext-blind pad-restoration oracle (iter 7, 2026-07-29) — NULL + a CORRECTION
Hypothesis (from Cicada's recruiter payoff structure): 0-54's pad is a self-contained DETERMINISTIC
generator seeded by a taught constant (not a true OTP). Tested with a plaintext-BLIND oracle: subtract
candidate keystream, measure residual doubling-ratio D + rune-bigram-plausibility P (no language model).
- **Oracle VALIDATED:** on synthetic English-in-runes enciphered with the known AN-END phi(prime)
  generator, subtracting the CORRECT keystream recovered English on the P channel (P=0.398) while every
  wrong/random keystream collapsed to the P~0.08-0.10 floor. D alone is insufficient (prime(n)
  coincidentally hits D=0.699); P carries the decision. Model-free discrimination confirmed.
- **Sweep NULL:** 0 of 1800 continuous configs + 0 of 16 per-segment-reset cells (reset at %/./ '/')
  land a residual in the English band. Every deterministic generator {prime, totient, phi(prime),
  Fibonacci, golden} x {add,sub,Beaufort} x strides x offsets pushes D the WRONG way — UP from raw 0.19
  toward the random band (0.83-1.25), INJECTING doublets rather than restoring English. The
  constant-derived-generator hypothesis is FALSIFIED for the sanctified/demonstrated family.
- **CORRECTION to iter-6:** the "anti-doubling = English phonotactics survive" positive is FALSIFIED.
  PARABLE's 0.147 was 95-rune sample noise; large-N English-in-runes has D~0.699 (English DOUBLES).
  0-54's D=0.19 is BELOW the English band and its bigram-plausibility P=0.095 is at the RANDOM floor.
  So the low doubling is intrinsic cipher doublet-SUPPRESSION (Campaign IV diagonal deficit ~0.66% vs
  3.45%), NOT surviving English. Message-existence is back to UNDECIDABLE (iter-2 stands).
- **Surviving structural handle:** the correct model must REPRODUCE the 0.66%-vs-3.45% doublet deficit
  as an OUTPUT statistic while yielding bigram-plausible plaintext — a no-repeat/doublet-avoiding output
  constraint over the (sealed) additive core. Constant audit: only prime-stream + (prime-1)-stream are
  ever the actual deterministic pad on solved pages; no solved key is external. (Repro analysis/recon/
  i7_oracle/, i7_oracle_reset/, i7_constants/.)

## iter-8 — DEVIL'S-ADVOCATE (premise b): glyph->index MAPPING / alphabet-ordering attack
- **Premise attacked:** "the 29-symbol glyph->index mapping (alphabet order) is right." If the raw
  0-54 glyphs were plaintext under a WRONG symbol->index labeling (a monoalphabetic relabeling of GP),
  NO decryption would be needed — only re-ordering the alphabet. Monoalphabetic substitution preserves
  bigram structure, so SOME permutation of the 29 symbols would lift an English-bigram score off the
  floor. Reused the i7-scale plaintext-blind bigram instrument (P) + added log-bigram fitness (F).
- **Method:** remap raw 0-54 under 6 principled orderings (standard GP / futhorc canonical / prime-value
  / reverse / atbash / frequency-matched-to-English), plus a FULL 40-restart monoalphabetic hill-climb
  over all 29! orderings (the textbook solver that WOULD recover English-under-a-permutation if it
  existed). Controls: 500 random permutations (null band) + hill-climb run on pure random noise.
- **Result NULL / mapping is FINE.** Instrument anchors (tight top-60 LEGAL, i7 scale): English-in-GP
  P=0.465; raw-0-54 (identity) P=0.074; random P=0.072 — the raw stream sits ON the random floor,
  the full English band away. None of the 6 named orderings moves it (all ~0.47 on the loose LEGAL,
  all at floor on the tight one; freq-match's 100th-pctl is a 0.488-vs-0.482 non-signal). The
  exhaustive hill-climb reached only F=-6.026 vs the English target F=-2.938 — and the DECISIVE control:
  climbing on pure random noise reached F=-6.017, i.e. the raw-stream climb gain is 100% overfitting,
  identical to noise. Best remapped output is gibberish ("THAEEOBDGNATHWEOHRCTD...").
- **Conclusion:** the alphabet ORDERING is not the lock. A wrong monoalphabetic label would have been
  trivially recovered by the bigram climb; it wasn't. The stream is bigram-flat like a properly
  ENCIPHERED text, consistent with the sealed additive-core frontier — substance is hidden by
  encryption, not by a mislabeled alphabet. Premise (b) alphabet-order variant FALSIFIED.
  (Repro analysis/recon/i8_mapping/i8_mapping.py, i8_results.json.)

## Devil's-advocate believer: 4 artifact premises audited (iter 8, 2026-07-29) — ALL CLEAN
Assumed LP2 IS solvable; attacked the never-audited ARTIFACT premises (not sealed cipher lanes).
- **Alphabet-ORDER / glyph-mapping sweep (premise b) NULL:** no 29-symbol reordering lifts raw-0-54
  bigram-plausibility off the floor (identity P=0.074, random P=0.072, English-in-GP P=0.465). The
  monoalphabetic hill-climb — which WOULD recover English under any wrong ordering — reached F=-6.026,
  IDENTICAL to climbing pure random noise (F=-6.017) → 100% overfit. Stream is bigram-flat like
  properly enciphered text; substance hidden by encryption, not a mislabeled alphabet.
- **Transcription common-origin re-derivation (premise a) CLEAN:** krisyotam and relikd are
  CHARACTER-FOR-CHARACTER IDENTICAL over the full 12,956-rune overlap (first divergence: None); kris's
  180-rune surplus = the unsolved tail relikd truncates; the 40-55 count divergence is page-boundary
  bookkeeping that cancels in the concatenated stream. GP table matches canonical futhorc on all 29
  entries; the mapping is FALSIFIABLY correct (unique labeling under which BOTH solved pages read
  English — every confusable swap corrupts PARABLE; the 7 rare runes PARABLE lacks are anchored by
  AN-END). 29/29 glyph labels plaintext-verified.
- **Image stego + external-solve (premise d) NULL:** DCT-LSB shows natural coefficient-parity bias on
  every LP2 page (not flattened; working OutGuess positive control detected at chi2=47940); PNG-LSB 0
  anomalous planes across 461 PNGs×8×3; trailer scan 0 bytes after EOI on all 56 pages. No external
  solve survives the 3301-PGP gate (one editable-Fandom Solana-token self-claim fails it like Schoenberger).
- **VERDICT: closed-frontier verdict MAXIMALLY HARDENED.** Residual unrun levers (all low-prior):
  (b') 29-rune INVENTORY cardinality (a glyph that's really two, or two that are one variant — NOT
  detectable by the alphabet-ORDER attack, and the exact fingerprint that would create the doublet
  deficit); pixel-level OCR re-derivation from the 57 relikd JPGs (catches a common-origin READING
  error both Unicode witnesses share); the doublet deficit used as a FORWARD distributional constraint.

## Contrarian restart: 29-rune inventory + doublet-deficit forward-constraint (iter 9, 2026-07-29)
Tested whether the doublet deficit is a rune-inventory MISCOUNT (two glyphs = one symbol → doublets
miscounted). REFUTED three independent ways + produced two positive results.
- **Inventory cardinality = 29 CORRECT (premise b' eliminated):** every confusable-pair MERGE lands in
  the random-merge control band (0.85-0.98% doublet, P at floor); closes only ~10% of the 0.66→3.45 gap
  (pure 29→28 arithmetic). Cross-adjacency ratios at chance for all 7 confusable pairs (a real scribal
  variant would spike ONE pair >>1). The deficit is UNIFORM across all 29 runes (per-glyph error would
  suppress ONE, leaving 28 at ~1.0x). No off-diagonal pair absorbs hidden doublets. OCR self-control
  passed; p0 line-diff = ZERO disagreements; runes are a consistent digital font (no scribal variation).
- **AUTOKEY POSITIVELY REFUTED (upgrade from conditional null):** profiling by difference d=(b-a) mod 29,
  only d=0 is an outlier (0.180x, z=-17.25 vs shuffle); the 28 nonzero diagonals are FLAT (cv=0.061,
  chi 35.4<40). Under ciphertext-autokey each diagonal would equal a distinct plaintext-rune frequency
  (lumpy, cv~1.0). The flatness POSITIVELY excludes autokey — stronger than prior "matches rate, fails
  to decrypt."
- **CONSTRUCTION CLASS PINNED:** forward simulation — only a SOFT ANTI-REPEAT REWRITE (p_keep~0.18) over
  a MEMORYLESS base reproduces the observed 0.622% (memoryless OTP 3.43%, autokey 3.37%, first-diff
  3.52%, hard anti-repeat 0.00%). Residual 60 survivors uniform over value + positionally flat.
  Repro: analysis/recon/i9_inventory/, i9_deficit/, i9_ocr/.
- **CRITIC VERDICT: internal solve frontier EXHAUSTED — diminishing-returns hardening, not solve paths.**
  ⚠️ **Superseded 2026-08-19 — this was false when written.** RECON-A item **B-04** (the derived-key
  dictionary) was an *internal, ciphertext-only* lane marked `never-run`, and 16 further RECON-A items
  were `never-run` at the same date. See the correction block at the end of this section.
  Loop pivots to goal 2 (creator attribution); the soft-anti-repeat-over-memoryless construction is now
  a candidate TECHNIQUE fingerprint for attribution.

## Final pass: T2/T3 blobs, Smirnov-rewrite, key-location (iter 11, 2026-07-29) — ALL NULL
Last substantive pass before wind-down. Nothing survived.
- **T2/T3 opaque blobs — no author-side crypto artifact:** both statistically uniform-random
  (T2 entropy 7.978 chi2 226; T3 7.938 chi2 278; T3==folly==wisdom md5 0c7d18e8). NO OpenPGP (T2 byte0
  0x40 bit7-clear = not a packet header; T3 byte0 0xbf = invalid packet chain), NO RSA modulus / DER /
  ASCII-armor, NOT compressed/base-N/container. OTP-fit fails (7524B/3368B = 59.4%/26.6% of 12670 runes,
  mod-29 chi2 41.8/24.5 n.s.). T2 = OutGuess wrong-seed keystream artifact. The last physical hiding
  place for an author identity artifact is EMPTY.
- **Smirnov-rewrite decode RETIRED:** gate-validated (un-bump restored a synthetic Smirnov-rewritten
  sample P 0.202->1.000; wrong ordering 0.106), real sweep clean null — best of 116 orderings P=0.107 ==
  random-Smirnov control MAX (mean 0.098/p95 0.103). Un-bumping the real ciphertext pushes doubling D
  0.19->~1.05 (destroys structure into randomness). The 'deterministic Smirnov rewrite over a linear
  ordering' sub-hypothesis is dead; anti-repeat = SOFT REJECTION-SAMPLING over an EXTERNAL pad.
- **Key-location = UNPUBLISHED-BY-DESIGN:** author-intent enumeration — the pad's most-consistent home is
  private delivery to vetted 2014 winners (privacy-ideological collective, OTP chosen so brute force is
  pointless), NOT a public page. Pages 0-54 were onion7's terminal deliverable with no key; thematic
  pointers (mayfly/ephemeral=OTP, koan 'seek within'=gated-not-published) confirm. LP2 is
  unsolvable-BY-DESIGN, not unsolved-by-effort.
- **LOOP TERMINUS:** both frontiers exhausted; further rotation re-derives these conclusions. Wind down
  to synthesis (see FINAL-SYNTHESIS.md).

> ### ⚠️ SUPERSEDED 2026-08-19 — this whole iter-11 block reads more finally than the evidence allows
>
> Three statements above were written on **2026-07-29** and are now known to be wrong or overstated.
> They are kept because the reasoning that produced them is still worth reading, but **do not treat
> them as instructions**:
>
> | line | said | actually |
> |---|---|---|
> | *"internal solve frontier EXHAUSTED"* | no internal lane remained | **False.** RECON-A item **B-04** (the derived-key dictionary) was an *internal, ciphertext-only* lane, was marked `never-run`, and was not run until Round 13 — three weeks after this line was written. 16 further RECON-A items were `never-run` at the time. |
> | *"LP2 is unsolvable-BY-DESIGN, not unsolved-by-effort"* | settled | **Retracted.** Round 12 D3: the ciphertext cannot separate a true external pad from a short-seed *derived* keystream, which is finite and brute-forceable. The supported claim is **OTP-class**. |
> | *"LOOP TERMINUS … further rotation re-derives these conclusions. Wind down"* | stop | **Wrong as an instruction.** Rounds 12–15 each opened lanes this block asserted did not exist, and Round 12's D3 found the error above precisely *by* rotating again. |
>
> **The distinction that matters for anyone starting fresh work here:** a *coverage bound* ("swept
> 2,165 seeds × 16 generators, best −6.185 against a −5.5 bar") is a fact that saves you from
> repeating a sweep. A *terminal verdict* ("exhausted", "wind down") is a mood, and this repository
> has now been wrong with that mood twice. **Publish bounds; distrust terminals — including these.**

## Round 9/10 — multi-lens armada (2026-08-11 → 17)

A 22-lens wide re-attack, pre-registered per lens (positive control + size-matched null).
**Zero hits.** Full synthesis: `analysis/round10/SYNTHESIS.md`. New eliminations:

- **Plaintext/word channel — NULL.** "words are the map" (L2, 9 readings), "meaning is the road"
  (L3, gematria-sum T1–T5), "numbers are the direction" (R9-DIRECTION, 2,670 positional reads,
  real z=−0.40), and contiguous-passage-in-extended-corpus (L4-skeleton, 224 texts / 22.6M words,
  best 22.7% match z=−1.03 vs a ≥60%/z≥10 bar) all sit inside their nulls. The 2016 hint's three
  clauses are now each tested and dead.
- **Keystream/pad channel — NULL.** 32-bit PRNG seed (L5, 0 hits on covered space; threshold
  proven invalid at full scale → parked, not "unfinished"); finite-state generator / reuse
  (L9-randomness, linear complexity = n/2 exactly, inside anti-repeat control range); short-key
  hand-Vigenère k=4–12 (B2, S1-FAIL — survives only k≥64, out of scope); page-local semantic keys
  (B3, 0 hits / 168k crib readouts); composed key W⊕G (B5, margin +0.064 vs +0.50); artifact-string
  keys under the hand toolkit (B1, doublet z=−14.4 vs the author's OWN output).
- **Non-English / machine plaintext — NULL (B6).** Language-agnostic detectors real z=+1.35 vs a
  +3.0 bar; note the v2-onion base32 body is information-theoretically undetectable (random in
  random) — a permanent, principled blind spot, not a lead.
- **External / provenance — NULL.** SOTA watch (L7, 25 web ops, last verified 3301 msg still
  2017-04-04); community-archive key claims (L6, 0/109,917 Discord msgs clear the "3301 gave
  insiders CIPHER MATERIAL" bar — the 2 "insider" hits are the *public* Gematria Primus); sourced
  primary statement about the pad (L8, 0 of {liber primus, key, pad, gematria, 7A35090F} in ~264k
  chars of Schoenberger court filings — court-records source class clean-negative).
- **Transcription — canon reconfirmed a 4th, independent way (R9-TEMPLATE).** Label-free glyph
  clustering (NOT canon-trained) → 96.93% agreement, clean 29→29 bijection, **no reopener**.
  Bounded: 38.4% of lines glyph-diffable; the OTP pages are where the read is weakest.

**Two prior claims CORRECTED (supersede, per below):**
- *"Flat IoC forces a full-length key"* → **false** (B4/G2): smallest IoC-invisible period at
  N=12,956 is p*≈400. The OTP conclusion rests on the DOUBLET argument, not IoC.
- *"LP2 is an external one-time pad"* → **OTP-class**, one member of a ciphertext-indistinguishability
  class (B4/G4–G5): a SHA-256 counter-mode derived key + filter and ciphertext-autokey over flat
  non-English plaintext both pass the full battery inside the pad model's band (no statistic
  separates them at |z|>2.93).

**Doublet-deficit discriminating power PINNED (B4/G3 + B1 vs RECON-B/B-16):** the deficit (0.664%,
floor ~~1.50%~~ **0.972%**) excludes *rigid* plaintext-independent keys;

> **⚠️ Floor corrected 2026-08-26 (Round 19 T3; the 1.50% figure was already retired by Round 18
> L7 §C.2 and never propagated here).** The plaintext-independent floor is **not** 1.50%. KJV
> measures **1.386%**, and the *binding* — most permissive — register is **German at 0.972%**. So
> the real margin over the observed 0.663836% is **1.46x, not 2.26x**. Nothing flips, but every
> "how much headroom does the doublet argument have" claim computed from 1.50% is overstated by
> roughly a third. `analysis/round19/T3/RESULTS.md`.
>
> **And the sensitivity is now measured rather than assumed** (T3, the first time this was asked).
> Against the 0.972% floor the deficit survives **k = 714** uniform random transcription errors
> (median), **k = 20** only under an adversary who gets 2 doublets per rune — and **never** under
> the actual O/A/AE process: flipping all 450 located disagreements reaches 0.795%, and
> adversarially relabelling the **entire 1,385-rune O/A/AE family** reaches only **1.4357%**,
> below every English and Latin floor. **No O/A/AE confusion, however malicious, can carry this
> ciphertext into the English band.**
>
> Round 19 T1 then read those 450 with an instrument scoring **100.0000% (180/180)** on the
> decryption-proven control pages and found **450/450 agree with canon**, and T2 bounded length
> errors at **<=1 insertion and <=1 deletion at 95% confidence** over 13,121 positions. The
> transcription is **not** the blocker, from three independent directions. it carries NO discrimination once the soft
anti-repeat rewrite is the mechanism (the filter sets the rate) — which is exactly why the
skip/anti-repeat-aware decoders (Campaign XVIII + every B-lane) are the ones that exclude the rest,
to the audited limit of their power.

**Genuinely-new untested INPUT (PA-3), do-not-mistake-for-a-lead-strength:** the author's own ~4 MB
binary pads from the 2013 CicadaOS (`DATA/_560.*`, `761.mp3`⊕`twitter.txt`) — never fed under the
skip-aware decoder. Not held in-repo; needs fetching. Highest-prior remaining input, low absolute prior.

**Instrument caveats (PA-2), carry forward:** R9-DIRECTION lacked a positive control; Campaign XVIII's
FP ceiling was computed at ~400 trials vs 1e7–1e9-trial sweeps (realistic confirm-margin ~0.25, not
~1.3) — any new lane scoring near threshold MUST recompute its FP ceiling at its own N.

## Round 11 — the NUMBER CHANNEL armada (2026-08-17)

Followed the signed hints literally ("the primes are sacred", "either the words or their
numbers", "their numbers are the direction"): every prior exclusion lived on the mod-29 LETTER
stream, so this round attacked the VALUE channel (arithmetic on raw prime magnitudes, in Z,
outside the group where everything was proven) + the two physical channels never transcribed.
Instrument `analysis/round11/lib_numchannel.py`, gated PASS. **7 lenses, ALL NEGATIVE, ALL
positive controls PASSED, 0 hits** (true negatives, not blind scans). Full: `analysis/round11/SYNTHESIS.md`.

- **N1 cumulative-gematria FEEDBACK autokey** (the class the verdict called "open, unbounded")
  — NULL. 48 configs (PT/CT feedback x f{mod29,totient,digitsum} x sign x direction x
  reset/continuous), best -7.438 vs null_max -7.446. Controls recovered PT- and CT-feedback
  plants exactly. First control-validated null on this class.
- **N2 prime-gap / prime-index as data** — NULL, best -6.951 vs -6.901. (prime_gap has only 5
  distinct values = low-entropy; printable-ratio 1.0 is a mapping artifact.)
- **N3 whole-book / segments as number-theoretic objects** — NULL and ANTI-special: 0 primes,
  0 perfect powers, 0 Mersenne-ish, 0 notable bit-lengths across 55 segments; real structure
  total 0 vs null mean 0.125 (LESS coincidence than random). Whole-book prime-concat = 86,084
  bits, no landmark, byte-printable 0.367 = random baseline. Control 11/11 (Mersenne/RSA/perfect-power).
  Kills the "sacred prime" intuition at book scale (already dead at pp49-51 scale).
- **N4 digit-plane separation** (bases 3/5/7/10) — NULL, best -5.728 vs -5.722.
- **N5 totient-ladder escalation** (phi(phi(p)), Carmichael lambda, totient-of-running-sum) —
  NULL, best -6.667 vs -6.722. Control reproduced AN END via phi(prime).
- **S1 interrupter-position channel** (458 F-runes / 457 gaps) — NULL, best -5.994 vs -5.997;
  control recovered a planted gap-message (sep 2.26).
- **S2 separator/ornament channel** — NULL, and RESOLVES the RECON-A "ornaments never read"
  flag: the separators are TYPOGRAPHY (mean run before '/'=2.39 line-wrap, '.'=4.13 sentence,
  '-'=3.96 word; var ratio 0.307), not a hidden payload. Controls (ternary+binary) recovered plants.

NET: the hint-literal number channel — the most-cited "surely they meant the primes" intuition
in the whole mystery — is now a measured, control-validated NEGATIVE. Verdict tightened, not
reopened. Only roadmap residue left is external/low-prior (PA-3 binary pads under skip-aware
decode; dense-OTP re-segmentation) — inputs/imaging, not more transforms of the held stream.
~~Do NOT re-run any Round-11 lens.~~ **REOPEN NOTE (R36 audit, 2026-10-30):** the Round 11 scores are English quadgram scores through `lib_numchannel` and the legacy skip beam; they are English-only, legacy-decoder bounds. Now indexed as ledger rows `R11-N1..N5-NUMBER-CHANNEL`, `R11-S1-NUMBER-CHANNEL`, `R11-S2-NUMBER-CHANNEL` (status `measured`). Reopen under beam_v3 + pf_v4 + the 12-register panel: cheap (minutes to about 1 h, a few hundred decodes).

---

## Round 17 — THE PUBLIC PAD (2026-08-19/20)

> _Renumbered 2026-08-25. This round was written as "Round 16" and so was the
> derived-keystream armada of 2026-08-23 (indexed above), by two sessions working in
> parallel. The armada published first and keeps the number; the public pad is Round 17
> and its folder moved to `analysis/round17/`._

Full synthesis: `analysis/round17/SYNTHESIS.md`. Pre-registration: `analysis/round17/PREREG.md`.
Five lanes, **zero hits**, ≈**14.5 × 10⁹ offsets scored** (≈8.4 × 10⁹ effective after each lane's
own measured prefilter-survival discount). Every lane's planted control recovered at 100% of
runes; every best score sits inside or below its own null band; `threshold_for()` at each lane's
true trial count is **stricter** than the fixed −5.5 bar in all four sweeps, so no verdict here
depends on which bar is used.

**The gap it attacked.** The keystream taxonomy had two branches — short-seed *derived* (being
swept) and *private pad* (closed) — and the seed census folded everything else into the second
with one sentence repeated in three places: *"`/dev/urandom`, a hardware RNG, **random.org**, or
physical dice … nothing can touch it."* That merges **no seed** with **no record**. Dice and
`/dev/urandom` have both; random.org, NIST's Beacon, a blockchain and a printed random-number
table are seedless **and permanently public** — a third branch, enumerable, never swept.

| Lane | Pad family | Offsets | Best | Bar | Result |
|---|---|---|---|---|---|
| **P0** | A1's CicadaOS blobs, re-swept densely (A1 walked 8 offsets per variant) | 3,911,819,734 | −6.769 | −5.500 | **NEGATIVE** |
| **P1** | Bitcoin block hashes / merkle roots / nonces / timestamps, heights 0–303,726, both byte orders | 1,389,182,016 | −6.802 | −5.500 | **NEGATIVE** |
| **P2** | NIST Randomness Beacon v1 (2013-09-05 →) + RANDOM.ORG daily archives | 3,464,597,548 | −6.811 | −5.500 | **NEGATIVE** |
| **P3** | RAND *A Million Random Digits* + 3301's own published bytes (PGP signature packets, keys, hash blocks, onion addresses, page JPEGs) | 5,757,316,748 | −5.679 | −5.500 | **NEGATIVE** |
| **P4** | Filter fingerprint — register item **D-01**, machine vs hand | — | — | — | **MACHINE** |

### Three corrections, which are the actual output of this round

1. **`CENSUS.md:87-94` / `PARKED.md:273-278` / this ledger's `random.org` line are partly wrong.**
   random.org has published a 1 MiB true-random file **every day since 2006-03-11** (7,395 files).
   Lane P2 fetched **153 of them (2013-09 → 2014-01) and verified 153/153 against the published
   MD5s**. NIST Beacon v1 still serves the 2013 era via its legacy endpoint (v2 cannot — it clamps
   to 2018-07-23). ANU QRNG and HotBits *are* genuinely unreachable, with cause. "Nothing can touch
   it" is now a **measured source table**, not an assertion. **Live and unswept: the Marsaglia
   Random Number CDROM (1995)** — 634,124,288 B, published SHA-256s, range-GET-able.
2. **`FINAL-SYNTHESIS.md:73-76` is refuted as stated** — the anti-repeat hardening was **not**
   applied by hand. Human-randomness models are excluded at **≥0.99 power**; pooled lag-2..8 bleed
   is **z = +0.65** (zero bleed, sign wrong for a human); the filter had **no per-line scope**
   (power 1.000 — 4/86 doublets cross a line, 4.65% vs a 4.58% base, where a calligrapher would
   leave ~22.9%). **Bound:** lag-1 suppression 80.75%, any lag-2..8 suppression above **1.70%**
   excluded at 95%. Honest residue, reported as UNDERPOWERED (0.110): a human eye applying *only*
   that rule to a machine pad is not separable, and cannot be in principle.
   ⇒ The pad came out of a **program or a file**, not a person. A human-key-prior joint decode
   should **not** be built. First independent confirmation of the beam's cipher model on real data.
3. **Two instrument defects, found by lanes auditing each other.** (a) `max_skip=3` is underpowered
   on pads with **constant byte runs** — P1's control failed on its real pad (6/8 plants; display-order
   block hashes are 18.4% zero bytes), fixed at ms=8 (60/60). P0 and P2 then *measured* that it does
   **not** bite on high-entropy pads (P0: 91/91 rows bit-identical, max |Δ| = 0.000000) and explained
   why — the beam's skip *validity* test binds, not the budget. (b) `ks_hexchars` silently dropped
   the digits 0–9, so it swept the **A–F subsequence** (36.8%) of hex text, not hex text; `ks_nibbles`
   added and every affected pad re-swept. Also: the round's flat ×0.625 survival discount is **not a
   constant** (measured 0.375–0.875, non-monotone in size) — every lane restated its effective
   coverage downward from its own measurement.

### Coverage bounds — read these, not the word NEGATIVE

- **P0** — 6 distinct blobs (`tmp_folly` ≡ `tmp_wisdom`), 196 configs, full cross product on
  `560.13`, plus `nibbles` and ms=8 passes. **Includes the 1,580,426-byte tail of `_560.00` that
  A1 provably never held** (four tail offsets reached the top 20, all in the −6.93/−6.96 noise
  band). A1's shuffle nulls reproduced exactly (−6.995, −7.037) ⇒ instrument comparable.
- **P1** — heights 0–303,726 verified contiguous (LP2 posted at height ~277,000), verified four
  ways including reassembling 80-byte headers and double-SHA256-ing back to the stored hash.
  **Not excluded:** non-contiguous selections (every-Nth, retarget blocks), other chains, txids,
  coinbase scriptSigs, chainwork.
- **P2** — 6 pads / 179,913,984 B / 96 configs; Beacon 2013-09-05 → 2013-11-13, RANDOM.ORG
  2013-09-01 → 2014-01-31.
- **P3** — 28 pads / 112.6 MB swept twice. **13 pads are shorter than ~13k keystream symbols** and
  were swept against the head window only — their negative means only "does not key the first
  25–400 runes". Only RAND was reachable for printed tables; no machine-readable Tippett /
  Kendall / Fisher–Yates exists.

**Do NOT re-run:** the four pad families above at the stated bounds. **Do run:** the Marsaglia
CDROM; register item **A-03** (haplography audit of the 86 doublet sites), which is now the
cheapest falsifier of P4's *positive* result — ~20 merged doublet neighbourhoods would move it.

---

## Rounds 29–30 (2026-09-28) — the "active attack" armadas: pivot off the ciphertext, onto the container

After Round 28 closed the runnable ciphertext residue, two armadas attacked the *artifacts, toolchain
and people* instead of the runes. All lanes control-gated; Round 30's 8 lanes were each adversarially
verified refute-by-default (none downgraded). Trust anchors green throughout; central `LEDGER.json`
162→171, unsound=0.

**Round 29 (`analysis/round29/`, 5 lanes):**
- **R29-L1 onion-image stego** — NEGATIVE. First real large-dictionary key-attack on onion1/2/3
  (4,013 Cicada keys × 3 imgs × 2 tools = 24,078 extractions), 0 hits. Correction: the chain was never
  actually key-attacked before; `dl_onion3.jpg` is a chapter divider, the runic page is **onion2**;
  prior "onion3 payload" == the keyless 1033 "Welcome" message. **Supersedes B-10.**
- **L2 blob cross-XOR** — NEGATIVE. No shared pad, no pad-over-known-plaintext. Only 3 artifacts are
  genuinely random: the 2.jpg stage04 payload, folly, canon_256.
- **L3 chroma bitstream** — NEGATIVE. Rune-107/229 interior red is a constant DC offset (decoration),
  not a modulated signal; can't carry bits.
- **L4 image forensics** — POSITIVE. 2014 LP master = Ghostscript/Artifex render at 400dpi; 2012 images
  a different libjpeg toolchain. Toolchain split identified.
- **L5 OSINT** — NEGATIVE/tightened. mruzuki (earliest keyserver actor) is a zero-footprint burner,
  resolved to a dead end.

**Round 30 (`analysis/round30/`, 8 lanes; `SYNTHESIS.md`):**
- **R30-A1 font** — NEGATIVE. Runes are a deterministic vector font (same rune byte-identical across
  pages); no glyph-variant selection channel.
- **R30-A2 sub-pixel** — NEGATIVE. No baseline/advance/kerning/jitter channel; ~2px threshold on 400dpi
  q92, nothing near it.
- **R30-A3 PDF forensics** — POSITIVE (measured). Embedded ICC byte-identical to **Ghostscript 9.06
  Artifex srgb.icc** (MD5 e409cef13cd06f6b371f6cddc8e31fcf) → toolchain narrowed to GS ~~9.04–9.14~~ → 9.05–9.14 (render level, R34-S1: 9.04 ships the e409cef1 srgb.icc file, which was R18-L1's evidence, but its jpeg device does not embed it; 9.05 first does; one synthetic page, gcc-15 build, no pin inside 9.05–9.14) (9.00–9.02 measured non-matching; 9.03 unmeasured; 9.15–9.21 byte-identical but post-date the May-2014 dump).
  Process-attribution only.
- **R30-B1 blob crypto** — NEGATIVE. External-key symmetric battery (AES/RC4/Blowfish/DES/3DES × ~37
  Cicada-derivable keys) on the 3 random blobs: 0 hits. Extends OTP-class closure to keyed external ciphers.
- **R30-B2 RSA/GPG** — NEGATIVE. canon_256/folly/2.jpg carry no RSA modulus/ciphertext or OpenPGP structure.
- **R30-C1 art attribution** — NEGATIVE. No attributable hand; processed public-domain imagery + generic
  cipher-navigation line work.
- **R30-D1 ledger audit** — AUDIT. Soundness holds; 2 bookkeeping gaps fixed (B-10 discharged, onion3 mislabel).
- **R30-E1 render-reopen** — POSITIVE (measured). 6 contested pp49-51 bytes resolved from the 400dpi render
  to exactly the reading canon_256 already held → **canon_256 unchanged**, decpref variant refuted, open item CLOSED.

**Net:** OTP-class verdict UNCHANGED and reinforced. The only genuinely-new live threads are OFF-repo:
recover the source PDF/PS (names the `/BaseFont` typeface + exposes TJ kerning), pin the exact GS release,
close art attribution via reverse-image/Wayback. Do NOT re-run any R29/R30 lane.

**Closeout (coordinator, 2026-10-30):**
- **R35-B1** bash 4.2 LP64 + ILP32 auto-seed orbits, 77,594,624 seeds each, fraction 1.000, pf_v4 (m=24, k≤2) screen →
  69,017 / 69,104 survivors decoded by beam_v3 under keyskip1 + keyskip2 (276,242 rows persisted); natural-rate control
  96 plants: 93/96 recovered, the 3 misses all at the prefilter; 0 flagged, 0 near-miss; best 7.068 (seed 1354603465,
  keyskip2) vs 8.058 actual-N / 9.034 declared-N. NEGATIVE, bounded, **reach 0.95–0.99 per register** (pf_v4 natural
  power × v3 recovery 1.00). Not covered: ≥3 skips in a head, heads past 24, `free`, L=31, ILP32/PHP plant power.
- **R35-I3** pre-registered linear D5c m_NV = 0.055·L FAILS at every tested length on two new keys (L=150 catch 0.853;
  L=300 NV-only FR 0.158; L=400 NV-only FR 0.41; HALFVOWEL genuine rejected wholesale; HALFVOWEL-argmax hallucinations
  0/30 caught by D5c-as-written). Rule retired; SEAL_PASS=false.

## Round 34 — CLOSE THE LOOP (2026-10-29/30)

Seven lanes + a Vercel sandbox; write-up `analysis/round34/SYNTHESIS.md`; rows `R34-*` in `LEDGER.json`. **No survivor.**
- **R34-B1** bash 4.2 `$RANDOM` auto-seed orbit, LP64 + ILP32, **77,594,624 seeds each, fraction 1.000**, pf_v3 head screen
  (lse, m=20, FPR ≈1e-3) → 81,414 / 80,985 survivors decoded by beam_v3 under keyskip1 + keyskip2; PHP ≤7.0 `mt_rand`
  prior-dense 48,036 (full) + uniform 2,621,440 per cell (0.061 % of 2³²). Bars: observed R34-I1 Gumbel null. 0 flagged,
  0 near-miss; best 7.068 (seed 1354603465, keyskip2 — the R32/R33 near-miss) vs 8.118 actual-N / 9.034 declared-N.
  NEGATIVE, bounded. **Orbit-level reach ≈0.65–0.70:** the screen is not skip-aware (R34-X1). Not covered: with-skip heads,
  `free`, L=31, PHP tails, other bash versions.
- **R34-I1** observed v3 null: 40 k draws at L=31/120, fewer at 240/400; Gumbel conservative at L≤240; bars 9.24/9.03 at
  L=120, N=1e6; control fails at L=31 and `free` (no v3 claims there). The "not Gumbel" Q5 alarm was a z-scored-vs-raw
  like-for-like error (R34-X1).
- **R34-I2** register-aware head screen: 0.998 NOVOWEL on skip-free heads, **≈0.66 operative** (R34-X1: 37–51 % of
  true-key heads contain a skip; those pass at 0.19–0.34). R32-B1's 0.47 was not an artefact.
- **R34-I3** D5c recipe 1 calibrates at L=120/180/240/400 (`m_NV` 6.95/10.45/13.58/20.21 ≈ 0.055·L, post-hoc; L=400
  pass after a disclosed sample extension); recipe 2 dropped; SEAL_PASS=false; EN_HALFVOWEL hallucinations unprotected.
- **R34-S1** sandbox: grind27/28 compile clean, 4/4 resume tests on copies; S2 resume blocked only on
  `round19/I2/models/panel.npz` (sha 14a23d36…, absent everywhere); PHP 5.6.40 `mt_srand(1); mt_rand()` = 1244335972
  (40/40 vs `php_mt.py`); gs 9.04 ships the Artifex ICC but does not embed it, 9.05–9.14 do → **band 9.05–9.14**.
- **R34-P1 + coordinator** `canon_256.bin` ← `payload_resolved.bin` (idx 45/50/246) after re-feeding R16-KDF, R30-B1/B2
  canon legs, recon h1_index, campaign18 scripts, hash_hunt (none changed; R33-B1 had done B-04/E-01/E-02); superseded
  bytes kept; capsule manifest refreshed; `verify_capsule.py` CRLF-tolerant (13 → 2 INTACT-FAIL, the R32 substitute
  corpora). C-CANON-PAYLOAD-3BYTES → measured. Unmeasured: R30-B1 canon-as-key over T2/folly, R30-B2 folly/2.jpg legs.
- **R34-X1** R33-I2 "earned" relations STRUCK; capsule INTACT-FAIL settled; GS band applied.

Do NOT re-run any R34 lane as-is. Round 35: skip-tolerant screen → orbit re-screen; restore the R19 panel → S2 window.

> **R35-X1 correction to R34-B1 (2026-10-30, `analysis/round35/X1-redteam/RESULTS.md`):** the PHP prior-dense tier is **not**
> "decoded with no prefilter / reach ≈1.00" — only its 487 core seeds are unfiltered; 47,549 dense seeds went through pf_v3
> (reach ≈0.65–0.71 there too). The 38,223 s gap: 2,621,440 seeds is reached **at** t=38,223 s (1,966,080 at t=110 s); the
> laptop slept and consumed the 2,100 s cap, so the 0.061 % is a sleep artefact (the cap alone would have reached ≈1 %).
> `sweep_rows.jsonl` holds **PHP rows only** (26,050): the resumed invocation truncated the store, so the 324,798 bash
> decodes are not persisted (summary/log only). Verdict (NEGATIVE, bounded) and the 12-cell table stand.

## Round 40 — THE OTHER BASH VERSIONS, THE ENGLISH-ERA GRIDS AND THE 46 CELLS (2026-10-31)

Rows `R40-*` in `LEDGER.json` (B1 x4, B3 x4, C1 x18, I1, X1); `R36-O4-CLUE-COVERAGE` carries the cell moves (`x1_r40_cell_moves`). **Sandbox lanes S1/S2 were not run in Round 40** (the quota was locked until 2026-11-01 00:00 UTC); lane B2 (key offsets) was still sweeping at the audit and is neither filed nor audited. Full write-up `analysis/round40/X1-redteam/RESULTS.md`; every verdict is conditional on key space x transition model x register panel.
- **R40-B1** bash 4.0 / 4.1 `$RANDOM` auto-seed: negative by stream identity with the complete 4.2 sweeps (RANDOM blocks identical, zero branch only; 8 of 296 chunks re-executed, 2 again by X1); bash 3.2 (`pid + time(0)`, ANSI-C LCG; 76,237,568 seeds, full orbit) partially-run because the generator is source-derived and unverified against a binary; bash 5.1 non-PIE family (92,274,688 seeds, 4.3 % of the PIE orbit) negative, bounded. Best 7.098 vs 8.105; 0 flagged, 0 near-miss. X1 re-derived 20 values per version from the tarball sources and the live 5.3.9 binary.
- **R40-B3** the English-era SHA/HMAC/RC4/AES/ChaCha seed dictionary, the 534-secret KDF grid, the R17 P3 pad list (stated 0.476 % offset fraction) and the CicadaOS ISO pads (0.782 %) re-decoded under `keyskip1`+`keyskip2` on panel-R36 (plants EN_MODERN / EN_NOVOWEL / LATIN only): 0 flagged except one KDF rev-buffer cell (6.528 vs actual-N 6.342), adjudicated noise-crosser (coordinator; X1 concurs). X1 found the null12 bars mismatched to the survivors they judge (stored survivors median 2.8 vs null 2.33).
- **R40-C1** the 46 English-only / legacy-beam matrix cells: 11 readings re-scored (28,236 rows), 0 beam rows near a bar; cells 34 -> TRIED, 4 -> PARTIAL, 8 unchanged (one blocking premise, R14/R15 'code not committed', is false: it is under `archive/branches-2026`). R13 DIRECTION is filed `open`; X1's page- and region-scale matched nulls drop it below the near-miss rule.
- **R40-I1** the EN_MODERN-only controls of 17 rows re-planted in LATIN, GREEK, EN_NOVOWEL, HEBREW: every plant recovered except the R37-C3 L2-MAP per-page M1 family (EN_NOVOWEL 1/10, EN_MODERN 8/10; confirmed by X1 with fresh seeds).
- **R40-X1** FOUND-ERROR (all bounded, no stored negative flipped); `check_ceiling.py` PASS on the refreshed page.

## Round 39 — THE MEASURED CEILING (2026-10-31)

**Read first: [`MEASURED-CEILING.md`](MEASURED-CEILING.md)** (per family: what the panel-R36 instrument generation excludes, at what measured power, under which three conditionals, what re-opens it, and what is not excluded; `analysis/round39/P1-measured-ceiling/check_ceiling.py` fails CI on any claim without a ledger row). Rows `R39-*` in `LEDGER.json` (P1 audit, T1, C1, S1/S2 never-run, X1, I1); `R36-O4-CLUE-COVERAGE` carries the cell moves. Full write-up `analysis/round39/X1-redteam/RESULTS.md`.
- **R39-P1** MEASURED-CEILING.md written and checker-enforced; X1 corrected its register scope (14 strong-verdict lines had planted EN_MODERN only), 3 undisclosed post-data nulls, the Py2.7 `pair` / SHA-KDF / PHP power scopes and the section-3 omissions (Marsaglia CDROM 77 of 756 units, transcription and additive-cipher assumptions).
- **R39-T1** degenerate-decode flag (optional SWEEPROW field), key-matched null benchmark (reproduces the X4 L=120 bar 6.994), `bar_v3(..., 'free')` at L=120 on the 12-register node (17.43 -> 15.30). No cipher claim.
- **R39-C1** "their meaning is the road" as WordNet 3.1 first-synset hypernym depth and lexicographer-file index (mod 29/28; A1/A2/A3): 14,112 decodes, best 5.351 vs actual-N bar 7.59; negative, definition-conditional. The 18 NEVER F5 cells move to PARTIAL (one generic operationalization), O4 recount: NEVER 0, PARTIAL 25.
- **R39-I1** see `analysis/round39/I1-v2-page-null/RESULTS.md`.
- **R39-S1-S2-WINDOWS** never-run: the sandbox lanes S1 (S2 window 2 and further windows) and S2 (PHP retry) were not run in Round 39 and moved to Round 40.
- **R39-X1** FOUND-ERROR (all bounded, no stored verdict flipped); see RESULTS.md.

## Round 38 — THE SANDBOX WINDOWS, THE SEMANTIC ROAD AND THE NEVER CELLS (2026-10-31)

Rows `R38-*` in `LEDGER.json` (S1, S2 never-run, C1 x2, C2 x5, I1, I2, X1); `R27-CPORT-MT32-FULLSWEEP` carries S2 coverage per instrument; `R32-B2-PHP-MT-RAND` records zero added seeds; `F-02` stays partially-run; `R36-O4-CLUE-COVERAGE` carries the recount. Full write-up `analysis/round38/X1-redteam/RESULTS.md`; every verdict is conditional on key space x transition model x register panel.
- **R38-S1** the S2 (exact) lane's planted control is now independently generated and recovered 3/3 (pmax 17.9-20.8 vs claim bar 7.634); window 1 under panel-R36 advanced 108,611,578 seeds, 0 claim-bar crossers, 0 near-misses (best 7.3007); panel-R36 coverage 3.809 pp of 2^32 (Round 19-gated 44.138 % unchanged). Window 2 was launched but its end state is unrecovered (snapshot `snap_ff0SWU76EW32OqbWJvp00fnORypR`, Vercel quota until 2026-11-01 UTC) and is NOT counted.
- **R38-S2** PHP mt_rand tier (b) on the sandbox: never-run (no retained rows); zero seeds added; log-observed FPR/control numbers are not evidence.
- **R38-C1** "their meaning is the road" as WordNet 3.1 first-synset FILE OFFSET (an identifier, not sense content) and Norvig frequency rank (not a meaning): 28,224 decodes, best 4.62 / 5.296 vs actual-N bars 6.90 / 7.85; negative, definition-conditional. O4 H3xF5 NEVER -> PARTIAL.
- **R38-C2** C1-R37 gaps closed (clauses 6/7, printed-line sums, lag-1 pointers: all below bars); seven O4 NEVER cells run (4 TRIED, 3 PARTIAL); 34 closed as "no operation stated" (a reopen condition, not a verdict); N5/N4 top-50 at L=240: N5 7.446, N4 8.572, above the screen-N bar, below the N=1e6 bar, inside a cipher-derived-key matched null (p 0.74 / 0.16), non-language: flagged-for-oracle bundle pending the owner.
- **R38-I1** stroke-aware glyph recognizer: planted-glyph detection 1.0 but FPR 0.16 (V2 29/50): control failed, inconclusive; the D2 run is not the pre-registered D2; the variant-limited re-score is diagnostic only (three PNGs viewed: nothing to escalate).
- **R38-I2** bespoke X4 null: transferred bars undercut it (6.994 vs 5.69 at L=120); 0 of 120 non-degenerate X4 rows clear; the degenerate filter removes only constant decodes (raw 8.70 / 12.40 = recognizer failure).
- **R38-X1** FOUND-ERROR x12 (all bounded) and O4 recount: NEVER 60 -> 18; TRIED 35; PARTIAL 7; NO-OPERATION-STATED 34.

## Round 37 — THE UNTRIED READINGS AND THE 12-REGISTER TOOLING (2026-10-30)

Rows `R37-*` in `LEDGER.json` (T1, C1 x3, C2 U4/U7/U7-W/U8, C3 x11, X1) plus retro-rows `R10-L2-MAP`, `R10-L3-ROAD`; `F-02` -> partially-run; `R11-*`, `R22-C` restated with an ADDED 12-register result (the original English-only result is kept). I1 (free null) and I2 (pf_v4_12 orbit re-screen) were audited last and filed: I1 measured (free licensed at L=240 for 10 registers, L=400/729 for 12; O3 cell = noise), I2 negative (every register screen power >= 0.952, 0 flagged). Full write-up `analysis/round37/X1-redteam/RESULTS.md`; every verdict below is conditional on key space x transition model x register panel, with positive controls planted in EN_MODERN (C1) or EN_MODERN/LATIN/GREEK (C3) only.
- **R37-C1** the signed 2016 message as seeds/keys (83 strings x direct / SHA-256-CTR / PBKDF2; 17,392 decodes in all), LP1's own Gematria sums as key schedules (16 variants), and the composed map -> road -> direction rule (348 settings x 3 page heads): controls 6/6, 32/32, 24/24; best 5.24 / 4.79 / 5.09 vs actual-N bars 6.5-7.2. **X1:** 5 of 7 signed clauses were seeded (C-2016-6/7 missing); the printed LP1 line sums were not used (the koans-file lines match only A WARNING); the composed rule's "literal" label is C1's operationalization (lagged cipher-word pointer, O4 seed orders, semantic "meaning" untested). The "words/map, meaning/road" row F-02 is therefore partially-run, not closed.
- **R37-C2** U4 prime line sums: NO-SEPARATION (plaintext pooled 21/60 vs null 0.162, but one page, A WARNING, carries it; ciphertext at null). **X1 corrected** a line-boundary misalignment on pages with interrupters (page 03 4/8 -> 3/8). U7 book-code indices: negative on 240 R/F selections (144 powered), 80 word-readout cells inconclusive (control B failed: random LP1 word bags score 12.2 vs 14.5). U8 per-page geometry: inconclusive (the glyph recognizer found 0/5 planted glyphs; the 232-render sweep is diagnostic only).
- **R37-C3** Round 10 L2/L3, Round 11 N1-N5/S1/S2 and Round 22-C re-scored under panel-R36 + beam_v3: all negative; the Round 10 z=6.94 near-flag is an English-gated artefact (pmax 3.94, p~0.07 single reading); closest beam row N5 6.30 vs bar 6.90 (within-family tail p~0.05, listed for L=240). **X1:** the doublet-matched null replaced the first-pass plain shuffle after three families showed p(Z)<0.01 in it; flagged `threshold_fixed_in_advance=false`.
- **R37-T1** 12-register plumbing: stock `validate_store` now reads the R36 B1 12-wide store and still reads the R35 9-wide store; `hitfn20`/`panelmax20` refuse a mismatched panel; CI runs `tests/test_12reg_plumbing.py`.
- **R37-X1** FOUND-ERROR x5 (above) and O4 recount: NEVER 68 -> 66 (R36 X1) -> 60; English-only/legacy 46; the semantic family F5 (19 NEVER cells) is untouched.

## Round 36 — THE 12-REGISTER PANEL AND THE RE-GATE (2026-10-30)

Rows `R36-*` in `LEDGER.json` (I1, I2, I3, P1, S1, B2, O2, O3, O4, X1 filed after refute-by-default audit; B1 was still sweeping at audit time). Full write-up `analysis/round36/X1-redteam/RESULTS.md`.
- **R36-I1** Greek (Nestle 1904), Hebrew (WLC, pointed) and Norse (heimskringla) registers: power 1.000 at L=120/240; nine existing registers unmoved. **X1:** the Hebrew mapper iterates python sets, so I1's own `panel12.npz` is hash-seed dependent (superseded by panel-R36).
- **R36-P1** panel-R36 (`panel12.npz` a0682f0c…, 12 registers, 53 hashed inputs, byte-identical under PYTHONHASHSEED 1, 2 and X1's 7) replaces the unrebuildable Round 19 gate; GATE-CHANGE.md records S2 after the change as a NEW measurement. CY remains the modern-Welsh substitute.
- **R36-S1** C engine self-test V1 64/64, V2 17.931158509762; S2 window +54,967,546 seeds (**1.28 % panel-R36**; the 44.138 % before it stays Round 19-gated, so the 45.418 % cursor figure is mixed-instrument), 0 claim-bar crossers, best 7.1256. Live `run/` untouched; state_after resumable; window lists only in sandbox snapshot (expires ~2026-11-06).
- **R36-B2** PHP mt_rand 4 cells awake, pf_v4 + v3, 263,906 rows persisted: 0 flagged (best 6.608 vs 7.941). Tier b (0.6073 %/cell) is a SUBSET of R32-B2's draw (same `default_rng(3301)` stream); **not** new seed coverage. **R36-I2** pf_v4 power ≥0.94 on ILP32/PHP, FPR 6.6e-4–9.6e-4. **R36-I3** two-margin D5c rule FAILS at L=150: SEAL_PASS=false.
- **R36-O3** the recurring near-miss seed 1354603465 (7.068) is NOISE (family-wise P≈0.20; held-out windows 1.73 vs null median 2.19; plants read verbatim). `free` relation needs an L-matched null before it can be evidence. **R36-O2** no source artifact found (partially-run; Wayback unsearched). **R36-O4** clue x reading-family audit: 68 NEVER of 140 applicable cells (X1: ≥2 misclassified); 53 English-only/legacy cells.
- **R36-X1** FOUND-ERROR (minor): I1 reproducibility claim, P1 build_twice records no seeds and 5 unresolvable Norse paths, S1 mixed-instrument coverage, B2 patch id + shared stream, O4 H7/H12 x F2. NO-ERROR-FOUND elsewhere (see RESULTS).

## Round 35 — THE SKIP-TOLERANT SCREEN (2026-10-30)

Rows `R35-*` in `LEDGER.json` (I1, P1, S1, B2, X1 filed after refute-by-default audit; B1 and I3 were still running at audit time).
- **R35-I1** `pf_v4` skip-tolerant head screen (Viterbi over advance 1/2, ≤2 skips, nine-register lse): at the frozen point
  (m=24, k=2, keyskip1∪keyskip2, FPR 1e-3) held-out **natural-rate** power is EN_NOVOWEL 0.98 / worst other 0.948 (pf_v3:
  0.65–0.78), at **10.9× pf_v3's cost** (the ≤3× target is not met). X1 re-ran two cells independently: same power.
- **R35-P1** Round 19 panel **NOT rebuilt (NO-MATCH, Q5 stop).** `data/kjv.txt` and `data/keys/mabinogion.txt` are now the
  byte-exact originals (sha 0f1a83cb… / 80dc6f0d…; `data/fetch_sources.py --r19`); the **Welsh CY corpus (4b3fd926…, 524,561 B)
  is unrecoverable** (six archive.org candidates tried, none match). Round 32 substitutes are kept in `analysis/round35/P1-restore-r19-panel/backup/`.
- **R35-S1 skipped with cause (never-run):** P1 NO-MATCH. **S2 was NOT resumed** — still PARKED at 44.14 %; resume stays blocked
  on the panel (14a23d36…), i.e. on the Welsh corpus or a governance decision to re-gate on a new, recorded panel.
- **R35-B2** R30-B1 / R30-B2 T2, folly and 2.jpg legs measured with fetched inputs (T2/2.jpg identity is statistical/structural
  only — no full hash was ever recorded): comparator reproduces the stored results, promoted canon changes nothing.
- **R35-X1** FOUND-ERROR on R34-B1 (above) and on P1 (data/ files replaced contrary to its RESULTS; `fetch_sources.py` had no
  KJV/Mabinogion fetch and its Welsh recipe had been altered — both fixed); NO-ERROR-FOUND on I1 and B2.

## Round 33 — THE REGISTER-AWARE BEAM (2026-10-29)

Seven lanes + one PREREG-only lane; full write-up `analysis/round33/SYNTHESIS.md`; rows `R33-*` in `LEDGER.json`.
**No survivor.** The instrument moved again, and this time the search moved, not only the adjudicator:
- **R33-I1** `beam_v3.py` (panel-max search over the nine register LMs): planted EN_NOVOWEL recovery **0.72 → 1.000**
  in all six (relation × L) cells; 54/54 cells recovered vs driftbeam 48/54; worst Δ −0.012; 1.4–2.3× cost. A no-LM
  search (design 3) also recovers NOVOWEL → the defect was the English-quadgram search bias. v3's shuffle-null max rises
  (free/L=400 8.60 → 13.03), so the hitfn20 bars are not v3's bars.
- **R33-I2** per-page/per-line resets and advance 3–5 planted. Doublet rate at full LP2 length ≈ 0.60 % for **every**
  construction including keyskip1 (LP2 0.664 %) → the Round 18 L7-B 0.84 % `skip_by_two` figure (2 doublets in 239
  pairs) is superseded; the relation is kept, the prior over keyskip1 is withdrawn. skip_by_3 is covered by `free`;
  skip_by_4 (0.83), skip_by_5 (0.74), reset_per_page (0.51), reset_per_line (0.21) are unrepresented; the earned
  `keyskipk` relation + segmentation wrapper is a queued completeness ritual (R4), not merged. **[X1/R34: "earned" STRUCK - the doublet prior is non-discriminating (every construction 0.88-1.00x skip_by_two's error, so the "within 2x" gate is vacuous); representability numbers reproduce (two cells re-run bit-identical). Nothing is earned; ritual, queued last.]**
- **R33-B1** `payload_resolved.bin` (idx 45/50/246) re-fed through the ORIGINAL harnesses: B-04 (7 payload-derived
  seeds, 76,160 decodes, best 5.11 vs 7.38), E-01 (0 HIT, vacuous), E-02 (unchanged) — nothing flips. R17's prefilter
  needs three gitignored corpora → `not_covered`. Promotion deferred: five more readers of `canon_256.bin` and the
  capsule manifest (X1) → Round 34 P1.
- **R33-B2** issue #12 (RETSAM3301): segment 8 gap 12 and segment 40 gap 8 `.` → `-`, validators byte-identical,
  closed by commit 9b36692. p27:93 reads U (6 px from a mislabelled U exemplar, ~2,900 px from every real B) — canon
  stands. LP1 read gate reproduces (94.60 %); 75 of 97 misses are one SOME WISDOM block absent from the vendored
  images; without it 98.72 %. Not substitution.
- **R33-B3** all 404,284 stored survivor rows of R32-B1/R32-B2 re-decoded under v3 (keyskip1 + keyskip2), 120/120
  controls incl. 60 EN_NOVOWEL plants, 0 flagged; best 7.068 (bash seed 1354603465, the Round 32 near-miss) vs modelled
  bar 8.373. Not covered: `free`, the prefilter-dropped orbits (NOVOWEL prefilter power 0.47), the I2 text-only lists.
- **R33-O1** Ghostscript 9.04–9.14 render byte-compare: PREREG only, queued for a build box. **[R34-S1 ran the synthetic-page form: the jpeg device embeds the e409cef1 ICC from gs 9.05, not 9.04; O1 live on that input only.]**
- **R33-X1** FOUND-ERROR: the Round 32 grind27/28 patch had a raw newline in a string literal (fixed, unbuilt); Round 32
  B2 numbers reproduce (control prefilter-conditional, unique coverage ≈ 0.9658 %); D5c holds at L=240 on a third key,
  fails at L=120 → SEAL_PASS=false; 9 drafted `not_covered` texts confirmed, R30 nulls filled.

Do NOT re-run any R33 lane as-is. Round 34 goes to the orbits with a NOVOWEL-aware prefilter and an observed v3 null.

## Round 32 — INSTRUMENT & RED-TEAM armada (2026-10-28)

Eight lanes, every one with a passing planted-key control; full write-up in `analysis/round32/SYNTHESIS.md`;
rows `R32-*` in `LEDGER.json`. **No survivor, no crosser.** What moved is the instrument:
- **R32-I1** `skip_by_two` power envelope: the round19 `driftbeam` relations recover it at 1.00 (legacy 0.30); EN/LA/OE/DE 0.93–1.00; **EN_NOVOWEL 0.72 — not recovered**. Bounded B-04 SHA256-CTR re-adjudication under `advance=2`: 0 flagged (<1 % of B-04).
- **R32-I2** nine-register panel rebuilt and gate-passed (min 0.917 @ L=120). B-04 / R16-KDF / R16-PRNG / R17-PUBLIC-PAD survivors re-scored: best pmax_ne 5.36 / 3.97 / 2.61 / 7.55 vs escalate bars 6.37 / 6.05 / 6.25 / 8.08. The sweeps keep an **English-only** conditional (only English-ranked heads were ever stored) — restated on each row.
- **R32-I3** R3 CI-enforced (`validate_ledger.py` check 7, round ≥ 19); L-aware `threshold_for`; null exponent −0.546 ± 0.041.
- **R32-I4** no non-fold seal proxy clears 0.90/0.10 across registers; SEAL_PASS=false; survivors stay flagged-for-oracle.
- **R32-B1** bash 4.2 `$RANDOM` auto-seed orbit (77,594,624 × LP64/ILP32, `%29`, keyskip1+2): full orbit prefiltered (power 0.47–0.74), 192,066 decodes, best 7.068 vs bar 7.38, 0 flagged. NEGATIVE, prefilter-lossy. Not covered: other bash versions, non-`%29` reductions, free drift, prefilter-lost mass.
- **R32-B2** PHP ≤7.0 `mt_rand` (canonical + legacy twist × scale29/mod29 × keyskip1+2): 48,036 prior-dense seeds fully decoded + 0.970 % uniform sample of 2³² per twist; 212,218 decodes, best 6.856 vs bar 7.63, 0 flagged. NEGATIVE-BOUNDED; remaining 99.03 % → `R28-L4` queue (~71 h laptop).
- **R32-B3** R28-L3 (string-seed amd64 dictionary, 2,500,207 decodes, 0 flagged) filed `inconclusive`: bulk SWEEPROW store never reached this machine. glibc `gen=0` prior-dense first-fire: 48,036 seeds × 2 relations, 0 flagged; `R19-G3-CORRECTION` stays open.
- **R32-X1** see the corrections section directly below.

Do NOT re-run any R32 lane as-is. The next instrument target is a register-aware beam (Round 33 #1).

## Round 32 X1 red-team corrections (2026-10-28)

Refute-by-default audit of standing claims; details and citations in `analysis/round32/X1-redteam/RESULTS.md`.
- **GS bound** corrected to 9.04-9.14 (R18-L1 byte-compared 9.00/9.01/9.02 = non-matching; 9.03 unmeasured).
- **"coverage 1.00"** for R20/21/25/27 Py2.7-MT is per-relation (`pair`). S2 (`exact`) is parked at 44.14 %; R28-L4 has zero coverage.
- **Transcription** "closed" claims are LP2-typeface-only; T1 pooled read gate failed at 95.09 % vs 99 %; p27:93 (U->B, margin 5) unresolved.
- **S2 crosser 35563892**: re-screened under keyskip1 `exact` with the R32 I2 panel: screen 7.6706 (>= 7.634) but L240 hitfn20 clause 1 fails (5.78 < 7.63) -- identical decode to `pair` (0 key skips). Not a hit; still a one-seed result, not an S2 closure.
- **Engine bug** (grind27.c/grind28.c): hits were forgotten across a resume and `flagged_survivors` was a hardcoded `[]`; source patched, not yet compiled.


## Round 33 X1 corrections (2026-10-29)

- **p27:93** (B2): machine-resolved to U (6 px from a mislabelled singleton B exemplar, bitmap 421, itself a U glyph from p13; 11 px from the real U; ~2,900 px from real Bs). Canon stands; a human glance is optional. The T1 pooled read gate is still FAIL 95.09 %: 75 of the 97 LP1 misses are one SOME WISDOM block (an image-coverage gap), without it LP1 = 98.72 %.
- **Issue #12** (B2): two separator characters in `data/krisyotam_runes.txt` corrected (`.` to `-`, seg 8 gap 12, seg 40 gap 8); verified by X1/R33 against the capsule MANIFEST sha (reverting exactly those two characters reproduces it). Commit + closing #12 pending. Capsule MANIFEST sha for that file is now stale.
- **C-CANON-PAYLOAD-3BYTES**: owner chose **Option A** (promote `payload_resolved.bin`) on 2026-10-29; the file move is a coordinator action and is NOT yet done. B-04 payload subset, E-01, E-02 re-fed with no flip; R17 pad harness not re-runnable; R16-KDF, R30-B1, R30-B2, capsule MANIFEST still to re-feed/regenerate.
- **skip_by_two doublet prior** (R18-L7 `0.84 % vs 0.664 %`) is **superseded in part**: 0.84 % = 2 doublets in 239 pairs. Re-run: L=240 mean 0.57-0.61 %, full length 0.593-0.596 %, identical to keyskip1 (0.598 %). All output-side filters give ~0.60 %; the statistic still excludes key-side/plain-side filters but does not favour skip_by_two.
- **Engine patch** (`grind27.c`/`grind28.c`): X1/R33 found a real syntax error in the R32 patch (a raw newline inside a string literal in `write_status`); fixed in both files. Still **UNBUILT** (no compiler on this machine). **S2 stays do-not-resume until the patched engine is compiled and tested against the parked state.**
- **D5c** (R32 I4): replicates at L=240 on a third key (catch 0.971, pooled FR 0/64) and fails at L=120 (NOVOWEL FR 53/53): length-conditioned, SEAL_PASS stays false.

## Round 34 X1 corrections (2026-10-29)

Refute-by-default audit; citations and re-runs in `analysis/round34/X1-redteam/RESULTS.md`.
- **R34 I2 prefilter reach** (FOUND-ERROR): the lane's "real `U[:40]` has no doublets, so the true-key head is skip-free, so the operative power is 0.998" is wrong. `U[:40]` and `U[:120]` do have zero doublets, but a key skip is invisible in the emitted ciphertext; 37-51 % of true-key heads of 18-24 runes contain a skip, with or without a cipher doublet. Operative power of the lse m=20 screen is ~0.66 EN_NOVOWEL / ~0.71 EN_MODERN at FPR 1e-3 (the lane's own with-skip column). R32-B1/B2's 0.47 NOVOWEL is **not** a planting artefact (R32 logic re-run: 0.555-0.62). R32-B1 RESULTS and ledger row stand unchanged. Lever left: a skip-tolerant head screen.
- **R34 I1 Q5**: the -0.55 exponent was fitted on a raw legacy quadgram score; v3 `pmax` is a per-length z-score (sd ~ n^-1/2), predicting ~-0.05; observed -0.105/-0.136. The trigger was a comparator error, not a non-Gumbel tail. Gumbel bars conservative at L <= 240, not shown at L = 400. R33 B3's bars were 0.08-0.28 below I1's at N = 202,142 (not material; best row 7.068).
- **R33 I2 "earned" relations** struck (see the R33 block above).
- **Ghostscript band**: render-level 9.05-9.14 (R34-S1); 9.04-9.14 is file-in-tree evidence (R18-L1) and is superseded for the render claim. R18-L1's `RESULTS.md` is annotated by this ledger, not rewritten.
- **Capsule** INTACT-FAIL (13): 9 CRLF checkout noise; `runes.canonical` stale by the issue-12 separator edit; `tests/validate.py` grew from 3,607 B to 5,133 B by exactly the Round 19 AN-END (73.jpg) guard (removing it reproduces the recorded sha) - refresh the manifest; `corpus.kjv` / `keytext.mabinogion` are Round 32 I2's substitute copies of different downloads. Memo: `analysis/round34/X1-redteam/manifest_decision.md` (not applied).
- **P1**: no reader changed; GO for the `payload_resolved.bin` rename recommended. R30-B1 canon-as-key over T2/folly and R30-B2 folly/2.jpg legs are **unmeasured** (inputs absent), not null. `C-CANON-PAYLOAD-3BYTES` stays `open` until the coordinator renames.

## Rounds 36–43 (2026-10-30 → 2026-11-05) — per-row record moved to LEDGER.json; Round 43 measured the hypothesis space

From Round 36 on, the per-test record lives **only** in the machine ledger
(`liber-primus/LEDGER.json`, now **309 rows**, `validate_ledger.py` 0 unsound) plus each round's
`analysis/round3x..4x/SYNTHESIS.md`; this narrative file is no longer the per-row index for those
rounds. Headlines: R36 inhibitor audit + panel-R36 (the 12-register instrument of record); R37–R41
clue-reading / artifact-key / re-adjudication sweeps, all negative under panel-R36; R42 (THE
WASTING ASSET) recovered the expiring S2 sandbox state byte-exact (0 hits, 2³² coverage 52.05%)
and ran the three "blocked" artefact cells, all negative.

**Round 43 — FIRST PRINCIPLES: THE FRESH ARMADA (`analysis/round43/SYNTHESIS.md`)** answered the
owner's "something has been overlooked" bet by measurement: six X1-audited BLIND agents (primary
material only) re-derived the central verdict 6/6 and produced 34 deduplicated hypotheses; the X0
ledger-diff stamped **17 CITED — zero letter-stream items the ledger missed — 9 REOPEN (all
self-disclosed edges), 7 NEW + 1 split, every NEW item a never-represented physical-page channel**
(red ink 4/6 convergence, p15 grid, punctuation identity, onion blobs as per-page pads). The
onion-2 growing-string **timing channel** was recovered from live 2014 pastebins (112/255
intervals attested, witnesses exactly consistent) and is **negative as keystream**
(`R43-F5BT-TIMING-KEYSTREAM`: plant 3/3, 1.9M cells, best 5.36 vs bar 18.10). F6 joined the open
objects: payload×onion-blobs null, blobs not RSA moduli, page-56-hash-as-key null, T4 blobs
identified as complete JPEGs. The R42-S1 full-list export **lapsed** (project deleted upstream;
verdict unaffected, fingerprints recorded). The letter-stream hypothesis space is now *measured*
as exhausted at blind resolution; Round 44 (`analysis/round44/CAMPAIGN-PLAN.md`) spends its budget
on the physical-page channels.

## Round 44 (2026-11-09 → 11) — THE PAGE AS A PHYSICAL OBJECT + the first live anomaly in months

The scaled armada (Fable planned a 16-cell matrix over every disclosed ledger edge; sub-agents
swept it; the xhigh X1 red-team judged). 22 cells across 2 waves; per-row record in
`LEDGER.json` (**348 rows**, 0 unsound) + `analysis/round44/SYNTHESIS.md`. Every decode family =
powered negative at 8–19 bar-units EXCEPT **B3 / T7: the anti-repeat filter's slip rate is
non-stationary across the book** (per-1,000-rune doublet blocks [8,3,7,2,6,9,10,8,11,2,9,6,5],
gap autocorrelation +0.380, battery p=0.0010; X1's independent permutation null p=0.00025) —
filed `measured`, never certified, the best-aimed Round 45 lane. Closed NEGATIVE: the red-ink
channel (census corrected 187→213 red runes), the p15 4×4 grid, punctuation/quote channels,
onion-blob pads, 51-key per-page/per-line resets, the 7-gram cipher readings (same- and
different-plaintext incl. a new AN-END boundary crib), chained-presentation constructions,
hash-block stride parse, cuneiform/dot census, all-pairs page-XOR / canon-as-key (6.4M decodes),
delta composites k≥7, short pages at honest matched-length bars (which also found **canon p55 is
stored as ciphertext** — a premise fix for four standing sweeps). The short-stream null instrument
(A1) exposed an L<13 recognizer floor, so the 30-bit red dot stream stays measured-only. Human
oracle queue (nothing certified): B4 p55 ghost-tree, C1 figural-motif fire, B3 T7. A resume-lane
tail (A3/C4/C7/C9 + B4-S3) completes across sleep cycles under a new dead-man rule and folds into
a follow-up commit. The verdict is unchanged and hardened: both the letter-stream and the
physical-page hypothesis spaces are exhausted at tested resolution; T7 is the one open anomaly.

> **Superseded in part by Round 45 (2026-11-24).** "The anti-repeat filter's slip rate is non-stationary" above
> is the Round 44 reading of T7. R45-T1 measured **no rate change** (a gate-passed smooth-drift test, power 0.865,
> fits zero drift; block dispersion and change-point search null). T7 itself stands and is hardened; it is a
> gap-ordering property, not a demonstrated rate heterogeneity. See the Round 45 section below.

## Round 45 (2026-11-23 → 24) — THE SPACES ARE NOT THE WORDS

Lanes M0 (imports), I1 (decoy-space audit), W1 (what are the spaces), T1 (T7 mechanism), S1 (transcription
audit), S1b (hidden doublets), X1 (red team). No decode was run; verdict **OTP-class, unchanged**. Per-row
record in `LEDGER.json` (**384 rows** after the round, 0 unsound; 351 → 365 at M0, 365 → 384 at closeout) +
`analysis/round45/SYNTHESIS.md` + `analysis/round45/X1-redteam/AUDIT.md`.

- **LP2's printed word breaks are not the plaintext's words in order, at any scale** (`R45-W1-ORDER-SCOPE`,
  X1-upheld). Twelve order tests null (p ≥ 0.38) at 100 % power on English; LP2 z = −1.2 vs solved Cicada
  ≈ +3.6…+11.4 at LP2's size. Not random spacing, not periodic/keyed up to period 300, inside English's length
  spread (`R45-W1-LENGTH-MULTISET`, `R45-W1-BOUNDARY-LEAKAGE`). Scope of the scramble is not identifiable.
- **The rune stream is contiguous in printed order** (`R45-W1-RUNE-ORDER`): treat LP2 as one stream.
- **The standing instrument stack is space-blind** (`R45-I1-SPACE-BLIND-PIPELINE`): beam_v3, pf_v4, panel-R36,
  bars_v3, verify_solution see only rune indices (by construction, code-read; X1 corrected the lane's
  "bit-identical" plant check as a tautology). H-shuffle power is measured at 1.00. **The ~10^10-decode
  negatives are not conditional on the spaces.**
- **Reopen list** (`R45-I1-DECOY-SPACE-REOPEN-LIST`): these ten word-indexed rows go from power 1.0 to 0 if the
  spaces are decoy, so their negatives are **conditional on printed spaces being plaintext words in order**
  (statuses left as recorded; a dated R45 note is on each row):
  `C-01`, `R37-C1-U2-LP1-NUMBER-SCHEDULES` (U2b half), `R37-C1-U3-COMPOSED-MAP-ROAD-DIRECTION`,
  `R38-C1-SEMANTIC-WORDNET`, `R38-C1-SEMANTIC-FREQRANK`, `R39-C1-SENSE-SIMILARITY`, `R38-C2-G3-LAGGED-POINTERS`,
  `R41-C1-R14-WORDSUM-SELFKEY`, `R44-W2A2-7GRAM-DIFFPLAIN`, `R40-C1-INCONCLUSIVE-R31` (inclusion unverified, X1).
  **Plus an older defect** (`R45-X1-R41-LINEWRAP-SEGMENTATION`): R41's loader split words at line breaks (3,316 vs
  2,896 words), so R41 W1–W4 recovered only 25–91 % of planted pages **even with true spaces**.
  _[Superseded by Round 46: the ten rows are re-measured with a correct loader (see the Round 46 section). R41 is
  re-run and negative at full power; its old page power was ≈ 0.64, not ≈ 0; R40-R31 is not word-indexed.]_
- **The transcription holds** (`R45-S1-CANON-ERROR-RATE`, `R45-S1B-HIDDEN-DOUBLETS`): 0 canon errors in 398
  blind-read glyphs (non-family bound 0–2.5 %; look-alike classes rest on a single reader, X1 caveat, _closed by
  Round 46 S2 for the 179 exact-line family glyphs; 4 disputed positions remain_), all 86
  doublet sites confirmed, no hidden doublet in the 1,138 adjacent pairs T7 is fragile to. RAT agrees with canon
  at 12,807/12,807 aligned glyphs (the "149 disagreements" were unaligned positions). Defect found:
  `analysis/stones/alignment.json` mis-pairs lines near 399/432 (`R45-S1-STONES-ALIGNMENT-DEFECT`).
- **T7 is HARDENED but unexplained** (`R45-T1-T7-NOT-RATE`, `R45-T1-MECHANISM-SEPARATION`): r = +0.380,
  p ≈ 0.001 (X1 0.00055). Not a rate change; no fitted mechanism reproduces it; 86 events cannot separate
  mechanisms. The "top 5 gap pairs carry 0.29 of 0.38" figure is what chance produces at that r (X1), so it does
  not localise T7. Neither "one void" nor "distributed" is established.
- `HUMAN-ORACLE.md` §3 amended: a decode is not ruled noise solely for word-salad order (judge at the word level).
- Post-hoc leads (need pre-registration): 2-rune words scarce in LP2 (15.5 % vs ≥ 19.7 % English); LP2 line
  breaks fall inside words 71 % of the time vs LP1's 53 %.

## Round 46 (2026-11-24) — REPAIR THE WORD INSTRUMENTS, TEST THE TWO LEADS

Lanes L1 (printed-word loader + re-runs), P1 (pre-registered tests of the two R45 leads), A1 (instrument
hygiene), S2 (second blind reader), X1 (red team; all four UPHELD-WITH-CORRECTIONS, corrections applied). No
key-space sweep; verdict **OTP-class, unchanged**. Per-row record in `LEDGER.json` (**400 rows** after the round,
0 unsound; 384 → 400) + `analysis/round46/SYNTHESIS.md` + `analysis/round46/X1-redteam/AUDIT.md`.

- **One printed-word loader** (`R46-L1-WORD-LOADER`): `round46/L1-word-loader/words.py`, 2,896 LP2 words, 420
  wrap joins. Legacy loaders only added cuts (camp7 +420, mapcommon/SKELETON +32).
- **The ten R45-reopened rows, re-measured** (`R46-L1-REOPEN-VERDICTS`; a dated R46 note is on each row, and
  statuses are left as recorded). The regimes are (a) true spaces, (b) words shuffled within sentence, and (b′)
  printed lengths permuted.
  - `R41-C1-R14-WORDSUM-SELFKEY`: **re-run, negative**, power 1.00 under (a) and (b) (`R46-L1-R41-R14-RERUN`).
    The old loader's page power was ≈ 0.64 by R41's own score rule, so that negative was weakened, not blind
    (`R46-X1-R41-LEGACY-SCORE-POWER`).
  - `C-01` SKELETON: re-run, at chance. Power 1.00 under (a) (legacy 0.25–0.50) and 0 under (b), so it is
    **conditional** on in-order spaces (`R46-L1-SKELETON-RERUN`).
  - R37 U2b/U3: hold under (a) and (b). The 928 rho3 re-decodes are all below bars (`R46-L1-R37-U2B-U3-RECHECK`).
  - R38-WORDNET, R38-FREQRANK and R39-SENSE: real decodes are identical, so the results hold. Power for their own
    glue is not measured.
  - R44-7GRAM: holds.
  - R38-C2-G3: **not re-run**. It stays conditional on the fragment convention. _[Superseded by Round 47: re-run, `R47-L2-G3-RERUN`.]_
  - R40-R31: not word-indexed; the conditional does not apply.
  - Under (b′), every word-indexed row is at ≤ 0.033 power. _[Qualified by Round 47: that is each row's own
    printed-length decoder; a segmentation beam recovers U2b plants under (b′) (R47-X1, R47-H2). Decoder conditional, not blindness.]_
- _[Superseded in reading by Round 50 (R50-L3, R50-L5): the deficit is the signature of Latin-letter word-length counting; LP2's printed lengths fit letter-count English, not rune-count English. The measurement below stands.]_
- **2-rune deficit** (`R46-P1-TWO-RUNE-DEFICIT-REPLICATION`, `R46-P1-TWO-RUNE-EXPLANATIONS`): it replicates in
  every held-out part, and the text is homogeneous.
  - The fresh-English test is **uninformative** (size 0.033; *Paradise Lost* reaches 16.06 %), so its extremity
    is register-dependent.
  - Latin, German and Welsh are rejected. Old English is not distinguishable from English by the registered rule.
  - "Fewer articles", "another register" and "missing separators" cannot be told apart.
- **Line breaks inside words** (`R46-P1-LINEBREAK-INSIDE-WORDS`): every discriminator is uninformative (power
  0.17–0.62). The full-data p = 0.005 is descriptive only: unregistered, on the discovery data.
- **`stones/alignment.json` repaired** (`R46-A1-ALIGNMENT-REPAIR`): 25 entries changed (+4 flagged, unchanged),
  +372 labels, 89 re-lined, and all 86 Campaign-V disagreements resolved. The "450 O/A/AE" count is a KMeans basin
  artefact (`R46-A1-OAE450-INSTABILITY`, `R46-X1-OAE450-BASINS`: a 258-glyph stable core).
  `R45-S1-STONES-ALIGNMENT-DEFECT` is closed.
- **Fable52 runs from in-repo data** (`R46-A1-FABLE52-REPOINT`). The PREREG addendum stamp checker is live
  (`R46-A1-PREREG-STAMPS`).
- **Second blind reader** (`R46-S2-SECOND-READER-FAMILY-BOUND`, `R46-S2-S1-READER-MISS-RATE`): 0 canon errors in
  279. κ 0.969 against S1, and all 5 disagreements are S1 misreads.
  - Two-reader bound ≤ 2.1 % pooled (O/A/AE ≤ 5.2 %, M/D ≤ 14.8 %).
  - The single-reader caveat is closed for the 179 re-read glyphs only. gpos 276, 5054, 6054 and 9877 (and the
    27 window-line family glyphs) remain open. _[Superseded by Round 47 T2: 276/5054/6054 canon; 9877 flagged for oracle.]_

## Round 47 (2026-11-24 → 25) — CLOSE THE CAVEATS, OPEN THE HEAVY LIFTS TO OUTSIDE COMPUTE

Lanes T2 (transcription close-out), L2 (R38-C2-G3 re-run + lexicon plants), H1 (public heavy-lift challenges C7–C10),
X1 (red team; T2/L2/H1 UPHELD-WITH-CORRECTIONS, corrections applied), H2 (hardening of H1's checkers after X1). No
key-space sweep; verdict **OTP-class, unchanged**. Per-row record in `LEDGER.json` (**420 rows** after the round,
0 unsound; 400 → 420) + `analysis/round47/SYNTHESIS.md` + `analysis/round47/X1-redteam/AUDIT.md`.

- **Transcription close-out** (`R47-T2-WINDOW-FAMILY-CLOSEOUT`): a third blind reader, 26/27 window-line family
  glyphs = canon. Disputed gpos 276 (A), 5054 (TH), 6054 (AE) go to canon. **gpos 9877** stays open
  (`R47-T2-9877-ORACLE-FLAG`, flagged for oracle, not applied); an M there would create an MM doublet, so the
  doublet rate favours canon D about 5.3 : 1 (`R47-X1-T2-9877-DOUBLET-PRIOR`). Bounds O/A/AE ≤ 4.6 %, M/D ≤ 19.9 %
  (13.4 % if upheld).
- **Every R45-voided word row is now measured.** `R38-C2-G3-LAGGED-POINTERS` re-run under fragment conventions
  C0/CS/CE (`R47-L2-G3-RERUN`: 768 decodes, best 5.440 vs 6.048, power 1.00 under (a)/(b)). `R38-C1-SEMANTIC-WORDNET`,
  `R38-C1-SEMANTIC-FREQRANK`, `R39-C1-SENSE-SIMILARITY`: power measured 1.00 through each row's own glue
  (`R47-L2-*-POWER`); real CS/CE re-runs below bars.
- **(b′) is a decoder limitation, not an information barrier, for bounded key families.** With the key in hand a
  segmentation beam recovers shuffled-length U2b plants (0.962 / 0.976, `R47-X1-C10-SEGMENTATION-BEAM-CROSSING`);
  with an unknown key from a 2^16 family, printed-start ranking + that beam recovers 78–88/100
  (`R47-H2-C10-UNKNOWN-KEY-BASELINES`). Word-indexed negatives can be re-adjudicated under (b′) with an
  arrangement-aware decoder (Round 48).
- **V-BACK rejection-loop gap** (`R47-H1-C9-REJECTION-LOOP-BASELINE`, `R47-X1-C9-VBACK-BACKSTEP-RELATION`): the
  reference beam and beam_v3 score the correct key as noise (0/40); one backstep relation recovers 32/40 (dev seed).
  No beam-based negative covers V-BACK; nothing measured raises its prior. Noted on `L7-B-BEAM-ENVELOPE`.
- **Public challenges** (`CHALLENGES.md`, `challenges/`): C7 corpus forge, C8 non-English adjudicator, C9
  rejection-loop decoder (V-NULL only). Checkers run submissions in an isolated `python -I` child
  (`R47-H2-CHECKER-ISOLATION`; every `R47-X1-CHECKER-INPROCESS-GAMEABILITY` cheat now fails); C7 label gate
  (`R47-H2-C7-LABEL-GATE`). **C10 retired** pending Round 48 by its own pre-registered rule (FINISH 1.10 > 0.95).

## Round 48 / M1 (2026-11-26 → 27) — THE LEAK IS NOT A COIN (independent pass, outside the Round 48 plan of record)

One lane, `analysis/round48/M1-leak-census/` (PREREG stamped; results `RESULTS.md`; summary
`analysis/round48/M1-INDEPENDENT-PASS.md`). Verdict **OTP-class, unchanged**. `LEDGER.json` 420 → 424, 0 unsound.

- **Mechanism census** (`R48-M1-LEAK-MECHANISM-CENSUS`, measured): the pinned coin (redraw w.p. 0.813) is one of at least four
  constructions that reproduce LP2's 86 doublets and cannot be separated at N = 12,956: a zero-parameter no-repeat picker
  over m = 35–37 symbols with silent-but-remembered non-rune symbols (D 78 / 90 / 99), strict filter + 18.7 % deletion,
  strict filter under a second shift layer changing w.p. 0.186. Rejected: redraw-once (15.5), redraw-until-different (0),
  picker m ≤ 33 or ≥ 39, byte no-repeat (398), Latin-letter no-repeat (114.5). No admitted mechanism reproduces T7.
  _This qualifies every earlier passage that states the coin as the generative model: read "a fitted one-parameter
  description", not "the mechanism"._
- **Generator reproduction** (`R48-M1-GENERATOR-REPRODUCTION`, negative, power 1.00 by exact match, plants 24/24): LP2 is not
  the direct output of Perl `drand48`, bash 4.2 `$RANDOM` (LP64, ILP32), glibc `rand`, CPython 2.7 `random`, MSVC `rand`,
  ANSI LCG or minstd driving that picker, for all 2³² seeds, m = 29…40, two reductions, two rune orders, any alignment
  (≈ 8.2 × 10¹¹ streams, 0 runs of ≥ 14 runes; near-misses at the chance rate).
- **Same with a word-start draw** (`R48-M1-GENERATOR-REPRODUCTION-WORDSTART`, negative, plants 15/15): 1–2 extra draws at each
  printed word start, page-start alignment, first five generators: 0 hits.
- **Not covered:** seeds > 32 bits, other generators, shuffled symbol tables, library wrappers with their own rejection
  loops, extra draws elsewhere; decoder power against plants made with the picker, deletion or two-layer constructions.
- **Alternative constructions vs the beam** (`R48-M1-C11-ALT-CONSTRUCTION-BASELINE`, measured): the admitted mechanisms are
  one process on the printed runes (exact; RESULTS §1 addendum) but different ciphers. Correct key in hand, the reference
  beam recovers 0/40 plants under deletion, silent symbols and two layers (keyskip control 40/40). Every beam-based
  negative is silent on them. Public challenges C11 (decoder) and C12 (generator hunt beyond 2³² seeds) in `CHALLENGES.md`.

## Round 49 (2026-12-11) — STOP NAMING THE GENERATOR

Record: `analysis/round49/SYNTHESIS.md`; rows `R49-*` in `LEDGER.json`.

| row | what | verdict |
|---|---|---|
| R49-D1-DEPTH-KEYREUSE | shared keystream between any two of 8 sections / 55 pages (generator-agnostic two-time pad) | negative (paired real-data control; page null post-data, disclosed) |
| R49-T1-ORDERFREE-INSTRUMENT | standing pipeline vs transposed plaintext; IoC recognizer power | measured: screen/L=120 blind, L=240 panel not; IoC ~20 sd |
| R49-T1-ORDERFREE-NUMERIC-KEYWORDS | 17 numeric streams × offsets 0-24,999 × 61 starts; 72 keywords; ± F-interrupters | negative, 0 flags (keyskip1/2, ± interrupters) |
| R49-T1-HASHPHRASE | 14,096 phrase forms × md5/sha1/sha256/sha512 × chain/ctr × 3 reductions | negative, 0 flags (bar not fixed before data, disclosed) |
| R49-T1-PHP-MTRAND-FULL | PHP legacy-twist mt_rand(0,28), all 2^32 seeds, sign −1 | negative, 0 flags (best L=480 1.049) |
| R49-T1-BASH-ORDERFREE | bash 4.2 orbit, 2 ABIs × 2 signs × keyskip1/2, order-free | negative, 0 flags (stage-2 best 1.124) |
| R49-T1-TEXTS-EVERYOFFSET | every library text (99) as running key at every offset × 8 starts × 2 signs | partially-run: 84/99 texts, 551 M decodes, 0 flags (stage-2 best 1.149) |
| R49-W1-LENORDER-REGISTERS | word-length order of LP2's spacing vs 10 registers | measured: less order than 79/80 prose windows |
| R49-W2-LENMATCH-LIBRARY | LP2's length sequence copied from a library text | negative (0 runs ≥ 14 in 106 texts) |

## Round 51 (2026-12-22) — LETTER-WISE INSTRUMENTS

Record: `analysis/round51/PAPER.md`; rows `R51-*` in `LEDGER.json`.

| row | what | verdict |
|---|---|---|
| R51-D1-M3L-DECODER-READJUDICATION | M3L-aware decoder power; 14.67 M trials at L=240 (numeric streams EN/LA, LP1 keys, hashed phrases) | negative (best z 5.48 vs bar 9.51; M3L prior adds ~5 % only at 24-36 runes) |
| R51-I1-LETTERWISE-REGISTERS | EN_LETTER + LA_LETTER → panel-R51-14, `pf_v4_14`, bar14 | measured |
| R51-I1-STANDING-POWER-LETTERWISE | standing pipeline on letter-wise M3L/coin plants | measured: 358/360, margin −1.3 to −3.8; no standing ≥60-rune negative voided |
| R51-I1-SKELETON-LETTERCOUNT | R8 skeleton with letter counts | negative (565/2,896, chance) |
| R51-I1-MULTISET-LETTERCOUNT | R45-W1 multiset + 2-length share with letter counts | measured (G 29.9 p 0.86; no 2-length deficit, p 0.14) |
| R51-I1-PRINTED-LENGTH-INVENTORY | which rows assume in-order rune-counted spacing | audit: word-indexed schedule rows conditional on in-order spacing (power 0 under M3L shuffle) |
| R51-T1-T7-WORDDENSITY-LEAKFINGERPRINT | T7 from register/style mixtures; leak fingerprint of 17 encoders | negative (best p 0.001); partial-reset lead post hoc only |
| R51-S1-SIDECHANNEL-RESUME | spacing as PRNG output: draw→length 1.32e9 seeds × 9 generators; unshuffle 5 generators × 7 layouts | negative, 0 passes (unshuffle covers novel-like prose only) |
| R51-R1-REDTEAM-ROUND50 | attack on Round 50 headlines | letter counts NO-ERROR-FOUND; "only M3L fits" and unshuffle power FOUND-ERROR; OEIS power 0.69 |

> **Round 51 corrections to Round 50 (rows above kept as written):** R50-L3's "M3L is the only program that fits" is overstated (R51-R1); R50-L1's unshuffle negatives cover novel-like prose plaintext only; R50-L4's power is 0.69 letter-wise, not ~0.75.

## Round 50 (2026-12-21) — FRESH EYES

Record: `analysis/round50/PAPER.md`; rows `R50-*` in `LEDGER.json`.

| row | what | verdict |
|---|---|---|
| R50-L1-SPACEGEN | printed spacing as output of the key PRNG (draw→length; whole-text unshuffle), Py2.7/Perl/PHP5 time seeds 2012-2014 | negative, 0 passes (unshuffle best z 8.59 vs bar 10; plants 16-27) |
| R50-L2-COLDREAD | anchor-free read; key reuse at restarts; doublet mechanisms; 26 math keystreams | measured (math keys rigid/F-null only: no key-skip coverage) |
| R50-L3-AUTHORPROGRAM-JOINTFIT | 10 encryption programs vs all LP2 statistics; letter vs rune counting | measured: **printed lengths are Latin-letter counts**; M3L fits all but T7 |
| R50-L4-SEQUENCEZOO-OEIS-SKIPAWARE | all 312,897 OEIS mod-29 keystreams + 144-sequence arithmetic zoo, skip-aware, 62 starts | negative, 0 crossers (real max 7.17 < null max 7.70 < bar 8.36; power ~0.75) |
| R50-L5-REDTEAM-CONSENSUS | attack on OTP-class, machine-filter, transcription, pre-checks, L3 | OTP-class/transcription/L3 NO-ERROR-FOUND; machine-filter and coordinator inferences FOUND-ERROR |

## Volunteer S2 (2026-12-20) — the Py2.7-MT `exact` lane, finished

| row | what | verdict |
|---|---|---|
| VOL-S2-COMPLETE | Py2.7 MT `init_by_array([w])` → `random29`, keyskip1 `exact`, offset 0, sign −1: the 2,059,271,710 seeds Rounds 27-42 never reached (36 volunteer shards, PR #66; replicated on aarch64, PR #67) | negative (conditional, mixed instrument): 100 % of 2³² swept, the one claim-bar crosser 1288211095 adjudicated NOISE-CROSSER (L=240 gate pmax 5.222 vs bar 7.634; `analysis/round27/ORACLE-1288211095.md`); 44.14 pp judged only by the retired Round 19 panel |
