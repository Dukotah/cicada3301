# PREREG: T7 mechanism search with a strict battery and a calibrated search

Written 2026-11-30T15:11Z, before any output of the families or the calibration below. Already seen before this
point, and disclosed:
- the raw LP2 gap list;
- the modulated-renewal results (C5 pass, held-out failure);
- the sentence test.

## Strict battery (one statistic set for everything)

All statistics are computed from doublet-site positions on the 12,955-pair axis.
- **C5's seven:** n_sites, T1 KS, T2 gap CV², T3 χ² mod 29, T4 χ² mod 60, T6 per-page dispersion, T7 gap lag-1 AC.
- **Nine extra:**
  - S3 (R45-T1 HMM LRT);
  - S2 (rank lag-1 gap AC);
  - Fano at 250 / 500 / 1,000 / 2,000 pairs;
  - H1 (gaps ≤ 15), H2 (sd of log consecutive-gap ratio), H5 (fraction of gaps < mean / 5).

**A model cell PASSES a dataset when all four hold:**
1. each of the C5 seven has two-sided p ≥ 0.05 (as the official checker);
2. each of the nine extra has two-sided p ≥ 0.0056 (0.05 / 9);
3. the C5 evidence ratio vs the flat filter is ≥ 3;
4. this is measured at 300 draws per cell.

p-values use add-one counting; S3 ties at 0 are counted as ≤.

## Families (capped at three; grids fixed here)

| family | story | parameters | grid |
|---|---|---|---|
| **F-MODREN** | modulated renewal, as already tested | MEAN 150, KAPPA, PHI, SIGMA | KAPPA {1, 1.5, 2, 3, 4, 6} × PHI {0.5, 0.65, 0.8, 0.9} × SIGMA {0.3, 0.5, 0.7, 0.85} |
| **F-HAWKES** | self-exciting leaks: a leak raises the short-term chance of another (a tool or a hand that slips repeatedly once it slips), on a baseline whose log drifts as a random walk | baseline rate (set by MEAN 150 and α), α branching ratio, τ decay (pairs), SIGMA_B drift per 500 pairs | α {0.1, 0.2, 0.35, 0.5, 0.65} × τ {5, 15, 40, 100} × SIGMA_B {0, 0.2, 0.4} |
| **F-REGIME** | event-triggered regimes: after each leak the scale of the next gap is kept with probability ρ, otherwise redrawn (the encipherer's setting persists between slips) | MEAN 150, ρ, SIGMA (lognormal scale), KAPPA (gap shape) | ρ {0.5, 0.7, 0.85, 0.95} × SIGMA {0.5, 0.8, 1.1, 1.4} × KAPPA {1, 1.5} |

**A family WINS on a dataset** when at least one of its cells passes.

## Calibration (the false-positive control)

- **Fluke datasets:** K = 20 site sets drawn from the flat filter, an i.i.d. Bernoulli site process with p = (1/29) ·
  (86/447). Each is rejection-sampled until T7 ≥ 0.380 and S3 = 0, the real joint pattern, arising here by chance.
  Seeds 7000+.
- **False-win rate:** FW(F) = the fraction of the 20 flukes on which family F wins, using the identical cell
  simulations and pass rule.
- **Reading:**
  - a real-data win by F counts as evidence for F only if FW(F) ≤ 0.10;
  - if FW(F) > 0.10, a win on real data is reported as **uninformative**: F can fit a chance T7 just as well;
  - a family that fails on real data is reported as **not supported**, with the failing statistics named.

## Confirmation

A family that wins with FW ≤ 0.10 is re-run, at its best passing cell (the most central passing cell if several), at
1,000 draws on two fresh seeds:
- on the official C5 checker;
- on the strict battery.

Nothing else is a claim.
