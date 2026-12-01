# T7: calibrated mechanism search — RESULTS

The pre-registration is `PREREG.md`, sha256 `ed78b180…05ce8d`, stamped 2026-11-30T15:12Z, before any output below.

## 1. Instrument check

`t7lab.py` computes the 16-statistic strict battery from doublet-site positions alone. On the real stream and on 20
checker-generated flat streams it matches `c5_t7_mechanism.stats`, `t1lib` (S3, S2, Fano) and `heldout.py` exactly
(max absolute difference 0.0).

## 2. Pre-registered result

There are 20 fluke datasets: flat-filter site sets rejection-sampled to T7 ≥ 0.380 and S3 = 0, a median of 6,769
draws each. Each family's cells were simulated once at 300 draws and scored against the real data and against every
fluke with the same pass rule.

| family | real LP2 | false-win rate on flukes | verdict (pre-registered rule) |
|---|---|---|---|
| F-MODREN (modulated renewal; the earlier C5 generator) | wins (31/96 cells) | 0.90 | **uninformative** |
| F-REGIME (event-triggered regimes) | wins (1/32 cells) | 0.70 | **uninformative** |
| F-HAWKES (self-exciting leaks, drifting baseline) | no win (best ratio 2.03) | 0.00 | **not supported** |

- **F-MODREN and F-REGIME** fit chance T7 as readily as they fit LP2, so their wins carry no evidence for a
  mechanism.
- **F-HAWKES** fails on real LP2. The commonest failures are T2 (gap CV²) and T6 (per-page dispersion): bursts
  overdisperse both.
- No family qualified for the confirmation step.

## 3. Exploratory (not pre-registered): is LP2 a typical chance-T7 dataset?

There are 200 flukes (seeds 8000+, a median of 8,323 flat draws each). On every statistic except the two used for
selection, LP2 falls inside the flukes' range:

| statistic | LP2 | flukes, median [95 %] | p |
|---|---|---|---|
| n_sites | 86 | 79.5 [63, 95] | 0.46 |
| T1 KS | 0.109 | 0.093 [0.064, 0.127] | 0.36 |
| T2 gap CV² | 0.892 | 0.887 [0.609, 1.273] | 0.99 |
| T3 χ² mod 29 | 32.7 | 26.6 [16.4, 44.0] | 0.47 |
| T4 χ² mod 60 | 50.7 | 58.0 [43.1, 82.0] | 0.42 |
| T6 dispersion | 1.091 | 1.039 [0.748, 1.535] | 0.87 |
| S2 rank AC | 0.268 | 0.276 [0.098, 0.426] | 0.94 |
| Fano 250 / 500 / 1,000 / 2,000 | 1.04 / 1.08 / 1.26 / 0.64 | 1.05 / 1.21 / 1.30 / 1.12 | 0.96 / 0.66 / 0.92 / 0.36 |
| H1 gaps ≤ 15 | 6 | 6 [2, 11] | 1.00 |
| H2 sd log gap ratio | 1.324 | 1.457 [1.161, 1.913] | 0.40 |
| H5 frac < mean / 5 | 0.153 | 0.166 [0.093, 0.243] | 0.76 |

## 3b. Exploratory: the submitted generator on the flukes (`fixedcell.py`)

The fixed generator (`KAPPA` 4, `PHI` 0.5, `SIGMA` 0.7), scored with C5's own rule at 1,000 draws:
- **real LP2:** meets the finish line, evidence ratio 9.87;
- **20 pre-registered flukes:** meets it on **15/20**, with a median ratio of **10.67** (range 5.77–53.00). Its ratio
  cleared 3 on all 20; the five misses failed on fit.

## 4. Reading

- **Conditional on T7, LP2's doublet sites are indistinguishable from the flat filter.** Nothing else about their
  positions is unusual.
- **The extra features that looked like T7's fingerprint are T7's consequences under the flat filter:** S2, the
  gap-change spread and the short-gap count. In particular, the earlier note that the flat filter misfits H2 was T7
  in another form.
- **Mechanisms built to produce T7 cannot be told from a fluke at n = 86.** That holds for the two of three families
  that fit at all.
- **What this does not show:** that T7 is chance. A real mechanism whose only footprint is lag-1 gap correlation would
  look exactly like this. It does show that the doublet positions contain no further information about such a
  mechanism. The remaining question is how surprising T7 is on its own (p ≈ 0.001; R44 family-wise ≈ 0.007) once all
  the statistics the project has examined are counted.
