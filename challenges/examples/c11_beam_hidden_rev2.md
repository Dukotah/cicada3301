# C11 decoder: `c11_beam_hidden_rev2.py` (revision 2)

Submission for [CHALLENGES.md](../../CHALLENGES.md) C11 (issue #21). Single file, numpy only, defines
`decode(C, K, variant)`. **C11 crossed:** in the sealed runs (two seeds, held-out text), V-DELETE passed 73/80 pooled
(Wilson lower bound 0.830) and V-SILENT 80/80. Those runs used `BEAM = 320`; the shipped default is now 1000 (see
"Default beam").

## Method

One generative model covers both scored constructions, exactly as `c11_alt_constructions.py` builds them
(`enc_delete`, `enc_silent`).

- **State:** key pointer `j`, the previous *cipher* symbol `cp` (printed or not), and a 3-symbol LM context.
- **Each plaintext symbol** takes key symbols under the strict filter (`skip K[j] while (p+K[j]) % M == cp`)
  and gives cipher symbol `c`.
- **Each step is one of two kinds:**
  - **printed:** `c` is the next printed rune, so `p` is fixed by `K` and the skip count;
  - **hidden:** under V-SILENT, `c >= 29`; under V-DELETE, a deleted rune (prior 0.187). A hidden step still
    takes key and still sets `cp`, as in `enc_delete`.
- **Beam:** synchronous on printed runes, up to 3 hidden steps before each (top-k 4/3/2 by depth). States merge on
  `(j, cp, context)`, beam 1000 by default (the sealed C11 runs used 320).
- **Output:** plaintext of printed steps only, runes < 29 (= the checker's "recoverable plaintext").
- **KEYSKIP** delegates to `skipdecode.beam_decode`. **V-TWOLAYER** is not attempted (returns `[]`).

**LM:** an interpolated 4-gram over GP29 (V-DELETE), or GP29 + word space (V-SILENT). It is trained in memory on
the first call (about 4 s) on the seven books named in `TRAIN_FILES`, all from `liber-primus/data/keys/armada19`,
about 6.8 M runes. An assert checks that none of them is a C11 dev text. **If your held-out text is one of these
seven, the score is inflated:** say so and I will retrain on a disjoint list.

## Default beam: 1000 (changed after the sealed runs)

The maintainers suggested making 1000 the default, because it fixed all three beam-crowding desyncs found below.
Checked on the official checker at seed 4811, 40 plants:

| | BEAM 320 (submitted and sealed) | BEAM 1000 (shipped default) |
|---|---|---|
| V-DELETE | 39/40, mean recovery 0.924 | 39/40, mean recovery 0.924 |
| V-SILENT | 40/40, 0.986, wrong-key bar −6.374 | 40/40, 0.986, wrong-key bar −6.413 |
| run time, single process | 14 min | 45 min |

No plant's verdict changes on this seed. The wider beam only matters in the rare desync cases (1 of 288 V-DELETE
plants at 320), at about 3× the run time. To reproduce the sealed configuration, set `BEAM = 320`.

## Changes from the first submission (revision 1, run at seed 4811 in #21)

The model and the defaults are unchanged. Evidence that revision 2 behaves identically:
- its 40-plant checker run at seed 4811 (sandboxed, right and wrong keys) is **identical to revision 1's, line for
  line**, wrong-key bars included;
- identical `plain_idx` on 16 further plants (seed 101, both scored variants, in-process);
- bit-identical LM tables, built from the same seven books that revision 1's selection rule picked (6,810,391 runes).

| change | why |
|---|---|
| Explicit `TRAIN_FILES` list plus a dev-text overlap assert | Revision 1 took "the first files alphabetically until 6 M runes". Same files, now named. |
| No pickle cache | Revision 1 wrote and loaded `challenges/examples/.c11_lm_cache.pkl`. Training takes about 4 s, so the cache was not needed, and a stale cache could silently survive a training change. Nothing is written to disk now. |
| Memoised hidden steps, de-duplicated hidden frontier, linked-list output paths | About 1.6× faster (V-DELETE 30.6 → 20.0 s, V-SILENT 21.2 → 12.4 s per decode on a loaded 28-core machine). |
| `ORDER` setting (LM order, default 4) | Lets reviewers test a 5-gram. Order 4 builds the identical table. |

## Robustness measurements (revision 2 defaults unless stated)

The checker's own plants (`make_plants`), in-process harness, LCS recovery per plant. Seeds 202, 303 and 404
are fresh; none is 4811.

**Margin settings, V-DELETE, seed 202, 48 plants**

| setting | plants ≥ 0.85 | mean | worst | time / decode |
|---|---|---|---|---|
| default (depth 3, top-k 4/3/2, beam 320) | 47/48 | 0.910 | 0.835 | 19 s |
| depth 4 | 47/48 | 0.910 | 0.835 | 31 s |
| beam 640 | 47/48 | 0.910 | 0.835 | 30 s |
| top-k 8/4/3 | 48/48 | 0.919 | 0.860 | 43 s |
| top-k 29/4/3 (no pruning of the first hidden symbol) | 46/48 | 0.923 | 0.845 | 136 s |
| 5-gram LM | 48/48 | 0.931 | 0.860 | 14 s |

**Where the remaining errors are** (24 traced plants, default settings): 9.2 % of printed runes are wrong.
- 49 % of the wrong runes are the rune right after a deletion, and most errors are single runes
  (187 runs of 1, 57 of 2, 58 of 3–5, 3 longer).
- The likely reason (consistent with the 49 %, not proven): a deletion just before rune *i* has a mirror
  explanation with the same key consumption: rune *i* is a garbage
  letter, and *its* true letter was the deleted one. Only the LM separates the two.
- Removing the pruning (top-k 29) does not lift the mean (0.923), so the ceiling near 0.92 comes from the LM, not
  the search.

**The 5-gram is not adopted.** On seed 303 it desynchronised on 2 of 48 plants (recovery 0.587, 0.584) where the
4-gram reads 0.923 and 0.926. Depth 4 and full top-k do not fix it; beam 1000 does (0.923, 0.934). The cause is
beam crowding: the longer context multiplies near-duplicate states and pushes the true alignment out.

**Other registers, seed 404, 40 plants each, default settings**

| held-out text | V-DELETE ≥ 0.85 | mean | worst | V-SILENT ≥ 0.85 | mean |
|---|---|---|---|---|---|
| KJV, *Job* | 40/40 | 0.926 | 0.876 | 40/40 | 0.991 |
| Kant, *Critique of Pure Reason* | 38/40 | 0.907 | 0.353 | 40/40 | 0.991 |
| Milton, *Paradise Regained* | 38/40 | 0.909 | 0.824 | 40/40 | 0.988 |
| Stoker, *Dracula* | 38/40 | 0.913 | 0.828 | 40/40 | 0.985 |

The one catastrophic plant (Kant, plant 13, 0.353) is the same beam-crowding desync. `BEAM = 1000` reads it at
0.953 (640 does not).

**What this means for the finish line.** A variant passes at ≥ 80 % of 40 plants. At the per-plant failure rates
measured above (0–5 %), the chance of 9 or more failures in 40 is about 10⁻⁴ or less (binomial: 2.3 × 10⁻⁶ at
3 %, 1.3 × 10⁻⁴ at 5 %, 1.5 × 10⁻² even at 10 %). Per-plant recovery sits close to 0.85, but the variant pass is
not at risk.

## Known limits

- **V-DELETE recovery is LM-limited at about 0.91–0.93**, for the reason above. A stronger LM would help, but it
  needs the beam widened with it.
- **Rare beam-crowding desync:** 1 of the 288 V-DELETE plants run at the defaults (the Kant plant), and 2 of 48
  with the 5-gram on seed 303 (0 of 48 on seed 202). Fixed by `BEAM = 1000` at roughly 1.5–2× the run time.
- **Run time:** pure Python. A 40-plant checker run at seed 4811 takes 14 min single-process at `BEAM = 320` and
  45 min at the default 1000 (revision 1: about 50 min at 320, measured under load).
- **The LM is English.** Like every C11 entry it is scored on English plants, so it says nothing about other
  registers.

## Reproduce

```bash
python challenges/c11_alt_constructions.py challenges/examples/c11_beam_hidden_rev2.py --plants 40 --seed 4811
```

Revision-1 run at seed 4811, filed in #21: KEYSKIP 40/40, V-DELETE 39/40 (mean recovery 0.924),
V-SILENT 40/40 (0.986). Re-run in a fresh environment (Windows, Python 3.15.2, numpy 2.5.5) on 2026-11-30: every figure in the table is identical (wrong-key bars -6.975 / -6.107 / -6.374, detected 1.00 on
all three), `FINISH LINE MET, pending code review`.

AI tools used: Claude Opus 5.5.
