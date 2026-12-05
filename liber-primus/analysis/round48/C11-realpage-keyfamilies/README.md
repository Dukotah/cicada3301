# C11 key families on LP2's section starts under V-DELETE and V-SILENT (#21 redo)

The pre-registered redo of the exploratory key-family run from
[#21](https://github.com/Dukotah/cicada3301/issues/21). Start with `PREREG.md`, then `DEVIATION.md` (D1–D3, all made
before any output), then `RESULTS.md`.

**Result:** negative in all 22 register × construction cells, at planted-key power 0.85–1.00.

```
PREREG.md, PREREG.sha256        the pre-registration and its stamp (2026-12-01T13:08Z, before any output)
DEVIATION.md, DEVIATION.sha256  D1 dead-beam fix, D2 stage-2 coverage, D3 SWEEPROW; restamped 2026-12-02T19:56Z
rpkf.py                         the search (time / gate / search modes)
sweeprow_io.py, sweeprow_post.py  SWEEPROW/1 rows per screen decode; store validation, header, top-50, histograms
inputs/                         the panel (p49-51) and the 958 Cicada key streams, with the scripts that made them
out-V-DELETE/, out-V-SILENT/    gate, plants, search log, results, jobs table, SWEEPROW header / topN / hist / validate
original-runs/                  the exploratory runs this replaces (history only; they decide nothing)
RESULTS.md                      verdicts, the two candidates, checks, the C16 rules (Q1-Q5, Q4 conditionals)
ledger_row.json                 the proposed LEDGER.json row, in the ledger's own field names
RUNLOG.md                       what ran when, including a stopped first attempt that was never read
```

## Depends on #27

The decoder `challenges/examples/c11_rev2_scored.py` and both LM sets come from C16 family 1
([#27](https://github.com/Dukotah/cicada3301/pull/27)). This is lane #26's instrument, as the PREREG says. In #27's
folder they are:

| PREREG name | in #27 | sha256 |
|---|---|---|
| V-DELETE LMs, `LP2-clues/lane26-family1/out/lms.npz` | `C16-family1/out-vdelete/lms.npz` (rebuilt by its `lms` mode) | `b9f753e6…` |
| V-SILENT LMs, `LP2-clues/lane26-family1-vsilent/out/` | `C16-family1/out-vsilent/lms.npz` and `plants_text.npz` | `a955f8ac…` |

`out-*/screens.meta.json` records the decoder, LM, script and `sweeprow_io` hashes that each search actually ran with.

## Stamps

All the stamped files keep their exact bytes. They were written with CRLF line endings, and `.gitattributes` in this
folder stops git from normalising them. Check both stamps from this folder:

```
sha256sum -c <(sed 's/  (stamped.*//' DEVIATION.sha256 | grep -v 'REPO/')
sha256sum -c <(sed 's/  (stamped.*//' PREREG.sha256)     # rpkf.py fails here by design: D2 changed it
```

**Lines edited:** four lines of `DEVIATION.sha256` named files outside this folder by local absolute paths. They now
start with `REPO/`; the hashes and stamp times are unchanged.

| file | stamped sha256 | note |
|---|---|---|
| `challenges/examples/c11_rev2_scored.py` | `7c1f87c2…15eabca` | CRLF bytes of the file in #27, whose LF copy hashes to `d0bc286e…` |
| `round19/I2/adjudicate.py` | `aa02b94d…6f96d` | byte-identical to master |
| `round19/I2/models/panel.npz` | `613b3faf…10d3` | the SWEEPROW panel, rebuilt locally as in #27's README |
| `round19/I2/out_build.json` | `b30b5ec5…dd736` | that build's record. It has the same content as #27's `panel_build.json`, which is stored with LF |

## Sanitised paths

The exploratory scripts in `original-runs/` and `inputs/` were written in a sandbox. Their absolute paths have been
replaced with placeholders:
- `DATA/` is the folder of source clones (`inputs/README-original.md` lists them);
- `LP/` is the folder holding `lp.py` and the two pickles;
- `C11TMP` is a scratch copy of the C11 checker.

None of these files are stamped.

## Not committed

- **`out-*/screens.json`:** about 19 MB each. They hold the per-job best screens behind every bar and real maximum.
  `RESULTS.md` recomputes all 22 bars and maxima from them, and all match.
- **`out-*/sweep/`:** about 0.65 GB per construction. These are the SWEEPROW stores, 6 × 775,104 rows, all valid.
- **`out-V-DELETE/stopped-*/`:** the partial store of the stopped first attempt, which was never read.

The search regenerates all three. I can upload the stores if you want them for a re-run.

## Reproduce

Needs Python 3 with numpy, sympy and mpmath. REPO is a clone that has #27. LM_VDELETE and LM_VSILENT are #27's
`out-vdelete/` and `out-vsilent/` after its `lms` mode. The SWEEPROW panel (`round19/I2/models/panel.npz`) is built
as #27's README describes. `RPKF_WORKERS` sets the pool size (default 24). From this folder:

```
python rpkf.py REPO V-DELETE out-V-DELETE LM_VDELETE gate
RPKF_RESUME=1 python rpkf.py REPO V-DELETE out-V-DELETE LM_VDELETE search
python sweeprow_post.py REPO V-DELETE out-V-DELETE LM_VDELETE
python rpkf.py REPO V-SILENT out-V-SILENT LM_VSILENT gate
RPKF_RESUME=1 python rpkf.py REPO V-SILENT out-V-SILENT LM_VSILENT search
python sweeprow_post.py REPO V-SILENT out-V-SILENT LM_VSILENT
```

Each construction takes about 7 h on 24 workers (6 streams of about 65–72 min). With `RPKF_RESUME=1`, finished streams
are reused after a stop.
