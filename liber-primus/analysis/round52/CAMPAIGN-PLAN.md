# Round 52 (C28, #82) Campaign Plan — Tell M3L from the coin

**Contributor:** `aadct`  
**Branch:** `round52-m3l-coin-cpu`  
**Issue:** https://github.com/Dukotah/cicada3301/issues/82  
**Date:** 2027-01-02  
**Environment:** VPS CPU only (`4 vCPU EPYC 9454`, Python 3.14.4, NumPy 2.5.5; zero `scipy`/`numba`, zero GPU).

## Research Question
Is there a ciphertext-only statistic that separates **M3L** (strict anti-repeat filter inside every true word, cleared at every true word start, printed word lengths shuffled) from the **coin filter** at power ≥ 0.80 and FPR ≤ 0.05 on sealed plants of LP2 length ($N = 12{,}956$) across letter-wise **English, Latin, and Old English**?

Both coin baselines are tested explicitly:
1. **Pinned coin** (`supp = 0.813`, $p_0 = 0.187/29 = 0.006448$, $E[D] = 83.54$) — exact brief specification.
2. **Rate-matched coin** ($p_0 = 86/12955 = 0.006638$, `supp = 0.8075`, $E[D] = 86.00$) — controls out mean-$D$ differences to measure pure spatial/renewal separability.

## Lanes
| Lane | Directory | Aim | Pre-reg First |
|---|---|---|---|
| **S1** | `S1-statzoo/` | 10 ciphertext-only statistics (5 primary for strict Q5 kill check + 5 additional) on 250 sealed streams/class × {EN, LA, OE} × {pinned coin, rate-matched coin}, plus positive control (`power >= 0.95`) and `gpos 9877` sensitivity. | Yes (`prereg.sha256` posted on #82 before run) |
| **S2** | `S2-marglik/` | Pure-NumPy (zero `scipy`/`numba`) exact inter-doublet renewal-gap marginal likelihood and C5b-style Gauss-Laguerre normalized marginal likelihood comparing H1 ("filter clears at hidden word starts") vs H0 ("constant coin rate") at $n = 86$ doublets (both conditioned and unconditioned), 200/class sealed plants + positive control. | Yes (`prereg.sha256` posted on #82 before run) |
| **S3** | `S3-covariates/` | R50-L5 line-start glyph-width bias ($r = 0.728$, $\chi^2 = 81.4$) and page/line boundaries (55 pages, 594 lines) as covariates; quantify exact Δpower / ΔAUC on 200/class sealed plants + synthetic line-start positive control. | Yes (`prereg.sha256` posted on #82 before run) |
| **R1** | `R1-redteam/` | Blind independent audit attacking S1/S2/S3/`gate.py` against rival constructions (`F2` strict + 18.7% deletion, `Z4(m)` silent-symbol picker for $m = 35, 36, 37$, partial-reset `r = 0.861` / `0.50`, `F3` two-layer shift); independently recomputes LP2 constants, PREREG SHA-256s, and headline metrics; reports `FOUND-ERROR` or `NO-ERROR-FOUND`. | Yes (`prereg.sha256` posted on #82 before run) |

## Must-Ship Artifact
- `liber-primus/analysis/round52/gate.py` — standalone pure-Python + NumPy checker running cleanly under `python3 -I gate.py --self-test` (zero `scipy`/`numba`), plus `--streams N --seed S` and `--lp2`.

## Corpus Cache & Cleaning Slices
Uses the audited public-domain corpus cache (0 LP1 6-gram/8-gram overlap) with strict cleaning slices:
- `pg23306_descartes_meditationes_la.txt`: lines 146–2225 only (strips German *Vorwort*, footnotes, PG footer).
- `pg33849_augustine_confessiones_la.txt`: strips `[Sidenote: ...]` and back matter from line 11843+.
- `pg28233_newton_principia_la.txt`: strips English transcriber's note and `ERRATA` from line 14114+.
- `oedt_ang_{train,dev,test}.txt`: Old English texts with explicit `þ, ð, æ` character mapping documented in code and output.
- `wikisource_gateless_gate_koans_en.txt`: documented strip slice (L1–3, `<br />`, L20–23 `See also:`) kept outside main prose/treatise mix unless explicitly noted.

## Do-Not-Rerun Respect
Reuses constants and baselines from `R48-M1-LEAK-MECHANISM-CENSUS`, `R48-C5B-SESSION-DETECTOR`, `R50-L3-AUTHORPROGRAM-JOINTFIT`, `R50-L5`, `R51-R1-REDTEAM-ROUND50`, and `R51-D1-M3L-DECODER-READJUDICATION` without rerunning them.

## Honesty & Ledger Rules
- No row may be filed as `positive`, `solved`, `confirmed`, or `hit` (any bar-clearing survivor is `flagged-for-oracle`).
- Every negative row includes `positive_control: "passed"`, `threshold_fixed_in_advance: true`, non-empty `not_covered`, non-empty `coverage`, and `three_conditionals`.
- `SYNTHESIS.md` kept ≤ 120 lines and ≤ 10,000 bytes.
