# Round 50 — fresh eyes, aimed at a solve

_Opened 2026-12-21. Coordinator: Claude (Opus 5.5), taking the project over at the owner's request with the brief
"go in with an open mind; don't let previous work or MDs limit your thinking; move the needle toward a solve; don't
destroy previous work"._

## What is different about this round

Rounds 19-49 were governed by `ARMADA-DOCTRINE.md`. This round keeps the parts of it that are simply good science
(a planted positive control before any negative is trusted; report coverage with power; persist statistics; a
bar-crosser goes to the oracle, nothing is auto-certified) and **drops the parts that anchor thinking**: lanes are not
required to start from the ledger's framing, one lane is forbidden from reading the repo's prose entirely, and every
lane is asked first "what would you do if this were day one?". Nothing existing is deleted or rewritten; where a lane
contradicts an older claim, the older passage is marked superseded, not removed.

## Coordinator pre-checks (2026-12-21, before any lane ran; `precheck.py`)

1. Doublets are suppressed **across word gaps** (23/2,895 = 0.79 %) as well as **inside words** (63/10,060 = 0.63 %).
   So the anti-repeat filter ran on the rune stream with no space symbol in it: the printed spaces are a separate
   layer added after, or independent of, the filtered stream. (Bears on L1 and L3.)
   _[Inference SUPERSEDED by R50-L5 (FOUND-ERROR): equal suppression is also what a filter comparing with the last
   emitted rune gives when plaintext spaces are carried through. The numbers stand; the 'separate layer' reading does not follow.]_
2. LP2 is not over-uniform: unigram chi² 26.4 (null of filtered random streams 26.0 ± 6.9, 56th pct); off-diagonal
   bigram chi² 841 (null 810 ± 40, 79th pct). No sign of a balanced/permutation-block key.

## Lanes

| lane | idea | why it can move the needle |
|---|---|---|
| **L1 SPACE-GEN** | Treat the printed word spacing as an *output of the key generator* (decoy spacing drawn from the same seeded PRNG). Table-free exact tests (draw→length must be a function / monotone) over enumerable and time-seeded generators. | Plaintext-independent, language-independent, zero false positives. If the spacing came from a seeded PRNG, this finds the seed without ever decoding. |
| **L2 COLD-READ** | An anchor-free cryptanalyst who may not read any repo prose. Raw transcription + LP1 solutions only. Forms its own hypotheses, tests the best with plants. | Independent read not shaped by 49 rounds of framing. |
| **L3 AUTHOR-PROGRAM** | Reconstruct the 2013 program. Hunt for a **single mechanism** that produces all the oddities at once (80.75 % soft anti-repeat, T7 session drift, orderless English-like spacing, 2-rune-word deficit), then derive and test new predictions. | Mechanism first, then key; each mechanism names a decoder. |
| **L4 SEQUENCE-ZOO** | Re-audit the community's "OEIS sequences are dead" closure (LiberPrayground: 294k seqs, first 40 terms, *rigid* decoding — blind after the first rejection under key-skip). Re-run every OEIS sequence plus a generated arithmetic-function zoo, skip-aware, at every section/paragraph/page start. | Cicada's last solved page used a number-theoretic keystream (φ(p)) with interrupters; the community closure of that space used an instrument that could not see a key-skip hit. |
| **L5 RED-TEAM** | Attack the consensus claims that, if wrong, reopen everything: "OTP-class", "machine-applied filter", the coordinator pre-checks, and the transcription/segmentation the spacing lanes rely on. Reports FOUND-ERROR / NO-ERROR-FOUND. | Every past breakthrough here came from finding our own error. |

Compute: 8 cores / 15 GB shared; each lane ≤ 2 worker processes, long jobs backgrounded with progress files.
Lanes write files only; the coordinator commits.
