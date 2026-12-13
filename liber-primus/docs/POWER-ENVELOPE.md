# Power envelope: which instrument can actually read what

This page exists because the expensive mistakes in this campaign were never wrong answers — they were *powerless*
instruments: a keyskip sweep with power 0.000 that closed the glibc family and had to be withdrawn, a deletion sweep
running at a budget its decoder could not use, an eight-window pass re-deriving a verdict the ledger already held, a
key-independent exclusion believed to cover periods to 300 when it is blind past about 15.

So: for each construction class, what the instrument is, whether its power was measured, and where it stops. Everything
below is a claim id you can check in `analysis/map-ledger.jsonl`.

## Read with power

| construction | instrument | measured power | state |
|---|---|---|---|
| A generator stream, repaired on a would-be repeat | exact stream decoder over (position, repairs) | four fixtures recovered at **1.0000**; a genuine plant reads −11.37/window against −13.88 median and −13.75 max over 200 wrong seeds (`K-INST-147`, `K-INST-150`) | six families × raw and redrawn streams, verified against libc, CPython, MT19937's published output and the repo's Java LCG (`K-INST-149`); grid running, zero hits |
| A periodic key, repaired | exact Viterbi over phase, repair only where the ciphertext allows | **1.0000** on six plants (`K-INST-138`); the cheaper free-step decoder costs **0.04 nats** on the same plants, so its rows stand (`K-INST-157`) | closed for lengths 12, 14, 15 on the corpus (`K-INST-128`), and read at 12 with the masked decoder — mean −13.6463/window, none within a nat of plaintext (`K-INST-158`) |
| Plaintext at page level, any construction | window count through the 0.62-power recognizer (threshold 1.786, 1% per-window FPR) | real pages **11.0%** and **7.5%** of windows; forty wrong keys **0.0%**; plants 4.2–4.4% (`K-INST-154`, `K-INST-155`, `K-INST-160`) | the gate in `analysis/gate_decode.py`, referenced from `AGENTS.md` §3 (`K-INST-159`) |

## Read with power, but the search is the bottleneck

| construction | instrument | measured reach | state |
|---|---|---|---|
| A periodic key of length 16 | hard-EM search, 1024 restarts | **hit 1.00 in 1042.9 s**; at 256 restarts hit 0.19 in 122.4 s, so the budget is not optional (`K-INST-161`, `K-INST-162`) | first length with no statistic behind it; corpus pass queued, 56 blocks ≈ 16 h |
| Length 17 | same | hit 1.00 in 432 s (`K-INST-125`) | not read on the corpus |
| Length 18 | same | fails at 64 restarts (`K-INST-119`) | unread and unaffordable at present settings |
| Seven-rune keys | — | 17.2 billion keys at 12.4 h a page at a sixty-rune prefix | `K-OPEN-22` |

## Coverage matrix: what the existing runs actually vary

Every interior gap this campaign has found was found the same way — by asking what the runs do *not* vary. As of this
revision the periodic family has been read like this:

| dimension | covered | not covered |
|---|---|---|
| length, additive sign | 9, 12, 14 fully; 15 at 39 of 56 blocks; 10, 11, 13 running (`K-INST-165`) | 17 read on plants only (`K-INST-125`); 18 unreachable at 64 restarts (`K-INST-119`) |
| length, Beaufort sign (`c = k − p`) | plants at 6 and 12 recover whole (`K-INST-167`); the 12-rune corpus pass just started | no corpus length has finished under this sign |
| restarts | the budget at 16 is 1024 and not 256 — measured, not assumed (`K-INST-162`) | whether 512 suffices at 13–15 |
| alphabet / transcription | one transcription (73 pages, 15 933 runes), cross-checked against an independent one for the doublet statistic (`K-EXT-16`) | the page images' glyph counts (a reader's job, `K-COR-86`) |
| null | searched shuffles for the corpus (`K-INST-114`, `K-INST-141`) | evaluation-only nulls are recorded as traps, not used (`K-INST-158`) |
| mechanism | repair, with an exact inverse (`K-INST-147`) and a masked periodic Viterbi (`K-INST-138`) | null insertion, which upstream's C9 reader handles and we have not run (`K-INST-153`) |
| key source | generator families at 507 of 606 cells (`K-INST-163`), library texts (sweep running, `K-INST-164`) | a source outside both, which is `K-OPEN-01` |

## Closed, with the closure's scope stated

| construction | how it was closed | what it does **not** cover |
|---|---|---|
| Chain addition and plaintext autokey, lags 1–8 | 2 240 tests, max excess +0.1848 where genuine cleartext gives +0.4267 (`K-INST-123`) | keys that change per page, or a chain with a non-additive bijection |
| The payload as keystream | one four-rune match under `b%29` dies under the other three mappings (`K-INST-135`) | a payload-derived key that is not the stream itself |
| The book's own rune stream as pad | every offset, forwards and reversed, under the repair model (`K-COR-70`) | texts outside the book |
| Library running keys | upstream's order-free sweep at every offset, 84 of 99 texts, 0 flags (`K-EX-03`, superseded) | **not re-run with the masked repair decoder** — that is now cheap (0.15 s per text-page) and is the one closed door whose instrument predates the mechanism |
| Number-list plaintext among the stored candidates | 54 of 56 twelve-rune candidates, 22–29 distinct runes (`K-INST-124`) | plaintext that is not a candidate |

## No instrument with power

This is the honest column, and the one worth reading twice.

| region | why nothing reads it |
|---|---|
| Periods 17–300 under the repair rule | coincidence-at-lag reads z 0.73–1.99 at period 20 where the null band is 3.03 ± 0.45 — the alignment shift and the decay of English coincidence with lag together kill the leak (`K-INST-156`). Upstream's "rigid period to 300" and the external toolkit's "κ to 300" both rest on statistics a repairing stream destroys, and the toolkit says as much about periodic IoC |
| A single-page two-layer read | at L=240 the construction is non-identifiable in the COLLIDE direction: a rival English plaintext with a legal shift trajectory reproduces the ciphertext at 0.88–0.95 of plants (`K-OPEN-24`) |
| The code pages | page 66 is the only page with no runes at all and no page in the transcription carries a non-rune character, so the codes exist only in the images: this is a reader's door, not a search's (`K-COR-86`) |
| An external pad | nothing in ~200 texts, the archive, or the images; `K-OPEN-01` stays open with no instrument pointed at it |

## What would move the answer

1. **Finish the three interior gaps now running** — lengths 10, 11 and 13, and the Beaufort sign at 12. Each is a hole in
   what "the short lengths are closed" means, and each costs hours, not days.
2. **The library re-read with the masked repair decoder** — the only closed door whose instrument predates K-INST-132, and
   the exact stream decoder makes it ~0.15 s per text-page. Running now; its hit criterion was fixed before the answer
   (`K-INST-164`).
3. **Length 17 on the corpus** once 16 lands, at 1024 restarts. Beyond that the search stops being affordable, which is a
   budget fact and not a cryptographic one.
4. **A reader for the images** — the code pages and the magic square are vision tasks with no computational door.
5. **A RECOVER-direction result at L=240**, which is what would make a two-layer reading mean something again.
6. **The C9 null-insertion reader over the corpus** — vendored, adjudicated elsewhere at 0.88–0.95 of plants with a 0.00
   wrong-key false-positive rate, and never pointed at the book here.
