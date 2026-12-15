# DRAFT: C23-C27, five hard challenges

> **SUPERSEDED 2026-12-14: published.** The live sections are in [`CHALLENGES.md`](../../CHALLENGES.md) §C23-C27,
> rewritten from measurement. Where this draft and the published text differ, the published text wins. Notable
> corrections: C23 tier B is not a wall (V-DELETE, tier C, is); C24 tier 2 prints no word marks and tier 3 uses
> `setstate` (`initstate` collapses to a 32-bit seed); C25's filter is worth 323 bits on LP2, not ~650; C26's finish
> line held, but both reference finders score 0. Kept as the record of what was proposed before anything was measured.

> **Status: draft, 2026-12-14.** Nothing below ships until its checker exists and passes the rule on us
> (CHALLENGES.md, "No finish line ships here until it has been calibrated against chance"). Each section ends
> with a **build list**: what the maintainers still have to make before the section moves into `CHALLENGES.md`.
>
> **Why these five.** Outside contributors now arrive with frontier models and real compute (C2, C5b, C9, C11,
> C13 and C18 each fell within days of opening). The open shelf is mostly instrument audits. These five are
> built to take serious compute, and four of them aim straight at a **solve path**. Each one, crossed, gives
> a decoder or attack that we then run on LP2 itself. Each one, *not* crossed, still gives a measured
> bound that replaces a stack of narrower negatives. The fifth asks for repo organization, and it is the one
> we most want back as a PR.
>
> | | challenge | the solve path it opens | what replaces what |
> |---|---|---|---|
> | **C23** | Read a running key you don't have | the key is a text we never held | one text-agnostic negative replaces ~10 named-text rows (R12-C2, R26-B, R40-C1, R42-C1/C3 ...) |
> | **C24** | Recover a PRNG past its seed space | the key is a generator with a big state | full-state closures replace seed-space-bounded sweeps (R8 SEED, R19-G1, R32-R38 orbits, M1 8 x 2^32) |
> | **C25** | The shortest key | the key is a short formula, as LP1's φ(prime) was | one Occam-calibrated bar replaces per-family arithmetic sweeps (B-03, C21's stream class) |
> | **C26** | Find the pad in depth | the pad, or part of it, was reused | a reuse bound at every offset replaces page-pair / page-reset tests (R44-W2C2, the R39 page reset) |
> | **C27** | One door | every contributor's agent stops burning its budget on navigation | n/a: this one is housekeeping, and we want it as a PR |

---

### C23 — Read a running key you don't have *(heavy lift, draft)*

Every running-key negative in this repo names its text. R12-C2's 29 esoteric texts, R26-B's 33 keytexts,
R42-C1's "the key is all around you" set, R42-C3's 43 OSINT tokens and R44-W2C2's page-against-page pairs
each say *that text is not the key*. None of them says anything about a text we never held, and that space
is unbounded. R12-C2 itself is still `never-run`.

There is a way around this, and nobody has applied it here. When both plaintext and key are natural
language, `C = P + K (mod 29)` is a sum of two streams that each have strong statistics. A decoder that
models both at once can pull them apart without ever seeing the key text. The unfiltered version is classical
(Viterbi over pairs of language-model states; Griffing 2006 reads most of a running-key cipher from bigrams alone).
LP2 adds what no published attack handles: the **doublet filter**. A would-be doublet makes the encipherer skip
key characters, so the key stream slides against the plaintext at hidden points (keyskip), or the cipher loses
runes outright (V-DELETE). Carcey's hidden-step beam (C11) handles those skips **with the key in hand**. C23
asks for the same thing with **neither stream known**.

**What you get.** Five sealed ciphertexts, `challenges/c23/tier{A,B,C,D,E}.txt`, LP2 transcription format,
2,000 to 4,000 runes each. Plaintext and key are **different** held-out texts, neither in this repo, both
lightly edited as in C20 so an archive search does not match. Sign convention `c = p + k mod 29`, Gematria
Primus transliteration (TH, EO, NG, OE, AE, IA/IO, EA as single runes), letters only in the key.

| tier | plaintext | key | construction |
|---|---|---|---|
| **A** | English | English | none (classical running key; the **calibration** tier) |
| **B** | English | English | keyskip at LP2's strength (`EXACT_SUPP`, 0.664 % doublets) |
| **C** | English | English | V-DELETE (strict filter, then each cipher rune deleted with p = 0.187) |
| **D** | English | **Latin** (Vulgate-era or classical) | keyskip |
| **E** | English | English, **KJV register** | keyskip with **1 to 3 F-interrupters per 100 runes** that do not advance the key (as on the solved LP1 pages) |

**Task:** recover the plaintext of a tier. Any method, any model, any hardware. The key text you recover as
a by-product is not graded. It is, however, the best evidence that your decode is not the language model
talking to itself, and we will ask for it.

**Check:**

```bash
python challenges/c23_running_key.py --tier B --plaintext my_reading.txt   # runes or Latin letters
python challenges/c23_running_key.py --dev-tier B --seed 7                 # unsealed practice tier, local scoring
python challenges/c23_running_key.py --self-test
```

Same commitment scheme as C20 (`challenges/c23/COMMITMENTS.json`): SHA-256 of the whole plaintext, plus
**25-rune** block hashes hidden among decoys. A 25-rune block costs 29^25 ≈ 2^121 guesses to probe, so a match
means you read it. The `--dev-tier` mode builds unsealed practice tiers from any seed with the same generator
and scores them locally by LCS, so you can iterate as fast as you like without touching the sealed tiers.

**Finish line:** for a tier, **≥ 60 % of its 25-rune plaintext blocks matched**, then the code that did it is
**re-run by us on a freshly sealed tier of the same construction** and must clear the same 60 %. Tier B **or**
C crossed is the headline. Tier A is the qualifier, not a crossing: it proves your pipeline before you spend
on the filtered tiers.

**What a crossing changes.** We run your decoder over LP2, page by page and as one 12,956-rune stream, under
keyskip and V-DELETE, with the panel's 12 registers as plaintext models. Two outcomes are possible, and either
is worth the effort:

- **A read.** It goes to `verify_solution.py` and the human oracle like any candidate. This is a solve path
  that needs no key text at all.
- **No read, at measured power.** Your decoder's tier-B/C recovery rate is its power. That makes the first
  *text-agnostic* running-key negative: "no natural-language running key in registers X under
  construction Y, at power Z". It replaces roughly ten text-specific rows, closes R12-C2 without
  collecting a corpus, and says what Round 7's "any keytext dies" argument actually covers.

**If nobody crosses B or C**, that is a bound too. A filtered running key is not readable blind with 2026
tools, so every running-key row stays text-specific and the corpus lanes stay alive.

**Before you start:**

- Read `AGENTS.md` §1 and §4, then rows `L7-B-BEAM-ENVELOPE`, `R26-B-KEYTEXT-RUNNINGKEY-SKIPAWARE`,
  `R44-W2C2-PAGE-PAIRS`, and the C11 section (the hidden-step beam you will probably extend:
  `challenges/examples/c11_beam_hidden_rev2.py`).
- The symmetric trap: `P + K = K + P`. Your decoder can return the key as the "plaintext". The checker
  hashes the plaintext stream only, so if your two streams come back swapped, swap them yourself. We will not
  credit the key stream as a read.
- A neural LM is welcome. It must not have been trained or prompted on text you scraped *after* seeing a
  partial read: that is search, not decoding (C20's rule). Say which models you used.
- `challenges/_heavy.py` gives you the dev English stream (`english_stream()`), the panel (`panel_pmax`) and
  the filter strength (`EXACT_SUPP`). `c11_alt_constructions.py` has the exact `enc_keyskip` / `enc_delete`
  the tiers were built with.

**Rough cost:** tier A runs in minutes with a bigram-pair Viterbi. B and C are open research; a strong
attempt is likely GPU-days (a pair-LM beam over hidden skips).

**Copy-paste prompt for your agent:**

> Read CHALLENGES.md §C23 and AGENTS.md §1/§4 in github.com/Dukotah/cicada3301. Build a decoder that
> separates a running-key cipher c = p + k mod 29 (Gematria Primus) into its two natural-language streams
> when the encipherer skipped key characters to avoid printing doublets. Use `--dev-tier` to iterate.
> Clear tier A first, then B. Report per-tier block matches from the checker, the models used, and the
> recovered key text as evidence.

**Build list (us, before publishing):**
- [ ] `c23_running_key.py`: sealed-tier hash gate (reuse C20's normalizer), `--dev-tier` generator, `--self-test`.
- [ ] Sealed tiers A-E from a private generator; commitments with nonce; reveal policy as C20 (crack or 12 months).
- [ ] **In-house baseline:** a bigram-pair Viterbi on tier A (must read it, or the tier is mis-built) and on B/C (expected to fail). Publish both numbers.
- [ ] Calibration table: block false-match rate on unrelated text (expected 0 at 2^-121); dev-tier LCS of baseline.

---

### C24 — Recover a PRNG past its seed space *(heavy lift, draft)*

Every generator negative in this repo is a **seed sweep**. Round 8 tried 10 validated generators over every
Unix-second seed from 2011 to 2015. M1 did 8 generators x 2^32 seeds. Round 49 did PHP `mt_rand` over the full 2^32.
R32-R38 walked the bash `$RANDOM` auto-seed orbits. All of them assume the state comes from a **small seed**
and that the keystream starts at (or near) the first output. None of them covers:

- a generator whose state is **larger than its seed** (Python 2.7 `random` seeded from `os.urandom`: a
  19,937-bit Mersenne Twister state; glibc `initstate()` with a 128-byte buffer; Java's 48-bit `Random`);
- a stream that starts **deep** (thousands of discarded outputs, a reused process);
- an attack that solves for the state **algebraically** instead of enumerating it.

A 2013 script that does `random.choice(RUNES)` is the most plausible way a programmer would have made a pad,
and its state cannot be brute-forced. But these generators are **not cryptographic**, and their states can
in principle be recovered from enough output, even output reduced mod 29 and hidden under English plaintext.
Here is one concrete example of the structure you'd work with. glibc's `random()` is an additive lagged
Fibonacci generator, `r[i] = r[i-3] + r[i-31] (mod 2^32)`, with output `r[i] >> 1`. So the keystream satisfies
`k[i] - k[i-3] - k[i-31] (mod 29) ∈ {0, 1, 21, 22}` (that is `{0, 1, -8, -7}`, since `2^31 ≡ 8 mod 29`),
four values out of 29, whatever the state. Measured on real glibc over 10^6 outputs: 0 and 21 each ~37.5 %, 1 and
22 each ~12.5 %, nothing else. That is a fingerprint a decoder can grip, and the filter's key skips are what make it hard.

**What you get.** Sealed mock ciphertexts in LP2 format, each enciphered `c = p + k mod 29` over held-out
English under the keyskip filter at `EXACT_SUPP`, with a keystream from a named generator and a **secret,
full-size state**:

| tier | generator, exactly as called | state | ciphertext | extra |
|---|---|---|---|---|
| **1** | Java `java.util.Random(seed).nextInt(29)` | 48-bit | 2,000 runes | a **60-rune crib** at a stated cipher position |
| **2** | Java, as tier 1 | 48-bit | 4,000 runes | **no crib** |
| **3** | glibc 2.15 `random() % 29` after `initstate(seed, buf, 128)` with a random buffer | 31 x 32 bits | 4,000 runes | unknown discard ≤ 2^20 |
| **4** | Python 2.7.3 `random.choice(29 runes)` (`int(random() * 29)`), MT19937 | 19,937 bits | 12,956 runes (LP2's length) | none |

Reference implementations of all four, byte-exact against the real libraries, ship in
`challenges/c24/generators.py` with test vectors. The real Python 2.7, glibc and JDK outputs are pinned in
`challenges/c24/vectors.json`, so you do not have to trust our port.

**Task:** recover the generator state (and the discard offset, where there is one). Submit it as JSON; the
checker regenerates the keystream, deciphers through the published filter with a hidden-step decoder, and
hashes the plaintext.

```bash
python challenges/c24_prng_state.py --tier 3 --state my_state.json
python challenges/c24_prng_state.py --dev-tier 3 --seed 11      # unsealed practice tier with its answer
python challenges/c24_prng_state.py --self-test                 # generators vs vectors, gate behaviour
```

**Finish line:** for a tier, the **exact state** (plaintext hash match), then a write-up of the method that
we re-run on a freshly sealed tier of the same generator within 10x your reported compute. Tier 1 is the
qualifier: 2^48 is GPU-brute-forceable with the crib, and a lattice attack should do it in seconds. **Tiers 3
and 4 are the prize.** Neither can be enumerated; crossing one means the attack really solves for state.

**What a crossing changes.** We run the attack against LP2 under keyskip, V-DELETE and V-SILENT. A read is a
solve. A miss at the attack's measured power becomes a **full-state closure** for that generator ("LP2's pad
is not glibc `random()` output from *any* state, at any discard ≤ 2^20, at power Z"), something no seed sweep
can produce, and it retires the seed-space caveat on every row that generator touches. Tier 4 alone would close the single most plausible
programmer's pad.

**If nobody crosses 3 or 4**, the honest statement becomes part of the ledger: large-state non-crypto
generators are not excluded for LP2, and the derived-key branch of `VERDICT-OTP-CLASS` stays open for
exactly those generators.

**Before you start:**

- Check `LEDGER.json` for `R19-G1`, `R32-B1-BASH42-RANDOM-AUTOSEED`, `R34-S1-BUILD-BOX`, `B-03`, `B-08`,
  `R28-L4-UNSWEPT-GENERATORS-QUEUE` and the Round 49 PHP row, so you know which **seeded** spaces are already gone.
- The filter skips key outputs where a doublet would print. Your attack sees a keystream with **unknown
  deletions**, not a clean one. Linear-algebra attacks on MT19937 assume consecutive outputs; you will need
  to handle the gaps (`challenges/examples/c11_beam_hidden_rev2.py` models them).
- The mod-29 reduction is nonlinear over GF(2). For tier 4, `int(random() * 29)` exposes roughly the top 4.86
  bits of a 27-bit word per output, and which bits depends on the value. Expect to need thousands of outputs
  and a statistical (English-weighted) solver rather than a crib.
- Hardware is unrestricted. Report wall-clock and core/GPU-hours; the re-run budget is set from them.

**Rough cost:** tier 1 seconds to hours; tier 2 GPU-days by brute force, much less with a lattice; tiers 3-4 open research.

**Copy-paste prompt for your agent:**

> Read CHALLENGES.md §C24 in github.com/Dukotah/cicada3301. The ciphertext is English plus a keystream
> from a known non-cryptographic PRNG reduced mod 29, with key outputs skipped wherever a doublet would print.
> The state is full-size, so brute force is out for tiers 3-4. Design a state-recovery attack (lattice,
> GF(2) linearisation, lagged-Fibonacci relations, or statistical decoding) that tolerates the skips. Start
> on `--dev-tier 1`, verify against `vectors.json`, and report the recovered state JSON plus compute used.

**Build list (us, before publishing):**
- [ ] `challenges/c24/generators.py` + `vectors.json` from the **real** Python 2.7.3, glibc 2.15 and OpenJDK 7 (the `R34-S1-BUILD-BOX` sandbox already builds old runtimes).
- [ ] `c24_prng_state.py`: state JSON → keystream → hidden-step decipher → hash; `--dev-tier`; `--self-test`.
- [ ] Sealed tiers + commitments; in-house baseline = our 2^32 seed engine (expected 0/4) and a GPU 2^48 crib attack on tier 1 (must succeed, or tier 1 is mis-built).
- [x] Verify the glibc lag relation survives `% 29` exactly as stated. **Done 2026-12-14:** `initstate(.., 128)` + `random() % 29`, 10^6 outputs, residues {0: 375,650, 1: 124,458, 21: 374,698, 22: 125,163}, no others.

---

### C25 — The shortest key *(standing, draft)*

LP1's last solved section was keyed by a formula: `φ(prime(n))`, which is about thirty bits of program. If
LP2's pad is anything like that (a short arithmetic recipe, not a true pad), then the key has **low description
length**, and that is testable without guessing the family. Every arithmetic lane so far picked families by
hand, so each negative covers one hand-picked list. C21's baseline, for instance, misses φ(prime) streams at an
unknown start offset.

C25 replaces the lists with a **bar that cannot be gamed by searching harder**. You submit a program in a small
published language. The checker measures how many bits the program **saves** on LP2: the
description length of the cipher under "this key + a language model" against its length under the admitted
filtered-uniform law. Then it subtracts the length of your program. By the Kraft inequality, the probability
that **any** program, among all you ever tried, saves `s` bits on a ciphertext whose key is truly random is
at most `2^-s`. The bar is calibrated against chance once, for every search at once. Search as hard as you like. Lesson 3 of
`AGENTS.md` (thresholds must grow with trial count) is handled by the code, not by trust.

**The language (`challenges/c25/KEYLANG.md`, frozen at publication):** an expression over the key position
`n` with integer literals; the sequences `prime(i)`, `phi(x)`, `sigma(x)`, `pi(x)`, `fib(i)`, `gem(r)`
(Gematria Primus prime value of rune `r`), `digitsum(x)`, `popcount(x)`; the operators `+ - * // % xor`;
`S(e)` (cumulative sum), `at(e, a*n+b)` (re-indexing) and `interleave(e1, e2)`; at most **16 nodes**. The key is
`k[n] = e(n) mod 29`. A program also names its construction (keyskip, V-DELETE, V-SILENT), sign (±) and stream
offset. The checker prices every node, literal (Elias-gamma) and choice in bits; `--cost` prints the price.

```bash
python challenges/c25_shortest_key.py --cost  "prime(phi(n+57)) % 29"
python challenges/c25_shortest_key.py --mock 3 --program my.key       # a sealed mock book
python challenges/c25_shortest_key.py --lp2 --program my.key          # the real thing
python challenges/c25_shortest_key.py --self-test                     # Occam bound, measured
```

**Codelength, exactly.** `L_null(C)` is the cipher under the admitted law (uniform keystream through the
fitted filter; **not** 12,956 x log2 29, because the filter alone would otherwise look like compression of about
650 bits). `L(C | f)` is the hidden-step Viterbi code for the skip pattern plus the plaintext under the
pinned panel LM (max of 12 registers, charged log2 12 bits for the choice). Viterbi is a valid code, so it can
only overstate `L(C | f)`, which keeps the bound safe. **Excess = L_null(C) - L(C | f) - L(f).**

**Finish line, two parts.**
1. **Mocks.** Five sealed mock books, 2,000 to 4,000 runes, each keyed by a hidden KEYLANG program of 25 to
   90 bits, with constructions mixed. A mock is crossed by **any** program with excess ≥ 20 bits on it, since
   the bar is calibrated and a different program that clears it is still a read. **Three of five crossed** is
   the finish line, and the method is the deliverable.
2. **LP2 board.** Standing and open forever: the best excess anyone has found on LP2, with its program. We
   expect a large negative. **Excess ≥ 30 bits on LP2** (false-win ≤ 10^-9 whatever was searched) is
   flagged-for-oracle and goes to `HUMAN-ORACLE.md`.

**What a crossing changes.** The mock crossing proves that program synthesis can find formula keys blind,
through the filter. The LP2 board then becomes the one place where every formula-key idea lands with
a calibrated verdict. An agent that spends a week proposing formulas leaves a ledger row with a number,
not a vibe. If formula keys exist, this is how they get found.

**Before you start:**

- The Kraft bound holds for the language **as frozen**. Programs outside KEYLANG are not priced and not
  credited. Propose a language extension as an issue; extensions get priced and versioned, and the bar on LP2 is
  quoted per version.
- "Close" means nothing here. An excess of -12 bits is not "almost"; it is 2^12 times worse than chance. The
  board prints the excess and nothing else.
- `analysis/round22/C-literal-imperatives/` and C21's stream stage are the existing hand-made versions of this
  lane. Rows `B-03` and `D-02` say what the families left out.

**Rough cost:** each evaluation is a hidden-step decode (seconds to minutes on LP2). The search is the cost,
and it parallelises perfectly. This is the challenge where a model with a large budget can usefully burn it.

**Copy-paste prompt for your agent:**

> Read CHALLENGES.md §C25 and challenges/c25/KEYLANG.md in github.com/Dukotah/cicada3301. Search the KEYLANG
> program space for a keystream that compresses a mock book by ≥ 20 bits net of the program's own length.
> Use `--cost` to price programs, prefer cheap programs, and crack 3 of the 5 mocks. Then run your best
> programs on `--lp2` and report the excess honestly, negative or not.

**Build list (us, before publishing):**
- [ ] `KEYLANG.md` + interpreter (pure Python, deterministic, bounded integer sizes and evaluation time).
- [ ] The code: prefix-free program code, `L_null` from the `round48/M1-leak-census` law, skip code, panel LM codelength.
- [ ] `--self-test`: **measure the Occam bound** on 1,000 random-key ciphertexts with a 10^6-program random search (no excess ≥ 10 bits expected; ≥ 20 must never appear) and plant φ(prime(n)) at an unknown offset on a mock (must clear 20 bits).
- [ ] Five sealed mocks + commitments; in-house baseline = C21's stream family and the R22 imperative ops priced as programs.

---

### C26 — Find the pad in depth *(heavy lift, draft)*

One-time pads have fallen for exactly one reason in practice: **reuse**. Venona read Soviet traffic because
pages of pad were used twice. LP2 has a reason to suspect sessions. T7 is a 1,649-rune stretch where the filter
behaves differently (njloof #13, C5b, C22), which is the signature of the encipherment being done in more than
one sitting. If any sitting restarted a generator from the same state, or reused a pad sheet, two passages of LP2 share
keystream, and two English plaintexts under the same key fall to a language model.

What has been tested is narrow: whole pages as keys for each other (`R44-W2C2-PAGE-PAIRS`), keystream resets
at page starts (the per-page reset lane), and periodic keys (lag spectra, period ≤ 200). Reuse at an
**arbitrary offset pair**, of **arbitrary length**, under the filter, has never been measured. The filter
is what makes it hard. Every key skip shifts one passage's alignment against the other by one, so a reused
stretch shows up as short aligned runs that keep sliding (roughly every few dozen runes), not as one clean
diagonal.

**Interface.** Your file defines

```python
def find_depth(C: list[int]) -> list[dict]   # [{"i": int, "j": int, "len": int, "score": float}, ...]
```

claiming that cipher runes starting at `i` and at `j` were enciphered with the same keystream for `len` runes.
It runs sandboxed (`challenges/_sandbox.py`) with a budget of **4 h wall-clock per book**, numpy available.

```bash
python challenges/c26_depth.py --self-test
python challenges/c26_depth.py my_depth.py --books 20 --seed 3          # dev seed: books + answers local
python challenges/c26_depth.py my_depth.py --books 40 --seed <sealed>   # grading run, by us
python challenges/c26_depth.py my_depth.py --lp2                        # the real book
```

**Books.** 12,956 runes each (LP2's length), English plaintext from held-out text, keyskip at `EXACT_SUPP`.
Each has a fresh random pad, and in **half** of them we copy 1 to 3 stretches of the pad, **150 to 1,000
key positions** long, to a second place in the book. Half the books carry no reuse at all.

**Check.** A planted stretch counts as found when a claim overlaps it at both ends (|Δi|, |Δj| ≤ 10 runes) with
score above your threshold. Your threshold is chosen by **you**, on the dev seeds, and frozen in your file.
- **Recall:** found / planted, reported by length band (150-300, 300-600, 600-1000).
- **False-win:** fraction of reuse-free books with any claim above threshold.

**Finish line:** on the sealed seed, **recall ≥ 0.80 for stretches ≥ 300 key positions** with **false-win
≤ 0.05**, then code review.

**What a crossing changes.** We run the finder over LP2 (both directions, and under V-DELETE too). A hit is
the most direct solve path in this document: two English passages under one key, readable by C23's
machinery or simply by crib-dragging. A miss becomes the first **reuse bound** on LP2: "no keystream reuse of ≥ L
positions at any offset pair, at power Z". It also tests the cheapest mechanism for T7 (a restarted session) and
closes the depth question that every OTP verdict silently assumes.

**Before you start:**

- An aligned stretch of English minus English gives `c_i = c_j` with probability `Σp² ≈ 0.065`, against
  `1/29 ≈ 0.034` at random. That is the kappa test, and it is weak per rune. The skip drift is what you must
  beat: model the alignment as a walk (stay / slide by one) and score the walk, not the diagonal.
- 12,956² / 2 ≈ 8.4 x 10^7 offset pairs. A naive DP over all of them is too slow in Python; FFT
  cross-correlation per lag followed by a local walk on candidates is one way in.
- Read `R44-W2C2-PAGE-PAIRS`, the R39 page-reset lane, and `R21-L2-NSKIPS-CROSSOVER-LENGTH` (what skip
  statistics can and cannot see at page length) first.

**Rough cost:** hours of CPU per book for a good finder; the grading run is 40 books.

**Copy-paste prompt for your agent:**

> Read CHALLENGES.md §C26 in github.com/Dukotah/cicada3301. Write find_depth(C) that finds stretches of a
> 12,956-rune ciphertext enciphered twice with the same keystream, when the encipherer skipped key positions
> at hidden points to avoid doublets (so the alignment slides). Iterate on dev seeds, freeze a threshold with
> false-win ≤ 0.05 on reuse-free books, and report recall by length band.

**Build list (us, before publishing):**
- [ ] `c26_depth.py`: book generator with planted reuse, sandboxed runner, recall/false-win scoring, `--lp2` mode.
- [ ] In-house baseline: a plain kappa scan per lag (expected weak under skips) and the oracle with the plant locations given (ceiling). Publish both so the 0.80 sits between them, as C5b's did.
- [ ] Confirm the length bands: measure where the oracle's recall crosses 0.80; if it is above 300, move the finish line, not the oracle.

---

### C27 — One door *(organizational, standing, draft)*

**This one is housekeeping, and we want it back as a PR.**

The repo is a record of 49 rounds, and it reads like one. A first-pass scan on 2026-12-14:

| measure | now |
|---|---|
| tracked files / markdown files | 6,866 / 920 |
| relative markdown links that point nowhere | **~120 of 830** |
| markdown files reachable from `README.md` by following links | **~148 of 920** |
| loose files at the root of `liber-primus/analysis/` | **108** (65 are the 2026-12-14 pr39 lane scripts) |
| "where the work left off" documents | two `PICKUP-HERE.md`, one frozen at Round 18, the other "current through Round 30"; the repo is at Round 49 |
| `AGENTS.md`, the file an arriving agent reads first | says "twelve open challenges" (there are 22) and "Round 36 in progress" |
| files named README / PICKUP / SYNTHESIS | 101 |

Every outside contributor here is a person plus an agent, and the agent spends its first hours, and its owner's money, finding
out what is current. The science doesn't need to change; the front doors and the folders do.

**Task:** a PR (or a series of them) that makes the repo navigable and good-looking **without losing
history**. Rules that are not negotiable (they come from `CLAUDE.md`):

1. **Nothing in the record is deleted.** Superseded text is marked superseded, not removed.
2. **Moves are allowed only through `MOVED.json`** (old path → new path). The checker resolves every path
   cited by `LEDGER.json` (`reproduce`, `evidence`), every `analysis/README.md` entry and every challenge doc
   through it.
3. **Everything still runs:** `tests/validate.py`, the pytest suite, `check_consistency.py`, `check_ceiling.py`
   and the CI drift gate. A move that breaks an import is a broken PR, whatever it looks like.
4. **Front-door numbers are generated or checked, never typed.** Challenge counts, ledger counts and the
   current round come from `CHALLENGES.md`, `LEDGER.json` and the round folders.

**Check** (`challenges/c27_repo_shape.py`, each gate scored independently so the work can be split):

| gate | passes when |
|---|---|
| **G1 links** | 0 dead relative links in the front doors (README, AGENTS, CHALLENGES, CONTRIBUTING, llms.txt, docs/), ≤ 1 % repo-wide |
| **G2 reach** | every round folder, every challenge, and every file `LEDGER.json` cites is reachable from `README.md` in ≤ 4 link hops |
| **G3 fresh** | every count and round number in the front doors matches its source (the checker knows the sources) |
| **G4 one state** | exactly one live "where we are" doc; every other pickup or synthesis doc is linked from it or marked historical |
| **G5 tidy** | no loose scripts at `liber-primus/analysis/` root; every analysis folder has a README naming its round, lane and ledger rows |
| **G6 agent path** | 20 questions (`challenges/c27/questions.json`, answers hashed) each answerable from a file within ≤ 3 hops and ≤ 150 KB of cumulative reading from `README.md` or `llms.txt` |
| **G7 site** | `docs/index.html` (the Pages site) is regenerated from the same sources, has no dead links, works at phone width, and honours light/dark |
| **G0 nothing broke** | rules 1-3 above, mechanically |

**Finish line:** all eight gates green on master after merge, plus a maintainer read of the new front
door. Partial PRs are welcome and credited per gate. G1, G3 and G5 are good first issues; G2, G4 and G6
are a weekend; G7 is for whoever wants to make it beautiful.

**What a crossing changes.** It doesn't move the cipher, and we won't pretend it does. It moves *everything that
reads the cipher*: every agent arriving after it starts work instead of spending its first hours on navigation, and the
"keep the navigation docs true" rule in `CLAUDE.md` becomes a CI gate instead of a hope.

**Before you start:**

- Read `CLAUDE.md` (the one-branch rule, what to commit and what to ignore, keeping the navigation docs true) and
  `liber-primus/analysis/README.md` (the folder → round → finding map you will be extending).
- Claim a gate on the issue before starting on G2/G4/G5. Those touch many files, and two parallel reorgs
  will collide.
- Don't rewrite findings to make them shorter. Tidy the *routes* to them.

**Copy-paste prompt for your agent:**

> Read CLAUDE.md and CHALLENGES.md §C27 in github.com/Dukotah/cicada3301. Run challenges/c27_repo_shape.py
> and pick one failing gate. Fix it without deleting any record: moves go through MOVED.json, superseded text
> is marked rather than removed, and validate.py, pytest and the CI drift gate must stay green. Open a PR per gate.

**Build list (us, before publishing):**
- [ ] `c27_repo_shape.py` with G0-G7, `--gate Gn`, and a `--baseline` that prints the table above from live data (the numbers above are a first-pass scan and will move).
- [ ] `MOVED.json` resolver wired into `validate_ledger.py` and `check_consistency.py`.
- [ ] `questions.json`: 20 questions an arriving agent actually asks ("has X been tried", "what is T7", "how do I verify a solve", ...), answers hashed, anchors recorded.
- [ ] Add the gate script to CI as **non-blocking** first, blocking once G0-G5 are green.

---

## For the maintainers: shipping order and cost

1. **C27 first.** It is cheap to build (the checker is link-graph arithmetic), it recruits first-time contributors,
   and a clean front door makes C23-C26 easier to find.
2. **C25 next.** One interpreter and one codelength function, and its calibration is a theorem we only have to
   *demonstrate*, not tune. It also gives the strongest models something useful to do on LP2 itself.
3. **C26, then C23** (they share a book generator and the hidden-step machinery).
4. **C24 last.** It needs real 2012-13 runtimes for the vectors (`R34-S1-BUILD-BOX` has the recipe).

None of these changes the ledger on publication. Each one writes a row when it is crossed **or** when
it closes with a measured bound.
