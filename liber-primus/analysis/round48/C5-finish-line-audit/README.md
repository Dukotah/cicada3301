# C5 finish-line audit: a false positive the finish line cannot reject

Submitted in the C5 issue thread. The generator is `challenges/examples/c5_modulated_renewal.py`: modulated renewal,
4 parameters.

**Finding.** The generator meets C5's finish line on real LP2:
- seed 3301: evidence ratio 8.27;
- seed 4811: evidence ratio 7.22.

The same fixed generator also meets it on chance streams that show T7:
- on 15 of 20 pre-registered flat-filter streams rejection-sampled to T7 ≥ 0.380 and S3 = 0, with a median evidence
  ratio of 10.67;
- confirmed independently by the maintainers with their own draws: 17 of 20, median 21.29.

The evidence ratio penalises vague models but not sharp ones aimed at T7. So at n = 86 the finish line does not
separate a mechanism from chance.

**Caveat, please keep it with any citation:** the chance streams are *selected on the outcome* (T7 ≥ 0.380, S3 = 0).
That is the right null for "can a mechanism be told from chance, given T7". It is **not** evidence that T7 is chance.

## Reproduce (from the repo root)

```bash
python challenges/c5_t7_mechanism.py challenges/examples/c5_modulated_renewal.py --draws 1000 --seed 3301   # finish line, seed 1
python challenges/c5_t7_mechanism.py challenges/examples/c5_modulated_renewal.py --draws 1000 --seed 4811   # finish line, seed 2
cd liber-primus/analysis/round48/C5-finish-line-audit
python fixedcell.py      # the submitted generator against the 20 flukes in flukes.json -> 15/20
python evcheck.py        # t7lab's evidence ratio and p-values == the checker's (to 1e-15)
python lab_run.py        # the pre-registered calibrated search (PREREG.md) -> out/report.json
python fluke200.py       # LP2 vs 200 chance-T7 streams on 14 other statistics -> out/flukes200.json
```

`t7lab.py` finds the repo root itself; `T7LAB_REPO` overrides it.

## Files

| file | what |
|---|---|
| `PREREG.md` | pre-registration of the calibrated search (sha256 `ed78b180…05ce8d`, stamped 2026-11-30T15:12Z before output) |
| `RESULTS.md` | results: pre-registered (section 2) and exploratory (sections 3, 3b), with the caveat in section 4 |
| `t7lab.py` | the 16-statistic battery from doublet-site positions; equals the checker and `t1lib` exactly |
| `lab_run.py` | the pre-registered search: 3 families × 188 cells, 20 flukes (seeds 7000–7019), false-win rates |
| `fixedcell.py` | the submitted generator on the 20 flukes (exploratory) |
| `fluke200.py` | LP2 vs 200 flukes (seeds 8000–8199) (exploratory) |
| `evcheck.py` | instrument check against the checker's own `evidence()` and p-values |
| `flukes.json` | the 20 pre-registered flukes: seed, site positions, statistics |
| `flukes200.json` | the 200 exploratory flukes: seed and statistics (the sites regenerate from the seed with `lab_run.fluke`) |
| `report.json` | the calibrated search's full report |
