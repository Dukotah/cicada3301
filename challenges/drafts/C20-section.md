# C20 draft for CHALLENGES.md (not yet merged; CHALLENGES.md is untouched)

## 1. "At a glance" table row (insert after the C18 row)

```
| **C20** | Break a sealed mock book *(heavy lift, opened 2026-12-13)* | cryptanalysts, decoding people, anyone with a good idea | days to open-ended | `challenges/c20_mock_book.py` | the full plaintext of one tier (sha256 match) | 0 of 3 tiers crossed; blind baseline reads 0/3 |
```

## 2. Section (insert after C18, before "Rules that apply to every challenge")

### C20 — Break a sealed mock book *(heavy lift, opened 2026-12-13)*

Every other challenge here hands you the construction family. C11 says "the encipherer deleted runes", C9 says
"the encipherer inserted nulls", C17 asks you to *invent* the family. Real Liber Primus 2 hands you none of that:
it hands you 12,956 runes and nothing else. So the question the whole programme rests on has never been asked in
the form we'd need it: **given only a ciphertext that looks like LP2, can any of our tools, or yours, get the
plaintext out?** Ledger row `H-01` named the idea (a mock book with a known answer) and never ran it. This is it.

We made three ciphertexts of 1,500 to 2,000 runes each, shaped like LP2 pages: Gematria Primus runes, word marks
(`-`), sentence marks (`.`), line breaks (`/`), page breaks (`%`), a doublet rate in LP2's range (0.66 % to
0.85 %; LP2 is 0.66 %), and a few spliced `ᚠ` interrupters that do not advance the key, as on the solved pages.
Each has a secret construction and a secret key, and a plaintext that is lightly edited public-domain English
that is **not** in this repository. We committed to the plaintexts by hash before publishing anything. Nobody,
us included, can move the answer now.

| tier | what we tell you | what we don't |
|---|---|---|
| **1** | the construction comes from a **published** family: a periodic-keyword Vigenere cipher, run through the LP2 doublet filter, with F interrupters | the keyword, and the exact filter |
| **2** | the construction is a member of **C17's known construction space** | which one, and where the key comes from |
| **3** | the construction is **not on any list we have published**; it is hand-plausible for 2013-era Cicada and keyed from something a solver could in principle find | everything else |

All three plaintexts are English (the register is a clue, not a secret: it is the one we can score).

**Task:** produce the plaintext of a tier. Any method. The ciphertext is `challenges/c20/tier{1,2,3}.txt` in the
transcription format of `liber-primus/data/krisyotam_runes.txt`.

**Check:**

```bash
python challenges/c20_mock_book.py --tier 2 --plaintext my_reading.txt     # runes or Latin letters
python challenges/c20_mock_book.py --self-test                            # no private files needed
```

The checker normalizes your text (runes as they are; Latin letters through the repo's own transliteration, one
word at a time, so a digraph never straddles a word), hashes it, and tells you whether the **whole** plaintext
matches and how many of your **100-rune blocks** match a committed block. The commitments are in
`challenges/c20/COMMITMENTS.json`: plaintext = Gematria Primus rune indices 0 to 28, each as two ASCII decimal
digits, concatenated, SHA-256 of that string; blocks are runes `[100b, 100b+100)` of the same string. Per tier the
block hashes sit among random decoys in a sorted set of 30, so the plaintext length is not given away. We also
commit to the SHA-256 of the private generator source, the SHA-256 of each tier's parameters (with a private
128-bit nonce), and the date. Exit `0` = full match, `2` = at least one block, `1` = none.

**Finish line:** the **full plaintext of one tier**, hash matched. The plaintext of a tier is the rune string its construction actually enciphered and printed (if a construction discards plaintext runes, the survivors). Partial-block matches are not a finish line;
we note them on the board by tier and method, because a method that reads half a tier is information about
where the cipher stops being readable. Per tier: the first to cross gets credit in the ledger, the hall of fame
and the reveal.

**What a crossing changes:** a crossed tier 1 or 2 means a decoder was built that reads an LP2-shaped cipher it
was not told the construction of, and the open question becomes what LP2 needed that the tier did not. A crossed
tier 3 would be the first end-to-end evidence that this class of cipher is breakable blind at all. **If nobody
crosses tier 2 or 3**, that is the honest outcome we are most prepared for: it bounds what our tools and yours
can do against a cipher of LP2's shape with the construction withheld, which is a better statement of the
programme's reach than another negative that assumed the construction.

**Reveal policy:** a tier is revealed (generator source, secrets, plaintext, construction) when it is cracked and
the method has been reviewed, or **12 months after 2026-12-13**, whichever is first. Anyone can then verify
that the generator's hash, the tier's file hash and the plaintext hash all match what was committed on the
opening date. Until then the generator and secrets exist only on the maintainer's machine.

**Calibration (the rule on us):** the gate is a hash comparison, so its false-win rate is 2^-256 per attempt,
not something to tune. `--self-test` builds a synthetic tier at run time and shows what the gate does: a full
match exits `0`; one wrong rune fails the full hash and still credits the other blocks (exit `2`); one inserted
rune destroys every later block (so partial credit means *aligned* partial credit); unrelated text exits `1`;
runes, Latin, case and punctuation normalize to the same plaintext. It also checks the published tier files and
commitments against each other. What a hash cannot guard against is a plaintext found by *other* means than
breaking the cipher, e.g. searching a text archive for the passage; the plaintexts are edited (about one word in
ten dropped and one pair in twelve swapped) so that search does not match.

**Before you start:**
- This is C0 with a ground truth. You are not asked to solve LP2, and nothing here tells you anything about LP2's
  plaintext. What it measures is your tool.
- The first thing to read is what the ledger has already shown about instruments that assume a construction:
  [`AGENTS.md`](AGENTS.md) section 1 and rows `L7-B-BEAM-ENVELOPE`, `R48-M1-C11-ALT-CONSTRUCTION-BASELINE`, `H-01`.
- The decoders already committed (`c3`/`c9` reference beam, `examples/c11_beam_hidden_rev2.py`,
  `examples/c9_vnull_luxia.py`) all take a key as input. None of them takes a ciphertext alone. Recovering the
  key, not applying it, is the heavy part of tiers 2 and 3.
- No sandbox: this is pure analysis, so `c20_mock_book.py` takes a plaintext, not code. Say which tools you used.
- Don't submit guesses to probe the hashes. The checker prints nothing but how many of your blocks match, but a
  determined prober who learns a block matches has learned that block's plaintext. We will not pretend that is
  not information; it is credited as what it is (a partial block), not as a crossing.

**Baseline (blind, run in-house 2026-12-13, `python challenges/examples/c20_baseline.py`):**

| attacker (maintainers, 2026-12-13) | tier 1 | tier 2 | tier 3 |
|---|---|---|---|
| C3 reference beam handed each of the 41 `data/keys/thematic.txt` words as a repeating key (first 120 runes), best English score per quadgram; noise is below -6 | -6.76 no read | -6.81 no read | -6.95 no read |
| every committed decoder that reads a ciphertext without a key | none exists | none exists | none exists |
| family-aware key scans we are not publishing (they would name the families), 40- and 120-rune windows, replication required across windows | **not located** | **not located** | **not located** |

Read this honestly. The first row is a floor: no committed tool reads a tier blind, which is what we expected. The
third row is the finding that sets the difficulty: **our in-house family-aware scans do not locate tiers 2-3; the
dictionary baseline does not read tier 1.** The scans cover every key text in this repository as a running key at
every offset, every word in the repository's keyword lists as a repeating key at every phase, and prime-derived
and totient-derived streams (with every affine re-labelling) at every start, and a candidate counts as located only
if it replicates across windows. (An oracle scan that is told tier 3's exact construction family does find its key, as it should: that tier is crossable by someone who guesses the family, and not by a scan of what we already hold.) Tiers 2 and 3 were deliberately made so that no key material in this repository
and no standard arithmetic stream is the key. That is the point: C20 measures what our search space misses, so
a tier that our own search space finds would measure nothing. Tier 1 is a published family with a keyword outside
every list we hold. Our own baseline does not read it either, and it is the only tier where a cleverer attack
on a *known* construction is the whole question.
The tiers are ordered by how much we disclose, not by how hard they are.
